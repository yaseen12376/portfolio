"""The Work act in motion: every frame between its key poses (solve_work_act.py).

The whole clip is solved as one problem. A planned curve runs through the key
poses (monotone, so nothing overshoots a key; joints further from the hips a
frame or two later). Then all frames are corrected together so that each one
holds its contacts (hands on the roof, the walking hand's path over the
counting line, feet, nothing through the store or himself), while the corrections
themselves must change smoothly from frame to frame. Solving each frame on its
own is what made the Contact act zig-zag and need a second pass.

Corrections of neighbouring frames are tied by their second difference, so the
normal matrix is a narrow band and solves in well under a second; the time goes
into each frame's derivatives, which are spread over a few processes.

usage: python inbetween_work_act.py [out.json] [iterations]   -> work_act.json
"""
import os, sys, json, math, time
for _v in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'NUMBA_NUM_THREADS'):
    os.environ.setdefault(_v, '1')
import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d
from scipy.linalg import solveh_banded
from scipy.spatial.transform import Rotation as Rot, Slerp
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import work_act_rig as W  # noqa: E402
import solve_work_act as SA  # noqa: E402
import solve_work_idle as SI  # noqa: E402
import clips as CL  # noqa: E402
from rigfk import pose, joints_posed, deform, REST, BD  # noqa: E402

CC, K, A = W.CC, W.K, W.A
N, NB = len(W.HUB), W.NB
LAST = 258                                              # the last frame; the hub again
ease = SI.ease


def ramp(t, a, b):
    """0 before a, 1 after b."""
    return ease((t - a) / float(b - a))


def span(t, a, b, c, d):
    return ramp(t, a, b) * (1.0 - ramp(t, c, d))


# ------------------------------------------------------------------ timing
# frame, key pose. The holds are short and never quite still (breath, head).
ROWS = [(0, 'hub'), (9, 'hub'), (20, 'notice'), (25, 'notice'), (34, 'watch this'), (43, 'watch this'), (50, 'ready'), (61, 'lift'), (71, 'over the wall'),
        (80, 'out side'), (86, 'out side'), (105, 'in side'), (111, 'in side'), (118, 'dance'), (150, 'dance'), (161, 'look, it works'), (184, 'look, it works'),
        (195, 'out side'), (204, 'over the wall'), (215, 'lift'), (228, 'home, smirk'), (239, 'home, smirk'), (255, 'hub'), (LAST, 'hub')]
LATE = dict(root=0.0, hips=0.0, spine=0.8, chest=1.6, neck=1.0, head=1.0, thigh=0.0, shin=0.0, foot=0.0)      # overlap, frames behind
# The left hand lies on the right wrist, so it is first off and last back: it
# hangs in the air while the right one slides out from under it, then plants.
L_OFF, L_UP, L_GO, L_ON = 43, 50, 57, 66
L_OUT, L_OVER, L_DOWN, L_BACK = 208, 216, 223, 230
R_OFF, R_BACK = 48, 223
# feet: the right steps out to his right and back, the left leaves the floor once the weight is over
RF = (50, 63, 209, 222)
LF = (64, 73, 194, 207)

# --- the little person his hand plays, from DOWN to AWAY. dx: metres outside
# (+) or inside (-) the line; leg: the walking shape (12 to two steps, 0 and 6
# with the legs apart). It lands on the shop front's beam, hops down, strolls in,
# dances on the line, strolls out backwards and hops back up.
DOWN, AWAY = 80, 195
OFF_BEAM, IN, HOPS, OUT, ON_BEAM = (86, 93), (93, 106), (118, 126, 134, 142, 150), (179, 188), (188, 195)      # hops: take-offs, the last is a landing
TADA = (163, 170, 177)                                  # two in place: "it works"
PLAY_DX = [(DOWN, 0.45), (OFF_BEAM[0], 0.45), (IN[0], 0.10), (IN[1], -0.24), (111, -0.24), (HOPS[0], -0.10)] + [(f, 0.10 * (-1) ** (i + 1)) for i, f in enumerate(HOPS) if i] \
    + [(OUT[0], -0.10), (OUT[1], 0.10), (AWAY, 0.45)]
