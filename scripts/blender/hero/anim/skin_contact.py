"""Skin-level contact for resting poses: the arms solved on the real surfaces.

act_rig holds joints to targets, which is enough for a fist on a hip but not
for hands that lie on something: in the first Work lean the wrists were on the
roof and the fingers 12 cm inside it, and the hands passed through each other
(lean_check.py). Here the hand and sleeve meshes' own points are skinned
(rig.py's weights) and kept outside a box (the roof) and outside the other
arm, whose distance field (body.py) is sampled once onto a grid in rest space.

Forearm twist (pronation) is a variable: half on the forearm, half on the hand
(as solve_lean2.with_twist), because laying a palm down needs about 90 degrees
of it and the act's solver has none.
"""
import os, sys
import numpy as np
from scipy.ndimage import map_coordinates
from scipy.spatial.transform import Rotation as Rot
from scipy.special import logsumexp
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from rigfk import pose, joints_posed, REST, BONES, RG, BD  # noqa: E402
import sdf as S  # noqa: E402

CACHE = os.environ.get('MESHCACHE', 'C:/Users/asus/AppData/Local/Temp/claude/s/567704151157/scratchpad/meshcache')
BONE = {n: (np.array(h, float), np.array(t, float)) for n, h, t, p in BONES}
IREST = {n: np.linalg.inv(REST[n]) for n in REST}
SLEEVES = 'sleeves_0.006_a_134b6afe'


