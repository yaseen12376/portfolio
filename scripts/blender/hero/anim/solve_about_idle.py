"""The About idles: short moves ("bouts"), as the Work idle's are
(solve_work_idle.py), on the two frames the act goes between.

Before the act, all starting and ending on its first frame (he sizes the
crooked word up, a hand at his chin):
  think  120   he strokes his chin and reads along the word, then a glance at
               you: you see it too?
  tilt   112   is it the word, or is it me? the head tips one way, the other

After it, on its last frame (he leans on the "m", legs crossed):
  easy   100   his weight sinks into the lean, the crossed foot taps
  pat    120   he looks at the word and pats it twice; a nod; back to you
  check  112   one eye narrowed along the line: still level; pleased
  cards  132   he looks over at the four proofs, reads one, another; back to you

The moves are written down as curves (where the head looks, how the chest
breathes, where the weight goes); the neck and head are fitted to the look,
then the whole body, every frame of a bout at once, by the act's own solver
(inbetween_about_act.py), so the feet stay put, the hand stays on the word,
the other on his waist, and the chin-hand goes wherever the chin goes.

usage: python solve_about_idle.py [about_idle.json] [--only think,pat] [--plan]
"""
import os, sys, json, math, time
for _v in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'NUMBA_NUM_THREADS'):
    os.environ.setdefault(_v, '1')
import numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation as Rot
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import inbetween_about_act as I  # noqa: E402
from rigfk import pose, joints_posed, REST  # noqa: E402

B, W, A, K, SA, SI, IW = I.B, I.W, I.A, I.K, I.SA, I.SI, I.IW
F_, go, breath = I.F_, SI.go, SI.breath
tb = SI.there_back
X_ACT = np.load(os.path.join(HERE, 'about_act_x.npz'))['x']
ACT = json.load(open(os.path.join(HERE, 'about_act.json')))['frames']


class Hub:
    """A frame of the act the bouts start from and come back to."""

    def __init__(self, f, word):
        self.v, self.st, self.word = X_ACT[f].copy(), ACT[f], word
        self.P, self.j = I.fk(self.v)
        self.look = IW.headlook(self.P)
        self.feet = {s: I.foot_spec(self.P, s) for s in 'LR'}
        self.rot, self.loc = B.unpack(self.v)
        self.gaze = F_(self.st['gaze_at'])
        self.face, self.lid = self.st['face'], self.st['blink']
        self.hand = {s: self.st[f'hand_{s}'] for s in 'LR'}
        self.pts = {s: W.hand_pts(self.P, s) for s in 'LR'}
        M = self.P['head'] @ np.linalg.inv(REST['head'])
        self.eye = M[:3, :3] @ SI.EYE0 + M[:3, 3]
        self.angles = self.eye_angles(self.P, self.gaze)

    def at(self, az, pitch):
        """A point that way from his eyes, degrees on the page: 0 = you, minus = the word's side."""
        return self.eye + 6.0 * W.look_dir(az, pitch)

    @staticmethod
    def eye_angles(P, g):
        M = P['head'] @ np.linalg.inv(REST['head'])
        v = M[:3, :3].T @ (g - M[:3, 3]) - SI.EYE0
        v /= np.linalg.norm(v)
        return math.degrees(math.atan2(v[0], -v[1])), math.degrees(math.asin(v[2]))


SIZE, LEAN = Hub(0, 9.0), Hub(len(X_ACT) - 1, 0.0)
CAM = F_(SA.CAM)
g0 = lambda az, p: F_(I.gaze_point(SIZE.rot, SIZE.loc, az, p))
S_, M_, COMMA = g0(-27, -7), g0(-18, -11), g0(-12, -13)             # along the hanging word
THE_M, ALONG = LEAN.at(-50, -24), LEAN.at(-56, -12)                # his hand on the "m"; the word, end on
TOP, TOP2, LOW = LEAN.at(50, 1), LEAN.at(58, 0), LEAN.at(50, -15)      # the proofs
TEXT = LEAN.at(-6, -24)                                            # the lines under the headline


# ------------------------------------------------------------------- bouts
# look: degrees added to where the head points (aside, up, roll); body: to the joints;
# sway: the pelvis; tap: the crossed foot; pat: the hand off the word, 0..1
def mix(f, g, w):
    return SI.mixf(f, g, w)


