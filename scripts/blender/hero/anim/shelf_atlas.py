"""Every place he can be in on the collection's shelf, as frames, from the solved
poses (solve_shelf.py -> shelf_keys.json). He rests in the gaps between the
jars, facing the one on his left (L) or on his right (R), his hands behind his
back, and everything begins and ends there:

  turn            from L round to R, past you; backwards, from R to L (30 a second)
  youL, youR      from L or R: he looks round at you                  (30)
  idleL, idleR    at rest, breathing: from L or R, round to it again  (10)
  goR walkR stopR, goL walkL stopL   shelf_walk.py                    (60)
  <project>.in    from L or R to what he does at that jar             (30; also backwards: he lets go)
  <project>.do    what he does there: from the last of `in`, and back to it (30)

(30 and 60, for a screen shows each of those frames as long as the next.)

Nothing of him starts or arrives all at once (into): his eyes go first, his
head after them; his weight goes over the foot that stays before the other
leaves the floor; he winds up a little and goes a little too far and comes
back; his arm follows his shoulder, his hand his arm. What he does at a jar
(ACTS) has a reason, a beat in which he takes it in, and an end.

His real hair (the solver has clay's) hangs over his eyes from the side, and
from above when he bows: the shelf's camera sees him from both. So wherever he
is turned far his face comes round toward the viewer and up a little, as an
actor would do it, and his eyes go on looking where they did (faced).

Where a hand holds something it is held there in every frame: to the glass (and
moved over it as over a glass), to his waist, to his own chin.

usage: python shelf_atlas.py <outdir> --solve [--only set,set]   (the poses: states.pkl, meta.json)
       python shelf_atlas.py <outdir> --states                   (only his face and the notes again, from what is solved)
       python shelf_atlas.py <outdir> <first> <step> [--px 67] [--only set,set]   (the pictures)"""
import os, sys, json, math, pickle, time
import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.optimize import least_squares
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import shelf_rig as X  # noqa: E402
import solve_shelf as E  # noqa: E402
import shelf_walk as G  # noqa: E402
from shelf_rig import B, A, W, CC, SK, IDX as I, ZS, pose, joints_posed, REST, unpack  # noqa: E402
from eye_aim import gaze_point  # noqa: E402
import figure as FG  # noqa: E402

FACES = ('close', 'smile_L', 'smile_R', 'cheek_L', 'cheek_R', 'squint_L', 'squint_R', 'brow_up_L', 'brow_up_R', 'brow_joy_L', 'brow_joy_R', 'brow_in')
LID = 0.04; JOBS = int(os.environ.get('JOBS', 5))
ease = G.ease
span = lambda u, a, b: ease((u - a) / (b - a))
two = lambda i: f'{i:02d}'
HEAD = [i for n, i in I.items() if n[:4] in ('neck', 'head')]
TRUNK = [i for i in G.CENTRE if i not in HEAD]; CHEST = [i for n, i in I.items() if n[:5] in ('chest', 'spine')]
ARM_BONES = {s: [f'{b}.{s}' for b in ('clavicle', 'upper_arm', 'forearm', 'hand')] for s in 'LR'}


class Key:
    """A pose: joints, face, eyes in his head, how far they are on yours, lids, his hands' shapes."""
    def __init__(self, v, face, eyes=(0.0, 0.0), cam=0.0, lid=LID, hand=None):
        self.v = np.array(v, float); self.face = np.array([face.get(c, 0.0) for c in FACES], float) if isinstance(face, dict) else np.array(face, float)
        self.eyes, self.cam, self.lid, self.hand = np.array(eyes, float), float(cam), float(lid), dict(hand or dict(L='open', R='fist'))

    def copy(self):
        return Key(self.v, self.face, self.eyes, self.cam, self.lid, self.hand)

    def copy_all(self):
        k = self.copy(); k.__dict__.update({n: q for n, q in self.__dict__.items() if n in 'xy'}); return k


EYES = 0.5 * (np.array(FG.eyeball_center(1), float) + np.array(FG.eyeball_center(-1), float))


def at_you(v):
    M = pose(*unpack(v))['head'] @ np.linalg.inv(REST['head']); d = A.unit(M[:3, :3].T @ (np.array(E.CAM) - M[:3, :3] @ EYES - M[:3, 3]))
    return np.array([math.degrees(math.atan2(d[0], -d[1])), math.degrees(math.asin(d[2]))])


def state(k):
    rot, loc = unpack(k.v); P = pose(rot, loc); c = min(1.0, max(0.0, k.cam)); g = k.eyes * (1 - c) + (np.clip(at_you(k.v), (-26, -20), (26, 18)) if c else 0.0) * c
    for s in 'LR':                                      # the toes bend on the floor as the heel comes up
        heel, toe = A.feet_world(P)[s]; b = A.toe_bend(P, s) * (1 - ease((toe[2] - ZS - 0.012) / 0.05))
        if b > 0.05 and heel[2] - toe[2] > 0.02:
            rot[f'toe.{s}'] = (float(b), 0.0, 0.0)
    f = lambda q: {b: tuple(round(float(x), 5) for x in e) for b, e in q.items()}
    return dict(rot=f(rot), loc=f(loc), gaze_at=list(map(float, gaze_point(rot, loc, *g))), face=dict(zip(FACES, (round(float(x), 4) for x in k.face))), blink=round(min(1.0, max(0.0, k.lid)), 4), hand_R=k.hand['R'], hand_L=k.hand['L'])


# ------------------------------------------------------------------- his arms
def arm(v, s, goal=None, near=0.02, kind='open', clear=True, n=18, tol=1e-6):
    """One arm: to where the hand should be (hand_pts' three points), or as near as may be to the pose; out of him and out of the glass."""
    v = v.copy(); ix = G.ARMS[s]; x0 = v[ix].copy(); P0 = pose(*unpack(v)); sk = X.skin(); kind = W.shape(kind)
    if (kind, s) not in sk.hand:
        kind = 'open'
    T = [P0[b] @ np.linalg.inv(REST[b]) for b in ('hips', 'spine', 'chest')]

    def res(q):
        w = v.copy(); w[ix] = q; P = G.again(P0, *unpack(w), ARM_BONES[s]); r = [near * (q - x0)]
        if goal is not None:
            r.append(40.0 * (W.hand_pts(P, s) - goal).ravel())
        if clear:
            h, sl = sk.hand[kind, s].at(P)[::2], sk.slv[s].at(P)[::2]
            r.append(25.0 * np.maximum(0.0, 0.010 - CC.torso_sdf(CC.to_rest(h, P, ['hips', 'spine', 'chest']))))
            r.append(25.0 * CC.depth(CC.torso_sdf(CC.to_rest(sl, P, ['hips', 'spine', 'chest'])) - 0.008, sk.torso0[s][::2]))
            for Y in (h, sl):
                r.append(20.0 * np.maximum(0.0, 0.008 - CC.head_sdf(CC.to_rest(Y, P, ['head'])))); r.append(25.0 * np.maximum(0.0, (0.000 if goal is not None else 0.004) - X.jar_gap(Y)))
        return np.concatenate([np.ravel(a) for a in r])
    lo, hi = B.LO[ix], B.HI[ix]
    q = least_squares(res, np.clip(x0, lo + 1e-3, hi - 1e-3), bounds=(lo, hi), diff_step=1e-4, x_scale=20.0, max_nfev=n, ftol=tol, xtol=tol); v[ix] = q.x
    off = 0.0 if goal is None else float(np.abs(W.hand_pts(G.again(P0, *unpack(v), ARM_BONES[s]), s) - goal).max() * 100)
    return v, off


