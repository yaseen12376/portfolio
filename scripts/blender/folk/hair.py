"""
Hair as a toy's is sculpted: a soft volume, and over it broad flat locks that
follow the way it is combed, each lying on the next like shingles and ending
in a point. A style is a volume, where the locks start, and which way they go.
"""
import numpy as np
from scipy.spatial import cKDTree

from forms import V, both_sides, ellipsoid, gradient, length, smax, smin, step, unit
import head as H

C = H.C


def scalp(q, grow=0.008):
    """The head's own shape, a little larger."""
    d = ellipsoid(q, V(0, 0.006, 0.022), V(0.184, 0.178, 0.178) + grow)
    return smin(d, ellipsoid(q, V(0, 0.010, -0.062), V(0.164, 0.150, 0.110) + grow), 0.06)


def _fall(vol, seeds, flow, steps, run, seed):
    """Locks laid on the volume: from each seed a walk along `flow`, kept on the surface."""
    r = np.random.default_rng(seed)
    x = seeds.copy()
    for _ in range(6):
        x -= gradient(vol, x) * vol(x)[:, None]
    n = len(x)
    L = run(x) * r.uniform(0.84, 1.14, n)
    wave = r.uniform(-np.pi, np.pi, n)
    path, normals = [x.copy()], [gradient(vol, x)]
    for i in range(1, steps):
        g = normals[-1]
        d = flow(x, i / steps, r)
        d = unit(d - g * (d * g).sum(1)[:, None])
        side = np.cross(g, d)
        d = unit(d + side * (0.16 * np.sin(i * 0.5 + wave))[:, None])
        x = x + d * (L / (steps - 1))[:, None]
        for _ in range(2):
            x -= gradient(vol, x) * vol(x)[:, None]
        path.append(x.copy())
        normals.append(gradient(vol, x))
    return np.stack(path, 1), np.stack(normals, 1), L


def _seeds(n, where, seed=0, lo=-0.35):
    """Points spread evenly over the head, where `where` says hair grows."""
    i = np.arange(n) + 0.5
    z = 1 - (1 - lo) * i / n
    a = np.pi * (1 + 5 ** 0.5) * i + seed
    s = np.sqrt(1 - z * z)
    d = np.column_stack([np.cos(a) * s, np.sin(a) * s, z])
    return d[where(d)] * 0.2


class Locks:
    """The distance to a set of flat locks."""

    def __init__(self, path, normal, width, thick, lift, taper=2.0, root=0.25):
        n, m = path.shape[:2]
        t = np.linspace(0, 1, m)
        path = path + normal * (lift[0] + (lift[1] - lift[0]) * t ** 1.5)[None, :, None]
        k = 3        # more points along each, so the edge is smooth
        u = np.linspace(0, m - 1, (m - 1) * k + 1)
        i0 = np.minimum(u.astype(int), m - 2)
        f = (u - i0)[None, :, None]
        self.p = (path[:, i0] * (1 - f) + path[:, i0 + 1] * f).reshape(-1, 3)
        self.n = unit((normal[:, i0] * (1 - f) + normal[:, i0 + 1] * f).reshape(-1, 3))
        tan = np.gradient(path, axis=1)
        self.t = unit((tan[:, i0] * (1 - f) + tan[:, i0 + 1] * f).reshape(-1, 3))
        s = u / (m - 1)
        shape = np.minimum(1, root + (1 - root) * step(0, 0.22, s)) * np.sqrt(np.maximum(1 - s ** taper, 0.0012))
        self.w = (width[:, None] * shape[None]).ravel()
        self.h = (thick * (0.45 + 0.55 * shape))[None].repeat(n, 0).ravel()
        self.along = np.broadcast_to(s, (n, len(s))).ravel()
        self.own = np.repeat(np.arange(n), len(s))
        self.tree = cKDTree(self.p)

    def near(self, p, k):
        e, j = self.tree.query(p, k=k, workers=-1)
        o = p[:, None] - self.p[j]
        b = np.cross(self.n[j], self.t[j])
        x, y, z = (o * b).sum(-1), (o * self.n[j]).sum(-1), (o * self.t[j]).sum(-1)
        w, h = self.w[j], self.h[j]
        # A flat oval across, with a low ridge down its middle.
        r = np.sqrt((x / w) ** 2 + (y / h) ** 2 + (z / np.maximum(w, 0.004)) ** 2)
        return (r - 1) * np.minimum(w, h * 1.6), j, x / np.maximum(w, 1e-4)

    def __call__(self, p, k=14, soft=0.0022):
        d, j, _ = self.near(p, k)
        a = d.min(1)
        first = self.own[j[np.arange(len(p)), d.argmin(1)]]
        b = np.where(self.own[j] != first[:, None], d, 9.0).min(1)
        return smin(a, np.minimum(b, a + 0.05), soft)

    def across(self, q):
        """How far off the middle line of its lock a point is, and the way across it: for the fine hairs."""
        j = self.tree.query(q)[1]
        z = ((q - self.p[j]) * self.t[j]).sum(1)
        b = np.clip(j + np.where(z > 0, 1, -1), 0, len(self.p) - 1)
        b = np.where(self.own[b] == self.own[j], b, j)
        f = np.clip(np.abs(z) / np.maximum(length(self.p[b] - self.p[j]), 1e-6), 0, 1)[:, None]
        side = unit(np.cross(self.n[j], self.t[j]) * (1 - f) + np.cross(self.n[b], self.t[b]) * f)
        return ((q - self.p[j] * (1 - f) - self.p[b] * f) * side).sum(1), side, self.own[j]

    def strands(self, v):
        """For the fine hairs: across the nearest lock, along it, and which one."""
        d, j, x = self.near(v, 8)
        i = d.argmin(1)
        r = np.arange(len(v))
        return np.column_stack([np.clip(x[r, i], -1, 1), self.along[j[r, i]], self.own[j[r, i]]])