def b_think(t):
    read, you = tb(t, 12, 12, 50, 10), tb(t, 55, 14, 84, 22)
    along = go(t, 18, 30, 1.0) * read
    st = sum(tb(t, a, 5, a + 5, 6) for a in (17, 30, 43))
    look = F_((-4.0 * read + 8.0 * along + 21.0 * you, -1.0 * read + 0.5 * you, 2.0 * read + 6.0 * you))
    look[1] -= 3.0 * tb(t, 70, 5, 76, 8)
    f = mix(SIZE.face, dict(SIZE.face, brow_up_L=0.75, brow_up_R=0.95, brow_in=0.0, smile_L=0.75, smile_R=0.35, cheek_L=0.5, cheek_R=0.3), tb(t, 58, 8, 84, 16))
    return dict(breath=breath(t, [(-2, 26, 30, 1.0), (58, 22, 34, 0.8)]), look=look, chin=st, sway=F_((0.035 * you, 0, 0)), body={'chest.y': 3.0 * you, 'chest.z': 1.0 * you},
                eyes=[(9, S_, 3), (18, COMMA, 28), (53, CAM, 3), (85, SIZE.gaze, 3)], blinks=(52, 85), face=f)


def b_tilt(t):
    a, b = tb(t, 13, 17, 45, 17), tb(t, 47, 18, 80, 24)
    look = F_((2.0 * a - 1.0 * b, -1.0 * a + 1.5 * b, 21.0 * a - 9.0 * b))
    f = mix(SIZE.face, dict(SIZE.face, brow_up_L=0.85, brow_up_R=0.2, squint_R=0.45, smile_L=0.2), tb(t, 16, 10, 44, 10))
    f = mix(f, dict(SIZE.face, brow_up_L=0.25, brow_up_R=1.0, squint_L=0.45, smile_L=0.6, smile_R=0.1), tb(t, 50, 10, 82, 18))
    return dict(breath=breath(t, [(0, 28, 30, 0.9), (62, 18, 28, 0.7)]), look=look, sway=F_((-0.075 * a + 0.055 * b, 0, -0.010 * (a + b))), body={'chest.z': 3.4 * a - 2.0 * b, 'spine.z': 1.6 * a - 1.2 * b, 'hips.z': -1.8 * a + 1.2 * b},
                eyes=[(9, M_, 3), (34, S_, 3), (57, COMMA, 3), (72, M_, 3), (86, SIZE.gaze, 2)], blinks=(47, 86), face=f)


def b_easy(t):
    s = tb(t, 16, 24, 60, 32)
    tap = sum(tb(t, a, 3, a + 3, 4) for a in (30, 38, 46, 54))
    look = F_((-3.0 * s, -2.0 * s, 3.5 * tb(t, 20, 26, 62, 32)))
    f = mix(LEAN.face, dict(LEAN.face, close=0.7, smile_L=0.85, smile_R=0.7, squint_L=0.3, squint_R=0.25), s)
    return dict(breath=breath(t, [(0, 24, 32, 1.2), (60, 16, 22, 0.5)]), look=look, sway=F_((-0.050 * s, 0, -0.030 * s)), body={'chest.x': 1.0 * s, 'hips.z': 1.0 * s}, tap=tap,
                eyes=[(22, TEXT, 3), (62, CAM, 3)], blinks=(22, 61), face=f)


def b_pat(t):
    w = tb(t, 12, 18, 70, 22)
    up = 1.0 * tb(t, 29, 6, 36, 4) + 0.75 * tb(t, 42, 5, 47, 4)
    nod = tb(t, 56, 5, 61, 7)
    look = F_((-31.0 * w, -4.0 * w - 4.0 * nod, -5.0 * w + 4.0 * tb(t, 74, 18, 92, 22)))
    f = mix(LEAN.face, dict(LEAN.face, close=0.5, smile_L=1.05, smile_R=0.95, brow_up_L=0.6, brow_up_R=0.55), tb(t, 28, 10, 98, 18))
    fl = tb(t, 80, 5, 88, 10)
    f['brow_up_L'] = f.get('brow_up_L', 0) + 0.45 * fl; f['brow_up_R'] = f.get('brow_up_R', 0) + 0.45 * fl
    return dict(breath=breath(t, [(0, 28, 34, 0.8), (66, 22, 28, 0.9)]), look=look, sway=F_((-0.030 * w, 0, 0.0)), pat=up,
                eyes=[(9, THE_M, 3), (71, CAM, 3)], blinks=(10, 50, 71), face=f)


