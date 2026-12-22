"""The About act in motion: every frame between its key poses
(solve_about_act.py), solved as one problem as the Work act's are
(inbetween_work_act.py).

What each frame must hold:
  the word   from the moment his hands close on it until he lets go, both are
             fixed to it, wherever it swings; so is the hand he leans on
  the palms  from the clap to the last stroke they share one plane and only
             slide along it, one up as the other goes down
  the feet   stood where they were put down, between steps
and nothing through the word or himself. Between those the hands follow curves
through space.

usage: python inbetween_about_act.py [about_act_x.npz] [iterations]     the solve
       python inbetween_about_act.py --export [about_act_x.npz]          -> about_act.json, and checks
"""
import os, sys, json, math, time
for _v in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'NUMBA_NUM_THREADS'):
    os.environ.setdefault(_v, '1')
import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation as Rot
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import about_act_rig as B  # noqa: E402
import solve_about_act as SA  # noqa: E402
import inbetween_work_act as IW  # noqa: E402
from eye_aim import gaze_point  # noqa: E402
from rigfk import pose, joints_posed, deform, REST  # noqa: E402

W, K, A, CC, SI, CL = B.W, B.K, B.A, B.CC, IW.SI, IW.CL
N, NB, ZS = len(B.LO), B.NB, B.ZS
LAST = 222
IW.LAST = LAST
ease, span, ramp, track = IW.ease, IW.span, IW.ramp, IW.track
F_ = lambda x: np.array(x, float)

# ------------------------------------------------------------------ timing
ROWS = [(0, 'size it up'), (12, 'size it up'), (21, 'one moment'), (33, 'one moment'), (50, 'get under it'), (60, 'get under it'), (71, 'heave'), (84, 'heave'), (92, 'slip'),
        (99, 'hup!'), (102, 'hup!'), (111, 'set it down'), (117, 'set it down'), (133, 'stay...'), (141, 'stay...'), (152, 'rub'), (182, 'rub'), (195, 'lean on it'), (LAST, 'lean on it')]
LATE = dict(root=0.0, hips=0.0, spine=0.8, chest=1.5, neck=1.0, head=1.0, thigh=0.0, shin=0.0, foot=0.0)      # overlap, frames behind
ON, SHUT, FREE, OFF = 50, 54, 116, 119                 # the hands arrive under the word, close, open, leave it
MEET, PART = 151, 183                                  # the palms meet, and part
LEAN = 194                                             # the hand lands on the "m"
# the word: it gives, sticks, slips, pops past straight, swings home
WORD = [(0, 9.0), (60, 9.0), (71, 4.0), (84, 4.0), (89, 6.3), (93, 6.7), (99, -3.5), (101, -3.3), (107, 1.1), (111, -0.35), (114, 0.0), (LAST, 0.0)]
# steps: (from frame, to frame, foot, key whose footing it takes, how high)
STEPS = [(35, 44, 'R', 'get under it', 0.16), (43, 52, 'L', 'get under it', 0.14), (61, 70, 'L', 'heave', 0.0), (88, 94, 'L', 'get under it', 0.0), (93, 99, 'R', 'hup!', 0.0), (94, 100, 'L', 'hup!', 0.04),
         (102, 110, 'L', 'get under it', 0.05), (102, 108, 'R', 'get under it', 0.0), (118, 127, 'L', 'stay...', 0.12), (125, 134, 'R', 'stay...', 0.12),
         (140, 147, 'L', 'rub', 0.07), (145, 151, 'R', 'rub', 0.05), (180, 186, 'L', 'lean on it', 0.06), (184, 195, 'R', 'lean on it', 0.10)]
# the rubbing: strokes of 8.4 frames, long at first, the last ones shorter
STROKE, REACH = 8.4, 0.38


def pch(rows, t):
    f = PchipInterpolator(*zip(*rows))
    return f(np.clip(t, rows[0][0], rows[-1][0]))


def word_at(t):
    """Degrees the word hangs; while he strains it shivers with him."""
    return float(pch(WORD, t)) + 0.16 * span(t, 68, 73, 82, 86) * math.sin(2.1 * t)


WORDS = np.array([word_at(t) for t in range(LAST + 1)])


def stroke(t):
    """(how far one palm is ahead of the other, the stroke's phase, how much he is rubbing)."""
    on = span(t, MEET + 0.5, MEET + 5, PART - 7, PART)
    ph = 2 * math.pi * (t - MEET - 1) / STROKE
    return REACH * on * math.sin(ph), ph, on


