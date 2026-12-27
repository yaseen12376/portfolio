"""His face, made to act: every expression is a mix of these channels (0..1 unless said), all at once and per side where a face does that.

  blinkL/R    the lids close round the eyeball        lid       both upper lids up (+) or down (-), as the eyes look up and down
  wideL/R     upper lid raised                        squintL/R lower lid and cheek up
  browInL/R   inner end of the brow up (- down)       browOutL/R outer end up (- down)      knit   brows together
  smileL/R    corner of the mouth out and up          open      the jaw drops (1 = 9 degrees)
  teeth       upper lip lifts off the teeth           press     lips pressed together       pout / oh   lips forward / round
  side        the mouth to his left (+) or right (-)  frown     corners down                puff   cheeks

Face(cid).shape(dict) moves the head's 4,118 points; .hold(points) ties hair, brows, tear lines to the skin under them."""
import json
import os
import sys

import numpy as np
from scipy.spatial import cKDTree

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hands import ss
import body as B

D = B.D
CH = ['blinkL', 'blinkR', 'lid', 'wideL', 'wideR', 'squintL', 'squintR', 'browInL', 'browInR', 'browOutL', 'browOutR', 'knit', 'smileL', 'smileR', 'open', 'teeth', 'press', 'pout', 'oh', 'side', 'frown', 'puff']
CI = {c: i for i, c in enumerate(CH)}
E = dict(      # the expressions he uses
    rest={},
    small=dict(smileL=0.62, smileR=0.46, squintL=0.26, squintR=0.22, browOutL=0.20, browInL=0.08),
    grin=dict(smileL=0.98, smileR=0.90, open=0.40, teeth=0.80, squintL=0.62, squintR=0.56, browInL=0.18, browInR=0.12, browOutL=0.30, browOutR=0.22),
    surprise=dict(wideL=0.95, wideR=0.95, browInL=1.00, browInR=0.92, browOutL=0.95, browOutR=0.85, open=0.52, oh=0.92),
    think=dict(browInL=-0.50, browInR=0.20, browOutL=-0.15, browOutR=0.80, knit=0.55, press=0.55, side=-0.75, frown=0.30, squintL=0.38, squintR=0.12, lid=-0.10),
    doubt=dict(browInL=-0.85, browOutL=-0.60, browInR=0.85, browOutR=1.20, knit=0.35, side=0.95, frown=0.70, press=0.45, squintL=0.62, squintR=0.05, wideR=0.35),
    focus=dict(browInL=-1.00, browInR=-1.00, browOutL=-0.30, browOutR=-0.30, knit=1.10, squintL=0.80, squintR=0.80, press=0.60, frown=0.60, lid=-0.90),
    notice=dict(wideL=0.45, wideR=0.45, browInL=0.60, browInR=0.52, browOutL=0.75, browOutR=0.62, smileL=0.40, smileR=0.30),
    over=dict(browInL=0.10, browOutL=0.35, browInR=0.40, browOutR=0.75, smileL=0.55, smileR=0.20, lid=0.25, squintL=0.15),
    warm=dict(smileL=0.85, smileR=0.70, squintL=0.42, squintR=0.38, browOutL=0.30, browOutR=0.18, browInL=0.20, browInR=0.14),
    blink=dict(blinkL=1, blinkR=1),
)


def vec(d):
    v = np.zeros(len(CH))
    for k, x in d.items():
        v[CI[k]] = x
    return v


