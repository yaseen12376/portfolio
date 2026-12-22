"""Pose solving for the Toolkit section (solve_toolkit.py): he stands behind the
line over the third column as at a workbench, one forearm on it, the other arm
reaching over it to hold a camera lens on the page's own tool buttons.

The line is the top of a thin rail: z = ZS, 0 < y < RAIL; he is behind it, and
what is behind it and under the line is not seen. (`bench` False in a key is
the first staging, a deep flat top he lay on: rejected as too kid-like.) The
camera stands level with the line. Units are his own; x to screen right, -y
toward the viewer. Built on about_act_rig's solver."""
import os, sys, math
import numpy as np
from scipy.optimize import least_squares
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import about_act_rig as B  # noqa: E402
from about_act_rig import K, CC, A, W, ZS, NB, IDX, SCALE, REGV, ZERO, unpack, pack, hinge, az_dir, set_hand, hand_goal, hand_mid, rest_head  # noqa: E402
from rigfk import pose, joints_posed, deform, REST  # noqa: E402
import figure as FG  # noqa: E402
import toolkit_grip  # noqa: E402,F401  (the hand that held a thin lens: the first stagings)
import toolkit_wand as WAND  # noqa: E402  (the fist round the lens's handle)

LENS_R, GLASS_R, LENS_T = 0.55, 0.465, 0.10            # the ring's outside, the glass, how thick where he holds it


def skin():
    sk = B.skin()
    for kind in ('lens', 'wand'):
        if (kind, 'R') not in sk.hand:
            v, n = W.hand_mesh(kind)
            for s in 'LR':
                sk.hand[kind, s] = K.Part(v, n, W.RG.weights_hand, s, 300)
            sk.arm[kind] = K.Grid(K._hand_fn(kind), *sk._box([v]), 0.008)
    return sk


RAIL, LINE_H = 0.10, 1.90                              # how deep the rail is; how high it stands over his floor


def bounds():
    lo, hi = B.LO.copy(), B.HI.copy()
    for b in ('root.x', 'root.y', 'root.z'):
        lo[IDX[b]], hi[IDX[b]] = -200, 200
    for b, (x, y, z) in dict(hips=(30, 25, 25), spine=(18, 12, 14), chest=(18, 12, 14), neck=(26, 28, 18), head=(30, 34, 24)).items():
        for c, m in zip('xyz', (x, y, z)):
            lo[IDX[f'{b}.{c}']], hi[IDX[f'{b}.{c}']] = -m, m
    for c in 'xyz':
        lo[IDX[f'root@.{c}']], hi[IDX[f'root@.{c}']] = -9, 9
    for s in 'LR':
        i = IDX[f'fa_x.{s}']; lo[i], hi[i] = 0, 146
    # how far a forearm turns either way from relaxed (the palm in and a bit back), comfortably.
    # Past that a hand reads as put on the wrong way round (the user saw it at once).
    i = IDX['twist.R']; lo[i], hi[i] = -62, 62
    return lo, hi


LO, HI = bounds()


def arm_roll(rot, b='upper_arm.R', limit=52.0):
    """A wall on how far his upper arm rolls round its own length. Without it the
    elbow can end up bending backwards: in a still it passes for an arm, but the
    sleeve flips over the moment he moves out of it."""
    t = abs(A.twist(rot[b]))
    return [6.0 * max(0.0, t - limit) / 57.3, 0.3 * max(0.0, t - 35.0) / 57.3]


def gap(X):
    """World points' distance to the top he lies on (y > 0, z < ZS)."""
    y, z = X[:, 1], X[:, 2] - ZS
    out = np.hypot(np.maximum(-y, 0), np.maximum(z, 0))
    return out + np.minimum(np.maximum(-y, z), 0.0)


def rail_gap(X):
    """World points' distance to the rail he stands behind (0 < y < RAIL, z < ZS)."""
    y, z = X[:, 1], X[:, 2] - ZS
    a = np.abs(y - 0.5 * RAIL) - 0.5 * RAIL
    return np.hypot(np.maximum(a, 0), np.maximum(z, 0)) + np.minimum(np.maximum(a, z), 0.0)


