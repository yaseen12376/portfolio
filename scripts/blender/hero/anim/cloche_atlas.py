"""The case study's three moments as frames (solve_cloche.py's keys): 'lift', the glass; 'present', the piece, as the page
opens; 'next', the way on, at its end. The first of them: he takes the glass by its ball, up, across and down at his side, and back.

What the references say of it (cloche service; animating weight), and where it is here:
  one smooth arc, not a row of poses      from the moment his hands are on it till it stands on the floor everything runs through
                                          its keys without stopping (flow): a spline through them, not one to each
  weight                                  his knees give before it moves; it comes a moment after his arm; slow to leave, then
                                          quick, slow to arrive; his weight goes back as it comes toward him; he sinks a
                                          little as it lands
  hips, then chest, then arm, then hand   each part a few frames after the one that carries it; his eyes first of all
  the hand on it                          held to the ball (and the other to the glass's side) in every frame, turning on it
                                          as his arm needs: a loose wrist
  no scraping                             it goes straight up off its base, and straight down onto the floor

usage: python cloche_atlas.py <keys.json> <out.pkl> lift|present|match|next [part,part | -]   (those again, the rest as they were; OPENBLAS_NUM_THREADS=1)
       python cloche_atlas.py --draw <out.pkl> <the page's picture> <frames dir> [every nth]     (next: the page's end, at twice its size)
       python cloche_atlas.py --check <out.pkl>"""
import os, sys, json, math, pickle, time
import numpy as np
from scipy.interpolate import CubicSpline, PchipInterpolator
from scipy.ndimage import gaussian_filter1d
from scipy.spatial.transform import Rotation as Rot, RotationSpline
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import shelf_atlas as SA  # noqa: E402
import solve_cloche as C  # noqa: E402  (after it: the jar is the case study's)
import shelf_walk as G  # noqa: E402
from shelf_rig import B, W, SK, ZS, REST, pose, unpack, joints_posed, deform  # noqa: E402

ease, HEAD, CHEST = SA.ease, SA.HEAD, SA.CHEST



def keys(path):
    out = {}
    for z in json.load(open(path))['keys']:
        spec = C.KEYS[z['name']]; cam = isinstance(spec['eyes'], str)
        k = SA.Key(z['v'], spec['face'], (0.0, 0.0) if cam else spec['eyes'], float(cam), SA.LID, dict(L=spec['hand_L'], R=spec['hand_R'])); k.glass = dict(z['glass']) if z['glass'] else None; k.name = z['name']; out[k.name] = k
    return out


# ------------------------------------------------------------------- the glass
class Glass:
    """Where it is in each frame: c (its rim's middle, over the floor), lean, spin."""
    def __init__(self, n, still=None):
        self.c = np.zeros((n + 1, 3)); self.lean = np.zeros((n + 1, 2)); self.spin = np.zeros(n + 1)
        if still:
            self.c[:] = still['c']; self.lean[:] = still.get('lean', (0, 0)); self.spin[:] = still.get('spin', 0.0)

    def put(self, f):
        C.STATE['jar'] = True; C.put(self.c[f], self.lean[f], self.spin[f])

    def at(self, f):
        return self.c[f] + [0, 0, ZS], C.turn(self.lean[f], self.spin[f])

    def dict(self, f):
        return dict(c=[float(x) for x in self.c[f]], lean=[float(x) for x in self.lean[f]], spin=float(self.spin[f]))


def through(ts, vs, n):
    """Through the keys (at frames ts), standing still before the first and after the last."""
    p = CubicSpline(ts, np.array(vs, float), axis=0, bc_type='clamped'); return p(np.clip(np.arange(n + 1), ts[0], ts[-1]))


def carried(ks, ts, n, go, land, out=(10, 8, 11), back=(4, 6, 4)):
    """The glass through the keys' places: it leaves the ground at frame `go` and is down at `land`; sideways, leaning and turning
    begin `out` frames after it is up, when it is clear, and are over `back` frames before it lands."""
    g = Glass(n); G_ = [k.glass for k in ks]; mid = [(t, q) for t, q in list(zip(ts, G_))[1:-1] if go + 12 < t < land - 12]; a, b = G_[0], G_[-1]
    col = lambda f0, f1, get: through([f0, *(t for t, _ in mid), f1], [get(a), *(get(q) for _, q in mid), get(b)], n)
    g.c[:, 2] = col(go, land, lambda q: q['c'][2]); g.c[:, :2] = col(go + out[0], land - back[0], lambda q: q['c'][:2]); g.lean = col(go + out[1], land - back[1], lambda q: q.get('lean', (0, 0))); g.spin = col(go + out[2], land - back[2], lambda q: q.get('spin', 0.0))
    return g


# ------------------------------------------------------------------- his hands
class Rests:
    """Three points of a hand at rest (hand_pts'), and how it lies in a pose."""
    def __init__(self):
        P = {b: REST[b] for b in REST}; self.p = {s: W.hand_pts(P, s) for s in 'LR'}

    def of(self, P, s):
        M = P[f'hand.{s}'] @ np.linalg.inv(REST[f'hand.{s}']); return M[:3, :3], M[:3, 3]