def evened(V, s, kinds, goals=None, every=2, loop=False, near=0.02, spread=(1.5, 1.1, 0.8), last=None):
    """One arm through a whole movement (V: its poses, in order), out of him and out of the glass, or held to its goals: the way
    it has to give is found at every few frames, evened out over them, found again from there, and so on, then drawn through:
    one clean path, where frame by frame each would give a little differently (he'd twitch). loop: the last is the first again."""
    from scipy.interpolate import CubicSpline
    ix = G.ARMS[s]; n = len(V) - 1; m = max(4, round(n / every)); at = [int(round(i * n / m)) for i in range(m + 1)]; ref = np.array([v[ix] for v in V]); d = np.zeros((m + 1, 9)); lo, hi = B.LO[ix] + 1e-3, B.HI[ix] - 1e-3

    def even(d, w):
        k = np.exp(-0.5 * (np.arange(-4, 5) / w) ** 2); k /= k.sum()
        if loop:
            q = np.concatenate([d[-5:-1], d, d[1:5]]); out = np.array([np.convolve(q[:, j], k, 'valid') for j in range(9)]).T; out[-1] = out[0]; return out
        x = np.concatenate([np.zeros((4, 9)) + d[0], d, np.zeros((4, 9)) + d[-1]]); out = np.array([np.convolve(x[:, j], k, 'valid') for j in range(9)]).T; e = np.array([ease(min(i, m - i) / 3.0) for i in range(m + 1)])[:, None]; return d[0] * (1 - e) + out * e if goals is None else out
    for w in (*spread, last):
        for i, f in enumerate(at):
            if loop and i == m:
                d[i] = d[0]; continue
            if not loop and goals is None and i in (0, m):
                continue                                # (a pose he was solved into: it stays)
            v = V[f].copy(); v[ix] = np.clip(ref[f] + d[i], lo, hi); d[i] = arm(v, s, None if goals is None else goals[f], near=near, kind=kinds[f], n=12 if w == spread[0] else 8, tol=1e-4)[0][ix] - ref[f]
        if w:
            d = even(d, w)
    way = CubicSpline(at, d, bc_type='periodic' if loop else 'clamped' if goals is None else 'not-a-knot')(np.arange(n + 1)); out, off = [], 0.0
    for f in range(n + 1):
        v = V[f].copy(); v[ix] = np.clip(ref[f] + way[f], lo, hi)
        if goals is not None:                           # (to the very spot, from a path that's even)
            v, o = arm(v, s, goals[f], near=0.03, kind=kinds[f], n=12, tol=1e-6); off = max(off, o)
        out.append(v[ix])
    return np.array(out), off


def shapes(a, b, n, f0, f1):
    """A hand going from one shape to another between frames f0 and f1."""
    if a == b:
        return [a] * (n + 1)
    end = b
    if f'{a}_{end}1' in W.BD.HAND_MIX:
        seq = [a] + [f'{a}_{end}{i}' for i in (1, 2, 3)] + [end]
    elif f'{end}_{a}1' in W.BD.HAND_MIX:
        seq = [a] + [f'{end}_{a}{i}' for i in (3, 2, 1)] + [end]
    else:
        raise SystemExit(f'no way from {a} to {b}')
    return [seq[int(round(min(1.0, max(0.0, (f - f0) / (f1 - f0))) * (len(seq) - 1)))] for f in range(n + 1)]


# --------------------------------------------------------- from one to another
def moved(u, a, b, wind=0.0, past=0.0, at=0.70):
    """How far along something is that goes from a to b (of 0..1): first back a little (wind), then a little too far (past: there at `at` of its way), then there."""
    from scipy.interpolate import CubicSpline
    x = (u - a) / (b - a)
    if x <= 0 or x >= 1:
        return float(x >= 1)
    k = [(0, 0.0)] + ([(0.16, -wind)] if wind else []) + ([(at, 1 + past)] if past else []) + [(1, 1.0)]
    if len(k) == 2:
        return G.smooth(x) * 0.5 + 0.5 * ease(x)
    return float(CubicSpline(*zip(*k), bc_type='clamped')(x))


def settled(low, ends=True):
    """How far his hips come down in each frame, from how far they must (shelf_walk.reach): evenly, and not at all at either end."""
    low = np.array(low, float); n = len(low) - 1; t = np.linspace(0, 1, n + 1)
    low = np.minimum(0.0, low - (low[0] * (1 - t) ** 3 + low[-1] * t ** 3)) if ends else low
    near = np.array([low[max(0, i - 2):i + 3].min() for i in range(n + 1)]); w = np.exp(-0.5 * (np.arange(-6, 7) / 2.0) ** 2); w /= w.sum()
    near = np.convolve(np.pad(near, 6, 'edge'), w, 'valid'); return near * np.clip(np.minimum(t, 1 - t) * n / 3.0, 0, 1)


def into(a, b, n, order='LR', head=(0.02, 0.74), trunk=(0.08, 0.94), arms=(0.14, 1.0), feet=((0.11, 0.50), (0.44, 0.87)), up=0.06, hand=(0.30, 0.80), via=None, stiff=0.02, hold=(), wind=0.045, past=0.04, cam=0.0, calm={}):
    """The frames 1..n from key a to key b; `order`: the foot that moves first; `hold`: hands that arrive on something, and don't go past it; `cam`: how much he looks at you on the way."""
    F = {s: (G.foot_of(a.v, s), G.foot_of(b.v, s)) for s in 'LR'}; T = {}; go = {}
    for s in 'LR':
        p, q = F[s]; w = feet[order.index(s)]; still = np.abs(q[:2] - p[:2]).max() < 0.035 and abs(q[3] - p[3]) < 6 and abs(q[4] - p[4]) < 0.03; go[s] = not still
        x = [min(1.0, max(0.0, (f / n - w[0]) / (w[1] - w[0]))) for f in range(n + 1)]
        T[s] = [p + (q - p) * ease(f / n) if still else p + (q - p) * G.smooth(x[f]) ** 1.0 + np.array([0, 0, up, 0, 0]) * math.sin(math.pi * x[f]) ** 1.5 + np.array([0, 0, 0, 0, 0.11]) * math.sin(math.pi * x[f] ** 0.72) ** 1.8 for f in range(n + 1)]      # (its heel comes up first)
    sh = {s: shapes(a.hand[s], b.hand[s], n, hand[0] * n, hand[1] * n) for s in 'LR'}; out, off, prev = {}, 0.0, a.v
    pa, pb = (joints_posed(pose(*unpack(k.v)))['pelvis'] for k in (a, b)); d = b.v - a.v; B_ = []; low = []
    for f in range(n + 1):
        u = f / n; v = a.v.copy(); wt, wh = moved(u, *trunk, wind, past), moved(u, *head, 0.0, 1.2 * past, 0.66)
        late = moved(u, trunk[0] + 0.05, 1.0, 0.6 * wind, 1.2 * past)
        for i in TRUNK:                                 # his hips lead, his chest comes after them
            v[i] += d[i] * (late if i in CHEST else wt)
        v[HEAD] += d[HEAD] * wh; v[I['chest.x']] -= 2.2 * math.sin(math.pi * min(1.0, u / 0.8)) ** 2      # (he breathes in for it)
        for s in 'LR':
            p = 0.0 if s in hold else past; ix = G.ARMS[s]; a0, a1 = arms
            w = [moved(u, a0, a1 - 0.10, 0.5 * wind, p)] * 2 + [moved(u, a0 + 0.02, a1 - 0.06, wind, 1.2 * p)] * 3 + [moved(u, a0 + 0.06, a1 - 0.02, 0.0, 1.4 * p)] * 2 + [moved(u, a0 + 0.10, a1, 0.0, 1.6 * p)] * 2
            v[ix] += d[ix] * np.array(w)
            if via and s in via:                        # by way of somewhere: joints' offsets, most in the middle
                for m, x in via[s].items():
                    v[I[m]] += x * math.sin(math.pi * min(1.0, max(0.0, w[2])))
        lean = np.zeros(3)                              # his weight over the foot that stays, before the other leaves the floor
        for s in 'LR':
            if go[s]:
                w0, w1 = feet[order.index(s)]; o = 'R' if s == 'L' else 'L'; x = (u - (w0 - 0.14)) / (w1 - w0 + 0.20); q = T[o][f]; t = math.radians(q[3]); foot = q[:2] - 0.24 * np.array([math.sin(t), -math.cos(t)])
                if 0 < x < 1:
                    c = pa[:2] + (pb[:2] - pa[:2]) * wt; lean[:2] += 0.34 * (foot - c) * math.sin(math.pi * x ** 0.85) ** 2
        v = G.put_pelvis(v, pa + (pb - pa) * wt + lean); j = joints_posed(pose(*unpack(v))); B_.append((v, wh, u)); low.append(min(G.reach(j[f'hip.{s}'], T[s][f] - [0, 0, 0, 0, 0]) for s in 'LR'))
    low = settled(low); V = [a.v]
    for f in range(1, n):                               # (via: he bends his elbow and then reaches: straight from behind him his hand would catch on the jar's base)
        v, wh, u = B_[f]; v = G.put_pelvis(v, joints_posed(pose(*unpack(v)))['pelvis'] + [0, 0, low[f]])
        for s in 'LR':
            v[G.LEG[s]] = prev[G.LEG[s]]
        v, o = G.legs(v, {s: T[s][f] for s in 'LR'}); off = max(off, *o); prev = v; V.append(v)
    V.append(b.v); A = {s: evened(V, s, sh[s], near=stiff, **calm)[0] for s in 'LR'}
    for f in range(1, n + 1):
        if f == n:
            out[f] = b.copy(); break
        v = V[f].copy(); u = f / n
        for s in 'LR':
            v[G.ARMS[s]] = A[s][f]
        we = moved(u, 0.0, 0.34); k = Key(v, a.face + (b.face - a.face) * moved(u, 0.10, 0.70), a.eyes + (b.eyes - a.eyes) * we, a.cam + (b.cam - a.cam) * we + cam * math.sin(math.pi * min(1.0, max(0.0, (u - 0.12) / 0.70))) ** 1.2, a.lid + (b.lid - a.lid) * u, {s: sh[s][f] for s in 'LR'}); out[f] = k
    return out, off