def standing(az, at):
    """Start: upright behind the rail, turned to az, the pelvis at `at` (over the line)."""
    v = B.NEUTRAL.copy()
    v[IDX['root.z']] = az
    for s, (ux, uz, fa) in dict(L=(25.0, 0.0, 75.0), R=(45.0, 0.0, 15.0)).items():
        v[IDX[f'ua_x.{s}']], v[IDX[f'ua_z.{s}']], v[IDX[f'fa_x.{s}']] = ux, uz, fa
    j = joints_posed(pose(*unpack(v)))
    d = REST['root'][:3, :3].T @ (np.array([at[0], at[1], ZS + at[2]]) - j['pelvis'])
    for c, q in zip('xyz', d):
        v[IDX[f'root@.{c}']] += q
    return v


def lying(az, up, at):
    """Start: face down, his head toward az and `up` degrees above his hips, the pelvis at `at`."""
    t = az_dir(az, up)
    n = np.array([0, 0, -1.0]); n = A.unit(n - (n @ t) * t)
    R = np.stack([np.cross(-n, t), -n, t], 1)
    F = REST['root'][:3, :3]
    from scipy.spatial.transform import Rotation
    e = Rotation.from_matrix(F.T @ R @ F).as_euler('xyz', degrees=True)
    v = B.NEUTRAL.copy()
    for c, q in zip('xyz', e):
        v[IDX[f'root.{c}']] = q
    for s in 'LR':
        v[IDX[f'shin.{s}.x']] = -95.0
    for b, x, y in (('spine', -6, 0), ('chest', -9, -4), ('neck', -18, -14), ('head', -20, -20)):      # his head up, his face to the viewer
        v[IDX[f'{b}.x']], v[IDX[f'{b}.y']] = x, y
    for s, (ux, uz, fa) in dict(L=(-25.0, 0.0, 120.0), R=(40.0, 0.0, 20.0)).items():
        v[IDX[f'ua_x.{s}']], v[IDX[f'ua_z.{s}']], v[IDX[f'fa_x.{s}']] = ux, uz, fa
    j = joints_posed(pose(*unpack(v)))
    d = F.T @ (np.array([at[0], at[1], ZS + at[2]]) - j['pelvis'])
    for c, q in zip('xyz', d):
        v[IDX[f'root@.{c}']] += q
    return v


def lens_hand(C, nrm, phi, h=0.0):
    """Where his right hand must be to hold the lens by its ring, phi degrees
    round from the top toward screen right: the fingers on the viewer's side.
    h: its handle, from the ring to his fingers."""
    C, nrm = np.array([C[0], C[1], ZS + C[2]]), A.unit(np.asarray(nrm, float))
    up = np.array([0, 0, 1.0]); up = A.unit(up - (up @ nrm) * nrm)
    rt = np.cross(up, nrm) * 1.0
    rt = rt if rt[0] > 0 else -rt
    d = math.cos(math.radians(phi)) * up + math.sin(math.radians(phi)) * rt
    return set_hand('R', 'lens', C + (LENS_R + h) * d, nrm, -d)


_WC = [B._rest(WAND.FRAME['c'], 'R', True), B._rest(WAND.FRAME['v'], 'R'), np.array(W.mx(W.J['wrist'], -1.0), float)]


def wand_of(P, j):
    """(the middle of his fist on the handle, the way the handle points) in the world."""
    M = (P['hand.R'] @ np.linalg.inv(REST['hand.R']))[:3, :3]
    return j['wrist.R'] + M @ (_WC[0] - _WC[2]), M @ _WC[1]


def wand_dir(a, back=0.22):
    """a: degrees on the screen from straight down, + to the right; back: the far end tips away from the viewer."""
    a = math.radians(a)
    return A.unit(np.array([math.sin(a), back, -math.cos(a)]))


def lens_box(X, at, d):
    """Points' distance to the lens at the end of the pushed-in handle."""
    c = at + WAND.REACH0 * d
    n = A.unit(np.array([0, -1.0, 0]) - (np.array([0, -1.0, 0]) @ d) * d); w = np.cross(d, n)
    q = np.abs((X - c) @ np.stack([w, d, n], 1)) - np.array([WAND.LENS[0], WAND.LENS[1], 0.05])
    return np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(1), 0.0)


