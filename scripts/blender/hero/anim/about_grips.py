"""The hands that hold the word (the About act): where the letter's edge lies
in the hand, and the fingers closed on it.

A letter's edge is a slab lying across the palm. Each finger is closed joint by
joint until it meets the slab (knuckle, then middle, then end joint), as a real
hand takes hold of a board, and the thumb is set on the other face. So every
finger touches, however the hand is turned.

  grip    from below, his right hand: the edge on the palm, the fingers up one
          face, the thumb on the other
  cup     the same, his left hand, which comes more along the word
  drape   over the top edge, his right hand, leaning: the fingers hang down
          the front
  rub     palms together: fingers straight and side by side, the thumb in line

In the hand's own frame (body.py): palm toward -x, fingers -z, index side -y,
units of 1 / RELAXED['scale'].

usage: python about_grips.py [preview.jpg]     prints the tables for body.py
"""
import os, sys, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from rigfk import BD  # noqa: E402
import sdf as S  # noqa: E402

R, SC = BD.RELAXED, BD.RELAXED['scale']
F = np.float32
#        yaw: the fingers' lean from straight across the edge, toward the index side (degrees)
#        depth: how far down the hand the edge's middle lies; tip: where the thumb rests (along the edge to the index side, off the edge)
SPECS = dict(grip=dict(yaw=24.0, depth=-0.186, half=0.05, thumb=(0.085, 0.135), bulge=1.0),
             cup=dict(yaw=44.0, depth=-0.190, half=0.05, thumb=(0.050, 0.140), bulge=1.0),
             drape=dict(yaw=-42.0, depth=-0.215, half=0.05, thumb=None))


def palm_sdf(q):
    q = np.asarray(q, F)
    base, rb, rk = R['meta']
    d = S.capsule(q, (0.0, 0.0, 0.06), (-0.006, 0.0, -0.05), 0.082)
    for b0, m in zip(base, R['mcp']):
        d = S.smin(d, S.round_cone(q, b0, m, rb, rk), R['k_meta'])
    d = S.smin(d, S.ellipsoid(q, *R['thenar']), 0.03)
    return S.smin(d, S.ellipsoid(q, *R['hypothenar']), 0.03).astype(float)


class Slab:
    """The letter in the hand's frame: edge middle c, axes u (along the edge, to
    the index side), n (to the fingers' face), v (into the letter)."""
    def __init__(self, yaw, pitch, c, half):
        a, p = math.radians(yaw), math.radians(pitch)
        f = np.array([0.0, 0.0, -1.0]); ix = np.array([0.0, -1.0, 0.0]); up = np.array([-1.0, 0.0, 0.0])
        # the fingers rise p above the edge's plane
        self.v = math.cos(p) * up - math.sin(p) * f
        g = math.cos(p) * f + math.sin(p) * up
        self.n = math.cos(a) * g - math.sin(a) * ix
        self.u = math.cos(a) * ix + math.sin(a) * g
        self.c, self.h = np.array(c, float), half / SC

    def at(self, q):
        d = np.asarray(q, float) - self.c
        return d @ self.u, d @ self.n, d @ self.v

    def dist(self, q):
        _, n, v = self.at(q)
        a, b = np.abs(n) - self.h, -v
        return np.hypot(np.maximum(a, 0), np.maximum(b, 0)) + np.minimum(np.maximum(a, b), 0)

    def pt(self, u, n, v):
        return self.c + u * self.u + n * self.n + v * self.v


def seat(yaw, pitch, depth, half, press=0.004):
    """The slab laid on the palm, pressed in a touch."""
    uu, nn = np.meshgrid(np.linspace(-0.085, 0.085, 13), np.linspace(-1, 1, 7))
    lo, hi = -0.30, 0.05
    for _ in range(30):
        x = 0.5 * (lo + hi)
        s = Slab(yaw, pitch, (x, 0.0, depth), half)
        e = np.array([s.pt(a, b * s.h, 0.0) for a, b in zip(uu.ravel(), nn.ravel())])
        if palm_sdf(e).min() < -press:
            hi = x
        else:
            lo = x
    e = np.array([s.pt(0.0, b * s.h, 0.0) for b in (-1, 1)])
    return s, palm_sdf(e)


def finger(i, flex, splay):
    th, pts = 0.0, [np.array(R['mcp'][i], float)]
    s = math.radians(splay)
    for L, f in zip(R['seg'][i], flex):
        th += math.radians(f)
        pts.append(pts[-1] + L * np.array([-math.sin(th), math.cos(th) * math.sin(s), -math.cos(th) * math.cos(s)]))
    return np.array(pts), [R['r'][i] * t for t in R['taper']]


def gap(slab, i, flex, splay, segs=(0, 1, 2)):
    pts, r = finger(i, flex, splay)
    out = []
    for k in segs:
        t = np.linspace(0.15 if k == 0 else 0, 1, 9)[:, None]
        out.append((slab.dist(pts[k] * (1 - t) + pts[k + 1] * t) - (r[k] * (1 - t[:, 0]) + r[k + 1] * t[:, 0])).min())
    return min(out)