PLAY_LEG = [(0, -10), (66, -10), (DOWN, -2), (OFF_BEAM[0], -2), (IN[0], 6), (IN[1], 24), (111, 24), (HOPS[0], 18)] + [(f, 18 + 6 * i) for i, f in enumerate(HOPS) if i] \
    + [(TADA[0], 42), (TADA[1], 48), (TADA[2], 54), (OUT[0], 54), (OUT[1], 42), (AWAY, 34), (207, 30), (LAST, 30)]
# dancing outward, the leading foot comes down on the beam's edge (its top is
# 1.74 m), so those landings are that much higher
PLAY_UP = [(OFF_BEAM[0], SA.BEAM), (OFF_BEAM[1], 0.07), (IN[0] + 6, 0.0)] + [(f, 0.16 * (i % 2)) for i, f in enumerate(HOPS)] + [(OUT[1] - 5, 0.0), (ON_BEAM[0], 0.07), (ON_BEAM[1], SA.BEAM)]


def hop(t, up=0.20, at=(HOPS, TADA, OFF_BEAM, ON_BEAM)):
    """Height of the hops (metres), with the dip before and after each."""
    y = 0.0
    for fs in at:
        for a, b in zip(fs, fs[1:]):
            u = (t - a) / (b - a)
            y += up * (1.0 if fs is HOPS else 0.7) * 4 * u * (1 - u) if 0 < u < 1 else 0.0
        for f in fs if fs in (HOPS, TADA) else ():                        # (by the beam there is no room to dip)
            y -= 0.045 * max(0.0, 1 - abs(t - f) / 2.5)
    return y


def linear(rows, t):
    return float(np.interp(t, *zip(*rows)))


def play_dx(t):
    """Walks at an even pace, hops on an even arc."""
    if IN[0] <= t <= IN[1] or OUT[0] <= t <= OUT[1]:
        a, b = IN if t <= IN[1] else OUT
        u = (t - a) / (b - a)
        return linear(PLAY_DX, a) + (linear(PLAY_DX, b) - linear(PLAY_DX, a)) * (0.6 * u + 0.4 * ease(u))
    return linear(PLAY_DX, t)


def stepping(t):
    return span(t, IN[0] - 1, IN[0] + 2, IN[1] - 2, IN[1] + 1) + span(t, OUT[0] - 1, OUT[0] + 2, OUT[1] - 2, OUT[1] + 1)


def beat(t, late=0.0, look=1.0):
    """1 as the little person lands, falling away: what the rest of him bounces
    to. look: how much of it while he looks at you (a nod there shuts his eyes)."""
    t = t - late
    return (look if t > HOPS[-1] + 5 else 1.0) * sum(max(0.0, 1 - abs(t - f) / 4.0) ** 2 * (3 - 2 * max(0.0, 1 - abs(t - f) / 4.0)) for f in OFF_BEAM[1:] + HOPS[1:] + TADA[1:])


def play_hand(t, base):
    """Where the walking hand is at frame t: (wrist, turn). base: its turn in
    the dance pose."""
    dx = play_dx(t)
    walk = stepping(t)
    ph = math.pi * linear(PLAY_LEG, t) / 6.0
    up = linear(PLAY_UP, t) + hop(t) + 0.045 * walk * abs(math.sin(ph))
    x = np.array([1.0, 0.0, 0.0]); h = SA.HANG / np.linalg.norm(SA.HANG)
    n = np.cross(h, x)
    d1 = play_dx(t - 1.0)                                                   # the legs swing out past the hips, a frame behind
    tilt = (9.0 if d1 > 0 else 13.0) * d1 / 0.10 * span(t, HOPS[0] - 5, HOPS[0], HOPS[-1], TADA[0]) + walk * (7.0 if t < 130 else -6.0)
    R = Rot.from_rotvec(n * math.radians(tilt)) * Rot.from_rotvec(h * math.radians(9.0 * walk * math.cos(ph))) * Rot.from_rotvec(x * math.radians(4.0 * walk * math.sin(ph))) * base
    p = SA.hips(dx, SA.AT_H + up)
    return p - R.apply(W.HIP * W.MIR - np.array(W.mx(W.J['wrist'], -1.0), float)), R


