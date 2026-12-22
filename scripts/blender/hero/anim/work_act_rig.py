"""Pose solving for the Work act (solve_work_act.py): the whole body free,
skin against the real store (work_store.py), a key described by what it must
do: where the pointing fingertip is, where the other hand rests, how the feet
stand, where the head faces. Built on the rig copy of act_rig/skin_contact.

World units are his (0.6 of a store metre); angles of a look are degrees:
az 0 at -Y (out over the store), + toward +X (screen right); pitch + up."""
import os, sys, math
import numpy as np
from scipy.optimize import least_squares
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import skin_contact as K  # noqa: E402
import clip_check as CC  # noqa: E402
import act_rig as A  # noqa: E402
import clips as CL  # noqa: E402
from rigfk import pose, joints_posed, deform, REST, BD, RG, J, mx  # noqa: E402
from work_store import Store  # noqa: E402
from solve_work_idle import arm_vars, hand_pts, R0, L0  # noqa: E402

STORE = Store()
TOP = CL.WORK_ROOF_Z
BV = [(b, ax) for b, ax in A.VARS if not b.startswith(('clavicle', 'upper_arm', 'forearm', 'hand'))]
NB = sum(len(ax) for _, ax in BV)
IDX, _i = {}, 0
for _b, _ax in BV:
    for _c in _ax:
        IDX[f'{_b}.{_c}'] = _i; _i += 1
for _k, _n in enumerate(K.ARM_VARS):
    IDX[_n] = NB + _k


def unpack(v):
    rot, loc, i = {}, {}, 0
    for b, axes in BV:
        t = [0.0, 0.0, 0.0]
        for c in axes:
            t['xyz'.index(c)] = float(v[i]); i += 1
        (loc if b.endswith('@') else rot)[b.rstrip('@')] = tuple(t)
    return K.arm_unpack(v[NB:], rot), loc


def pack(rot, loc):
    v = []
    for b, axes in BV:
        src = loc.get(b[:-1], (0, 0, 0)) if b.endswith('@') else rot.get(b, (0, 0, 0))
        v += [src['xyz'.index(c)] for c in axes]
    return np.concatenate([np.array(v, float), arm_vars(rot)])


HUB = pack(R0, L0)


def bounds():
    lim = dict(A.LIM)
    lim['hips'] = ((-30, 62), (-50, 50), (-30, 30))
    lo, hi = [], []
    for b, axes in BV:
        for i, _ in enumerate(axes):
            lo.append(lim[b][i][0]); hi.append(lim[b][i][1])
    a, b = K.arm_bounds()
    a, b = a.copy(), b.copy()
    for s in 'LR':
        i = K.ARM_VARS.index(f'clav_x.{s}'); a[i], b[i] = -12, 30
    lo, hi = np.concatenate([lo, a]), np.concatenate([hi, b])
    return np.minimum(lo, HUB - 1), np.maximum(hi, HUB + 1)


LO, HI = bounds()
SCALE = np.concatenate([[0.3 if b.endswith('@') else 10.0 for b, ax in BV for _ in ax], np.full(18, 10.0)])

# the index fingertip of the pointing hand, rest space (his left side), and the way it points
_old, BD.HAND_POSE = BD.HAND_POSE, 'point'
_pts, _r = BD._finger_paths()[0]
BD.HAND_POSE = _old
_turn, _k = BD._hand_tk()
_Rz = np.asarray(K.S.rot_z(_turn), float)
_to = lambda q: (np.asarray(q, float) * _k) @ _Rz.T + np.asarray(BD.hand_wrist(), float)
_dir = (_pts[3] - _pts[2]) / np.linalg.norm(_pts[3] - _pts[2])
TIP = _to(_pts[3] + _dir * _r[3] * 0.95)
KNUCKLE = _to(_pts[0])
_old, BD.HAND_POSE = BD.HAND_POSE, 'w00'
HIP = 0.5 * (_to(BD._finger_paths()[0][0][0]) + _to(BD._finger_paths()[1][0][0]))      # the walking hand: the little person's hips
LEG = float(np.linalg.norm(_to(BD._finger_paths()[0][0][3]) - _to(BD._finger_paths()[0][0][0])))
BD.HAND_POSE = _old
MIR = np.array([-1.0, 1.0, 1.0])


def tip(P):
    """(fingertip, finger direction) of the pointing right hand."""
    a, b = deform(P, 'hand.R', np.stack([TIP, KNUCKLE]) * MIR)
    return a, (a - b) / np.linalg.norm(a - b)


def hip(P):
    """The hips of the little person his right hand plays."""
    return deform(P, 'hand.R', (HIP * MIR)[None])[0]