RS = Rests()


def lies(k, s, ref):
    """Hand s of a key: its turn, and where its point `ref` (at rest) is, in the glass's own frame."""
    gl = k.glass or C.ON; o, R = np.array(gl['c'], float) + [0, 0, ZS], C.turn(gl.get('lean', (0, 0)), gl.get('spin', 0.0)); M, t = RS.of(pose(*unpack(k.v)), s)
    return Rot.from_matrix(R.T @ M), R.T @ (M @ ref + t - o)


def flat_ref(k, s):
    """The point of his palm (at rest) that lies on the glass in a key."""
    P = pose(*unpack(k.v)); C.put(**k.glass); X_ = C.skin().hand[W.shape(k.hand[s]), s].at(P); i = int(np.argmin(C.gap(X_))); M, t = RS.of(P, s); return M.T @ (X_[i] - t)


def turned(s, palm, fing):
    """How a hand is turned from rest to have its palm and its fingers that way."""
    def basis(f, q):
        f = B.A.unit(np.array(f, float)); q = np.array(q, float); q = B.A.unit(q - (q @ f) * f); return np.stack([f, q, np.cross(f, q)], 1)
    q0, f0 = SK.hand_dirs(REST, s); return basis(fing, palm) @ basis(f0, q0).T


def handway(s, stops, n, g):
    """The three points hand s goes through in each frame. stops: [(frame, what, key[, push])]. what: 'ball' or 'flat', held to
    the glass as in the key, or, with a push, that far off it (up from the ball, out from its side); 'air': where the key has
    it; 'way': key is (where its middle is, palm, fingers). Held, it is carried with the glass; between, it goes evenly by its stops."""
    stops = [(*q, 0.0)[:4] for q in stops]; ref = {'ball': C.BALL_IN[s], 'air': RS.p[s].mean(0)}; fl = [k for _, w, k, off in stops if w == 'flat']
    if fl:
        ref['flat'] = flat_ref(fl[0], s)
    held = lambda q: q[1] in ('ball', 'flat') and not q[3]; out = [None] * (n + 1); runs = []; i = 0
    while i < len(stops) - 1:                           # runs: held all along, or in the air from one hold to the next
        j = i + 1
        if held(stops[i]) and held(stops[j]) and stops[i][1] == stops[j][1]:
            while j + 1 < len(stops) and held(stops[j + 1]) and stops[j + 1][1] == stops[i][1]:
                j += 1
            runs.append(('held', stops[i:j + 1]))
        else:
            while j + 1 < len(stops) and not held(stops[j]):
                j += 1
            runs.append(('air', stops[i:j + 1]))
        i = j
    for kind, q in runs:
        ts = np.array([a[0] for a in q], float); w = q[0][1] if kind == 'held' else 'air'; r = ref[w]; Rs, ps = [], []
        for t, wh, k, off in q:
            if wh == 'way':
                o, Rg = g.at(int(t)); Rq, p = Rot.from_matrix(Rg.T @ turned(s, k[1], k[2])), Rg.T @ (np.array(k[0], float) - o)
            else:
                Rq, p = lies(k, s, r)
                if kind == 'held' and wh == 'ball':
                    p = np.array([0, 0, C.TALL])
                if off and wh == 'ball':
                    p = p + [0, 0, off]
                elif off and wh == 'flat':
                    x = lies(k, s, ref['flat'])[1]; p = p + off * B.A.unit(x - [0, 0, min(x[2], C.WALL_)])
            Rs.append(Rq); ps.append(p)
        f = np.arange(int(ts[0]), int(ts[-1]) + 1); u = f.astype(float)
        if kind == 'air':                               # (out of stillness, and into it)
            x = (f - ts[0]) / (ts[-1] - ts[0]); u = ts[0] + (ts[-1] - ts[0]) * np.array([0.35 * ease(a) + 0.65 * G.smooth(a) for a in x])
        P_ = (PchipInterpolator(ts, np.array(ps), axis=0) if kind == 'held' else CubicSpline(ts, np.array(ps), axis=0, bc_type='natural'))(u) if len(ts) > 2 else ps[0] + (ps[1] - ps[0]) * ((u - ts[0]) / (ts[-1] - ts[0]))[:, None]
        R__ = RotationSpline(ts, Rot.concatenate(Rs))(u)
        for a, fr in enumerate(f):
            o, Rg = g.at(fr); M = Rg @ R__[a].as_matrix(); out[fr] = o + Rg @ P_[a] + (RS.p[s] - r) @ M.T
    for f in range(n + 1):
        if out[f] is None:
            out[f] = out[int(stops[0][0])] if f < stops[0][0] else out[int(stops[-1][0])]
    return out


CLOSE = ['open', 'open_knob1', 'open_knob2', 'open_knob3', 'knob']


def shaped(marks, n):
    """The hand's shape in each frame: [(frame from which it has it, shape)]."""
    return [[h for f0, h in marks if f0 <= f][-1] for f in range(n + 1)]


def closing_in(f0, f1, a=0, b=4):
    """Marks: from CLOSE[a] to CLOSE[b] between two frames (either way)."""
    m = abs(b - a); d = 1 if b > a else -1; return [(0, CLOSE[a])] + [(int(round(f0 + (f1 - f0) * (i + 1) / m)), CLOSE[a + d * (i + 1)]) for i in range(m)]