def palms_at(s, t):
    """His palms at frame t: together, circling a little as they slide."""
    sl, ph, on = stroke(t)
    at, f, m = (np.array(q, float) for q in SA.RUB)
    f, m = A.unit(f), A.unit(m)
    at = at + on * (0.020 * math.sin(ph / 2) * np.array([1.0, 0, 0]) + 0.022 * math.sin(ph / 2 + 1.0) * np.array([0, 0, 1.0]))
    f = Rot.from_rotvec(m * math.radians(4.0 * on * math.sin(ph / 2))).apply(f)
    apart = 0.42 * (1 - ramp(t, MEET - 6, MEET)) + 0.30 * ramp(t, PART, PART + 5)
    return B.palms(s, at, f, m, sl, apart)


def fk(v):
    P = pose(*B.unpack(v))
    return P, joints_posed(P)


# ------------------------------------------------------------------ hands
def hand_shape(s, t):
    """The hand mesh at frame t: between two shapes, three on the way."""
    seq = [(0, 'fist'), (14, 'fist_point', 4), (18, 'point'), (34, 'point_open', 5), (39, 'open'), (50, 'open_grip', 5), (55, 'grip'), (115, '-open_grip', 5), (120, 'open'), (142, 'open_rub', 5),
           (147, 'rub'), (185, 'rub_drape', 10), (195, 'drape')] if s == 'R' else \
        [(0, 'fist'), (35, 'fist_open', 5), (40, 'open'), (50, 'open_cup', 5), (55, 'cup'), (115, '-open_cup', 5), (120, 'open'), (142, 'open_rub', 5), (147, 'rub'), (184, 'rub_fist', 6), (190, 'fist')]
    q = [x for x in seq if x[0] <= t][-1]
    if len(q) == 2:
        return q[1]
    u = ease((t - q[0] + 1) / (q[2] + 1))
    nm = q[1].lstrip('-')
    if q[1][0] == '-':
        u = 1 - u
    i = int(round(4 * u))
    a, b = nm.split('_')
    return a if i == 0 else b if i == 4 else f'{nm}{i}'


def hand_rows(info):
    def of(n, s):
        M = (info[n][0][f'hand.{s}'] @ np.linalg.inv(REST[f'hand.{s}']))[:3, :3]
        return info[n][1][f'wrist.{s}'], Rot.from_matrix(M)
    T = lambda q: (q[0], Rot.from_matrix(q[1]))
    up = lambda q, *d: (q[0] + F_(d), q[1])
    hold = {s: T(B.hold_word(s, dict(L='cup', R='grip')[s], SA.HOLD[s][1], 9.0)) for s in 'LR'}
    let = {s: T(B.hold_word(s, dict(L='cup', R='grip')[s], SA.HOLD[s][1], 0.0)) for s in 'LR'}
    top = T(B.hold_word('R', 'drape', LEAN_U, 0.0))
    mid = lambda a, b, u: IW.Slerp([0, 1], Rot.concatenate([a[1], b[1]]))(u)
    ch, pt, st = of('size it up', 'R'), of('one moment', 'R'), of('stay...', 'R')
    p0, p1 = T(palms_at('R', MEET - 5)), T(palms_at('R', PART + 2))
    # the right hand goes round the comma: down on this side of it, under it, and up behind the word; and back the same way
    R = [(0, *ch), (12, *ch), (21, *pt), (33, *pt), (38, F_((0.74, -0.10, -2.15)), mid(pt, hold['R'], 0.4)), (42, F_((0.50, 0.24, -2.66)), mid(pt, hold['R'], 0.75)), (46, hold['R'][0] + F_((0.30, 0.14, -0.38)), mid(pt, hold['R'], 0.95)), (ON - 1, *up(hold['R'], 0.02, 0.02, -0.16)),
         (ON + 2, *hold['R']), (FREE, *let['R']), (OFF, *up(let['R'], 0.0, 0.03, -0.06)), (OFF + 4, let['R'][0] + F_((0.36, 0.12, -0.28)), mid(let['R'], st, 0.2)), (OFF + 8, let['R'][0] + F_((0.98, 0.04, -0.26)), mid(let['R'], st, 0.55)), (133, *st), (141, *st), (MEET - 5, *p0),
         (PART + 2, *p1), (PART + 6, 0.5 * (p1[0] + top[0]) + F_((0.05, -0.05, 0.36)), mid(p1, top, 0.6)), (LEAN - 2, *up(top, 0.02, 0.0, 0.16)), (LEAN + 1, *top), (LAST, *top)]
    wa, w1, sl, we = of('size it up', 'L'), of('one moment', 'L'), of('stay...', 'L'), of('lean on it', 'L')
    q0, q1 = T(palms_at('L', MEET - 5)), T(palms_at('L', PART + 2))
    L = [(0, *wa), (12, *wa), (21, *w1), (33, *w1), (39, w1[0] + F_((-0.45, -0.50, 0.06)), mid(w1, hold['L'], 0.3)), (44, hold['L'][0] + F_((0.52, -0.34, -0.26)), mid(w1, hold['L'], 0.75)), (ON - 1, *up(hold['L'], 0.04, -0.03, -0.15)),
         (ON + 2, *hold['L']), (FREE, *let['L']), (OFF, *up(let['L'], 0.0, -0.03, -0.06)), (OFF + 5, let['L'][0] + F_((0.40, -0.30, -0.16)), mid(let['L'], sl, 0.35)), (133, *sl), (141, *sl), (MEET - 5, *q0),
         (PART + 2, *q1), (PART + 7, 0.5 * (q1[0] + we[0]) + F_((0.22, -0.16, 0.02)), mid(q1, we, 0.5)), (195, *we), (LAST, *we)]
    return IW.HandPath('L', L), IW.HandPath('R', R), hold, let, top


