"""Pose solving for the Experience section (solve_exp.py): he sits on the
timeline's first line, the role he is in now, as on a taut cable: one hand on
it beside him, a mug in the other.

The line is a narrow rail: its top at z = ZS, |y| < HALF, along x; he is free
to be in front of it, behind it and over it, never in it. The camera stands
level with it, so on the page it is the 1 px rule, and what it does under his
weight is the page's (a curve through the same points). Units are his own; x
to screen right, -y toward the viewer. Built on toolkit_rig's pieces."""
import os, sys, math
import numpy as np
from scipy.optimize import least_squares
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import about_act_rig as B  # noqa: E402
from about_act_rig import K, CC, A, W, ZS, NB, IDX, SCALE, REGV, ZERO, unpack, pack, hinge, az_dir, set_hand, hand_goal, hand_mid, rest_head  # noqa: E402
from rigfk import pose, joints_posed, deform, REST  # noqa: E402
import figure as FG  # noqa: E402
import exp_mug as MUG  # noqa: E402

HALF = 0.10


def skin():
    sk = B.skin()
    for kind in ('mug', 'drape', 'open'):
        if (kind, 'R') not in sk.hand:
            v, n = W.hand_mesh(kind)
            for s in 'LR':
                sk.hand[kind, s] = K.Part(v, n, W.RG.weights_hand, s, 300)
            sk.arm[kind] = K.Grid(K._hand_fn(kind), *sk._box([v]), 0.008)
    if not hasattr(sk, 'boot'):
        z = np.load(os.path.join(K.CACHE, 'shoes_0.006_a_0386ff89.npz'))
        sk.boot = {s: K.Part(z['v'].astype(float), z['n'].astype(float), W.RG.WEIGHTS['shoes'], s, 90) for s in 'LR'}
    return sk


def bounds():
    lo, hi = B.LO.copy(), B.HI.copy()
    for b in ('root.x', 'root.y', 'root.z'):
        lo[IDX[b]], hi[IDX[b]] = -200, 200
    for b, (x, y, z) in dict(hips=(20, 15, 15), spine=(18, 12, 14), chest=(18, 12, 14), neck=(22, 28, 16), head=(28, 34, 22)).items():
        for c, m in zip('xyz', (x, y, z)):
            lo[IDX[f'{b}.{c}']], hi[IDX[f'{b}.{c}']] = -m, m
    for c in 'xyz':
        lo[IDX[f'root@.{c}']], hi[IDX[f'root@.{c}']] = -9, 9
    for s in 'LR':
        i = IDX[f'fa_x.{s}']; lo[i], hi[i] = 0, 146
        i = IDX[f'twist.{s}']; lo[i], hi[i] = -62, 62       # past that a hand reads as put on the wrong way round
        for c, (a, b) in zip('xyz', ((-10, 120), (-40, 40), (-35, 35))):
            lo[IDX[f'thigh.{s}.{c}']], hi[IDX[f'thigh.{s}.{c}']] = a, b
    return lo, hi


LO, HI = bounds()
SEATED = np.array([i for n, i in IDX.items() if n.startswith(('root', 'hips', 'thigh', 'shin', 'foot'))])


def arm_roll(rot, b, limit=52.0):
    t = abs(A.twist(rot[b]))
    return [6.0 * max(0.0, t - limit) / 57.3, 0.3 * max(0.0, t - 35.0) / 57.3]


def gap(X):
    """World points' distance to the line."""
    a = np.abs(X[:, 1]) - HALF; z = X[:, 2] - ZS
    return np.hypot(np.maximum(a, 0), np.maximum(z, 0)) + np.minimum(np.maximum(a, z), 0.0)


def sitting(az, thigh=85.0, shin=-80.0):
    """Start: upright on the line, turned to az, the thighs forward."""
    v = B.NEUTRAL.copy()
    v[IDX['root.z']] = az
    for s, (ux, uz, fa) in dict(L=(5.0, 0.0, 20.0), R=(35.0, 0.0, 80.0)).items():
        v[IDX[f'ua_x.{s}']], v[IDX[f'ua_z.{s}']], v[IDX[f'fa_x.{s}']] = ux, uz, fa
        v[IDX[f'thigh.{s}.x']], v[IDX[f'shin.{s}.x']] = thigh, shin
    j = joints_posed(pose(*unpack(v)))
    d = REST['root'][:3, :3].T @ (np.array([0, 0.05, ZS + 0.30]) - j['pelvis'])
    for c, q in zip('xyz', d):
        v[IDX[f'root@.{c}']] += q
    return v