def shape(kind):
    """The hand whose skin stands for this one in the checks."""
    kind = BD.HAND_MIX[kind][1] if kind in BD.HAND_MIX else kind
    return 'w00' if kind[0] == 'w' else kind


def hand_mesh(kind):
    from cpu_view import hand_file
    z = np.load(hand_file(kind))
    return z['v'].astype(float), z['n'].astype(float)


class Skin:
    """Sample points over him, each carried by its skin weights."""
    def __init__(self):
        def part(f, w, s, n):
            z = np.load(os.path.join(K.CACHE, f)); return K.Part(z['v'].astype(float), z['n'].astype(float), w, s, n)
        self.body = [part('sweater_body_0.006_a_c661a2ca.npz', RG.WEIGHTS['sweater_body'], s, 260) for s in 'LR']
        self.legs = [part('trousers_0.006_0386ff89.npz', RG.WEIGHTS['trousers'], s, 90) for s in 'LR']
        self.slv = {s: part(K.SLEEVES + '.npz', RG.WEIGHTS['sleeves'], s, 340) for s in 'LR'}
        self.hand = {}
        for kind in ('fist', 'open', 'w00'):
            v, n = hand_mesh(kind)
            for s in 'LR':
                self.hand[kind, s] = K.Part(v, n, RG.weights_hand, s, 420 if s == 'L' else 220)
        # the arms' own distance fields, to keep one hand out of the other
        self.arm = {k: K.Grid(K._hand_fn(k), *self._box([hand_mesh(k)[0]]), 0.008) for k in ('fist', 'open', 'w00')}
        z = np.load(os.path.join(K.CACHE, K.SLEEVES + '.npz'))
        self.slvd = K.Grid(BD.sleeves, *self._box([z['v'].astype(float)]), 0.014)
        self.shoe = [part('shoes_0.006_a_0386ff89.npz', RG.WEIGHTS['shoes'], s, 45) for s in 'LR']
        from cpu_view import _latest
        hs = []
        for f in (_latest('skin_0.006_a_*.npz'), _latest('hair_0.006_a_*.npz')):
            v = np.load(f)['v'].astype(float)
            v = v[v[:, 2] > -1.05]
            rng = np.random.default_rng(1)
            c = v[rng.choice(len(v), 6000, replace=False)]
            i, d = [0], np.linalg.norm(c - c[0], axis=1)
            for _ in range(129):
                j = int(d.argmax()); i.append(j); d = np.minimum(d, np.linalg.norm(c - c[j], axis=1))
            hs.append(c[i])
        self.head = np.vstack(hs)
        self.torso0 = {s: CC.torso_sdf(self.slv[s].v) for s in 'LR'}

    @staticmethod
    def _box(vs):
        v = np.vstack(vs); v = v[v[:, 0] > 0]
        return v.min(0) - 0.12, v.max(0) + 0.12

    def arm_gap(self, X, P, s, kind):
        """How far world points are from arm s (its hand, its sleeve)."""
        return np.minimum(self.arm[kind](K.into_rest(X, P, [f'hand.{s}'], s)), self.slvd(K.into_rest(X, P, [f'forearm.{s}', f'upper_arm.{s}'], s)))


def _edges():
    """Points along every edge his body could press on: the store's back wall,
    its top; the brick building's roof edges and its left back corner."""
    w = CL.work_pt
    out = []
    for z in (-2.94, -2.86):
        out += [w((x, h, z)) for x in np.arange(0.3, 3.3, 0.07) for h in (2.40, 2.25, 2.0)]
    X, Z = CL.WORK_ROOF3['x'], CL.WORK_ROOF3['z']
    out += [w((X[0], 3.02, z)) for z in np.linspace(Z[0], Z[1], 24)] + [w((x, 3.02, Z[0])) for x in np.linspace(X[0], X[1], 30)]
    out += [w((X[0], h, z)) for z in np.linspace(Z[0], Z[1], 8) for h in (2.9, 2.7, 2.5)]
    out += [w((x, h, Z[0])) for x in np.linspace(X[0], X[1], 8) for h in (2.8, 2.5, 2.2, 1.9)]
    return np.array(out, float)


EDGES = _edges()
SK = None


def skin():
    global SK
    SK = SK or Skin()
    return SK


def look_dir(az, pitch):
    a, p = math.radians(az), math.radians(pitch)
    return np.array([math.sin(a) * math.cos(p), -math.cos(a) * math.cos(p), math.sin(p)])


def hinge(d, w, gap=0.004):
    return w * np.maximum(0.0, gap - d)