def lens_at(P, k):
    """(centre over the line, the way its face looks, the hand's place round it): given, or
    held to his right eye ('eye': how far before the head's middle, the hand's place)."""
    if 'eye' in k:
        H = P['head'] @ np.linalg.inv(REST['head'])
        e = np.array(FG.eyeball_center(-1), float)
        y, phi = k['eye'][:2]
        dx, dz = k['eye'][2] if len(k['eye']) > 2 else (0.0, 0.0)
        C = H[:3, :3] @ np.array([e[0] + dx, y, e[2] + dz]) + H[:3, 3]
        return (C[0], C[1], C[2] - ZS), tuple(H[:3, :3] @ np.array([0, -1.0, 0])), phi
    return k.get('lens')


def residuals(v, k, ref):
    sk = skin()
    rot, loc = unpack(v)
    P = pose(rot, loc)
    j = joints_posed(P)
    r = []
    bench = k.get('bench', True)
    gap = rail_gap if bench else globals()['gap']
    kinds = {s: k.get(f'hand_{s}', 'fist') for s in 'LR'}
    V = {s: sk.slv[s].at(P) for s in 'LR'}
    X = {s: sk.hand[W.shape(kinds[s]), s].at(P) for s in 'LR'}
    head = deform(P, 'head', sk.head)
    # --- the top is solid, and he is solid to himself
    body = [p.at(P) for p in sk.body]
    legs = [p.at(P) for p in sk.legs]
    for p in body + ([] if bench else legs):
        r.append(hinge(gap(p), 30.0, 0.0))
        if bench:                                         # behind the rail, never through it to the viewer's side
            r.append(30.0 * np.where(p[:, 2] < ZS + 0.03, np.maximum(0.0, RAIL + 0.02 - p[:, 1]), 0.0))
    r.append(hinge(gap(head), 30.0, 0.02))
    for s in 'LR':
        r.append(hinge(gap(V[s]), 30.0, 0.0))
        r.append(hinge(gap(X[s]), 30.0, 0.004))
        q = CC.to_rest(V[s], P, ['hips', 'spine', 'chest'])
        r.append(50.0 * CC.depth(CC.torso_sdf(q) - 0.008, sk.torso0[s]))
        for Y in (V[s][::2], X[s][::2]):
            r.append(25.0 * np.maximum(0.0, 0.006 - CC.head_sdf(CC.to_rest(Y, P, ['head']))))
        r.append(30.0 * np.maximum(0.0, 0.004 - CC.torso_sdf(CC.to_rest(X[s][::2], P, ['hips', 'spine', 'chest']))))
    r.append(30.0 * np.maximum(0.0, 0.004 - sk.arm_gap(X['R'][::2], P, 'L', W.shape(kinds['L']))))
    # --- what rests on it: his tummy, his knees, an elbow
    if not bench:
        r.append([20.0 * K.softmin(np.concatenate([gap(p) for p in body]), 0.01)])
    for s in 'LR':
        if not bench:
            r.append([14.0 * (j[f'knee.{s}'][2] - ZS - 0.17)])
        if s in k.get('elbows', '' if bench else 'L'):
            r.append([20.0 * K.softmin(gap(V[s]), 0.008)])
    for nm, (p, w) in k.get('at', {}).items():
        q = np.array([np.nan if c is None else c for c in p], float) + np.array([0, 0, ZS])
        r.append(w * np.where(np.isnan(q), 0.0, j[nm] - np.nan_to_num(q)))
    # --- the hands
    for s, spec in k.get('hands', {}).items():
        mid = hand_mid(j, s)
        palm, fing = K.hand_dirs(P, s)
        H = rest_head(P)
        if spec[0] == 'cheek':                            # where on the head, rest space[, palm, fingers in the head's frame]
            r.append(8.0 * (H[:3, :3] @ mid + H[:3, 3] - np.asarray(spec[1], float)))
            r.append([20.0 * (K.softmin(CC.head_sdf(CC.to_rest(X[s], P, ['head']))) - 0.004)])
            if len(spec) > 2 and spec[2] is not None:
                r.append(1.5 * (H[:3, :3] @ palm - A.unit(spec[2])))
            if len(spec) > 3:
                r.append(1.5 * (H[:3, :3] @ fing - A.unit(spec[3])))
        elif spec[0] == 'at':
            r.append(8.0 * (mid - np.asarray(spec[1], float) - [0, 0, ZS]))
            if len(spec) > 2 and spec[2] is not None:
                r.append(2.0 * (palm - A.unit(spec[2])))
            if len(spec) > 3:
                r.append(2.0 * (fing - A.unit(spec[3])))
    if 'wand' in k:                                       # (where his fist is, the way the handle points): how far it is turned round itself is his wrist's choice
        (at, a, back), (c, d) = k['wand'], wand_of(P, j)
        r.append(np.array(k.get('wfist', (25.0, 25.0, 25.0))) * (c - np.array(at, float) - [0, 0, ZS])); r.append(10.0 * (d - wand_dir(a, back)))
        for Y, w in ((head, 20.0), (V['R'], 20.0), (V['L'], 12.0), (np.vstack(body), 12.0)):
            r.append(w * np.maximum(0.0, 0.03 - lens_box(Y, c, d)))
        t = np.clip((V['R'] - c) @ d, -WAND.BUTT - 0.03, 0.0)      # the handle's end clears his own sleeve
        r.append(20.0 * np.maximum(0.0, WAND.RAD + 0.015 - np.linalg.norm(V['R'] - c - t[:, None] * d, axis=1)))
        if 'palm' in k:
            r.append(k.get('wpalm', 1.5) * (K.hand_dirs(P, 'R')[0] - A.unit(np.array(k['palm'], float))))
    lens = None if 'wand' in k else lens_at(P, k)
    if lens:
        C, nrm, phi = lens
        r.append(k.get('wlens', 25.0) * (W.hand_pts(P, 'R') - hand_goal('R', lens_hand(C, nrm, phi, k.get('handle', 0.0)))).ravel())
        c = np.array([C[0], C[1], ZS + C[2]])             # the ring clears his head and sleeves
        n = A.unit(np.asarray(nrm, float))
        for Y, w in ((head, 20.0), (V['R'], 20.0), (V['L'], 15.0)):
            d = Y - c; h = d @ n; rad = np.linalg.norm(d - h[:, None] * n, axis=1)
            r.append(w * np.maximum(0.0, 0.03 - np.maximum(rad - LENS_R, np.abs(h) - 0.5 * LENS_T)))
    if not bench:
        # --- his shins and feet, in the air
        for s in 'LR':
            a, b = k['shins'][s]
            r.append(3.0 * (A.unit(j[f'ankle.{s}'] - j[f'knee.{s}']) - A.unit(a)))
            r.append(1.5 * (A.unit(j[f'toe.{s}'] - j[f'ankle.{s}']) - A.unit(b)))
        for (a0, a1), (b0, b1), nd in ((('hip.R', 'knee.R'), ('hip.L', 'knee.L'), 0.40), (('knee.R', 'ankle.R'), ('knee.L', 'ankle.L'), 0.27),
                                       (('ankle.R', 'toe.R'), ('ankle.L', 'toe.L'), 0.30), (('ankle.R', 'toe.R'), ('knee.L', 'ankle.L'), 0.28), (('knee.R', 'ankle.R'), ('ankle.L', 'toe.L'), 0.28)):
            r.append([12.0 * max(0.0, nd - A.segd(j[a0], j[a1], j[b0], j[b1]))])
    # --- the trunk and head
    if bench:
        for s in 'LR':                                    # a forearm laid along the rail: (wrist's place, elbow's place)
            if s in k.get('rest', {}):
                w, e = k['rest'][s]
                r.append(8.0 * (j[f'wrist.{s}'] - np.array(w) - [0, 0, ZS])); r.append(6.0 * (j[f'elbow.{s}'] - np.array(e) - [0, 0, ZS]))
                r.append([25.0 * K.softmin(gap(V[s]), 0.008)])
                palm, _ = K.hand_dirs(P, s)
                r.append(2.0 * (palm - np.array([0, 0, -1.0])))
        r.append(4.0 * (j['pelvis'] - np.array(k['pelvis']) - [0, 0, ZS]))
        a, b = (math.tan(math.radians(q)) for q in k['torso'])      # the trunk's lean: to screen right, toward the viewer
        r.append(6.0 * (A.unit(j['neck0'] - j['pelvis']) - A.unit(np.array([a, -b, 1.0]))))
        r.append(3.0 * (A.hunit(A.axis(P, 'chest', (0, -1.0, 0))) - az_dir(k['chest_az']))[:2])
        r.append([5.0 * (j['shoulder.R'][2] - j['shoulder.L'][2] - k.get('shoulders', 0.0))])
    else:
        r.append(3.0 * (A.hunit(j['neck0'] - j['pelvis']) - az_dir(k['trunk']))[:2])
    if 'head' in k:
        az, pitch, roll = k['head']
        M = (P['head'] @ np.linalg.inv(REST['head']))[:3, :3]
        f, u = M @ np.array([0, -1.0, 0]), M @ np.array([0, 0, 1.0])
        w = az_dir(az, pitch)
        side = A.unit(np.cross(w, [0, 0, 1.0])); up = np.cross(side, w)
        a = math.radians(roll)
        r += [4.0 * (f - w), 3.0 * (u - (math.cos(a) * up + math.sin(a) * side))]
    r.append(A.twist_res({b: rot[b] for b in A.TWIST_B if b.startswith('thigh')}))
    if 'wand' in k:
        r.append(arm_roll(rot))
    d = (v - ref) / SCALE
    d[:6] = 0.0
    d[NB:] = (v[NB:] - ref[NB:] * np.where(ZERO > 0, 1.0, 0.0)) / SCALE[NB:]
    r.append(k.get('reg', 1.0) * 0.30 * REGV * d)
    r.append(0.03 * (np.array(rot['spine']) - np.array(rot['chest'])))
    return np.concatenate([np.ravel(a) for a in r])


