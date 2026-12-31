"""His hands: every finger bends at its own three joints, the thumb at its base, knuckle and end.

A finger is bent along its own middle line, so it keeps its thickness at any bend (a plain bone rig pinches it).
Angles in degrees, bending toward the palm; a pose is
  dict(index=(knuckle, middle, end, spread), middle=..., ring=..., little=..., thumb=(in, across, knuckle, end))
thumb `in`: toward the side of the hand; `across`: in front of the palm."""
import os
import sys

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import body as B

FING = ('index', 'middle', 'ring', 'little')
KNUCKLE, WEB = 0.100, 0.134          # from the wrist, in the hand's own size
PART = (0.44, 0.75)                  # where a finger's middle and end joints are, of its length from the knuckle
TH = dict(base=(0.036, 0.026), knuckle=0.44, end=0.72)
P = dict(
    rest=dict(index=(15, 24, 10, -1), middle=(22, 32, 13, 0), ring=(27, 37, 15, 1), little=(30, 38, 15, 3), thumb=(18, 14, 8, 10)),
    flat=dict(index=(0, 0, 0, 0), middle=(0, 0, 0, 0), ring=(0, 0, 0, 0), little=(0, 0, 0, 0), thumb=(0, 0, 0, 0)),
    open=dict(index=(-6, 8, 4, 5), middle=(0, 10, 5, 1), ring=(5, 14, 7, -3), little=(6, 18, 9, -9), thumb=(-14, 4, -4, -6)),
    push=dict(index=(10, 16, 10, 0), middle=(58, 66, 34, 0), ring=(66, 76, 38, 0), little=(70, 80, 40, 0), thumb=(18, 34, 20, 22)),
    chin=dict(index=(34, 34, 18, 2), middle=(52, 54, 28, 0), ring=(62, 66, 34, 0), little=(66, 70, 36, 0), thumb=(-10, 22, 6, 8)),
    point=dict(index=(4, 6, 4, 0), middle=(64, 82, 40, 0), ring=(70, 86, 42, 0), little=(72, 86, 42, 0), thumb=(26, 40, 26, 24)),
    fist=dict(index=(72, 84, 44, 0), middle=(76, 88, 46, 0), ring=(78, 88, 46, 0), little=(78, 88, 46, 0), thumb=(12, 54, 20, 34)),
    hold=dict(index=(34, 40, 20, 0), middle=(38, 44, 22, 0), ring=(40, 46, 22, 0), little=(42, 46, 22, 2), thumb=(-4, 26, 8, 10)),
    pocket=dict(index=(8, 14, 8, 3), middle=(11, 17, 9, 0), ring=(14, 20, 10, -1), little=(16, 22, 10, -3), thumb=(-8, 30, 10, 12)),
    inpocket=dict(index=(20, 44, 24, 0), middle=(22, 46, 26, 0), ring=(24, 48, 26, 0), little=(26, 50, 28, 0), thumb=(14, 18, 6, 8)),      # (loosely curled: the fingers rest on the outside of the thigh, no further)
    slip=dict(index=(6, 10, 5, 0), middle=(8, 12, 6, 0), ring=(9, 13, 6, 0), little=(11, 14, 7, 0), thumb=(-6, 10, 2, 4)),      # (flat, to slide into a pocket)
    stride=dict(index=(28, 37, 18, 0), middle=(34, 45, 21, 0), ring=(37, 48, 22, 1), little=(38, 48, 22, 3), thumb=(17, 24, 12, 13)),      # (half closed, as a hand is that swings beside a man who walks)
    walk=dict(index=(18, 24, 12, 0), middle=(24, 32, 16, 0), ring=(27, 35, 17, 2), little=(28, 36, 17, 5), thumb=(18, 14, 8, 10)),
)


def mix(a, b, t):
    return {k: tuple(np.array(a[k], float) * (1 - t) + np.array(b[k], float) * t) for k in a}


def vec(p):
    """A pose as 20 numbers, for blending over time."""
    return np.concatenate([np.array(p[k], float) for k in (*FING, 'thumb')])


