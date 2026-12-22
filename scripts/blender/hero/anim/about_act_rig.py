"""Pose solving for the About act (solve_about_act.py): "He sets 'system'
straight". The whole body free, his skin against the word, a key described by
what it must do: what each hand holds, how the feet stand, where the weight
is, where the head faces. Built on work_act_rig's pieces.

The word hangs in the page's headline. One of his units is SIZE em of it, so
he is 4.9 em tall with his hair and clears the page's menu. Its plane is
y = 0, facing the viewer; the right edge of its "m" is at x = 0 when it is
straight; he stands a little under the headline's last baseline, two lines
below its own. Word coordinates are in em: u along the baseline from the
pen's start, v up from it.
Azimuths: 0 at the viewer (-Y), + toward screen right (+X)."""
import os, sys, math
import numpy as np
from scipy.optimize import least_squares
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import skin_contact as K  # noqa: E402
import clip_check as CC  # noqa: E402
import act_rig as A  # noqa: E402
import work_act_rig as W  # noqa: E402
from rigfk import pose, joints_posed, deform, REST  # noqa: E402

ZS = A.ZS
SIZE = 0.90                                            # em of the headline to one of his units
EM = 1.0 / SIZE
LINE, DROP = 0.94, 0.15                                # the headline's line height; his floor under its last baseline (em)
M_TOP = 0.602                                          # the top of its arches
M_EDGE, M_LEFT, X_H = 2.585, 1.955, 0.60               # the "m": right edge, left edge, x-height
BASE_Z = ZS + (2 * LINE + DROP) * EM                               # the word's baseline
W.RG.COLLAR_FOLLOW = 1.0                               # this act bends his neck: the collar goes with it
THICK = 0.05                                           # half the letters' depth
PIVOT = (0.20, 0.30)                                   # the nail it still hangs on, inside the "s"
# the letters as boxes: u0, u1, v0, v1
BOXES = np.array([(0.03, 0.365, 0.0, 0.61), (0.40, 0.78, -0.21, 0.60), (0.81, 1.15, 0.0, 0.61), (1.20, 1.48, 0.0, 0.77),
                  (1.52, 1.89, 0.0, 0.61), (M_LEFT, M_EDGE, 0.0, 0.61), (2.65, 2.82, -0.135, 0.13)])


def word_pt(u, v, th, y=0.0):
    """A point of the word, hanging th degrees clockwise (its right end down)."""
    a = math.radians(th)
    du, dv = (u - PIVOT[0]) * EM, (v - PIVOT[1]) * EM
    return np.array([(PIVOT[0] - M_EDGE) * EM + du * math.cos(a) + dv * math.sin(a), y, BASE_Z + PIVOT[1] * EM - du * math.sin(a) + dv * math.cos(a)])


def word_axes(th):
    a = math.radians(th)
    return np.array([math.cos(a), 0.0, -math.sin(a)]), np.array([math.sin(a), 0.0, math.cos(a)])


def comma_side(X, th, s):
    """How far arm s is on its own side of the comma (his left arm in front of
    it, his right behind): far off it, a lot."""
    ux, uz = word_axes(th)
    q = X - word_pt(0.0, 0.0, th)
    a, b, c, d = BOXES[-1] * EM
    off = np.maximum(np.maximum(a - q @ ux, q @ ux - b), np.maximum(c - q @ uz, q @ uz - d))
    return np.maximum(off, (-1.0 if s == 'L' else 1.0) * X[:, 1])


def word_gap(X, th, comma=True):
    """World points' distance to the word's letters."""
    ux, uz = word_axes(th)
    q = X - word_pt(0.0, 0.0, th)
    u, v, y = q @ ux, q @ uz, np.abs(X[:, 1])
    best = np.full(len(X), np.inf)
    for a, b, c, d in (BOXES if comma else BOXES[:-1]) * EM:
        du, dv, dy = np.maximum(a - u, u - b), np.maximum(c - v, v - d), y - THICK
        out = np.sqrt(np.maximum(du, 0) ** 2 + np.maximum(dv, 0) ** 2 + np.maximum(dy, 0) ** 2)
        best = np.minimum(best, out + np.minimum(np.maximum(np.maximum(du, dv), dy), 0.0))
    return best


