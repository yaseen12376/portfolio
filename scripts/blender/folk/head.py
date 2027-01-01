"""
The heads: round, with full cheeks, a button nose and big eyes set low, the
way a child's are. That is most of what makes a face read as kind. The eyes,
the brows and the mouth are laid on the head by walking to its surface.
"""
import numpy as np
from scipy.interpolate import RegularGridInterpolator

from forms import V, MIRROR, both_sides, bump, chain, ellipsoid, length, segment, smax, smin, step, unit

C = V(0, 0, 1.19)               # the head's middle (people.py HEAD_C)
EYE = V(0.0730, 0, -0.0150)     # an eye, seen from the front
EYE_R = V(0.0390, 0.0215, 0.0490)


def skull(q):
    """The head without ears, nose or lids (q: from the head's middle)."""
    m = both_sides(q)
    d = ellipsoid(q, V(0, 0.004, 0.022), V(0.184, 0.178, 0.178))
    d = smin(d, ellipsoid(q, V(0, -0.016, -0.066), V(0.166, 0.146, 0.118)), 0.075)
    d = smin(d, ellipsoid(m, V(0.084, -0.086, -0.070), V(0.063, 0.060, 0.058)), 0.070)       # cheeks
    return smin(d, ellipsoid(q, V(0, -0.108, -0.140), V(0.050, 0.044, 0.036)), 0.075)        # a small chin


def on_skull(x, z, f=None):
    """Where the front of the head is at (x, z): y, for each."""
    f = f or skull
    x, z = np.broadcast_arrays(np.atleast_1d(np.asarray(x, float)), np.atleast_1d(np.asarray(z, float)))
    shape = x.shape
    x, z = x.ravel(), z.ravel()
    y = np.full(x.shape, -0.26)
    for _ in range(40):
        y = y + np.clip(f(np.column_stack([x, y, z])), -0.02, 0.02) * 0.9
    return y.reshape(shape)


def _eye_frame():
    """The eye's middle on the head and the way it looks: between straight ahead and the head's own normal there."""
    y = on_skull(EYE[0], EYE[2])[0]
    c = V(EYE[0], y, EYE[2])
    e = 1e-3
    n = unit(V(*[skull((c + e * (np.arange(3) == i))[None])[0] - skull((c - e * (np.arange(3) == i))[None])[0] for i in range(3)]))
    n = unit(0.62 * n + 0.38 * V(0, -1, 0))
    n = unit(n * V(1, 1, 0.35))
    side = unit(np.cross(V(0, 0, 1), n))       # toward the nose on the left eye is -side
    up = np.cross(n, side)
    return c, n, side, up


EC, EN, ES, EU = _eye_frame()
EYE_IN = 0.0095        # how deep the eye's middle sits under the skin


def eye_space(q):
    """Across, out and up from the left eye's middle."""
    m = both_sides(q) - (EC - EN * EYE_IN)
    return np.column_stack([m @ ES, m @ EN, m @ EU])


def eyeball(q):
    return ellipsoid(eye_space(q), V(0, 0, 0), EYE_R)


def face(q):
    """The head's skin, with lids, nose and ears."""
    m = both_sides(q)
    d = skull(q)
    e = eye_space(q)
    # The upper lid: a soft shelf over the top of the eye. Under the eye nothing: a fold there reads as tired.
    lid = ellipsoid(e, V(0, 0, 0), EYE_R + V(0.0042, 0.0034, 0.0042))
    top = smax(lid, -(e[:, 2] - 0.0400 + 8.5 * e[:, 0] ** 2), 0.005)
    d = smin(d, top, 0.007)
    d = smin(d, ellipsoid(m, V(0, on_nose - 0.0020, -0.0500), V(0.0190, 0.0165, 0.0150)), 0.011)     # a button
    w = m - V(0.178, 0.018, -0.034)        # ears
    a = 0.44
    w = np.column_stack([w[:, 0] * np.cos(a) + w[:, 1] * np.sin(a), -w[:, 0] * np.sin(a) + w[:, 1] * np.cos(a), w[:, 2]])
    ear = ellipsoid(w, V(0.004, 0, 0), V(0.0150, 0.0300, 0.0370))
    ear = smax(ear, -ellipsoid(w, V(0.0165, -0.005, 0.001), V(0.0100, 0.0180, 0.0240)), 0.008)
    return smin(d, ear, 0.010)