def solve(k, x0, ref=None, n=60, tries=0, seed=0):
    ref = B.NEUTRAL if ref is None else ref
    rng = np.random.default_rng(seed)
    go = lambda a, m: least_squares(residuals, np.clip(a, LO + 1e-3, HI - 1e-3), args=(k, ref), bounds=(LO, HI), x_scale=SCALE, diff_step=1e-4, max_nfev=m)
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
    g = rail_gap if k.get('bench', True) else gap
    f = lambda X: f'{g(X).min() * 100:+.0f}'
    out = [f"over the top (cm): body {f(np.vstack([p.at(P) for p in sk.body]))} legs {f(np.vstack([p.at(P) for p in sk.legs]))} head {f(deform(P, 'head', sk.head))} "
           + ' '.join(f"slv{s} {f(sk.slv[s].at(P))} hand{s} {f(sk.hand[W.shape(k.get(f'hand_{s}', 'fist')), s].at(P))}" for s in 'LR')]
    q = {s: CC.head_sdf(CC.to_rest(sk.hand[W.shape(k.get(f'hand_{s}', 'fist')), s].at(P), P, ['head'])).min() * 100 for s in 'LR'}
    out.append(f"hands to head {q['L']:.0f} {q['R']:.0f}")
    if 'wand' in k:
        c, d = wand_of(P, j); out.append(f"fist off {np.linalg.norm(c - np.array(k['wand'][0]) - [0, 0, ZS]) * 100:.1f} cm, handle off {math.degrees(math.acos(np.clip(d @ wand_dir(*k['wand'][1:]), -1, 1))):.0f} deg, lens to head {lens_box(deform(P, 'head', sk.head), c, d).min() * 100:.0f} body {lens_box(np.vstack([p.at(P) for p in sk.body]), c, d).min() * 100:.0f}; wrist x {v[IDX['hand_x.R']]:.0f} z {v[IDX['hand_z.R']]:.0f}")
    elif lens_at(P, k):
        out.append(f"off the lens {np.abs(W.hand_pts(P, 'R') - hand_goal('R', lens_hand(*lens_at(P, k), k.get('handle', 0.0)))).max() * 100:.1f}")
    out.append('at limit: ' + (' '.join(n for n, i in IDX.items() if min(v[i] - LO[i], HI[i] - v[i]) < 0.5 and not n.startswith('root')) or 'none'))
    out.append(' '.join(f'{n} {np.round(j[n] - [0, 0, ZS], 2)}' for n in ('pelvis', 'neck0', 'shoulder.R', 'elbow.L', 'head_top', 'ankle.L')))
    return ' | '.join(out)