BV, NB, IDX, SCALE, REGV, ZERO = W.BV, W.NB, W.IDX, W.SCALE, W.REGV, W.ZERO
unpack, pack = W.unpack, W.pack
NEUTRAL_ROT = {b: (0.0, 0.0, 0.0) for b in ('root', 'hips', 'spine', 'chest', 'neck', 'head')}
for _s in 'LR':
    NEUTRAL_ROT.update({f'{b}.{_s}': (0.0, 0.0, 0.0) for b in ('thigh', 'shin', 'foot', 'clavicle', 'upper_arm', 'hand')})
    NEUTRAL_ROT[f'forearm.{_s}'] = (12.0, 0.0, 0.0)
NEUTRAL = pack(NEUTRAL_ROT, {})


def bounds():
    lo, hi = [], []
    for b, axes in BV:
        for i, _ in enumerate(axes):
            lo.append(A.LIM[b][i][0]); hi.append(A.LIM[b][i][1])
    a, b = K.arm_bounds()
    a, b = a.copy(), b.copy()
    for s in 'LR':
        i = K.ARM_VARS.index(f'clav_x.{s}'); a[i], b[i] = -12, 30
        i = K.ARM_VARS.index(f'hand_x.{s}'); a[i], b[i] = -70, 70
        i = K.ARM_VARS.index(f'clav_z.{s}'); a[i], b[i] = -32, 32               # the shoulders reach forward with short arms
        i = K.ARM_VARS.index(f'twist.{s}'); a[i], b[i] = -125, 125
    lo, hi = np.concatenate([lo, a]).astype(float), np.concatenate([hi, b]).astype(float)
    # he leans from the hips; bent in the spine he was a hunchback and his neck had to crane back out of it
    for b, lim in dict(spine=((-10, 13), (-11, 11), (-9, 9)), chest=((-10, 13), (-11, 11), (-9, 9)), neck=((-15, 15), (-16, 16), (-12, 12)), head=((-24, 22), (-24, 24), (-20, 20))).items():
        for c, (x, y) in zip('xyz', lim):
            lo[IDX[f'{b}.{c}']], hi[IDX[f'{b}.{c}']] = x, y
    lo[IDX['hips.x']], hi[IDX['hips.x']] = -20, 50
    return lo, hi


LO, HI = bounds()


def skin():
    """His sample points, with the pointing hand too (the Work act never checked it)."""
    sk = W.skin()
    for kind in ('point', 'grip', 'cup', 'drape', 'rub'):
        if (kind, 'L') not in sk.hand:
            v, n = W.hand_mesh(kind)
            for s in 'LR':
                sk.hand[kind, s] = K.Part(v, n, W.RG.weights_hand, s, 300)
            sk.arm[kind] = K.Grid(K._hand_fn(kind), *sk._box([v]), 0.008)
    return sk


# ---------------------------------------------------------- hands that hold
# Where a letter's edge lies in the holding hand, in the hand's own frame
# (about_grips.py): the edge's middle c; u along it to the index side, n to the
# face the fingers are on, v into the letter.
FRAMES = dict(grip=dict(c=(-0.0751, 0.0, -0.186), u=(0.0, -0.9135, -0.4067), n=(0.0, 0.4067, -0.9135), v=(-1.0, 0.0, 0.0)),
              cup=dict(c=(-0.0753, 0.0, -0.19), u=(0.0, -0.7193, -0.6947), n=(0.0, 0.6947, -0.7193), v=(-1.0, 0.0, 0.0)),
              drape=dict(c=(-0.0763, 0.0, -0.215), u=(0.0, -0.7431, 0.6691), n=(0.0, -0.6691, -0.7431), v=(-1.0, 0.0, 0.0)),
              # palms together: the plane they share; n the fingers' way, u the index side
              rub=dict(c=(-0.078, 0.0, -0.28), u=(0.0, -1.0, 0.0), n=(0.0, 0.0, -1.0), v=(-1.0, 0.0, 0.0)))