on_nose = on_skull(0, -0.050)[0]


def head(p):
    q = p - C
    return smin(face(q), chain(p, [V(0, 0.012, 0.925), V(0, 0.010, 1.045)], [0.053, 0.050]), 0.026)


def _laid(points, lift=0.0, f=face):
    pts = np.array(points, float)
    return np.column_stack([pts[:, 0], on_skull(pts[:, 0], pts[:, 1], f) - lift, pts[:, 1]])


def brows(kind='soft'):
    t = np.linspace(0, 1, 9)
    hi, arch, w = {'soft': (0.0600, 0.0085, 0.0068), 'full': (0.0610, 0.0070, 0.0080), 'fine': (0.0625, 0.0100, 0.0052)}[kind]
    x = 0.0450 + 0.0560 * t
    z = hi + arch * np.sin(np.pi * np.clip(t * 1.02 + 0.06, 0, 1)) - 0.0050 * t ** 2
    pts = _laid(np.column_stack([x, z]), 0.0008)
    r = w * (0.66 + 0.46 * np.sin(np.pi * np.clip(0.18 + 0.72 * t, 0, 1)) - 0.28 * t ** 3)
    return lambda p: chain(both_sides(p - C), list(pts), list(r), 0.004)


MOUTH_Z = -0.0950


def smile(half=0.0305, up=0.0125, r=0.0034):
    t = np.linspace(0, 1, 9)
    pts = _laid(np.column_stack([half * t, MOUTH_Z + up * t ** 2.1]), -0.0002)
    rr = r * (1 - 0.25 * t ** 2)
    corner = pts[-1]
    return lambda p: smin(chain(both_sides(p - C), list(pts), list(rr), 0.002), length(both_sides(p - C) - corner) - r * 0.95, 0.002)


def _grin_shape(x, z, half=0.0275, deep=0.0225):
    """An open smile seen from the front: under zero inside it."""
    top = MOUTH_Z + 0.0075 + 6.0 * x * x
    u = np.clip(np.abs(x) / half, 0, 1)
    low = MOUTH_Z + 0.0120 - deep * np.sqrt(np.maximum(1 - u ** 2.3, 0))
    return np.maximum(np.maximum(z - top, low - z), np.abs(x) - half)


def z_of(q):
    return q[:, 2]


def grin():
    """An open, laughing mouth: a hollow with lips round it, teeth along the top, a tongue."""
    gx, gz = np.linspace(-0.06, 0.06, 49), np.linspace(-0.14, -0.05, 41)
    front = RegularGridInterpolator((gx, gz), on_skull(*np.meshgrid(gx, gz, indexing='ij'), face))

    def depth(q):
        return q[:, 1] - front(np.column_stack([np.clip(q[:, 0], -0.06, 0.06), np.clip(q[:, 2], -0.14, -0.05)]))

    def cut(p):       # taken out of the head
        q = p - C
        return np.maximum(_grin_shape(q[:, 0], q[:, 2]), depth(q) - 0.0105)
    def teeth(p):
        q = p - C
        x = q[:, 0]
        top = MOUTH_Z + 0.0075 + 6.0 * x * x
        d = np.maximum(np.maximum(z_of(q) - top - 0.002, top - 0.0062 - z_of(q)), np.abs(x) - 0.0215)
        return np.maximum(d, np.abs(depth(q) - 0.0062) - 0.0022)

    def tongue(p):
        q = p - C
        y = on_skull(0, MOUTH_Z - 0.006, face)[0]
        return np.maximum(ellipsoid(q, V(0, y + 0.0110, MOUTH_Z - 0.0110), V(0.0150, 0.0070, 0.0090)), _grin_shape(q[:, 0], q[:, 2]) - 0.001)
    return cut, depth, teeth, tongue


