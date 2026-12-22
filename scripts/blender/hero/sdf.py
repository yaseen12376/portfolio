"""
Signed-distance sculpting, in numpy.

The hero figure is not modelled by hand: every part of it (head, hair, hands,
clothes) is a signed distance function built from a few dozen primitives joined
with smooth unions (Inigo Quilez's polynomial smin), then turned into a mesh by
surface nets. Smooth unions are what give the forms their sculpted, organic
blend; a plain min() leaves a crease wherever two shapes meet.

Meshing is done in three steps, and the last two are what make a modest
polygon count shade like a sculpt:

  1. surface nets on a regular grid gives the topology (one quad per grid edge
     that crosses the surface);
  2. every vertex is pulled onto the true surface with Newton steps on the
     analytic function, so nothing is lost to the grid;
  3. normals come from the analytic gradient rather than from the faces, so
     shading is smooth without a subdivision modifier.

Convention: negative inside. Points are (N, 3) float32 arrays. Nothing in here
imports bpy, so it runs (and can be tested) outside Blender.
"""

from __future__ import annotations

import math

import numpy as np

F = np.float32


def V(*a):
    return np.asarray(a if len(a) > 1 else a[0], F)


def length(v):
    return np.sqrt(np.einsum('ij,ij->i', v, v))


def normalize(v):
    v = np.asarray(v, F)
    return v / np.linalg.norm(v)


# ------------------------------------------------------------- rotations
def rot_x(deg):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]], F)


def rot_y(deg):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]], F)


def rot_z(deg):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]], F)


def local(p, c, rot=None):
    """p relative to c, expressed in the frame `rot` (columns = local axes)."""
    q = p - V(c)
    return q @ rot if rot is not None else q


# ------------------------------------------------------------ primitives
def sphere(p, c, r):
    return length(p - V(c)) - F(r)


def ellipsoid(p, c, r, rot=None):
    """IQ's bound for an ellipsoid: exact on the surface, good enough off it."""
    q = local(p, c, rot)
    r = V(r)
    k0 = length(q / r)
    k1 = length(q / (r * r))
    return k0 * (k0 - 1.0) / np.maximum(k1, 1e-9)


def capsule(p, a, b, r):
    a, b = V(a), V(b)
    pa, ba = p - a, b - a
    h = np.clip((pa @ ba) / F(ba @ ba), 0.0, 1.0)
    return length(pa - h[:, None] * ba) - F(r)


def round_cone(p, a, b, r1, r2):
    """A capsule whose radius goes from r1 at a to r2 at b (IQ)."""
    a, b = V(a), V(b)
    ba = b - a
    l2 = F(ba @ ba)
    rr = F(r1 - r2)
    a2 = l2 - rr * rr
    il2 = 1.0 / l2
    pa = p - a
    y = pa @ ba
    z = y - l2
    xv = pa * l2 - y[:, None] * ba
    x2 = np.einsum('ij,ij->i', xv, xv)
    y2 = y * y * l2
    z2 = z * z * l2
    k = np.sign(rr) * rr * rr * x2
    out = (np.sqrt(x2 * a2 * il2) + y * rr) * il2 - r1
    m1 = np.sign(z) * a2 * z2 > k
    m2 = np.sign(y) * a2 * y2 < k
    out = np.where(m1, np.sqrt(x2 + z2) * il2 - r2, out)
    out = np.where(m2 & ~m1, np.sqrt(x2 + y2) * il2 - r1, out)
    return out.astype(F)


def box(p, c, b, r=0.0, rot=None):
    q = np.abs(local(p, c, rot)) - (V(b) - F(r))
    outside = length(np.maximum(q, 0.0))
    inside = np.minimum(np.max(q, axis=1), 0.0)
    return outside + inside - F(r)


