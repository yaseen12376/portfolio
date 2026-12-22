"""Every place the Toolkit's character can be in, as frames, from the solved
poses (toolkit_reach.py -> toolkit_reach_keys.json). Sets:

  path    0..56: from the easy reach (the lens over the line) to his longest
          stretch; on to 68: pushing for a bit more, his hands where they were
  down0..2   14 steps: from ready, looking one of three ways, to path 0, the
          lens coming down on the outside
  open    19 steps: from path 56, the wrist cocked (7), the flick (10: here
          the tubes shoot out), back to path 30
  shut    11 steps: from path 0, the hand snapped up (4: here they slide
          home) and back
  look    9 x 31: ready, his head toward the pointer (rows pitch, columns yaw)
  walkL, walkR   24, round: two steps, the lens hanging over the line
  goL, goR       6 steps: from path 0 into the walk's frame 0
  toL0, toL12, toR0, toR12   8 steps: out of the walk to path 0
Each set's first and last step is a frame of the set it joins ("joins" in the
meta), so nothing has to be dissolved. `path` and `look` have a twin with his
lids down (a blink).

His hands lead: the fist goes along a smooth way of its own, and his arm is
solved to it in every frame, or the glass at the end of a long handle would
shake with every turn of his shoulders.

usage: python toolkit_atlas.py <outdir> --solve            (the poses: states.pkl)
       python toolkit_atlas.py <outdir> <first> <step> [--px 132] [--only set,set]"""
import os, sys, json, math, pickle
import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.optimize import least_squares
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import toolkit_rig as T  # noqa: E402
import toolkit_reach as R  # noqa: E402
from eye_aim import gaze_point  # noqa: E402
from rigfk import pose, joints_posed, REST  # noqa: E402

I = T.IDX
END, PUSH, DOWN, REST_AT = 56, 12, 14, 30
OPEN, SHUT, GO, TO, STEP = (19, 10, REST_AT), (11, 4, 0), 6, 8, 12
YAW, PITCH = np.arange(-55.0, 20.1, 2.5), np.arange(-34.0, 6.1, 5.0)
WAYS, LEVEL = (-50.0, -25.0, 0.0), -14.0
FACES = ('close', 'smile_L', 'smile_R', 'cheek_L', 'cheek_R', 'squint_L', 'squint_R', 'brow_up_L', 'brow_up_R', 'brow_joy_L', 'brow_joy_R', 'brow_in')
ease = lambda u: u * u * (3 - 2 * u)


class Key:
    """A pose as numbers that can be mixed: joints, face, eyes, and where his hands are."""
    def __init__(self, v, face, eyes, fist=None, left=None):
        self.v, self.face, self.eyes = np.array(v, float), np.array(face, float), np.array(eyes, float)
        P = pose(*T.unpack(self.v)); j = joints_posed(P)
        at, d = T.wand_of(P, j)
        self.fist = np.array(fist if fist is not None else [*at, math.degrees(math.atan2(d[0], -d[2])), d[1], *T.K.hand_dirs(P, 'R')[0]], float)
        self.left = np.array(left if left is not None else np.concatenate([j['elbow.L'], T.W.hand_pts(P, 'L').ravel()]), float)

    def all(self):
        return np.concatenate([self.v, self.face, self.eyes, self.fist, self.left])


N = [len(T.LO), len(FACES), 2, 8, 12]
CUT = np.cumsum(N)[:-1]


def of(x):
    k = Key.__new__(Key); k.v, k.face, k.eyes, k.fist, k.left = (a.copy() for a in np.split(np.asarray(x, float), CUT)); return k


def mix(a, b, u):
    return of(a.all() * (1 - u) + b.all() * u)


def through(ts, ks):
    f = PchipInterpolator(ts, np.array([k.all() for k in ks]), axis=0)
    return lambda t: of(f(t))


ARM = {s: [I[f'{n}.{s}'] for n in ('clav_x', 'clav_z', 'ua_x', 'ua_y', 'ua_z', 'fa_x', 'twist', 'hand_x', 'hand_z')] for s in 'LR'}


OFF = []