def _down(x, *_):
    return np.tile(V(0, 0, -1), (len(x), 1))


def _hairline(d, high=0.62, side=0.10, back=-0.42):
    """Where hair grows, by direction: high over the forehead, in front of the ears, down to the nape."""
    front = -d[:, 1]
    z = np.where(front > 0.55, high, np.where(front > 0, side + (high - side) * step(0.15, 0.62, front), side + (back - side) * step(0.0, -0.55, front)))
    return d[:, 2] > z


def _edge(q, top, burn, nape):
    """How far above the hairline a point is: over the forehead, down in front of the ear, behind it to the nape."""
    a = np.degrees(np.arctan2(np.abs(q[:, 0]), -q[:, 1]))          # 0 in front, 180 behind
    z = np.interp(a, [0, 22, 40, 55, 66, 76, 84, 96, 110, 130, 180],
                  [top, top + 0.003, top - 0.002, top - 0.022, 0.5 * (top - 0.03 + burn), burn + 0.004, burn, burn + 0.010, nape + 0.045, nape + 0.006, nape])
    return q[:, 2] - z


def _ears(q):
    return ellipsoid(both_sides(q), V(0.200, 0.006, -0.040), V(0.044, 0.044, 0.056))


STYLES = {}


def style(fn):
    STYLES[fn.__name__] = fn
    return fn


def _closely(top=0.112, nape=-0.095, burn=-0.022):
    """Short at the sides and the back: what the men's cuts share, and hair that is tied up."""
    def cut(q, d):
        d = smax(d, -0.80 * _edge(q, top, burn, nape), 0.006)
        return smax(d, -_ears(q), 0.006)
    return cut


@style
def quiff():
    """Swept up and back from the forehead, short beside."""
    def vol(q):
        d = scalp(q, 0.010)
        d = smin(d, ellipsoid(q, V(0.006, -0.070, 0.168), V(0.130, 0.100, 0.062)), 0.050)
        return smin(d, ellipsoid(q, V(0, 0.030, 0.155), V(0.140, 0.130, 0.060)), 0.050)

    def flow(x, t, r):
        up = step(0.05, 0.14, x[:, 2])
        back = np.column_stack([0.30 * np.sign(x[:, 0] + 0.02) * step(0.02, 0.12, np.abs(x[:, 0])) + 0.22, np.full(len(x), 1.0), 0.45 - 1.0 * step(-0.08, 0.10, x[:, 1])])
        down = np.column_stack([0 * x[:, 0], np.full(len(x), 0.75), np.full(len(x), -0.75)])
        return back * up[:, None] + down * (1 - up[:, None])
    s = _seeds(235, lambda d: _hairline(d, 0.44, -0.10, -0.6), lo=-0.6)
    p, n, L = _fall(vol, s, flow, 9, lambda x: 0.060 + 0.085 * step(0.03, 0.16, x[:, 2]), 3)
    w = 0.0115 + 0.0115 * step(0.04, 0.16, s[:, 2] / 0.2 * 0.19)
    return Locks(p, n, w, 0.0085, (-0.0010, 0.0052)), vol, _closely(0.112)