P_HUB = pose(R0, L0)
J_HUB = joints_posed(P_HUB)
FEET = A.feet_world(P_HUB)
REG = {'root': 0.25, 'root@': 0.10, 'hips': 0.5, 'spine': 0.8, 'chest': 0.8, 'neck': 0.7, 'head': 0.5, 'thigh': 0.15, 'shin': 0.08, 'foot': 0.3,
       'clav_x': 0.5, 'clav_z': 0.5, 'ua_x': 0.05, 'ua_y': 0.05, 'ua_z': 0.05, 'fa_x': 0.05, 'twist': 0.20, 'hand_x': 0.45, 'hand_z': 0.6}
REGV = np.array([REG[b.split('.')[0]] for b, ax in BV for _ in ax] + [REG[n.split('.')[0]] for n in K.ARM_VARS])
ZERO = np.array([0.0 if n.split('.')[0] in ('hand_x', 'hand_z', 'twist') else 1.0 for n in K.ARM_VARS])


def residuals(v, k, ref):
    sk = skin()
    rot, loc = unpack(v)
    P = pose(rot, loc)
    j = joints_posed(P)
    r = []
    kinds = {'R': k.get('hand_R', 'point'), 'L': k.get('hand_L', 'fist')}
    # --- the store is solid
    for p in sk.body + sk.legs:
        r.append(hinge(STORE.gap(p.at(P)), 60.0, 0.012))
    # thin edges slip between samples of him: the edges against his body too
    r.append(60.0 * np.maximum(0.0, 0.012 - CC.torso_sdf(CC.to_rest(EDGES, P, ['hips', 'spine', 'chest']))))
    head = deform(P, 'head', sk.head)
    r.append(hinge(STORE.gap(head), 30.0, 0.03))
    V = {s: sk.slv[s].at(P) for s in 'LR'}
    X = {s: sk.hand[kinds[s], s].at(P) for s in 'LR'}
    for s in 'LR':
        r.append(hinge(STORE.gap(V[s]), 60.0, 0.012 if s == 'R' else 0.004))
        r.append(hinge(STORE.gap(X[s]), 60.0, 0.03 if s == 'R' and ('tip' in k or 'hip' in k) else 0.003))
        q = CC.to_rest(V[s], P, ['hips', 'spine', 'chest'])            # sleeves outside the sweater
        r.append(60.0 * CC.depth(CC.torso_sdf(q) - 0.008, sk.torso0[s]))
        for Y in (V[s][::2], X[s][::2]):                                # and nothing through the head
            r.append(20.0 * np.maximum(0.0, 0.02 - CC.head_sdf(CC.to_rest(Y, P, ['head']))))
    # --- the pointing finger
    if 'tip' in k:
        t, d = tip(P)
        r.append(k.get('wtip', 25.0) * (t - np.asarray(k['tip'])))
        if 'dir' in k:
            r.append(k.get('wdir', 2.5) * (d - A.unit(k['dir'])))
    if 'hip' in k:
        r.append(25.0 * (hip(P) - np.asarray(k['hip'])))
        r.append(k.get('wfing', 2.5) * (K.hand_dirs(P, 'R')[1] - A.unit(k['fing'])))
    if 'palm' in k:
        r.append(k.get('wpalm', 1.0) * (K.hand_dirs(P, 'R')[0] - A.unit(k['palm'])))
    # --- the other hand: flat on the roof
    if 'rest_L' in k:
        mid = 0.45 * j['wrist.L'] + 0.55 * j['hand_end.L']
        r.append(10.0 * (mid[:2] - np.asarray(k['rest_L'][:2])))
        r.append([15.0 * (K.softmin(STORE.gap(X['L'])) - 0.012)])
        palm, fing = K.hand_dirs(P, 'L')
        r.append([1.5 * palm[0], 1.5 * palm[1]])
        a = math.radians(k.get('fingers_L', -30.0))
        r.append(1.0 * (fing[:2] - np.array([math.sin(a), -math.cos(a)]) * np.linalg.norm(fing[:2])))
    if 'hold_L' in k:                                                   # planted: exactly where an earlier pose put it
        r.append(40.0 * (hand_pts(P, 'L') - k['hold_L']).ravel())
    for nm, (p, w) in k.get('at', {}).items():                          # joints where the key wants them
        r.append(w * (j[nm] - np.asarray(p, float)))
    # --- feet
    fw = A.feet_world(P)
    for s in 'LR':
        spec = k.get('feet', {}).get(s, ('pin',))
        if spec[0] == 'pin':
            r += [20.0 * (fw[s][0] - FEET[s][0]), 20.0 * (fw[s][1] - FEET[s][1])]
        elif spec[0] == 'ball':                                        # the toe stays, the heel up
            r += [20.0 * (fw[s][1] - FEET[s][1]), [8.0 * (fw[s][0][2] - FEET[s][0][2] - spec[1])], 3.0 * (fw[s][0][:2] - FEET[s][0][:2])]
        elif spec[0] == 'step':                                        # stood somewhere else: (dx, dy), heel height, turn
            o = np.array([*spec[1], 0.0])
            fl = FEET[s][0] - FEET[s][1]
            t = math.radians(spec[3] if len(spec) > 3 else 0.0)
            fl = np.array([fl[0] * math.cos(t) - fl[1] * math.sin(t), fl[0] * math.sin(t) + fl[1] * math.cos(t), fl[2]])
            r += [20.0 * (fw[s][1] - FEET[s][1] - o), [8.0 * (fw[s][0][2] - FEET[s][0][2] - spec[2])],
                  3.0 * (fw[s][0][:2] - (FEET[s][1] + o + fl)[:2])]
        elif spec[0] == 'air':
            r += [spec[2] * (j[f'ankle.{s}'] - np.asarray(spec[1], float))]
        if spec[0] != 'air':
            r.append([5.0 * A.axis(P, f'foot.{s}', (1.0, 0, 0))[2]])    # no rolling onto its edge
        r.append(25.0 * np.maximum(0.0, A.ZS - np.array([fw[s][0][2], fw[s][1][2]])))
    # --- the head
    if 'head' in k:
        az, pitch, roll = k['head']
        M = (P['head'] @ np.linalg.inv(REST['head']))[:3, :3]
        f, u = M @ np.array([0, -1.0, 0]), M @ np.array([0, 0, 1.0])
        w = look_dir(az, pitch)
        side = A.unit(np.cross(w, [0, 0, 1.0])); up = np.cross(side, w)
        a = math.radians(roll)
        r += [4.0 * (f - w), 3.0 * (u - (math.cos(a) * up + math.sin(a) * side))]
    # --- near the pose it grows out of, effort spread down the spine
    d = (v - ref) / SCALE
    d[NB:] = (v[NB:] - ref[NB:] * np.where(ZERO > 0, 1.0, 0.0)) / SCALE[NB:]
    r.append(k.get('reg', 1.0) * 0.35 * REGV * d)
    # both sides of the torso bend together rather than one bone folding
    b = np.array([rot[q] for q in ('spine', 'chest')]) - np.array([R0[q] for q in ('spine', 'chest')])
    r.append(0.03 * (b[0] - b[1]))
    for nm, (val, w) in k.get('bias', {}).items():
        r.append([w * (v[IDX[nm]] - val) / 10.0])
    return np.concatenate([np.ravel(a) for a in r])


