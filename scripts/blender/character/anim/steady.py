"""Hair that holds still. A strand is thinner than a pixel, so every frame is drawn from a slightly different handful of them, and they
shimmer. Here each frame is averaged with its neighbours along the way every strand really moved between them (known from the act), so
the shimmer goes and nothing blurs.

  python steady.py <frames dir> <act>_wear <out dir> [--range 1-300] [--jobs 6] [--loop 150]      --loop: after so many pictures it starts again, so the first and the last are neighbours"""
import json, time
import os
import sys
from multiprocessing import Pool

import cv2
import numpy as np
from numba import njit

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from stage import *

WEIGHT = {-2: 0.6, -1: 0.85, 1: 0.85, 2: 0.6}
STRANDS, TIED = ('curls', 'shorts', 'fly'), ('beard', 'brows', 'lashes')


@njit(cache=True, fastmath=True)
def faces(P, A, tri, kind, zb, F, K):
    """Triangles, nearest first: P (x, y, 1/depth), A what is carried across them."""
    H, W = zb.shape; m = A.shape[1]
    for k in range(len(tri)):
        i, j, l = tri[k]; y0 = max(0, int(np.ceil(min(P[i, 1], P[j, 1], P[l, 1])))); y1 = min(H - 1, int(np.floor(max(P[i, 1], P[j, 1], P[l, 1])))); x0 = max(0, int(np.ceil(min(P[i, 0], P[j, 0], P[l, 0])))); x1 = min(W - 1, int(np.floor(max(P[i, 0], P[j, 0], P[l, 0])))); a = (P[j, 0] - P[i, 0]) * (P[l, 1] - P[i, 1]) - (P[l, 0] - P[i, 0]) * (P[j, 1] - P[i, 1])
        if abs(a) < 1e-9:
            continue
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                u = ((P[j, 0] - x) * (P[l, 1] - y) - (P[l, 0] - x) * (P[j, 1] - y)) / a; v = ((P[l, 0] - x) * (P[i, 1] - y) - (P[i, 0] - x) * (P[l, 1] - y)) / a; w = 1 - u - v
                if u < 0 or v < 0 or w < 0:
                    continue
                z = u * P[i, 2] + v * P[j, 2] + w * P[l, 2]
                if z > zb[y, x]:
                    zb[y, x] = z; K[y, x] = kind
                    for c in range(m):
                        F[y, x, c] = u * A[i, c] + v * A[j, c] + w * A[l, c]


@njit(cache=True, fastmath=True)
def points(P, A, kind, zb, F, K):
    """Strands, point by point, a pixel and a half wide."""
    H, W = zb.shape; m = A.shape[1]
    for i in range(len(P)):
        cx, cy = int(round(P[i, 0])), int(round(P[i, 1])); z = P[i, 2] * 1.0008      # (hair lies on what it grows from)
        for y in range(max(0, cy - 1), min(H, cy + 2)):
            for x in range(max(0, cx - 1), min(W, cx + 2)):
                if (x - P[i, 0]) ** 2 + (y - P[i, 1]) ** 2 < 1.3 and z > zb[y, x]:
                    zb[y, x] = z; K[y, x] = kind
                    for c in range(m):
                        F[y, x, c] = A[i, c]