def _rest(q, s, point=False):
    """From the hand's frame to the rest pose."""
    q = np.asarray(q, float)
    q = (q * W._k) @ W._Rz.T + np.asarray(W.BD.hand_wrist(), float) if point else q @ W._Rz.T
    return q * W.MIR if s == 'R' else q


def set_hand(s, kind, at, n, v):
    """Where hand s must be (its wrist, its turn) for its frame to lie at `at`
    with these axes in the world."""
    f = FRAMES[kind]
    n, v = A.unit(np.asarray(n, float)), A.unit(np.asarray(v, float))
    u = np.cross(v, n) if s == 'L' else np.cross(n, v)
    a = np.stack([_rest(f[k], s) for k in 'unv'], 1)
    M = np.stack([u, n, v], 1) @ a.T
    wr = np.array(W.mx(W.J['wrist'], 1.0 if s == 'L' else -1.0), float)
    return np.asarray(at, float) - M @ (_rest(f['c'], s, True) - wr), M


def hold_word(s, kind, u, th):
    """A hand on the word's edge at u (em), the word hanging th degrees: 'cup'
    (left) and 'grip' (right) from below, his left hand's fingers behind the
    letters and his right's in front; 'drape' over the top, its fingers in front."""
    uz = word_axes(th)[1]
    if kind in ('grip', 'cup'):
        return set_hand(s, kind, word_pt(u, 0.0, th), (0, 1.0 if s == 'L' else -1.0, 0), uz)
    return set_hand(s, kind, word_pt(u, M_TOP, th), (0, -1.0, 0), -uz)


CROSS = 9.0


def palms(s, at, f, m, slide=0.0, apart=0.0):
    """His palms together at `at`, fingers toward f, m from his right palm to
    his left; `slide` along the fingers (+ his left hand further), each hand's
    fingers crossing a little toward the other's side; `apart` from each other."""
    f, m = A.unit(np.asarray(f, float)), np.asarray(m, float)
    m = A.unit(m - (m @ f) * f)
    sg = 1.0 if s == 'L' else -1.0
    a = -sg * math.radians(CROSS)
    g = math.cos(a) * f + math.sin(a) * np.cross(m, f)
    return set_hand(s, 'rub', np.asarray(at, float) + sg * 0.5 * (slide * f + apart * m), g, -sg * m)


def hand_goal(s, T):
    """hand_pts' three points for a hand at T."""
    q = np.array(W.mx(W.J['wrist'], 1.0 if s == 'L' else -1.0), float)
    e = np.array(W.mx(W.J['hand_end'], 1.0 if s == 'L' else -1.0), float)
    return T[0] + (np.vstack([q, e, q + np.array([0.0, 0.2, -0.1])]) - q) @ T[1].T


def az_dir(az, pitch=0.0):
    return W.look_dir(az, pitch)


def hand_mid(j, s):
    return 0.45 * j[f'wrist.{s}'] + 0.55 * j[f'hand_end.{s}']


def rest_head(P):
    return np.linalg.inv(P['head'] @ np.linalg.inv(REST['head']))


def hinge(d, w, gap=0.004):
    return w * np.maximum(0.0, gap - d)