def fk(v):
    P = pose(*W.unpack(v))
    return P, joints_posed(P)


def headlook(P):
    M = (P['head'] @ np.linalg.inv(REST['head']))[:3, :3]
    f, u = M @ np.array([0, -1.0, 0]), M @ np.array([0, 0, 1.0])
    az, pitch = math.degrees(math.atan2(f[0], -f[1])), math.degrees(math.asin(f[2]))
    w = W.look_dir(az, pitch)
    side = A.unit(np.cross(w, [0, 0, 1.0])); up = np.cross(side, w)
    return np.array([az, pitch, math.degrees(math.atan2(u @ side, u @ up))])


def track(rows, vals, t, sigma=1.4):
    """A curve through the rows, rounded off a little (never at the ends)."""
    f = PchipInterpolator(rows, np.asarray(vals, float), axis=0, extrapolate=False)
    full = np.arange(0, LAST + 1)
    y = f(np.clip(full, rows[0], rows[-1]))
    y = gaussian_filter1d(y, sigma, axis=0, mode='nearest')
    i = np.clip(np.asarray(t, float), 0, LAST)
    a = np.floor(i).astype(int); b = np.minimum(a + 1, LAST)
    w = (i - a).reshape(i.shape + (1,) * (y.ndim - 1))
    return y[a] * (1 - w) + y[b] * w


class HandPath:
    """A hand's way through space: its wrist on a smooth curve, its turn blended
    the short way round, so it never goes through a pose joint angles invent."""
    def __init__(self, s, rows):
        q = np.array(W.mx(W.J['wrist'], 1.0 if s == 'L' else -1.0), float)
        e = np.array(W.mx(W.J['hand_end'], 1.0 if s == 'L' else -1.0), float)
        self.pts = np.vstack([q, e, q + np.array([0.0, 0.2, -0.1])]) - q        # hand_pts' own three
        f = [a for a, _, _ in rows]
        full = np.arange(LAST + 1)
        self.p = gaussian_filter1d(PchipInterpolator(f, [p for _, p, _ in rows], axis=0)(full), 1.0, axis=0, mode='nearest')
        R = Rot.concatenate([r for _, _, r in rows])
        t = PchipInterpolator(f, np.arange(len(f)), axis=0)(full)
        u = gaussian_filter1d(np.array([ease(x - math.floor(x)) + math.floor(x) if x < len(f) - 1 else x for x in t]), 1.0, mode='nearest')
        self.r = Slerp(np.arange(len(f)), R)(np.clip(u, 0, len(f) - 1)).as_matrix()

    def at(self, t):
        return self.p[t] + self.pts @ self.r[t].T


def hand_paths(info):
    def of(n, s):
        M = (info[n][0][f'hand.{s}'] @ np.linalg.inv(REST[f'hand.{s}']))[:3, :3]
        return info[n][1][f'wrist.{s}'], Rot.from_matrix(M)
    hub, lift, over, out = [{s: of(n, s) for s in 'LR'} for n in ('hub', 'lift', 'over the wall', 'out side')]
    mid = lambda a, b, u: Slerp([0, 1], Rot.concatenate([a[1], b[1]]))(u)
    v = lambda *a: np.array(a, float)
    h, p = hub['L'], out['L']
    # up off the wrist, wait there, over and down onto the roof
    L = [(0, *h), (L_OFF, *h), (L_UP, h[0] + v(0.08, 0.06, 0.18), h[1]), (L_GO, h[0] + v(0.06, 0.10, 0.22), mid(h, p, 0.12)), (L_ON, *p), (L_OUT, *p),
         (L_OVER, h[0] + v(0.06, 0.10, 0.22), mid(h, p, 0.12)), (L_DOWN, h[0] + v(0.07, 0.05, 0.17), h[1]), (L_BACK, *h), (LAST, *h)]
    h, q, o = hub['R'], lift['R'], over['R']
    a, b = h[0] + v(-0.42, 0.12, 0.05), h[0] + v(-0.82, 0.36, 0.14)        # out low under the left one, then up
    base = of('dance', 'R')[1]
    R = [(0, *h), (R_OFF, *h), (R_OFF + 5, a, mid(h, q, 0.12)), (R_OFF + 9, b, mid(h, q, 0.5)), (R_OFF + 13, q[0] + v(-0.06, -0.15, 0.0), q[1]), (71, *o), (DOWN, *play_hand(DOWN, base)),
         (AWAY, *play_hand(AWAY, base)), (204, *o), (R_BACK - 12, q[0] + v(-0.06, -0.15, 0.0), q[1]), (R_BACK - 8, b, mid(h, q, 0.5)), (R_BACK - 4, a, mid(h, q, 0.12)), (R_BACK, *h), (LAST, *h)]
    L, R = HandPath('L', L), HandPath('R', R)
    for t in range(DOWN, AWAY + 1):                                        # over the line: the little person's own way
        R.p[t], r = play_hand(t, base)
        R.r[t] = r.as_matrix()
    return L, R