# ------------------------------------------------------------------- him
LEAD = dict(hips=2.0, chest=0.0, head=4.0, eyes=7.0)


def flow(ks, ts, n, g, hands, shp, steps=(), sink=()):
    """The frames 0..n through the keys ks at frames ts without stopping at any. hands: {s: stops}; shp: {s: marks}; steps:
    [(foot, frame it leaves, frame it lands, from key, to key)]; sink: [(frame, how far his hips dip, how long)]."""
    V = np.array([k.v for k in ks]); pel = np.array([joints_posed(pose(*unpack(k.v)))['pelvis'] for k in ks]); clip = lambda x: np.clip(x, ts[0], ts[-1]); t = np.arange(n + 1, dtype=float)
    sp = CubicSpline(ts, V, axis=0, bc_type='clamped'); late = lambda d: sp(clip(t + d)); body = late(LEAD['hips']); chest = late(LEAD['chest']); head = late(LEAD['head']); arm = late(-1.0)
    pp = CubicSpline(ts, pel, axis=0, bc_type='clamped')(clip(t + LEAD['hips']))
    for f0, d, dur in sink:
        x = np.clip((t - f0) / dur, 0, 1); pp[:, 2] -= d * np.sin(math.pi * x ** 0.6) ** 2
    feet = {s: np.array([G.foot_of(k.v, s) for k in ks]) for s in 'LR'}; T = {}
    for s in 'LR':
        T[s] = np.repeat(feet[s][:1], n + 1, 0); T[s][:, 4] = CubicSpline(ts, feet[s][:, 4], bc_type='clamped')(clip(t)).clip(min(feet[s][:, 4]))
        for foot, f0, f1, a, b in steps:
            if foot != s:
                continue
            p, q = G.foot_of(a.v, s), G.foot_of(b.v, s); x = np.clip((t - f0) / (f1 - f0), 0, 1); e = np.array([G.smooth(i) for i in x])[:, None]
            m = t >= f0; way = p + (q - p) * e; T[s][m, :2] = way[m, :2]; T[s][m, 3] = way[m, 3]; T[s][:, 2] += 0.06 * np.sin(math.pi * x) ** 1.5; T[s][:, 4] += 0.11 * np.sin(math.pi * x ** 0.72) ** 1.8
    fc = CubicSpline(ts, np.array([k.face for k in ks]), axis=0, bc_type='clamped')(clip(t + 2)); ey = CubicSpline(ts, np.array([k.eyes for k in ks]), axis=0, bc_type='clamped')(clip(t + LEAD['eyes'])); cam = PchipInterpolator(ts, [k.cam for k in ks])(clip(t + LEAD['eyes'])) if len(ks) > 1 else np.full(n + 1, ks[0].cam)
    goal = {s: handway(s, st, n, g) for s, st in hands.items()}; shape = {s: shaped(m, n) for s, m in shp.items()}
    vs, low = [], []
    for f in range(n + 1):
        v = body[f].copy(); v[CHEST] = chest[f][CHEST]; v[HEAD] = head[f][HEAD]
        for s in 'LR':
            v[G.ARMS[s]] = arm[f][G.ARMS[s]]
        v = G.put_pelvis(v, pp[f]); j = joints_posed(pose(*unpack(v))); vs.append(v); low.append(min(G.reach(j[f'hip.{s}'], T[s][f]) for s in 'LR'))
    low = np.minimum(0.0, np.array(low)); low = gaussian_filter1d(np.array([low[max(0, i - 3):i + 4].min() for i in range(n + 1)]), 2.0, mode='nearest')
    prev = ks[0].v; miss, foot = {s: [] for s in 'LR'}, 0.0; q = []
    for f in range(n + 1):
        v = G.put_pelvis(vs[f], joints_posed(pose(*unpack(vs[f])))['pelvis'] + [0, 0, low[f]])
        for s in 'LR':
            v[G.LEG[s]] = prev[G.LEG[s]]
        v, o = G.legs(v, {s: T[s][f] for s in 'LR'}); foot = max(foot, *o); g.put(f)
        for s in goal:                                  # from where it was the frame before, so that it goes on the way it went
            if f:
                v[G.ARMS[s]] = 0.5 * v[G.ARMS[s]] + 0.5 * prev[G.ARMS[s]]
            v, m = SA.arm(v, s, goal[s][f], near=0.03, kind=shape[s][f], n=14, tol=1e-6); miss[s].append(m)
        prev = v; q.append(v)
    q = np.array(q); w = np.array([ease(min(f, n - f) / 3.0) for f in range(n + 1)])[:, None]
    for s in goal:                                      # his arms evened a little, and set to the glass again
        ix = G.ARMS[s]; q[:, ix] += (gaussian_filter1d(q[:, ix], 1.6, axis=0, mode='nearest') - q[:, ix]) * w
        for f in range(n + 1):
            g.put(f); q[f] = SA.arm(q[f], s, goal[s][f], near=0.05, kind=shape[s][f], n=8, tol=1e-6)[0]
    out = [SA.Key(q[f], fc[f], ey[f], float(np.clip(cam[f], 0, 1)), SA.LID, {s: shape[s][f] if s in shape else ks[0].hand[s] for s in 'LR'}) for f in range(n + 1)]
    return out, dict(foot=round(foot, 1), **{s: round(max(m), 1) for s, m in miss.items() if m})