_C = {s: (B._rest(MUG.FRAME['c'], s, True), B._rest(MUG.FRAME['v'], s), np.array(W.mx(W.J['wrist'], 1.0 if s == 'L' else -1.0), float)) for s in 'LR'}


def mug_of(P, j, s='R'):
    """(the middle of the mug where he holds it, its way up) in the world."""
    M = (P[f'hand.{s}'] @ np.linalg.inv(REST[f'hand.{s}']))[:3, :3]
    return j[f'wrist.{s}'] + M @ (_C[s][0] - _C[s][2]), M @ _C[s][1]


LIP = np.array([0.0, -0.872, -0.600])                  # his lower lip, closed, in the rest pose (figure.py _mouth_point)


def toward(P):
    """From the mug to his face, level."""
    b = (P['head'] @ np.linalg.inv(REST['head']))[:3, :3] @ np.array([0, 1.0, 0])
    return A.hunit(b)


def lips_of(P, c, d):
    """(the rim where he drinks from it, his lower lip) in the world."""
    b = toward(P); e = A.unit(b - (b @ d) * d); H = P['head'] @ np.linalg.inv(REST['head'])
    return c + MUG.HIGH * d + (MUG.RAD - 0.010) * e, H[:3, :3] @ LIP + H[:3, 3]


def mug_gap(X, c, d):
    h = (X - c) @ d; rad = np.linalg.norm(X - c - h[:, None] * d, axis=1)
    a, b = rad - MUG.RAD, np.abs(h - 0.5 * (MUG.HIGH - MUG.LOW)) - 0.5 * (MUG.HIGH + MUG.LOW)
    return np.hypot(np.maximum(a, 0), np.maximum(b, 0)) + np.minimum(np.maximum(a, b), 0.0)


def seg_gap(X, a, b, rad):
    u = b - a; t = np.clip((X - a) @ u / (u @ u), 0, 1)
    return np.linalg.norm(X - a - t[:, None] * u, axis=1) - rad


def legs_gap(sk, P, j, s):
    """His leg s (below the knee) and its shoe against the other one: trousers 0.21 thick all the way down, the shoe round its length."""
    o = 'R' if s == 'L' else 'L'
    if not hasattr(sk, 'calf'):
        z = np.load(os.path.join(K.CACHE, 'trousers_0.006_0386ff89.npz')); m = z['v'][:, 2] < -3.40
        sk.calf = {q: K.Part(z['v'][m].astype(float), z['n'][m].astype(float), W.RG.WEIGHTS['trousers'], q, 60) for q in 'LR'}
    X = np.vstack([sk.calf[s].at(P), sk.boot[s].at(P)])
    h, t = A.feet_world(P)[o]; up = A.unit(j[f'ankle.{o}'] - 0.5 * (h + t))
    return np.concatenate([seg_gap(X, j[f'hip.{o}'], j[f'knee.{o}'], 0.215), seg_gap(X, j[f'knee.{o}'], j[f'ankle.{o}'], 0.205), seg_gap(X, h + 0.15 * up + 0.2 * (t - h), t + 0.10 * up - 0.12 * (t - h), 0.20)])


