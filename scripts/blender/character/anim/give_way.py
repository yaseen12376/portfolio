"""A hand that rests on his thigh: the denim lies under it, and not over his thumb.

  python give_way.py <act.npz> <L|R> <from>-<to> ... [--sweater] [--calm [--loop]]      seconds; between cloth.py (hold_ends.py) and wear.py; run twice it changes nothing more

With --sweater it is the wool that gives way, on the other arm and on his body: folded arms. With --under the hand lies behind the other forearm,
which then keeps its place.

The simulation knows nothing of his hands. Afterwards each point of the jeans under the hand (only where they face the same way as its back does: not the far side of
the leg) goes in until it is below the skin over it; its neighbours are eased along, so it is a soft dent. It comes and goes over RAMP seconds.
With --calm a dent is eased from picture to picture as well (--loop: the act begins again where it ends); without it single points of the wool jump by up to 3 cm."""
import sys

import numpy as np
from scipy.ndimage import gaussian_filter1d, minimum_filter1d
from scipy.spatial import cKDTree

import cloth as C
from pocketing import inside
from stage import *

ROOM, REACH, MOST, RAMP, CALM = 0.0020, 0.012, 0.030, 0.14, 4      # below the skin by; how far aside it is felt; the deepest dent; seconds; pictures to each side


def calm(low, loop):
    """low (F, n): how far in. Each point as deep as it must be in the pictures about it, and eased from one to the next: a picture by itself finds other points, and they jump."""
    m = 'wrap' if loop else 'nearest'; x = low[:-1] if loop else low; x = gaussian_filter1d(minimum_filter1d(x, 2 * CALM + 1, axis=0, mode=m), 0.6 * CALM, axis=0, mode=m); return np.concatenate([x, x[:1]]) if loop else x      # (a loop ends on the picture it began with)


def under(X, q, free, H, back, a, rounds=8, over=None):
    """X (F, n, 3) with its quads q; free (n): what may give way; H (F, m, 3): the hand; back (F, 3): the way its back faces; a (F): how much."""
    n = X.shape[1]; avg = C.smoothing(C.graph(q, n), n); X = X.copy(); most = 0.0; lows, outs = np.zeros(X.shape[:2], np.float32), np.zeros(X.shape, np.float32)
    for k in np.nonzero(a > 0)[0]:
        x = X[k].astype(float); N = C.normals(x[None], q)[0]
        for _ in range(14):      # which way is out, over the size of a hand
            N = avg(N)
        N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9); tree = cKDTree(H[k]); face = np.clip((N @ back[k] - 0.10) / 0.35, 0, 1); zone = np.nonzero(free & (face > 0) & (tree.query(x, distance_upper_bound=0.04)[0] < 0.04))[0]; need = np.zeros(n)
        for j, w in zip(zone, tree.query_ball_point(x[zone], 0.04)):
            d = H[k][w] - x[j]; h = d @ N[j]; r = np.linalg.norm(d - h[:, None] * N[j], axis=1); m = r < REACH
            if m.any():
                need[j] = np.clip((h[m] + 26.0 * r[m] ** 2).min() - ROOM, -MOST, 0) * face[j]
        low = need.copy(); near = np.zeros(n, bool); near[zone] = True
        for _ in range(rounds):      # eased, never into the hand
            low = np.where(near, np.minimum(avg(low[:, None])[:, 0], need), 0)
        lows[k] = low * a[k]; outs[k] = N
    if over is not None:
        lows = calm(lows, over); on = np.nonzero(a > 0)[0]; outs = gaussian_filter1d(outs[on[np.abs(np.arange(len(a))[:, None] - on).argmin(1)]], 2.0, axis=0, mode='nearest')
    return X + outs * lows[..., None], -lows.min()


if __name__ == '__main__':
    wool = '--sweater' in sys.argv; f, s, *w_ = [x for x in sys.argv[1:] if x[:2] != '--']; wins = [tuple(float(x) for x in w.split('-')) for w in w_]; p = f[:-4] + '_cloth.npz'; d = dict(np.load(f)); c = dict(np.load(p)); fps = float(d['fps']); t = np.arange(len(d['R'])) / fps
    a = np.clip(sum(ss(x - RAMP, x, t) * (1 - ss(y, y + RAMP, t)) for x, y in wins), 0, 1); rig = Rig(); look = Look(rig); i = 'LR'.index(s); on = np.nonzero(a > 0)[0]; e = [on[0], on[-1] + 1]; cut = slice(*e); hand = rig.hands[i]
    R, root = d['R'][cut], d['root'][cut]; HH = rig.helpers(R, rig.fk(R, root)); H = rig.skin(look.hands(i, d['fingers' + s][cut]), look.parts['hand' + s]['O'], HH); ix, at = look.hand[i]; H = H[:, np.where(at >= 0, inside(rig, i, 0.012)[np.maximum(at, 0)], False)]; back = -(R[:, IX['hand.' + s]] @ hand.F[2])
    part = 'sweater' if wool else 'trousers'; v = look.parts[part]['v']; free = v[:, 0] * (1 if s == 'L' else -1) > 0.004
    if wool:      # (all but his own arm's sleeve)
        sw = np.load(D + '/P/sweater.npz'); free = ~((sw['arm'] > 0.5) & ((sw['rest'][:, 0] > 0) == (s == 'L')))
        if '--under' in sys.argv:
            n19 = [str(x) for x in rig.fig['names']]; o = 'R' if s == 'L' else 'L'; free &= sw['W'][:, [n19.index(b + '.' + o) for b in ('loarm', 'hand')]].sum(1) < 0.35
    was = c[part]; new, most = under(was[cut], look.parts[part]['q'], free, H, back, a[cut], over=('--loop' in sys.argv) if '--calm' in sys.argv else None); c[part] = was.copy(); c[part][cut] = new; np.savez(p, **c); print('GIVES the %s by up to %.1f px (%d frames)' % (part, most * 445, len(on)))