def ss(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def bent(t, h, turns, grid=160):
    """Points at `t` along a line and `h` off it, after the line turns by (where, angle, over what length). Returns (along, off, angle)."""
    lo, hi = min(t.min(), -0.02) - 1e-4, t.max() + 1e-4
    g = np.linspace(lo, hi, grid); G = sum(a * ss(c - r, c + r, g) for c, a, r in turns); d = g[1] - g[0]
    U = np.concatenate([[0], np.cumsum((np.cos(G[1:]) + np.cos(G[:-1])) / 2)]) * d; Z = np.concatenate([[0], np.cumsum((np.sin(G[1:]) + np.sin(G[:-1])) / 2)]) * d
    u0, z0 = np.interp(0, g, U), np.interp(0, g, Z); gg = np.interp(t, g, G)
    return np.interp(t, g, U) - u0 - h * np.sin(gg), np.interp(t, g, Z) - z0 + h * np.cos(gg), gg


class Hand:
    """One hand of the body in figure.npz. shape(pose) gives its points (self.idx of the body) in the stance's place."""

    def __init__(self, fig, i):
        s = B.FIG['D']['thick']['hand']; self.s = s; nm = [str(x) for x in fig['names']]; sd = 'LR'[i]; W = fig['W']
        V = fig['seq'][-1].astype(float); self.idx = np.nonzero(W[:, nm.index('hand.' + sd)] > 0.03)[0]; self.wr = wr = fig['J_wrist'][i].astype(float)
        a = B.unit(fig['J_tip'][i] - wr); core = np.nonzero(W[:, nm.index('hand.' + sd)] > 0.5)[0]; p = (V[core] - wr) / s
        _, _, Vt = np.linalg.svd(p - p.mean(0), full_matrices=False); l = B.unit(Vt[1] - a * (Vt[1] @ a)); n = np.cross(a, l); u = p @ a
        if abs((p @ l).min()) > (p @ l).max():
            l = -l
        if np.median((p @ n)[u > 0.85 * u.max()]) < np.median((p @ n)[(u > 0.5 * u.max()) & (u < 0.62 * u.max())]):
            n = -n
        self.F = np.stack([l, a, n])                 # across toward the thumb, along, toward the palm
        q = (V[self.idx] - wr) / s @ self.F.T; self.q = q; x, u, z = q.T
        # which points are whose
        cut, (tx, ty), (wx, wy) = B.HAND['S']; ln = x - wx - 0.42 * (u - wy); th = np.where(u > wy, ln > 0, (x > tx - 0.004) & (u > ty - 0.03))
        li, ls, lt = fig['li'], fig['ls'], fig['lt']; nx = np.concatenate([li[1:], li[:1]]); nx[ls + lt - 1] = li[ls]; at = np.full(len(V), -1); at[self.idx] = np.arange(len(self.idx))
        e = np.stack([at[li], at[nx]], 1); e = e[(e >= 0).all(1)]; self.e = np.concatenate([e, e[:, ::-1]]); self.deg = np.maximum(np.bincount(self.e[:, 0], minlength=len(q)), 1).astype(float)
        far = (u > cut) & ~th; ef = e[far[e].all(1)]; _, lab = connected_components(coo_matrix((np.ones(len(ef)), ef.T), shape=(len(q),) * 2), directed=False)
        fs = sorted([c for c in np.unique(lab[far]) if (lab == c).sum() > 12], key=lambda c: -x[lab == c].mean()); assert len(fs) == 4
        self.fing = []
        for c in fs:
            m = lab == c; b = q[m]; lo = b[u[m] < cut + 0.022].mean(0); hi = b[u[m] > u[m].max() - 0.034].mean(0); d = B.unit(hi - lo); k = lo + d * ((KNUCKLE - lo[1]) / d[1])
            nz = B.unit(np.array([0, 0, 1.0]) - d * d[2]); sx = np.cross(d, nz); sx = sx * np.sign(sx[0]); L = ((b - k) @ d).max()
            self.fing.append(dict(m=m, k=k, d=d, n=nz, x=sx, L=L, T=2 * np.abs((b - k) @ nz).mean()))
        # in the palm a point follows the fingers beside it
        cx = np.array([f['k'][0] for f in self.fing]); w = np.exp(-((x[:, None] - cx) / 0.0125) ** 2) + 1e-9; w /= w.sum(1, keepdims=True); w[th] = 0
        for j, f in enumerate(self.fing):
            w[f['m']] = np.eye(4)[j]
        self.w = w; self.th = th
        # the thumb
        b0 = np.array([TH['base'][0], TH['base'][1], 0.0]); m = th & (u > 0.075); r = np.linalg.norm(q[m] - b0, axis=1); tip = q[m][r > r.max() - 0.012].mean(0); mid = q[m][(r < r.max() * 0.72)].mean(0)
        d = B.unit(tip - mid); b0 = mid - d * ((mid - b0) @ d); nt = B.unit(np.array([-0.78, 0.20, 0.60])); nt = B.unit(nt - d * (nt @ d)); r = (q - b0) @ d
        self.tb = dict(k=b0, d=d, n=nt, x=np.cross(d, nt), L=r[th].max(), r=r)
        self.tw = np.where(u > wy, np.where(th, 1.0, 0.0), ss(-0.018, 0.022, x - wx + 0.10 * (u - wy)) * ss(0.012, 0.050, r)); self.tw = np.where(th & (u > wy), 1.0, self.tw)
        for _ in range(6):      # (the ball of the thumb is soft)
            av = np.bincount(self.e[:, 0], self.tw[self.e[:, 1]], len(q)) / self.deg; self.tw = np.where(u > wy + 0.004, self.tw, 0.5 * self.tw + 0.5 * av)
        self.even = np.exp(-((u - 0.112) / 0.022) ** 2) * ~th + 0.8 * np.exp(-(np.hypot(x - wx, u - wy) / 0.022) ** 2)

    def shape(self, pose):
        """The hand's points in this pose, where the stance has them. pose: a dict as above, or its 20 numbers."""
        pv = vec(pose) if isinstance(pose, dict) else np.asarray(pose, float); q = self.q; dv = np.zeros_like(q)
        for j, f in enumerate(self.fing):
            a1, a2, a3, sp = np.radians(pv[4 * j:4 * j + 4]); on = self.w[:, j] > 1e-3; p = q[on] - f['k']; t, h, y = p @ f['d'], p @ f['n'], p @ f['x']; L = f['L']; r = 0.0115
            U, Z, g = bent(t, h, [(0.004, a1, 0.019), (PART[0] * L, a2, r), (PART[1] * L, a3, r * 0.9)])
            w = ss(-0.012, 0.020, t); c, s_ = np.cos(sp * w), np.sin(sp * w); U, y = U * c - y * s_, U * s_ + y * c
            dv[on] += self.w[on, j:j + 1] * (f['d'] * U[:, None] + f['n'] * Z[:, None] + f['x'] * y[:, None] - p)
        T = self.tb; ain, ac, k1, k2 = np.radians(pv[16:20]); on = self.tw > 1e-3; p = q[on] - T['k']; t, h, y = p @ T['d'], p @ T['n'], p @ T['x']; L = T['L']
        U, Z, g = bent(t, h, [(TH['knuckle'] * L, k1, 0.014), (TH['end'] * L, k2, 0.011)]); p2 = T['d'] * U[:, None] + T['n'] * Z[:, None] + T['x'] * y[:, None]
        for ax, an in ((np.array([0, 0, 1.0]), ain), (np.array([0, 1.0, 0]), -ac)):      # in beside the hand; across in front of the palm
            p2 = p2 * np.cos(an) + np.cross(ax, p2) * np.sin(an) + np.outer(p2 @ ax, ax) * (1 - np.cos(an))
        dv[on] = dv[on] * (1 - self.tw[on, None]) + self.tw[on, None] * (p2 - p)
        for _ in range(5):
            av = np.stack([np.bincount(self.e[:, 0], dv[self.e[:, 1], c], len(q)) for c in range(3)], 1) / self.deg[:, None]; dv += 0.6 * self.even[:, None] * (av - dv)
        return self.wr + (q + dv) @ self.F * self.s

    def tip(self, pose, f):
        """The end of finger f (0 index .. 3 little, 4 thumb): the middle of its pad, and the way it points."""
        v = self.shape(pose); T = self.tb if f == 4 else self.fing[f]; m = (self.tw > 0.99) if f == 4 else T['m']
        t = (self.q - T['k']) @ T['d']; e = m & (t > T['L'] - 0.022); b = m & (t < T['L'] - 0.022) & (t > T['L'] - 0.044)
        return v[e].mean(0), B.unit(v[e].mean(0) - v[b].mean(0))