class Grid:
    """A distance field on a rest-space grid (his left side; the right mirrors)."""
    def __init__(self, fn, lo, hi, h):
        self.lo, self.h = np.array(lo, float), h
        n = [int(np.ceil((b - a) / h)) + 1 for a, b in zip(lo, hi)]
        ax = [a + h * np.arange(k) for a, k in zip(lo, n)]
        p = np.stack(np.meshgrid(*ax, indexing='ij'), -1).reshape(-1, 3).astype(np.float32)
        self.d = np.concatenate([fn(c) for c in np.array_split(p, 1 + len(p) // 200000)]).reshape(n).astype(float)

    def __call__(self, p):
        return map_coordinates(self.d, ((p - self.lo) / self.h).T, order=1, mode='nearest')


def _hand_fn(kind):
    def f(p):
        old = BD.HAND_POSE
        BD.HAND_POSE = kind
        try:
            return BD.hands(p)
        finally:
            BD.HAND_POSE = old
    return f


def hand_mesh(kind):
    """The cached mesh of that hand: the one lying on its distance field."""
    best = None
    pre = 'hands_open_0.0024_a_' if kind == 'open' else 'hands_0.0024_a_'
    for f in sorted(os.listdir(CACHE)):
        if f.startswith(pre) and f.endswith('.npz'):
            z = np.load(os.path.join(CACHE, f))
            v = z['v']
            e = float(np.abs(_hand_fn(kind)(v[::400])).mean())
            if best is None or e < best[0]:
                best = (e, f, v.astype(float), z['n'].astype(float))
    print(f'hand {kind}: {best[1]} (off its field {best[0] * 1000:.2f} mm)')
    return best[2], best[3]


def _weights(fn, v):
    w = fn(v.astype(np.float32))
    tot = np.maximum(sum(w.values()), 1e-6)
    return {b: (a / tot).astype(float) for b, a in w.items() if a.max() > 0}


class Part:
    def __init__(self, v, n, wfn, side, keep=None, seed=3):
        m = v[:, 0] >= 0 if side == 'L' else v[:, 0] < 0
        v, n = v[m], n[m]
        if keep and keep < len(v):                     # spread out, not random clumps
            rng = np.random.default_rng(seed)
            c = v[rng.choice(len(v), min(len(v), keep * 12), replace=False)]
            idx, d = [0], np.linalg.norm(c - c[0], axis=1)
            for _ in range(keep - 1):
                i = int(d.argmax()); idx.append(i)
                d = np.minimum(d, np.linalg.norm(c - c[i], axis=1))
            v, n = c[idx], None
        self.v, self.n, self.w = v, n, _weights(wfn, v)

    def at(self, P, normals=False):
        acc, an = np.zeros_like(self.v), np.zeros_like(self.v)
        for b, w in self.w.items():
            M = P[b] @ IREST[b]
            acc += w[:, None] * (self.v @ M[:3, :3].T + M[:3, 3])
            if normals:
                an += w[:, None] * (self.n @ M[:3, :3].T)
        return (acc, an / np.maximum(np.linalg.norm(an, axis=1, keepdims=True), 1e-6)) if normals else acc


def into_rest(X, P, bones, side):
    """World points into the rest pose of an arm (through its nearest bone), on the left side."""
    best, out = np.full(len(X), np.inf), np.empty_like(X)
    for b in bones:
        M = P[b] @ IREST[b]
        h, t = M[:3, :3] @ BONE[b][0] + M[:3, 3], M[:3, :3] @ BONE[b][1] + M[:3, 3]
        u = t - h
        s = np.clip((X - h) @ u / (u @ u), 0, 1)
        d = np.linalg.norm(X - (h + s[:, None] * u), axis=1)
        m = d < best
        Mi = np.linalg.inv(M)
        out[m] = X[m] @ Mi[:3, :3].T + Mi[:3, 3]
        best = np.minimum(best, d)
    if side == 'R':
        out = out * np.array([-1.0, 1.0, 1.0])
    return out


class Arms:
    """Both arms' surfaces, with the given hand shape on each side."""
    def __init__(self, kinds, n_hand=420, n_sleeve=260):
        self.kinds = kinds
        mesh = {k: hand_mesh(k) for k in set(kinds.values())}
        z = np.load(os.path.join(CACHE, SLEEVES + '.npz'))
        sv, sn = z['v'].astype(float), z['n'].astype(float)
        self.hand = {s: Part(*mesh[kinds[s]], RG.weights_hand, s, n_hand) for s in 'LR'}
        self.sleeve = {s: Part(sv, sn, RG.WEIGHTS['sleeves'], s, n_sleeve) for s in 'LR'}
        self.full = {f'hand.{s}': Part(*mesh[kinds[s]], RG.weights_hand, s) for s in 'LR'}
        self.full.update({f'sleeve.{s}': Part(sv, sn, RG.WEIGHTS['sleeves'], s) for s in 'LR'})
        hv = np.vstack([m[0] for m in mesh.values()])
        hv = hv[hv[:, 0] > 0]
        self.hgrid = {k: Grid(_hand_fn(k), hv.min(0) - 0.12, hv.max(0) + 0.12, 0.008) for k in mesh}
        pv = sv[sv[:, 0] > 0]
        self.sgrid = Grid(BD.sleeves, pv.min(0) - 0.12, pv.max(0) + 0.12, 0.014)

    def gap(self, X, P, s):
        """Distance of world points to arm s (its hand and sleeve)."""
        dh = self.hgrid[self.kinds[s]](into_rest(X, P, [f'hand.{s}'], s))
        ds = self.sgrid(into_rest(X, P, [f'forearm.{s}', f'upper_arm.{s}'], s))
        return dh, ds


# the hand's own frame: palm toward -x, fingers toward -z, the index side -y (body.py)
_turn = BD._hand_tk()[0]
_Rz = np.asarray(S.rot_z(_turn), float)


def hand_dirs(P, s):
    """World directions the palm faces and the fingers point."""
    out = []
    M = (P[f'hand.{s}'] @ IREST[f'hand.{s}'])[:3, :3]
    for q in ((-1.0, 0, 0), (0, 0, -1.0)):
        d = np.array(q) @ _Rz.T
        if s == 'R':
            d = d * np.array([-1.0, 1.0, 1.0])
        out.append(M @ d)
    return out


def softmin(d, t=0.004):
    return float(-t * logsumexp(-np.asarray(d) / t))


ARM_VARS = [f'{b}.{s}' for s in 'LR' for b in ('clav_x', 'clav_z', 'ua_x', 'ua_y', 'ua_z', 'fa_x', 'twist', 'hand_x', 'hand_z')]
ARM_LIM = {'clav_x': (-10, 25), 'clav_z': (-20, 20), 'ua_x': (-180, 180), 'ua_y': (-180, 180), 'ua_z': (-180, 180),
           'fa_x': (0, 140), 'twist': (-100, 100), 'hand_x': (-60, 60), 'hand_z': (-35, 35)}


def arm_bounds():
    b = np.array([ARM_LIM[n.split('.')[0]] for n in ARM_VARS], float)
    return b[:, 0], b[:, 1]


def arm_pack(rot):
    x = []
    for s in 'LR':
        x += [rot.get(f'clavicle.{s}', (0, 0, 0))[0], rot.get(f'clavicle.{s}', (0, 0, 0))[2], *rot[f'upper_arm.{s}'],
              rot[f'forearm.{s}'][0], 0.0, rot.get(f'hand.{s}', (0, 0, 0))[0], rot.get(f'hand.{s}', (0, 0, 0))[2]]
    return np.array(x, float)


def arm_unpack(x, rot):
    """The body's rotations with these arms. The twist is shared by the forearm and the hand."""
    rot = dict(rot)
    for i, s in enumerate('LR'):
        cx, cz, ax, ay, az, fx, tw, hx, hz = x[9 * i:9 * i + 9]
        half = Rot.from_euler('y', tw / 2, degrees=True)
        rot[f'clavicle.{s}'] = (cx, 0.0, cz)
        rot[f'upper_arm.{s}'] = (ax, ay, az)
        rot[f'forearm.{s}'] = tuple((Rot.from_euler('x', fx, degrees=True) * half).as_euler('xyz', degrees=True))
        rot[f'hand.{s}'] = tuple((half * Rot.from_euler('xyz', (hx, 0.0, hz), degrees=True)).as_euler('xyz', degrees=True))
    return rot