def cylinder(p, c, r, h, rot=None, round_=0.0):
    """Capped cylinder along local z, radius r, half-height h, rounded edges."""
    q = local(p, c, rot)
    d = np.stack([np.sqrt(q[:, 0] ** 2 + q[:, 1] ** 2) - (r - round_), np.abs(q[:, 2]) - (h - round_)], 1)
    return np.minimum(np.maximum(d[:, 0], d[:, 1]), 0.0) + np.sqrt(np.sum(np.maximum(d, 0.0) ** 2, 1)) - round_


def torus(p, c, R, r, rot=None):
    q = local(p, c, rot)
    xy = np.sqrt(q[:, 0] ** 2 + q[:, 1] ** 2) - R
    return np.sqrt(xy * xy + q[:, 2] ** 2) - r


def plane(p, n, d):
    """Half-space n.p < d is inside."""
    return p @ normalize(n) - F(d)


# --------------------------------------------------------------- curves
def bezier(pts, n=16):
    """Sample a cubic (4 points) or quadratic (3 points) Bezier."""
    P = np.asarray(pts, F)
    t = np.linspace(0, 1, n, dtype=F)[:, None]
    if len(P) == 3:
        return (1 - t) ** 2 * P[0] + 2 * (1 - t) * t * P[1] + t * t * P[2]
    return (1 - t) ** 3 * P[0] + 3 * (1 - t) ** 2 * t * P[1] + 3 * (1 - t) * t * t * P[2] + t ** 3 * P[3]


def spline(ctrl, n=24):
    """n points on a Catmull-Rom spline through the control points (3D)."""
    c = np.asarray(ctrl, F)
    k = len(c) - 1
    t = np.linspace(0, 1, n, dtype=F)
    seg = np.minimum((t * k).astype(int), k - 1)
    u = (t * k - seg)[:, None]
    P = np.concatenate([c[:1] * 2 - c[1:2], c, c[-1:] * 2 - c[-2:-1]], 0)
    p0, p1, p2, p3 = P[seg], P[seg + 1], P[seg + 2], P[seg + 3]
    return (0.5 * ((2 * p1) + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u
                   + (-p0 + 3 * p1 - 3 * p2 + p3) * u ** 3)).astype(F)


def rmf(path, u0):
    """Up vectors along a path that turn with it but never twist about it
    (rotation-minimising frame, double reflection): a ribbon that rolls into
    a curl keeps lying flat in the curl."""
    x = np.asarray(path, F)
    n = len(x)
    T = np.gradient(x, axis=0)
    T = T / np.maximum(length(T), 1e-9)[:, None]
    U = np.zeros_like(x)
    u = np.asarray(u0, F) - (np.asarray(u0, F) @ T[0]) * T[0]
    U[0] = u / max(float(np.linalg.norm(u)), 1e-9)
    for i in range(n - 1):
        v1 = x[i + 1] - x[i]
        c1 = float(v1 @ v1) or 1e-12
        rL = U[i] - (2.0 / c1) * float(v1 @ U[i]) * v1
        tL = T[i] - (2.0 / c1) * float(v1 @ T[i]) * v1
        v2 = T[i + 1] - tL
        c2 = float(v2 @ v2)
        U[i + 1] = rL - (2.0 / c2) * float(v2 @ rL) * v2 if c2 > 1e-12 else rL
    return U


def tube(p, pts, radii, k=0.0):
    """A tapered tube along a polyline (union of round cones). With k > 0 each
    cone is blended into the next (smin): every joint of a bent polyline is a
    small crease on the inside of the bend, which a matcap shows as a line
    across the tube, so a tight turn would read as a stack of terraces."""
    pts = np.asarray(pts, F)
    radii = np.broadcast_to(np.asarray(radii, F), (len(pts),))
    d = None
    for i in range(len(pts) - 1):
        di = round_cone(p, pts[i], pts[i + 1], radii[i], radii[i + 1])
        d = di if d is None else smin(d, di, k)
    return d


LOCK_MARGIN = 0.05   # > every blend radius used with locks (hair smin 0.03)