# ------------------------------------------------------------ what he does there
def rigid(jar, at, az, h, out):
    """A hand that touches the glass at `at`, moved over it: round the jar by az degrees (toward the viewer), up along it by h metres of it (over the dome: leaning as the glass does), off it by out (his units)."""
    x, k = jar; a = math.radians(az) * (1.0 if x > 0 else -1.0); c, s = math.cos(a), math.sin(a); M = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]]); o = np.array([x, 0.0, 0.0]); at = np.asarray(at, float)
    n = (at - o) * [1, 1, 0]; far = np.linalg.norm(n); n /= far; z = (at[2] - ZS) / k - X.BASE_H; s0 = z if z <= X.WALL else X.WALL + X.DOME * math.atan2(z - X.WALL, far / k); s1 = s0 + h; e0, e1 = (max(0.0, (q - X.WALL) / X.DOME) for q in (s0, s1))
    where = lambda q, e: np.array([X.DOME * math.cos(e), min(q, X.WALL) + X.DOME * math.sin(e)]) * k; d = where(s1, e1) - where(s0, e0); c_, s_ = math.cos(e1 - e0), math.sin(e1 - e0); t = np.cross([0, 0, 1.0], n)

    def move(p):
        q = p - at; u, v, w = q @ n, q @ t, q[:, 2]; q = at + np.outer(u * c_ - w * s_ + d[0] + out * math.cos(e1), n) + np.outer(v, t) + np.outer(u * s_ + w * c_ + d[1] + out * math.sin(e1), [0, 0, 1.0]); return (q - o) @ M.T + o
    return move


_hard = lambda m: m[1:] in ('.out', '.heel')             # what meets the glass or the floor: not evened out


def track(q, n, m):
    """One thing's way through an act, from its beats: through them all, and evenly (nothing of him turns a corner at once)."""
    q = ([(0, 0.0)] if q[0][0] > 0 else []) + q + ([(n, 0.0)] if q[-1][0] < n else []); p = PchipInterpolator(*zip((-9, q[0][1]), *q, (n + 9, q[-1][1])));      # (out of stillness, and into it)
    d = np.linspace(-4.0, 4.0, 33); w = np.exp(-0.5 * (d / 1.5) ** 2); w /= w.sum()

    def at(f):
        raw = float(p(f))
        return raw if _hard(m) else raw + (float(p(f + d) @ w) - raw) * ease(min(f, n - f) / 4.0)
    return at


def act(base, n, tracks, hold, jar, shape=None):
    """The frames 1..n of something done from a pose and back to it. tracks: {what: [(frame, how much), ...]}, what being a joint,
    px py pz (his pelvis), eyes.x eyes.y cam lid, a part of the face, L.az L.h L.out (that hand on the glass), L.dx L.dy L.dz (in the
    air), L.heel (that foot). hold: what each hand is held to: 'glass', 'hips', 'head', 'air' (where it was), or nothing."""
    tr = {m: track(q, n, m) for m, q in tracks.items()}; at = lambda m, f: tr[m](f) if m in tr else 0.0; breath = lambda f: math.sin(math.pi * f / n) ** 2 * math.sin(2 * math.pi * round(n / 62.0 + 0.5) * f / n)
    P0 = pose(*unpack(base.v)); pel = joints_posed(P0)['pelvis']; H = {s: W.hand_pts(P0, s) for s in 'LR'}; F = {s: G.foot_of(base.v, s) for s in 'LR'}; out, prev, off = {}, base.v, [0.0, 0.0]; on = {s: touch(P0, s, base.hand[s])[:3] for s, h in hold.items() if h == 'glass'}; V, low = [], []
    for f in range(n + 1):
        v = base.v.copy(); b = breath(f); v[I['chest.x']] -= 0.9 * b; v[I['clav_x.L']] += 0.8 * b; v[I['clav_x.R']] += 0.8 * b
        for m in tr:
            if m in I:
                v[I[m]] += at(m, f)
        v = G.put_pelvis(v, pel + [at('px', f), at('py', f), at('pz', f)]); j = joints_posed(pose(*unpack(v))); V.append(v); low.append(min(G.reach(j[f'hip.{s}'], F[s] + [0, 0, 0, 0, at(f'{s}.heel', f)]) for s in 'LR'))
    low = settled(low)
    low[0] = low[-1] = 0.0; W_, goals = [], {s: [] for s in hold}
    for f in range(n + 1):
        v = G.put_pelvis(V[f], joints_posed(pose(*unpack(V[f])))['pelvis'] + [0, 0, low[f]])
        for s in 'LR':
            v[G.LEG[s]] = prev[G.LEG[s]]
        v, o = G.legs(v, {s: F[s] + [0, 0, 0, 0, at(f'{s}.heel', f)] for s in 'LR'}); off[0] = max(off[0], *o); prev = v; W_.append(v); P = pose(*unpack(v))
        for s, how in hold.items():
            if how == 'glass':
                goal = rigid(jar, on[s], at(f'{s}.az', f), at(f'{s}.h', f), at(f'{s}.out', f))(H[s])
            elif how in ('hips', 'head'):
                M = P[how] @ np.linalg.inv(P0[how]); goal = H[s] @ M[:3, :3].T + M[:3, 3]
            else:
                goal = H[s].copy()
            goals[s].append(goal + [at(f'{s}.dx', f), at(f'{s}.dy', f), at(f'{s}.dz', f)])
    A = {}
    for s in 'LR':
        A[s], o = evened(W_, s, [base.hand[s]] * (n + 1), goals.get(s), every=3, near=0.008 if s in goals else 0.02); off[1] = max(off[1], o)
    for f in range(1, n + 1):
        if f == n:
            out[f] = base.copy(); break
        k = base.copy(); k.v = W_[f].copy()
        for m in tr:
            if m in FACES:
                k.face[FACES.index(m)] += at(m, f)
        k.eyes = k.eyes + [at('eyes.x', f), at('eyes.y', f)]; k.cam += at('cam', f); k.lid += at('lid', f)
        for s in 'LR':                                  # (it begins and ends as he was solved, to the last joint)
            e = ease(min(f, n - f) / 4.0); k.v[G.ARMS[s]] = A[s][f] + (1 - e) * (base.v[G.ARMS[s]] - (A[s][0] if f < n / 2 else A[s][n]))
        if shape and f in shape:
            k.hand.update(shape[f])
        out[f] = k
    return out, off


SIGN = dict(L=-1.0, R=1.0)                              # which way a turn to the side he faces is


def _round_(much, what, n=36, times=2):
    """Round and round with a cloth: how far along (0), how far up (1), how his body goes with it, a little later (2)."""
    q = []
    for i in range(1, n, 2):
        t = 2 * math.pi * times * (i / n + 0.5 * math.sin(2 * math.pi * i / n) / math.pi * -0.5); g = ease(i / 6.0) * ease((n - i) / 6.0); q.append((i, g * much * (math.sin(t) if what == 0 else 1 - math.cos(t) if what == 1 else math.sin(t - 0.5))))
    return [(0, 0.0)] + q


def star(n0, n1, az, h, lead):
    """A five-pointed star drawn by a fingertip between two frames: how far round the glass and up it goes."""
    p = [(math.sin(math.radians(144 * i + lead)), math.cos(math.radians(144 * i + lead))) for i in range(6)]; x0, y0 = p[0]; m = (n1 - n0) / 5.0
    f = [n0 + m * (i + 0.5 - 0.5 * math.cos(math.pi * j / 4)) for i in range(5) for j in range(4)] + [n1]
    q = [(p[i][0] + (p[i + 1][0] - p[i][0]) * u, p[i][1] + (p[i + 1][1] - p[i][1]) * u) for i in range(5) for u in (0.5 - 0.5 * math.cos(math.pi * j / 4) for j in range(4))] + [p[0]]
    return [(t, az * (x - x0)) for t, (x, _) in zip(f, q)], [(t, h * (y - y0)) for t, (_, y) in zip(f, q)]