class Way:
    """Where everything of him is on the picture, frame by frame."""
    def __init__(self, path, size=None):
        self.info = json.load(open(os.path.join(path, 'wear.json'))); self.sc = {k: v for k, v in np.load(os.path.join(path, 'scene.npz')).items()}; self.W, self.H = size or (int(x) for x in self.sc['size']); look = Look(Rig()); z = look.z; ld = lambda n: np.load(os.path.join(path, n + '.npy'), mmap_mode='r')
        tri = lambda q: np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]]).astype(np.int64); self.soft = {n: (ld(n), tri(look.parts[n]['q'])) for n in self.info['mesh'] if n in look.parts}; self.kind = {n: 3 if n in ('sweater', 'hem', 'cuff0', 'cuff1', 'crew', 'trousers') else 2 for n in self.soft}
        self.hair = {n: (z[n + '/v'].astype(np.float32).reshape(-1, 64 if n != 'shorts' else 14, 3)[::1 if n == 'fly' else 2].reshape(-1, 3), np.load(os.path.join(path, n + '.mat.npy')).astype(np.float32)) for n in STRANDS}; self.tied = {n: tuple(np.load(os.path.join(path, f'{n}.{k}.npy')) for k in 'tul') for n in TIED}; self.surf = {}
        self.stiff = {n: (z[n + '/v'].astype(np.float32), tri(quads(z, n)), np.load(os.path.join(path, n + '.mat.npy')).astype(np.float32)) for n in self.info['move'] if n.startswith('glasses') and 'lens' not in n}; self.lens = {n: (z[n + '/v'].astype(np.float32), tri(quads(z, n)), np.load(os.path.join(path, n + '.mat.npy')).astype(np.float32)) for n in self.info['move'] if n.startswith('glasseslens')}; self.F = self.info['frames']; ax = self.sc.get('axis', (0.5, 0.5)); self.mid = float(ax[0]) * self.W, float(ax[1]) * self.H      # where the camera looks straight ahead

    def eye(self, f):
        loc, at = self.sc['cam'][f], self.sc['cam_at'][f]; z = unit(at - loc); x = unit(np.cross(z, [0, 0, 1.0])); y = np.cross(x, z); return loc.astype(np.float32), np.stack([x, y, z]).astype(np.float32), float(self.sc['lens']) / 24 * self.H

    def seen(self, p, f):
        loc, R, k = self.eye(f); q = (p - loc) @ R.T; return np.stack([self.mid[0] - 0.5 + k * q[:, 0] / q[:, 2], self.mid[1] - 0.5 - k * q[:, 1] / q[:, 2], 1 / q[:, 2]], 1).astype(np.float32)

    def strands(self, n, f):
        if f not in self.surf:
            self.surf = {k: v for k, v in self.surf.items() if abs(k - f) < 6}; self.surf[f] = np.concatenate([self.soft[m][0][f] for m in self.info['surf']])
        s = self.surf[f]; t, u, l = self.tied[n]; a, b, c = s[t[:, 0]], s[t[:, 1]], s[t[:, 2]]; e = unit(b - a); m = unit(np.cross(e, c - a)); R = np.stack([e, np.cross(m, e), m], -1); return ((a * u[:, :1] + b * u[:, 1:2] + c * u[:, 2:])[:, None] + np.einsum('sij,skj->ski', R, l)).reshape(-1, 3).astype(np.float32)

    def flow(self, f, others):
        """Per pixel: what is there (1 hair, 2 skin, 3 cloth, 4 glass) and where it is in the other frames."""
        zb = np.zeros((self.H, self.W), np.float32); F = np.zeros((self.H, self.W, 2 * len(others)), np.float32); K = np.zeros((self.H, self.W), np.int64); aff = lambda v, M: v @ M[:3, :3].T + M[:3, 3]

        def both(at):
            P = self.seen(at(f), f); return P, np.concatenate([self.seen(at(g), g)[:, :2] - P[:, :2] for g in others], 1)
        for n, (x, t) in self.soft.items():
            P, A = both(lambda g: np.asarray(x[g])); faces(P, A, t, self.kind[n], zb, F, K)
        for v, t, M in self.stiff.values():
            P, A = both(lambda g: aff(v, M[g])); faces(P, A, t, 2, zb, F, K)
        for n, (v, M) in self.hair.items():
            P, A = both(lambda g: aff(v, M[g])); points(P, A, 1, zb, F, K)
        for n in TIED:
            P, A = both(lambda g: self.strands(n, g)); points(P, A, 1, zb, F, K)
        for v, t, M in self.lens.values():
            P, A = both(lambda g: aff(v, M[g])); z2 = zb.copy(); F2 = F.copy(); K2 = K.copy(); faces(P, A, t, 4, z2, F2, K2); K[K2 == 4] = 4
        return K, F


def spread(F, m, r):
    """The movement carried a little past the edge of what moves, so its soft edge goes with it."""
    w = m.astype(np.float32); k = (2 * r + 1, 2 * r + 1); d = cv2.GaussianBlur(w, k, r / 2); n = cv2.GaussianBlur(F * w[..., None], k, r / 2); n = n[..., None] if n.ndim == 2 else n; return np.where(m[..., None], F, n / np.maximum(d, 1e-6)[..., None]), d > 1e-4


def read(path):
    """A picture; tried again for a while when it can't be opened, as Windows holds a file that was only just written (its virus check)."""
    for wait in (0.2, 0.5, 1, 2, 4, 0):
        im = cv2.imread(path, cv2.IMREAD_UNCHANGED)
        if im is not None:
            return im
        time.sleep(wait)
    raise OSError(f'cannot read {path}')


def picture(path):
    """A frame; one with a see-through ground comes with its colours already weighted by how solid it is, or its edges would drag dark fringes along."""
    im = read(path).astype(np.float32); return im if im.shape[2] == 3 else np.concatenate([im[..., :3] * im[..., 3:] / 255, im[..., 3:]], 2)