def lock(p, pts, ups, w, th, grooves=0, gdepth=0.0, k=0.006, info=None):
    """A sculpted hair lock: a flattened tube along a polyline, half-width w
    across the lock and half-thickness th along `ups` (the side the lock lies
    on faces up), with `grooves` strand clumps running its length.

    Each point is measured against its nearest centreline segment, in a
    frame (tangent, up, across) interpolated from per-vertex values, so the
    section turns smoothly along the whole lock; only the two real ends get
    caps. (A union of per-segment sections, each with its own caps, left a
    scallop at every joint where neighbouring segments met at a slight angle:
    the locks and brows of m27 looked like caterpillars.) k is unused, kept
    for callers.

    The section is an ellipsoid-style bound (iq): exact enough to mesh, and
    its gradient points the right way. Grooves are a ripple in the section's
    angle (an integer count, so it closes round the ring); their depth
    scales with the section so they fade with the taper.

    Points outside the lock's padded bounding box (and, per segment, outside
    that segment's box) get the distance to the box plus LOCK_MARGIN: still a
    lower bound, and never small enough to enter a smooth blend.

    info, if a dict, receives per-point 'c' (nearest centreline point), 'T'
    (tangent there), 'd' (the lock's distance) and 'idx' (which points)."""
    pts = np.asarray(pts, F)
    n = len(pts)
    ups = np.broadcast_to(np.asarray(ups, F), (n, 3))
    w = np.broadcast_to(np.asarray(w, F), (n,))
    th = np.broadcast_to(np.asarray(th, F), (n,))
    M = F(LOCK_MARGIN)
    pad = float(max(w.max(), th.max())) + float(M)
    lo, hi = pts.min(0) - pad, pts.max(0) + pad
    q = np.maximum(np.maximum(lo - p, p - hi), 0.0)
    out = length(q) + M
    inside = np.all((p >= lo) & (p <= hi), axis=1)
    idx = np.nonzero(inside)[0]
    if len(idx) == 0:
        return out
    pp = p[idx]
    m = len(pp)
    # Vertex tangents (central differences) for a continuous frame.
    Tv = np.gradient(pts, axis=0)
    Tv = Tv / np.maximum(length(Tv), 1e-9)[:, None]
    # Nearest segment by centreline distance (with per-segment culling).
    big = F(1e3)
    best = np.full(m, big, F)
    seg = np.zeros(m, np.int32)
    tt = np.zeros(m, F)
    for i in range(n - 1):
        a, b = pts[i], pts[i + 1]
        padi = float(max(w[i], w[i + 1], th[i], th[i + 1])) + float(M)
        slo, shi = np.minimum(a, b) - padi, np.maximum(a, b) + padi
        sel = np.nonzero(np.all((pp >= slo) & (pp <= shi), axis=1))[0]
        if len(sel) == 0:
            continue
        ab = b - a
        l2 = float(ab @ ab) or 1e-12
        t = np.clip(((pp[sel] - a) @ ab) / F(l2), 0.0, 1.0).astype(F)
        dc = length(pp[sel] - (a + t[:, None] * ab))
        better = dc < best[sel]
        j = sel[better]
        best[j] = dc[better]
        seg[j] = i
        tt[j] = t[better]
    hit = best < big
    res = np.full(m, big, F)
    if hit.any():
        h = np.nonzero(hit)[0]
        i, t = seg[h], tt[h][:, None]
        a, b = pts[i], pts[i + 1]
        c = a + t * (b - a)
        r = pp[h] - c
        T = Tv[i] + t * (Tv[i + 1] - Tv[i])
        T = T / np.maximum(length(T), 1e-9)[:, None]
        U = ups[i] + t * (ups[i + 1] - ups[i])
        U = U - (U * T).sum(1)[:, None] * T
        U = U / np.maximum(length(U), 1e-9)[:, None]
        B = np.cross(T, U)
        x, y = (r * B).sum(1), (r * U).sum(1)
        # Along the lock only past the two real ends: the caps.
        z = (r * T).sum(1)
        z = np.where(((i == 0) & (z < 0)) | ((i == n - 2) & (z > 0)), z, F(0.0))
        tf = t[:, 0]
        ww = w[i] + tf * (w[i + 1] - w[i])
        hh = th[i] + tf * (th[i + 1] - th[i])
        e0 = np.sqrt((x / ww) ** 2 + (y / hh) ** 2 + (z / hh) ** 2)
        e1 = np.sqrt((x / (ww * ww)) ** 2 + (y / (hh * hh)) ** 2 + (z / (hh * hh)) ** 2)
        di = (e0 * (e0 - 1.0) / np.maximum(e1, 1e-9)).astype(F)
        if grooves:
            ang = np.arctan2(y / hh, x / ww)
            di = di + F(gdepth) * np.minimum(ww, hh) * (F(0.5) - F(0.5) * np.cos(F(grooves) * ang))
        res[h] = di
        if info is not None:
            bc = np.zeros((m, 3), F)
            bT = np.zeros((m, 3), F)
            bc[h], bT[h] = c, T
    # Points in the lock's box but in no segment's box: the box bound.
    miss = ~hit
    if miss.any():
        res[miss] = length(np.maximum(np.maximum(lo - pp[miss], pp[miss] - hi), 0.0)) + M
    out[idx] = res
    if info is not None:
        if not hit.any():
            bc = np.zeros((m, 3), F)
            bT = np.zeros((m, 3), F)
        info.update(idx=idx, c=bc, T=bT, d=res)
    return out