def solve(k, x0, ref=None, n=120, tries=0, seed=0):
    ref = HUB if ref is None else ref
    rng = np.random.default_rng(seed)
    best = None
    for t in range(tries + 1):
        a = x0 if t == 0 else x0 + rng.normal(0, 1.0, len(x0)) * SCALE * np.concatenate([np.full(NB, 0.6), np.full(18, 2.2)])
        q = least_squares(residuals, np.clip(a, LO + 1e-3, HI - 1e-3), args=(k, ref), bounds=(LO, HI), x_scale=SCALE, diff_step=1e-4,
                          max_nfev=n if tries == 0 else n // 3)
        if best is None or q.cost < best.cost:
            best = q
    if tries:
        best = least_squares(residuals, np.clip(best.x, LO + 1e-3, HI - 1e-3), args=(k, ref), bounds=(LO, HI), x_scale=SCALE, diff_step=1e-4, max_nfev=n)
    return best


def report(v, k):
    sk = skin()
    rot, loc = unpack(v)
    P = pose(rot, loc); j = joints_posed(P)
    kinds = {'R': k.get('hand_R', 'point'), 'L': k.get('hand_L', 'fist')}
    g = lambda X: float(STORE.gap(X).min())
    t, d = tip(P)
    out = [f"tip off by {np.linalg.norm(t - np.asarray(k['tip'])) * 100:.1f}" if 'tip' in k else '']
    if 'hip' in k:
        pa, fi = K.hand_dirs(P, 'R')
        out[0] = f"hip off by {np.linalg.norm(hip(P) - k['hip']) * 100:.1f} palm {np.round(pa, 2)} fingers {np.round(fi, 2)}"
    tv = A.unit(j['neck0'] - j['pelvis'])
    out.append(f"torso fwd {math.degrees(math.atan2(-tv[1], tv[2])):.0f} side {math.degrees(math.atan2(tv[0], tv[2])):+.0f}")
    out.append('in the store (cm): ' + ' '.join(f'{nm} {max(0, -x) * 100:.1f}' for nm, x in (
        ('body', min(g(p.at(P)) for p in sk.body)), ('legs', min(g(p.at(P)) for p in sk.legs)), ('head', g(deform(P, 'head', sk.head))),
        ('slvL', g(sk.slv['L'].at(P))), ('slvR', g(sk.slv['R'].at(P))), ('handL', g(sk.hand[kinds['L'], 'L'].at(P))), ('handR', g(sk.hand[kinds['R'], 'R'].at(P))))))
    names = [n for n, i in IDX.items() if min(v[i] - LO[i], HI[i] - v[i]) < 0.5 and not n.startswith('root')]
    out.append('at limit: ' + (' '.join(names) or 'none'))
    out.append('pelvis ' + str(np.round(j['pelvis'], 2)) + ' neck ' + str(np.round(j['neck0'], 2)) + ' shR ' + str(np.round(j['shoulder.R'], 2)) + ' elL ' + str(np.round(j['elbow.L'], 2)))
    return ' | '.join(out)


def skin_check(st, step=7):
    """Every `step`-th vertex of the finished pose against everything it could
    pass through: worst depth in cm (his world's units x 100)."""
    sk = skin()
    P = pose({b: tuple(v) for b, v in st['rot'].items()}, {b: tuple(v) for b, v in st['loc'].items()})
    if not hasattr(sk, 'full'):
        def part(f, w, s, stp):
            z = np.load(os.path.join(K.CACHE, f)); return K.Part(z['v'].astype(float)[::stp], z['n'].astype(float)[::stp], w, s)
        sk.full = {('body', s): part('sweater_body_0.006_a_c661a2ca.npz', RG.WEIGHTS['sweater_body'], s, step * 3) for s in 'LR'}
        sk.full.update({('legs', s): part('trousers_0.006_0386ff89.npz', RG.WEIGHTS['trousers'], s, step * 3) for s in 'LR'})
        sk.full.update({('shoe', s): part('shoes_0.006_a_0386ff89.npz', RG.WEIGHTS['shoes'], s, step * 3) for s in 'LR'})
        sk.full.update({('slv', s): part(K.SLEEVES + '.npz', RG.WEIGHTS['sleeves'], s, step) for s in 'LR'})
        for kind in ('fist', 'open', 'w00'):
            v, n = hand_mesh(kind)
            sk.full.update({(kind, s): K.Part(v[::step], n[::step], RG.weights_hand, s) for s in 'LR'})
        sk.t0 = {s: CC.torso_sdf(sk.full['slv', s].v) for s in 'LR'}
    kinds = {'R': shape(st['hand_R']), 'L': shape(st.get('hand_L', 'fist'))}
    X = {}
    out = {}
    worst = lambda d: round(max(0.0, -float(np.min(d))) * 100, 1)
    for s in 'LR':
        X['hand', s] = sk.full[kinds[s], s].at(P)
    out['hand in hand'] = max(worst(sk.arm_gap(X['hand', 'R'], P, 'L', kinds['L'])), worst(sk.arm_gap(X['hand', 'L'], P, 'R', kinds['R'])))
    for s in 'LR':
        for nm in ('body', 'legs', 'shoe', 'slv'):
            X[nm, s] = sk.full[nm, s].at(P)
            out[f'{nm}{s} in store'] = worst(STORE.gap(X[nm, s]))
        X['hand', s] = sk.full[kinds[s], s].at(P)
        out[f'hand{s} in store'] = worst(STORE.gap(X['hand', s]))
        q = CC.to_rest(X['slv', s], P, ['hips', 'spine', 'chest'])
        out[f'slv{s} in torso'] = round(float(CC.depth(CC.torso_sdf(q), sk.t0[s]).max()) * 100, 1)
        for nm in ('slv', 'hand'):
            out[f'{nm}{s} in head'] = worst(CC.head_sdf(CC.to_rest(X[nm, s], P, ['head'])))
            q = CC.to_rest(X['hand', s], P, ['hips', 'spine', 'chest'])
        out[f'hand{s} in torso'] = worst(CC.torso_sdf(q))
        out['edges in body'] = worst(CC.torso_sdf(CC.to_rest(EDGES, P, ['hips', 'spine', 'chest'])))
        out[f'floor {s}'] = round(max(0.0, A.ZS - float(X['shoe', s][:, 2].min())) * 100, 1)
    return {k: v for k, v in out.items() if v > 0.0}
