"""Do his trouser legs keep to themselves?  python legs_apart.py <act.npz> [cloth.npz]

Between the two legs, at every height, stands a plane half way between their bones. Cloth of one leg on the far side of it has gone
round, or into, the other leg: that is how hems hook into each other. Two legs that only touch look stuck as well, so the distance
between the two pieces of cloth is measured too, from 85 mm under the crotch down: it should never be under 10 mm."""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from act import *

BONES = ('thigh', 'shin', 'foot')


def axes(p):
    """Hip, knee, ankle per leg: {'L': (F, 3, 3), 'R': ...}"""
    return {s: np.stack([p[:, IX[b + '.' + s]] for b in BONES], 1) for s in 'LR'}


def along(J0, v, s):
    """Where on its own leg's line each point sits: 0 hip .. 1 knee .. 2 ankle."""
    a = np.stack([J0[IX[b + '.' + s]] for b in BONES]); best = np.full(len(v), np.inf); u = np.zeros(len(v))
    for k in (0, 1):
        d = a[k + 1] - a[k]; t = np.clip((v - a[k]) @ d / (d @ d), 0, 1.0 if k == 0 else 1.25); e = np.linalg.norm(v - a[k] - t[:, None] * d, axis=1); m = e < best; u[m] = k + t[m]; best[m] = e[m]
    return u


def at(ax, u):
    """Points on a leg's line per frame. ax: (F, 3, 3), u: (n,)."""
    k = np.minimum(u.astype(int), 1); t = (u - k)[None, :, None]; return ax[:, k] * (1 - t) + ax[:, k + 1] * t


def nearest(ax, Q):
    """The point of the other leg's line nearest to each Q (F, n, 3)."""
    best = np.full(Q.shape[:2], np.inf); out = np.zeros_like(Q)
    for k in (0, 1):
        a, d = ax[:, None, k], (ax[:, k + 1] - ax[:, k])[:, None]; t = np.clip(((Q - a) * d).sum(-1, keepdims=True) / (d * d).sum(-1, keepdims=True), 0, 1.0 if k == 0 else 1.25); c = a + t * d; e = np.linalg.norm(Q - c, axis=-1); m = e < best; out[m] = c[m]; best[m] = e[m]
    return out, best


def planes(p, J0, v, left):
    """Per frame and point: a point on its own leg's line, the way to the other leg, and how far apart the two lines are."""
    ax = axes(p); A, N, L = (np.zeros((len(p), len(v), k)) for k in (3, 3, 1))
    for s, o, m in (('L', 'R', left), ('R', 'L', ~left)):
        a = at(ax[s], along(J0, v[m], s)); b, d = nearest(ax[o], a); A[:, m] = a; N[:, m] = (b - a) / np.maximum(d, 1e-6)[..., None]; L[:, m] = d[..., None]
    return A, N, L[..., 0]


def gaps(X, q):
    """How near the cloth of one leg comes to the other's, per frame. X: (F, n, 3), q: the cloth's quads."""
    import scipy.sparse as sp
    from scipy.sparse.csgraph import connected_components
    from scipy.spatial import cKDTree
    v = X[-1]; e = np.concatenate([q[:, [0, 1]], q[:, [1, 2]], q[:, [2, 3]], q[:, [3, 0]]])
    for z in np.arange(v[:, 2].max(), v[:, 2].min(), -0.004):      # cut lower and lower until two big pieces are left: the legs
        m = v[:, 2] < z; k = e[m[e].all(1)]; _, l = connected_components(sp.coo_matrix((np.ones(len(k)), (k[:, 0], k[:, 1])), shape=(len(v),) * 2), directed=False); size = np.bincount(l[m]); two = np.argsort(size)[::-1][:2]
        if len(two) > 1 and size[two[1]] > 3000:
            break
    else:
        raise SystemExit('LEGS the trousers never part into two legs')
    legs = [np.nonzero(m & (l == b))[0] for b in two]; return np.array([cKDTree(a).query(b)[0].min() for a, b in ((x[legs[0]][x[legs[0], 2] < z - 0.06], x[legs[1]][x[legs[1], 2] < z - 0.06]) for x in X)])


if __name__ == '__main__':
    from stage import Look
    act = dict(np.load(sys.argv[1])); rig = Rig(); look = Look(rig); t = look.parts['trousers']; p = rig.fk(act['R'], act['root']); X = np.load(sys.argv[2] if len(sys.argv) > 2 else sys.argv[1][:-4] + '_cloth.npz')['trousers']; v = t['v']; left = v[:, 0] > 0; hip = rig.J[IX['thigh.L'], 2]; low = v[:, 2] < hip - 0.10; A, N, L = planes(p, rig.J, v[low], left[low]); over = ((X[:, low] - A) * N).sum(-1) - L / 2; big = over.max(1); ankles = np.linalg.norm(p[:, IX['foot.L']] - p[:, IX['foot.R']], axis=1); mm = 1800 / 1.274
    print('LEGS', len(X), 'frames; ankles at least %.0f mm apart (frame %d); shins %.0f mm' % (ankles.min() * mm, ankles.argmin() + 1, L.min() * mm)); bad = np.nonzero(big > 0.004)[0]
    print('  cloth on the other leg\'s side by more than 6 mm in %d frames%s; most %.0f mm (frame %d); points %.1f%% there' % (len(bad), ' (%d-%d)' % (bad[0] + 1, bad[-1] + 1) if len(bad) else '', big.max() * mm, big.argmax() + 1, (over[big.argmax()] > 0.004).mean() * 100))
    r = np.linalg.norm(v[low] - np.stack([rig.J[IX['foot.L']] if l else rig.J[IX['foot.R']] for l in left[low]]), axis=1); h = v[low][:, 2] < rig.J[IX['foot.L'], 2] + 0.02; print('  hem: %.0f mm across the leg line on average; every 12th frame, ankles apart / cloth over:' % (np.linalg.norm((v[low][h] - at(axes(rig.J[None])['L'], along(rig.J, v[low][h], 'L'))[0])[left[low][h]][:, :2], axis=1).mean() * mm), [(f + 1, round(ankles[f] * mm), round(big[f] * mm)) for f in range(60, len(X), 12)])
    g = gaps(X.astype(float), t['q']) * mm; near = np.nonzero(g < 10)[0] + 1; print('  the two legs\' cloth: at least %.0f mm apart (frame %d); under 10 mm, where they look stuck, in %d frames%s' % (g.min(), g.argmin() + 1, len(near), ' (%d-%d)' % (near[0], near[-1]) if len(near) else ''))
