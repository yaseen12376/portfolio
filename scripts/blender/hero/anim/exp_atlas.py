"""Every place the Experience character can be in, as frames, from the solved
poses (solve_exp.py -> exp_keys.json). Seated, his lower half, his trunk and
his left hand never move by themselves, so three parts of him are free of one
another and the page moves each on its own:

  look    9 x 31: his head toward a point (rows pitch, columns yaw), with a
          twin each, lids down (a blink)
  warm    6 steps from look YOU: a smile for you, his eyes on yours
  mind    5 steps from look MUG: brows up, his eyes on the mug
  lev     the mug LOW..HIGH over where it rests, a step every 0.01 units: run
          against the line's swing it stays where it was on the page. Only
          his right arm moves, and the mug goes straight up and down
  foot    17: his crossed leg and the one under it, swung back .. forward

and whole ones, where all of him above the seat moves (the foot still its own):
  cheers  from warm's last: the mug dipped, raised to you
  toast   from cheers' last to his lips
  sip     from look MID to his lips
  drink   from his lips: tipped, his eyes closing
  done    from his lips back to look MID, pleased
Each set's first and last step is a frame of the set it joins ("joins" in the
meta), so nothing has to be dissolved.

usage: python exp_atlas.py <outdir> --solve            (the poses: states.pkl)
       python exp_atlas.py <outdir> <first> <step> [--px 132] [--only set,set]"""
import os, sys, json, math, pickle
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.optimize import least_squares
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import exp_rig as X  # noqa: E402
import solve_exp as E  # noqa: E402
import solve_toolkit as S  # noqa: E402  (its faces)
from eye_aim import gaze_point  # noqa: E402
from rigfk import pose, joints_posed, deform, REST  # noqa: E402
import figure as FG  # noqa: E402

I, A, K = X.IDX, X.A, X.K
YAW, PITCH = np.arange(-60.0, 15.1, 2.5), np.arange(-34.0, 6.1, 5.0)
MID, YOU, MUG = (-37.5, -19.0), (0.0, -4.0), (-35.0, -34.0)
WARM, MIND, FOOT = 6, 5, 8
CHEERS, TOAST, SIP, DRINK, DONE = 24, 16, 22, 9, 26
AT = (-0.54, -0.78, 0.95)                              # the mug, at rest: over the line; it keeps its x, y whatever its height
LEV = np.round(np.arange(-0.24, 0.3101, 0.01), 2)        # higher and it would cover his collar, which is his head's part of the picture
FACES = ('close', 'smile_L', 'smile_R', 'cheek_L', 'cheek_R', 'squint_L', 'squint_R', 'brow_up_L', 'brow_up_R', 'brow_joy_L', 'brow_joy_R', 'brow_in')
AHH = dict(close=1.0, smile_L=0.85, smile_R=0.70, cheek_L=0.5, cheek_R=0.45, squint_L=0.2, squint_R=0.2, brow_up_L=0.75, brow_up_R=0.8, brow_joy_L=1.0, brow_joy_R=1.0, brow_in=-0.2)
MINDFUL = dict(close=1.0, smile_L=0.15, smile_R=0.0, cheek_L=0.1, cheek_R=0.1, brow_up_L=1.0, brow_up_R=1.0, brow_joy_L=1.0, brow_joy_R=1.0, brow_in=-0.5)
LID = 0.04
ease = lambda u: u * u * (3 - 2 * u)
two = lambda i: f'{i:02d}'


# ------------------------------------------------------------------- a pose
N = [len(X.LO), len(FACES), 2, 2, 9, 12]               # joints; face; eyes in his head; lids and how far his eyes are on yours; mug: middle, up, palm; left arm
CUT = np.cumsum(N)[:-1]


class Key:
    """A pose as numbers that can be mixed."""
    def __init__(self, v, face, eyes, blink=LID, cam=0.0):
        self.v = np.array(v, float)
        self.face = np.array([face.get(c, 0.0) for c in FACES], float) if isinstance(face, dict) else np.array(face, float)
        self.eyes, self.lids = np.array(eyes, float), np.array([blink, cam], float)
        self.mug, self.left = None, None
        self.where()

    def where(self):
        """Where his hands and the mug are."""
        P = pose(*X.unpack(self.v)); j = joints_posed(P); c, d = X.mug_of(P, j)
        self.mug = np.concatenate([c, d, K.hand_dirs(P, 'R')[0]])
        self.left = np.concatenate([j['elbow.L'], X.W.hand_pts(P, 'L').ravel()])
        return self

    def all(self):
        return np.concatenate([self.v, self.face, self.eyes, self.lids, self.mug, self.left])


