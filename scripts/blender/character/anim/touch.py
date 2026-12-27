"""Do his hands and arms pass through his clothes or face, and is any cloth inside out?   python touch.py <act.npz>   (after cloth.py and wear.py)"""
import json
import os
import sys

import numpy as np
from scipy.spatial import cKDTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cloth import *


def main(path, px=700.0):
    d = np.load(path); w = path[:-4] + '_wear'; ld = lambda n: np.load(os.path.join(w, n + '.npy'), mmap_mode='r'); rig = Rig(); look = Look(rig); sw = np.load(D + '/P/sweater.npz'); arm = sw['arm']; side = sw['rest'][:, 0] > 0; F = len(d['R']); S = {n: ld(n) for n in ('handL', 'handR', 'sweater', 'trousers', 'skin')}; q = {n: look.parts[n]['q'] for n in S}; k = px / (rig.top - rig.floor); body_ = arm < 0.3; sl = {'L': (arm > 0.6) & side, 'R': (arm > 0.6) & ~side}; log = {}
    def deep(P, n, m, f, reach=0.022):      # how far points P are behind the surface n (its points m)
        X = S[n][f].astype(float); N = normals(X[None], q[n])[0]; ix = np.nonzero(m)[0]; e, j = cKDTree(X[ix]).query(P, k=3); j = ix[j]; s = np.einsum('pkc,pkc->pk', P[:, None] - X[j], N[j]).max(1); return np.where(e[:, 0] < reach, np.maximum(-s, 0), 0)
    every = np.ones(len(look.parts['trousers']['v']), bool); face = look.skinO[:, IX['head']] > 0.5
    for f in range(0, F, 2):
        for h, o in (('L', 'R'), ('R', 'L')):
            P = S['hand' + h][f].astype(float)
            for name, n, m in ((f'hand {h} in the sweater body', 'sweater', body_), (f'hand {h} in the other sleeve', 'sweater', sl[o]), (f'hand {h} in the jeans', 'trousers', every), (f'hand {h} in the face', 'skin', face)):
                log.setdefault(name, []).append(deep(P, n, m, f).max() * k)
            log.setdefault(f'sleeve {h} in the sweater body', []).append(np.percentile(deep(S['sweater'][f][sl[h]].astype(float), 'sweater', body_, f), 98) * k)
    R, root = d['R'], d['root']; p = rig.fk(R, root); H = rig.helpers(R, p)
    for n, O, limbs in (('sweater', look.swO, [(sl[s], 'uparm.' + s, 'loarm.' + s, 'hand.' + s) for s in 'LR']), ('trousers', look.trO, [((look.parts['trousers']['v'][:, 0] > 0) == (s == 'L'), 'thigh.' + s, 'shin.' + s, 'foot.' + s) for s in 'LR'])):
        for m, a, b, c in limbs:      # turned over: the cloth's outer face looks at the bone it hangs on
            share = []
            for f in range(0, F, 2):
                X = S[n][f].astype(float); N = normals(X[None], q[n])[0][m]; X = X[m]; best = None
                for i, j in ((a, b), (b, c)):
                    u = p[f, IX[j]] - p[f, IX[i]]; k_ = np.clip((X - p[f, IX[i]]) @ u / (u @ u), 0, 1)[:, None]; o = X - p[f, IX[i]] - k_ * u; e = np.linalg.norm(o, axis=1); s_ = (o * N).sum(1) / np.maximum(e, 1e-6); best = (e, s_) if best is None else (np.minimum(e, best[0]), np.where(e < best[0], s_, best[1]))
                share.append(100 * (best[1] < -0.35).mean())
            share = np.array(share); print('%-32s %.1f%% of its points at most, at %.2f s; on average %.2f%%' % (f'inside out: {n} {a[-1]}', share.max(), share.argmax() * 2 / float(d['fps']), share.mean()))
    for n, x in log.items():
        x = np.array(x); b = x > 2.0; t = np.arange(len(x)) * 2 / float(d['fps']); print('%-32s deepest %.1f px at %.2f s   over 2 px: %s' % (n, x.max(), t[x.argmax()], 'never' if not b.any() else '%.2f-%.2f s (%d%% of it)' % (t[b][0], t[b][-1], 100 * b.mean())))


if __name__ == '__main__':
    main(sys.argv[1])