def taper(n, r0, r1, power=1.0, r_end=None):
    """Radii for n samples, easing from r0 to r1 (and optionally to r_end)."""
    t = np.linspace(0, 1, n, dtype=F) ** power
    r = r0 + (r1 - r0) * t
    if r_end is not None:
        r[-1] = r_end
    return r


# ------------------------------------------------------------ operators
def smin(a, b, k):
    """Polynomial smooth union. k is the blend width in scene units."""
    if k <= 0:
        return np.minimum(a, b)
    h = np.maximum(k - np.abs(a - b), 0.0) / k
    return np.minimum(a, b) - h * h * k * 0.25


def smax(a, b, k):
    return -smin(-a, -b, k)


def ssub(a, b, k):
    """a with b carved out, blended over k."""
    return smax(a, -b, k)


def mirror_x(p):
    q = p.copy()
    q[:, 0] = np.abs(q[:, 0])
    return q


def shell(d, t):
    return np.abs(d) - F(t)


# -------------------------------------------------------------- meshing
def _grid_eval(fn, lo, n, h, chunk=1 << 21):
    """Evaluate fn on an (nx, ny, nz) lattice starting at lo, spacing h."""
    nx, ny, nz = n
    out = np.empty((nx, ny, nz), F)
    xs = lo[0] + h * np.arange(nx, dtype=F)
    ys = lo[1] + h * np.arange(ny, dtype=F)
    zs = lo[2] + h * np.arange(nz, dtype=F)
    per = max(1, chunk // (ny * nz))
    for i0 in range(0, nx, per):
        i1 = min(nx, i0 + per)
        X, Y, Z = np.meshgrid(xs[i0:i1], ys, zs, indexing='ij')
        pts = np.stack([X.ravel(), Y.ravel(), Z.ravel()], 1)
        out[i0:i1] = fn(pts).reshape(i1 - i0, ny, nz)
    return out


def _grid_eval_banded(fn, lo, n, h, coarse=4):
    """Evaluate only where the surface can be: a coarse pass marks the blocks
    within reach of the zero set, then only those are evaluated finely. Values
    elsewhere are left at +/-big with the coarse sign, which surface nets never
    looks at (no sign change)."""
    n = np.asarray(n)
    nc = (n + coarse - 1) // coarse + 1
    hc = h * coarse
    fc = _grid_eval(fn, lo, tuple(nc), hc)
    # A block can hold surface if any of its corners is within the block's
    # diagonal of it (the functions here are distance bounds, so that is safe
    # up to their slack; 1.5x covers the ellipsoid and smooth-min error).
    reach = hc * math.sqrt(3) * 1.5
    near = np.abs(fc) < reach
    blk = near[:-1, :-1, :-1] | near[1:, :-1, :-1] | near[:-1, 1:, :-1] | near[:-1, :-1, 1:] \
        | near[1:, 1:, :-1] | near[1:, :-1, 1:] | near[:-1, 1:, 1:] | near[1:, 1:, 1:]
    # Sign everywhere from the coarse grid (nearest coarse sample).
    ii = np.minimum(np.round(np.arange(n[0]) / coarse).astype(int), nc[0] - 1)
    jj = np.minimum(np.round(np.arange(n[1]) / coarse).astype(int), nc[1] - 1)
    kk = np.minimum(np.round(np.arange(n[2]) / coarse).astype(int), nc[2] - 1)
    out = np.where(fc[np.ix_(ii, jj, kk)] < 0, F(-1e3), F(1e3)).astype(F)
    bi, bj, bk = np.nonzero(blk)
    if len(bi) == 0:
        return out
    # Fine points of the marked blocks (each block covers coarse+1 samples so
    # neighbouring blocks share their faces).
    o = np.arange(coarse + 1)
    I = (bi[:, None] * coarse + o[None, :])
    J = (bj[:, None] * coarse + o[None, :])
    K = (bk[:, None] * coarse + o[None, :])
    I = np.broadcast_to(I[:, :, None, None], (len(bi), coarse + 1, coarse + 1, coarse + 1))
    J = np.broadcast_to(J[:, None, :, None], I.shape)
    K = np.broadcast_to(K[:, None, None, :], I.shape)
    I, J, K = I.ravel(), J.ravel(), K.ravel()
    ok = (I < n[0]) & (J < n[1]) & (K < n[2])
    I, J, K = I[ok], J[ok], K[ok]
    lin = np.unique(np.ravel_multi_index((I, J, K), tuple(n)))
    I, J, K = np.unravel_index(lin, tuple(n))
    pts = (np.stack([I, J, K], 1).astype(F) * F(h) + V(lo)).astype(F)
    vals = np.empty(len(pts), F)
    step = 1 << 21
    for s in range(0, len(pts), step):
        vals[s:s + step] = fn(pts[s:s + step])
    out[I, J, K] = vals
    return out


# Corner offsets of a cell and its 12 edges (pairs of corner indices).
_CORNERS = np.array([[0, 0, 0], [1, 0, 0], [0, 1, 0], [1, 1, 0], [0, 0, 1], [1, 0, 1], [0, 1, 1], [1, 1, 1]])
_EDGES = [(0, 1), (2, 3), (4, 5), (6, 7), (0, 2), (1, 3), (4, 6), (5, 7), (0, 4), (1, 5), (2, 6), (3, 7)]


def surface_nets(f, lo, h):
    """Quads on the zero set of a sampled field f (negative inside)."""
    nx, ny, nz = f.shape
    s = f < 0
    corner = [s[c[0]:nx - 1 + c[0], c[1]:ny - 1 + c[1], c[2]:nz - 1 + c[2]] for c in _CORNERS]
    cnt = np.zeros((nx - 1, ny - 1, nz - 1), np.uint8)
    for c in corner:
        cnt += c
    active = (cnt > 0) & (cnt < 8)
    I, J, K = np.nonzero(active)
    nv = len(I)
    vid = np.full((nx - 1, ny - 1, nz - 1), -1, np.int64)
    vid[I, J, K] = np.arange(nv)

    # Vertex = mean of the edge crossings in its cell.
    acc = np.zeros((nv, 3), F)
    num = np.zeros(nv, F)
    fv = [f[I + c[0], J + c[1], K + c[2]] for c in _CORNERS]
    for a, b in _EDGES:
        fa, fb = fv[a], fv[b]
        m = (fa < 0) != (fb < 0)
        t = np.where(m, fa / np.where(m, fa - fb, 1.0), 0.0).astype(F)
        pa, pb = _CORNERS[a].astype(F), _CORNERS[b].astype(F)
        acc += m[:, None] * (pa[None, :] + t[:, None] * (pb - pa)[None, :])
        num += m
    off = acc / np.maximum(num, 1)[:, None]
    verts = (np.stack([I, J, K], 1).astype(F) + off) * F(h) + V(lo)

    quads = []
    # x-directed grid edges (i,j,k)-(i+1,j,k): the four cells around it.
    e = s[:-1, 1:-1, 1:-1] != s[1:, 1:-1, 1:-1]
    i, j, k = np.nonzero(e)
    j += 1
    k += 1
    inside_first = s[i, j, k]
    q = np.stack([vid[i, j - 1, k - 1], vid[i, j, k - 1], vid[i, j, k], vid[i, j - 1, k]], 1)
    quads.append(np.where(inside_first[:, None], q, q[:, ::-1]))
    # y-directed
    e = s[1:-1, :-1, 1:-1] != s[1:-1, 1:, 1:-1]
    i, j, k = np.nonzero(e)
    i += 1
    k += 1
    inside_first = s[i, j, k]
    q = np.stack([vid[i - 1, j, k - 1], vid[i - 1, j, k], vid[i, j, k], vid[i, j, k - 1]], 1)
    quads.append(np.where(inside_first[:, None], q, q[:, ::-1]))
    # z-directed
    e = s[1:-1, 1:-1, :-1] != s[1:-1, 1:-1, 1:]
    i, j, k = np.nonzero(e)
    i += 1
    j += 1
    inside_first = s[i, j, k]
    q = np.stack([vid[i - 1, j - 1, k], vid[i, j - 1, k], vid[i, j, k], vid[i - 1, j, k]], 1)
    quads.append(np.where(inside_first[:, None], q, q[:, ::-1]))
    quads = np.concatenate(quads, 0)
    quads = quads[(quads >= 0).all(1)]
    return verts, quads


def gradient(fn, p, eps):
    """Central differences of fn at p (N,3)."""
    g = np.empty_like(p)
    for a in range(3):
        d = np.zeros(3, F)
        d[a] = eps
        g[:, a] = (fn(p + d) - fn(p - d)) / (2 * eps)
    return g


def project(fn, v, eps, iters=3):
    """Newton steps onto the zero set; returns positions and unit normals."""
    for _ in range(iters):
        d = fn(v)
        g = gradient(fn, v, eps)
        gg = np.maximum(np.einsum('ij,ij->i', g, g), 1e-12)
        step = (d / gg)[:, None] * g
        # Never move further than a voxel: a vertex near two sheets must not
        # jump across to the other one.
        sl = length(step)
        lim = np.minimum(1.0, (eps * 2.0) / np.maximum(sl, 1e-12))
        v = v - step * lim[:, None]
    g = gradient(fn, v, eps)
    n = g / np.maximum(length(g), 1e-12)[:, None]
    return v.astype(F), n.astype(F)


def mesh(fn, lo, hi, h, iters=3, banded=True):
    """Mesh the zero set of fn inside the box [lo, hi] at voxel size h."""
    lo = V(lo) - F(2 * h)
    hi = V(hi) + F(2 * h)
    n = tuple(int(math.ceil(x)) + 1 for x in (hi - lo) / h)
    f = _grid_eval_banded(fn, lo, n, h) if banded else _grid_eval(fn, lo, n, h)
    bad = int(np.isnan(f).sum())
    if bad:
        raise ValueError(f'SDF returned NaN at {bad} grid points')
    verts, quads = surface_nets(f, lo, h)
    verts, normals = project(fn, verts, F(h * 0.5), iters)
    return verts, quads, normals