def arms_first(T, X, HL, HR):
    """The planned arms: fitted to the hands' paths frame by frame, out from the
    hub at either end, then handed over to the key poses' own arms."""
    sk = W.skin()
    X = X.copy()
    from scipy.optimize import least_squares
    way_out = {}
    HALF = 130
    for seq in (range(R_OFF - 8, HALF), range(R_BACK + 10, HALF - 1, -1)):
        x = X[seq[0], NB:].copy()
        for t in seq:
            rot, loc = W.unpack(X[t])

            def res(a):
                P = pose(K.arm_unpack(a, rot), loc)
                r = [30.0 * (W.hand_pts(P, 'L') - HL.at(t)).ravel(), 30.0 * (W.hand_pts(P, 'R') - HR.at(t)).ravel(), 0.02 * (a - X[t, NB:]), 0.03 * (a - x)]
                for s in 'LR':
                    V = sk.slv[s].at(P)
                    r.append(40.0 * CC.depth(CC.torso_sdf(CC.to_rest(V, P, ['hips', 'spine', 'chest'])) - 0.008, sk.torso0[s]))
                    r.append(W.hinge(W.STORE.gap(V), 30.0, 0.004))
                return np.concatenate(r)
            fit = lambda a: least_squares(res, np.clip(a, W.LO[NB:] + 1e-3, W.HI[NB:] - 1e-3), bounds=(W.LO[NB:], W.HI[NB:]), x_scale=np.full(18, 10.0),
                                          diff_step=1e-4, max_nfev=40)
            q = fit(x)
            back = way_out.get(R_OFF + R_BACK - t) if t >= HALF and t > AWAY - 4 else None        # home is the way out again, backwards
            if back is not None:
                q = min((q, fit(back)), key=lambda a: a.cost)
            x = q.x
            if t < HALF:
                way_out[t] = x
            w = span(t, R_OFF - 6, R_OFF, R_BACK + 2, R_BACK + 8)
            X[t, NB:] = X[t, NB:] * (1 - w) + x * w
    X[:, NB:] = gaussian_filter1d(X[:, NB:], 0.7, axis=0, mode='nearest')
    return X


def hand_R(t):
    if t < 57 or t > 217:
        return 'open'
    if t < 66 or t > 207:
        return 'fist'
    return f'w{int(round(linear(PLAY_LEG, t))) % 12:02d}'