def of(x):
    k = Key.__new__(Key); k.v, k.face, k.eyes, k.lids, k.mug, k.left = (a.copy() for a in np.split(np.asarray(x, float), CUT)); return k


def mix(a, b, u):
    return of(a.all() * (1 - u) + b.all() * u)


def through(ts, ks):
    f = PchipInterpolator(ts, np.array([k.all() for k in ks]), axis=0)
    return lambda t: of(f(t))


ARM = {s: [I[f'{n}.{s}'] for n in ('clav_x', 'clav_z', 'ua_x', 'ua_y', 'ua_z', 'fa_x', 'twist', 'hand_x', 'hand_z')] for s in 'LR'}
OFF, TIP, POOL = [], [], []


def hold(k, left=True, near=0.006, n=40):
    """His arms solved to where the mug and his left hand should be, staying near the pose; nothing pushed into him."""
    sk = X.skin(); v = k.v.copy()
    c0, d0, palm = k.mug[:3], A.unit(k.mug[3:6]), A.unit(k.mug[6:9])
    P = pose(*X.unpack(v)); head = deform(P, 'head', sk.head); body = np.vstack([p.at(P) for p in sk.body + sk.legs])
    for s in ('RL' if left else 'R'):
        ix = ARM[s]; x0 = v[ix].copy()

        def res(q, s=s, ix=ix, x0=x0):
            w = v.copy(); w[ix] = q; P = pose(*X.unpack(w)); j = joints_posed(P)
            if s == 'L':
                return np.concatenate([20.0 * (j['elbow.L'] - k.left[:3]), 40.0 * (X.W.hand_pts(P, 'L').ravel() - k.left[3:]), near * (q - x0)])
            c, d = X.mug_of(P, j)
            r = [60.0 * (c - c0), 40.0 * (d - d0), 2.5 * (K.hand_dirs(P, 'R')[0] - palm), 4.0 * np.array(X.arm_roll(X.unpack(w)[0], 'upper_arm.R'))]
            slv = sk.slv['R'].at(P)
            for Y, g in ((head[::2], 0.004), (slv, 0.015), (body[::2], 0.015)):
                r.append(20.0 * np.maximum(0.0, g - X.mug_gap(Y, c, d)))
            r.append(40.0 * X.CC.depth(X.CC.torso_sdf(X.CC.to_rest(slv, P, ['hips', 'spine', 'chest'])) - 0.008, sk.torso0['R']))
            r.append(20.0 * np.maximum(0.0, 0.008 - X.CC.head_sdf(X.CC.to_rest(slv, P, ['head']))))
            r.append(20.0 * np.maximum(0.0, 0.006 - X.CC.torso_sdf(X.CC.to_rest(sk.hand['mug', 'R'].at(P)[::2], P, ['hips', 'spine', 'chest']))))
            return np.concatenate([np.ravel(a) for a in r] + [near * (q - x0)])
        lo, hi = X.LO[ix], X.HI[ix]
        q = least_squares(res, np.clip(x0, lo + 1e-3, hi - 1e-3), bounds=(lo, hi), diff_step=1e-4, x_scale=20.0, max_nfev=n)
        v[ix] = q.x
    P = pose(*X.unpack(v)); c, d = X.mug_of(P, joints_posed(P))
    OFF.append(float(np.linalg.norm(c - c0) * 100)); TIP.append(math.degrees(math.acos(min(1.0, float(d @ d0)))))
    return of(np.concatenate([v, k.face, k.eyes, k.lids, k.mug, k.left]))


def _one(q):
    k = hold(of(q[0]), **q[1]); return k.all(), OFF[-1], TIP[-1]


def holds(ks, **how):
    """hold() for many at once."""
    if not POOL:
        POOL.append(ProcessPoolExecutor(4))
    out = []
    for a, o, t in POOL[0].map(_one, [(k.all(), how) for k in ks]):
        OFF.append(o); TIP.append(t); out.append(of(a))
    return out


EYES = 0.5 * (np.array(FG.eyeball_center(1), float) + np.array(FG.eyeball_center(-1), float))