def residuals(v, k, ref):
    sk = skin()
    rot, loc = unpack(v)
    P = pose(rot, loc)
    j = joints_posed(P)
    r = []
    kinds = {s: k.get(f'hand_{s}', 'fist') for s in 'LR'}
    V = {s: sk.slv[s].at(P) for s in 'LR'}
    X = {s: sk.hand[W.shape(kinds[s]), s].at(P) for s in 'LR'}
    head = deform(P, 'head', sk.head)
    body, legs, shoe = [p.at(P) for p in sk.body], [p.at(P) for p in sk.legs], {s: sk.boot[s].at(P) for s in 'LR'}
    # --- the line is solid (his seat gives a little), and he is solid to himself
    for p in body + legs:
        r.append(hinge(gap(p), 25.0, -0.045))
    for s in 'LR':
        r.append(hinge(gap(shoe[s]), 30.0, 0.0))
        r.append(hinge(gap(V[s]), 30.0, 0.0))
        r.append(hinge(gap(X[s]), 40.0, -0.012 if kinds[s] == 'drape' else 0.002))
        q = CC.to_rest(V[s], P, ['hips', 'spine', 'chest'])
        r.append(50.0 * CC.depth(CC.torso_sdf(q) - 0.008, sk.torso0[s]))
        for Y in (V[s][::2], X[s][::2]):
            r.append(25.0 * np.maximum(0.0, 0.010 - CC.head_sdf(CC.to_rest(Y, P, ['head']))))
        r.append(30.0 * np.maximum(0.0, 0.004 - CC.torso_sdf(CC.to_rest(X[s][::2], P, ['hips', 'spine', 'chest']))))
        for p0, p1, rad in ((j['hip.L'], j['knee.L'], 0.25), (j['hip.R'], j['knee.R'], 0.25), (j['knee.L'], j['ankle.L'], 0.20), (j['knee.R'], j['ankle.R'], 0.20)):      # his arms off his legs, but what rests on them
            u = p1 - p0
            for Y in (V[s][::3], X[s][::3]):
                t = np.clip((Y - p0) @ u / (u @ u), 0, 1)
                r.append(12.0 * np.maximum(0.0, rad - np.linalg.norm(Y - p0 - t[:, None] * u, axis=1)))
    r.append(30.0 * np.maximum(0.0, 0.004 - sk.arm_gap(X['R'][::2], P, 'L', W.shape(kinds['L']))))
    # --- he sits: his seat on it, his weight over it
    r.append([25.0 * (K.softmin(np.concatenate([gap(p) for p in body + legs]), 0.01) + 0.035)])
    p = k['pelvis']
    r.append(5.0 * np.array([j['pelvis'][0] - p[0], j['pelvis'][1] - p[1], 1.6 * (j['pelvis'][2] - ZS - p[2])]))
    r.append([2.5 * (A.com(j)[1] - k.get('com_y', 0.0))])
    # --- the legs
    fw = A.feet_world(P)
    for s in 'LR':
        spec = k['legs'][s]
        heel, toe = fw[s]
        r.append(4.0 * (A.unit(j[f'knee.{s}'] - j[f'hip.{s}']) - A.unit(spec[1])))
        if spec[0] == 'on':                               # the sole on the line: (thigh's way, where the ankle is along it, the foot's azimuth)
            r.append(8.0 * (0.5 * (heel + toe)[:2] - np.array([spec[2], spec[4] if len(spec) > 4 else 0.0])))
            r.append(20.0 * (np.array([heel[2], toe[2]]) - ZS - 0.005))
            r.append(6.0 * (A.hunit(toe - heel) - az_dir(spec[3]))[:2])
            r.append([5.0 * A.axis(P, f'foot.{s}', (1.0, 0, 0))[2]])
        else:                                             # hanging: (thigh's way, shin's way, foot's way)
            r.append(4.0 * (A.unit(j[f'ankle.{s}'] - j[f'knee.{s}']) - A.unit(spec[2])))
            r.append(2.0 * (A.unit(toe - heel) - A.unit(spec[3])))
    for (a0, a1), (b0, b1), nd in ((('hip.R', 'knee.R'), ('hip.L', 'knee.L'), 0.42), (('knee.R', 'ankle.R'), ('knee.L', 'ankle.L'), k.get('shins', 0.34)), (('ankle.R', 'toe.R'), ('ankle.L', 'toe.L'), k.get('feet', 0.30)),
                                   (('knee.R', 'ankle.R'), ('hip.L', 'knee.L'), 0.36), (('hip.R', 'knee.R'), ('knee.L', 'ankle.L'), 0.36)):
        r.append([12.0 * max(0.0, nd - A.segd(j[a0], j[a1], j[b0], j[b1]))])
    for s in 'LR':
        r.append(18.0 * np.maximum(0.0, -0.008 - legs_gap(sk, P, j, s)))
    # --- the hands
    for s, spec in k.get('hands', {}).items():
        mid = hand_mid(j, s); palm, fing = K.hand_dirs(P, s)
        if spec[0] == 'line':                             # over the line at x, its fingers down the viewer's side (+1) or the far side (-1)
            g = set_hand(s, 'drape', (spec[1], 0.0, ZS), (0, -float(spec[2]), 0), (0, 0, -1.0))
            r.append(20.0 * (W.hand_pts(P, s) - hand_goal(s, g)).ravel())
        elif spec[0] == 'flat':                           # (x, y, fingers' way): its palm on the line
            r.append(12.0 * (mid[:2] - np.array(spec[1:3], float)))
            r.append([25.0 * K.softmin(gap(X[s]), 0.006)])
            r.append(4.0 * (palm - np.array([0, 0, -1.0]))); r.append(2.0 * (fing - A.unit(spec[3])))
        elif spec[0] == 'at':
            r.append(8.0 * (mid - np.asarray(spec[1], float) - [0, 0, ZS]))
            if len(spec) > 2 and spec[2] is not None:
                r.append(2.0 * (palm - A.unit(spec[2])))
            if len(spec) > 3:
                r.append(2.0 * (fing - A.unit(spec[3])))
    for nm, (p, w) in k.get('at', {}).items():
        q = np.array([np.nan if c is None else c for c in p], float) + np.array([0, 0, ZS])
        r.append(w * np.where(np.isnan(q), 0.0, j[nm] - np.nan_to_num(q)))
    if 'mug' in k:                                        # (where, which way its palm looks): level whatever he does
        at, pm = k['mug'][:2]
        c, d = mug_of(P, j)
        if 'lips' not in k:
            r.append(12.0 * (c - np.array(at, float) - [0, 0, ZS])); r.append(14.0 * (d - A.unit(np.array(k.get('tilt', (0, 0, 1.0)), float))))
        r.append(k.get('wpalm', 2.0) * (K.hand_dirs(P, 'R')[0] - A.unit(np.array(pm, float))))
        for Y, w in ((head, 25.0), (V['R'], 25.0), (V['L'], 12.0), (np.vstack(body), 20.0), (np.vstack(legs), 20.0)):
            r.append(w * np.maximum(0.0, 0.015 - mug_gap(Y, c, d)))
        if 'lips' in k:                                   # its rim at his lower lip, tipped toward him by so many degrees
            e, t = lips_of(P, c, d)
            a = math.radians(k['lips'])
            r.append(30.0 * (e - t)); r.append(14.0 * (d - A.unit(math.cos(a) * np.array([0, 0, 1.0]) + math.sin(a) * toward(P))))
    # --- the trunk and head
    a, b = (math.tan(math.radians(q)) for q in k['torso'])      # the trunk's lean: to screen right, toward the viewer
    r.append(6.0 * (A.unit(j['neck0'] - j['pelvis']) - A.unit(np.array([a, -b, 1.0]))))
    r.append(3.0 * (A.hunit(A.axis(P, 'hips', (0, -1.0, 0))) - az_dir(k['hips_az']))[:2])
    r.append(3.0 * (A.hunit(A.axis(P, 'chest', (0, -1.0, 0))) - az_dir(k['chest_az']))[:2])
    r.append([5.0 * (j['shoulder.R'][2] - j['shoulder.L'][2] - k.get('shoulders', 0.0))])
    az, pitch, roll = k['head']
    M = (P['head'] @ np.linalg.inv(REST['head']))[:3, :3]
    f, u = M @ np.array([0, -1.0, 0]), M @ np.array([0, 0, 1.0])
    w = az_dir(az, pitch)
    side = A.unit(np.cross(w, [0, 0, 1.0])); up = np.cross(side, w)
    q = math.radians(roll)
    r += [4.0 * (f - w), 3.0 * (u - (math.cos(q) * up + math.sin(q) * side))]
    r.append(A.twist_res({b: rot[b] for b in A.TWIST_B if b.startswith('thigh')}))
    for s in 'LR':
        r.append(arm_roll(rot, f'upper_arm.{s}'))
    d = (v - ref) / SCALE
    d[:6] = 0.0
    d[NB:] = (v[NB:] - ref[NB:] * np.where(ZERO > 0, 1.0, 0.0)) / SCALE[NB:]
    for s in 'LR':
        for b in (f'thigh.{s}.x', f'shin.{s}.x'):
            d[IDX[b]] = 0.0
    r.append(k.get('reg', 1.0) * 0.30 * REGV * d)
    r.append(0.03 * (np.array(rot['spine']) - np.array(rot['chest'])))
    return np.concatenate([np.ravel(a) for a in r])