def one(a):
    src, wear_, out, f, loop = a; global WAY
    if 'WAY' not in globals():
        WAY = Way(wear_, read(os.path.join(src, f'f_{f + 1:04d}.png')).shape[1::-1])
    cv2.setNumThreads(1); w = WAY; rd = lambda g: picture(os.path.join(src, f'f_{g + 1:04d}.png')); near = [(d, (f + d) % loop if loop else f + d) for d in WEIGHT]; near = [(d, g) for d, g in near if 0 <= g < w.F and os.path.exists(os.path.join(src, f'f_{g + 1:04d}.png'))]; others = [g for _, g in near]
    if not near:      # (a picture on its own)
        os.makedirs(out, exist_ok=True); cv2.imwrite(os.path.join(out, f'f_{f + 1:04d}.png'), read(os.path.join(src, f'f_{f + 1:04d}.png'))); return f, np.nan, 0
    I0 = rd(f).astype(np.float32); K, F = w.flow(f, others); hair = K == 1; F2, on = spread(F, hair, 3); F2 = np.dstack([cv2.medianBlur(F2[..., c].astype(np.float32), 5) for c in range(F2.shape[-1])]); gy, gx = np.mgrid[0:w.H, 0:w.W].astype(np.float32); on &= (K == 0) | hair
    mean, sd = cv2.blur(I0, (7, 7)), None; sd = np.sqrt(np.maximum(cv2.blur(I0 * I0, (7, 7)) - mean * mean, 0)); lo, hi = mean - 2.0 * sd - 3, mean + 2.0 * sd + 3; tot, acc, N = np.ones((w.H, w.W, 1), np.float32), I0.copy(), {}
    for i, (d, g) in enumerate(near):
        J = cv2.remap(rd(g).astype(np.float32), gx + F2[..., 2 * i], gy + F2[..., 2 * i + 1], cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REPLICATE); N[d] = J; v = sum(np.maximum(cv2.blur(x * x, (9, 9)) - cv2.blur(x, (9, 9)) ** 2, 0) for x in (F2[..., 2 * i], F2[..., 2 * i + 1])); ok = (WEIGHT[d] / (1 + (v / 0.30 ** 2) ** 2))[..., None];      # (where strands at different depths part, each frame stands for itself)
        acc += ok * np.clip(J, lo, hi); tot += ok
    soft = cv2.GaussianBlur((on | hair).astype(np.float32), (0, 0), 0.8)[..., None] * (on | hair)[..., None]; O = I0 + soft * (acc / tot - I0); O = O if O.shape[2] == 3 else np.concatenate([O[..., :3] * 255 / np.maximum(O[..., 3:], 1), O[..., 3:]], 2); os.makedirs(out, exist_ok=True); cv2.imwrite(os.path.join(out, f'f_{f + 1:04d}.png'), np.clip(np.round(O), 0, 255).astype(np.uint8))
    return f, (float(np.abs(I0 - (N[-1] + N[1]) / 2).mean(-1)[hair].mean()) if -1 in N and 1 in N else np.nan), int(hair.sum())


def shimmer(a):
    """What still changes from frame to frame once the movement is followed, per kind of thing, by the size of the patch that changes."""
    src, wear_, f = a; global WAY
    if 'WAY' not in globals():
        WAY = Way(wear_)
    cv2.setNumThreads(1); w = WAY; g = lambda x: cv2.cvtColor(cv2.imread(os.path.join(src, f'f_{x + 1:04d}.png')), cv2.COLOR_BGR2GRAY).astype(np.float32); K, F = w.flow(f, [f - 1, f + 1]); gy, gx = np.mgrid[0:w.H, 0:w.W].astype(np.float32); e = g(f) - 0.5 * sum(cv2.remap(g(x), gx + F[..., 2 * i], gy + F[..., 2 * i + 1], cv2.INTER_LANCZOS4) for i, x in enumerate((f - 1, f + 1))); r = []
    for k in (1, 2, 3):
        m = cv2.erode((K == k).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0; r += [float(np.abs(x)[m].mean()) if m.any() else np.nan for x in (e, cv2.GaussianBlur(e, (0, 0), 2.0))]
    return r


if __name__ == '__main__':
    a = sys.argv[1:]; opt = lambda k, d: a[a.index(k) + 1] if k in a else d; jobs = int(opt('--jobs', 6))
    if a[0] == 'measure':      # python steady.py measure <frames dir> <act>_wear f1,f2,...
        with Pool(jobs) as p:
            r = np.array(p.map(shimmer, [(a[1], a[2], int(x) - 1) for x in a[3].split(',')], chunksize=1)); print('SHIMMER hair %.2f (patches %.2f)  skin %.2f (%.2f)  cloth %.2f (%.2f)' % tuple(np.nanmean(r, 0)))
        sys.exit()
    n = json.load(open(os.path.join(a[1], 'wear.json')))['frames']; lo, hi = (int(x) for x in opt('--range', f'1-{n}').split('-'))
    with Pool(jobs) as p:
        r = p.map(one, [(a[0], a[1], a[2], f, int(opt('--loop', 0))) for f in range(lo - 1, hi) if os.path.exists(os.path.join(a[0], f'f_{f + 1:04d}.png'))], chunksize=8)
    print('STEADY', len(r), 'frames; shimmer in the hair before %.2f' % np.nanmean([x[1] for x in r]))