def at_you(v):
    """Which way in his head his eyes must go to be on yours."""
    M = pose(*X.unpack(v))['head'] @ np.linalg.inv(REST['head']); d = A.unit(M[:3, :3].T @ (np.array(E.CAM) - M[:3, :3] @ EYES - M[:3, 3]))
    return np.array([math.degrees(math.atan2(d[0], -d[1])), math.degrees(math.asin(d[2]))])


def state(k):
    rot, loc = X.unpack(k.v); c = float(np.clip(k.lids[1], 0, 1)); g = k.eyes * (1 - c) + at_you(k.v) * c
    f = lambda q: {b: tuple(float(x) for x in e) for b, e in q.items()}
    return dict(rot=f(rot), loc=f(loc), gaze_at=list(map(float, gaze_point(rot, loc, *g))), face=dict(zip(FACES, map(float, k.face))), blink=float(np.clip(k.lids[0], 0, 1)), hand_R='mug', hand_L='drape')


def head_dir(v):
    M = (pose(*X.unpack(v))['head'] @ np.linalg.inv(REST['head']))[:3, :3]; f = M @ np.array([0, -1.0, 0])
    return math.degrees(math.atan2(f[0], -f[1])), math.degrees(math.asin(f[2]))


def turned(k, yaw, pitch):
    """His head and neck toward yaw, pitch, the rest with his eyes; below the neck nothing moves. Looking away his head tilts a little into it."""
    roll = 3.0 + 3.0 * (yaw - MID[0]) / 60.0

    def put(q):
        w = k.v.copy()
        for b, s in (('head', 0.62), ('neck', 0.38)):
            w[I[f'{b}.x']], w[I[f'{b}.y']], w[I[f'{b}.z']] = s * q[1], s * q[0], s * q[2]
        return w

    def res(q):
        M = (pose(*X.unpack(put(q)))['head'] @ np.linalg.inv(REST['head']))[:3, :3]; f, u = M @ np.array([0, -1.0, 0]), M @ np.array([0, 0, 1.0])
        w = X.az_dir(0.70 * yaw, 0.62 * pitch); side = A.unit(np.cross(w, [0, 0, 1.0])); up = np.cross(side, w); a = math.radians(roll)
        return np.concatenate([f - w, u - (math.cos(a) * up + math.sin(a) * side)])
    q = least_squares(res, [0.0, 0.0, 0.0], diff_step=1e-2, x_scale=10.0).x
    out = of(k.all()); out.v = put(q); out.eyes = np.array([0.27 * yaw, 0.34 * pitch]); return out


# ------------------------------------------------------------------ the sets
def keys():
    Z = {k['name']: k for k in json.load(open(os.path.join(HERE, 'exp_keys.json')))['keys']}
    face = lambda n: E.KEYS[n]['face']
    eyes = lambda n: (0.0, 0.0) if isinstance(E.KEYS[n]['eyes'], str) else E.KEYS[n]['eyes']
    return {n: Key(k['v'], face(n), eyes(n), E.KEYS[n]['blink'], float(isinstance(E.KEYS[n]['eyes'], str))) for n, k in Z.items()}


def node(yaw, pitch):
    return int(np.argmin(abs(PITCH - pitch))) * len(YAW) + int(np.argmin(abs(YAW - yaw)))


def seated():
    """The pose all the parts are cut from: solved rest, the mug where it can go straight up and down."""
    k = keys()['rest']; k.mug = np.concatenate([np.array(AT) + [0, 0, X.ZS], [0, 0, 1.0], [1.0, -0.06, 0.0]])
    return hold(k, n=80)


def arm_run(base):
    """lev: his right arm alone."""
    ts = np.array([LEV[0], -0.12, 0.0, 0.14, 0.28, LEV[-1]]); ks = {2: base}
    for seq in ((1, 0), (3, 4, 5)):
        prev = base
        for i in seq:
            k = of(prev.all()); k.mug = base.mug.copy(); k.mug[2] += ts[i]; k = hold(k, left=False, near=0.02, n=60); ks[i] = prev = k
    f = through(ts, [ks[i] for i in range(len(ts))]); run = []
    for z in LEV:
        k = of(f(z).all()); k.mug = base.mug.copy(); k.mug[2] += z; run.append(k)
    return {i: base if abs(LEV[i]) < 1e-9 else k for i, k in enumerate(holds(run, left=False, near=0.05))}


