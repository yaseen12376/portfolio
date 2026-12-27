"""
Grow his hair: loose waves on top, graded sides, brows, lashes and a light
beard. Plain numpy and scipy; groom.py loads the result in Blender.

  python curls.py A..F [--fast 1]     writes build/3d/character/<id>/hair.npz

How a wave is made
  1. a lock starts on the scalp and its middle line is walked outward: up from
     the root, the way the style is combed, down with gravity, resting at its
     own height above the skin so locks stack into volume;
  2. the lock is a flat ribbon lying on the head that swings from side to side
     along that line. Neighbours swing nearly together, so the waves run on
     from lock to lock as they do in combed hair (round one wound each lock
     into its own spiral, which reads as tight ringlets);
  3. its hairs lie in a few strands that cross a little and close to a point
     at the tip, with loose hairs on top.
All sizes are for A's head and scale with k.
"""
from __future__ import annotations

import json
import os
import sys

import numpy as np
from scipy import ndimage as ndi
from scipy.spatial import cKDTree

from models import FACES, FINE, TOON, real
from toon import T as TOONS

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
D = os.path.join(ROOT, 'build', '3d', 'character')
F = np.float32


def ss(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


class Skin:
    """The dense skin with a distance grid: sd(p) > 0 outside, grad(p) points away from it."""

    def __init__(self, cid, lo, hi, h):
        d = np.load(os.path.join(D, cid, 'skin_dense.npz'))
        self.v, self.n, self.ear, self.lips = d['v'].astype(float), unit(d['n'].astype(float)), d['ear'], d['lips']
        self.tree = cKDTree(self.v)
        self.lo, self.h = np.asarray(lo, float), h
        self.shape = tuple(int(np.ceil((b - a) / h)) + 1 for a, b in zip(lo, hi))
        # The grid takes most of a run, so it is kept until the skin changes.
        src, keep = os.path.join(D, cid, 'skin_dense.npz'), os.path.join(D, cid, 'grid.npz')
        if os.path.exists(keep) and os.path.getmtime(keep) > os.path.getmtime(src) and tuple(np.load(keep)['shape']) == self.shape:
            sd = np.load(keep)['sd']
        else:
            g = np.stack(np.meshgrid(*[np.arange(s) * h + a for s, a in zip(self.shape, lo)], indexing='ij'), -1).reshape(-1, 3)
            dist, i = self.tree.query(g, workers=-1)
            side = ((g - self.v[i]) * self.n[i]).sum(1)
            sd = np.where(side >= 0, 1, -1) * dist
            near = dist < 2.5 * h
            sd[near] = side[near]
            np.savez(keep, sd=sd.astype(F), shape=self.shape)
        self.sdg = sd.reshape(self.shape).astype(F)
        sm = ndi.gaussian_filter(self.sdg, 1.0)
        self.gr = [np.gradient(sm, h, axis=a).astype(F) for a in range(3)]

    def _c(self, p):
        return ((p.reshape(-1, 3) - self.lo) / self.h).T

    def sd(self, p):
        return ndi.map_coordinates(self.sdg, self._c(p), order=1, mode='nearest').reshape(p.shape[:-1])

    def grad(self, p):
        c = self._c(p)
        return unit(np.stack([ndi.map_coordinates(g, c, order=1, mode='nearest') for g in self.gr], -1)).reshape(p.shape)

    def out(self, p, margin, rounds=2):
        """Points pushed to at least `margin` off the skin."""
        for _ in range(rounds):
            s = self.sd(p)
            m = s < margin
            if not m.any():
                break
            q = p[m]
            mm = margin[m] if isinstance(margin, np.ndarray) else margin
            p[m] = q + self.grad(q) * (mm - s[m])[:, None]
        return p


class Head:
    """Where things are on this head: angle round it, the hairline, the ridge where the top begins."""

    def __init__(self, cid):
        self.cid = cid
        j = json.load(open(os.path.join(D, cid, 'eyes.json')))
        self.M = {n: np.array(p) for n, p in j['marks'].items()}
        self.eye, self.R = np.array(j['eye']), j['R']
        M = self.M
        if cid in TOON:      # a lower or higher forehead
            M['front'] = M['front'] + [0, 0, TOONS[cid].get('line', 0.0)]
        self.k = k = (M['top'][2] - M['under'][2]) / 0.309
        self.yc = (M['front'][1] + M['back'][1]) / 2
        lo = np.array([-0.21 * k, M['front'][1] - 0.13 * k, M['under'][2] - 0.10 * k])
        hi = np.array([0.21 * k, M['back'][1] + 0.12 * k, M['top'][2] + 0.14 * k])
        self.skin = Skin(cid, lo, hi, 0.0026 * k)
        f, e, n, b = M['front'][2], M['earhole'][2], M['nape'][2], M['brow2'][2]
        self.line = np.array([(0, f), (22, f + 0.001 * k), (40, f + 0.010 * k), (52, f - 0.006 * k), (59, b + 0.004 * k), (65, e + 0.030 * k), (70, e + 0.004 * k),
                              (84, e + 0.000 * k), (108, e - 0.012 * k), (125, n + 0.024 * k), (150, n + 0.010 * k), (180, n + 0.004 * k)])

    def phi(self, p):
        return np.degrees(np.arctan2(p[..., 0], -(p[..., 1] - self.yc)))

    def above(self, p):
        """Height over the hairline at that angle."""
        return p[..., 2] - np.interp(np.abs(self.phi(p)), self.line[:, 0], self.line[:, 1])


def smooth_noise(rng, n, u, lo=0.6, hi=3.0, terms=3):
    """n smooth random functions of u (0-1), about unit size."""
    f = rng.uniform(lo, hi, (n, terms, 1))
    ph = rng.uniform(0, 2 * np.pi, (n, terms, 1))
    a = rng.normal(0, 1, (n, terms, 1)) / np.sqrt(terms / 2)
    return (a * np.sin(2 * np.pi * f * u[None, None, :] + ph)).sum(1)


def sample_roots(H, rng, n, weight, relax=0):
    """n points on the skin by area and weight; relax spreads them evenly."""
    S = H.skin
    w = weight(S.v) * (S.ear < 0.5)
    idx = np.nonzero(w > 1e-4)[0]
    v, nn, w = S.v[idx], S.n[idx], w[idx]
    d, _ = cKDTree(v).query(v, k=7, workers=-1)
    a = d[:, 1:].mean(1) ** 2
    c = rng.choice(len(v), min(n * (4 if relax else 1), 400000), p=(a * w) / (a * w).sum())
    jit = rng.normal(0, 1, (len(c), 3)) * np.sqrt(a[c])[:, None] * 0.5
    jit -= (jit * nn[c]).sum(1)[:, None] * nn[c]
    p, q = v[c] + jit, nn[c]
    if relax:
        # Farthest-first thinning in one pass: keep a point if no kept one is near (spacing by local density).
        r = np.sqrt((a * w).sum() / n / np.maximum(w[c], 0.05)) * 0.72
        t = cKDTree(p)
        dead = np.zeros(len(p), bool); keep = []
        for i in range(len(p)):
            if dead[i]:
                continue
            keep.append(i)
            dead[t.query_ball_point(p[i], r[i])] = True
        keep = np.array(keep)[:n]
        p, q = p[keep], q[keep]
    return p, q


# ------------------------------------------------------------------ curls
def middle_lines(H, rng, p0, n0, L, flow, shell, rel, coil, st, steps=40, lean=None):
    """Walk each lock's middle line. shell(p): the haircut's thickness over the skin there; rel: how far out in it
    this lock rests (0-1); coil: its spiral's width."""
    k = H.k
    G = len(p0)
    lean = np.ones(G) if lean is None else lean
    P = np.zeros((G, steps + 1, 3)); P[:, 0] = p0
    fl = flow(p0, n0)
    d = unit(n0 * st['rise'] + fl * st['lean'] * lean[:, None] + rng.normal(0, st['wild'], (G, 3)))
    ds = L / steps
    bend = rng.normal(0, st['wander'], (G, 3))
    p = p0.copy()
    for i in range(steps):
        u = i / steps
        s = H.skin.sd(p); g = H.skin.grad(p)
        fl = flow(p, g)
        cap = np.maximum(shell(p) - coil, coil * 0.6)
        want = np.minimum(cap * rel, coil * 0.9 + L * 0.9 * u)
        # Steered by slope, not by height alone: pulled by height alone a lock overshoots and bobs in and out of the
        # hair's surface, which looked like scales.
        slope = np.clip((want - s) / (0.016 * k), -0.75, 0.85)
        pull = 3.2 * (slope - (d * g).sum(1))
        a = fl * st['comb'] + g * (pull * st['hold'])[:, None] + bend + np.array([0, 0, -1.0]) * st['fall'] * (0.3 + u)
        d = unit(d + a * (ds / (0.010 * k))[:, None] * 0.20)
        p = p + d * ds[:, None]
        p = H.skin.out(p, np.minimum(coil * 0.75, 0.2 * L * (u + 0.05)) + 0.0008 * k)
        P[:, i + 1] = p
    for _ in range(2):
        P[:, 1:-1] = 0.5 * P[:, 1:-1] + 0.25 * (P[:, :-2] + P[:, 2:])
    return P


def across(H, Q):
    """Along each line: its direction, sideways over the head, and away from the head."""
    T = unit(np.gradient(Q, axis=1))
    g = H.skin.grad(Q)
    N = np.zeros_like(Q); n = None
    for i in range(Q.shape[1] - 1, -1, -1):          # from the tip back: at the root the hair stands up and "away" has no meaning
        a = g[:, i] * (np.linalg.norm(np.cross(g[:, i], T[:, i]), axis=1) ** 2)[:, None] + (0 if n is None else 0.6 * n)
        n = unit(a - (a * T[:, i]).sum(1)[:, None] * T[:, i])
        N[:, i] = n
    return T, unit(np.cross(T, N)), N


def wave(H, rng, P, L, amp, lam, per, thick, st, pts=64, spread=None):
    """The hairs of every lock, swinging along its middle line. Returns (hairs, pts, 3), t, and a size factor per hair."""
    k = H.k
    G, S, _ = P.shape
    u = np.linspace(0, 1, pts)
    x = u * (S - 1); lo = np.minimum(x.astype(int), S - 2); f = (x - lo)[None, :, None]
    Q = P[:, lo] * (1 - f) + P[:, lo + 1] * f
    T, A_, N_ = across(H, Q)
    p0 = P[:, 0] / k
    # Where in its swing a lock starts: a slow function of where it grows, so neighbours swing together, and a little of its own.
    ph = 2.4 * np.sin(p0[:, 0] / 0.034 + 0.7) + 2.2 * np.sin(p0[:, 1] / 0.039 + 2.1) + 1.6 * np.sin((p0[:, 0] + p0[:, 1]) / 0.027) + rng.normal(0, st['apart'], G)
    rate = 1 + 0.16 * smooth_noise(rng, G, u, 0.4, 1.4) + 0.10 * u[None, :]                     # closer toward the ends
    ang = np.cumsum(rate, 1) / pts * (L / lam)[:, None] * 2 * np.pi + ph[:, None]
    size = amp[:, None] * ss(0.02, st['straight'], u)[None, :] * (1 + 0.20 * smooth_noise(rng, G, u, 0.5, 1.8)) * (0.85 + 0.35 * u[None, :])
    subs = st['subs']; gi = np.repeat(np.arange(G), per); C = len(gi)
    sub = rng.integers(0, subs, C); sp = np.arange(G)[gi], sub
    s_ph = rng.normal(0, st['sub_phase'], (G, subs)); s_r = 1 + rng.normal(0, 0.20, (G, subs)); s_off = np.stack([rng.uniform(-0.75, 0.75, (G, subs)), rng.normal(0, 0.5, (G, subs))], -1)
    loose = np.where(rng.random(C) < st['loose'], rng.uniform(0.5, 1.6, C), 0.0)
    rad = np.sqrt(rng.random(C)); a = rng.uniform(0, 2 * np.pi, C); ox, oy = rad * np.cos(a), rad * np.sin(a)
    end = 1 - st['len_var'] * rng.random(C) ** 1.7
    uu = end[:, None] * u[None, :]
    xi = uu * (pts - 1); l0 = np.minimum(xi.astype(int), pts - 2); fr = xi - l0; gg = gi[:, None]
    at = lambda M: M[gg, l0] * (1 - fr) + M[gg, l0 + 1] * fr
    at3 = lambda M: M[gg, l0] * (1 - fr[..., None]) + M[gg, l0 + 1] * fr[..., None]
    an = at(ang) + s_ph[sp][:, None] * ss(0.1, 0.6, uu) + 0.22 * ox[:, None] + loose[:, None] * 0.6 * smooth_noise(rng, C, u, 0.3, 1.2, 2)
    am = at(size) * s_r[sp][:, None] * (1 + 0.5 * loose[:, None] * uu)
    # The ribbon: wide and flat, closing to a point.
    w = thick[gi][:, None] * np.interp(uu, [0, 0.15, 0.5, 0.8, 1.0], [1.15, 1.0, 0.86, 0.56, 0.10]) * (1 + 1.4 * loose[:, None] * uu)
    X = am * np.sin(an) + w * (0.62 * ox[:, None] + 0.62 * s_off[sp][:, 0:1])
    Y = 0.22 * am * np.sin(an + 1.1) + 0.42 * w * (0.7 * oy[:, None] + s_off[sp][:, 1:2])
    fz = st['frizz'] * k * (0.25 + 0.75 * uu)
    X += fz * smooth_noise(rng, C, u, 1.2, 5.0, 3); Y += fz * smooth_noise(rng, C, u, 1.2, 5.0, 3)
    W = at3(Q) + at3(A_) * X[..., None] + at3(N_) * Y[..., None]
    root = P[gi, 0] + A_[gi, 0] * (X[:, :1] * (1.1 if spread is None else spread[gi][:, None])) + unit(np.cross(A_[gi, 0], H.skin.grad(P[:, 0])[gi])) * (oy[:, None] * thick[gi][:, None] * (0.8 if spread is None else 0.72 * spread[gi][:, None]))
    w0 = (1 - ss(0.0, 0.12, uu))[..., None]
    W = W + (root - W[:, 0])[:, None, :] * w0
    return W.astype(F), np.repeat(u[None].astype(F), C, 0), np.where(loose > 0, 0.8, 1.0).astype(F)


def finish(H, W, margin):
    """Off the skin (the first points stay rooted) and lightly smoothed where they were pushed."""
    m = np.interp(np.linspace(0, 1, W.shape[1]), [0, 0.06, 0.2, 1], [-0.004, 0.0003, 1, 1]) * margin
    mm = np.broadcast_to(m[None, :], W.shape[:2]).copy()
    out = []
    for i in range(0, len(W), 20000):
        q = W[i:i + 20000].astype(float)
        a = H.skin.out(q.copy(), mm[i:i + 20000].astype(float))
        out.append(a.astype(F))
    return np.concatenate(out)


def taper(t, r0, r1, p=1.6):
    return (r1 + (r0 - r1) * (1 - t ** p)).astype(F)


# ------------------------------------------------------------------ styles
CUTS = {c: t['hair'] for c, t in TOONS.items()} | {
    'G': ('A', dict(length=0.92, top=0.90, way=dict(kind='back', side=-0.70, back=0.35, down=0.50))),
    'H': ('D', dict(length=0.96, top=1.05, fringe=0.25)),
    'I': ('B', dict(length=0.92, top=0.92, way=dict(kind='back', side=0.55, back=0.55, down=0.35), front_up=1.3)),
    'J': ('F', dict(length=0.76, ridge=0.050)),
    'K': ('C', dict(length=0.92, top=0.95, ridge=0.022)),
    'L': ('D', dict(length=0.90, top=1.0, fringe=0.30, way=dict(kind='part', x=-0.034, back=0.35, down=0.55), front_up=0.9)),
    'M': ('E', dict(length=0.92, ridge=0.016, fringe=0.55)),
    'N': ('A', dict(length=1.05, top=0.95, ridge=0.020)),
}


def style(H, cid):
    """The haircuts. ridge: where the long hair begins, by angle round the head; top(angle): how far it stands off the
    head on top, `side` at the ridge and `brow` along the front hairline; comb: which way it is combed (see way())."""
    k, M = H.k, H.M
    f = M['front'][2]
    base = dict(rise=1.0, lean=0.45, wild=0.12, wander=0.09, comb=0.60, hold=0.9, fall=0.40, straight=0.34, subs=4, sub_phase=0.42, apart=0.55, loose=0.07,
                len_var=0.34, frizz=0.0005, sig=[], edge=0.40, brow=0.016, side=0.008, front_up=0.6, locks=1150, per=100, thick=0.0062, parted=0.0, fringe=0.0, ear=(0.075, 0.50))
    if cid in FACES + TOON:    # the same cuts, each fitted to the face it frames
        of, more = CUTS[cid]
        st = style(H, of)
        st.update({n: x for n, x in more.items() if n not in ('ridge', 'length', 'top')})
        if 'ridge' in more:      # long hair begins this much higher (+) or lower at the sides
            st['ridge'] = [(a, z + more['ridge'] * float(ss(40, 80, a))) for a, z in st['ridge']]
        for n in ('length', 'top'):
            if n in more:
                st[n] = [(a, x * more[n]) for a, x in st[n]] if n == 'top' else tuple(x * more[n] for x in st[n])
        return st
    if cid == 'A':      # loose wavy quiff: up at the front and over to his left, a strand on the forehead, low taper
        ridge = [(0, f - 0.05), (45, f - 0.030), (62, f - 0.030), (80, f - 0.040), (110, f - 0.056), (140, f - 0.080), (180, f - 0.098)]
        return dict(base, ridge=ridge, soft=0.022, length=(0.098, 0.142), top=[(0, 0.066), (45, 0.056), (80, 0.026), (120, 0.026), (180, 0.024)], brow=0.020,
                    depth=[(0, 0.80), (0.25, 1.0), (0.45, 0.92), (0.8, 0.72), (1.1, 0.66)], amp=(0.0042, 0.0070), lam=(0.062, 0.084), way=dict(kind='back', side=0.62, back=0.62, down=0.55), front_up=1.5,
                    fade=[(0, 0.0014), (0.3, 0.0046), (0.65, 0.012), (1, 0.022)], shorts=42000)
    if cid == 'B':      # textured wavy top pushed forward and across, taper fade
        ridge = [(0, f - 0.05), (45, f - 0.018), (70, f + 0.002), (100, f + 0.004), (140, f - 0.010), (180, f - 0.026)]
        return dict(base, ridge=ridge, soft=0.018, length=(0.070, 0.102), top=[(0, 0.046), (40, 0.042), (80, 0.026), (120, 0.025), (180, 0.022)], brow=0.022,
                    depth=[(0, 0.95), (0.3, 1.0), (1, 0.82)], amp=(0.0036, 0.0060), lam=(0.050, 0.066), way=dict(kind='back', side=0.95, back=-0.10, down=0.30), front_up=1.1, wild=0.18,
                    fade=[(0, 0.0007), (0.25, 0.0018), (0.5, 0.005), (0.78, 0.013), (1, 0.022)], shorts=56000, locks=1150, thick=0.0056, per=95)
    if cid == 'C':      # medium length, brushed back off the face in big soft waves
        ridge = [(0, f - 0.05), (45, f - 0.05), (62, f - 0.044), (80, f - 0.056), (110, f - 0.080), (150, f - 0.108), (180, f - 0.122)]
        return dict(base, ridge=ridge, soft=0.018, length=(0.115, 0.165), top=[(0, 0.044), (40, 0.040), (80, 0.017), (120, 0.018), (180, 0.022)], side=0.005,
                    depth=[(0, 0.85), (0.25, 1.0), (1, 0.75)], amp=(0.0050, 0.0080), lam=(0.078, 0.104), way=dict(kind='back', side=0.22, back=1.0, down=0.42), front_up=1.7, edge=0.62,
                    fade=[(0, 0.003), (0.4, 0.010), (1, 0.022)], shorts=32000, locks=1200, thick=0.0066, wild=0.09, ear=(0.110, 0.64))
    if cid == 'D':      # parted on his right, soft waves falling across the forehead
        ridge = [(0, f - 0.05), (45, f - 0.040), (62, f - 0.040), (80, f - 0.052), (110, f - 0.070), (140, f - 0.090), (180, f - 0.105)]
        return dict(base, ridge=ridge, soft=0.022, length=(0.100, 0.146), top=[(0, 0.036), (45, 0.036), (80, 0.024), (120, 0.024), (180, 0.024)], brow=0.017,
                    depth=[(0, 0.90), (0.3, 1.0), (1, 0.85)], amp=(0.0042, 0.0070), lam=(0.066, 0.090), way=dict(kind='part', x=-0.040, back=-0.34, down=0.85), front_up=0.35, parted=0.010, fringe=0.60,
                    fade=[(0, 0.0022), (0.3, 0.008), (0.7, 0.018), (1, 0.026)], shorts=36000)
    if cid == 'E':      # middle part, longer waves framing the face
        ridge = [(0, f - 0.05), (45, f - 0.05), (62, f - 0.050), (80, f - 0.066), (110, f - 0.092), (150, f - 0.115), (180, f - 0.128)]
        return dict(base, ridge=ridge, soft=0.018, length=(0.120, 0.170), top=[(0, 0.032), (40, 0.034), (80, 0.020), (120, 0.020), (180, 0.022)], side=0.006, brow=0.016,
                    depth=[(0, 0.95), (0.3, 1.0), (1, 0.85)], amp=(0.0050, 0.0080), lam=(0.074, 0.100), way=dict(kind='part', x=0.004, back=0.10, down=0.75, sweep=2.2, tuck=0.45), front_up=0.75, parted=0.007, fringe=0.80, edge=0.60, ear=(0.130, 0.66),
                    fade=[(0, 0.004), (0.4, 0.012), (1, 0.024)], shorts=32000, locks=1200, thick=0.0066, wild=0.10)
    # F: longer waves combed back to the nape
    ridge = [(0, f - 0.05), (45, f - 0.05), (62, f - 0.050), (80, f - 0.068), (110, f - 0.100), (150, f - 0.130), (180, f - 0.142)]
    return dict(base, ridge=ridge, soft=0.016, length=(0.150, 0.215), top=[(0, 0.036), (40, 0.034), (80, 0.017), (120, 0.020), (180, 0.024)], side=0.006, brow=0.012,
                depth=[(0, 0.70), (0.25, 1.0), (1, 0.80)], amp=(0.0050, 0.0080), lam=(0.086, 0.115), way=dict(kind='back', side=0.10, back=1.0, down=0.62), front_up=1.2, edge=0.74,
                fade=[(0, 0.004), (0.4, 0.012), (1, 0.024)], shorts=30000, locks=1250, thick=0.0068, wild=0.07, wander=0.07, ear=(0.100, 0.60))


def tidy(H, cid, W, P, shell, rng):
    """1 for each hair that stays. A whole lock goes if it stands out of the haircut as a loop or an antenna, or hangs over an eye."""
    k, M = H.k, H.M; G = len(P); per = len(W) // G
    sd = H.skin.sd(P.reshape(-1, 3)).reshape(G, -1); sh = shell(P.reshape(-1, 3)).reshape(G, -1)
    out = (sd - sh).max(1) / k
    # How far it rises over the hair around it: over most of the other locks that pass the same spot of the head.
    q = P.reshape(-1, 3); foot = q - H.skin.grad(q) * sd.reshape(-1, 1); own = np.repeat(np.arange(G), P.shape[1])
    ii = cKDTree(foot).query(foot, k=160, workers=-1)[1]; other = own[ii] != own[:, None]
    h = np.where(other, sd.reshape(-1)[ii], np.nan); up = (sd.reshape(-1) - np.nanpercentile(h, 92, axis=1)).reshape(G, -1).max(1) / k
    e, R = np.array(H.eye), H.R
    L = W.reshape(G, per, *W.shape[1:])[:, ::12]
    over = ((np.abs(np.abs(L[..., 0]) - e[0]) < 0.95 * R) & (L[..., 1] < e[1]) & (L[..., 2] < e[2] + 1.0 * R)).any(2).mean(1)
    bad = (out > TOONS[cid].get('stray', 0.0165)) | (up > TOONS[cid].get('proud', 0.013)) | (over > 0.12)
    print(cid, 'locks', G, 'furthest out (mm)', np.round(np.sort(out)[::-1][:14] * 1000, 1).tolist(), 'over its neighbours', np.round(np.sort(up)[::-1][:14] * 1000, 1).tolist(), 'over an eye', int((over > 0.12).sum()), 'dropped', int(bad.sum()))
    return np.repeat(np.where(bad, 0.0, 1.0), per).astype(F)


def grow_scalp(H, cid, rng, dens=1.0):
    k, M, st = H.k, H.M, style(H, cid)
    rid = np.array(st['ridge'], float)
    hgt = np.array(st['top'], float)

    def top(p):
        """0 on the short sides, 1 on the long top."""
        r = np.interp(np.abs(H.phi(p)), rid[:, 0], rid[:, 1])
        return ss(-st['soft'] * k, st['soft'] * k, p[..., 2] - r)

    def shell(p):
        r = np.interp(np.abs(H.phi(p)), rid[:, 0], rid[:, 1])
        h = np.interp(np.abs(H.phi(p)), hgt[:, 0], hgt[:, 1])
        dep = np.array(st['depth']); y0 = M['front'][1]
        h = h * np.interp((p[..., 1] - y0) / (0.55 * (M['back'][1] - y0)), dep[:, 0], dep[:, 1])
        up = ss(-0.012 * k, 0.050 * k, p[..., 2] - r) * ss(-0.005 * k, 0.055 * k, H.above(p))
        low = np.where(np.abs(H.phi(p)) < 50, st['brow'], st['side'])
        return k * (low + (h - low) * up)

    wob = lambda p: 0.0035 * k * np.sin(p[..., 0] / (0.0060 * k)) * np.sin(p[..., 1] / (0.0071 * k) + 1.3)
    # The front hairline is never a drawn line: it wanders and thins out.
    wan = lambda p: 0.0045 * k * np.sin(p[..., 0] / (0.0135 * k) + 0.8) * ss(60, 40, np.abs(H.phi(p)))
    on = lambda p: ss(-0.001 * k, 0.010 * k, H.above(p) + wob(p) + wan(p))

    # ---- long curls
    p0, n0 = sample_roots(H, rng, int(st['locks'] * dens), lambda v: on(v) * ss(0.30, 0.75, top(v)) * (1 + 1.6 * ss(0.024 * k, 0.004 * k, H.above(v)) * ss(60, 40, np.abs(H.phi(v)))), relax=1)
    G = len(p0)
    phi = H.phi(p0); tw = top(p0)
    # Near the ridge the locks are shorter and finer, so the outline runs on from the sides instead of jutting out.
    hi = p0[:, 2] - np.interp(np.abs(phi), rid[:, 0], rid[:, 1])
    e = np.maximum(ss(-0.004 * k, 0.050 * k, hi), ss(58, 38, np.abs(phi)))
    L = rng.uniform(*st['length'], G) * k * (st['edge'] + (1 - st['edge']) * e)
    front = ss(0.030 * k, 0.0, H.above(p0)) * ss(60, 35, np.abs(phi))
    # Over and just in front of the ears it is cut shorter, or it would pile up on them.
    by_ear = ss(st['ear'][0] * k, 0.25 * st['ear'][0] * k, p0[:, 2] - M['ear'][2]) * ss(52, 66, np.abs(phi)) * ss(124, 104, np.abs(phi))
    L = L * (1 - st['ear'][1] * by_ear)
    amp = rng.uniform(*st['amp'], G) * k * (0.45 + 0.55 * e)
    lam = rng.uniform(*st['lam'], G) * k * (0.72 + 0.28 * e)
    rel = rng.uniform(0.15, 1.0, G) ** 0.75 * (0.55 + 0.45 * e)
    w = st['way']; px = w.get('x', 0) * k
    if st['fringe']:      # the hair that frames the face is the longest and lies on top
        L = L * (1 + (0.35 * st['fringe']) * front); rel = np.where(front > 0.4, np.maximum(rel, 0.55), rel)

    def flow(p, n):
        """The way the hair is combed, along the skin."""
        side = np.clip(1 - n[..., 2], 0, 1.4)                                  # 0 on top of the head, 1 where it is upright
        behind = ss(-0.01 * k, 0.07 * k, p[..., 1] - H.yc)
        if w['kind'] == 'part':
            a = np.tanh((p[..., 0] - px) / (0.006 * k))
            fore = w['back'] * (1 - behind) + 0.95 * behind
            d = np.stack([a * (1 - 0.35 * behind), fore + w.get('sweep', 0.75) * side * ss(50, 66, np.abs(H.phi(p))), -w['down'] * side * (1 - w.get('tuck', 0) * ss(56, 72, np.abs(H.phi(p))))], -1)
        else:
            fr = 1 - behind
            d = np.stack([w['side'] * fr * (1 - 0.6 * np.minimum(side, 1) * (np.abs(H.phi(p)) > 55)) + 2.2 * p[..., 0] / k * (0.3 + behind), np.maximum(w['back'], 0.75 * behind + w['back'] * fr) + 0.55 * side * (np.abs(H.phi(p)) > 55), -w['down'] * side * (0.35 + 0.65 * behind + 0.3 * (np.abs(H.phi(p)) > 60))], -1)
        d = d - (d * n).sum(-1, keepdims=True) * n
        return unit(d)
    # At the front the hair leaves the hairline upward and back, not out over the forehead.
    lift = unit(n0 * (1 - 0.45 * front * min(1, st['front_up']))[:, None] + np.array([0, 0.45 if w['back'] > 0.3 else 0.0, 1.0]) * (0.9 * st['front_up'] * front)[:, None])
    if st['parted']:      # stands up off the parting, then falls to its own side
        near = np.exp(-0.5 * ((p0[:, 0] - px) / (0.014 * k)) ** 2) * ss(0.05 * k, 0.0, p0[:, 1] - H.yc)
        lift = unit(lift + np.stack([np.sign(p0[:, 0] - px) * 0.55, 0 * near, 0.5 + 0 * near], 1) * near[:, None])
    P = middle_lines(H, rng, p0, lift, L, flow, shell, rel, amp, st, lean=1 + 2.2 * (1 - front))      # behind the front it lies down at once
    W, t, sz = wave(H, rng, P, L, amp, lam, int(st['per']), rng.uniform(0.7, 1.25, G) * st['thick'] * k * (st.get('rim', 0.6) + (1 - st.get('rim', 0.6)) * e) * (1 - 0.30 * front), st, spread=(1.1 + 1.5 * front) * st.get('roots', 1.0))
    W = finish(H, W, 0.0016 * k)
    keep = np.ones(len(W), F)
    if cid in TOON:
        keep = tidy(H, cid, W, P, shell, rng)
    if st['sig']:
        # One or two longer strands that fall on the forehead (his curl in the original).
        ang, ab, sl, sc, sp = np.array(st['sig'], float).T
        q = np.stack([np.sin(np.radians(ang)) * 0.1, -np.cos(np.radians(ang)) * 0.1 + H.yc, np.interp(np.abs(ang), H.line[:, 0], H.line[:, 1]) + ab * k], 1)
        for _ in range(12):      # onto the skin along the level ray
            d = H.skin.sd(q); r = unit((q - [0, H.yc, 0]) * [1, 1, 0]); q = q - r * d[:, None] * 0.9
        i0 = H.skin.tree.query(q)[1]; q, qn = H.skin.v[i0], H.skin.n[i0]
        down = lambda p, n: unit(np.array([0, -0.10, -1.0]) + np.sign(p[:, :1]) * np.array([[0.22, 0, 0]]))
        P3 = middle_lines(H, rng, q, qn, sl * k, down, lambda p: np.full(len(p), 0.026 * k), np.full(len(q), 0.55), sc * k, dict(st, rise=1.0, lean=0.25, wild=0.05, wander=0.08, fall=0.8, comb=0.5))
        W3, t3, s3 = wave(H, rng, P3, sl * k, sc * k * 1.15, sp * k, 130, np.full(len(q), 0.0048 * k), dict(st, loose=0.05, straight=0.2, sub_phase=0.30))
        W3 = finish(H, W3, 0.0016 * k)
        W, t, sz = np.concatenate([W, W3]), np.concatenate([t, t3]), np.concatenate([sz, s3])
    rad = taper(t, 0.000115 * k, 0.000035 * k) * sz[:, None]
    if cid in TOON:
        rad[:len(keep)] *= keep[:, None]
        # Trimmed round at the nape, each hair a little differently, or the locks run together there into a pointed tail.
        lo = rng.uniform(*TOONS[cid].get('nape', (0.010, 0.036)), len(W))[:, None] * k      # (above the short hair, which goes on down to the hairline)
        cut = np.where(np.abs(H.phi(W)) > 118, ss(lo - 0.004 * k, lo + 0.012 * k, H.above(W)), 1.0)
        rad = (rad * np.minimum.accumulate(cut, 1)).astype(F)
    if cid == 'E' or cid in FACES + TOON:      # trimmed round the ears: a hair ends where it would lie on one
        ax_ = np.abs(W[..., 0]); box = (ax_ > M['ear'][0] - 0.026 * k) & (np.abs(W[..., 2] - M['ear'][2]) < 0.055 * k) & (np.abs(W[..., 1] - M['ear'][1]) < 0.045 * k)
        ds, ii = H.skin.tree.query(W[box], workers=-1); hit = np.zeros(box.shape, bool); hit[box] = (H.skin.ear[ii] > 0.5) & (ds < 0.016 * k)
        rad = np.where(np.maximum.accumulate(hit, 1), 0, rad).astype(F); print(cid, 'hairs trimmed at the ears', int(hit.any(1).sum()))
    groups = {'curls': (W, rad)}

    # ---- short sides: single hairs lying down and back, graded from the hairline up to the top's edge
    n = int(st['shorts'] * dens)
    p1, n1 = sample_roots(H, rng, n, lambda v: on(v) * (1 - 0.80 * ss(0.35, 0.95, top(v))))
    r = np.interp(np.abs(H.phi(p1)), rid[:, 0], rid[:, 1])
    rel = np.clip(H.above(p1) / np.maximum(r - (p1[:, 2] - H.above(p1)), 0.01 * k), 0, 1.2)
    fd = np.array(st['fade'])
    L1 = np.interp(rel, fd[:, 0], fd[:, 1]) * k * rng.uniform(0.6, 1.15, n)
    S1 = 14
    P1 = np.zeros((n, S1, 3)); P1[:, 0] = p1
    # Down and back at the sides; at the front hairline up and over with the rest, or they stand there as a row of spikes.
    fr_ = (ss(62, 46, np.abs(H.phi(p1))) * ss(0.045 * k, 0.020 * k, H.above(p1)))[:, None]
    dn = np.array([0, 0.55, -1.0]) * (1 - fr_) + fr_ * (flow(p1, n1) * 0.9 + np.array([0, 0.35, 0.7])) + rng.normal(0, 0.28, (n, 3))
    dn = unit(dn - (dn * n1).sum(1)[:, None] * n1)
    d = unit(n1 * rng.uniform(0.45, 0.95, n)[:, None] + dn * 0.8)
    crl = unit(np.cross(d, n1)) * rng.choice([-1, 1], n)[:, None]
    wv = np.clip(L1 / (0.016 * k), 0, 1.3) * 0.24
    ph = rng.uniform(0, 6.28, n)
    p = p1.copy()
    for i in range(1, S1):
        d = unit(d + dn * 0.10 + crl * (wv * np.cos(ph + i * 0.75))[:, None] - n1 * (wv * 0.5 * np.sin(ph + i * 0.75))[:, None])
        p = p + d * (L1 / (S1 - 1))[:, None]
        p = H.skin.out(p, np.minimum(0.0006 * k, 0.3 * L1))
        P1[:, i] = p
    t1 = np.repeat(np.linspace(0, 1, S1, dtype=F)[None], n, 0)
    groups['shorts'] = (P1.astype(F), taper(t1, 0.000085 * k, 0.00003 * k))

    # ---- flyaways: a few long single hairs standing off the outline, and baby hairs along the front
    m = int(700 * dens)
    i = rng.integers(0, G, m)
    Lf = L[i] * rng.uniform(0.6, 1.1, m)
    Pf = middle_lines(H, rng, p0[i], n0[i], Lf, flow, lambda p: shell(p) * 1.12 + 0.002 * k, rng.uniform(0.8, 1.15, m), amp[i], dict(st, wild=0.32, wander=0.35))
    Wf, tf, _ = wave(H, rng, Pf, Lf, amp[i] * rng.uniform(0.5, 1.5, m), lam[i], 1, np.full(m, 0.004 * k), dict(st, frizz=0.0014))
    Wf = finish(H, Wf, 0.002 * k); rf = taper(tf, 0.000075 * k, 0.00002 * k)
    if cid in TOON:      # none across the face: on so plain a forehead one reads as a scratch
        face = ((H.above(Wf) < -0.010 * k) & (np.abs(H.phi(Wf)) < 72)).any(1); rf = np.where(face[:, None], 0, rf).astype(F)
    groups['fly'] = (Wf, rf)
    # Scalp tint: how much hair roots near each skin point.
    v = H.skin.v
    tint = on(v) * (H.skin.ear < 0.5) * np.clip(0.42 + 0.58 * top(v) + 0.25 * np.clip(H.above(v) / (0.05 * k), 0, 1), 0, 1)
    return groups, tint.astype(F)


# ---------------------------------------------------------------- the face
def project(H, p):
    d, i = H.skin.tree.query(p)
    return H.skin.v[i], H.skin.n[i]


def brows(H, cid, rng):
    k, M = H.k, H.M
    per, th, up = {'A': (1250, 0.0100, 0.0000), 'B': (1200, 0.0092, -0.0020), 'C': (800, 0.0074, -0.0020), 'D': (1150, 0.0094, 0.0), 'E': (820, 0.0076, -0.0012), 'F': (1150, 0.0086, -0.0016),
                   'G': (1300, 0.0106, -0.0004), 'H': (1150, 0.0084, 0.0010), 'I': (1300, 0.0104, -0.0030), 'J': (1000, 0.0078, -0.0018), 'K': (1400, 0.0112, -0.0020), 'L': (1150, 0.0104, -0.0052), 'M': (1400, 0.0118, -0.0066), 'N': (1200, 0.0104, -0.0040), **{c: t['brows'] for c, t in TOONS.items()}}[cid]
    a, b, c = M['brow0'], M['brow1'], M['brow2']
    b = 0.5 * (a + c) + (b - 0.5 * (a + c)) * [1, 1, 0.36 if cid in FINE else 0.62]             # a flatter arch than the base's: hers is high
    b = b + [0.10 * (c[0] - a[0]), 0.0, 0.0008 * k]; a = a - [0, 0, 0.0055 * k]; c = c + (c - b) * 0.04 + [0, 0, 0.0018 * k]
    out = []
    for sd in (1, -1):
        raise_ = up * k + (0.0018 * k if sd > 0 else 0)
        s = rng.beta(1.45, 1.25, per)
        path = lambda s: ((1 - s) ** 2)[:, None] * a + (2 * s * (1 - s))[:, None] * (2 * b - 0.5 * (a + c)) + (s ** 2)[:, None] * c + np.array([0, 0, 1.0]) * raise_
        ctr = path(s)
        wid = th * k * np.interp(s, [0, 0.12, 0.5, 0.8, 1], [0.46, 0.84, 0.92, 0.60, 0.18])
        v = np.clip(rng.normal(0, 0.45, per), -1, 1)
        pt = ctr + np.array([0, 0, 1.0]) * (v * wid)[:, None]
        pt[:, 0] *= sd
        r, n = project(H, pt)
        # Inner hairs stand up, the rest sweep outward; upper ones lean down and lower ones up, meeting in the middle.
        tang = unit(path(np.minimum(s + 0.02, 1.0)) - path(np.maximum(s - 0.02, 0)))
        tang[:, 0] *= sd
        g = np.interp(s, [0, 0.10, 0.28, 1], [0.95, 0.70, 0.20, 0.0])[:, None]
        d = tang + np.array([0, 0, 1.0]) * (g - 0.42 * v[:, None] * (1 - np.minimum(g, 1))) + rng.normal(0, 0.10, (per, 3))
        d = unit(d - (d * n).sum(1)[:, None] * n)
        L = k * np.interp(s, [0, 0.2, 0.7, 1], [0.0075, 0.0105, 0.0095, 0.0060]) * rng.uniform(0.65, 1.15, per) * (1 - 0.35 * np.abs(v))
        u = np.linspace(0, 1, 10)[None, :, None]
        P = r[:, None] + d[:, None] * L[:, None, None] * u + n[:, None] * (L[:, None, None] * (0.32 * u - 0.24 * u ** 2)) + np.array([0, 0, -1.0]) * (L[:, None, None] * 0.12 * u ** 2)
        out.append(P)
    P = H.skin.out(np.concatenate(out), 0.0003 * k)
    t = np.repeat(np.linspace(0, 1, 10, dtype=F)[None], len(P), 0)
    return P.astype(F), taper(t, 0.000105 * k, 0.00002 * k) * rng.uniform(0.70, 1.15, len(P)).astype(F)[:, None]


def lid_rim(H, sd):
    """The edge of the eye's opening, by angle round the gaze: (angles, points)."""
    e = H.eye * [sd, 1, 1]
    q = H.skin.v - e
    d = np.linalg.norm(q, axis=1)
    m = (d < 1.16 * H.R) & (d > 0.97 * H.R) & (q[:, 1] < 0)
    q, v, d = q[m], H.skin.v[m], d[m]
    th = np.arccos(np.clip(-q[:, 1] / d, -1, 1)); al = np.degrees(np.arctan2(q[:, 2], q[:, 0] * sd)) % 360     # 0 = outer corner
    A = np.arange(0, 360, 3.0); P = np.zeros((len(A), 3))
    for i, a in enumerate(A):
        w = np.abs((al - a + 180) % 360 - 180) < 3.0
        j = np.nonzero(w)[0]
        j = j[np.argsort(th[j])[:3]]
        P[i] = v[j].mean(0) if len(j) else np.nan
    for c in range(3):
        P[:, c] = ndi.gaussian_filter1d(np.interp(A, A[~np.isnan(P[:, c])], P[~np.isnan(P[:, c]), c]), 1.2, mode='wrap')
    return A, P


def lashes(H, cid, rng):
    R = H.R
    groups = []
    for sd in (1, -1):
        e = H.eye * [sd, 1, 1]
        A, P = lid_rim(H, sd)
        for lo, hi, n, L0, up, r in ((12, 168, 170, 0.30 if (real(cid) or cid in FINE) else 0.23, 1, 1.0), (205, 345, 64, 0.12 if (real(cid) or cid in FINE) else 0.085, -1, 0.5)):
            a = np.sort(rng.uniform(lo, hi, n)); a = a + rng.normal(0, 1.2, n)
            p = np.stack([np.interp(a, A, P[:, c]) for c in range(3)], 1)
            o = unit(p - e)
            p = p + o * R * 0.012 + rng.normal(0, 0.006 * R, (n, 3))
            s = (a - lo) / (hi - lo) if up > 0 else (hi - a) / (hi - lo)              # 0 at the outer corner
            L = L0 * R * np.interp(s, [0, 0.25, 0.6, 1], [1.0, 1.05, 0.85, 0.45]) * rng.uniform(0.70, 1.1, n)
            side = np.interp(s, [0, 0.5, 1], [0.85, 0.15, -0.45]) * sd
            d0 = unit(np.stack([side, np.full(n, -1.0), np.full(n, 0.10 * up)], 1) + rng.normal(0, 0.07, (n, 3)))
            u = np.linspace(0, 1, 12)
            pts = np.zeros((n, 12, 3)); pts[:, 0] = p; d = d0
            for i in range(1, 12):
                d = unit(d + np.array([0, 0, 1.0]) * up * (0.17 if up > 0 else 0.10) + np.stack([side, 0 * side, 0 * side], 1) * 0.02)
                pts[:, i] = pts[:, i - 1] + d * (L / 11)[:, None]
            # Lashes gather in small tapering tufts.
            tuft = (np.arange(n) // (4 if up > 0 else 3)); w = np.bincount(tuft); m_ = np.stack([np.bincount(tuft, pts[:, -1, c]) / w for c in range(3)], 1)[tuft]
            pts = pts + (m_ - pts[:, -1])[:, None] * (0.62 * u[None, :, None] ** 1.4)
            t = np.repeat(u[None].astype(F), n, 0)
            groups.append((pts.astype(F), taper(t, (0.0042 if (real(cid) or cid in FINE) else 0.0027) * R * r, 0.0002 * R, 1.0)))
    return np.concatenate([g[0] for g in groups]), np.concatenate([g[1] for g in groups])


def beard(H, cid, rng, dens=1.0):
    """A light beard or stubble: thickest on chin, jaw and lip, thinning to nothing at the cheek line and neck."""
    k, M = H.k, H.M
    n, Lr, r0 = {'A': (15000, (0.0018, 0.0032), 0.000072), 'B': (30000, (0.0040, 0.0085), 0.000080), 'C': (22000, (0.0022, 0.0042), 0.000072),
                'D': (12000, (0.0014, 0.0026), 0.000068), 'E': (25000, (0.0030, 0.0056), 0.000074), 'F': (21000, (0.0024, 0.0046), 0.000076),
                'G': (13000, (0.0014, 0.0026), 0.000070), 'H': (17000, (0.0042, 0.0085), 0.000080), 'I': (26000, (0.0026, 0.0052), 0.000078), 'J': (15000, (0.0018, 0.0034), 0.000072), 'K': (34000, (0.0055, 0.0110), 0.000082),
                'L': (14000, (0.0014, 0.0026), 0.000064), 'M': (32000, (0.0036, 0.0074), 0.000074), 'N': (20000, (0.0022, 0.0042), 0.000070), **{c: t['beard'][:3] for c, t in TOONS.items()}}[cid]
    kind = TOONS[cid]['beard'][3] if cid in TOON else {'H': 'goatee'}.get(cid)
    n = int(n * dens)
    e, mo, co, ch, un, no = M['earhole'], M['mouth'], M['corner'], M['chin'], M['under'], M['nose']
    # The cheek line, from the sideburn down to the moustache's end, by distance forward.
    ys = np.array([no[1], co[1] - 0.004 * k, co[1] + 0.030 * k, e[1] - 0.056 * k, e[1] - 0.044 * k, e[1] - 0.012 * k])
    zs = np.array([mo[2] + 0.024 * k, co[2] + 0.010 * k, co[2] + 0.004 * k, co[2] + 0.022 * k, e[2] + 0.012 * k, e[2] + 0.030 * k])
    o = np.argsort(ys)

    def w(v):
        x, y, z = np.abs(v[:, 0]), v[:, 1], v[:, 2]
        up = np.interp(y, ys[o], zs[o])
        cheek = ss(0.004 * k, -0.018 * k, z - up)
        t = np.clip((y - un[1]) / (e[1] - un[1]), 0, 1)
        nl = un[2] - 0.012 * k + (e[2] - 0.050 * k - un[2]) * t ** 1.7
        neck = ss(nl - 0.010 * k, nl + 0.012 * k, z)
        back = ss(e[1] + 0.004 * k, e[1] - 0.022 * k, y + 0.12 * (z - e[2]))
        jaw = cheek * neck * back
        # Moustache: between nose and lip, to just past the corners.
        mz = (z - (mo[2] + 0.013 * k + 0.10 * x)) / (0.0085 * k)
        mus = np.exp(-0.5 * mz ** 4) * ss(co[0] + 0.012 * k, co[0] - 0.004 * k, x) * (y < co[1] + 0.02 * k) * (0.45 + 0.55 * ss(0, 0.006 * k, x))
        if cid in TOON:      # broad and combed out: fullest beside the middle, thinning to points past the corners of the mouth
            X = co[0] + TOONS[cid].get('mus', (0.009, 0.0074))[0] * k; s_ = np.clip(x / X, 0, 1.3); q_ = np.minimum(s_, 1) ** 2
            zc = (mo[2] + 0.0135 * k) * (1 - q_) + (co[2] + 0.0030 * k) * q_
            hw = k * (TOONS[cid].get('mus', (0.009, 0.0074))[1] * np.sqrt(np.maximum(1 - s_, 0)) + 0.0014)
            mus = np.exp(-0.5 * ((z - zc) / hw) ** 4) * ss(1.06, 0.90, s_) * (y < co[1] + 0.02 * k) * (0.40 + 0.60 * ss(0, 0.005 * k, x))
        # Bare patches: beside the soul patch, and thinner on the cheeks.
        bare = np.exp(-0.5 * (((x - 0.021 * k) / (0.009 * k)) ** 2 + ((z - (mo[2] - 0.022 * k)) / (0.008 * k)) ** 2)) * (y < co[1])
        chin = np.exp(-0.5 * ((x / (0.030 * k)) ** 2 + ((z - ch[2] + 0.004 * k) / (0.022 * k)) ** 2))
        soul = 0.8 * np.exp(-0.5 * ((x / (0.010 * k)) ** 2 + ((z - (mo[2] - 0.019 * k)) / (0.008 * k)) ** 2)) * (y < co[1])
        a = np.maximum.reduce([jaw * (0.55 + 0.45 * chin) * (1 - {'F': 0.30, 'B': 0.35, 'K': 0.20, 'I': 0.45}.get(cid, 0.70) * bare), 0.95 * mus, soul * jaw.max()])
        if kind == 'moustache':      # a real moustache over a shadow
            a = np.maximum(0.16 * a, 1.5 * mus)
        if kind == 'goatee':       # his own beard, as on the site: a moustache and the chin, the jaw only shadowed
            pt = np.exp(-0.5 * ((x / (0.020 * k)) ** 4 + ((z - ch[2] + 0.002 * k) / (0.020 * k)) ** 4)) * (y < co[1] + 0.02 * k)
            a = np.maximum.reduce([(0.10 if cid in TOON else 0.16) * jaw, (1.3 if cid in TOON else 1.0) * mus, pt, soul])
        off = ss(1.00, 1.14, H.skin.lips)      # off the lips; closer up to the lower one where the base leaves a wide bare rim
        if cid in 'BFGHIJK' + TOON:
            off = np.where(z < mo[2] - 0.004 * k, ss(*{'F': (0.70, 0.90)}.get(cid, (0.86, 1.0)), H.skin.lips), off)
        return a * off * (H.skin.ear < 0.5)
    r, nn = sample_roots(H, rng, n, w)
    wv = w(H.skin.v)
    ww = wv[H.skin.tree.query(r)[1]]
    L = rng.uniform(*Lr, n) * k * ((0.16 + 0.84 * np.minimum(ww, 1)) if cid in TOON and kind in ('moustache', 'goatee') else 0.45 + 0.55 * ww)
    d = np.stack([0.35 * np.sign(r[:, 0]) * ss(0.0, 0.02 * k, np.abs(r[:, 0])) * (r[:, 2] > mo[2]), np.full(n, 0.10), np.full(n, -1.0)], 1) + rng.normal(0, 0.30, (n, 3))
    if cid in TOON:      # the moustache's hairs are combed to the sides, and kept off the mouth
        top_ = ((r[:, 2] > mo[2] + 0.002 * k) & (np.abs(r[:, 0]) < co[0] + 0.012 * k) & (r[:, 1] < co[1] + 0.02 * k)).astype(float)
        d = d + np.stack([np.sign(r[:, 0]) * (0.35 + 0.9 * ss(0.0, 0.012 * k, np.abs(r[:, 0]))), 0 * L, 0 * L], 1) * top_[:, None]
        L = L * (1 - {'full': 0.45}.get(kind, 0.0) * top_)
    d = unit(d - (d * nn).sum(1)[:, None] * nn)
    lift = rng.uniform(0.35, 0.9, n)[:, None]
    dd = unit(d + nn * lift)
    side = np.cross(dd, nn) * rng.normal(0, 0.30, n)[:, None]
    u = np.linspace(0, 1, 8)[None, :, None]
    P = r[:, None] + (dd[:, None] * u + d[:, None] * 0.35 * u ** 2 + side[:, None] * u ** 2) * L[:, None, None]
    P = H.skin.out(P, 0.00005 * k, 1)
    P[:, 0] = r
    t = np.repeat(np.linspace(0, 1, 8, dtype=F)[None], n, 0)
    return P.astype(F), taper(t, r0 * k, 0.000022 * k, 1.8) * rng.uniform(0.75, 1.2, n).astype(F)[:, None], wv.astype(F)


def fuzz(H, cid, rng, dens=1.0):
    """The fine pale down every face has: seen only where light rakes the edge of the cheek, forehead and ears."""
    k, M = H.k, H.M
    n = int(26000 * dens)

    def w(v):
        q = np.abs(v[:, 0])
        z = ss(M['under'][2] - 0.02 * k, M['under'][2] + 0.01 * k, v[:, 2]) * (H.above(v) < 0.004 * k)
        de = np.linalg.norm(np.stack([q, v[:, 1], v[:, 2]], 1) - H.eye, axis=1)
        return z * ss(1.35 * H.R, 1.7 * H.R, de) * ss(1.0, 1.4, H.skin.lips) * (v[:, 1] < M['ear'][1] + 0.03 * k) + 1e-9
    r, nn = sample_roots(H, rng, n, lambda v: w(v))
    d = np.array([0, 0.5, -1.0]) + rng.normal(0, 0.35, (n, 3)); d = unit(d - (d * nn).sum(1)[:, None] * nn)
    L = rng.uniform(0.0012, 0.0030, n)[:, None, None] * k
    u = np.linspace(0, 1, 5)[None, :, None]
    P = r[:, None] + (nn[:, None] * 0.6 * u + d[:, None] * (0.5 * u + 0.4 * u ** 2)) * L
    t = np.repeat(np.linspace(0, 1, 5, dtype=F)[None], n, 0)
    return P.astype(F), taper(t, 0.000020 * k, 0.000008 * k)


def main():
    a = sys.argv[1:]
    dens = 0.35 if '--fast' in a else 1.0
    for cid in [x for x in a if len(x) == 1 and x in 'ABCDEF' + FACES + TOON] or 'ABCDEF':
        rng = np.random.default_rng(7)
        H = Head(cid)
        g, tint = grow_scalp(H, cid, rng, dens)
        g['brows'] = brows(H, cid, rng)
        g['lashes'] = lashes(H, cid, rng)
        P, r, shade = beard(H, cid, rng, 1.0)
        g['beard'] = (P, r)
        g['fuzz'] = fuzz(H, cid, rng, dens)
        out = {'scalp': tint, 'shade': shade}
        for sd, nm in ((1, 'rimL'), (-1, 'rimR')):
            out[nm] = lid_rim(H, sd)[1]
        for n, (P, r) in g.items():
            out[n + '_p'], out[n + '_r'] = P, r
        np.savez(os.path.join(D, cid, 'hair.npz'), **out)
        print(cid, 'k %.3f' % H.k, {n: x[0].shape[:2] for n, x in g.items()})


if __name__ == '__main__':
    main()