def solve(k, x0, ref=None, n=60, tries=0, seed=0):
    ref = B.NEUTRAL if ref is None else ref
    rng = np.random.default_rng(seed)
    lo, hi = LO.copy(), HI.copy()
    if k.get('lock'):                                     # his seat and legs as they are in x0: only what is above them moves
        lo[SEATED], hi[SEATED] = x0[SEATED] - 2e-3, x0[SEATED] + 2e-3
    go = lambda a, m: least_squares(residuals, np.clip(a, lo + 1e-3, hi - 1e-3), args=(k, ref), bounds=(lo, hi), x_scale=SCALE, diff_step=1e-4, max_nfev=m)
    best = go(x0, n)
    for _ in range(tries):
        q = go(x0 + rng.normal(0, 1.0, len(x0)) * SCALE * np.concatenate([np.full(NB, 0.3), np.full(18, 2.2)]), n // 2)
        if q.cost < best.cost:
            best = go(q.x, n)
    return best


def report(v, k):
    sk = skin()
    rot, loc = unpack(v)
    P = pose(rot, loc); j = joints_posed(P)
    f = lambda X: f'{gap(X).min() * 100:+.1f}'
    kinds = {s: W.shape(k.get(f'hand_{s}', 'fist')) for s in 'LR'}
    out = [f"off the line (cm): body {f(np.vstack([p.at(P) for p in sk.body]))} legs {f(np.vstack([p.at(P) for p in sk.legs]))} shoes {f(sk.boot['L'].at(P))} {f(sk.boot['R'].at(P))} "
           + ' '.join(f"slv{s} {f(sk.slv[s].at(P))} hand{s} {f(sk.hand[kinds[s], s].at(P))}" for s in 'LR')]
    for s in 'LR':
        X = sk.hand[kinds[s], s].at(P); palm, fing = K.hand_dirs(P, s)
        out.append(f"{s}: head {CC.head_sdf(CC.to_rest(X, P, ['head'])).min() * 100:.0f} torso {CC.torso_sdf(CC.to_rest(X, P, ['hips', 'spine', 'chest'])).min() * 100:.0f} palm {np.round(palm, 1)} fingers {np.round(fing, 1)}")
    out.append('leg in leg ' + ' '.join(f'{max(0, -legs_gap(sk, P, j, s).min()) * 100:.1f}' for s in 'LR'))
    if 'mug' in k:
        c, d = mug_of(P, j)
        if 'lips' in k:
            e, t = lips_of(P, c, d); out.append(f'rim off his lip {np.linalg.norm(e - t) * 100:.1f}')
        out.append('mug to ' + ' '.join(f'{n} {mug_gap(Y, c, d).min() * 100:.1f}' for n, Y in (('head', deform(P, 'head', sk.head)), ('sleeves', np.vstack([sk.slv[s].at(P) for s in 'LR'])), ('body', np.vstack([p.at(P) for p in sk.body + sk.legs])))))
        out.append(f"mug at {np.round(c - [0, 0, ZS], 2)} (off {np.linalg.norm(c - np.array(k['mug'][0]) - [0, 0, ZS]) * 100:.1f}), tipped {math.degrees(math.acos(min(1, d[2]))):.1f}")
    out.append('at limit: ' + (' '.join(n for n, i in IDX.items() if min(v[i] - LO[i], HI[i] - v[i]) < 0.5 and not n.startswith('root')) or 'none'))
    out.append(f"com y {A.com(j)[1]:.2f} " + ' '.join(f'{n} {np.round(j[n] - [0, 0, ZS], 2)}' for n in ('pelvis', 'neck0', 'head_top', 'knee.L', 'ankle.L', 'knee.R', 'ankle.R')))
    return ' | '.join(out)
