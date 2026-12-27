"""A hand in his pocket: the fingers go in under the jeans, and the denim lies over them.

The cloth's own simulation knows nothing of his hands. So afterwards, below the pocket's edge, the jeans are lifted
just clear of the fingers and eased over them, like cloth over knuckles; above the edge they stay under the hand.
The points just above the edge are drawn down onto it, so the opening is one clean line and not a row of teeth.
An act says how far a hand is in: act['pocketL'], act['pocketR'], 0 (out) to 1 (in), per frame."""
import os
import sys

import numpy as np
from scipy.ndimage import gaussian_filter1d, maximum_filter1d
from scipy.spatial import cKDTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rig import T
from stage import D

ROOM, FALL, REACH = 0.0016, 34.0, 0.024      # clear of the skin by; how steeply the tent falls away beside a finger; how far aside it is felt


def inside(rig, i, depth):
    """Which points of hand i belong in the pocket: all of it past the wrist. depth: along the hand, in its own size."""
    return rig.hands[i].q[:, 1] > depth


def cover(X, look, hands, amount, rounds=10, even=False, deep=0.060, high=0.206):
    """X: the jeans' points (F, n, 3), changed where a hand is under them. hands: {'L': (F, m, 3)} as drawn; amount: {'L': (F,)}.
    even: the pocket's edge is lifted as one curve along its length, not each point by what lies under it. deep: from where on his hand is in the pocket, along it
    (0.060: the knuckles; less where it goes in at a slant, or the back of his hand stands out below the pocket's edge). high: the pocket's edge is
    followed up to here."""
    import cloth as C
    from wear import tie, tris
    f = os.path.join(D, 'P', 'anim', 'jeans.npz'); t = look.parts['trousers']; q, v = t['q'], t['v']; pk = np.load(f)['pocket']; n = len(v); avg = C.smoothing(C.graph(q, n), n); X = X.copy(); rig = look.rig
    for i, s in enumerate('LR'):
        a = amount.get(s)
        if a is None or not (np.asarray(a) > 0).any():
            continue
        c = np.load(f)['pocket' + s].astype(float); ix, at = look.hand[i]; own = np.where(at >= 0, inside(rig, i, deep)[np.maximum(at, 0)], False); side = np.sign(c[:, 0].mean()); zone = np.nonzero((v[:, 0] * side > 0.004) & (pk > -0.0012) & (pk < 0.088) & (v[:, 2] > 0.03) & (v[:, 2] < high) & (v[:, 1] < 0.045))[0]; free = np.zeros(n); free[zone] = 1; L = np.linspace(0, len(c) - 1, 240); L = np.stack([np.interp(L, np.arange(len(c)), c[:, m]) for m in range(3)], 1); tt, tu, _ = tie(v, tris(q), L[:, None]); band = np.nonzero((v[:, 0] * side > 0.004) & (pk > -0.0052) & (pk <= -0.0002) & (v[:, 2] < high))[0]; gone, to = cKDTree(L).query(v[band]); band, to = band[gone < 0.0060], to[gone < 0.0060]; free[band] = 1; zone = np.union1d(zone, band)
        for k in np.nonzero(np.asarray(a) > 0)[0]:
            x = X[k].astype(float); x[band] += a[k] * ((tu[to][..., None] * x[tt[to]]).sum(1) - x[band]); N = C.normals(x[None], q)[0]
            for _ in range(12):      # which way is out, over the size of a hand
                N = avg(N)
            N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9); H = hands[s][k][own]; tree = cKDTree(H); lift = np.zeros(n)
            for _ in range(2):
                near = tree.query_ball_point(x[zone] + N[zone] * lift[zone, None], 0.045)
                for j, w in zip(zone, near):
                    if w:
                        d = H[w] - x[j]; h = d @ N[j]; r = np.linalg.norm(d - h[:, None] * N[j], axis=1); m = r < REACH
                        if m.any():
                            lift[j] = max(0.0, (h[m] - FALL * r[m] ** 2).max() + ROOM)
            if even:
                e = np.zeros(240); np.maximum.at(e, to, lift[band]); e = maximum_filter1d(e, 25, mode='nearest') * np.clip((239 - np.arange(240)) / 40, 0, 1) ** 0.5; e = gaussian_filter1d(e, 12, mode='nearest'); lift[band] = e[to]
            need = lift.copy()
            for _ in range(rounds):      # eased, never into the hand
                lift = np.where(free > 0, np.maximum(avg(lift[:, None])[:, 0], need), 0)
            X[k] = x + N * (lift * a[k])[:, None]
    return X.astype(np.float32)


def press(X, look, name, near, hands, amount, room, rounds=8):
    """Cloth that a hand on its way into the pocket lies on (the sweater's ribbed hem, the jeans above the pocket's edge): pressed flat under it, so nothing cuts through his wrist. near: which points may give way."""
    import cloth as C
    t = look.parts[name]; q, v = t['q'], t['v']; n = len(v); avg = C.smoothing(C.graph(q, n), n); X = X.copy()
    for s in 'LR':
        a = amount.get(s)
        if a is None or not (np.asarray(a) > 0).any():
            continue
        zone = np.nonzero(near & (v[:, 0] * (1 if s == 'L' else -1) > 0.02))[0]; free = np.zeros(n); free[zone] = 1
        for k in np.nonzero(np.asarray(a) > 0)[0]:
            x = X[k].astype(float); N = C.normals(x[None], q)[0]; c = x[zone].mean(0); mid = np.array([x[near][:, 0].mean(), x[near][:, 1].mean(), 0]); out = (x - mid) * [1, 1, 0]; out /= np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-9); H = hands[s][k]; need = np.zeros(n)
            for j, w in zip(zone, cKDTree(H).query_ball_point(x[zone], 0.050)):
                if w:
                    d = H[w] - x[j]; h = d @ out[j]; r = np.linalg.norm(d - h[:, None] * out[j], axis=1); m = r < 0.020
                    if m.any() and h[m].max() > -0.002:
                        need[j] = np.clip((h[m] + 30.0 * r[m] ** 2).min() - room, -0.030, 0)
            low = need.copy()
            for _ in range(rounds):
                low = np.where(free > 0, np.minimum(avg(low[:, None])[:, 0], need), 0)
            X[k] = x + out * (low * a[k])[:, None]
    return X.astype(np.float32)