def hold(k, left=True, right=True):
    """His arms solved to where the hands should be, staying near the pose."""
    v = k.v.copy()
    a, back = math.radians(k.fist[3]), k.fist[4]
    c = math.sqrt(max(1 - back * back, 0.0)); d = np.array([math.sin(a) * c, back, -math.cos(a) * c]); palm = T.A.unit(k.fist[5:8])
    for s, on in (('R', right), ('L', left)):
        if not on:
            continue
        ix = ARM[s]; x0 = v[ix].copy()

        def res(q, s=s, ix=ix, x0=x0):
            w = v.copy(); w[ix] = q; P = pose(*T.unpack(w)); j = joints_posed(P)
            if s == 'R':
                at, e = T.wand_of(P, j)
                r = [60.0 * (at - k.fist[:3]), 25.0 * (e - d), 3.0 * (T.K.hand_dirs(P, 'R')[0] - palm), 4.0 * np.array(T.arm_roll(T.unpack(w)[0]))]
            else:
                r = [20.0 * (j['elbow.L'] - k.left[:3]), 40.0 * (T.W.hand_pts(P, 'L').ravel() - k.left[3:])]
            return np.concatenate(r + [0.006 * (q - x0)])
        lo, hi = T.LO[ix], T.HI[ix]
        q = least_squares(res, np.clip(x0, lo + 1e-3, hi - 1e-3), bounds=(lo, hi), diff_step=1e-4, x_scale=20.0, max_nfev=40)
        v[ix] = q.x
        if s == 'R':
            OFF.append(float(np.linalg.norm(res(q.x)[:3]) / 60 * 100))      # how far his fist is from where it was sent (cm)
    return of(np.concatenate([v, k.face, k.eyes, k.fist, k.left]))


def state(k, blink=0.04, w0=None):
    rot, loc = T.unpack(k.v)
    return dict(rot=rot, loc=loc, gaze_at=list(map(float, gaze_point(rot, loc, *k.eyes))), face=dict(zip(FACES, map(float, k.face))), blink=float(blink), hand_R='wand', hand_L='fist', **({} if w0 is None else dict(w0=list(map(float, w0)))))


def head_dir(v):
    M = (pose(*T.unpack(v))['head'] @ np.linalg.inv(REST['head']))[:3, :3]
    f = M @ np.array([0, -1.0, 0])
    return math.degrees(math.atan2(f[0], -f[1])), math.degrees(math.asin(f[2]))


def turned(k, yaw, pitch):
    """Ready, looking yaw, pitch: his head and neck, the rest with his eyes; below the neck nothing moves."""
    def put(q):
        w = k.v.copy()
        for b, s in (('head', 0.62), ('neck', 0.38)):
            w[I[f'{b}.y']] += s * q[0]; w[I[f'{b}.x']] += s * q[1]
        return w
    q = least_squares(lambda q: np.array(head_dir(put(q))) - (0.70 * yaw, 0.62 * pitch), [0.0, 0.0], diff_step=1e-2).x
    return of(np.concatenate([put(q), k.face, (0.27 * yaw, 0.34 * pitch), k.fist, k.left]))


def root_by(v, d):
    for c, q in zip('xyz', REST['root'][:3, :3].T @ np.asarray(d, float)):
        v[I[f'root@.{c}']] += q


def glass(v, w0=None):
    """The middle of his fist, the way the handle points and the glass's width, the glass being fixed in his hand:
    w0 is its width in the hand's own frame (None: taken flat to the viewer from this pose)."""
    P = pose(*T.unpack(v)); at, d = T.wand_of(P, joints_posed(P)); M = (P['hand.R'] @ np.linalg.inv(REST['hand.R']))[:3, :3]
    if w0 is None:
        return M.T @ T.A.unit(np.array([-d[2], 0.0, d[0]]))
    return at, d, M @ w0


def tipping(a, b, n):
    """The arm from a to b in n steps, turning the glass over: up, toward the viewer, and down. Its joints go from one
    hold to the other by smooth curves, and those are bent just enough that the glass passes beside him, not over his face."""
    ix = ARM['R'][2:]; w0 = glass(b.v); us = np.arange(1, n) / n; lo, hi = T.LO[ix], T.HI[ix]
    edge = np.array([[x, y] for x in (-1.0, -0.5, 0.0, 0.5, 1.0) for y in (0.0, 1.0)]) * (T.WAND.LENS[0], 2 * T.WAND.LENS[1])
    S = np.sin(np.pi * np.outer(us, (1, 2, 3)))
    ends = [glass(k.v, w0) for k in (a, b)]

    def arms(q):
        return [mix(a, b, u).v[ix] + S[i] @ q.reshape(3, -1) for i, u in enumerate(us)]

    def res(q):
        r, at, way = [], [ends[0][0]], [ends[0][1]]
        for u, x, t in zip(us, arms(q), (np.arange(1, n) / n)):
            v = mix(a, b, u).v; v[ix] = x
            r += [0.3 * np.maximum(0, x - hi + 2), 0.3 * np.maximum(0, lo + 2 - x), 4.0 * np.array(T.arm_roll(T.unpack(v)[0]))]
            c, d, w = glass(v, w0); at.append(c); way.append(d)
            p = c + (T.WAND.REACH0 - T.WAND.LENS[1]) * d + edge[:, :1] * w + edge[:, 1:] * d      # all round the glass
            z = p[:, 2] - T.ZS
            r += [2.5 * np.maximum(0, p[:, 0] + 1.0) * (z > 0.9),                                  # his head's edge
                  0.8 * (c - (ends[0][0] * (1 - t) + ends[1][0] * t))]
        at.append(ends[1][0]); way.append(ends[1][1])
        r += [20.0 * np.diff(at, 2, axis=0).ravel(), 10.0 * np.diff(way, 2, axis=0).ravel(), 0.006 * q]
        return np.concatenate(r)
    q = least_squares(res, np.zeros(3 * len(ix)), x_scale=20.0, diff_step=1e-3, max_nfev=25)
    out = []
    for i, (u, x) in enumerate(zip(us, arms(q.x))):
        k = mix(a, b, u); k.v[ix] = np.clip(x, lo, hi); out.append(k)
    return out, w0, q