def residuals(v, k, ref):
    sk = skin()
    rot, loc = unpack(v)
    P = pose(rot, loc)
    j = joints_posed(P)
    th = k['word']
    r = []
    kinds = {s: k.get(f'hand_{s}', 'open') for s in 'LR'}
    V = {s: sk.slv[s].at(P) for s in 'LR'}
    X = {s: sk.hand[W.shape(kinds[s]), s].at(P) for s in 'LR'}
    head = deform(P, 'head', sk.head)
    # --- the word is solid, and he is solid to himself
    for p in sk.body + sk.legs:
        r.append(hinge(word_gap(p.at(P), th), 40.0, 0.03))
    r.append(hinge(word_gap(head, th), 40.0, 0.06))
    for s in 'LR':
        r.append(hinge(word_gap(V[s], th, False), 40.0, 0.02))
        r.append(hinge(comma_side(np.vstack([V[s], X[s]]), th, s), 30.0, 0.005))
        r.append(hinge(word_gap(X[s], th, False), 60.0, -0.010 if kinds[s] in ('grip', 'cup', 'drape') else 0.002))      # holding, it presses
        q = CC.to_rest(V[s], P, ['hips', 'spine', 'chest'])
        r.append(60.0 * CC.depth(CC.torso_sdf(q) - 0.008, sk.torso0[s]))
        for Y in (V[s][::2], X[s][::2]):
            r.append(25.0 * np.maximum(0.0, 0.012 - CC.head_sdf(CC.to_rest(Y, P, ['head']))))
        r.append(40.0 * np.maximum(0.0, 0.004 - CC.torso_sdf(CC.to_rest(X[s][::2], P, ['hips', 'spine', 'chest']))))
    o = kinds['L']
    if 'palms' not in k:
        r.append(40.0 * np.maximum(0.0, 0.004 - sk.arm_gap(X['R'][::2], P, 'L', W.shape(o))))
    # --- the hands
    ux, uz = word_axes(th)
    for s, spec in k.get('hands', {}).items():
        kind, mid = spec[0], hand_mid(j, s)
        palm, fing = K.hand_dirs(P, s)
        if kind == 'hold':                                # its grip on the word (u along it)
            r.append(35.0 * (W.hand_pts(P, s) - hand_goal(s, hold_word(s, kinds[s], spec[1], th))).ravel())
        elif kind in ('under', 'top'):                      # (u along the word, y in or out[, finger direction])
            sg = 1.0 if kind == 'under' else -1.0
            at = word_pt(spec[1], 0.0 if sg > 0 else X_H, th, spec[2])
            r += [12.0 * ((mid - at) @ ux), 12.0 * (mid - at)[1:2]]
            r.append([25.0 * (K.softmin(word_gap(X[s], th)) - 0.004)])
            r.append(k.get('wpalm', 4.0) * (palm - sg * uz))
            r.append([6.0 * min(0.0, -sg * float((mid - at) @ uz) - 0.02)])      # on its own side of the edge
            if len(spec) > 3:
                r.append(1.2 * (fing - A.unit(spec[3])))
        elif kind == 'at':                                # (where[, palm, fingers, weight])
            r.append((spec[4] if len(spec) > 4 else 10.0) * (mid - np.asarray(spec[1], float)))
            if len(spec) > 2 and spec[2] is not None:
                r.append(2.0 * (palm - A.unit(spec[2])))
            if len(spec) > 3 and spec[3] is not None:
                r.append(2.0 * (fing - A.unit(spec[3])))
        elif kind == 'waist':                             # on his own hip: where, in the rest pose; fingers forward and down, the elbow out
            M = (P['chest'] @ np.linalg.inv(REST['chest']))[:3, :3]
            o = 1.0 if s == 'L' else -1.0
            r.append(1.5 * (M.T @ fing - A.unit((-0.25 * o, -0.80, -0.55))))
            e = M.T @ (j[f'elbow.{s}'] - j[f'shoulder.{s}'])
            r.append([4.0 * (e[0] * o - 0.36), 3.0 * (e[1] - 0.12)])
            r.append(8.0 * (CC.to_rest(np.vstack([mid, mid]), P, ['hips', 'spine', 'chest'])[0] - np.asarray(spec[1], float)))
            r.append([25.0 * (K.softmin(CC.torso_sdf(CC.to_rest(X[s], P, ['hips', 'spine', 'chest']))) - 0.004)])
        elif kind == 'chin':                              # where on the head, rest space[, palm in the head's frame]
            H = rest_head(P)
            r.append(10.0 * (H[:3, :3] @ mid + H[:3, 3] - np.asarray(spec[1], float)))
            r.append([20.0 * (K.softmin(CC.head_sdf(CC.to_rest(X[s], P, ['head']))) - 0.006)])
            if len(spec) > 2:
                r.append(1.5 * (H[:3, :3] @ palm - A.unit(spec[2])))
    if 'palms' in k:                                      # palms together: (where, the fingers' way, from his right palm to his left)
        for s in 'LR':
            r.append(35.0 * (W.hand_pts(P, s) - hand_goal(s, palms(s, *k['palms'], k.get('slide', 0.0)))).ravel())
    for nm, (p, w) in k.get('at', {}).items():
        r.append(w * (j[nm] - np.asarray(p, float)))
    # --- the feet: ('plant', toe tip (x, y), azimuth, heel height[, weight]) or ('air', ankle, azimuth, toe-up degrees)
    fw = A.feet_world(P)
    for s in 'LR':
        spec = k['feet'][s]
        heel, toe = fw[s]
        if spec[0] == 'plant':
            d = az_dir(spec[2])
            w = spec[4] if len(spec) > 4 else 20.0
            r.append(w * (toe - np.array([spec[1][0], spec[1][1], ZS + 0.005])))
            r.append([10.0 * (heel[2] - (ZS + 0.010 + spec[3]))])
            r.append(6.0 * (A.hunit(toe - heel) - d)[:2])
            r.append([5.0 * A.axis(P, f'foot.{s}', (1.0, 0, 0))[2]])
        else:
            r.append(6.0 * (j[f'ankle.{s}'] - np.asarray(spec[1], float)))
            r.append(2.0 * (A.hunit(toe - heel) - az_dir(spec[2]))[:2])
            r.append([3.0 * (toe[2] - heel[2] - A.FOOT_LEN * math.sin(math.radians(spec[3])))])
        r.append(25.0 * np.maximum(0.0, ZS - np.array([heel[2], toe[2]])))
        kn = A.hunit(A.axis(P, f'thigh.{s}', (0, -1.0, 0)))                         # the knee over its foot
        r.append(k.get('wknee', 0.6) * (kn - A.hunit(toe - heel))[:2])
    for (a0, a1), (b0, b1), nd in ((('hip.R', 'knee.R'), ('hip.L', 'knee.L'), 0.42), (('knee.R', 'ankle.R'), ('knee.L', 'ankle.L'), 0.34),
                                   (('knee.R', 'ankle.R'), ('hip.L', 'knee.L'), 0.36), (('hip.R', 'knee.R'), ('knee.L', 'ankle.L'), 0.36)):
        r.append([12.0 * max(0.0, nd - A.segd(j[a0], j[a1], j[b0], j[b1]))])
    # --- the trunk
    if 'pelvis' in k:                                     # (x, y, height[, weight])
        x, y, h = k['pelvis'][:3]
        w = k['pelvis'][3] if len(k['pelvis']) > 3 else 3.0
        for c, t in zip(range(3), (x, y, None if h is None else ZS + h)):
            if t is not None:
                r.append([(w if c == 2 else w * k.get('drift', 1.0)) * (j['pelvis'][c] - t)])
    for b, nm in (('hips', 'hips_az'), ('chest', 'chest_az')):
        if nm in k:
            r.append(3.0 * (A.hunit(A.axis(P, b, (0, -1.0, 0))) - az_dir(k[nm]))[:2])
    if 'torso' in k:                                      # how far the trunk leans: (to screen right, toward the viewer), degrees
        a, b = (math.tan(math.radians(q)) for q in k['torso'])
        r.append(5.0 * (A.unit(j['neck0'] - j['pelvis']) - A.unit(np.array([a, -b, 1.0]))))
    if 'shoulders' in k:                                  # screen-left shoulder over the other (em)
        r.append([6.0 * (j['shoulder.R'][2] - j['shoulder.L'][2] - k['shoulders'])])
    if 'w' in k:                                          # the weight: 0 on his right foot, 1 on his left
        mid = {s: 0.5 * (fw[s][0] + fw[s][1])[:2] for s in 'LR'}
        r.append(k.get('wcom', 4.0) * (A.com(j)[:2] - k['w'] * mid['L'] - (1 - k['w']) * mid['R']))
    if 'head' in k:
        az, pitch, roll = k['head']
        M = (P['head'] @ np.linalg.inv(REST['head']))[:3, :3]
        f, u = M @ np.array([0, -1.0, 0]), M @ np.array([0, 0, 1.0])
        w = az_dir(az, pitch)
        side = A.unit(np.cross(w, [0, 0, 1.0])); up = np.cross(side, w)
        a = math.radians(roll)
        r += [4.0 * (f - w), 3.0 * (u - (math.cos(a) * up + math.sin(a) * side))]
    r.append(A.twist_res({b: rot[b] for b in A.TWIST_B if b.startswith('thigh')}))
    # --- near the pose it grows out of, effort spread down the spine
    d = (v - ref) / SCALE
    d[:3] = 0.0; d[3:6] = 0.0                             # the root goes where the feet take it
    d[NB:] = (v[NB:] - ref[NB:] * np.where(ZERO > 0, 1.0, 0.0)) / SCALE[NB:]
    r.append(k.get('reg', 1.0) * 0.35 * REGV * d)
    r.append(0.10 * np.array(rot['root'][:2]) / 10.0 * 3.0)
    b = np.array(rot['spine']) - np.array(rot['chest'])
    r.append(0.03 * b)
    for nm, (val, w) in k.get('bias', {}).items():
        r.append([w * (v[IDX[nm]] - val) / 10.0])
    return np.concatenate([np.ravel(a) for a in r])