_saz, _sh = star(4, 52, -13.8, 0.10, -90.0)      # (its first point is the one farthest from him: the rest is within his reach)
# in: how long he takes to it, which foot moves first; do: how long, what moves, what his hands are held to; marks: frames the page must know of
ACTS = {
    # reads it: along a line, back, along the next, leaning in to it, and taps the place: there it is
    'claims-workbench': dict(side='L', n=25, order='RL', do=62, via=dict(R={'fa_x.R': 18}), hold=dict(R='glass'), tracks={
        'R.az': [(0, 0), (6, 12), (9, 12), (25, -12), (28, -12), (35, 12), (38, 12), (52, -10), (56, -10), (62, 0)], 'R.h': [(0, 0), (26, 0), (35, -0.06), (56, -0.06), (62, 0)],
        'R.out': [(0, 0), (3, 0.03), (6, 0), (25, 0), (30, 0.06), (35, 0), (50, 0), (52.5, 0.08), (55, 0), (56, 0), (59, 0.02), (62, 0)],
        'eyes.x': [(0, 0), (3, -6), (8, -5), (23, 6), (28, -6), (36, -5), (49, 6), (56, 2), (62, 0)], 'eyes.y': [(0, 0), (25, 0), (29, -4), (54, -4), (62, 0)], 'head.y': [(0, 0), (6, -3.5), (11, -3.5), (27, 4.5), (34, -3.5), (40, -3), (53, 4.5), (62, 0)],
        'head.x': [(0, 0), (26, 0), (35, 3), (49, 3), (55, 9), (59, 0.5), (62, 0)], 'head.z': [(0, 0), (18, 2.5), (44, -2), (62, 0)], 'chest.y': [(0, 0), (8, -2.5), (27, 3), (37, -2.5), (53, 3), (62, 0)], 'hips.x': [(0, 0), (26, 0), (38, 3), (52, 3), (62, 0)], 'px': [(0, 0), (26, 0), (38, -0.035), (52, -0.035), (62, 0)],
        'brow_up_L': [(0, 0), (50, 0), (54, 0.45), (62, 0)], 'brow_up_R': [(0, 0), (50, 0), (54, 0.35), (62, 0)], 'smile_L': [(0, 0), (51, 0), (56, 0.3), (62, 0)], 'smile_R': [(0, 0), (51, 0), (56, 0.3), (62, 0)]}),
    # the one in there is told how he stands: and he? He notices that he has sunk; rolls his shoulders up, back and down, and is as tall as he gets, on his toes
    'athletevision': dict(side='R', n=24, order='LR', do=60, hold=dict(L='hips', R='hips'), tracks={
        'pz': [(0, 0), (9, -0.050), (14, -0.048), (25, 0.055), (40, 0.052), (49, -0.012), (55, 0)], 'L.heel': [(0, 0), (15, 0), (25, 0.080), (40, 0.076), (48, 0), (60, 0)], 'R.heel': [(0, 0), (15, 0), (25, 0.080), (40, 0.076), (48, 0), (60, 0)],
        'chest.x': [(0, 0), (9, 9), (14, 9), (25, -2.5), (40, -2), (50, 1.5), (60, 0)], 'spine.x': [(0, 0), (9, 6), (14, 6), (25, -3), (40, -3), (50, 1), (60, 0)], 'neck.x': [(0, 0), (9, 5), (14, 5), (26, -3), (40, -3), (50, 0)],
        'head.x': [(0, 0), (9, 8), (14, 8), (26, -7), (39, -7), (45, 5), (51, -1), (60, 0)], 'head.y': [(0, 0), (6, 3), (14, 0), (26, -12), (38, -12), (46, 3), (60, 0)], 'clav_x.L': [(0, 0), (9, -4), (18, 10), (25, 1), (31, -4), (40, -3), (52, 0)], 'clav_x.R': [(0, 0), (9, -4), (18, 10), (25, 1), (31, -4), (40, -3), (52, 0)],
        'clav_z.L': [(0, 0), (9, -5), (18, -2), (26, 9), (40, 8), (52, 0)], 'clav_z.R': [(0, 0), (9, 5), (18, 2), (26, -9), (40, -8), (52, 0)], 'eyes.x': [(0, 0), (4, 3), (12, 2), (22, -6), (36, -6), (41, 6), (60, 0)], 'eyes.y': [(0, 0), (9, -5), (20, 2), (40, 0), (60, 0)],
        'lid': [(0, 0), (22, 0), (28, 0.82), (35, 0.82), (39, 0), (60, 0)], 'smile_L': [(0, 0), (14, -0.15), (26, 0.4), (44, 0.4), (60, 0)], 'smile_R': [(0, 0), (14, 0), (26, 0.5), (44, 0.45), (60, 0)], 'brow_up_L': [(0, 0), (8, 0.4), (16, 0.2), (28, 0.3), (60, 0)]}),
    # is it raining out here too? a drop, he thinks, in his palm; up at the cloud; no: and he lets his shoulders say so
    'neernaadi': dict(side='R', n=24, order='LR', do=64, hold=dict(R='air'), tracks={
        'head.x': [(0, 0), (11, 19), (21, 18), (32, -4), (41, -3), (53, 1), (64, 0)], 'neck.x': [(0, 0), (11, 5), (21, 5), (32, -2), (41, -1), (64, 0)], 'head.y': [(0, 0), (11, -15), (21, -15), (32, 4), (42, 0), (64, 0)], 'head.z': [(0, 0), (11, 5), (21, 5), (33, -2), (44, -8), (51, -8), (64, 0)], 'chest.x': [(0, 0), (12, 3), (21, 3), (33, -2), (64, 0)],
        'eyes.x': [(0, 0), (4, -9), (20, -9), (24, 5), (40, 5), (64, 0)], 'eyes.y': [(0, 0), (4, -15), (20, -15), (24, 7), (40, 6), (64, 0)], 'R.dz': [(0, 0), (9, 0.03), (13, -0.055), (18, 0.025), (24, 0.0), (33, 0), (44, 0.07), (51, 0.07), (64, 0)], 'R.dx': [(0, 0), (33, 0), (44, -0.10), (51, -0.10), (64, 0)],
        'clav_x.L': [(0, 0), (33, 0), (43, 10), (51, 9), (60, -1), (64, 0)], 'clav_x.R': [(0, 0), (33, 0), (43, 10), (51, 9), (60, -1), (64, 0)], 'pz': [(0, 0), (12, -0.02), (22, -0.02), (34, 0.01), (51, 0.008), (60, -0.006), (64, 0)],
        'brow_up_L': [(0, 0), (8, -0.4), (20, -0.4), (27, 0.1), (64, 0)], 'brow_up_R': [(0, 0), (8, -0.2), (20, -0.2), (27, 0.1), (64, 0)], 'smile_L': [(0, 0), (20, -0.25), (34, -0.1), (44, 0.2), (52, 0.2), (64, 0)], 'smile_R': [(0, 0), (20, -0.25), (34, -0.1), (44, 0.35), (52, 0.35), (64, 0)]}),
    # his nose to the glass: the lander comes down, across, and down; all of him goes with it, and is glad when it's on the ground; his breath on the glass
    'mission-builder-3d': dict(side='L', n=28, by=dict(arms=(0.05, 1.0)), order='RL', do=66, via=dict(L={'fa_x.L': 20}), hold=dict(L='glass', R='hips'), marks=dict(breath=9), tracks={
        'eyes.x': [(0, 0), (8, 8), (16, 8), (34, -7), (48, -5), (66, 0)], 'eyes.y': [(0, 0), (8, 10), (16, 9), (36, -8), (48, -7), (58, 2), (66, 0)], 'head.y': [(0, 0), (12, 8), (18, 8), (39, -6), (50, -5), (66, 0)], 'head.x': [(0, 0), (12, -8), (18, -8), (39, 5), (45, 10), (50, 4), (54, 6), (66, 0)], 'head.z': [(0, 0), (14, -4), (40, 4), (66, 0)],
        'px': [(0, 0), (13, 0.03), (40, -0.015), (66, 0)], 'pz': [(0, 0), (13, 0.035), (18, 0.035), (40, -0.03), (45, -0.05), (51, -0.02), (66, 0)], 'hips.x': [(0, 0), (13, -2.5), (40, 2), (66, 0)], 'chest.y': [(0, 0), (14, 3), (41, -3), (66, 0)],
        'brow_up_L': [(0, 0), (12, 0.4), (24, 0.1), (42, 0), (48, 0.4), (66, 0)], 'brow_up_R': [(0, 0), (12, 0.4), (24, 0.1), (42, 0), (48, 0.4), (66, 0)], 'smile_L': [(0, 0), (42, 0), (48, 0.35), (58, 0.3), (66, 0)], 'smile_R': [(0, 0), (42, 0), (48, 0.35), (58, 0.3), (66, 0)]}),
    # waiting for the parcel: his toe taps; he looks down the road, higher; nothing: he breathes out, and waits on
    'courier': dict(side='L', n=29, by=dict(arms=(0.08, 1.0)), order='LR', do=72, hold=dict(R='glass', L='hips'), tracks={
        'R.heel': [(0, 0), (3, 0.07), (6, 0), (9.5, 0.07), (12.5, 0), (16, 0.07), (19, 0), (72, 0)], 'head.x': [(0, 0), (3, 1.5), (6, 0), (9.5, 1.5), (12.5, 0), (16, 1.5), (19, 0), (31, -6), (43, -6), (55, 5), (62, 1), (72, 0)], 'head.y': [(0, 0), (20, 0), (32, 26), (43, 27), (56, 0)], 'neck.y': [(0, 0), (20, 0), (32, 9), (43, 9), (56, 0)],
        'chest.y': [(0, 0), (21, 0), (34, 7), (43, 7), (57, 0)], 'head.z': [(0, 0), (20, 0), (32, 4), (43, 4), (56, -3), (72, 0)], 'eyes.x': [(0, 0), (17, 0), (22, 16), (42, 16), (47, -3), (72, 0)], 'eyes.y': [(0, 0), (22, 8), (42, 8), (48, -2), (72, 0)],
        'pz': [(0, 0), (20, 0), (33, 0.02), (43, 0.02), (56, -0.022), (68, 0)], 'clav_x.L': [(0, 0), (40, 0), (48, 7), (58, -4), (72, 0)], 'clav_x.R': [(0, 0), (40, 0), (48, 3), (58, -2), (72, 0)], 'chest.x': [(0, 0), (40, 0), (48, -3), (58, 4), (72, 0)], 'brow_up_L': [(0, 0), (24, 0.45), (42, 0.45), (54, 0)], 'brow_up_R': [(0, 0), (24, 0.35), (42, 0.35), (54, 0)],
        'smile_L': [(0, 0), (40, -0.1), (54, -0.15), (66, 0.1), (72, 0)], 'smile_R': [(0, 0), (54, 0), (64, 0.2), (72, 0)]}),
    # present! up from his knees onto his toes, his hand as high as it goes
    'attendance': dict(side='R', n=27, by=dict(arms=(0.06, 0.98)), order='LR', do=46, hold=dict(L='air'), tracks={
        'pz': [(0, 0), (5, -0.055), (12, 0.065), (25, 0.06), (33, -0.016), (40, 0)], 'L.heel': [(0, 0), (5.5, 0), (12, 0.085), (25, 0.080), (32, 0), (46, 0)], 'R.heel': [(0, 0), (5.5, 0), (12, 0.085), (25, 0.080), (32, 0), (46, 0)], 'L.dz': [(0, 0), (5, -0.08), (13, 0.17), (26, 0.16), (36, -0.02), (46, 0)], 'L.dx': [(0, 0), (12, 0), (16, 0.06), (20, -0.05), (24, 0.04), (30, 0), (46, 0)],
        'chest.x': [(0, 0), (5, 4), (13, -3), (25, -3), (35, 1), (46, 0)], 'chest.z': [(0, 0), (5, -2), (13, 4), (25, 4), (36, 0)], 'clav_x.L': [(0, 0), (5, -2), (13, 9), (26, 9), (36, 0)], 'head.x': [(0, 0), (5, 5), (13, -6), (23, -6), (31, 5), (37, -1), (46, 0)], 'head.z': [(0, 0), (13, -4), (25, -4), (36, 1), (46, 0)], 'eyes.y': [(0, 0), (4, -4), (12, 4), (46, 0)],
        'smile_L': [(0, 0), (12, 0.3), (26, 0.3), (46, 0)], 'smile_R': [(0, 0), (12, 0.35), (26, 0.35), (46, 0)], 'brow_up_L': [(0, 0), (12, 0.55), (24, 0.5), (46, 0)], 'brow_up_R': [(0, 0), (12, 0.5), (24, 0.45), (46, 0)]}),
    # raps it twice, and gives it his ear: it rings, and he likes the sound of it
    'indoor-tracking': dict(side='L', n=24, order='RL', do=66, via=dict(R={'fa_x.R': 18}), hold=dict(R='glass'), marks=dict(ring=7, ring2=13), tracks={
        'R.out': [(0, 0), (4, 0.17), (7, 0), (7.6, 0), (10.5, 0.15), (13, 0), (14, 0), (21, 0.13), (49, 0.13), (60, 0.02), (66, 0)], 'R.dz': [(0, 0), (14, 0), (22, -0.06), (49, -0.06), (64, 0)], 'clav_x.R': [(0, 0), (4, 3), (7, 0), (10.5, 3), (13, 0), (66, 0)],
        'eyes.x': [(0, 0), (14, 0), (18, -12), (27, 9), (44, 8), (50, 0), (66, 0)], 'eyes.y': [(0, 0), (14, 0), (18, 4), (27, 10), (44, 9), (50, -2), (66, 0)], 'head.y': [(0, 0), (15, 0), (26, 18), (46, 18), (58, 0)], 'neck.y': [(0, 0), (15, 0), (26, 6), (46, 6), (58, 0)], 'head.z': [(0, 0), (15, 0), (26, 10), (36, 12), (46, 10), (58, 0)],
        'head.x': [(0, 0), (4, -2), (7, 2), (10.5, -2), (13, 2), (26, 2), (46, 2), (53, 7), (59, -1), (66, 0)], 'px': [(0, 0), (14, 0), (27, -0.06), (46, -0.06), (60, 0)], 'hips.z': [(0, 0), (14, 0), (27, 3), (46, 3), (60, 0)], 'lid': [(0, 0), (30, 0), (35, 0.28), (45, 0.28), (50, 0), (66, 0)],
        'brow_up_L': [(0, 0), (14, 0), (21, 0.5), (46, 0.4), (66, 0)], 'brow_up_R': [(0, 0), (14, 0), (21, 0.35), (46, 0.3), (66, 0)], 'smile_L': [(0, 0), (26, -0.15), (38, 0.35), (56, 0.35), (66, 0)], 'smile_R': [(0, 0), (26, -0.15), (38, 0.35), (56, 0.35), (66, 0)]}),
    # not me: back from it, his head and his hands say no, and no; and a small smile
    'observex': dict(side='R', n=23, order='RL', do=54, hold=dict(L='air', R='air'), tracks={
        'head.y': [(0, 0), (7, -12), (14, 10), (21, -9), (28, 5), (36, 0)], 'neck.y': [(0, 0), (7, -4), (14, 4), (21, -3), (28, 2), (36, 0)], 'chest.y': [(0, 0), (8, -3), (15, 3), (22, -2), (30, 0)], 'eyes.x': [(0, 0), (7, 8), (14, -6), (21, 6), (28, -3), (36, 0)], 'L.dx': [(0, 0), (7, 0.09), (14, -0.03), (21, 0.07), (30, 0)], 'R.dx': [(0, 0), (7, -0.05), (14, 0.06), (21, -0.04), (30, 0)],
        'L.dz': [(0, 0), (8, 0.07), (26, 0.05), (40, -0.03), (54, 0)], 'R.dz': [(0, 0), (8, 0.07), (26, 0.05), (40, -0.03), (54, 0)], 'clav_x.L': [(0, 0), (8, 8), (26, 6), (40, -2), (54, 0)], 'clav_x.R': [(0, 0), (8, 8), (26, 6), (40, -2), (54, 0)], 'py': [(0, 0), (9, 0.045), (27, 0.045), (54, 0)], 'hips.x': [(0, 0), (9, -3), (27, -3), (54, 0)],
        'head.x': [(0, 0), (8, 3), (27, 1), (38, 4), (46, 1), (54, 0)], 'head.z': [(0, 0), (28, 0), (38, -6), (46, -5), (54, 0)], 'smile_L': [(0, 0), (16, -0.25), (28, -0.1), (40, 0.25), (54, 0)], 'smile_R': [(0, 0), (16, -0.15), (28, 0), (40, 0.35), (54, 0)], 'brow_up_L': [(0, 0), (28, 0), (38, 0.1), (54, 0)]}),
    # rubs it round and round, from his shoulder; looks along it; that one spot, quickly; and it gleams
    'kps-cleano': dict(side='R', n=31, by=dict(arms=(0.05, 1.0)), order='LR', do=72, via=dict(L={'fa_x.L': 34, 'ua_x.L': -6}, R={'fa_x.R': 20}), hold=dict(L='glass', R='glass'), marks=dict(gleam=59), tracks={
        'R.az': _round_(9, 0) + [(38, 0), (44, 0), (46.5, 5), (49, -4), (51.5, 5), (54, -4), (57, 0), (72, 0)], 'R.h': _round_(0.032, 1) + [(38, 0), (72, 0)], 'R.out': [(0, 0), (56, 0), (62, 0.10), (66, 0.06), (72, 0)],
        'chest.y': _round_(-3.0, 2) + [(38, 0), (72, 0)], 'px': _round_(0.018, 2) + [(38, 0), (44, 0.03), (55, 0.03), (63, -0.03), (72, 0)], 'hips.z': _round_(1.2, 2) + [(38, 0), (72, 0)], 'clav_z.R': _round_(3.0, 2) + [(38, 0), (72, 0)],
        'head.y': _round_(2.0, 2) + [(36, 0), (43, -6), (54, -6), (63, 1), (72, 0)], 'head.z': [(0, 0), (34, 0), (43, -9), (54, -9), (63, 4), (72, 0)], 'pz': [(0, 0), (34, 0), (43, -0.035), (55, -0.035), (63, 0.01), (72, 0)], 'head.x': [(0, 0), (34, 0), (43, 2), (54, 2), (61, -4), (66, 5), (70, 0), (72, 0)],
        'eyes.x': [(0, 0), (12, 3), (24, -3), (34, 0), (40, 4), (55, 4), (72, 0)], 'eyes.y': [(0, 0), (34, 0), (40, -3), (55, -3), (72, 0)], 'smile_L': [(0, 0), (55, 0), (61, 0.35), (72, 0)], 'smile_R': [(0, 0), (55, 0), (61, 0.35), (72, 0)], 'squint_L': [(0, 0), (34, 0), (41, 0.4), (54, 0.4), (60, 0), (72, 0)], 'squint_R': [(0, 0), (34, 0), (41, 0.4), (54, 0.4), (60, 0), (72, 0)], 'brow_up_L': [(0, 0), (55, 0), (61, 0.4), (72, 0)], 'brow_up_R': [(0, 0), (55, 0), (61, 0.4), (72, 0)]}),
    # his own jaw: this side, that side, and to you: it's his
    'adraf': dict(side='L', n=29, by=dict(arms=(0.06, 1.0)), order='RL', do=66, via=dict(R={'fa_x.R': 34, 'ua_x.R': -8}), hold=dict(L='head', R='glass'), tracks={
        'head.y': [(0, 0), (11, -12), (17, -12), (29, 12), (34, 12), (44, 22), (54, 22), (66, 0)], 'neck.y': [(0, 0), (11, -4), (17, -4), (29, 4), (34, 4), (44, 9), (54, 9), (66, 0)], 'head.z': [(0, 0), (11, 5), (17, 5), (29, -5), (34, -5), (44, 3), (54, 3), (66, 0)], 'head.x': [(0, 0), (11, -3), (17, -3), (29, -3), (36, 0), (44, -4), (49, 3), (54, -3), (66, 0)],
        'eyes.x': [(0, 0), (8, 9), (17, 10), (25, -11), (34, -11), (39, 0), (66, 0)], 'cam': [(0, 0), (36, 0), (40, 1), (54, 1), (58, 0), (66, 0)], 'chest.y': [(0, 0), (12, -2), (30, 3), (45, 7), (54, 7), (66, 0)], 'px': [(0, 0), (12, -0.02), (31, 0.02), (45, 0.025), (66, 0)],
        'brow_up_L': [(0, 0), (12, 0.35), (34, 0.1), (44, 0.5), (54, 0.45), (66, 0)], 'smile_R': [(0, 0), (34, 0), (45, 0.5), (56, 0.45), (66, 0)], 'smile_L': [(0, 0), (34, 0), (45, 0.35), (56, 0.3), (66, 0)], 'cheek_L': [(0, 0), (34, 0), (45, 0.2), (56, 0.2), (66, 0)]}),
    # draws a star on the glass, all of him going along with it; steps back from it; not bad
    'airdraw': dict(side='L', n=24, order='RL', do=80, hold=dict(R='glass'), marks=dict(pen=4, up=52), tracks={
        'R.az': _saz + [(60, -6), (70, -6), (80, 0)], 'R.h': _sh + [(60, 0.02), (70, 0.02), (80, 0)], 'R.out': [(0, 0), (52, 0), (60, 0.30), (69, 0.28), (80, 0)], 'R.dz': [(0, 0), (52, 0), (60, -0.12), (69, -0.11), (80, 0)], 'eyes.x': [(f, -0.28 * a) for f, a in _saz[::2]] + [(60, -2), (80, 0)], 'eyes.y': [(f, 32.0 * a) for f, a in _sh[::2]] + [(60, -2), (80, 0)],
        'head.y': [(f + 1.5, -0.16 * a) for f, a in _saz[::2]] + [(62, 3), (80, 0)], 'chest.y': [(f + 1, -0.14 * a) for f, a in _saz[::2]] + [(62, 4), (70, 4), (80, 0)], 'chest.x': [(f + 1, -12.0 * a) for f, a in _sh[::2]] + [(62, -2), (80, 0)], 'px': [(f, -0.0016 * a) for f, a in _saz[::2]] + [(62, 0.10), (69, 0.095), (80, 0)], 'hips.x': [(0, 0), (52, 0), (62, -3), (69, -3), (80, 0)],
        'head.z': [(0, 0), (20, 3), (50, 1), (62, 8), (69, 8), (80, 0)], 'head.x': [(0, 0), (52, 0), (61, -4), (66, 4), (71, 0), (80, 0)], 'smile_L': [(0, 0), (50, 0), (60, 0.4), (71, 0.35), (80, 0)], 'smile_R': [(0, 0), (50, 0), (60, 0.4), (71, 0.35), (80, 0)], 'brow_up_L': [(0, 0), (52, 0), (60, 0.35), (80, 0)], 'brow_up_R': [(0, 0), (52, 0), (60, 0.35), (80, 0)]}),
}