@style
def short():
    """A side parting, the fringe swept over."""
    def vol(q):
        return smin(scalp(q, 0.011), ellipsoid(q, V(-0.015, -0.040, 0.145), V(0.150, 0.130, 0.058)), 0.050)

    def flow(x, t, r):
        up = step(0.05, 0.13, x[:, 2])
        over = np.column_stack([np.where(x[:, 0] > 0.070, 0.9, -1.0), -0.30 - 0.5 * step(0.05, -0.10, x[:, 1]), -0.35 + 0 * x[:, 0]])
        down = np.column_stack([0 * x[:, 0], np.full(len(x), 0.30), np.full(len(x), -1.0)])
        return over * up[:, None] + down * (1 - up[:, None])
    s = _seeds(230, lambda d: _hairline(d, 0.42, -0.10, -0.6), lo=-0.6)
    p, n, L = _fall(vol, s, flow, 9, lambda x: 0.060 + 0.075 * step(0.03, 0.16, x[:, 2]), 5)
    return Locks(p, n, 0.0120 + 0.0110 * step(0.04, 0.16, s[:, 2]), 0.0085, (-0.0010, 0.0050)), vol, _closely(0.108)


@style
def crop():
    """Cut close all over, textured forward: the one that fits under a hard hat."""
    def vol(q):
        return scalp(q, 0.0085)

    def flow(x, t, r):
        a = np.arctan2(x[:, 1] - 0.05, x[:, 0])
        whirl = np.column_stack([np.cos(a) + 0.5 * np.sin(a), np.sin(a) - 0.5 * np.cos(a), -0.6 + 0 * a])
        return whirl
    s = _seeds(400, lambda d: _hairline(d, 0.38, -0.12, -0.6), lo=-0.6)
    p, n, L = _fall(vol, s, flow, 7, lambda x: 0.046 + 0 * x[:, 0], 7)
    return Locks(p, n, np.full(len(s), 0.0105), 0.0062, (-0.0008, 0.0030)), vol, _closely(0.104)


@style
def curly():
    """A round cloud of curls: each a small spiral."""
    r = np.random.default_rng(11)

    def vol(q):
        return smin(ellipsoid(q, V(0, 0.020, 0.060), V(0.212, 0.200, 0.192)), ellipsoid(q, V(0, -0.050, 0.150), V(0.150, 0.110, 0.078)), 0.05)
    s = _seeds(260, lambda d: _hairline(d, 0.44, -0.06, -0.55), lo=-0.55)
    x = s.copy()
    for _ in range(6):
        x -= gradient(vol, x) * vol(x)[:, None]
    g = gradient(vol, x)
    a = unit(np.cross(g, V(0.3, 0.2, 1)))
    b = np.cross(g, a)
    t = np.linspace(0, 1, 15)
    turn = r.uniform(0, 6.28, len(x))[:, None] + np.where(r.random(len(x)) < 0.5, 1, -1)[:, None] * t[None] * 2 * np.pi * 1.55
    rad = (0.0270 * (1 - 0.86 * t))[None] * r.uniform(0.85, 1.15, len(x))[:, None]
    up = (-0.006 + 0.0150 * t)[None]
    p = x[:, None] + a[:, None] * (np.cos(turn) * rad)[..., None] + b[:, None] * (np.sin(turn) * rad)[..., None] + g[:, None] * up[..., None]
    n = np.repeat(g[:, None], 15, 1)
    lk = Locks(p, n, np.full(len(x), 0.0098), 0.0092, (0, 0), taper=5.0, root=0.7)
    return lk, lambda q: vol(q) + 0.006, _closely(0.116, -0.085)


def _tied(grow=0.0095, n=245, tie=V(0, 0.165, 0.070), seed=13):
    """All combed back to a tie: the scalp of the ponytail and of the bun."""
    def vol(q):
        return scalp(q, grow)

    def flow(x, t, r):
        return unit(tie - x)
    s = _seeds(n, lambda d: _hairline(d, 0.40, -0.14, -0.60), lo=-0.6)
    s = s[length(s - tie) > 0.05]
    p, nn, L = _fall(vol, s, flow, 9, lambda x: np.minimum(0.130, 0.80 * length(x - tie)), seed)
    return Locks(p, nn, np.full(len(s), 0.0135), 0.0066, (-0.0010, 0.0030)), vol


