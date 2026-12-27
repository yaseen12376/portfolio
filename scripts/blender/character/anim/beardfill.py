"""His beard without the two pale patches beside the chin: hairs from where it is thickest move into the bare places (as many hairs as before).

  python beardfill.py      writes build/3d/character/P/anim/beard.npz (v: every hair's points, patch: where the skin under it gets the beard's shadow)"""
import os
import sys

import numpy as np
from scipy.spatial import cKDTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import expressions as X
from hands import ss

OUT = os.path.join(X.D, 'P', 'anim', 'beard.npz')


def main(want=30.0, r=0.003):
    rng = np.random.default_rng(3); z = np.load(os.path.join(X.D, 'P', 'anim', 'puppet.npz')); S = np.load(os.path.join(X.D, 'P', 'hair.npz'))['beard_p'].shape[1]; P = z['beard/v'].astype(float).reshape(-1, S, 3); root = P[:, 0].copy(); f = X.Face(); near = cKDTree(f.v).query(root)[1]
    zone = lambda p: ss(0.046, 0.034, np.abs(p[:, 0])) * ss(0.598, 0.606, p[:, 2]) * ss(0.646, 0.640, p[:, 2]) * (p[:, 1] < -0.11)
    count = lambda at, pts: cKDTree(pts).query_ball_point(at, r, return_length=True); dense = count(root, root); far = zone(root) < 0.01; spare = rng.permutation(np.nonzero(far & (dense > np.percentile(dense[far], 55)))[0])[:4200]; keep = np.ones(len(P), bool); keep[spare] = False
    have, new, at = P[keep], [], root[keep]; pool = np.nonzero((zone(at) > 0.05))[0]
    while len(new) < len(spare):
        i = rng.choice(pool, 600); T = cKDTree(at); d, j = T.query(at[i] + rng.normal(0, 0.0016, (600, 3)), k=2); p = 0.5 * (at[i] + at[j[:, 1]]); lack = np.clip((want - count(p, at)) / want, 0, 1) * zone(p) * (np.linalg.norm(at[i] - at[j[:, 1]], axis=1) < 0.0045); ok = np.nonzero(rng.random(600) < lack)[0][:60]
        if not len(ok):
            break
        for k in ok[:len(spare) - len(new)]:      # a hair like its neighbour's, rooted between two
            h = have[i[k]]; new.append(h - h[0] + p[k])
        at = np.concatenate([root[keep], np.array(new)[:, 0]])
    P[spare[:len(new)]] = np.array(new); bare = np.exp(-0.5 * (((np.abs(f.v[:, 0]) - 0.020) / 0.012) ** 2 + ((f.v[:, 2] - 0.622) / 0.013) ** 2)) * (f.v[:, 1] < -0.11) * ss(1.0, 1.3, f.ring); np.savez(OUT, v=P.reshape(-1, 3).astype(np.float32), at=f.v.astype(np.float32), patch=bare.astype(np.float32)); r2 = P[:, 0]
    print('BEARD', len(new), 'hairs moved'); [print('%.3f' % zz, ' '.join('%4d' % ((np.abs(r2[:, 0] - x) < .003) & (np.abs(r2[:, 2] - zz) < .003) & (r2[:, 1] < -.10)).sum() for x in np.arange(-.048, .049, .006))) for zz in np.arange(.645, .590, -.006)]


if __name__ == '__main__':
    main()
