"""The sweater's ribbed band where he sits: it slides up his front and lies on his lap.

Standing, the band goes with his hips like a hoop (stage.py), and hides where the jeans begin. Sitting, his thighs come up through that hoop: so there it is cloth, sewn on
below the sweater's edge as rows of a sheet, drawn to its place only where nothing is in the way, and the ribs are laid on the sheet afterwards (cloth.py: dress)."""
import os
import sys

import numpy as np
from scipy.ndimage import gaussian_filter1d

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from act import *

ROWS, RIB = 6, 0.0062      # the sheet's rows, and how far its middle stays off the denim


def sits(p):
    """How far his thighs are up from hanging, degrees, through an act."""
    v = np.stack([p[:, IX['shin.' + s]] - p[:, IX['thigh.' + s]] for s in 'LR'], 1); return float(np.median(np.degrees(np.arccos(np.clip(-unit(v)[..., 2], -1, 1)))))


class Band:
    """The band as a sheet under the sweater's edge (loop), and its ribs on it."""

    def __init__(self, hem, v, q, loop):
        P = hem.reshape(-1, 896, 3); c = v[loop].mean(0); ang = lambda x: np.arctan2(x[..., 0] - c[0], c[1] - x[..., 1]); o = np.argsort(ang(v[loop])); self.loop = L = loop[o]; self.n = n = len(v); m = len(L); al = ang(v[L]); low = P[P[..., 2].argmin(0), np.arange(896)]; col = ang(P[0]); s = np.argsort(col)
        E = np.stack([np.interp(al, col[s], low[s, k], period=2 * np.pi) for k in range(3)], 1); w = np.arange(1, ROWS + 1) / ROWS; self.v = (v[L][None] + (E - v[L])[None] * w[:, None, None]).reshape(-1, 3); g = np.concatenate([L[None], n + np.arange(ROWS * m).reshape(ROWS, m)]); self.grid = g
        a, b, d, e = g[:-1], np.roll(g, -1, 1)[:-1], np.roll(g, -1, 1)[1:], g[1:]; Q = np.stack([a, e, d, b], -1).reshape(-1, 4); V = np.concatenate([v, self.v]); N = np.cross(V[Q[:, 2]] - V[Q[:, 0]], V[Q[:, 3]] - V[Q[:, 1]]); out = V[Q].mean(1) - c; Q = Q if (N[:, :2] * out[:, :2]).sum() > 0 else Q[:, ::-1]; self.q = np.concatenate([q, Q])
        # each point of the ribs: where on the sheet, and how it stands off it there
        X = P.reshape(-1, 3); u = np.interp((ang(X) - al[0]) % (2 * np.pi), np.r_[al - al[0], 2 * np.pi], np.arange(m + 1)) % m; i = np.floor(u).astype(int) % m; fu = u - np.floor(u); A = v[L][i] * (1 - fu)[:, None] + v[L][(i + 1) % m] * fu[:, None]; B = E[i] * (1 - fu)[:, None] + E[(i + 1) % m] * fu[:, None]; ax = B - A; t = ((X - A) * ax).sum(1) / (ax ** 2).sum(1) * ROWS
        self.i, self.fu, self.k = i, fu, np.clip(np.floor(t).astype(int), 0, ROWS - 1); self.ft = t - self.k; S, F = self.sheet(V[g][None]); self.off = np.einsum('pji,pj->pi', F[0], X - S[0])

    def sheet(self, G):
        """Where each point of the ribs is on the sheet, and the sheet's own ways there (frames, points, 3, 3)."""
        m = G.shape[2]; i, j, k = self.i, (self.i + 1) % m, self.k; fu, ft = self.fu[None, :, None], self.ft[None, :, None]; mix = lambda H: (H[:, k, i] * (1 - fu) + H[:, k, j] * fu) * (1 - ft) + (H[:, k + 1, i] * (1 - fu) + H[:, k + 1, j] * fu) * ft; r = np.roll(G, -1, 2) - np.roll(G, 1, 2); d = np.gradient(G, axis=1)
        e1 = unit(mix(r)); e2 = mix(d); e2 = unit(e2 - e1 * (e1 * e2).sum(-1, keepdims=True)); return mix(G), np.stack([e1, e2, np.cross(e1, e2)], -1)

    def ribs(self, Y):
        """Y: the sweater with its sheet (frames, points, 3)."""
        G = Y[:, self.grid].astype(float); G = gaussian_filter1d(G, 1.7, axis=2, mode='wrap');      # (ribs are stiff along the band: it waves, it does not crumple)
        out = np.empty((len(Y), len(self.off), 3), np.float32)
        for f in range(0, len(Y), 40):
            S, F = self.sheet(G[f:f + 40]); out[f:f + 40] = S + np.einsum('fpij,pj->fpi', F, self.off)
        return out