class Lids:
    """The eye's opening as seen from the middle of the ball: how high each lid's edge is, at every direction across."""

    def __init__(self, c, R, rim):
        self.c, self.R = c, R; A = np.arange(0, 360, 3.0); q = (rim - c) * [np.sign(c[0]), 1, 1]; r = np.linalg.norm(q, axis=1); az, el = np.arctan2(q[:, 0], -q[:, 1]), np.arcsin(q[:, 2] / r); self.az0, self.az1 = az.min(), az.max()
        i, j = np.argmin(az), np.argmax(az); g = np.linspace(az.min(), az.max(), 60); up, lo = [], []
        for x in g:      # the outline cut at x: its highest and lowest crossing
            s = np.nonzero((az - x) * (np.roll(az, -1) - x) <= 0)[0]; y = [el[k] + (x - az[k]) / (np.roll(az, -1)[k] - az[k] + 1e-12) * (np.roll(el, -1)[k] - el[k]) for k in s]; y = [v for v in y if abs(v) < 1.4]; up.append(max(y)); lo.append(min(y))
        up, lo = np.array(up), np.array(lo)
        for _ in range(6):
            up[1:-1] = 0.5 * up[1:-1] + 0.25 * (up[:-2] + up[2:]); lo[1:-1] = 0.5 * lo[1:-1] + 0.25 * (lo[:-2] + lo[2:])
        self.g, self.up, self.lo = g, up, lo

    def move(self, p, blink, lid, squint, part=None):
        """p (n, 3) near the eye. part: 'up' or 'low' for what is fixed to a lid's edge. Returns the points moved and how far each was turned (radians)."""
        sg = np.sign(self.c[0]); q = (p - self.c) * [sg, 1, 1]; r = np.maximum(np.linalg.norm(q, axis=1), 1e-9); az, el = np.arctan2(q[:, 0], -q[:, 1]), np.arcsin(np.clip(q[:, 2] / r, -1, 1)); R = self.R
        up, lo = np.interp(az, self.g, self.up), np.interp(az, self.g, self.lo); gap = up - lo; mid = (self.up + self.lo).mean() / 2
        shut = lo + 0.13 * gap; at = np.clip((az - self.az0) / (self.az1 - self.az0), 0, 1); shut = shut - 0.05 * np.sin(np.pi * at)      # where they meet: low, and hanging a little
        near = 1 - ss(1.25, 1.75, r / R); edge = ss(self.az0 - 0.22, self.az0 + 0.02, az) * (1 - ss(self.az1 - 0.02, self.az1 + 0.22, az))
        du = blink * (shut + 0.012 - up) + (1 - blink) * lid * np.sin(np.pi * np.clip(at, 0.02, 0.98)) ** 0.6; dl = blink * (shut - lo) + (1 - blink) * squint * 0.29 * gap * np.sin(np.pi * np.clip(at, 0.02, 0.98)) ** 0.6
        top = el > (up + lo) / 2 if part is None else np.full(len(p), part == 'up')
        wu = 1 - ss(0.02, 0.70, el - up); wl = 1 - ss(0.02, 0.62, lo - el); wu, wl = (np.ones_like(wu), np.ones_like(wl)) if part else (wu, wl)
        d = np.where(top, du * wu, dl * wl) * near * edge; full = np.where(top, wu * blink, wl * blink) * near * edge
        r2 = np.where(part is not None, r, r + (np.minimum(r, 1.075 * R) - r) * full * 0.9); r2 = np.where((r < 1.6 * R) & (d != 0), np.maximum(r2, np.minimum(r, 1.012 * R)), r2)
        e2 = el + d; o = np.stack([np.sin(az) * np.cos(e2), -np.cos(az) * np.cos(e2), np.sin(e2)], 1) * r2[:, None]
        return np.where(np.abs(d)[:, None] > 1e-7, self.c + o * [sg, 1, 1], p), d