def steer(fr, s, g, margin=0.10, its=5):
    """How far hand s has to slide out of the glass in each frame, along the way out, widened and evened (overlay_atlas.py's)."""
    n = len(fr) - 1; D = np.zeros((n + 1, 3)); S = [C.skin().hand[W.shape(k.hand[s]), s].at(pose(*unpack(k.v))) for k in fr]
    for _ in range(its):
        for f in range(n + 1):
            g.put(f); d = C.gap(S[f] + D[f]); i = int(np.argmin(d)); p = S[f][i] + D[f]
            if d[i] < margin:
                e = 1e-3; gr = np.array([(C.gap((p + e * u)[None])[0] - C.gap((p - e * u)[None])[0]) / (2 * e) for u in np.eye(3)]); D[f] += (margin - d[i]) * gr / max(np.linalg.norm(gr), 1e-9)
    m = np.linalg.norm(D, axis=1); wide = np.array([D[max(range(max(0, f - 3), min(n, f + 3) + 1), key=lambda i: m[i])] for f in range(n + 1)])
    return gaussian_filter1d(wide, 2.2, axis=0, mode='nearest') * np.array([ease(min(f, n - f) / 4.0) for f in range(n + 1)])[:, None]


def off_him(P, X_):
    return SA.CC.torso_sdf(SA.CC.to_rest(X_, P, ['hips', 'spine', 'chest']))


def round_him(fr, s, margin=0.045, its=4):
    """The three points hand s should go through so as to pass round his own body: pushed out of it where it is too near, the push widened and evened."""
    n = len(fr) - 1; D = np.zeros((n + 1, 3)); Ps = [pose(*unpack(k.v)) for k in fr]; S = [C.skin().hand[W.shape(k.hand[s]), s].at(P) for k, P in zip(fr, Ps)]
    for f in range(n + 1):
        for _ in range(its):
            d = off_him(Ps[f], S[f] + D[f]); i = int(np.argmin(d)); p = S[f][i] + D[f]
            if d[i] >= margin:
                break
            e = 4e-3; gr = np.array([off_him(Ps[f], (p + e * u)[None])[0] - off_him(Ps[f], (p - e * u)[None])[0] for u in np.eye(3)]); D[f] += (margin - d[i]) * gr / max(np.linalg.norm(gr), 1e-9)
    m = np.linalg.norm(D, axis=1); wide = np.array([D[max(range(max(0, f - 4), min(n, f + 4) + 1), key=lambda i: m[i])] for f in range(n + 1)])
    D = gaussian_filter1d(wide, 2.6, axis=0, mode='nearest') * np.array([ease(min(f, n - f) / 5.0) for f in range(n + 1)])[:, None]; return [W.hand_pts(P, s) + D[f] for f, P in enumerate(Ps)], float(m.max())


def free(a, b, n, g, hold={}, guide='LR', shp={}, **kw):
    """The frames 0..n from one stillness to another (shelf_atlas.into), his hands kept off the glass; hold: {s: stops} a hand that stays on it."""
    C.STATE['jar'] = False; guide = guide if g else ''; q, o = SA.into(a, b, n, **kw); fr = [a.copy()] + [q[f] for f in range(1, n + 1)]; foot = o; miss = 0.0
    for s, m in shp.items():
        for k, h in zip(fr, shaped(m, n)):
            k.hand = dict(k.hand, **{s: h})
    for s in 'LR':
        ix = G.ARMS[s]; A = []
        if s in hold:
            goal = handway(s, hold[s], n, g)
        elif s in guide:
            D = steer(fr, s, g); goal = [W.hand_pts(pose(*unpack(k.v)), s) + D[f] for f, k in enumerate(fr)]
            if np.abs(D).max() < 1e-6:
                continue
        else:
            continue
        C.STATE['jar'] = False
        for f, k in enumerate(fr):
            v, m = SA.arm(k.v.copy(), s, goal[f], near=0.03, kind=k.hand[s], n=24, tol=1e-7); A.append(v[ix]); miss = max(miss, m if s in hold else 0.0)
        A = np.array(A)
        if s not in hold or any(q[1] == 'way' for q in hold[s]):
            A = A + (gaussian_filter1d(A, 1.5, axis=0, mode='nearest') - A) * np.array([ease(min(f, n - f) / 3.0) for f in range(n + 1)])[:, None]
        for f in range(1, n + (s in hold)):
            fr[f].v = fr[f].v.copy(); fr[f].v[ix] = A[f]
    for s in 'LR':                                      # (a hand that goes round him: from behind him, or back there)
        for _ in range(2 if s not in hold or any(q[1] == 'way' for q in hold[s]) else 0):
            goal, m = round_him(fr, s); ix = G.ARMS[s]
            if m < 0.004:
                break
            A = np.array([SA.arm(k.v.copy(), s, goal[f], near=0.03, kind=k.hand[s], n=16, tol=1e-7)[0][ix] for f, k in enumerate(fr)]); A += (gaussian_filter1d(A, 1.5, axis=0, mode='nearest') - A) * np.array([ease(min(f, n - f) / 3.0) for f in range(n + 1)])[:, None]
            for f in range(1, n):
                fr[f].v = fr[f].v.copy(); fr[f].v[ix] = A[f]
    return fr, dict(foot=round(float(foot), 1), hold=round(miss, 1))