# ------------------------------------------------------- his face to the viewer
_round = PchipInterpolator((0, 20, 30, 45, 60, 70, 90, 110, 132, 180), (0, 20, 28.5, 34.5, 38.5, 43, 60, 87, 120, 180))      # how far round his head is turned, and how far it is then shown
_floor = PchipInterpolator((0, 15, 40, 75, 110, 135, 180), (-11, -8, -1, 0, -4, -20, -30))      # bowed no further than this, or hardly
FOLLOW = 0.65                                           # how much of it his eyes make up for


def shown_as(yaw, pitch):
    lo = float(_floor(abs(yaw))); d = pitch - lo; return math.copysign(float(_round(abs(yaw))), yaw), lo + 0.28 * d + 0.72 * 2.5 * math.log1p(math.exp(d / 2.5))


def eased(eyes, yaw):
    """His eyes, easing off before his pupils are in their corners: there he looks suspicious, and in profile all white."""
    far = float(np.interp(abs(yaw), (43, 72), (16, 5))) if eyes[0] * yaw > 0 else 16.0; return np.array([far * math.tanh(eyes[0] / far), 15.0 * math.tanh(eyes[1] / 15.0)])


def facing(k):
    f = pose(*unpack(k.v))['head'][:3, :3] @ np.linalg.inv(REST['head'][:3, :3]) @ [0, -1.0, 0]; return math.degrees(math.atan2(f[0], -f[1])), math.degrees(math.asin(f[2]))