LEAN_U = [k for k in SA.KEYS if k['name'] == 'lean on it'][0]['hands']['R'][1]


def pin(H, s, info_unused=None):
    """Where a hand is held, it is held exactly: to the word as it swings, to
    the other palm, to the "m"."""
    kind = dict(L='cup', R='grip')[s]
    for t in range(LAST + 1):
        if ON - 1 <= t <= OFF:
            p, M = B.hold_word(s, kind, SA.HOLD[s][1], WORDS[t])
            y = 1.0 if s == 'R' else -1.0
            d = 0.16 * (1 - ramp(t, ON - 2, ON + 2)) + 0.06 * ramp(t, FREE, OFF)
            H.p[t], H.r[t] = p + np.array([0.0, 0.02 * y * d / 0.16, 0.0]) - d * B.word_axes(WORDS[t])[1], M
        elif MEET - 5 <= t <= PART + 2:
            H.p[t], H.r[t] = palms_at(s, t)
        elif s == 'R' and t >= LEAN - 2:
            p, M = B.hold_word('R', 'drape', LEAN_U, WORDS[t])
            H.p[t], H.r[t] = p + np.array([0.02, 0.0, 1.0]) * 0.16 * (1 - ramp(t, LEAN - 4, LEAN + 1)), M
    # no corner where a held stretch meets the curve
    held = np.array([hold_w(s, t) for t in range(LAST + 1)])[:, None]
    q = gaussian_filter1d(H.p, 1.1, axis=0, mode='nearest')
    H.p = H.p * held + q * (1 - held)
    R = Rot.from_matrix(H.r).as_quat()
    for i in range(1, len(R)):
        R[i] *= np.sign(R[i] @ R[i - 1]) or 1.0
    g = gaussian_filter1d(R, 1.1, axis=0, mode='nearest'); g = R * held + g * (1 - held)
    H.r = Rot.from_quat(g / np.linalg.norm(g, axis=1, keepdims=True)).as_matrix()
    return H


def hold_w(s, t):
    """1 where hand s is fixed to something."""
    w = span(t, ON, ON + 3, FREE, OFF) + span(t, MEET - 2, MEET, PART, PART + 2)
    return w + (ramp(t, LEAN - 1, LEAN + 1) if s == 'R' else 0.0)


# ------------------------------------------------------------------- plan
def foot_spec(P, s):
    heel, toe = A.feet_world(P)[s]
    d = toe - heel
    return np.array([*toe, math.degrees(math.atan2(d[0], -d[1])), heel[2] - toe[2]])


def feet_tracks(info):
    at = {s: foot_spec(info['size it up'][0], s) for s in 'LR'}
    out = {s: np.zeros((LAST + 1, 5)) for s in 'LR'}
    for s in 'LR':
        cur = at[s]
        todo = [q for q in STEPS if q[2] == s]
        t = 0
        for a, b, _, nm, h in todo:
            out[s][t:a + 1] = cur
            to = foot_spec(info[nm][0], s)
            to[3] = cur[3] + (to[3] - cur[3] + 180) % 360 - 180
            for f in range(a, b + 1):
                u = (f - a) / (b - a)
                q = cur + (to - cur) * ease(u)
                q[4] = cur[4] + (to[4] - cur[4]) * ease(u)
                if h > 0:                                           # peels off heel first, lands heel first
                    q[2] += h * math.sin(math.pi * ease(u)) ** 1.0
                    q[4] += 0.9 * h * (math.sin(math.pi * min(1.0, 1.6 * u)) if u < 0.625 else -0.35 * math.sin(math.pi * (u - 0.625) / 0.375))
                out[s][f] = q
            cur, t = to, b + 1
        out[s][t:] = cur
        out[s] = gaussian_filter1d(out[s], 0.6, axis=0, mode='nearest')
    return out