def swung(base, s):
    """His hanging legs s (-1 back .. 1 forward): the crossed one leads forward, the one under it back, or they'd cut into each other."""
    k = of(base.all())
    for b, fw, bk in (('shin.R.x', 9.0, 2.5), ('foot.R.x', 5.0, 4.0), ('shin.L.x', 4.5, 7.0), ('foot.L.x', 3.0, 4.0)):
        k.v[I[b]] += (fw if s > 0 else bk) * s
    return k


def whole(ts, ks, n, when):
    """n - 1 frames between two that are there already."""
    f = through(ts, ks)
    return {i: k for i, k in enumerate(holds([f(when(i / n)) for i in range(1, n)]), 1)}


def sets():
    Z = keys(); mid = seated(); out, twin, joins = {}, {}, {}
    look = {r * len(YAW) + c: turned(mid, y, p) for r, p in enumerate(PITCH) for c, y in enumerate(YAW)}
    out['look'] = look; at = {n: node(*q) for n, q in dict(mid=MID, you=YOU, mug=MUG).items()}
    you = look[at['you']]; warm = of(you.all()); warm.face = np.array([S.F_WARM.get(c, 0.0) for c in FACES]); warm.lids = np.array([LID, 1.0])
    warm = turned(warm, 0.5, -1.0); warm.eyes = at_you(warm.v); warm.v[I['head.z']] += 2.0
    out['warm'] = {i: mix(you, warm, ease(i / WARM)) for i in range(1, WARM + 1)}; joins['warm'] = [f"look_{two(at['you'])}", f'warm_{two(WARM)}']
    mug = look[at['mug']]; mind = of(mug.all()); mind.face = np.array([MINDFUL.get(c, 0.0) for c in FACES]); mind.eyes = np.array([-4.0, -19.0]); mind.lids[0] = 0.0
    out['mind'] = {i: mix(mug, mind, ease(i / MIND)) for i in range(1, MIND + 1)}; joins['mind'] = [f"look_{two(at['mug'])}", f'mind_{two(MIND)}']
    base = look[at['mid']]
    out['lev'] = arm_run(base)
    out['foot'] = {i: swung(base, (i - FOOT) / FOOT) for i in range(2 * FOOT + 1)}
    # --- whole ones
    dip = of(warm.all()); dip.mug[2] -= 0.05; dip.v[I['head.x']] -= 3.0; dip.v[I['chest.x']] += 1.0
    up = Z['cheers']; up.lids[1] = 1.0
    over = of(up.all()); over.mug[2] += 0.05; over.mug[0] -= 0.015; over.v[I['head.x']] += 3.0; over.v[I['head.z']] += 1.5
    up.v[I['head.x']] -= 2.0
    out['cheers'] = whole([0, 1, 2, 3], [warm, dip, over, up], CHEERS, lambda u: ease(u / 0.22) if u < 0.22 else 1 + ease((u - 0.22) / 0.43) if u < 0.65 else 2 + ease((u - 0.65) / 0.35)); out['cheers'][CHEERS] = hold(up)
    joins['cheers'] = [f'warm_{two(WARM)}', f'cheers_{two(CHEERS)}']
    near, lips, drink = Z['near'], Z['mouth'], Z['drink']
    mouth = hold(lips)
    smooth = lambda a: (lambda u: a * ease(u))
    c1 = mix(out['cheers'][CHEERS], near, 0.55); c1.lids = np.array([0.06, 0.4]); c1.mug[1] = -1.14
    out['toast'] = whole([0, 0.5, 1], [out['cheers'][CHEERS], c1, mouth], TOAST, smooth(1.0)); joins['toast'] = [f'cheers_{two(CHEERS)}', f'sip_{two(SIP)}']
    n0 = mix(base, near, 0.5); n0.mug[:3] = [-0.46, -1.02, X.ZS + 1.20]
    out['sip'] = whole([0, 0.33, 0.66, 1], [base, n0, near, mouth], SIP, smooth(1.0)); out['sip'][SIP] = mouth; joins['sip'] = [f"look_{two(at['mid'])}", f'sip_{two(SIP)}']
    out['drink'] = whole([0, 1], [mouth, drink], DRINK, smooth(1.0)); out['drink'][DRINK] = hold(drink); joins['drink'] = [f'sip_{two(SIP)}', f'drink_{two(DRINK)}']
    ahh = of(near.all()); ahh.face = np.array([AHH.get(c, 0.0) for c in FACES]); ahh.lids[0] = 0.92; ahh.eyes = np.array([-3.0, -12.0]); ahh.v[I['head.x']] -= 3.0; ahh.mug[:3] = [-0.34, -1.14, X.ZS + 1.42]
    ah2 = mix(ahh, base, 0.62); ah2.face = 0.7 * ahh.face + 0.3 * base.face; ah2.lids[0] = 0.30; ah2.mug[:3] = [-0.50, -0.94, X.ZS + 1.10]
    out['done'] = whole([0, 0.36, 0.72, 1], [mouth, ahh, ah2, base], DONE, smooth(1.0)); joins['done'] = [f'sip_{two(SIP)}', f"look_{two(at['mid'])}"]
    return out, joins, at


