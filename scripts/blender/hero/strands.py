"""
Strand hair for the hero, grown over the sculpted hair.

This is the method the Blender hair tutorials teach and Blender's own
procedural hair node assets implement (Interpolate, Clump, Frizz, Set Radius),
written in numpy so the figure stays built from code:

  guides    a few thousand curves rooted all over the sculpted hair surface,
            each walked along the comb field (the sculpt's per-vertex 'strand'
            direction, i.e. along the locks) and kept on the surface;
  children  a couple of dozen strands per guide, spread round it at the root
            and pulled in toward the tip (clumping), with a little frizz that
            grows toward the tip and a spread of lengths;
  radius    tapering to a fine tip, eased in at the root so strands that start
            mid-surface don't show a blunt end.

The sculpt keeps the shape (pompadour, waves, ringlet) and renders underneath
as the dark mass, the way a groom sits over a scalp; the strands give it real
strand highlights, breakup and edges.

Everything here is plain numpy. The build passes in `nearest(points) -> vertex
indices` (a KD-tree over the mesh), so this module doesn't need bpy.
"""

from __future__ import annotations

import numpy as np

F = np.float32


def unit(v):
    return (v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)).astype(F)


def sample_surface(V, Q, n, rng, weight=None):
    """n random points on the quad mesh, spread by area (times a per-vertex
    weight, if given)."""
    tris = np.concatenate([Q[:, [0, 1, 2]], Q[:, [0, 2, 3]]])
    a, b, c = V[tris[:, 0]], V[tris[:, 1]], V[tris[:, 2]]
    area = 0.5 * np.linalg.norm(np.cross(b - a, c - a), axis=1)
    if weight is not None:
        area = area * weight[tris].mean(1)
    i = rng.choice(len(tris), n, p=area / area.sum())
    r1, r2 = rng.random(n).astype(F), rng.random(n).astype(F)
    s = np.sqrt(r1)
    return (a[i] * (1 - s)[:, None] + b[i] * (s * (1 - r2))[:, None] + c[i] * (s * r2)[:, None]).astype(F)


def grow(roots, length, steps, field, nearest, V, N, lift, bend=0.5):
    """Walk each root `steps` steps along the comb field, over the surface.

    field(idx, p) gives the comb direction at mesh vertices idx (nearest to
    points p). Each step is squared off against the surface normal, blended
    with the last step (bend) so the strand doesn't kink, and the new point is
    put back onto the surface's tangent plane at `lift` above it.

    A strand that runs out of field (at a lock's end cap the comb direction
    stands straight out of the surface) or would turn back on itself stops
    following the surface: it goes on straight, and `live` (the fraction of
    it that is good) lets the radius end it there.

    Returns points (G, steps+1, 3), surface normals under them, live (G,)."""
    G = len(roots)
    P = np.zeros((G, steps + 1, 3), F)
    NN = np.zeros_like(P)
    idx = nearest(roots)
    p = (roots + N[idx] * lift[:, None]).astype(F)
    P[:, 0], NN[:, 0] = p, N[idx]
    h = (np.asarray(length, F) / steps)[:, None]
    live = np.full(G, steps, np.int32)
    alive = np.ones(G, bool)
    prev = None
    for k in range(steps):
        idx = nearest(p)
        nn = N[idx]
        t = field(idx, p)
        t = t - (t * nn).sum(1)[:, None] * nn
        tl = np.linalg.norm(t, axis=1)
        t = unit(t)
        bad = tl < 0.3
        if prev is not None:
            t = unit(t * (1 - bend) + prev * bend)
            bad |= (t * prev).sum(1) < 0.3
            t[~alive | bad] = prev[~alive | bad]
        newly = bad & alive
        live[newly] = k
        alive &= ~bad
        q = p + t * h
        j = nearest(q)
        nj = N[j]
        # Onto the tangent plane at the nearest vertex, lift above it; the
        # move is capped so a vertex on another lock can't yank the strand.
        dz = ((q - V[j]) * nj).sum(1) - lift
        dz = np.clip(dz, -h[:, 0], h[:, 0])
        q = np.where(alive[:, None], q - dz[:, None] * nj, q).astype(F)
        prev = unit(q - p)
        P[:, k + 1], NN[:, k + 1] = q, nj
        p = q
    return P, NN, (live / steps).astype(F)


def children(P, NN, live, per, rng, radius, clump=0.8, shape=1.5, below=0.0, above=0.006,
             flat=0.35, frizz=0.003, len_var=0.3):
    """`per` strands round each guide (see the module notes).

    radius   the clump's radius at the root (across the surface);
    flat     its depth (off the surface) as a fraction of that;
    below/above  extra height range of the children over the guide, so they
             layer over and under it;
    clump    how far they are pulled in to the guide at the tip (0 none, 1 all
             the way), with `shape` the power of the pull along the length.

    Returns points (C, S, 3), the guide each came from, and t (C, S): the
    fraction of the way along the strand (for the radius)."""
    G, S, _ = P.shape
    T = unit(np.gradient(P, axis=1))
    B = unit(np.cross(NN, T))
    gi = np.repeat(np.arange(G), per)
    C = len(gi)
    # Each child is a fraction of its guide's good length.
    frac = np.maximum(live[gi] * (1 - len_var * rng.random(C)), 0.05).astype(F)
    t = np.linspace(0, 1, S, dtype=F)[None, :]
    u = t * frac[:, None] * (S - 1)
    lo = np.minimum(np.floor(u).astype(np.int64), S - 2)
    f = (u - lo).astype(F)[..., None]
    g2 = gi[:, None]

    def at(A):
        return A[g2, lo] * (1 - f) + A[g2, lo + 1] * f

    base, side, up = at(P), unit(at(B)), unit(at(NN))
    ang = rng.random(C).astype(F) * F(2 * np.pi)
    rad = F(radius) * np.sqrt(rng.random(C)).astype(F)
    a_s = rad * np.cos(ang)
    a_n = rad * np.sin(ang) * F(flat) + rng.uniform(-below, above, C).astype(F)
    pull = 1 - F(clump) * t ** F(shape)
    ph = rng.random((2, C)).astype(F) * F(2 * np.pi)
    fq = rng.uniform(1.0, 2.2, (2, C)).astype(F)
    fr = F(frizz) * t ** F(1.5)
    off_s = a_s[:, None] * pull + fr * np.sin(F(2 * np.pi) * fq[0][:, None] * t + ph[0][:, None])
    off_n = a_n[:, None] * pull + F(0.5) * fr * np.sin(F(2 * np.pi) * fq[1][:, None] * t + ph[1][:, None])
    pts = base + side * off_s[..., None] + up * off_n[..., None]
    return pts.astype(F), gi, np.repeat(t, C, 0)