def b_check(t):
    w, r = tb(t, 12, 18, 68, 22), tb(t, 18, 18, 60, 18)
    nod = tb(t, 61, 5, 66, 7)
    look = F_((-34.0 * w, 1.0 * w - 4.0 * nod, -5.0 * w - 5.0 * r))
    f = mix(LEAN.face, dict(LEAN.face, close=0.9, jaw=0.0, smile_L=0.15, smile_R=0.05, cheek_L=0.2, cheek_R=0.9, squint_L=0.2, squint_R=1.15, brow_up_L=0.9, brow_up_R=0.0, brow_joy_L=0.4, brow_joy_R=0.0), tb(t, 20, 10, 54, 9))
    f = mix(f, dict(LEAN.face, smile_L=1.1, smile_R=1.0, brow_up_L=0.65, brow_up_R=0.7), tb(t, 62, 10, 92, 18))
    return dict(breath=breath(t, [(0, 24, 40, 0.8), (66, 18, 26, 0.7)]), look=look, sway=F_((-0.030 * w - 0.02 * r, 0, -0.025 * r)),
                eyes=[(9, ALONG, 3), (69, CAM, 3)], blinks=(10, 69), face=f)


def b_cards(t):
    w = tb(t, 12, 20, 86, 24)
    low = tb(t, 56, 10, 84, 14)
    nod = tb(t, 104, 5, 109, 8)
    look = F_((32.0 * w, 1.0 * w - 8.0 * low - 4.0 * nod, -10.0 * w + 2.0 * low))
    f = mix(LEAN.face, dict(LEAN.face, close=0.2, jaw=0.35, smile_L=0.75, smile_R=0.65, brow_up_L=0.95, brow_up_R=0.9, squint_L=0.0, squint_R=0.0), tb(t, 22, 9, 84, 14))
    return dict(breath=breath(t, [(0, 30, 36, 0.9), (70, 24, 32, 0.9)]), look=look, sway=F_((0.030 * w, 0, 0)), body={'chest.y': 5.0 * w, 'spine.y': 1.5 * w},
                eyes=[(9, TOP, 3), (40, TOP2, 3), (54, LOW, 3), (86, CAM, 3)], blinks=(10, 54, 86), face=f)


BOUTS = [('think', 120, SIZE, b_think), ('tilt', 112, SIZE, b_tilt), ('easy', 100, LEAN, b_easy), ('pat', 120, LEAN, b_pat), ('check', 112, LEAN, b_check), ('cards', 132, LEAN, b_cards)]


# -------------------------------------------------------------------- plan
NECK = [B.IDX[f'{b}.{a}'] for b in ('neck', 'head') for a in 'xyz']


def aim_head(v, look, x0):
    """The neck and head that make him look there, sharing the turn."""
    u = v.copy()
    w = W.look_dir(*look[:2]); side = A.unit(np.cross(w, [0, 0, 1.0])); a = math.radians(look[2])
    up = math.cos(a) * np.cross(side, w) + math.sin(a) * side

    def res(x):
        u[NECK] = x
        M = (pose(*B.unpack(u))['head'] @ np.linalg.inv(REST['head']))[:3, :3]
        return np.concatenate([20 * (M @ F_((0, -1.0, 0)) - w), 20 * (M @ F_((0, 0, 1.0)) - up), F_((0.030, 0.030, 0.034, 0.016, 0.016, 0.018)) * (x - v[NECK])])
    u[NECK] = least_squares(res, x0, x_scale=10.0).x
    return u


def carry(P0, P, bone, pts):
    M = P[bone] @ np.linalg.inv(P0[bone])
    return pts @ M[:3, :3].T + M[:3, 3]