def plan():
    """The planned curve and what each frame must do."""
    ks = {k['name']: k for k in json.load(open(os.path.join(HERE, 'work_act_keys.json')))['keys']}
    V = {n: W.pack({b: tuple(v) for b, v in k['rot'].items()}, {b: tuple(v) for b, v in k['loc'].items()}) for n, k in ks.items()}
    T = np.arange(LAST + 1)
    f = [a for a, _ in ROWS]
    Y = np.array([V[n] for _, n in ROWS])
    X = np.zeros((len(T), N))
    i = 0
    for b, ax in W.BV:
        d = LATE[b.rstrip('@').split('.')[0]]
        for _ in ax:
            # an overlap must not carry past the ends: the last frames are the hub's
            X[:, i] = track(f, Y[:, i], np.maximum(0, T - d)); i += 1
    X[:, NB:] = track(f, Y[:, NB:], T, 1.0)
    # he breathes through the holds
    br = np.zeros(len(T))
    for q, u, o, d in ((99, 9, 16, 1.0), (149, 13, 24, 1.3)):
        br += np.array([SI.breath(t, [(q, u, o, d)]) for t in T])
    X[:, W.IDX['chest.x']] -= 1.6 * br; X[:, W.IDX['head.x']] += 0.9 * br; X[:, W.IDX['neck.x']] += 0.6 * br

    # the game is his whole body's: he bounces as the little person lands, his
    # shoulders sway with it and his head goes side to side, a beat behind
    side = np.array([play_dx(t) / 0.10 * span(t, HOPS[0] - 4, HOPS[0] + 1, HOPS[-1], HOPS[-1] + 9) for t in np.clip(T, DOWN, AWAY)])
    side += np.array([0.6 * stepping(t) * math.cos(math.pi * linear(PLAY_LEG, t) / 6.0) for t in T])
    side = gaussian_filter1d(side, 1.2)
    lag = lambda d: np.interp(T - d, T, side)
    bt = lambda d, look=1.0: gaussian_filter1d(np.array([beat(t, d, look) for t in T]), 0.8)
    X[:, W.IDX['chest.y']] += 3.4 * lag(0.0); X[:, W.IDX['spine.z']] += 2.2 * lag(0.5); X[:, W.IDX['chest.z']] += 3.0 * lag(0.5)
    X[:, W.IDX['chest.x']] += 2.8 * bt(0.5) - np.array([span(t, 84, 92, 180, 190) for t in T]); X[[0, -1]] = V['hub']

    info = {n: fk(v) for n, v in V.items()}
    look = track(f, [headlook(info[n][0]) for _, n in ROWS], np.maximum(0, T - 1.0), 1.6)
    nod = lambda t, a, d: d * SI.there_back(t, a, 5, a + 6, 9)
    look[:, 1] += np.array([-nod(t, 36, 2.6) + nod(t, 102, 2.6) for t in T]) - 5.0 * bt(1.2, 0.35)
    look += np.stack([5.0 * lag(1.5), 0.0 * T, -8.5 * lag(2.2)], 1)
    pel = track(f, [info[n][1]['pelvis'] for _, n in ROWS], T, 1.6)
    pel[:, 2] -= 0.065 * bt(0.0)
    ankL = track(f, [info[n][1]['ankle.L'] for _, n in ROWS], T, 1.6)
    HL, HR = hand_paths(info)
    X = arms_first(T, X, HL, HR)
    F = []
    for t in T:
        s = dict(t=int(t))
        s['hit'] = span(t, 45, 53, 222, 230)                                # collisions: the idle's own contacts are let be
        s['hold'] = {}
        on = span(t, DOWN - 4, DOWN, AWAY, AWAY + 4)
        s['hold']['R'] = (HR.at(t), 60.0 - 48.0 * span(t, R_OFF, R_OFF + 3, R_BACK - 1, R_BACK + 2))
        s['hold']['L'] = (HL.at(t), 14.0 + 46.0 * (1 - span(t, L_OFF, L_OFF + 2, L_BACK - 2, L_BACK)) + 31.0 * span(t, L_ON - 2, L_ON, L_OUT, L_OUT + 2))
        s['hip'] = (HR.p[t] + HR.r[t] @ (W.HIP * W.MIR - np.array(W.mx(W.J['wrist'], -1.0), float)), 24.0 * on)
        s['pelvis'] = (pel[t], 3.0)
        s['look'] = look[t]
        s['R'], s['hand'] = W.shape(hand_R(t)), hand_R(t)
        # feet
        a, b, c, d = RF
        g = ease((t - a) / (b - a)) * (1 - ease((t - c) / (d - c)))
        fly = math.sin(math.pi * np.clip((t - a) / (b - a), 0, 1)) + math.sin(math.pi * np.clip((t - c) / (d - c), 0, 1))
        step = np.array([-0.55 * g, -0.05 * g, 0.13 * fly])
        s['footR'] = (W.FEET['R'][1] + step, W.FEET['R'][0] + step + np.array([0, 0, 0.12 * g + 0.05 * fly]))
        a, b, c, d = LF
        s['footL'] = span(t, a, b, c, d)                                   # 0 stood, 1 trailing in the air
        s['ankL'] = ankL[t]
        F.append(s)
    return T, X, F, ks