def breathe(k, n, nod=None, look=()):
    """He stands as he is and breathes; nod: (the frame it is lowest at, degrees); look: [(frame, eyes' x, y from where they are)]."""
    out = []; e = PchipInterpolator(*zip(*[(f, (x, y)) for f, x, y in ((0, 0, 0), *look, (n, 0, 0))])) if look else None
    for f in range(n + 1):
        q = k.copy(); b = math.sin(math.pi * f / n) ** 2; q.v[SA.I['chest.x']] -= 1.1 * b; q.v[SA.I['clav_x.L']] += 0.9 * b; q.v[SA.I['clav_x.R']] += 0.5 * b; q.v[SA.I['head.x']] += 0.7 * b
        if nod:
            q.v[SA.I['head.x']] += nod[1] * math.exp(-0.5 * ((f - nod[0]) / 4.6) ** 2) * ease(min(f, n - f) / 6.0); q.v[SA.I['neck.x']] += 0.4 * nod[1] * math.exp(-0.5 * ((f - nod[0] + 1.5) / 5.0) ** 2) * ease(min(f, n - f) / 6.0)
        if e is not None:
            q.eyes = q.eyes + e(f)
        out.append(q)
    return out, {}


# ------------------------------------------------------------------- the act
# Each part: (how many of its first frames lie over the last of the part before it, what makes it). Parts meet in a key, and
# where they overlap what each still has to go is added up: he never stops between two things.
OUT_L = (0.20, -1.10, ZS + 2.62)                          # his near hand's way between the ball and the piece: in front of him, its thumb up


def to_it(K):
    n = 52; g = Glass(n, K['beside'].glass)            # his eyes, his head, his hands round to the front of him; then the step, and they rise with it
    return *free(K['beside'], K['near'], n, g, order='LR', feet=((0.30, 0.63), (0.59, 0.93)), arms=(0.04, 0.98), trunk=(0.23, 1.0), head=(0.02, 0.52), shp=dict(L=[(0, 'open'), (n - 14, 'open_knob1'), (n - 6, 'open_knob2')]), via=dict(L={'ua_x.L': 18.0, 'fa_x.L': 22.0}, R={'fa_x.R': 16.0})), g


def lift(K):
    ks = [K[k] for k in ('near', 'grip', 'load', 'up', 'over', 'down')]; ts = [0, 10, 19, 48, 73, 98]; n = 104; g = carried(ks[1:], ts[1:], n, 21, 99)
    L = [(0, 'ball', K['near'], 0.001)] + [(t, 'ball', k) for t, k in zip(ts[1:], ks[1:])] + [(n, 'ball', K['down'])]; R = [(0, 'flat', K['near'], 0.001), (12, 'flat', K['grip'])] + [(t, 'flat', k) for t, k in zip(ts[2:], ks[2:])] + [(n, 'flat', K['down'])]
    return *flow(ks, ts, n, g, dict(L=L, R=R), dict(L=[(0, 'open_knob2'), (5, 'open_knob3'), (9, 'knob')], R=[(0, 'rub')]), steps=[('R', 50, 70, K['up'], K['over']), ('L', 76, 92, K['over'], K['down'])], sink=[(97, 0.035, 7)]), g


def over_to(K):
    n = 46; g = Glass(n, K['down'].glass); d, r = K['down'], K['rest']
    L = [(0, 'ball', d), (4, 'ball', d), (12, 'ball', d, 0.26), (23, 'way', (OUT_L, (-0.80, 0.0, -0.45), (0.05, -0.95, 0.25))), (n - 6, 'air', r)]; R = [(0, 'flat', d), (9, 'flat', d), (18, 'flat', d, 0.24), (28, 'ball', r, 0.24), (37, 'ball', r), (n, 'ball', r)]
    return *flow([d, r], [4, n - 5], n, g, dict(L=L, R=R), dict(L=closing_in(4, 16, 4, 0), R=[(0, 'rub'), (16, 'open'), (29, 'open_knob1'), (31, 'open_knob2'), (34, 'open_knob3'), (36, 'knob')])), g


def shown(K):
    n = 84; r, q = K['rest'], K['look']; g = Glass(n, r.glass)
    return *flow([r, r, q, q, r, r], [0, 14, 34, 48, 68, n], n, g, dict(R=[(0, 'ball', r), (n, 'ball', r)]), dict(R=[(0, 'knob')])), g