class Face:
    def __init__(self, cid='P'):
        z = np.load(os.path.join(D, cid, 'body.npz')); self.v = v = z['v'].astype(float); self.n = len(v); ring = z['lips'].astype(float); li, ls, lt = z['li'].astype(int), z['ls'].astype(int), z['lt'].astype(int)
        mk = json.load(open(os.path.join(D, cid, 'eyes.json'))); self.M = M = {k: np.array(p) for k, p in mk['marks'].items()}; e, R = np.array(mk['eye']), mk['R']; self.e, self.R = e, R
        h = np.load(os.path.join(D, cid, 'hair.npz')); self.lids = [Lids(e * [s, 1, 1], R, h['rim' + n].astype(float)) for s, n in ((1, 'L'), (-1, 'R'))]
        nx = np.concatenate([li[1:], li[:1]]); nx[ls + lt - 1] = li[ls]; self.edge = np.concatenate([np.stack([li, nx], 1), np.stack([nx, li], 1)]); self.deg = np.maximum(np.bincount(self.edge[:, 0], minlength=self.n), 1)
        fn = np.add.reduceat(np.cross(v[li], v[nx]), ls); N = np.stack([np.bincount(li, np.repeat(fn[:, c], lt), self.n) for c in range(3)], 1); self.N = N = N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)
        self.tri = np.concatenate([np.stack([li[ls], li[ls + k], li[ls + np.minimum(k + 1, lt - 1)]], 1)[lt > k + 1] for k in range(1, 3)])
        # The line where the lips meet, from corner to corner.
        c = M['corner']; box = (np.abs(v[:, 0]) < 0.05) & (np.abs(v[:, 2] - 0.648) < 0.03) & (v[:, 1] < -0.10); inner = box & (ring < 0.5); xs = np.linspace(-0.032, 0.032, 33); lz, ly = [], []
        for x in xs:
            m = inner & (np.abs(v[:, 0] - x) < 0.004) & (v[:, 1] < v[inner & (np.abs(v[:, 0] - x) < 0.004), 1].min() + 0.006); lz.append(np.median(v[m, 2])); ly.append(v[m, 1].min())
        fz, fy = np.polyfit(xs, lz, 4), np.polyfit(xs, ly, 2); self.line = lambda x: np.polyval(fz, np.clip(x, -0.036, 0.036)); self.front = lambda x: np.polyval(fy, np.clip(x, -0.04, 0.04))
        # Which side of the mouth: 1 the lower lip and jaw, 0 the upper. Inside, by the way the skin faces.
        bag = (ring < 1.0) & (np.abs(v[:, 0]) < 0.06) & (v[:, 2] > 0.585) & (v[:, 2] < 0.715) & (v[:, 1] < -0.03) & (np.hypot(v[:, 0] / 0.042, 0) < 1.3); inside = bag & (v[:, 1] > self.front(v[:, 0]) + 0.004)
        # (counted along the mesh from the skin above the lips and from the skin below them, so it holds where the lips touch)
        z_ = v[:, 2] - self.line(v[:, 0]); fr = (v[:, 1] < -0.12) & ~inside & (np.abs(v[:, 0]) < 0.030); near = (np.abs(v[:, 0]) < 0.052) & (v[:, 1] < -0.02) & (v[:, 2] > 0.60) & (v[:, 2] < 0.72)
        from scipy.sparse import csr_matrix
        from scipy.sparse.csgraph import dijkstra
        ed = self.edge[near[self.edge].all(1)]; G = csr_matrix((np.ones(len(ed)), ed.T), shape=(self.n,) * 2); hop = [dijkstra(G, indices=np.nonzero(m)[0], min_only=True, unweighted=True) for m in (fr & (z_ > 0.010) & (z_ < 0.017), fr & (z_ < -0.010) & (z_ > -0.020))]
        far_ = np.minimum(hop[0], 60) / np.maximum(np.minimum(hop[0], 60) + np.minimum(hop[1], 60), 1e-9); part = ss(0.34, 0.66, far_); mouth = bag | ((np.abs(z_) < 0.013) & (np.abs(v[:, 0]) < 0.040) & (v[:, 1] < -0.10))
        low = np.where(mouth & near, part, 1 - ss(-0.0012, 0.0012, z_)); tw = self.twins(); m = (v[:, 0] > 0) & near & (tw >= 0); low[m] = low[tw[m]]; self.bag = inside      # (his right half counts well; on his left the count ran round the corner, and that corner never opened)
        # The jaw: everything below the mouth, less and less toward the ears, the cheeks and the neck.
        hinge = np.array([0, M['earhole'][1] - 0.012, M['earhole'][2] - 0.018]); self.hinge = hinge; ax = np.abs(v[:, 0])
        rim_z = np.interp(v[:, 1], [M['corner'][1] - 0.02, hinge[1]], [self.line(0.034), hinge[2] + 0.004]); up = v[:, 2] - rim_z; out = np.where(ax > 0.034, 1 - ss(-0.050, 0.022, up), low)
        t = ss(0.020, 0.050, ax); jaw = out * t + low * (1 - t); back = 1 - ss(hinge[1] - 0.075, hinge[1] - 0.005, v[:, 1]); u = M['under']; neck = 1 - ss(0.0, 0.062, (u[2] + 0.004 + 0.20 * (v[:, 1] - u[1]).clip(-1, 0)) - v[:, 2]) ; under = np.where(v[:, 1] > u[1] - 0.012, neck, 1.0)
        jaw = jaw * back * np.where(v[:, 2] < u[2] + 0.02, under, 1.0); jaw = np.where(inside, low * (1 - ss(-0.10, -0.045, v[:, 1])), jaw); soft = ~(bag & (ring < 1.0)) & ~((np.abs(z_) < 0.010) & (ax < 0.034) & (v[:, 1] < -0.12))
        self.jaw = self.smooth(jaw[:, None], 10, soft)[:, 0]; self.low = low; self.ring = ring; self.zl = z_
        self.face = (v[:, 1] < -0.02) & (v[:, 2] > 0.55); self.lipset()

    def smooth(self, x, it, where=None, lam=0.5):
        w = lam if where is None else (lam * where)[:, None]
        for _ in range(it):
            x = x + w * (np.stack([np.bincount(self.edge[:, 0], x[self.edge[:, 1], c], self.n) for c in range(x.shape[1])], 1) / self.deg[:, None] - x)
        return x

    def twins(self):
        """Every point's partner on the other half of the face, followed along the mesh (-1: none)."""
        v = self.v; d, j = cKDTree(v).query(v * [-1, 1, 1]); tw = np.where((d < 1e-6) & (j[j] == np.arange(self.n)), j, -1); nb = [[] for _ in range(self.n)]
        for a, b in self.edge:
            nb[a].append(b)
        nb = [set(x) for x in nb]; todo = [i for i in range(self.n) if tw[i] >= 0]
        while todo:
            new = []
            for i in todo:
                for k in nb[i]:
                    if tw[k] >= 0:
                        continue
                    known = [tw[q] for q in nb[k] if tw[q] >= 0]; c = set.intersection(*(nb[q] for q in known)); c = [q for q in c if tw[q] < 0 or q == k]
                    if c and (len(known) > 1 or len(c) == 1):
                        q = min(c, key=lambda q: np.linalg.norm(v[q] - v[k] * [-1, 1, 1])); tw[k] = q; tw[q] = k; new += [k, q]
            todo = new
        return tw

    def lipset(self):
        """The lips as a drawn curve: where each lip point sits along it, and how the skin round them follows (a sheet that bends as little as it can)."""
        from scipy.sparse import coo_matrix, diags
        from scipy.sparse.linalg import splu
        v, r = self.v, self.ring; near = (np.abs(v[:, 0]) < 0.05) & (v[:, 1] < -0.10) & (np.abs(self.zl) < 0.022); lip = near & (r > 0.1) & (r <= 1.02); self.lip = np.nonzero(lip)[0]; k = self.lip; rr = np.round(r[k] * 5) / 5; c = self.M['corner']; self.cx = cx = abs(c[0])
        xm = np.array([np.abs(v[k[rr == q], 0]).max() for q in rr]); self.t = np.clip(v[k, 0] / np.maximum(xm, 1e-6), -1, 1); self.lo = self.low[k]
        a = np.abs(self.t); y0 = np.polyfit(np.abs(v[k, 0][rr <= 0.4]), v[k, 1][rr <= 0.4], 3); self.rest = np.stack([self.t * cx, np.polyval(y0, a * cx), self.line(self.t * cx)], 1); self.off = v[k] - self.rest
        # the skin that follows: from the lips out to the cheeks, the nose and the chin, which stay
        mid = np.array([0, -0.15, 0.648]); q = (v - mid) / [0.078, 0.085, 0.068]; free = (np.linalg.norm(q, axis=1) < 1) & ~((v[:, 2] > 0.6715) & (np.abs(v[:, 0]) < 0.021) & (v[:, 1] < -0.13)); free[k] = False; self.free = np.nonzero(free)[0]
        e = self.edge; A = coo_matrix((np.ones(len(e)), e.T), shape=(self.n,) * 2).tocsr(); L = diags(np.ones(self.n)) - diags(1 / self.deg) @ A; Q = (L.T @ L).tocsc(); f = self.free; self.sheet = -splu(Q[f][:, f].tocsc()).solve(Q[f][:, k].toarray())
        # the face's own surface in front, to slide along
        s = (v[:, 1] < -0.06) & ~self.bag & (np.abs(v[:, 0]) < 0.075) & (np.abs(v[:, 2] - 0.655) < 0.045) & ((r > 1.3)); from scipy.interpolate import RBFInterpolator
        self.skin = RBFInterpolator(v[s][:, [0, 2]], v[s, 1], neighbors=24, smoothing=1e-7)

    def lips(self, a, jaw):
        """Where the lip points go: the curve of each lip for these channels, their thickness laid back on it."""
        t, u, lo, cx, c = self.t, np.abs(self.t), self.lo, self.cx, self.M['corner']; sm = 0.5 * (a['smileL'] + a['smileR']); side = ss(-0.35, 0.35, t); s = a['smileL'] * side + a['smileR'] * (1 - side); op, T_ = a['open'], a['teeth'] * min(1.0, a['open'] / 0.12 + 0.25); B2, B3 = u ** 2.0, u ** 3.2
        # corners: out, up and back along the cheek, into a small dimple; an open mouth draws them in and down a little
        dx = 0.0092 * s - 0.0024 * op * (1 - 0.7 * s); dz = 0.0074 * s - 0.0078 * a['frown'] - 0.0030 * op * (1 - 0.35 * s); dy = np.empty_like(dx)
        for g in (-1, 1):
            m = (t >= 0) if g > 0 else (t < 0); x_, z_ = cx + dx[m], c[2] + dz[m]; w = self.skin(np.stack([g * x_, z_], 1)) - self.skin(np.array([[g * cx, c[2]]])); dy[m] = w + 0.0016 * s[m]
        D = np.stack([np.sign(t) * dx * (0.55 * u + 0.45 * B2), 0.0034 * sm * (1 - B2) + dy * B2, dz * B2 - 0.0006 * sm * (1 - B2)], 1)
        # the upper lip lifts off the teeth in one clean arc; the lower one hangs from the jaw in a round bow
        up = np.zeros_like(D); up[:, 2] = (0.0058 * T_ + 0.0007 * op) * (1 - u ** 2.6); up[:, 1] = 0.0012 * T_ * (1 - B2); m0 = np.array([[0, self.rest[:, 1].min(), self.line(0.0)]]); drop = (jaw(m0) - m0)[0]; dn = drop * (1 - B3)[:, None]; dn[:, 2] -= 0.0012 * T_ * (1 - B3); dn[:, 1] *= 0.75
        P = self.rest + D + up * (1 - lo)[:, None] + dn * lo[:, None]
        thin = 1 - 0.26 * sm - 0.10 * T_ * (1 - lo) - 0.42 * a['press'] + 0.10 * a['pout']; o = self.off * np.stack([np.ones_like(thin), np.full_like(thin, 1 - 0.20 * sm - 0.35 * a['press']), thin], 1); o[:, 1] += 0.0022 * a['press'] * (1 - B2)
        P[:, 0] *= 1 - 0.24 * a['pout']; P[:, 1] -= 0.0070 * a['pout'] * (1 - B2); P[:, 0] += 0.0068 * a['side']; P[:, 2] += 0.0026 * abs(a['side']) * np.sign(a['side']) * t
        if a['oh'] > 0:      # a round mouth
            h = 0.30 + 0.70 * op / 0.6; th = t * np.pi / 2; zc = self.line(0.0) + 0.0008 + 0.45 * drop[2]; R_ = np.stack([0.0138 * np.sin(th), self.rest[:, 1].min() - 0.0016 + 0.0075 * u ** 2, zc + np.where(lo > 0.5, -1.0, 1.0) * np.cos(th) * 0.0112 * h], 1); o = o * (1 - 0.22 * a['oh']); w = ss(0, 1, a['oh']) ; P = P * (1 - w) + R_ * w
        return P + o

    def g(self, c, r):
        """A soft bump about c, r wide each way."""
        return np.exp(-(((self.v - c) / r) ** 2).sum(1))

    def shape(self, ch):
        ch = vec(ch) if isinstance(ch, dict) else np.asarray(ch, float); a = {k: float(ch[i]) for k, i in CI.items()}; v, M = self.v, self.M; d = np.zeros_like(v); X, front = v[:, 0], (v[:, 1] < -0.05)
        for sg, S, ln in ((1, 'L', self.lids[0]), (-1, 'R', self.lids[1])):
            m = np.array([sg, 1, 1.0]); on = ss(-0.012, 0.012, X * sg)[:, None]
            # brows: the skin slides over the bone, up and a little back, down and forward
            bi, bo, kn = a['browIn' + S], a['browOut' + S], a['knit']; b0, b1, b2 = M['brow0'] * m, M['brow1'] * m, M['brow2'] * m
            wi, wo = self.g(b0 + [0.004 * sg, 0, 0.002], [0.026, 0.05, 0.026]), self.g((0.55 * b1 + 0.45 * b2) + [0, 0, 0.004], [0.034, 0.06, 0.028]); lim = ss(self.e[2] + 0.030, self.e[2] + 0.062, v[:, 2])
            d += on * (wi * lim)[:, None] * (np.array([0, 0.003, 0.0205]) * bi if bi > 0 else np.array([0, 0.0020, 0.0135]) * bi) + on * (wo * lim)[:, None] * (np.array([0, 0.0040, 0.0200]) * bo if bo > 0 else np.array([0, 0.0016, 0.0105]) * bo)
            d += on * (wi * lim)[:, None] * np.array([-0.0072 * sg, -0.0016, -0.0020]) * kn
            # the smile: the corner goes out, up and back round the teeth; the cheek is pushed up over it
            s = a['smile' + S]; c = M['corner'] * m; ck = self.g(c + [0.022 * sg, 0.010, 0.026], [0.024, 0.040, 0.021]); fold = self.g(c + [0.017 * sg, 0.006, 0.006], [0.0075, 0.030, 0.016])
            d += on * s * (ck[:, None] * np.array([0.0036 * sg, -0.0076, 0.0084]) + fold[:, None] * np.array([0.0, 0.0024, 0.0]))
            sq = min(1.2, a['squint' + S] + 0.42 * s); d += on * sq * self.g(self.e * m + [0.004 * sg, -0.030, -0.050], [0.032, 0.040, 0.016])[:, None] * np.array([0, -0.0030, 0.0050])
            d += on * a['puff'] * self.g(c + [0.026 * sg, 0.020, 0.006], [0.022, 0.035, 0.024])[:, None] * np.array([0.006 * sg, -0.004, 0])
        # the jaw, on its hinge below the ear; then the lips onto their curves, and the skin between with them
        an = np.radians(9.0) * a['open']; c_, s_ = np.cos(an), np.sin(an)

        def jaw(p):
            q = p - self.hinge; return np.stack([q[:, 0], q[:, 1] * c_ - q[:, 2] * s_, q[:, 1] * s_ + q[:, 2] * c_], 1) + self.hinge
        d = d + self.jaw[:, None] * (jaw(v + d) - (v + d)); e = self.lips(a, jaw) - (v + d)[self.lip]; d[self.lip] += e; d[self.free] += self.sheet @ e
        o = v + d
        # the lids, last: round the ball
        for S, ln in zip('LR', self.lids):
            m = np.linalg.norm(v - ln.c, axis=1) < 1.8 * self.R; w = a['wide' + S]; s = min(1.25, a['squint' + S] + 0.42 * a['smile' + S]); p, turned = ln.move(v[m], a['blink' + S], 0.15 * w + 0.30 * a['lid'] - 0.05 * s, s); o[m] += p - v[m]
        return o

    # ---- what is tied to the skin
    def hold(self, roots):
        """Ties points to the nearest place on the skin: (corners, shares)."""
        c = self.v[self.tri].mean(1); _, near = cKDTree(c).query(roots, k=8); A, B_, C_ = (self.v[self.tri[near][..., k]] for k in range(3)); p = roots[:, None]; ab, ac = B_ - A, C_ - A; n = np.cross(ab, ac); nn = np.maximum((n * n).sum(-1), 1e-18); w = p - A
        g = (np.cross(ab, w) * n).sum(-1) / nn; b = (np.cross(w, ac) * n).sum(-1) / nn; u = np.stack([1 - b - g, b, g], -1); u = np.clip(u, 0, 1); u /= u.sum(-1, keepdims=True); f = (A * u[..., :1] + B_ * u[..., 1:2] + C_ * u[..., 2:]); k = np.argmin(((f - p) ** 2).sum(-1), 1); i = np.arange(len(roots))
        return self.tri[near[i, k]], u[i, k]

    def turns(self, o):
        """How the skin round each point has turned from rest (points, 3, 3), smoothed: hair leans with the skin it grows from."""
        a, b = self.edge.T; e0, e1 = self.v[b] - self.v[a], o[b] - o[a]; K = np.stack([np.bincount(a, e1[:, i] * e0[:, j], self.n) for i in range(3) for j in range(3)], 1) + 1e-9 * np.eye(3).ravel()
        n1 = self.N; K = K + (np.einsum('ni,nj->nij', self.normal(o), n1) * np.bincount(a, (e0 ** 2).sum(1), self.n)[:, None, None]).reshape(-1, 9); K = self.smooth(K, 2).reshape(-1, 3, 3); U, _, Vt = np.linalg.svd(K); s = np.sign(np.linalg.det(U @ Vt)); U[:, :, 2] *= s[:, None]; return U @ Vt

    def normal(self, o):
        t = self.tri; n = np.cross(o[t[:, 1]] - o[t[:, 0]], o[t[:, 2]] - o[t[:, 0]]); N = np.stack([np.bincount(t.ravel(), np.repeat(n[:, c], 3), self.n) for c in range(3)], 1); return N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)

    def teeth(self):
        """The free jaw model, fitted: [(name, points, faces, moves with the jaw)]."""
        z = np.load(os.path.join(D, 'base', 'Jaw_-_Stylized_.npz')); v = z['v'].astype(float); li, ls, lt = z['li'].astype(int), z['ls'].astype(int), z['lt'].astype(int)
        from scipy.sparse import coo_matrix
        from scipy.sparse.csgraph import connected_components
        nx = np.concatenate([li[1:], li[:1]]); nx[ls + lt - 1] = li[ls]; k, lab = connected_components(coo_matrix((np.ones(len(li)), (li, nx)), shape=(len(v),) * 2), directed=False); q = np.stack([li[ls + np.minimum(j, lt - 1)] for j in range(4)], 1); s = 1.02
        o = np.array([2.0084, -0.051, 0.9655]); to = np.array([0, self.front(0.0) + 0.0125, self.line(0.0) - 0.0012]); w = (v - o) * [s, s * 1.0, s] + to; out = {}
        for c in range(k):
            m = lab == c; zc = v[m, 2].mean(); n = m.sum(); nm = 'tongue' if n == 310 else ('gumU' if zc > 0.975 else 'gumD') if n == 986 else ('teethU' if v[m, 2].max() > 0.980 else 'teethD'); out.setdefault(nm, []).append(c)
        r = []
        for nm, cs in out.items():
            m = np.isin(lab, cs); at = np.full(len(v), -1); at[m] = np.arange(m.sum()); p = w[m].copy(); p[:, 0] *= 1.07; p[:, 2] += 6.0 * p[:, 0] ** 2      # both rows rise to the sides, as the smile does
            if nm in ('teethD', 'gumD'):
                p += [0, 0.0045, -0.0072]      # the lower row behind the lower lip: seen only when he shouts
            r.append((nm, p, at[q[m[q[:, 0]]]], nm in ('teethD', 'gumD', 'tongue')))
        return r

    def jawed(self, p, open_, oh=0.0, low=False):
        """Teeth and tongue: on the jaw's hinge; behind a narrowed mouth they draw back and out of sight."""
        p = p * [1 - 0.35 * oh, 1, 1] + np.array([0, 0.017, -0.010 if low else 0]) * oh; an = np.radians(9.0) * open_; q = p - self.hinge; c, s = np.cos(an), np.sin(an); return np.stack([q[..., 0], q[..., 1] * c - q[..., 2] * s, q[..., 1] * s + q[..., 2] * c], -1) + self.hinge