def plan():
    ks = {k['name']: k for k in json.load(open(os.path.join(HERE, 'about_act_keys.json')))['keys']}
    V = {n: np.array(k['v'], float) for n, k in ks.items()}
    V['slip'] = 0.45 * V['heave'] + 0.55 * V['get under it']
    T = np.arange(LAST + 1)
    f = [a for a, _ in ROWS]
    X = np.zeros((len(T), N))
    Y = np.array([V[n] for _, n in ROWS])
    i = 0
    for b, ax in W.BV:
        d = LATE[b.rstrip('@').split('.')[0]]
        for _ in ax:
            X[:, i] = track(f, Y[:, i], np.maximum(0, T - d)); i += 1
    # breath through the holds
    br = np.array([SI.breath(t, [(-12, 10, 16, 1.0), (22, 5, 10, 0.8), (55, 5, 9, 1.6), (134, 5, 12, 1.3), (196, 10, 18, 1.0)]) for t in T])
    X[:, B.IDX['chest.x']] -= 1.4 * br; X[:, B.IDX['head.x']] += 0.8 * br; X[:, B.IDX['neck.x']] += 0.5 * br
    st = np.array([stroke(t) for t in T])
    ph, on = st[:, 1], st[:, 2]
    # rubbing is the whole body's: the shoulders see-saw with the strokes, he bobs on every one
    X[:, B.IDX['chest.z']] += 2.2 * on * np.sin(ph - 0.4); X[:, B.IDX['chest.y']] += 1.8 * on * np.sin(ph - 0.4); X[:, B.IDX['spine.y']] += 1.0 * on * np.sin(ph - 0.2)
    strain = np.array([span(t, 68, 73, 82, 86) for t in T])
    X[:, B.IDX['chest.y']] += 0.5 * strain * np.sin(2.1 * T + 0.6)
    info = {n: fk(v) for n, v in V.items()}
    look = track(f, [IW.headlook(info[n][0]) for _, n in ROWS], np.maximum(0, T - 1.0), 1.5)
    nod = lambda a, d, n=5, m=8: d * np.array([SI.there_back(t, a, n, a + n + 1, m) for t in T])
    look[:, 2] += 4.5 * on * np.sin(ph / 2 + 0.5) + 1.0 * strain * np.sin(2.1 * T)
    look[:, 1] += 2.2 * on * np.cos(2 * ph / 2 - 0.6) + nod(5, -2.0) + nod(24, 3.0, 4, 6) + nod(135, -4.0, 4, 5) + nod(200, 3.0)
    look[:, 2] += nod(3, -3.0, 6, 7) + nod(136, 4.0, 4, 7)
    pel = track(f, [info[n][1]['pelvis'] for _, n in ROWS], T, 1.5)
    pel[:, 2] += -0.035 * on * (0.5 - 0.5 * np.cos(ph)) + nod(34, -0.06, 4, 6) + nod(90, -0.07, 4, 4) + nod(142, -0.07, 4, 6) + nod(193, -0.04, 3, 8)
    HL, HR, *_ = hand_rows(info)
    HL, HR = pin(HL, 'L'), pin(HR, 'R')
    X = arms_first(T, X, HL, HR, V)
    ft = feet_tracks(info)
    F = []
    way = [(a + 1, b - 1) for (_, _, _, a), (_, _, b, _) in zip(ANCHORS, ANCHORS[1:]) if b - a > 1]
    for t in T:
        goal = {s: H.p[t] + H.pts @ H.r[t].T for s, H in (('L', HL), ('R', HR))}
        if any(a <= t <= b for a, b in way):                                # between two places the hands go as the arms swing
            P = pose(*B.unpack(X[t]))
            goal = {s: W.hand_pts(P, s) * (1 - min(1.0, hold_w(s, t))) + goal[s] * min(1.0, hold_w(s, t)) for s in 'LR'}
        F.append(dict(t=int(t), word=float(WORDS[t]), goal=goal, hw={s: 12.0 + 50.0 * hold_w(s, t) for s in 'LR'},
                      hand={s: hand_shape(s, t) for s in 'LR'}, look=look[t], pelvis=pel[t], feet={s: ft[s][t] for s in 'LR'},
                      near=span(t, 39, 44, 124, 130), palms=span(t, MEET - 7, MEET - 5, PART + 3, PART + 5), lean=ramp(t, 188, 194)))
    return T, X, F, ks


# the arms are grown out of the key poses' own over these frames (the key, where it is, from, to), and blended between them
ANCHORS = [('size it up', 0, 0, 16), ('one moment', 24, 19, 33), ('get under it', 55, ON - 1, 90), ('hup!', 100, 91, 105), ('set it down', 114, 106, OFF + 1), ('stay...', 136, 132, 141), ('rub', 152, MEET - 5, PART + 1), ('lean on it', 200, LEAN - 2, LAST)]
UA = [2, 3, 4]                                         # the shoulder's three angles in an arm's nine


def near(e, to):
    """The same turn, in the angles nearest to `to`."""
    best = None
    for c in (e, np.array([e[0] + 180, 180 - e[1], e[2] + 180])):
        c = c + 360 * np.round((to - c) / 360)
        if best is None or np.abs(c - to).sum() < np.abs(best - to).sum():
            best = c
    return best


