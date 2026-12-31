"""A cuff is sewn to its sleeve. The sleeve is cloth of its own and the cuff goes with the hand, so a quick bend of the wrist opens a gap that shows the inside of the
sleeve, or pulls the sleeve up past the cuff's edge, which bares his wrist. Where it stands off further than KEEP, or reaches less than LAP over the edge, the sleeve's end goes
after the cuff, and the sleeve above it a little less, up to FAR. Pictures without a gap stay as they are.

  python cuffs.py <act.npz>      corrects <act>_cloth.npz and, if he is dressed already, <act>_wear/sweater.npy; prints the pictures it changed. What was added is kept in <act>_cuffs.npz
  python cuffs.py <act.npz> --more 420-436      once more, for these pictures only, on top of what was done
  python cuffs.py --undo <act.npz>"""
import os
import sys

import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra
from scipy.spatial import cKDTree

from act import *
from stage import Look

KEEP, LAP, FAR, LEAST = 0.0027, 0.0012, 0.045, 0.0015      # m: at rest the sleeve's end lies within 2.5 mm of the cuff; a burst that would move it less than LEAST is left as it is


def sleeves(look):
    """For each cuff: the sleeve's last ring in order, the vertices above it, how much of the ring's movement each takes, from which of the ring, and the cuff's own upper part."""
    S = look.parts['sweater']; v, q = S['v'], S['q']; e = np.sort(np.concatenate([q[:, [i, (i + 1) % q.shape[1]]] for i in range(q.shape[1])]), 1); e = e[e[:, 0] != e[:, 1]]; u, c = np.unique(e, axis=0, return_counts=True); edge = np.unique(u[c == 1])
    w = np.linalg.norm(v[u[:, 0]] - v[u[:, 1]], axis=1); G = coo_matrix((w, (u[:, 0], u[:, 1])), (len(v),) * 2).tocsr(); out = []
    for k in ('cuff0', 'cuff1'):
        m = look.parts[k]['v'].mean(0); r = edge[np.linalg.norm(v[edge] - m, axis=1) < 0.05]; x = v[r] - v[r].mean(0); ax = np.linalg.svd(x)[2][:2]; r = r[np.argsort(np.arctan2(x @ ax[1], x @ ax[0]))]
        d = dijkstra(G, False, r, limit=FAR * 1.2, min_only=True); up = np.nonzero(d < FAR)[0]; near, i = cKDTree(v[r]).query(v[up], k=6); g = np.exp(-(near - near[:, :1]) / 0.006); out.append((r, up, 1 - ss(0, FAR, d[up]), i, g / g.sum(1, keepdims=True), np.nonzero(cKDTree(v[r]).query(look.parts[k]['v'])[0] < 0.013)[0]))
    return out


def edge(look, k, r):
    """The cuff's upper edge: which of its vertices it is, the one nearest to each vertex of the ring, and up(frames): the way up the arm, picture by picture."""
    c = look.parts[k]['v']; m = c.mean(0); x = c - m; axes = np.linalg.svd(x[::7])[2]; ax = axes[np.argmin([np.linalg.norm(x - (x @ a)[:, None] * a, axis=1).std() for a in axes])]; ax = ax * np.sign(ax @ (look.parts['sweater']['v'][r].mean(0) - m))
    h = x @ ax; e = np.nonzero(h > np.quantile(h, 0.97))[0]; near = e[cKDTree(c[e]).query(look.parts['sweater']['v'][r])[1]]; some = np.arange(0, len(c), 23)
    def up(cuff):
        a = cuff[:, some] - cuff[:, some].mean(1, keepdims=True); U, _, W = np.linalg.svd(np.einsum('fki,kj->fij', a, c[some] - c[some].mean(0))); D = np.repeat(np.eye(3)[None], len(a), 0); D[:, 2, 2] = np.linalg.det(U @ W); return np.einsum('fij,j->fi', U @ D @ W, ax)
    return near, up


def tuck(look, pts):
    """The hidden end of each hand, inside the cuff and the sleeve, made slimmer: a quick turn of the arm pushed it out through the wool. What shows of the hand, below the cuff's middle, is left alone."""
    for k, hand in (('cuff0', 'handL'), ('cuff1', 'handR')):
        c = look.parts[k]['v']; m = c.mean(0); v = look.parts[hand]['v']; x = c - m; axes = np.linalg.svd(x[::7])[2]; ax = axes[np.argmin([np.linalg.norm(x - (x @ a)[:, None] * a, axis=1).std() for a in axes])]; ax = ax * np.sign(ax @ (m - v.mean(0)))
        h = (v - m) @ ax; t = 0.5 * ss(0.002, 0.018, h); up = np.nonzero(t > 0)[0]; w = np.array(pts[hand], float); some = np.arange(0, len(c), 23); cuff = np.asarray(pts[k])[:, some].astype(float); mid = cuff.mean(1); a = cuff - mid[:, None]
        U, _, W = np.linalg.svd(np.einsum('fki,kj->fij', a, c[some] - c[some].mean(0))); D = np.repeat(np.eye(3)[None], len(a), 0); D[:, 2, 2] = np.linalg.det(U @ W); way = np.einsum('fij,j->fi', U @ D @ W, ax); d = w[:, up] - mid[:, None]
        side = d - np.einsum('fkj,fj->fk', d, way)[..., None] * way[:, None]; w[:, up] -= side * t[up][None, :, None]; pts[hand] = w.astype(np.float32); print('TUCK', hand, len(up), 'of', len(v), 'vertices, by %.1f mm at most' % (1000 * np.linalg.norm(side * t[up][None, :, None], axis=2).max()))
    return pts


