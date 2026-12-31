"""An elastic band goes across a dip, it does not hang into it: where one thigh pushes the sweater's band up (band.py) and the part beside it, between his thighs, stays down,
that part comes up too, to a line that climbs no steeper than FLAT, and the sweater above it goes along. After band.py and hold_ends.py; what was added is kept in <act>_bridge.npz.

  python bridge.py <act.npz> [--flat 0.07] [--when 30-90,345-410] [--out <other cloth.npz>]      python bridge.py --undo <act.npz>"""
import os
import sys

import numpy as np
from scipy.ndimage import gaussian_filter1d

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lap
from act import *
import band as BAND

LEAST, SIDE = 0.007, (80, 120)      # a dip that is not even this deep (m) is left as it is; how far round from the front (degrees): behind him, coming up would uncover the jeans' waist


def bridge(act, look, rig, move, flat=0.07, when=None):
    """What is added to the band's own movement `move` (frames, rows, round, 3)."""
    C = BAND.Clear(look, rig); H = rig.helpers(act['R'], rig.fk(act['R'], act['root'])); F = len(move); m = C.m; sheet = rig.skin(C.b.v, C.O, H).astype(np.float32).reshape(F, lap.ROWS, m, 3)
    up = sheet[:, :-1] - sheet[:, 1:]; up = np.concatenate([up[:, :1], up, up[:, -1:]], 1)[:, :lap.ROWS + 1]; up = unit(np.stack([gaussian_filter1d(up[..., k], 4.0, axis=2, mode='wrap') for k in range(3)], -1))
    step = float(np.linalg.norm(np.diff(C.v[C.b.loop], axis=0), axis=1).mean()); low = np.einsum('fmk,fmk->fm', move[:, -1], up[:, -1]); high = low.copy(); far = int(0.24 / step)
    for k in range(1, min(far, m // 2)):
        high = np.maximum(high, np.maximum(np.roll(low, k, 1), np.roll(low, -k, 1)) - flat * k * step)
    v = C.v[C.b.loop]; c = v.mean(0); front = 1 - ss(*SIDE, np.abs(np.degrees(np.arctan2(v[:, 0] - c[0], c[1] - v[:, 1]))))
    dip = np.maximum(gaussian_filter1d(high, 7.0, axis=1, mode='wrap') - low, 0) * front; dip = gaussian_filter1d(dip * ss(LEAST, 2 * LEAST, dip.max(1))[:, None], 3.0, axis=0, mode='nearest')
    if when:      # only in these pictures, softly in and out
        t = np.arange(1, F + 1); dip *= np.max([ss(x, x + 6, t) * (1 - ss(y - 6, y, t)) for x, y in (map(int, w.split('-')) for w in when.split(','))], 0)[:, None]
    return C, dip[:, None, :, None] * up


if __name__ == '__main__':
    from stage import Look
    arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
    a = [x for x in sys.argv[1:] if x.endswith('.npz') and x != arg('--out', '')][0]; o = a[:-4] + '_bridge.npz'; rig = Rig(); look = Look(rig); k = {n: x for n, x in np.load(a[:-4] + '_cloth.npz').items()}
    if '--undo' in sys.argv:
        BAND.put(BAND.Clear(look, rig), k, np.load(o)['move'].astype(np.float32), -1); os.remove(o)
    else:
        assert not os.path.exists(o), 'done already'; C, D_ = bridge(dict(np.load(a)), look, rig, np.load(a[:-4] + '_band.npz')['move'].astype(np.float32), float(arg('--flat', 0.07)), arg('--when', None)); BAND.put(C, k, D_, 1); x = 1000 * np.linalg.norm(D_, axis=-1).max((1, 2)); f = np.nonzero(x > 0.05)[0]
        print('BRIDGE', os.path.basename(a), 'up by %.1f mm at most, picture %d; pictures' % (x.max(), x.argmax() + 1), [(int(g[0]) + 1, int(g[-1]) + 1) for g in np.split(f, np.nonzero(np.diff(f) > 1)[0] + 1) if len(g)], [round(float(x[g].max()), 1) for g in np.split(f, np.nonzero(np.diff(f) > 1)[0] + 1) if len(g)]); '--out' in sys.argv or np.savez_compressed(o, move=D_.astype(np.float16))
    np.savez(arg('--out', a[:-4] + '_cloth.npz'), **k)