def plan(n, hub, fn):
    X, F, sts = [], [], []
    x = hub.v[NECK].copy()
    base = fn(0)
    for t in range(n):
        st, lag = fn(t), fn(max(0, t - 2))
        v = hub.v.copy()
        br = st['breath'] - base['breath']
        for k, d in lag.get('body', {}).items():
            v[B.IDX[k]] += d
        v[B.IDX['chest.x']] -= 1.5 * br; v[B.IDX['spine.x']] -= 0.5 * br
        look = hub.look + st['look'] + F_((0, 0.35 * br, 0))
        v = aim_head(v, look, x); x = v[NECK].copy()
        P = pose(*B.unpack(v))
        pel = hub.j['pelvis'] + st['sway'] + F_((0, 0, 0.006 * br))
        shift = pel - joints_posed(P)['pelvis']
        goal, hw = {}, {}
        for s in 'LR':
            if hub is SIZE and s == 'R':                           # at his chin: wherever it goes, and stroking down it
                q = carry(hub.P, P, 'head', hub.pts[s]) + shift
                M = (P['head'] @ np.linalg.inv(REST['head']))[:3, :3]
                q = q + M @ F_((0.0, -0.030, -0.085)) * st.get('chin', 0.0)
                hw[s] = 45.0
            elif hub is LEAN and s == 'R':                         # on the "m"; a pat lifts it off and puts it back
                u = st.get('pat', 0.0)
                q = hub.pts[s]
                q = Rot.from_rotvec(F_((math.radians(-16.0 * u), 0, 0))).apply(q - q[0]) + q[0] + F_((0.02, 0.0, 0.17)) * u
                hw[s] = 62.0 - 45.0 * u                             # (in the air it only has to be about there)
            else:                                                   # on his waist
                q = carry(hub.P, P, 'spine', hub.pts[s]) + shift
                hw[s] = 45.0
            goal[s] = q
        feet = {s: hub.feet[s].copy() for s in 'LR'}
        if st.get('tap'):
            feet['R'][2] += 0.11 * st['tap']; feet['R'][4] -= 0.05 * st['tap']
        F.append(dict(t=t, word=hub.word, goal=goal, hw=hw, hand=hub.hand, look=look, pelvis=pel, feet=feet, near=0.0, palms=0.0, lean=0.0))
        X.append(v); sts.append(st)
    return np.array(X), F, sts


REACH = (21.0, 14.0, 26.0)


def eyes(P, hub, t, keys):
    """His eyes at frame t: the point, held within what eyes can reach, and the lids that go with it."""
    g = hub.gaze.copy()
    for a, tg, n in keys:
        if t >= a:
            u = min(1.0, (t - a + 1) / n)
            g = g + (tg - g) * (I.ease(u) if n > 4 else u)
    az, p = hub.eye_angles(P, g)
    a2, p2 = min(max(az, -REACH[0]), REACH[0]), min(max(p, -REACH[1]), REACH[2])
    if (a2, p2) != (az, p):
        M = P['head'] @ np.linalg.inv(REST['head'])
        ar, pr = math.radians(a2), math.radians(p2)
        g = M[:3, :3] @ (SI.EYE0 + 6.0 * F_((math.sin(ar) * math.cos(pr), -math.cos(ar) * math.cos(pr), math.sin(pr)))) + M[:3, 3]
    return g, float(np.clip(hub.lid - 0.010 * (p2 - hub.angles[1]), 0.02, 0.34)), a2, p2


def frames(X, F, sts, hub):
    out, ang = [], []
    for t, (v, f, st) in enumerate(zip(X, F, sts)):
        rot, loc = B.unpack(v)
        P = pose(rot, loc)
        for s in 'LR':                                              # the toes as the act's hub has them
            b = hub.st['rot'].get(f'toe.{s}')
            if b:
                rot[f'toe.{s}'] = tuple(c * (1 - min(1.0, 1.5 * st.get('tap', 0.0))) for c in b) if s == 'R' else tuple(b)
        g, lid, az, p = eyes(P, hub, t, st['eyes'])
        ang.append((az, p))
        out.append(dict(f=t, word=hub.word, rot={b: [round(float(c), 4) for c in e] for b, e in rot.items()}, loc={b: [round(float(c), 5) for c in e] for b, e in loc.items()},
                        gaze_at=[round(float(c), 4) for c in g], blink=round(max(lid, SI.blink_at(t, st['blinks'])), 4), face={k: round(float(q), 4) for k, q in st['face'].items()}, hand_R=hub.hand['R'], hand_L=hub.hand['L']))
    return out, np.array(ang)