def take(K):
    n = 42; g = Glass(n, K['down'].glass); d, r = K['down'], K['rest']
    L = [(0, 'air', r), (4, 'air', r), (17, 'way', (OUT_L, (-0.80, 0.0, -0.45), (0.05, -0.95, 0.25))), (28, 'ball', d, 0.26), (38, 'ball', d), (n, 'ball', d)]; R = [(0, 'ball', r), (4, 'ball', r), (13, 'ball', r, 0.24), (23, 'flat', d, 0.24), (34, 'flat', d), (n, 'flat', d)]
    return *flow([r, d], [2, n - 5], n, g, dict(L=L, R=R), dict(L=closing_in(26, 37, 0, 4), R=[(0, 'knob'), (6, 'open_knob3'), (8, 'open_knob2'), (10, 'open_knob1'), (13, 'open'), (24, 'rub')])), g


def back(K):
    ks = [K[k] for k in ('down', 'over', 'up', 'load', 'grip', 'near')]; ts = [2, 32, 59, 88, 95, 106]; n = 106; g = carried(ks[:4], ts[:4], n, 7, 87, out=(3, 5, 4), back=(9, 7, 9))
    L = [(0, 'ball', K['down'])] + [(t, 'ball', k) for t, k in zip(ts[1:5], ks[1:5])] + [(n, 'ball', K['near'], 0.001)]; R = [(0, 'flat', K['down'])] + [(t, 'flat', k) for t, k in zip(ts[1:4], ks[1:4])] + [(94, 'flat', K['grip']), (n, 'flat', K['near'], 0.001)]
    return *flow(ks, ts, n, g, dict(L=L, R=R), dict(L=[(0, 'knob'), (97, 'open_knob3'), (101, 'open_knob2')], R=[(0, 'rub')]), steps=[('L', 10, 26, K['down'], K['over']), ('R', 36, 56, K['over'], K['up'])], sink=[(1, 0.045, 10)]), g


def away(K):
    n = 52; g = Glass(n, K['beside'].glass)
    return *free(K['near'], K['beside'], n, g, order='RL', feet=((0.10, 0.43), (0.40, 0.74)), arms=(0.08, 1.0), trunk=(0.02, 0.80), head=(0.02, 0.60), shp=dict(L=[(0, 'open_knob2'), (6, 'open_knob1'), (12, 'open')]), via=dict(L={'ua_x.L': 18.0, 'fa_x.L': 22.0}, R={'fa_x.R': 16.0})), g


# 'Presents the piece': he leans in to look, straightens and turns to you, and opens his hand toward it.
def scoop(a, b, cx, ts, out=True, s='L'):
    """A hand (s: the near one) from behind his back to an open palm (or back): round his hip, its fingers down, forward, and up as the palm
    turns open: not through the air by his shoulder, which looks like a wave. cx: where the middle of him is; ts: the frames of its stops."""
    w = [((cx + 0.74, 0.50, ZS + 1.72), (-0.75, 0.45, 0.30), (-0.25, -0.05, -0.97)), ((cx + 0.88, 0.02, ZS + 1.74), (-0.95, -0.10, 0.10), (0.08, -0.30, -0.95)), ((cx + 0.96, -0.46, ZS + 1.94), (-0.50, -0.35, 0.79), (0.62, -0.62, -0.48))]
    if s == 'R':
        w = [((2 * cx - p[0], *p[1:]), *((-d[0], *d[1:]) for d in q)) for p, *q in w]
    return {s: [(ts[0], 'air', a)] + [(t, 'way', q) for t, q in zip(ts[1:4], w if out else w[::-1])] + [(ts[4], 'air', b)]}


def look_in(K):
    n = 38; g = Glass(n, K['beside'].glass); return *free(K['beside'], K['peer'], n, g, head=(0.04, 0.70), trunk=(0.14, 0.98), arms=(0.14, 1.0)), g


def peering(K):
    n = 46; g = Glass(n, K['beside'].glass); return *breathe(K['peer'], n, look=((12, 0, 0), (19, 5, 3), (28, 5, 3), (35, -2, -3))), g


def turns(K):
    n = 48; g = Glass(n, K['beside'].glass); return *free(K['peer'], K['offer'], n, g, guide='', hold=scoop(K['peer'], K['offer'], -0.62, (3, 14, 22, 31, n)), head=(0.02, 0.60), trunk=(0.05, 0.80), arms=(0.10, 1.0), past=0.05), g


def offered(K):
    n = 62; g = Glass(n, K['beside'].glass); return *breathe(K['offer'], n, nod=(20, 5.0)), g


def at_ease(K):
    n = 48; g = Glass(n, K['beside'].glass); return *free(K['offer'], K['beside'], n, g, guide='', hold=scoop(K['offer'], K['beside'], -0.70, (0, 15, 24, 32, n - 2), False), arms=(0.04, 0.96), trunk=(0.12, 0.96)), g


# 'But this one is', over an empty jar (the page for an address that isn't there): what 'present' does as far as his open hand,
# and from there across, to the words on his other side: as the one hand goes home behind him the other opens, his weight goes
# over to the other foot, his eyes and his head go first. Then to you, a nod, and at ease again.
SETS_OFF = ((0.15, 0.50), (0.44, 0.87))                  # (his weight goes over 0.14 before the first foot does: any earlier, and he starts at full speed)


