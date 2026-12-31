"""A clip that starts and ends on another act's frame: its cloth is brought to lie there exactly as it does in that frame.
Where his legs only sway, the jeans keep that frame's folds all through, carried along by what moves (a second simulation would settle in others).
Where he sits or kneels, the sweater's band is cloth (lap.py) and is brought there as the sweater is.

  python hold_ends.py <clip.npz> <act.npz> <frame> [seconds]      (between cloth.py and wear.py)"""
import sys

import numpy as np

from band import lifted
from stage import *

a, b, f = sys.argv[1], sys.argv[2], int(sys.argv[3]); s = float(sys.argv[4]) if len(sys.argv) > 4 else 0.5; p = a[:-4] + '_cloth.npz'; c, h, fps = dict(np.load(p)), np.load(b[:-4] + '_cloth.npz'), float(np.load(a)['fps'])
d, e_ = np.load(a), np.load(b); look = Look(Rig()); at = lambda k, r: look.at(k['R'][r], k['root'][r], (k['fingersL'][r], k['fingersR'][r]), gaze=k['gaze'][r])[0]; lap = lifted(look.rig.fk(d['R'], d['root'])).max() > 60; now, was = at(d, slice(None)), at(e_, slice(f, f + 1))
for n, x in c.items():
    if n in (('trousers',) if lap else ('trousers', 'hem')) and np.linalg.norm(now[n] - was[n], axis=2).max() * 560 < 40:      # (when he takes a step, they fold as they were simulated)
        far = np.linalg.norm(x[0] - h[n][f], axis=1) * 560; j = far > 10; print('%-9s kept as in frame %d (its own had %d of %d points over 10 px off, between %s and %s)' % (n, f, j.sum(), len(j), x[0][j].min(0).round(3) if j.any() else '-', x[0][j].max(0).round(3) if j.any() else '-')); c[n] = (h[n][f][None] + now[n] - was[n]).astype(np.float32); print('          moves by up to %.1f px; at its ends off by %.2f' % (np.linalg.norm(now[n] - was[n], axis=2).max() * 560, max(np.linalg.norm(c[n][k] - h[n][f], axis=1).max() * 560 for k in (0, -1))))
    elif x.ndim == 3 and n in h.files:
        t = np.arange(len(x)) / fps; ease = lambda u: 1 - (lambda w: w ** 3 * (10 - 15 * w + 6 * w * w))(np.clip(u / s, 0, 1)); g = h[n][f].astype(float); d0, d1 = g - x[0], g - x[-1]; q = lambda d: np.linalg.norm(d, axis=1) * 560
        c[n] = (x + ease(t)[:, None, None] * d0 + ease(t[-1] - t)[:, None, None] * d1).astype(np.float32); print('%-9s was off by up to %.1f px at the start, %.1f at the end (on average %.2f, %.2f); now %.2f' % (n, q(d0).max(), q(d1).max(), q(d0).mean(), q(d1).mean(), max(q(g - c[n][0]).max(), q(g - c[n][-1]).max())))
np.savez(p, **c)