# ------------------------------------------------------------- one frame
def frame_res(v, s, ref):
    sk = W.skin()
    rot, loc = W.unpack(v)
    P = pose(rot, loc); j = joints_posed(P)
    r = []
    h = s['hit']
    if h > 0:
        for p in sk.body + sk.legs:
            r.append(h * W.hinge(W.STORE.gap(p.at(P)), 60.0, 0.012))
        r.append(h * 60.0 * np.maximum(0.0, 0.012 - CC.torso_sdf(CC.to_rest(W.EDGES, P, ['hips', 'spine', 'chest']))))
        r.append(h * W.hinge(W.STORE.gap(deform(P, 'head', sk.head)), 30.0, 0.03))
        for q in 'LR':
            Vq, Xq = sk.slv[q].at(P), sk.hand[s['R'] if q == 'R' else 'fist', q].at(P)
            r.append(h * W.hinge(W.STORE.gap(Vq), 60.0, 0.010 if q == 'R' else 0.004))
            r.append(h * W.hinge(W.STORE.gap(Xq), 60.0, 0.015 if q == 'R' else 0.003))
            e = CC.to_rest(Vq, P, ['hips', 'spine', 'chest'])
            r.append(h * 60.0 * CC.depth(CC.torso_sdf(e) - 0.008, sk.torso0[q]))
            r.append(h * 30.0 * np.maximum(0.0, 0.012 - CC.torso_sdf(CC.to_rest(Xq[::2], P, ['hips', 'spine', 'chest']))))
            for Y in (Vq[::2], Xq[::2]):
                r.append(h * 20.0 * np.maximum(0.0, 0.02 - CC.head_sdf(CC.to_rest(Y, P, ['head']))))
    if h > 0 and (s['t'] < 80 or s['t'] > 198):                           # one hand out of the other
        for a, b in ('RL', 'LR'):
            for Y in (sk.hand[s['R'] if a == 'R' else 'fist', a].at(P), sk.slv[a].at(P)[::2]):
                r.append(h * W.hinge(sk.arm_gap(Y, P, b, s['R'] if b == 'R' else 'fist'), 50.0, 0.006))
    for q in sk.shoe:
        r.append(30.0 * np.maximum(0.0, A.ZS - 0.012 - q.at(P)[:, 2]))
    for q in 'LR':
        p, w = s['hold'][q]
        r.append(w * (W.hand_pts(P, q) - p).ravel())
    r.append(s['hip'][1] * (W.hip(P) - s['hip'][0]))
    r.append(s['pelvis'][1] * (j['pelvis'] - s['pelvis'][0]))
    fw = A.feet_world(P)
    r += [20.0 * (fw['R'][1] - s['footR'][0]), 10.0 * (fw['R'][0] - s['footR'][1])]
    u = s['footL']
    r += [20.0 * (1 - u) * (fw['L'][0] - W.FEET['L'][0]), 20.0 * (1 - u) * (fw['L'][1] - W.FEET['L'][1]), 5.0 * u * (j['ankle.L'] - s['ankL'])]
    for q in 'LR':
        r.append([4.0 * A.axis(P, f'foot.{q}', (1.0, 0, 0))[2]])
        r.append(25.0 * np.maximum(0.0, A.ZS - np.array([fw[q][0][2], fw[q][1][2]])))
    M = (P['head'] @ np.linalg.inv(REST['head']))[:3, :3]
    f, up = M @ np.array([0, -1.0, 0]), M @ np.array([0, 0, 1.0])
    w = W.look_dir(*s['look'][:2])
    side = A.unit(np.cross(w, [0, 0, 1.0])); a = math.radians(s['look'][2])
    r += [5.0 * (f - w), 4.0 * (up - (math.cos(a) * np.cross(side, w) + math.sin(a) * side))]
    r.append(0.22 * W.REGV ** 0.5 * (v - ref) / W.SCALE)                    # stay near the planned curve
    r.append(0.6 * np.maximum(0.0, np.maximum(W.LO - v, v - W.HI)))
    return np.concatenate([np.ravel(a) for a in r])