def chest_az(k):
    f = pose(*unpack(k.v))['chest'][:3, :3] @ np.linalg.inv(REST['chest'][:3, :3]) @ [0, -1.0, 0]; return math.degrees(math.atan2(f[0], -f[1]))


def brought(fr, wide=2.5):
    """What his face is brought round by along a walk, evened out in time: turned away and back he passes the steep part of it quickly."""
    a = np.array([facing(fr[f]) for f in sorted(fr)]); to = np.array([shown_as(*q) for q in a]); c = np.array([chest_az(fr[f]) for f in sorted(fr)]); far = to[:, 0] - c
    to[:, 0] = c + np.sign(far) * np.where(np.abs(far) < 28, np.abs(far), 28 + 14 * np.tanh((np.abs(far) - 28) / 14)); d = to - a      # (as far as a neck goes: past the corner he looks where he goes)
    n = min(8, len(d) - 1); w = np.exp(-0.5 * (np.arange(-n, n + 1) / wide) ** 2); w /= w.sum()
    far = np.concatenate([2 * d[0] - d[n:0:-1], d, 2 * d[-1] - d[-2:-n - 2:-1]]); return {f: np.array([far[i:i + 2 * n + 1, c] @ w for c in (0, 1)]) for i, f in enumerate(sorted(fr))}