# ------------------------------------------------------------------ checks
def check(name, X, F, sts, hub, ang):
    n, sk = len(X), B.skin()
    Ps = [pose(*B.unpack(v)) for v in X]; J = [joints_posed(p) for p in Ps]
    off = {s: max((np.abs(W.hand_pts(p, s) - f['goal'][s]).max() * 100, f['t']) for p, f in zip(Ps, F)) for s in 'LR'}
    ft = {s: max((np.abs(A.feet_world(p)[s][1] - f['feet'][s][:3]).max() * 100, f['t']) for p, f in zip(Ps, F)) for s in 'LR'}
    M = [p['head'] @ np.linalg.inv(REST['head']) for p in Ps]
    nose = np.array([m[:3, :3] @ F_((0, -0.75, -0.2)) + m[:3, 3] for m in M])
    ring = lambda a: np.vstack([a, a[:1]])
    d1 = np.diff(ring(nose), axis=0); d2 = np.diff(d1, axis=0); a = np.linalg.norm(d2, axis=1)
    zig = int((((d2[1:] * d2[:-1]).sum(1) < 0) & (np.minimum(a[1:], a[:-1]) > 0.004)).sum())
    body = min(B.word_gap(q.at(p), f['word']).min() for p, f in zip(Ps[::4], F[::4]) for q in sk.body + [sk.slv['L'], sk.slv['R']]) * 100
    neck = []
    for p in Ps[::2]:
        for q in RIM():
            neck.append(-I.neck_sdf(I.deform_inv(p, 'neck', q.at(p))).min() * 100)
    ends = max(np.abs(X[0] - hub.v).max(), np.abs(X[-1] - hub.v).max())
    print(f'{name:6s} {n:3d} f | hands off (cm) L {off["L"][0]:.2f}@{off["L"][1]} R {off["R"][0]:.2f}@{off["R"][1]} | feet L {ft["L"][0]:.2f} R {ft["R"][0]:.2f} | head travels {np.linalg.norm(nose - nose[0], axis=1).max() * 100:.0f}, '
          f'peak accel {a.max() * 100:.2f}, zig-zags {zig} | body to word {body:.1f} | neck past collar {max(neck):.2f} | ends off the hub {ends:.4f} deg | eyes az {ang[:, 0].min():+.0f}..{ang[:, 0].max():+.0f} pitch {ang[:, 1].min():+.0f}..{ang[:, 1].max():+.0f}', flush=True)


_rim = []


def RIM():
    if not _rim:
        z = np.load(os.path.join(K.CACHE, 'sweater_body_0.006_a_c661a2ca.npz'))['v'].astype(float)
        r = z[(z[:, 2] > -1.14) & (np.hypot(z[:, 0] / 0.44, (z[:, 1] + 0.07) / 0.40) < 1.15)][::6]
        _rim.extend(K.Part(r, r, W.RG.WEIGHTS['sweater_body'], s) for s in 'LR')
    return _rim


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    only = args.pop(args.index(next(a for a in args if ',' in a or a in dict((b[0], 1) for b in BOUTS)))).split(',') if '--only' in sys.argv else None
    dst = args[0] if args else os.path.join(HERE, 'about_idle.json')
    old = json.load(open(dst)) if os.path.exists(dst) else dict(moves={})
    moves = old.get('moves', {})
    from multiprocessing import Pool
    with Pool(7, initializer=I._init) as pool:
        for name, n, hub, fn in BOUTS:
            if only and name not in only:
                continue
            t0 = time.time()
            X, F, sts = plan(n, hub, fn)
            if '--plan' not in sys.argv:
                X, _ = IW.solve(X, F, 8, pool)
            fr, ang = frames(X, F, sts, hub)
            check(name, X, F, sts, hub, ang)
            moves[name] = dict(hub='size' if hub is SIZE else 'lean', frames=fr)
            json.dump(dict(fps=24, moves=moves), open(dst, 'w'))
            print(f'  {time.time() - t0:.0f}s', flush=True)
    print('wrote', dst, {k: len(m['frames']) for k, m in moves.items()})


if __name__ == '__main__':
    main()
