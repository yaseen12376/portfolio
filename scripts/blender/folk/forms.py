"""
Shapes as distance functions: how far a point is from a surface, negative
inside. Two shapes join with a soft seam (smin), one is cut from another
(smax), and folds, ribs and stitches are added to the distance. Points are
[n, 3] arrays, metres, Z up, the figure facing -Y.
"""
import numpy as np
from scipy.interpolate import PchipInterpolator
from skimage.measure import marching_cubes


def V(*a):
    return np.array(a, float)


MIRROR = V(-1, 1, 1)


def length(v):
    return np.sqrt((v * v).sum(-1))


def unit(v):
    return v / np.maximum(length(v), 1e-9)[..., None]


def step(a, b, x):
    """0 up to a, 1 from b on, smooth between."""
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def bump(x, w):
    return np.exp(-(x / w) ** 2)


def smin(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b + (a - b) * h - k * h * (1 - h)


def smax(a, b, k):
    return -smin(-a, -b, k)


def both_sides(p):
    """The same point on the left side: for anything that is there twice."""
    return np.column_stack([np.abs(p[:, 0]), p[:, 1], p[:, 2]])


def segment(p, a, b):
    """Distance to the line from a to b, and how far along it (0..1)."""
    ab = b - a
    t = np.clip((p - a) @ ab / (ab @ ab), 0, 1)
    return length(p - a - t[:, None] * ab), t


def chain(p, pts, radii, k=0.012):
    """A limb through points, its radius running along."""
    d = None
    for i in range(len(pts) - 1):
        e, t = segment(p, pts[i], pts[i + 1])
        u = t * t * (3 - 2 * t)
        f = e - (radii[i] + (radii[i + 1] - radii[i]) * u)
        d = f if d is None else smin(d, f, k)
    return d


def ellipsoid(p, c, r):
    q = (p - c) / r
    n = length(q)
    return n * (n - 1) / np.maximum(length(q / r), 1e-9)


def box(p, c, half, r=0.004):
    q = np.abs(p - c) - (half - r)
    return length(np.maximum(q, 0)) + np.minimum(q.max(1), 0) - r


def rot(p, axis, deg):
    """p turned about an axis through the origin (as the part would be by -deg)."""
    a = np.radians(deg)
    c, s = np.cos(a), np.sin(a)
    i, j = {'x': (1, 2), 'y': (2, 0), 'z': (0, 1)}[axis]
    q = p.copy()
    q[:, i] = c * p[:, i] + s * p[:, j]
    q[:, j] = -s * p[:, i] + c * p[:, j]
    return q


def profile(rows, n=90):
    """An upright form by its half-widths at some heights: rows (z, x, y, y offset), filled in smoothly."""
    r = np.array(rows, float)
    z = np.linspace(r[0, 0], r[-1, 0], n)
    return np.column_stack([z] + [PchipInterpolator(r[:, 0], r[:, i])(z) for i in range(1, r.shape[1])])


def upright(p, prof, square=2.2):
    """Distance to such a form; square 2 is round, more is boxier."""
    z, x, y, o = prof.T
    zz = p[:, 2]
    rx, ry, oy = np.interp(zz, z, x), np.interp(zz, z, y), np.interp(zz, z, o)
    q = ((np.abs(p[:, 0]) / rx) ** square + (np.abs(p[:, 1] - oy) / ry) ** square) ** (1 / square)
    r = np.hypot(p[:, 0], p[:, 1] - oy)
    d = r * (1 - 1 / np.maximum(q, 1e-6))
    return np.maximum(d, np.maximum(z[0] - zz, zz - z[-1]))


def folds(p, strokes):
    """Folds as strokes (points, width, height): a soft ridge with a hollow on each side, fading at its ends."""
    d = np.zeros(len(p))
    for pts, w, h in strokes:
        pts = np.array(pts, float)
        run = np.r_[0, np.cumsum(length(np.diff(pts, axis=0)))]
        e, at = np.full(len(p), 9.0), np.zeros(len(p))
        for i in range(len(pts) - 1):
            f, t = segment(p, pts[i], pts[i + 1])
            m = f < e
            e = np.where(m, f, e)
            at = np.where(m, (run[i] + t * (run[i + 1] - run[i])) / run[-1], at)
        d += h * np.sin(np.pi * np.clip(at, 0.02, 0.98)) ** 0.8 * (bump(e, w) - 0.42 * bump(e - 1.75 * w, 0.9 * w))
    return d


def mirrored(strokes, jitter=0.0, seed=1):
    """The strokes, and the same on the other side, not quite alike."""
    r = np.random.default_rng(seed)
    return strokes + [([q * MIRROR + r.normal(0, jitter, 3) for q in pts], w * r.uniform(0.85, 1.15), h * r.uniform(0.8, 1.2)) for pts, w, h in strokes]


def around(p, a, b):
    """Angle round the line a-b, and how far along it in metres."""
    u = (b - a) / length(b - a)
    x = np.cross(u, V(0, 1, 0))
    x /= length(x)
    y = np.cross(u, x)
    q = p - a
    return np.arctan2(q @ y, q @ x), q @ u


def gradient(f, v, e=6e-4):
    g = np.column_stack([f(v + e * (np.arange(3) == i)) - f(v - e * (np.arange(3) == i)) for i in range(3)])
    return unit(g)


def mesh(f, lo, hi, h):
    """The surface of f in a box, as triangles of about h: (vertices, triangles). Only worked out near the surface."""
    lo, hi = np.array(lo, float), np.array(hi, float)
    n = np.ceil((hi - lo) / h).astype(int) + 1
    ax = [lo[i] + h * np.arange(n[i]) for i in range(3)]
    c = 4
    coarse = np.stack(np.meshgrid(*[a[::c] for a in ax], indexing='ij'), -1)
    s = f(coarse.reshape(-1, 3)).reshape(coarse.shape[:3])
    vol = np.repeat(np.repeat(np.repeat(s, c, 0), c, 1), c, 2)[: n[0], : n[1], : n[2]].astype(np.float32)
    ix = np.nonzero(np.abs(vol) < h * c * 2.4)
    pt = np.column_stack([ax[i][ix[i]] for i in range(3)])
    vol[ix] = np.concatenate([f(pt[i:i + 400000]) for i in range(0, len(pt), 400000)])
    v, q, _, _ = marching_cubes(vol, 0.0, spacing=(h,) * 3, gradient_direction='descent')
    return (v + lo).astype(np.float32), q.astype(np.int32)
