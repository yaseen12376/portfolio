"""Toolkit's clothes: wherever the page can go from one picture to another, they lie the same.

  python toolkit_joins.py <A: dir of the act>      (after cloth.py; keeps the simulated ones as tool_all_cloth_raw.npz)

He is in the same pose at the start and end of every set (acts/toolkit.py, WHEN), but cloth remembers where it has been. What it is off there is taken out, little by little, in between."""
import os
import shutil
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from acts import toolkit as T
from acts import toolkit_set as G
from stage import IX


def same():
    """[(picture, the one it has to be like)]"""
    w = T.WHEN; p0 = w['path']; r = [(0, w['down']), (w['down'], w['down']), (p0, p0), (w['push'], w['push']), (w['open'], w['push']), (w['open'] + T.OPEN[0], p0 + T.REST_AT), (w['shut'], p0), (w['shut'] + T.SHUT[0], p0)]
    for s in 'LR':
        a = w['walk' + s]; r += [(w['go' + s], p0), (w['go' + s] + T.GO, a), (a, a), (a + T.STEP, a + T.STEP), (w[f'to{s}0'], a), (w[f'to{s}0'] + T.TO, p0), (w['half_' + s], p0), (w['half_' + s] + T.GO, a), (w[f'to{s}{T.STEP}'], a + T.STEP), (w[f'to{s}{T.STEP}'] + T.TO, p0), (a + 2 * T.STEP, a)]
    return sorted(set(r))


def main():
    A = sys.argv[1]; p = f'{A}/tool_all_cloth.npz'; raw = f'{A}/tool_all_cloth_raw.npz'; mark = f'{A}/tool_all_cloth.joined'
    if not (os.path.exists(mark) and abs(float(open(mark).read()) - os.path.getmtime(p)) < 1):
        shutil.copyfile(p, raw)
    d, c = dict(np.load(f'{A}/tool_all.npz')), dict(np.load(raw)); F = len(d['R']); at = same(); J = d['joints'][:, [i for n, i in IX.items() if n[:4] not in ('shin', 'foot', 'toe.', 'thig') and i < d['joints'].shape[1]]]      # (his legs are behind the bench)
    for a, b in at:
        assert np.abs(J[a] - J[b]).max() * G.SIZE < 1.5, ('not the same pose', a, b, np.abs(J[a] - J[b]).max() * G.SIZE)
    for k, x in c.items():
        if x.ndim != 3 or len(x) != F:
            continue
        e = {a: x[b].astype(float) - x[a] for a, b in at}; z = x.astype(float).copy(); ks = [(a, e[a]) for a, _ in at] + ([(F - 1, e[at[-1][0]])] if at[-1][0] < F - 1 else [])
        for (p_, u), (q, v) in zip(ks[:-1], ks[1:]):
            w = np.linspace(0, 1, q - p_ + 1); w = (w * w * (3 - 2 * w))[:, None, None]; z[p_:q + 1] = x[p_:q + 1] + (1 - w) * u + w * v
        c[k] = z.astype(np.float32); print('JOINS %-9s off by up to %s px' % (k, {a: round(float(np.linalg.norm(v, axis=1).max() * G.SIZE), 1) for a, v in e.items() if np.abs(v).max() > 0}), flush=True)
    np.savez(p, **c); open(mark, 'w').write(repr(os.path.getmtime(p)))


if __name__ == '__main__':
    main()
