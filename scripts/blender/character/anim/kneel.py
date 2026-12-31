"""Where he kneels and stands up again in one act: the sweater that lies on his thigh (lap.py) where the thigh comes up through the hem and while it does, and
the one that goes with his hips everywhere else. The first alone is loose all round and all through: at his back it folded over its own band, a little tail, and as he
stood up the band stayed crumpled for half a second.

  PLAIN=1 python cloth.py <act.npz>      writes <act>_plain.npz, the sweater that goes with his hips
  python kneel.py <act.npz>              puts the two together in <act>_cloth.npz      (between cloth.py and hold_ends.py)

Both are the same act's, point for point, so what lies between them is cloth too. SPANS: when, picture by picture, his back takes to the second one, when the front does
(his thigh goes down again), and when both leave it. SIDE: how far round from the front, degrees, the one passes into the other.
The front has to change early: left on the loose one until his thigh was down, the hem that had lain on it hung to a point beside a gap. At that moment his thigh is
still up in the band of the one that goes with his hips, so that band is first moved out over it (band.py), over the thigh angles CLEAR and SMOOTH pictures softly."""
import os
import sys

import numpy as np
from scipy.ndimage import gaussian_filter1d

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import band as BAND
from act import *
from band import D
from stage import Look

SPANS = {'contact_act': dict(back=(18, 34), front=(68, 82), end=(92, 103))}
SIDE, UP = (88, 126), (0.09, 0.21)      # and how far above the hem it is let go, metres
CLEAR, SMOOTH = (50, 74), 1.5


def soft(a, b, x):
    u = np.clip((x - a) / (b - a), 0, 1); return u * u * u * (u * (6 * u - 15) + 10)


def pushed(act, plain, trousers, look, a, b):
    """The sweater that goes with his hips with its band out of his thighs, from picture a to b (from 0)."""
    n = len(act['R']); cut = {k: v[a:b] if getattr(v, 'ndim', 0) and len(v) == n else v for k, v in act.items()}; C = BAND.Clear(look, look.rig); was = BAND.ss; keep = dict({k: v[a:b].copy() for k, v in plain.items()}, trousers=trousers[a:b])
    BAND.ss = lambda x, y, v: was(*CLEAR, v) if (x, y) == (58, 66) else was(x, y, v)      # (band.py leaves thighs over 66 degrees alone, all at once: here it may take its time)
    try:
        D_ = gaussian_filter1d(BAND.clear(cut, keep, look, look.rig, C=C), SMOOTH, axis=0, mode='nearest')
    finally:
        BAND.ss = was
    o = {k: v.copy() for k, v in plain.items()}; new = {k: v[a:b].copy() for k, v in plain.items()}; BAND.put(C, new, D_, 1)
    for k in o:
        o[k][a:b] = new[k]
    return o


if __name__ == '__main__':
    a = sys.argv[1]; s = SPANS[os.path.basename(a)[:-4]]; plain, k = np.load(a[:-4] + '_plain.npz'), dict(np.load(a[:-4] + '_cloth.npz')); look = Look(Rig()); t = np.arange(len(k['hem'])); plain = pushed(dict(np.load(a)), {n: plain[n] for n in ('sweater', 'hem')}, k['trousers'], look, s['front'][0] - 8, s['end'][1] + 9)
    S, H = look.parts['sweater']['v'], look.parts['hem']['v']; c = H.reshape(-1, 896, 3)[0].mean(0); arm = np.load(os.path.join(D, 'P', 'sweater.npz'))['arm'] > 0.5
    end = 1 - soft(*s['end'], t); back, front = soft(*s['back'], t) * end, soft(*s['front'], t) * end
    for n, v in (('sweater', S), ('hem', H)):
        behind = soft(*SIDE, np.abs(np.degrees(np.arctan2(v[:, 0] - c[0], c[1] - v[:, 1])))); w = (front[:, None] * (1 - behind) + back[:, None] * behind) * (1 - soft(*UP, v[:, 2] - H[:, 2].max()))
        if n == 'sweater':
            w[:, arm] = 0
        k[n] = (k[n] + (plain[n] - k[n]) * w[..., None]).astype(np.float32)
    np.savez(a[:-4] + '_cloth.npz', **k); i = np.nonzero(np.maximum(back, front) > 1e-4)[0]; print('KNEEL', os.path.basename(a), 'pictures', i.min() + 1, 'to', i.max() + 1)
