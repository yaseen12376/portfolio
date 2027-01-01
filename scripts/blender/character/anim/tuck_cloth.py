"""The sweater for folded arms with the lower hand tucked in (tuck.py): the new one where his arms are folded, the one there was everywhere else.

  python tuck_cloth.py <act.npz> <dir with the new act and its cloth>      (after tuck.py; cloth.py on a copy of the act in that dir, and there hold_ends.py, shelf_joins.py)

A second simulation settles in slightly other folds all through an act. Only the sweater's pictures (its ribbed band with it) from just before he tucks his hand in to just after are taken from it,
eased over EASE pictures, so that all the others, and what is drawn from them, stay as they are. What was there is kept once as <act>_cloth.before_tuck.npz."""
import os
import shutil
import sys

import numpy as np

sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
from act import *
from tuck import tucked

EASE = 8
ss5 = lambda u: (lambda w: w ** 3 * (10 - 15 * w + 6 * w * w))(np.clip(u, 0, 1))

if __name__ == '__main__':
    path, new = os.path.abspath(sys.argv[1]), sys.argv[2]; name = os.path.basename(path)[:-4]; p = path[:-4] + '_cloth.npz'; was = p[:-4] + '.before_tuck.npz'
    if not os.path.exists(was):
        shutil.copyfile(p, was)
    a0, a1 = np.load(path[:-4] + '.before_tuck.npz'), np.load(path); moved = np.abs(a0['R'] - a1['R']).max((1, 2, 3)) + np.abs(a0['fingersR'] - a1['fingersR']).max(1) > 1e-6
    if len(sys.argv) > 3:      # (the act itself was changed earlier than his hand is tucked: from here on)
        moved[int(sys.argv[3]):] = True
    F = len(moved); i = np.arange(F); on = np.nonzero(moved)[0]; far = np.abs(i[:, None] - on[None]).min(1); w = ss5(1 - far / EASE)
    c = dict(np.load(was)); n = np.load(os.path.join(new, name + '_cloth.npz')); x, y = c['sweater'].astype(float), n['sweater'].astype(float); z = x + w[:, None, None] * (y - x); c['sweater'] = z.astype(np.float32); c['hem'] = (c['hem'] + w[:, None, None] * (n['hem'].astype(float) - c['hem'])).astype(np.float32); np.savez(p, **c); q = np.nonzero((w > 0) & (w < 1))[0]
    print(name, 'new sweater in %d of %d pictures, eased in %s; there it was off by up to %.1f mm; the quickest point goes %.1f mm a picture (it went %.1f)' % ((w > 0).sum(), F, q.tolist(), np.linalg.norm(y - x, axis=2)[q].max() * 1000 if len(q) else 0, *(np.linalg.norm(np.diff(v, axis=0), axis=2).max() * 1000 for v in (z, x))))