def close(slab, i, splay, press=0.003, most=(86.0, 80.0, 42.0)):
    """The finger closed on the slab, knuckle first."""
    fl = [0.0, 6.0, 4.0]
    for j in range(3):
        for a in np.arange(fl[j], most[j], 0.5):
            t = list(fl); t[j] = a
            if gap(slab, i, t, splay, segs=tuple(range(j, 3))) < -press:
                break
            fl[j] = a
    return fl


def thumb(slab, at, bulge):
    """Base, joint, tip and radii: its pad on the slab's other face."""
    base = np.array(R['open_thumb'][0][0], float)
    r = R['open_thumb'][1]
    tip = slab.pt(at[0], -slab.h - r[2] * 0.94, at[1])
    a, b = 0.117, 0.092
    d = tip - base; L = np.linalg.norm(d)
    if L > 0.98 * (a + b):
        tip = base + d / L * 0.98 * (a + b); L = 0.98 * (a + b); d = tip - base
    x = (a * a - b * b + L * L) / (2 * L)
    h = math.sqrt(max(a * a - x * x, 0.0))
    out = -slab.n * bulge + 0.3 * slab.u
    out -= (out @ d) * d / L ** 2
    mid = base + d / L * x + out / np.linalg.norm(out) * h
    return tuple(tuple(round(float(c), 4) for c in p) for p in (base, mid, tip)), r


def solve(name):
    k = SPECS[name]
    best = None
    for pitch in np.arange(0, 41, 2.0):
        s, e = seat(k['yaw'], pitch, k['depth'], k['half'])
        sc = abs(e[0] - e[1])                            # touching at both faces, not only at the thumb's ball
        if best is None or sc < best[0]:
            best = (sc, pitch, s, e)
    _, pitch, s, e = best
    splay = (2.0, 0.5, -1.5, -4.0)
    flex = [close(s, i, splay[i]) for i in range(4)]
    g = [gap(s, i, flex[i], splay[i]) for i in range(4)]
    tb = thumb(s, k['thumb'], k['bulge']) if k['thumb'] else (tuple(R['open_thumb'][0]), R['open_thumb'][1])
    print(f'# {name}: pitch {pitch:.0f}, edge at {np.round(s.c, 3)}, palm to the edge {np.round(e * SC, 3)}, fingers to the letter {np.round(np.array(g) * SC, 3)}')
    tab = dict(flex=tuple(tuple(round(float(a), 1) for a in f) for f in flex), splay=splay, thumb=(tb[0], tuple(tb[1])))
    frame = dict(c=[round(float(c), 4) for c in s.c], u=[round(float(c), 4) for c in s.u], n=[round(float(c), 4) for c in s.n], v=[round(float(c), 4) for c in s.v])
    return tab, frame, s


def preview(out, names):
    from cpu_view import raster, shade, tris, Camera, SKIN
    from PIL import Image
    rows = []
    old = dict(BD.HANDS_MORE)
    for nm in names:
        tab, _, s = solve(nm) if nm in SPECS else (BD.hand_table(nm), None, None)
        BD.HANDS_MORE[nm] = tab
        BD.HAND_POSE = nm
        f = lambda q: BD._hands_relaxed(np.asarray(q, F))
        v, q, n = S.mesh(f, (-0.34, -0.30, -0.52), (0.14, 0.22, 0.10), 0.005)
        BD.HAND_POSE = 'fist'
        c = np.array([-0.06, -0.02, -0.22])
        row = []
        for az, el in ((90, 0), (-90, 0), (0, 0), (180, 0), (-60, 20), (90, 75)):
            cam = Camera(c, 6.0, az, el, 330.0, 0, 0, 400, 400, 400)
            z, im = cam.buffers()
            x, y, d = cam.project(v.astype(float))
            raster(x, y, d, shade(n.astype(float), np.broadcast_to(SKIN, v.shape), cam), tris(q), 400, 400, z, im)
            if s is not None:
                P = np.array([s.pt(u, e * s.h, w) for e in (-1, 1) for u in (-0.16, 0.16) for w in (0.0, 0.34)])
                T = np.array([(0, 1, 3), (0, 3, 2), (4, 5, 7), (4, 7, 6), (0, 4, 5), (0, 5, 1), (2, 6, 7), (2, 7, 3), (0, 2, 6), (0, 6, 4), (1, 5, 7), (1, 7, 3)])
                x, y, d = cam.project(P[T].reshape(-1, 3))
                N = np.repeat(np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]), 3, 0); N /= np.linalg.norm(N, axis=1, keepdims=True)
                N *= np.where(N @ cam.d < 0, -1.0, 1.0)[:, None]
                raster(x, y, d, shade(N, np.broadcast_to((0.75, 0.75, 0.78), N.shape), cam), np.arange(36).reshape(12, 3), 400, 400, z, im)
            row.append(np.where((z > -1e8)[..., None], im, 0.08))
        rows.append(np.hstack(row))
    Image.fromarray((np.vstack(rows) ** (1 / 1.6) * 255).astype(np.uint8)).save(out, quality=92)
    BD.HANDS_MORE.clear(); BD.HANDS_MORE.update(old)


if __name__ == '__main__':
    for nm in SPECS:
        tab, fr, _ = solve(nm)
        print(f"    '{nm}': dict(flex={tab['flex']},\n                 splay={tab['splay']}, thumb={tab['thumb']}),\nFRAME {nm} = {fr}")
    if len(sys.argv) > 1:
        preview(sys.argv[1], list(SPECS) + ['rub'])