def _tail(a, pts, radii, n=9, seed=2, twist=2.4, w=0.0135):
    """A hank of hair along points: locks round its middle line."""
    pts, radii = np.array(pts, float), np.array(radii, float)
    m = 26
    t = np.linspace(0, 1, m)
    u = t * (len(pts) - 1)
    i = np.minimum(u.astype(int), len(pts) - 2)
    f = (u - i)[:, None]
    f = f * f * (3 - 2 * f) * 0.35 + f * 0.65
    c = pts[i] * (1 - f) + pts[i + 1] * f
    rad = np.interp(u, np.arange(len(pts)), radii)
    tan = unit(np.gradient(c, axis=0))
    x = unit(np.cross(tan, V(1, 0, 0.01)))
    y = np.cross(tan, x)
    P, N = [], []
    for k in range(n):
        g = 2 * np.pi * k / n + twist * t + a
        o = np.cos(g)[:, None] * x + np.sin(g)[:, None] * y
        P.append(c + o * rad[:, None] * 0.72)
        N.append(o)
    return Locks(np.array(P), np.array(N), np.full(n, w), 0.0105, (0, 0.002), taper=3.2, root=0.55)


def _scrunchie(c, axis, r, thick):
    """A hair tie: gathered cloth round the hank."""
    axis = unit(V(*axis))
    x = unit(np.cross(axis, V(1, 0, 0.01)))
    y = np.cross(axis, x)

    def f(q):
        o = q - V(*c)
        u, v, w = o @ x, o @ y, o @ axis
        a = np.arctan2(v, u)
        return np.sqrt((np.hypot(u, v) - r) ** 2 + (w / 1.15) ** 2) - thick * (1 + 0.16 * np.sin(a * 11) + 0.07 * np.sin(a * 23 + 1))
    return f


@style
def ponytail():
    lk, vol = _tied()
    tail = _tail(0.4, [(0, 0.170, 0.075), (0, 0.222, 0.092), (0, 0.262, 0.040), (0, 0.262, -0.045), (0, 0.236, -0.120)], [0.022, 0.040, 0.047, 0.036, 0.006], 10)
    return lk, vol, _closely(0.110, -0.110), [tail], [_scrunchie((0, 0.186, 0.082), (0, 1, 0.25), 0.0235, 0.0115)]


@style
def bun():
    lk, vol = _tied(tie=V(0, 0.100, 0.170), seed=17)
    r = np.random.default_rng(4)
    c = V(0, 0.105, 0.226)
    a = unit(V(0, 0.42, 0.9))
    x = unit(np.cross(a, V(1, 0, 0)))
    y = np.cross(a, x)
    t = np.linspace(0, 1, 30)
    P, N = [], []
    for k in range(3):        # wound round itself
        g = 2 * np.pi * (1.35 * t + k / 3)
        rad = 0.056 - 0.046 * t ** 1.3
        h = -0.016 + 0.052 * np.sin(np.pi * 0.5 * t)
        o = np.cos(g)[:, None] * x + np.sin(g)[:, None] * y
        p = c + o * rad[:, None] + a * h[:, None]
        P.append(p)
        N.append(unit(o * (1 - 0.7 * t)[:, None] + a * (0.15 + 0.85 * t)[:, None]))
    coil = Locks(np.array(P), np.array(N), np.full(3, 0.0215), 0.0160, (0, 0), taper=8, root=0.8)
    core = lambda q: ellipsoid(q, c, V(0.050, 0.050, 0.044))
    return lk, vol, _closely(0.110, -0.110), [coil, core], [_scrunchie(tuple(c - a * 0.030), tuple(a), 0.0420, 0.0110)]


@style
def lowtail():
    """Tied at the nape, so that a hard hat or a cap sits over it."""
    tie = V(0, 0.150, -0.070)
    lk, vol = _tied(grow=0.0085, tie=tie, seed=29)
    tail = _tail(0.9, [(0, 0.160, -0.066), (0, 0.196, -0.082), (0, 0.206, -0.130), (0, 0.190, -0.190)], [0.020, 0.033, 0.034, 0.005], 9)
    return lk, vol, _closely(0.106, -0.122), [tail], [_scrunchie((0, 0.170, -0.068), (0, 1, -0.20), 0.0215, 0.0105)]