def looked_over(S):
    """The checks, set by set: where the mug is against him, how far it is off, his legs and left hand."""
    sk = X.skin(); goal = X.hand_goal('L', X.set_hand('L', 'drape', (0.86, 0.0, X.ZS), (0, -1.0, 0), (0, 0, -1.0)))
    for n, s in S.items():
        if n == 'look':
            continue
        g, hand, leg, zs, xs = [], [], [], [], []
        for i, k in s.items():
            P = pose(*X.unpack(k.v)); j = joints_posed(P); c, d = X.mug_of(P, j)
            g.append([X.mug_gap(Y, c, d).min() * 100 for Y in (deform(P, 'head', sk.head), sk.slv['R'].at(P), np.vstack([p.at(P) for p in sk.body + sk.legs]))])
            hand.append(np.abs(X.W.hand_pts(P, 'L') - goal).max() * 100); leg.append(max(0, -min(X.legs_gap(sk, P, j, q).min() for q in 'LR')) * 100); zs.append(c - [0, 0, X.ZS])
        zs = np.array(zs); st = np.linalg.norm(np.diff(zs, axis=0), axis=1) * 100
        print(f'{n:7s} {len(s):3d} mug to head, sleeve, body at least {np.round(np.min(g, 0), 1)} | left hand off by {max(hand):.1f} | leg in leg {max(leg):.1f} | mug moves {st.min() if len(st) else 0:.1f}..{st.max() if len(st) else 0:.1f} a step', flush=True)


def main():
    out = sys.argv[1]; f = f'{out}/states.pkl'
    if '--solve' in sys.argv:
        S0, J, at = sets(); looked_over(S0)
        print('mug off at worst', round(max(OFF), 2), 'tipped off', round(max(TIP), 2))
        pickle.dump(({n: {i: (state(k), int(n == 'look' or (n, i) in (('warm', WARM), ('cheers', CHEERS)))) for i, k in s.items()} for n, s in S0.items()}, J), open(f, 'wb'))
        pickle.dump({n: {i: k.all() for i, k in s.items()} for n, s in S0.items()}, open(f'{out}/keys.pkl', 'wb'))
        json.dump(dict(yaws=list(map(float, YAW)), pitches=list(map(float, PITCH)), nodes=at, lev=list(map(float, LEV)), foot=FOOT, sets=dict(look=len(S0['look']), lev=len(LEV), foot=2 * FOOT + 1, warm=WARM, mind=MIND, cheers=CHEERS, toast=TOAST, sip=SIP, drink=DRINK, done=DONE), joins=J), open(f'{out}/meta.json', 'w'))
        print({n: len(s) for n, s in S0.items()}); return
    from exp_sprite import Sprite
    S0, _ = pickle.load(open(f, 'rb'))
    J = [(n, i, st, b) for n, s in S0.items() for i, (st, t) in s.items() for b in range(1 + t)]
    first, step = int(sys.argv[2]), int(sys.argv[3])
    px = float(sys.argv[sys.argv.index('--px') + 1]) if '--px' in sys.argv else 132.0
    only = sys.argv[sys.argv.index('--only') + 1].split(',') if '--only' in sys.argv else None
    J = [q for q in J if not only or q[0] in only]; sp = Sprite(px)
    for n, i, st, b in J[first::step]:
        sp.draw(dict(st, blink=1.0) if b else st).save(f"{out}/{n}_{i:02d}{'b' if b else ''}.png", compress_level=1)


if __name__ == '__main__':
    main()