def faced(q):
    """A key with his face brought round: his neck and head, his eyes, and a hand he has at his face (how much of it is there: 0..1, and which)."""
    k, at_face, by = q; k = k.copy_all(); v = k.v; P0 = pose(*unpack(v)); M0 = P0['head'] @ np.linalg.inv(REST['head']); R0 = M0[:3, :3]
    f = R0 @ [0, -1.0, 0]; yaw, pitch = math.degrees(math.atan2(f[0], -f[1])), math.degrees(math.asin(f[2])); y1, p1 = shown_as(yaw, pitch) if by is None else (yaw + by[0], pitch + by[1])
    if abs(y1 - yaw) + abs(p1 - pitch) < 0.05:
        k.eyes = eased(k.eyes, y1); return k
    def turn(axis, deg):
        a = math.radians(deg); x = A.unit(np.array(axis, float)); C = np.array([[0, -x[2], x[1]], [x[2], 0, -x[0]], [-x[1], x[0], 0]]); return np.eye(3) + math.sin(a) * C + (1 - math.cos(a)) * C @ C
    Rz = turn([0, 0, 1], y1 - yaw); g = Rz @ f; want = turn(np.cross(g, [0, 0, 1.0]), p1 - pitch) @ Rz @ R0; ix = HEAD; x0 = v[ix].copy(); w = np.array([0.0030 if 'neck' in n else 0.0018 for n in sorted(I, key=I.get) if I[n] in ix])

    def res(x):
        u = v.copy(); u[ix] = x; R = pose(*unpack(u))['head'][:3, :3] @ np.linalg.inv(REST['head'][:3, :3]); return np.concatenate([(R - want).ravel(), w * (x - x0)])
    lo, hi = B.LO[ix], B.HI[ix]; v[ix] = least_squares(res, np.clip(x0, lo + 0.01, hi - 0.01), bounds=(lo, hi), diff_step=1e-3, x_scale=10.0).x
    P1 = pose(*unpack(v)); M1 = P1['head'] @ np.linalg.inv(REST['head']); a, e = np.radians(k.eyes); d = M1[:3, :3].T @ R0 @ [math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)]
    to = np.array([math.degrees(math.atan2(d[0], -d[1])), math.degrees(math.asin(d[2]))]); k.eyes = eased(k.eyes + FOLLOW * (to - k.eyes), y1)
    for s, on in at_face.items():                       # the hand at his chin goes along
        H = W.hand_pts(P0, s); T = M1 @ np.linalg.inv(M0); k.v, _ = arm(v, s, H + on * (H @ T[:3, :3].T + T[:3, 3] - H), near=0.008, kind=k.hand[s])
    return k


def faces(K, D):
    """Every key of the sets, his face brought round."""
    from concurrent.futures import ProcessPoolExecutor
    J = [(K, n, {}, None) for n in 'LR']
    for n, (s, m) in D.items():
        if n.startswith('trip'):
            by = brought(s); J += [(s, f, {}, by[f]) for f in s]
        elif n[-3:] in ('.in', '.do'):
            at = [h for h, w in ACTS[n[:-3]]['hold'].items() if w == 'head']; J += [(s, f, {h: float(span(f / m['n'], 0.10, 1.0)) if n.endswith('.in') else 1.0 for h in at}, None) for f in s]
        else:
            J += [(s, f, {}, None) for f in s]
    with ProcessPoolExecutor(JOBS) as ex:
        new = list(ex.map(faced, [(d[f], a, by) for d, f, a, by in J], chunksize=16))
    for (d, f, *_), k in zip(J, new):
        d[f] = k


# ------------------------------------------------------------------- the sets
def keys():
    """Where he rests (L, S, R), his walking body, and what he is like at each jar."""
    Z = {k['name']: k for k in json.load(open(os.path.join(HERE, 'shelf_keys.json')))['keys']}
    v = {n: np.array(k['v']) for n, k in Z.items()}; st = v['stand']
    out = {}; base = st.copy(); base[G.CENTRE] = 0.0
    for s in 'LR':
        for n in ('left', 'right'):
            v[n][G.ARMS[s]] = st[G.ARMS[s]]             # his hands behind his back: one way of holding them, everywhere
    R = v['right'].copy()
    for n, q in (('S', st), ('R', R), ('L', G.mirrored(R))):
        for s in 'LR':
            q, _ = arm(q, s, near=0.01, kind=dict(L='open', R='fist')[s])
        spec = E.KEYS[dict(S='stand', R='right', L='left')[n]]; out[n] = Key(q, spec['face'], (0.0, 0.0) if n == 'S' else spec['eyes'], float(n == 'S'))
    for n in ACTS:
        spec = E.KEYS[n]; out[n] = Key(v[n], spec['face'], spec['eyes'], 0.0, LID, dict(L=spec['hand_L'], R=spec['hand_R']))
    return out, base


def look_round(k, sg):
    """Facing a jar, looking round at you: his chest a little, his neck and head the rest."""
    o = k.copy(); v = o.v; ix = [I[f'{b}.{c}'] for b in ('neck', 'head') for c in 'xyz']; v[I['chest.y']] -= 9.0 * sg
    want = X.az_dir(9.0 * sg, 4.0)

    def res(q):
        w = v.copy(); w[ix] = q; M = (pose(*unpack(w))['head'] @ np.linalg.inv(REST['head']))[:3, :3]; return np.concatenate([8 * (M @ [0, -1.0, 0] - want), 4 * (M @ [0, 0, 1.0] - A.unit(np.array([0.07 * sg, -0.05, 1.0]))), 0.01 * q])
    lo, hi = B.LO[ix], B.HI[ix]; v[ix] = least_squares(res, np.clip(v[ix], lo + 0.01, hi - 0.01), bounds=(lo, hi), diff_step=1e-3, x_scale=10.0).x
    o.cam = 1.0; o.face = np.array([E.WARM.get(c, 0.0) for c in FACES]); return o