def _curtain(hem, wide, flip):
    """Hair that hangs: over the head, then down round the neck, turning in or out at its hem."""
    def vol(q):
        d = scalp(q, 0.0125)
        z = np.clip((0.02 - q[:, 2]) / (0.02 - hem), 0, 1)
        top = np.sqrt(np.clip(1 - (np.maximum(q[:, 2] - 0.02, 0) / 0.186) ** 2, 0.004, 1))
        rx, ry = 0.192 * top + wide * np.sin(np.pi * 0.75 * z) + flip * z ** 4, 0.182 * top + 0.5 * wide * np.sin(np.pi * 0.75 * z) + flip * z ** 4
        r = np.hypot(q[:, 0], q[:, 1] - 0.014)
        k = np.sqrt((q[:, 0] / rx) ** 2 + ((q[:, 1] - 0.014) / ry) ** 2)
        side = np.maximum(r * (1 - 1 / np.maximum(k, 1e-6)), np.maximum(hem - 0.02 - q[:, 2], q[:, 2] - 0.150))
        return smin(d, side, 0.018)
    return vol


def _hang(vol, hem, part, seed, n, fringe, face, w=0.0165, wave=0.0):
    def flow(x, t, r):
        up = step(0.03, 0.15, x[:, 2])
        away = np.column_stack([np.sign(x[:, 0] - part) * 1.1, np.where(x[:, 1] > 0.02, 0.5, -0.25 if not fringe else -0.9), -0.25 + 0 * x[:, 0]])
        fall = np.column_stack([wave * np.sin(x[:, 2] * 46 + x[:, 1] * 9), 0.06 + 0 * x[:, 0], -1 + 0 * x[:, 0]])
        return away * up[:, None] + fall * (1 - up[:, None])
    s = _seeds(n, lambda d: _hairline(d, 0.40 if fringe else 0.62, -0.05, -0.75), lo=-0.75)

    def run(x):
        rest = np.maximum(x[:, 2] - hem, 0.03) * 1.22
        bang = (x[:, 1] < -0.075) & (np.abs(x[:, 0]) < 0.105) & (x[:, 2] > 0.05)
        return np.where(bang & fringe, np.maximum(x[:, 2] - 0.044, 0.03) * 1.30, np.minimum(rest, 0.400))
    p, nn, L = _fall(vol, s, flow, 21, run, seed)
    lk = Locks(p, nn, np.full(len(s), w), 0.0092, (-0.0015, 0.0058))

    def cut(q, d):
        d = smax(d, -face(q), 0.006)
        d = smax(d, -(scalp(q, 0.0035) if True else 0), 0.004)
        a = np.arctan2(q[:, 0], q[:, 1])
        ragged = 0.0050 * np.sin(a * 9 + 1) + 0.0035 * np.sin(a * 21)
        return smax(d, hem - 0.014 + ragged - q[:, 2], 0.006)
    return lk, lambda q: np.maximum(vol(q) + 0.004, -(vol(q) + 0.017)), cut


@style
def bob():
    """To the jaw, with a full fringe, the ends turned in."""
    vol = _curtain(-0.118, 0.032, -0.036)

    def face(q):
        m = both_sides(q)
        return smax(ellipsoid(q, V(0, -0.190, -0.085), V(0.142, 0.190, 0.140)), q[:, 1] + 0.035, 0.02)
    return _hang(vol, -0.112, 0.0, 19, 210, True, face)


@style
def long():
    """Parted at the side, in soft waves to the shoulders."""
    vol = _curtain(-0.205, 0.032, 0.000)

    def face(q):
        return smax(ellipsoid(q, V(0.018, -0.205, -0.070), V(0.146, 0.200, 0.200)), q[:, 1] + 0.030, 0.02)
    return _hang(vol, -0.200, 0.045, 23, 270, False, face, w=0.0185, wave=0.42)


def build(name, soft=None):
    """(distance to the hair, distance to its tie or None, its locks for the strands), in the figure's space.
    `soft`: the same hair with the gaps between its locks filled, for a light mesh."""
    got = STYLES[name]()
    lk, vol, cut = got[:3]
    more, ties = (got[3], got[4]) if len(got) > 3 else ([], [])

    def hair(p):
        q = p - C
        d = smin(lk(q), vol(q) + 0.0010, 0.003) if soft is None else smin(lk(q, soft=soft), vol(q) - 0.0025, soft)
        d = cut(q, d)
        for g in more:
            d = smin(d, g(q) if soft is None or not isinstance(g, Locks) else g(q, soft=soft), 0.003)
        return d
    tie = None if not ties else (lambda p: ties[0](p - C))
    return hair, tie, lk