def arm_blend(a, b, u):
    out = a + (b - a) * u
    for o in (0, 9):
        i = [o + k for k in UA]
        R = Rot.from_euler('xyz', [a[i], b[i]], degrees=True)
        out[i] = near(IW.Slerp([0, 1], R)(u).as_euler('xyz', degrees=True), a[i] + (near(b[i], a[i]) - a[i]) * u)
    return out


def arm_fit(job):
    """One stretch of frames: the arms that bring the hands to their places,
    starting from `x0` at frame `at`, or near a given guess for each."""
    at, a, b, x0, guess, Xs, goals = job
    sk = B.skin()
    wide = np.ones(18, bool); wide[[2, 3, 4, 11, 12, 13]] = False
    lo, hi = np.where(wide, B.LO[NB:], -720.0), np.where(wide, B.HI[NB:], 720.0)
    out, cost = {}, {}

    def one(t, x, w):
        rot, loc = B.unpack(Xs[t])

        def res(q):
            P = pose(K.arm_unpack(q, rot), loc)
            e = {s: W.hand_pts(P, s) - goals[s][t] for s in 'LR'}
            if guess is None:
                r = [30.0 * e[s].ravel() for s in 'LR'] + [w * (q - x)]
            else:                                                   # on the way the arm's own swing leads; the wrist keeps near its curve
                r = [9.0 * e[s][0] for s in 'LR'] + [1.0 * (e[s][1:] - e[s][:1]).ravel() for s in 'LR'] + [w * (q - x)]
            for s in 'LR':
                r.append(40.0 * CC.depth(CC.torso_sdf(CC.to_rest(sk.slv[s].at(P), P, ['hips', 'spine', 'chest'])) - 0.008, sk.torso0[s]))
            return np.concatenate(r)
        q = least_squares(res, np.clip(x, lo + 1e-3, hi - 1e-3), bounds=(lo, hi), x_scale=np.full(18, 10.0), diff_step=1e-4, max_nfev=20)
        out[t], cost[t] = q.x, q.cost
        return q.x
    if guess is None:
        x = x0
        for t in range(at, b + 1):
            x = one(t, x, 0.03)
        x = out[at]
        for t in range(at - 1, a - 1, -1):
            x = one(t, x, 0.03)
    else:
        for t in range(a, b + 1):
            one(t, guess[t], 0.06)
    return out, cost