def walking(base, sg, f):
    """Frame f of 24: two steps. His feet are never seen: the rise and fall, the turn of the hips against the shoulders, the free arm, the glass carried level."""
    k = of(base.all()); v = k.v; p = 2 * math.pi * f / (2 * STEP)
    up = -0.030 * math.cos(2 * p) - 0.008
    root_by(v, [0.020 * math.sin(p), 0.0, up])
    for n, a in (('hips.y', 6.0 * math.sin(p)), ('chest.y', -8.0 * math.sin(p)), ('hips.z', 1.8 * math.sin(p)), ('chest.z', -1.4 * math.sin(p)),
                 ('spine.x', 1.0 * math.cos(2 * p + 0.6)), ('neck.x', -1.2 * math.cos(2 * p + 0.4)), ('head.y', 2.0 * math.sin(p)), ('head.z', 0.8 * sg * math.sin(p - 0.4)),
                 ('ua_x.L', 25.0 * math.sin(p - 0.15) - 4.0)):
        v[I[n]] += a
    v[I['fa_x.L']] = 106.0 - 12.0 * math.sin(p - 0.15)        # the elbow bent, more as it swings back: his forearm stays over the line
    k.fist[0] += 0.015 * math.sin(p); k.fist[2] += 0.6 * up * math.cos(0.3) + 0.004; k.fist[3] += 2.4 * math.sin(p - 0.8)
    k = hold(k, left=False)
    P = pose(*T.unpack(k.v)); k.left = np.concatenate([joints_posed(P)['elbow.L'], T.W.hand_pts(P, 'L').ravel()])
    return k


def pushing(k0, g):
    """At his longest, pushing for a bit more: his trunk and head into it, his hands where they were."""
    k = of(k0.all())
    for q, a in (('chest.z', -1.8), ('chest.x', 2.0), ('spine.x', 2.0), ('neck.x', -3.0), ('head.z', -4.0), ('head.y', -2.0)):
        k.v[I[q]] += a * g
    root_by(k.v, [-0.035 * g, 0.0, -0.045 * g])
    for n, a in (('cheek_L', 0.1), ('squint_L', 0.2), ('squint_R', 0.4), ('brow_in', -0.15)):
        k.face[FACES.index(n)] += a * g
    return hold(k)