def across(K):
    n = 54; g = Glass(n, K['beside'].glass); o, w = K['offer'], K['way']
    return *free(o, w, n, g, guide='', hold={**scoop(o, w, -0.55, (0, 14, 23, 32, 48), False), **scoop(o, w, -0.42, (5, 18, 27, 37, n), s='R')}, feet=SETS_OFF, head=(0.0, 0.56), trunk=(0.06, 0.86), arms=(0.04, 1.0)), g


def to_you(K):
    n = 32; g = Glass(n, K['beside'].glass); return *free(K['way'], K['here'], n, g, guide='', head=(0.0, 0.78), trunk=(0.04, 0.92), arms=(0.04, 1.0), past=0.05), g


def here(K):
    n = 58; g = Glass(n, K['beside'].glass); return *breathe(K['here'], n, nod=(18, 5.0)), g


def rests(K):
    n = 48; g = Glass(n, K['beside'].glass); return *free(K['here'], K['beside'], n, g, guide='', hold=scoop(K['here'], K['beside'], -0.52, (0, 15, 24, 32, n - 2), False, 'R'), feet=SETS_OFF, arms=(0.04, 0.96), trunk=(0.12, 0.96)), g


# 'Shows you to the next one': out of the way, with a slight bow, his hand going out toward the arrow; upright: after you.
def waits(K):
    return *breathe(K['ease'], 24), None


def steps_aside(K):
    n = 50; return *free(K['ease'], K['aside'], n, Glass(n, C.ON), guide='', hold=scoop(K['ease'], K['aside'], -0.32, (6, 18, 26, 35, n)), order='RL', feet=((0.12, 0.46), (0.44, 0.80)), head=(0.0, 0.60), trunk=(0.08, 0.95), arms=(0.14, 1.0)), None


def rises(K):
    return *free(K['aside'], K['after'], 32, None, head=(0.06, 0.80), trunk=(0.0, 0.88), arms=(0.04, 1.0), past=0.05), None


def after_you(K):
    return *breathe(K['after'], 64, nod=(18, 5.0)), None


def home(K):
    n = 50; return *free(K['after'], K['ease'], n, Glass(n, C.ON), guide='', hold=scoop(K['after'], K['ease'], -0.28, (0, 15, 24, 32, n - 2), False), order='LR', feet=((0.18, 0.52), (0.50, 0.84)), arms=(0.04, 0.96), trunk=(0.12, 0.96)), None


ACTS = dict(lift=dict(to_it=(0, to_it), lift=(9, lift), over_to=(4, over_to), shown=(5, shown), take=(4, take), back=(4, back), away=(8, away)),
            present=dict(look_in=(0, look_in), peering=(4, peering), turns=(3, turns), offered=(5, offered), at_ease=(3, at_ease)),
            match=dict(look_in=(0, look_in), peering=(4, peering), turns=(3, turns), offered=(5, offered), across=(14, across), to_you=(6, to_you), here=(5, here), rests=(3, rests)),
            next=dict(waits=(0, waits), steps_aside=(2, steps_aside), rises=(8, rises), after_you=(5, after_you), home=(3, home)))


def make(a):
    keys_, act, name = a; K = keys(keys_); t = time.time(); fr, o, g = ACTS[act][name][1](K); return name, fr, o, [g.dict(f) if g else None for f in range(len(fr))], time.time() - t


def joined(done, act):
    """One run of frames from the parts, laid over each other where they meet."""
    seq, notes = [], {}
    for name, (m, _) in ACTS[act].items():
        if name not in done:
            continue
        fr, o, gl = done[name]; m = min(m, len(seq)); key = fr[0]; notes[name] = dict(start=max(0, len(seq) - m - 1) if m else 0, **o)
        if m:                                           # the last m + 1 frames of what there is, and the first m + 1 of this
            for i in range(m + 1):
                a, ga = seq[len(seq) - 1 - m + i]; b = fr[i]; k = b.copy(); k.v = a.v + b.v - key.v; k.face = a.face + b.face - key.face; k.eyes = a.eyes + b.eyes - key.eyes; k.cam = float(np.clip(a.cam + b.cam - key.cam, 0, 1)); seq[len(seq) - 1 - m + i] = (k, gl[i])
            seq += list(zip(fr[m + 1:], gl[m + 1:]))
        else:
            seq += list(zip(fr[1:] if seq else fr, gl[1:] if seq else gl))
    return seq, notes