def arms_first(T, X, HL, HR, V):
    """The arms fitted to the hands' paths."""
    from multiprocessing import Pool
    goals = {s: {int(t): H.p[t] + H.pts @ H.r[t].T for t in T} for s, H in (('L', HL), ('R', HR))}
    Xs = {int(t): X[t].copy() for t in T}
    with Pool(7, initializer=_init) as pool:
        got, cost = {}, {}
        for o, c in pool.map(arm_fit, [(at, a, b, V[n][NB:], None, Xs, goals) for n, at, a, b in ANCHORS], 1):
            got.update(o); cost.update(c)
        for (_, _, _, a), (_, _, b, _) in zip(ANCHORS, ANCHORS[1:]):          # the same angles carried on from stretch to stretch
            for t in range(b, LAST + 1):
                if t in got:
                    for o in (0, 9):
                        i = [o + k for k in UA]
                        prev = got[a][i] if t == b else got[t - 1][i] if t - 1 in got else None
                        if prev is not None:
                            got[t][i] = near(got[t][i], prev)
                elif t > b:
                    break
        gaps, jobs = [], []
        for (_, _, _, a), (_, _, b, _) in zip(ANCHORS, ANCHORS[1:]):
            if b - a > 1:
                jobs.append((None, a + 1, b - 1, None, {t: arm_blend(got[a], got[b], (t - a) / (b - a)) for t in range(a + 1, b)}, Xs, goals))
        for o, c in pool.map(arm_fit, jobs, 1):
            got.update(o); cost.update(c)
    Y = np.array([got[int(t)] for t in T])
    for t in range(1, len(T)):
        for o in (0, 9):
            i = [o + k for k in UA]
            Y[t, i] = near(Y[t, i], Y[t - 1, i])
    c = np.array([cost[int(t)] for t in T]); j = np.abs(np.diff(Y, axis=0)).max(1)
    print('arms: worst fits', [(int(t), round(float(c[t]), 2)) for t in np.argsort(-c)[:8]], '| largest steps (deg)', [(int(t), round(float(j[t]), 1)) for t in np.argsort(-j)[:8]], flush=True)
    Z = gaussian_filter1d(Y, 0.8, axis=0, mode='nearest')
    for o in (0, 9):                                                        # the shoulders' turns smoothed as turns
        i = [o + k for k in UA]
        q = Rot.from_euler('xyz', Y[:, i], degrees=True).as_quat()
        for t in range(1, len(q)):
            q[t] *= np.sign(q[t] @ q[t - 1]) or 1.0
        q = gaussian_filter1d(q, 0.8, axis=0, mode='nearest')
        e = Rot.from_quat(q / np.linalg.norm(q, axis=1, keepdims=True)).as_euler('xyz', degrees=True)
        for t in range(len(e)):
            e[t] = near(e[t], e[t - 1] if t else Y[0, i])
        Z[:, i] = e
        Q = Rot.from_quat(q / np.linalg.norm(q, axis=1, keepdims=True))
        turn = np.degrees((Q[1:] * Q[:-1].inv()).magnitude()); step = np.abs(np.diff(e, axis=0)).max(1)
        k = np.argsort(-step)[:5]
        print('  shoulder', 'LR'[o // 9], [(int(a), f'{step[a]:.0f} deg of angles for {turn[a]:.0f} of turn') for a in k], flush=True)
    X = X.copy()
    X[:, NB:] = Z
    return X


# ------------------------------------------------------------- one frame
FREE_UA = np.ones(N); FREE_UA[[NB + o + k for o in (0, 9) for k in UA]] = 0.0              # a shoulder's angles may run past a half turn


def frame_res(v, s, ref):
    sk = B.skin()
    rot, loc = B.unpack(v)
    P = pose(rot, loc); j = joints_posed(P)
    th = s['word']
    r = []
    head = deform(P, 'head', sk.head)
    for p in sk.body + sk.legs:
        r.append(B.hinge(B.word_gap(p.at(P), th), 40.0, 0.03))
    r.append(B.hinge(B.word_gap(head, th), 30.0, 0.04))
    Vs = {q: sk.slv[q].at(P) for q in 'LR'}
    Xs = {q: sk.hand[W.shape(s['hand'][q]), q].at(P) for q in 'LR'}
    for q in 'LR':
        holding = W.shape(s['hand'][q]) in ('grip', 'cup', 'drape')
        r.append(B.hinge(B.word_gap(Vs[q], th, False), 40.0, 0.01))
        r.append(B.hinge(B.word_gap(Xs[q], th, False), 40.0, -0.012 if holding else 0.0))
        if s['near'] > 0:
            r.append(s['near'] * B.hinge(B.comma_side(np.vstack([Vs[q], Xs[q]]), th, q), 30.0, 0.005))
        e = CC.to_rest(Vs[q], P, ['hips', 'spine', 'chest'])
        r.append(60.0 * CC.depth(CC.torso_sdf(e) - 0.008, sk.torso0[q]))
        r.append(30.0 * np.maximum(0.0, 0.008 - CC.torso_sdf(CC.to_rest(Xs[q][::2], P, ['hips', 'spine', 'chest']))))
        for Y in (Vs[q][::2], Xs[q][::2]):
            r.append(20.0 * np.maximum(0.0, 0.010 - CC.head_sdf(CC.to_rest(Y, P, ['head']))))
    if s['palms'] < 1:
        r.append((1 - s['palms']) * B.hinge(sk.arm_gap(Xs['R'][::2], P, 'L', W.shape(s['hand']['L'])), 35.0, 0.002))
    for q in sk.shoe:
        r.append(30.0 * np.maximum(0.0, A.ZS - 0.012 - q.at(P)[:, 2]))
    for q in 'LR':
        r.append(s['hw'][q] * (W.hand_pts(P, q) - s['goal'][q]).ravel())
    r.append(np.array([2.0, 2.0, 4.0]) * (j['pelvis'] - s['pelvis']))
    fw = A.feet_world(P)
    for q in 'LR':
        heel, toe = fw[q]
        g = s['feet'][q]
        r.append(22.0 * (toe - g[:3]))
        r.append([12.0 * (heel[2] - toe[2] - g[4])])
        a = math.radians(g[3])
        r.append(6.0 * (A.hunit(toe - heel) - np.array([math.sin(a), -math.cos(a), 0.0]))[:2])
        r.append([4.0 * A.axis(P, f'foot.{q}', (1.0, 0, 0))[2]])
        r.append(25.0 * np.maximum(0.0, ZS - np.array([heel[2], toe[2]])))
        kn = A.hunit(A.axis(P, f'thigh.{q}', (0, -1.0, 0)))
        r.append(0.5 * (kn - A.hunit(toe - heel))[:2])
    M = (P['head'] @ np.linalg.inv(REST['head']))[:3, :3]
    f, up = M @ np.array([0, -1.0, 0]), M @ np.array([0, 0, 1.0])
    w = W.look_dir(*s['look'][:2])
    side = A.unit(np.cross(w, [0, 0, 1.0])); a = math.radians(s['look'][2])
    r += [5.0 * (f - w), 4.0 * (up - (math.cos(a) * np.cross(side, w) + math.sin(a) * side))]
    r.append(0.22 * W.REGV ** 0.5 * (v - ref) / W.SCALE)
    r.append(0.6 * FREE_UA * np.maximum(0.0, np.maximum(B.LO - v, v - B.HI)))
    return np.concatenate([np.ravel(a) for a in r])


IW.frame_res = frame_res                               # the work act's solver, on these frames (its workers import this file too)
IW.N = N


def _init():
    B.skin()
    try:
        import psutil
        psutil.Process().nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
    except Exception:
        pass


# ------------------------------------------------- the face, and the checks
FACES = [(0, 1, SA.F_HMM), (13, 6, SA.F_IDEA), (36, 8, SA.F_SET), (61, 7, SA.F_STRAIN), (85, 5, dict(SA.F_SET, close=0.5, brow_up_L=0.7)), (91, 4, SA.F_STRAIN), (95, 4, SA.F_HUP), (107, 7, SA.F_HOLD),
         (140, 7, SA.F_JOY), (184, 10, SA.F_PROUD)]
EYES = [(0, (-20, -10), 1), (13, 'cam', 3), (35, (-16, -14), 3), (70, (-4, 0), 4), (85, (-16, -10), 3), (94, (-18, -6), 4), (107, (-16, -10), 4), (120, (-20, -6), 4), (140, 'cam', 3), (186, (-22, -4), 3), (194, 'cam', 3)]
LIDS = [(0, 0.12), (12, 0.12), (17, 0.0), (33, 0.02), (40, 0.12), (63, 0.15), (68, 0.95), (83, 0.95), (87, 0.10), (91, 0.12), (93, 0.85), (95, 0.85), (98, 0.0), (116, 0.0), (139, 0.0), (149, 0.05), (182, 0.05), (196, 0.10), (LAST, 0.10)]
BLINKS = (7, 34, 118, 139, 166, 186, 211)


def face_at(t):
    f = dict(FACES[0][2])
    for a, n, g in FACES[1:]:
        if t >= a:
            f = SI.mixf(f, g, ease((t - a + 1) / n))
    _, ph, on = stroke(t)
    b = on * (0.5 - 0.5 * math.cos(ph))                             # each stroke lights his face up a little
    for k, v in dict(cheek_L=0.12, cheek_R=0.12, brow_up_L=0.22, brow_up_R=0.20, jaw=0.18).items():
        f[k] = f.get(k, 0.0) + b * v
    return f


def eye_at(t, rot, loc):
    pt = lambda e: F_(SA.CAM if e == 'cam' else gaze_point(rot, loc, *e))
    g = pt(EYES[0][1])
    for a, e, n in EYES[1:]:
        if t >= a:
            u = ease((t - a + 1) / n)
            g = g * (1 - u) + pt(e) * u
    return g


def build(X, F):
    out = []
    lid = pch(LIDS, np.arange(LAST + 1))
    for t in range(LAST + 1):
        rot, loc = B.unpack(X[t])
        P = pose(rot, loc)
        for s in 'LR':
            g = F[t]['feet'][s]
            b = A.toe_bend(P, s) * ramp(0.05 - (g[2] - ZS - 0.005), 0.0, 0.05)      # the toes bend only on the floor
            if b > 0.05 and g[4] > 0.02:
                rot[f'toe.{s}'] = (float(b), 0.0, 0.0)
        out.append(dict(f=t, word=round(F[t]['word'], 4), rot={b: [round(float(c), 4) for c in e] for b, e in rot.items()}, loc={b: [round(float(c), 5) for c in e] for b, e in loc.items()},
                        gaze_at=[round(float(c), 4) for c in eye_at(t, rot, loc)], blink=round(float(max(lid[t], SI.blink_at(t, BLINKS))), 4), face={k: round(float(v), 4) for k, v in face_at(t).items()},
                        hand_R=F[t]['hand']['R'], hand_L=F[t]['hand']['L']))
    return out


def neck_sdf(q):
    """The neck's surface (rig.weights_skin's cone), rest space."""
    return B.W.RG.S.round_cone((q * np.array([0.84, 1.0, 1.0])).astype(np.float32), (0, 0.0, -0.55), (0, -0.10, -1.55), 0.28, 0.30).astype(float)


def check(fr, F):
    sk = B.skin()
    z = np.load(os.path.join(K.CACHE, 'sweater_body_0.006_a_c661a2ca.npz'))
    v = z['v'].astype(float)
    rim = v[(v[:, 2] > -1.14) & (np.hypot(v[:, 0] / 0.44, (v[:, 1] + 0.07) / 0.40) < 1.15)][::6]
    part = K.Part(rim, rim, W.RG.WEIGHTS['sweater_body'], 'L'); other = K.Part(rim, rim, W.RG.WEIGHTS['sweater_body'], 'R')
    Ps = [pose({b: tuple(q) for b, q in f['rot'].items()}, {b: tuple(q) for b, q in f['loc'].items()}) for f in fr]
    J = [joints_posed(p) for p in Ps]
    off = {s: np.array([np.abs(W.hand_pts(Ps[t], s) - F[t]['goal'][s]).max() if hold_w(s, t) > 0.99 else 0 for t in range(LAST + 1)]) * 100 for s in 'LR'}
    print('hands off what they hold, at most (cm): L %.2f at %d, R %.2f at %d' % (off['L'].max(), off['L'].argmax(), off['R'].max(), off['R'].argmax()))
    touch = []
    for t in range(LAST + 1):
        for s in 'LR':
            if hold_w(s, t) > 0.99 and W.shape(F[t]['hand'][s]) in ('grip', 'cup', 'drape') and F[t]['hand'][s][-1] not in '123':
                touch.append((B.word_gap(sk.hand[F[t]['hand'][s], s].at(Ps[t]), F[t]['word'], False).min() * 100, t, s))
    print('holding the letters, skin to letter (cm): loosest %.2f at %s, deepest %.2f at %s' % (*max(touch)[:1], max(touch)[1:], *min(touch)[:1], min(touch)[1:]))
    pal = []
    for t in range(MEET, PART + 1):
        X = sk.hand['rub', 'R'].at(Ps[t])
        pal.append((sk.arm['rub'](K.into_rest(X, Ps[t], ['hand.L'], 'L')).min() * 100, t))
    print('rubbing, palm to palm (cm): loosest %.2f at %d, deepest %.2f at %d' % (*max(pal), *min(pal)))
    poke = []
    for t in range(LAST + 1):
        for p in (part, other):
            q = p.at(Ps[t])
            d = neck_sdf(deform_inv(Ps[t], 'neck', q))
            poke.append((-d.min() * 100, t))
    r0 = -neck_sdf(rim).min() * 100
    print(f'neck past the collar (cm): {max(poke)[0]:.2f} at {max(poke)[1]} (stood straight {r0:.2f}; below 0 is clear of it)')
    for s in 'LR':
        e = [(np.abs(A.feet_world(Ps[t])[s][1] - F[t]['feet'][s][:3]).max() * 100, t) for t in range(LAST + 1)]
        print(f'foot {s} off its place, at most {max(e)[0]:.2f} cm at {max(e)[1]}')
    M = [p['head'] @ np.linalg.inv(REST['head']) for p in Ps]
    pts = dict(nose=[m[:3, :3] @ np.array([0, -0.75, -0.2]) + m[:3, 3] for m in M], neck=[j['neck0'] for j in J], pelvis=[j['pelvis'] for j in J])
    for s in 'LR':
        pts.update({f'el{s}': [j[f'elbow.{s}'] for j in J], f'wr{s}': [j[f'wrist.{s}'] for j in J], f'kn{s}': [j[f'knee.{s}'] for j in J]})
    for n, q in pts.items():
        q = np.array(q); d1 = np.diff(q, axis=0); d2 = np.diff(d1, axis=0)
        a = np.linalg.norm(d2, axis=1)
        zig = ((d2[1:] * d2[:-1]).sum(1) < 0) & (np.minimum(a[1:], a[:-1]) > 0.006)
        print(f'  {n:6s} peak speed {np.linalg.norm(d1, axis=1).max() * 100:5.1f} cm/f at {np.linalg.norm(d1, axis=1).argmax():3d} | accel {a.max() * 100:4.1f} at {a.argmax():3d} | zig-zags {int(zig.sum())} {list(np.where(zig)[0])[:12]}')


def deform_inv(P, bone, X):
    M = np.linalg.inv(P[bone] @ np.linalg.inv(REST[bone]))
    return X @ M[:3, :3].T + M[:3, 3]


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    out = args[0] if args else os.path.join(HERE, 'about_act_x.npz')
    if '--export' in sys.argv:
        import pickle
        z = np.load(out); F = pickle.load(open(out.replace('.npz', '_plan.pkl'), 'rb'))
        fr = build(z['plan'] if '--plan' in sys.argv else z['x'], F)
        dst = args[1] if len(args) > 1 else os.path.join(HERE, 'about_act.json')
        json.dump(dict(fps=24, frames=fr), open(dst, 'w'))
        print('wrote', dst, len(fr))
        return check(fr, F)
    from multiprocessing import Pool
    import pickle
    t0 = time.time()
    T, X, F, ks = plan()
    pickle.dump(F, open(out.replace('.npz', '_plan.pkl'), 'wb'))
    np.savez(out, plan=X, x=X)
    print(f'planned in {time.time() - t0:.0f}s', flush=True)
    if '--plan' in sys.argv:
        return
    with Pool(7, initializer=_init) as pool:
        Y, c = IW.solve(X, F, int(args[1]) if len(args) > 1 else 14, pool)
    np.savez(out, plan=X, x=Y, cost=c)
    print('wrote', out, f'{time.time() - t0:.0f}s')


if __name__ == '__main__':
    main()