def sets():
    """{set: {step: (state, has a blink twin)}}, joins"""
    K = {k['name']: k for k in json.load(open(os.path.join(HERE, 'toolkit_reach_keys.json')))['keys']}
    spec = {k['name']: k for c in R.CHAINS.values() for k in c}
    key = {n: Key(k['v'], [spec[n]['face'].get(c, 0.0) for c in FACES], (0.0, -2.0) if isinstance(spec[n]['eyes'], str) else spec[n]['eyes']) for n, k in K.items()}
    two = lambda i: f'{i:02d}'
    for n in ('r0', 'r1', 'r2', 'r3', 'r4', 'left', 'right'):
        key[n].fist[3] = 0.0                               # the glass level
    out, joins = {}, {}
    reach = through(np.arange(5), [key[f'r{i}'] for i in range(5)])
    path = [hold(reach(4.0 * i / END)) for i in range(END + 1)]
    last = path[END]
    out['path'] = {i: (state(k), 1) for i, k in enumerate(path)}
    out['path'].update({END + i: (state(pushing(last, ease(i / PUSH)), 0.04 + 0.45 * i / PUSH), 1) for i in range(1, PUSH + 1)})
    ready = hold(key['ready'])
    over, w0, _ = tipping(ready, path[0], DOWN)
    out['look'] = {r * len(YAW) + c: (state(turned(ready, y, p), w0=w0), 1) for r, p in enumerate(PITCH) for c, y in enumerate(YAW)}
    for w, yaw in enumerate(WAYS):
        a = turned(ready, yaw, LEVEL); steps = {}
        for i, t in enumerate(over, 1):
            k = mix(a, path[0], i / DOWN); k.v[ARM['R']] = t.v[ARM['R']]; steps[i] = (state(hold(k, right=False), w0=w0), 0)
        out[f'down{w}'] = steps
        joins[f'down{w}'] = ['look_' + two(int(np.argmin(abs(PITCH - LEVEL))) * len(YAW) + int(np.argmin(abs(YAW - yaw)))), 'path_00']
    snap = of(last.all()); snap.fist[3] -= 12.0; snap.fist[2] -= 0.02; snap.face = np.array([R.RELIEF.get(c, 0.0) for c in FACES])
    cock = mix(last, key['cock'], 0.3); cock.fist = key['cock'].fist.copy(); cock.face = key['cock'].face.copy()      # the flick is his wrist's: his body hardly moves
    f = through([0, 1, 2, 3], [last, hold(cock), hold(snap), path[REST_AT]])
    n, go, _ = OPEN
    when = lambda i: ease(i / 7) if i <= 7 else 1 + (0.16, 0.58, 1.0)[i - 8] if i <= go else 2 + ease((i - go) / (n - go))
    out['open'] = {i: (state(hold(f(when(i)))), 0) for i in range(1, n)}; joins['open'] = [f'path_{END}', f'path_{two(REST_AT)}']
    f = through([0, 1, 2], [path[0], key['up'], path[0]])
    n, go, _ = SHUT
    when = lambda i: (0.14, 0.46, 0.84, 1.0)[i - 1] if i <= go else 1 + ease((i - go) / (n - go))
    out['shut'] = {i: (state(hold(f(when(i)))), 0) for i in range(1, n)}; joins['shut'] = ['path_00', 'path_00']
    for side, c, sg in (('left', 'L', -1.0), ('right', 'R', 1.0)):
        w = {f: walking(key[side], sg, f) for f in range(-GO, 2 * STEP + TO + 1)}
        out[f'walk{c}'] = {f: (state(w[f]), 0) for f in range(2 * STEP)}
        out[f'go{c}'] = {f: (state(hold(mix(path[0], w[f - GO], ease(f / GO)))), 0) for f in range(1, GO)}; joins[f'go{c}'] = ['path_00', f'walk{c}_00']
        for a in (0, STEP):
            out[f'to{c}{a}'] = {f: (state(hold(mix(w[a + f], path[0], ease(f / TO)))), 0) for f in range(1, TO)}; joins[f'to{c}{a}'] = [f'walk{c}_{two(a)}', 'path_00']
    return out, joins


def main():
    out = sys.argv[1]; f = f'{out}/states.pkl'
    if '--solve' in sys.argv:
        S, J = sets()
        pickle.dump((S, J), open(f, 'wb'))
        steps = dict(down0=DOWN, down1=DOWN, down2=DOWN, open=OPEN[0], shut=SHUT[0], goL=GO, goR=GO, toL0=TO, toR0=TO, **{f'toL{STEP}': TO, f'toR{STEP}': TO})
        json.dump(dict(end=END, push=PUSH, down=DOWN, go=GO, to=TO, step=STEP, open=OPEN, shut=SHUT, yaws=list(map(float, YAW)), pitches=list(map(float, PITCH)), ways=WAYS, level=LEVEL,
                       sets={n: steps.get(n, len(s)) for n, s in S.items()}, joins=J), open(f'{out}/meta.json', 'w'))
        print('fist off at worst', round(max(OFF), 1), 'cm;', sum(o > 1 for o in OFF), 'of', len(OFF), 'over 1 cm')
        print({n: len(s) for n, s in S.items()}, sum(len(s) for s in S.values())); return
    from toolkit_sprite import Sprite, BOX
    S, _ = pickle.load(open(f, 'rb'))
    J = [(n, i, st, b) for n, s in S.items() for i, (st, t) in s.items() for b in range(1 + t)]
    first, step = int(sys.argv[2]), int(sys.argv[3])
    px = float(sys.argv[sys.argv.index('--px') + 1]) if '--px' in sys.argv else 132.0
    only = sys.argv[sys.argv.index('--only') + 1].split(',') if '--only' in sys.argv else None
    if only:
        J = [q for q in J if q[0] in only]
    sp, rec = Sprite(px), {}
    for n, i, st, b in J[first::step]:
        im = sp.draw(dict(st, blink=1.0) if b else st)
        nm = f"{n}_{i:02d}{'b' if b else ''}"
        im.save(f'{out}/{nm}.png', compress_level=1)
        rec[nm] = dict(hold=sp.anchor(st))
    json.dump(dict(px=px, frames=rec), open(f"{out}/part_{'_'.join(only or ['all'])[:40]}_{first}.json", 'w'))


if __name__ == '__main__':
    main()