# ------------------------------------------------------------------- checking and drawing
def check(D):
    """Jolts (the shelf's measure: |Q[f] - (Q[f-1] + Q[f+1]) / 2| in px of a 1440 page, and frame-to-frame speed), and what goes into the glass."""
    inv = np.linalg.inv(REST['head']); Q, gp = [], []; sk = C.skin()
    for st, g in D['frames']:
        P = pose(st['rot'], st['loc']); M = P['head'] @ inv; j = joints_posed(P); Q.append([(M @ [0, -1.0, 0, 1])[:3], (M @ [0, 0, 1.2, 1])[:3], P['hand.L'][:3, 3], j['hand_end.L'], P['hand.R'][:3, 3], j['hand_end.R'], j['elbow.L'], j['elbow.R'], j['knee.L'], j['knee.R']])
        C.STATE['jar'] = bool(g); C.put(**(g or C.ON)); gp.append([float(C.gap(sk.hand[W.shape(st['hand_' + s]), s].at(P)).min()) for s in 'LR'] + [min(float(C.gap(sk.slv[s].at(P)).min()) for s in 'LR'), float(C.gap(deform(P, 'head', sk.head)).min()), min(float(C.gap(p.at(P)).min()) for p in sk.body + sk.legs)] + [float(SA.CC.torso_sdf(SA.CC.to_rest(sk.hand[W.shape(st['hand_' + s]), s].at(P), P, ['hips', 'spine', 'chest'])).min()) for s in 'LR'])
    Q = np.array(Q); j = np.linalg.norm(Q[1:-1] - 0.5 * (Q[2:] + Q[:-2]), axis=2) * 100; gp = np.array(gp); seg = sorted((m['start'], n) for n, m in D['notes'].items()); where = lambda i: [n for s, n in seg if s <= i][-1]
    for c, n in enumerate(('nose', 'crown', 'wrist L', 'tips L', 'wrist R', 'tips R', 'elbow L', 'elbow R', 'knee L', 'knee R')):
        f = int(j[:, c].argmax()) + 1; print(f'  jolt {n:8s} {j[:, c].max():5.2f} at {f} ({where(f)})')
    for c, n in ((5, 'hand L'), (6, 'hand R')):
        print(f'  off his own body: {n} nearest {gp[:, c].min() * 100:+.1f} at {int(gp[:, c].argmin())}')
    for c, n in enumerate(('hand L', 'hand R', 'sleeves', 'head', 'body')):
        bad = np.nonzero(gp[:, c] < -0.02)[0]; print(f'  into the glass: {n:8s} worst {gp[:, c].min() * 100:+.1f} at {int(gp[:, c].argmin())}', f'frames {bad.min()}..{bad.max()} ({len(bad)})' if len(bad) else '')
    return j, gp


CROP = (640, 0, 1400, 760)


CROP_NEXT = (760, 250, 1320, 560)


def draw_job(a):
    pkl, page, out, idx = a
    from PIL import Image
    from cpu_view import Figure
    D = pickle.load(open(pkl, 'rb')); fig = Figure(); nxt = D['frames'][0][1] is None; m = 2 if nxt else 1; x0, y0, x1, y1 = CROP_NEXT if nxt else CROP
    bg = np.asarray(Image.open(page).convert('RGB').crop((x0 * m, y0 * m, x1 * m, y1 * m)), float) / 255; h, w = bg.shape[:2]
    for i in idx:
        st, g = D['frames'][i]; im = C.picture(fig, dict(st, glass=g), bg, 2, x0, y0, cam=C.next_camera(2 * m, w * 2, h * 2, x0, y0) if nxt else None); Image.fromarray((np.clip(im, 0, 1) * 255 + 0.5).astype(np.uint8)).save(f'{out}/f_{i:04d}.png', compress_level=1)
    return len(idx)


if __name__ == '__main__':
    if sys.argv[1] == '--check':
        check(pickle.load(open(sys.argv[2], 'rb'))); sys.exit()
    if sys.argv[1] == '--draw':
        from concurrent.futures import ProcessPoolExecutor
        pkl, page, out = sys.argv[2:5]; os.makedirs(out, exist_ok=True); ev = int(sys.argv[5]) if len(sys.argv) > 5 else 1; J = int(os.environ.get('JOBS', 5)); idx = list(range(0, len(pickle.load(open(pkl, 'rb'))['frames']), ev))
        with ProcessPoolExecutor(J) as ex:
            print(sum(ex.map(draw_job, [(pkl, page, out, idx[j::J]) for j in range(J)])), 'frames'); sys.exit()
    from concurrent.futures import ProcessPoolExecutor
    t0 = time.time(); out, act = sys.argv[2:4]; store = out + '.parts'; done = pickle.load(open(store, 'rb')) if os.path.exists(store) else {}
    names = sys.argv[4].split(',') if len(sys.argv) > 4 else list(ACTS[act]); C.skin()
    if names != ['-']:
        with ProcessPoolExecutor(int(os.environ.get('JOBS', 5))) as ex:
            for name, fr, o, gl, t in ex.map(make, [(sys.argv[1], act, n) for n in sorted(names, key=lambda n: n not in ('lift', 'back'))]):
                done[name] = (fr, o, gl); print(name, len(fr) - 1, o, f'{t:.0f}s', flush=True); pickle.dump(done, open(store, 'wb'))
    if act == 'next':                                   # (seen level there: his eyes meet that camera, and his face needs no bringing round)
        SA.E.CAM = [0.0, -17.5 * math.cos(math.radians(C.NEXT['el'])), ZS + 2.8 + 17.5 * math.sin(math.radians(C.NEXT['el']))]
    seq, notes = joined(done, act); D = dict(frames=[(SA.state(k if act == 'next' else SA.faced((k, {}, None))), g) for k, g in seq], notes=notes, act=act); pickle.dump(D, open(out, 'wb'))
    print(f'{len(seq)} frames {time.time() - t0:.0f}s', {n: m['start'] for n, m in notes.items()}); check(D)