def eye_mesh(seg=30):
    """One eye as rings on its ellipsoid, so each colour's edge is a clean circle:
    (vertices from the head's middle, triangles, a region and a brightness per triangle)."""
    look = V(-0.0022, 0.0006)          # both look a little inward
    rings = [(0.0, 'lens'), (0.0085, 'lens'), (0.0145, 'lens'), (0.0215, 'eyes'), (0.0284, 'eyes'), (0.0308, 'lens'), (0.0350, 'white'), (0.0378, 'white'), (0.0389, 'white')]
    tall = EYE_R[2] / EYE_R[0]
    v, q, reg, lum = [], [], [], []
    for i, (r, _) in enumerate(rings):
        n = 1 if r == 0 else seg
        k = step(0.0308, 0.0385, r)
        for j in range(n):
            a = 2 * np.pi * j / seg
            x, z = r * np.cos(a) + look[0] * (1 - k), r * np.sin(a) * (1 + (tall - 1) * (0.55 + 0.45 * k)) + look[1] * (1 - k)
            s = max(0.0, 1 - (x / EYE_R[0]) ** 2 - (z / EYE_R[2]) ** 2)
            v.append(V(x, EYE_R[1] * np.sqrt(s), z))
        if i == 0:
            continue
        b = len(v) - seg
        for j in range(seg):
            j2 = (j + 1) % seg
            new = [(0, b + j, b + j2)] if i == 1 else [(b - seg + j, b + j, b + j2), (b - seg + j, b + j2, b - seg + j2)]
            q += new
            up = np.sin(2 * np.pi * (j + 0.5) / seg)
            reg += [rings[i][1]] * len(new)
            lum += [1.0 if rings[i][1] != 'eyes' else 1.10 - 0.55 * up] * len(new)
    v = np.array(v)
    v[:, 1] += 0.0002
    w = (EC - EN * EYE_IN) + v[:, :1] * ES + v[:, 1:2] * EN + v[:, 2:] * EU
    return w, np.array(q), reg, lum


def glints():
    """The two lights in an eye, as small discs just off it: (middle, radius x, radius z)."""
    return [(V(-0.0095, 0.0170), 0.0092, 0.0108), (V(0.0105, -0.0175), 0.0048, 0.0055)]


def _lash_line():
    """Along the top of the eye, on the edge of the lid."""
    t = np.linspace(0, 1, 13)
    x = -0.0300 + 0.0655 * t
    z = 0.0388 - 8.5 * x ** 2
    o = EYE_R + V(0.0042, 0.0034, 0.0042)
    y = o[1] * np.sqrt(np.maximum(0, 1 - (x / o[0]) ** 2 - (z / o[2]) ** 2)) - 0.0004
    return np.column_stack([x, y, z]), 0.0011 + 0.0017 * np.sin(np.pi * np.clip(0.06 + 0.72 * t, 0, 1)) + 0.0004 * t


def lash(p):
    """A dark line along the top of the eye, thicker outward."""
    pts, r = _lash_line()
    return chain(eye_space(p - C), list(pts), list(r), 0.0015)


def flicks(p):
    """Two longer lashes at its outer end."""
    pts, _ = _lash_line()
    e, d = eye_space(p - C), None
    for k, out, L in ((12, 0.0125, 0.0080), (10, 0.0090, 0.0105)):
        tip = pts[k] + V(out, -0.0010, L)
        g = chain(e, [pts[k], 0.5 * (pts[k] + tip) + V(0.0012, 0, -0.0012), tip], [0.0021, 0.0017, 0.0006], 0.0015)
        d = g if d is None else smin(d, g, 0.0015)
    return d


def blush(q):
    """How pink the skin is at a point of the head, 0..1."""
    m = both_sides(q)
    cheeks = bump(length((m - V(0.1080, -0.126, -0.0760)) * V(1, 0.8, 1.2)), 0.0340)
    nose = 0.38 * bump(length(m - V(0, on_nose - 0.016, -0.048)), 0.0150)
    ears = 0.45 * bump(length(m - V(0.196, 0.014, -0.034)), 0.0230)
    return np.clip(0.85 * cheeks + nose + ears, 0, 1)