def solve(k, x0, ref=None, n=80, tries=0, seed=0):
    ref = NEUTRAL if ref is None else ref
    rng = np.random.default_rng(seed)
    go = lambda a, m: least_squares(residuals, np.clip(a, LO + 1e-3, HI - 1e-3), args=(k, ref), bounds=(LO, HI), x_scale=SCALE, diff_step=1e-4, max_nfev=m)
    best = go(x0, n)
    for _ in range(tries):
        q = go(x0 + rng.normal(0, 1.0, len(x0)) * SCALE * np.concatenate([np.full(NB, 0.4), np.full(18, 2.2)]), n // 2)
        if q.cost < best.cost:
            best = go(q.x, n)
    return best


def face_az(v, az):
    """The start turned to face az about his own feet."""
    v = v.copy(); v[IDX['root.z']] = az
    return v


def report(v, k):
    sk = skin()
    rot, loc = unpack(v)
    P = pose(rot, loc); j = joints_posed(P)
    th = k['word']
    out = []
    for s in 'LR':
        X = sk.hand[W.shape(k.get(f'hand_{s}', 'open')), s].at(P)
        palm, fing = K.hand_dirs(P, s)
        out.append(f"{s}: word {word_gap(X, th, False).min() * 100:+.1f} cm, palm {np.round(palm, 1)} fingers {np.round(fing, 1)}")
        spec = k.get('hands', {}).get(s)
        g = hold_word(s, k[f'hand_{s}'], spec[1], th) if spec and spec[0] == 'hold' else palms(s, *k['palms'], k.get('slide', 0.0)) if 'palms' in k else None
        if g is not None:
            out[-1] += f" off its hold {np.abs(W.hand_pts(P, s) - hand_goal(s, g)).max() * 100:.1f} cm"
    out.append('in the word: ' + ' '.join(f'{nm} {max(0, -float(g)) * 100:.1f}' for nm, g in (
        ('head', word_gap(deform(P, 'head', sk.head), th).min()), ('body', min(word_gap(p.at(P), th).min() for p in sk.body)),
        ('slv', min(word_gap(sk.slv[s].at(P), th, False).min() for s in 'LR')))))
    q = {s: CC.head_sdf(CC.to_rest(sk.hand[W.shape(k.get(f'hand_{s}', 'open')), s].at(P), P, ['head'])).min() * 100 for s in 'LR'}
    t = {s: CC.torso_sdf(CC.to_rest(sk.hand[W.shape(k.get(f'hand_{s}', 'open')), s].at(P), P, ['hips', 'spine', 'chest'])).min() * 100 for s in 'LR'}
    out.append(f"hands to head {q['L']:.0f} {q['R']:.0f}, to torso {t['L']:.0f} {t['R']:.0f}")
    names = [n for n, i in IDX.items() if min(v[i] - LO[i], HI[i] - v[i]) < 0.5 and not n.startswith('root')]
    out.append('at limit: ' + (' '.join(names) or 'none'))
    out.append(f"pelvis {np.round(j['pelvis'] - [0, 0, ZS], 2)} knees {-rot['shin.L'][0]:.0f} {-rot['shin.R'][0]:.0f}")
    return ' | '.join(out)