def fill_lock(path, ups, w, th, grooves, rng, density=3500, pts=48, shell=(0.97, 1.08),
              lobe_pull=0.6, trim=(0.0, 0.1, 0.8, 1.0), frizz=0.0012):
    """Strands laid over one sculpted lock, the way a stylized groom covers
    a lock: the whole length of it, on its surface (the sculpt is the dark
    core underneath), gathered into its groove lobes and drawn in toward the
    tip, so the lock reads as one chunky clump with aligned strands and one
    coherent highlight band instead of fur.

    The section is S.lock's: half-width w across (B = T x up), half-
    thickness th along up; the lobes between its grooves sit at angles
    2 pi k / grooves round the section. `density` is strands per unit of
    the section's mean perimeter. Each strand covers its own stretch of
    the lock (trim: start in [trim0, trim1], end in [trim2, trim3]).

    Returns points (n, pts, 3) and t (n, pts), 0 to 1 along each strand."""
    path, ups = np.asarray(path, F), np.asarray(ups, F)
    seg = np.linalg.norm(np.diff(path, axis=0), axis=1)
    s = np.concatenate([[0.0], np.cumsum(seg)]) / max(seg.sum(), 1e-9)
    m = len(path)
    T = unit(np.gradient(path, axis=0))
    U = unit(ups - (ups * T).sum(1)[:, None] * T)
    B = unit(np.cross(T, U))
    perim = float(np.mean(np.pi * (w + th) * 1.1))
    n = max(int(density * perim), 8)
    g = max(int(grooves), 1)
    a0 = 2 * np.pi * rng.integers(0, g, n) / g
    jit = rng.uniform(-1, 1, n) * (np.pi / g) * 0.95
    rho = rng.uniform(*shell, n).astype(F)
    t0 = rng.uniform(trim[0], trim[1], n)
    t1 = rng.uniform(trim[2], trim[3], n)
    v = np.linspace(0, 1, pts)[None, :]
    tt = t0[:, None] + (t1 - t0)[:, None] * v                 # where along the lock (0-1 of its length)
    # Lock-length fraction -> fractional vertex index of the path.
    fi = np.interp(tt, s, np.arange(m, dtype=np.float64))
    lo = np.minimum(np.floor(fi).astype(np.int64), m - 2)
    f = (fi - lo)[..., None].astype(F)

    def at(A):
        return A[lo] * (1 - f) + A[lo + 1] * f

    Pc, Bc, Uc = at(path), unit(at(B)), unit(at(U))
    Wc = (np.asarray(w, F)[lo] * (1 - f[..., 0]) + np.asarray(w, F)[lo + 1] * f[..., 0])
    Hc = (np.asarray(th, F)[lo] * (1 - f[..., 0]) + np.asarray(th, F)[lo + 1] * f[..., 0])
    # Gathered into the lobe toward the tip (smoothstep over the last 60%).
    q = np.clip((tt - 0.4) / 0.6, 0, 1)
    pull = 1 - lobe_pull * q * q * (3 - 2 * q)
    ang = a0[:, None] + jit[:, None] * pull
    ph = rng.random((2, n)) * 2 * np.pi
    wig = frizz * v ** 1.5
    x = rho[:, None] * np.cos(ang) * Wc + wig * np.sin(2 * np.pi * 1.5 * v + ph[0][:, None])
    y = rho[:, None] * np.sin(ang) * Hc + 0.5 * wig * np.sin(2 * np.pi * 1.9 * v + ph[1][:, None])
    P = Pc + Bc * x[..., None].astype(F) + Uc * y[..., None].astype(F)
    return P.astype(F), np.repeat(v.astype(F), n, 0)


def taper(t, r_root, r_tip, ease_in=0.12, floor=0.15, point=None):
    """Strand radius along t: full near the root (eased in from floor x, so a
    strand starting mid-surface has no blunt end), down to r_tip at the tip.
    With `point`, the profile of a real hair instead: fullest at the base,
    thinning slowly, then drawn to a fine point (1 - t^point)."""
    ease = np.clip(t / max(ease_in, 1e-6), 0, 1) * (1 - floor) + floor
    if point is not None:
        return (ease * (r_tip + (r_root - r_tip) * (1 - t ** point))).astype(F)
    return (ease * (r_root + (r_tip - r_root) * t ** 0.8)).astype(F)


def resample(path, n):
    """A polyline resampled to n points evenly spaced along its length."""
    seg = np.linalg.norm(np.diff(path, axis=0), axis=1)
    s = np.concatenate([[0.0], np.cumsum(seg)])
    u = np.linspace(0, s[-1], n)
    return np.stack([np.interp(u, s, path[:, k]) for k in range(3)], 1).astype(F)