def _init():
    W.skin()
    try:
        import psutil
        psutil.Process().nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
    except Exception:
        pass


def _cost(job):
    v, s, ref = job
    r = frame_res(v, s, ref)
    return float(r @ r)


def _normal(job):
    v, s, ref = job
    r0 = frame_res(v, s, ref)
    J = np.empty((len(r0), N))
    for i in range(N):
        d = np.zeros(N); d[i] = 1e-3 * W.SCALE[i]
        J[:, i] = (frame_res(v + d, s, ref) - r0) / 1e-3                    # per scaled unit
    return J.T @ J, J.T @ r0, float(r0 @ r0)


LAM2, LAM3 = 60.0, 60.0                                # how smoothly the corrections must change (2nd and 3rd differences)


def smooth_matrix(n):
    """Penalty on the corrections' differences, with the hub (none) beyond both ends."""
    S = np.zeros((n, n))
    I = np.eye(n + 6)
    for lam, k in ((LAM2, 2), (LAM3, 3)):
        D = np.diff(I, k, axis=0)[:, 3:-3]
        S += lam * D.T @ D
    S[0, 0] += 1e5; S[-1, -1] += 1e5                                       # the first and last frames are the hub
    return S


def solve(X, F, iters=14, pool=None):
    n = len(X)
    ref = X.copy()
    C = np.zeros((n, N))                                                    # corrections, in scaled units
    S = smooth_matrix(n)
    mu = 1e-3
    val = lambda C: (pool.map(_cost, [(ref[t] + C[t] * W.SCALE, F[t], ref[t]) for t in range(n)], 4), float(np.einsum('ti,ts,si', C, S, C)))
    c, sm = val(C)
    print(f'start: frames {sum(c):.1f}', flush=True)
    for it in range(iters):
        t0 = time.time()
        H = pool.map(_normal, [(ref[t] + C[t] * W.SCALE, F[t], ref[t]) for t in range(n)], 4)
        now = sum(h[2] for h in H) + sm
        g = np.array([h[1] for h in H]) + S @ C
        bw = 4 * N - 1
        while True:
            ab = np.zeros((bw + 1, n * N))                                  # lower band
            for t in range(n):
                B = H[t][0] + np.eye(N) * (mu * 50 + S[t, t])
                for k in range(N):
                    ab[:N - k, t * N + k] = B[k:, k]
                for o in (1, 2, 3):
                    if t + o < n:
                        ab[o * N, t * N:(t + 1) * N] = S[t + o, t]
            step = -solveh_banded(ab, g.ravel(), lower=True).reshape(n, N)
            step *= min(1.0, 1.5 / np.abs(step).max())
            c2, sm2 = val(C + step)
            if sum(c2) + sm2 < now or mu > 100:
                break
            mu = max(mu, 1e-3) * 6
        gain = now - sum(c2) - sm2
        if gain <= 0:
            break
        C, c, sm = C + step, c2, sm2
        mu = max(mu / 4, 1e-5)
        w = int(np.argmax(c))
        print(f'{it + 1:2d}: frames {sum(c):7.2f} smooth {sm:6.2f} | worst frame {w} ({c[w]:.2f}) | step {np.abs(step).max():.3f} | {time.time() - t0:.0f}s', flush=True)
        if gain < 0.002 * now:
            break
    return ref + C * W.SCALE, np.array(c)


def main():
    from multiprocessing import Pool
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, 'work_act_x.npz')
    T, X, F, ks = plan()
    with Pool(6, initializer=_init) as pool:
        Y, c = solve(X, F, int(sys.argv[2]) if len(sys.argv) > 2 else 14, pool)
    np.savez(out, plan=X, x=Y, cost=c)
    print('wrote', out)


if __name__ == '__main__':
    main()