def make(name):
    """One set: {step: key}, notes for the meta, how far off anything is."""
    t = time.time(); K, base = keys(); X.JARS = [(60.0, X.K)]; side = name[-1]
    if name == 'turn':
        s, off = into(K['L'], K['R'], 32, order='RL', feet=((0.14, 0.50), (0.46, 0.84)), up=0.05, head=(0.0, 0.70), trunk=(0.08, 0.92), arms=(0.08, 1.0), cam=0.95); return name, s, dict(n=32, fps=30), off, time.time() - t
    if name in ('youL', 'youR'):
        s, off = into(K[side], look_round(K[side], SIGN[side]), 13, head=(0.04, 0.96), trunk=(0.14, 1), wind=0.0); return name, s, dict(n=13, fps=30, joins=[side, name + '_13']), off, time.time() - t
    if name in ('idleL', 'idleR'):                      # at rest he breathes, his weight goes a little over and back, his eyes over what's in there
        g = SIGN[side]; tr = {'chest.x': [(0, 0), (16, -2.4), (34, 0.4), (40, 0)], 'spine.x': [(0, 0), (16, -0.9), (34, 0.2), (40, 0)], 'clav_x.L': [(0, 0), (17, 2.4), (35, -0.3), (40, 0)], 'clav_x.R': [(0, 0), (17, 2.4), (35, -0.3), (40, 0)], 'pz': [(0, 0), (16, 0.014), (34, -0.003), (40, 0)],
                              'px': [(0, 0), (20, -0.026 * g), (40, 0)], 'hips.z': [(0, 0), (20, 1.1 * g), (40, 0)], 'chest.z': [(0, 0), (21, -0.8 * g), (40, 0)], 'head.x': [(0, 0), (12, 1.6), (28, -1.0), (40, 0)], 'head.y': [(0, 0), (13, 2.2 * g), (29, -1.2 * g), (40, 0)], 'head.z': [(0, 0), (20, 1.2 * g), (40, 0)],
                              'eyes.x': [(0, 0), (8, 0), (10, 4 * g), (21, 4 * g), (23, -3 * g), (33, -3 * g), (35, 0), (40, 0)], 'eyes.y': [(0, 0), (8, 0), (10, -3), (21, -4), (23, 3), (33, 3), (35, 0), (40, 0)]}
        s, off = act(K[side], 40, tr, {}, None); return name, s, dict(n=40, fps=10), off[0], time.time() - t
    if name.startswith('trip'):                         # tripR.go, ...
        part = name[6:]; T = pickle.load(open(TRIP, 'rb')); arms = K['R'].v; open_ = ['open', 'fist_open3', 'fist_open2', 'fist_open1', 'fist']; side = name[4]; flip = side == 'L'
        e = np.array(E.KEYS['right']['eyes'], float); other = dict(zip('LR', 'RL')); bodies = lambda q: [G.mirrored(v) if flip else v for v, *_ in q]
        swing = lambda p: {a: G.swinging(p)[other[a]] * G.OTHER for a in 'LR'} if flip else G.swinging(p)

        def with_(q, A):                                # his body with an arm's joints
            out = [v.copy() for v in q]
            for v, x in zip(out, A):
                for a in 'LR':
                    v[G.ARMS[a]] = x[a]
            return out
        W_ = T['walk']; w_ = with_(bodies(W_), [swing(q[3]) for q in W_]); SW = {a: evened(w_, a, ['fist' if a == 'R' else 'fist'] * len(w_), every=3, loop=True, near=0.012)[0] for a in 'LR'}      # his swinging arms, clear of him: once round
        q = T[part]; m = len(q) - 1; s = {}; V = bodies(q); ws = [dict(zip('RL' if flip else 'LR', x[5])) for x in q]; ph = [int(round(x[3] / (2 * math.pi) * (len(W_) - 1))) % (len(W_) - 1) for x in q]
        V = with_(V, [{a: arms[G.ARMS[a]] + (SW[a][ph[f]] - arms[G.ARMS[a]]) * ws[f][a] for a in 'LR'} for f in range(m + 1)]); hand = [dict(K['R'].hand, L=open_[int(round(4 * ease((ws[f]['L'] - 0.15) / 0.7)))]) for f in range(m + 1)]
        if part != 'walk':
            A = {a: evened(V, a, [h[a] for h in hand], every=3)[0] for a in 'LR'}; V = with_(V, [{a: A[a][f] for a in 'LR'} for f in range(m + 1)])
        for f, (_, x, y, p, w, _) in enumerate(q):      # (w: how much of him walks)
            w = float(np.clip(w, 0, 1)); g = ease(w) if part != 'go' else G.smooth(f / 14.0)
            k = Key(V[f], K['R'].face * (1 - g) + g * np.array([E.EASE.get(c, 0.0) for c in FACES]), e * (1 - g) + g * np.array([10.0, -4.0])); k.eyes[0] *= -1 if flip else 1; k.hand = hand[f]; k.x, k.y = SIGN[side] * x, y; s[f] = k
        return name, s, dict(n=m, fps=60), 0.0, time.time() - t
    name, part = name.rsplit('.', 1)
    A_ = ACTS[name]; s = A_['side']; X.JARS = E.KEYS[name]['jars']; jar = X.JARS[0]
    if part == 'in':
        q, o = into(K[s], K[name], A_['n'], A_['order'], via=A_.get('via'), hold=[h for h, w in A_['hold'].items() if w in ('glass', 'hips', 'head')], **A_.get('by', {}))
    else:
        q, o = act(K[name], A_['do'], A_['tracks'], A_['hold'], jar)
    tip = {}                                            # where the hand that does it touches the glass
    for f, k in q.items():
        P = pose(*unpack(k.v)); tip[f] = {h: touch(P, h, k.hand[h]) for h, w in A_['hold'].items() if w == 'glass'}
    return f'{name}.{part}', q, dict(side=s, dist=abs(jar[0]), small=jar[1] < 3, n=A_['n'], do=A_['do'], marks=A_.get('marks', {}), tip=tip), np.round(o, 1).tolist(), time.time() - t


def touch(P, s, kind):
    """The point of a hand nearest the glass, and how far from it."""
    sk = X.skin(); kind = W.shape(kind)
    if (kind, s) not in sk.hand:
        return None
    q = sk.hand[kind, s].at(P); g = X.jar_gap(q); i = int(np.argmin(g)); return [*map(float, q[i]), float(g[i])]


TRIP = f'{HERE}/../../../../build/shelf_trip.pkl'
PARTS = [f'trip{s}.{p}' for s in 'RL' for p in ('stop', 'go', 'walk')]


def solved(out, only=None):
    from concurrent.futures import ProcessPoolExecutor, as_completed
    f = f'{out}/solved.pkl'; D = pickle.load(open(f, 'rb')) if os.path.exists(f) else {}
    names = [p for n in (only or ['trip', 'turn', 'youL', 'youR', 'idleL', 'idleR', *ACTS]) for p in (PARTS if n == 'trip' else [n] if n in ('turn', 'youL', 'youR', 'idleL', 'idleR') or n.startswith('trip') or n[-3:] in ('.in', '.do') else [n + '.do', n + '.in'])]
    if any(n.startswith('trip') for n in names):
        K, base = keys(); T = G.trip(base, K['R'].v); os.makedirs(os.path.dirname(TRIP), exist_ok=True); pickle.dump(T, open(TRIP, 'wb'))
    with ProcessPoolExecutor(JOBS) as ex:
        for job in as_completed([ex.submit(make, n) for n in names]):      # (each kept as soon as it's there)
            n, s, m, off, dt = job.result(); D[n] = (s, m); print(f'{n:24s} off (feet, hands) {off}  {dt:.0f}s', flush=True); pickle.dump(D, open(f, 'wb'))
    return D


def sets(D):
    """{set: {step: (state, x, y, has a blink twin)}} and the meta."""
    K, _ = keys(); faces(K, D); S, M = {'rest': {i: (state(K[n]), 0.0, 0.0, 1) for i, n in enumerate('LR')}}, dict(sets={}, acts={}, rest='LR', step=G.FINE, stride=G.S)
    for n, (fr, m) in D.items():
        s = fr
        if n.startswith('trip'):
            q = n[6:] + n[4]; last = m['n'] if q[:4] != 'walk' else m['n'] - 1; S[q] = {f: (state(k), k.x, k.y, 0) for f, k in fr.items() if f <= last and not (q[:2] == 'go' and f == 0) and not (q[:4] == 'stop' and f in (0, m['n']))}
            M['sets'][q] = dict(m, x=[round(k.x, 5) for k in fr.values()], y=[round(k.y, 4) for k in fr.values()])
        elif n.endswith('.in'):
            S[n] = {f: (state(k), 0.0, 0.0, int(f == m['n'])) for f, k in fr.items()}; a = M['acts'].setdefault(n[:-3], {}); a.update({k: v for k, v in m.items() if k != 'tip'}); a.setdefault('tip', {})['in'] = m['tip']
        elif n.endswith('.do'):
            S[n] = {f: (state(k), 0.0, 0.0, 0) for f, k in fr.items() if f < m['do']}; a = M['acts'].setdefault(n[:-3], {}); a.update({k: v for k, v in m.items() if k != 'tip'}); a.setdefault('tip', {})['do'] = m['tip']
        else:
            S[n] = {f: (state(k), 0.0, 0.0, int(n[:3] == 'you' and f == m['n'] or n[:4] == 'idle' and f % 4 == 0)) for f, k in s.items() if not (n[:4] in ('turn', 'idle') and f == m['n'])}; M['sets'][n] = m
    return S, M


def main():
    out = sys.argv[1]; opt = lambda n, d=None: sys.argv[sys.argv.index(n) + 1] if n in sys.argv else d
    only = opt('--only'); only = only.split(',') if only else None
    if '--solve' in sys.argv or '--states' in sys.argv:
        D = solved(out, only) if '--solve' in sys.argv else pickle.load(open(f'{out}/solved.pkl', 'rb')); S, M = sets(D); pickle.dump(S, open(f'{out}/states.pkl', 'wb')); json.dump(M, open(f'{out}/meta.json', 'w'))
        print({n: len(s) for n, s in S.items()}, sum(len(s) + sum(q[3] for q in s.values()) for s in S.values())); return
    from shelf_sprite import Sprite
    S = pickle.load(open(f'{out}/states.pkl', 'rb')); J = [(n, f, st, b) for n, s in S.items() for f, (st, _, _, t) in s.items() for b in range(1 + t) if not only or n in only]
    first, step = int(sys.argv[2]), int(sys.argv[3]); sp = Sprite(float(opt('--px', 67.0)))
    for n, f, st, b in J[first::step]:
        sp.draw(dict(st, blink=1.0) if b else st).save(f"{out}/{n}_{f:02d}{'b' if b else ''}.png", compress_level=1)


if __name__ == '__main__':
    import shelf_atlas                                  # (so that what is kept on disk knows where Key is from)
    shelf_atlas.main()