def pull(sweater, cuffs, parts, edges):
    """What is added to the sweater (frames, vertices, 3)."""
    add = np.zeros_like(sweater)
    for (r, up, much, i, g, top), cuff, (rim, way) in zip(parts, cuffs, edges):
        w = way(cuff); rim = cuff[:, rim]; cuff = cuff[:, top]; end = sweater[:, r].astype(float); go = np.zeros_like(end); near = [cKDTree(c) for c in cuff]
        for _ in range(5):      # smoothing leaves a part of the gap: what is left is closed in the next round
            more = np.zeros_like(go)
            for f in range(len(end)):
                d, j = near[f].query(end[f] + go[f]); far = np.maximum(d - KEEP, 0); more[f] = (cuff[f][j] - end[f] - go[f]) * (far / np.maximum(d, 1e-6))[:, None]
            more -= np.maximum(LAP - np.einsum('frk,fk->fr', rim - end - go - more, w), 0)[..., None] * w[:, None]      # (down over the edge again)
            go += gaussian_filter1d(gaussian_filter1d(more, 1.3, axis=1, mode='wrap'), 0.6, axis=0, mode='nearest')
        most = np.linalg.norm(go, axis=2).max(1); soft = np.minimum(1, 1.25 * gaussian_filter1d(ss(0.0002, 0.0007, most), 1.0, mode='nearest')); go *= (soft * (soft > 0.03))[:, None, None]
        on = np.nonzero(np.abs(go).max((1, 2)) > 0)[0]
        for b in np.split(on, np.nonzero(np.diff(on) > 1)[0] + 1):
            if len(b) and np.linalg.norm(go[b], axis=2).max() < LEAST:
                go[b] = 0
        add[:, up] += (np.einsum('vk,fvkc->fvc', g, go[:, i]) * much[None, :, None]).astype(add.dtype)
    return add


if __name__ == '__main__':
    a = os.path.abspath([x for x in sys.argv[1:] if x.endswith('.npz')][0]); o = a[:-4] + '_cuffs.npz'; k = {n: x for n, x in np.load(a[:-4] + '_cloth.npz').items()}; worn = a[:-4] + '_wear/sweater.npy'
    if '--undo' in sys.argv:
        k['sweater'] = k['sweater'] - np.load(o)['add']; os.remove(o)
    else:
        more = sys.argv[sys.argv.index('--more') + 1] if '--more' in sys.argv else None; assert more or not os.path.exists(o), 'done already'; rig = Rig(); look = Look(rig); act = dict(np.load(a)); pts, _ = look.at(act['R'], act['root'], (act['fingersL'], act['fingersR'])); parts = sleeves(look)
        add = pull(k['sweater'], [pts['cuff0'], pts['cuff1']], parts, [edge(look, c, r[0]) for c, r in zip(('cuff0', 'cuff1'), parts)])
        if more:
            x, y = map(int, more.split('-')); add[:x - 1] = 0; add[y:] = 0
        x = 1000 * np.linalg.norm(add, axis=2).max(1); f = np.nonzero(x)[0]
        runs = [g for g in np.split(f, np.nonzero(np.diff(f) > 1)[0] + 1) if len(g)]; gap = lambda w: 1000 * max([cKDTree(pts[c][t]).query(w[t][r[0]])[0].max() for c, r in zip(('cuff0', 'cuff1'), parts) for t in f[::2]] or [0])
        print('CUFFS', os.path.basename(a), len(f), 'of', len(x), 'pictures; gap %.1f, now %.1f mm;' % (gap(k['sweater']), gap(k['sweater'] + add)), 'first, last, moved (mm):', [(int(g[0]) + 1, int(g[-1]) + 1, round(float(x[g].max()), 1)) for g in runs]); k['sweater'] = k['sweater'] + add; np.savez_compressed(o, add=add + (np.load(o)['add'] if more and os.path.exists(o) else 0))
    np.savez(a[:-4] + '_cloth.npz', **k)
    if os.path.exists(worn):
        np.save(worn, np.ascontiguousarray(k['sweater'], np.float32))
