"""His right hand's fingers on the sheet, picture by picture: from the pick to the throw the thumb is on the print, the fingers are on its back, and nothing goes through it.

  python sheet_fingers.py <A>/contact_act.npz [--jobs 6]      after paper.py; changes fingersR in the act

The act says which hold it is on its way to; the paper has bent by its own weight since. Each finger keeps to its hold as well as it can and closes until it touches."""
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
arg = lambda k, d: type(d)(sys.argv[sys.argv.index(k) + 1]) if k in sys.argv else d
ROOM, FINE = 0.0012, 4      # how far off the sheet his skin stays; how much finer the sheet is looked at


def init(path, want, x):
    global WANT, Z, S, H, J, HOLD, ENDS, MIDS, THUMB, TEND, SOME, HAND
    from stage import IX, Rig
    import paper as P
    WANT = want; Z = dict(np.load(path)); Z['fingersR'] = Z['fingersR'] if x is None else x; S = np.load(path[:-4] + '_sheet.npz'); rig = Rig(); H = rig.hands[1]; HAND = IX['hand.R']; J = rig.J[HAND]; q = H.q; th = H.tw > 0.6; T = H.tb
    al = [(q - f['k']) @ f['d'] / f['L'] for f in H.fing]; pad = [(q - f['k']) @ f['n'] > 0.35 * ((q - f['k']) @ f['n'])[f['m']].max() for f in H.fing]; own = [(H.w[:, j] > 0.75) & ~th for j in range(4)]
    ENDS = [np.nonzero(own[j] & pad[j] & (al[j] > 0.80))[0] for j in range(4)]; MIDS = [np.nonzero(own[j] & pad[j] & (al[j] > 0.46) & (al[j] < 0.73))[0] for j in range(4)]; tt, tn = (q - T['k']) @ T['d'] / T['L'], (q - T['k']) @ T['n']; tm = H.tw > 0.99; TEND = np.nonzero(tm & (tn > 0.3 * tn[tm].max()) & (tt > 0.80))[0]
    THUMB = np.nonzero(H.tw > 0.8)[0]; HOLD = np.nonzero((H.w.max(1) > 0.5) & ~th & (np.max([a * o for a, o in zip(al, own)], 0) > 0.02))[0]


def fine(v):
    """The sheet's points, closer together, with the way its print faces, and which lie at its edge."""
    from scipy.ndimage import zoom
    g = v.reshape(21, 15, 3); g = np.stack([zoom(g[..., c], ((20 * FINE + 1) / 21, (14 * FINE + 1) / 15), order=1, grid_mode=False) for c in range(3)], -1); a, b = np.gradient(g, axis=1), np.gradient(g, axis=0); n = np.cross(a, b); n /= np.linalg.norm(n, axis=-1, keepdims=True); e = np.zeros(g.shape[:2], bool); e[[0, -1]] = e[:, [0, -1]] = True
    return g.reshape(-1, 3), n.reshape(-1, 3), e.ravel()


def solve(fs):
    from scipy.optimize import least_squares
    from scipy.spatial import cKDTree
    out = []
    for f in fs:
        Rh, o = Z['R'][f, HAND], Z['joints'][f, HAND]; pts, nor, edge = fine((S['v'][f].astype(float) - o) @ Rh); tree = cKDTree(pts); want = Z['fingersR'][f].astype(float); own = float(Z['own'][f])

        def off(v):
            d, k = tree.query(v); return np.einsum('ij,ij->i', v - pts[k], nor[k]), edge[k]

        def cost(x, full=False):
            v = H.shape(x) - J; a, ea = off(v[HOLD]); b, eb = off(v[THUMB]); e = []; a = np.where(ea, -1, a); b = np.where(eb, 1, b); e += list(700 * np.sort(np.minimum(-ROOM - a, 0))[:16]) + list(700 * np.sort(np.minimum(b - ROOM, 0))[:16])
            for j in range(4):
                d, _ = off(v[ENDS[j]]); g = np.sort(np.abs(d + ROOM))[:6].mean(); e.append((420 if j == 0 else 60 + 300 * own) * min(g, 0.012 if j else 0.03))
            d, _ = off(v[TEND]); e.append(420 * min(np.sort(np.abs(d - ROOM))[:6].mean(), 0.03)); e += list(WANT * (x - want) * np.r_[np.tile([1, 1, 1, 2], 4), 1, 1, 1, 1]); e += [0.25 * max(-x[k], 0) for k in (1, 2, 5, 6, 9, 10, 13, 14)]
            return (np.array(e), a, b) if full else np.array(e)
        e0, a0, b0 = cost(want, True); r = min((least_squares(cost, want + s, diff_step=2e-3, x_scale=12.0, max_nfev=25) for s in (0.0, np.r_[np.tile([-12, -4, 0, 0], 4), 0, -8, 0, 0])), key=lambda r: r.cost); e, a, b = cost(r.x, True); out.append((f, r.x, 1000 * max(a0.max(), 0), 1000 * max(-b0.min(), 0), 1000 * max(a.max(), 0), 1000 * max(-b.min(), 0)))
    return out


def main():
    path = sys.argv[1]; d = dict(np.load(path)); m = np.round(d['marks'] * 30).astype(int); a, b = int(m[0]) - 1, int(m[6]); fs = list(range(a, b)); n = arg('--jobs', 6)
    if 'fingers_before' in d:
        d['fingersR'] = d['fingers_before'].copy(); np.savez(path, **d)
    from scipy.ndimage import gaussian_filter1d
    x = d['fingersR'].astype(float).copy(); d['fingers_before'] = d['fingersR'].copy()
    for want, soft in ((0.055, 1.3), (0.16, 0.7)):      # (evened out over time, it is looked at once more)
        with ProcessPoolExecutor(n, initializer=init, initargs=(path, want, x)) as e:
            got = sorted((g for r in e.map(solve, [fs[i::n] for i in range(n)]) for g in r), key=lambda g: g[0])
        more = np.zeros_like(x); more[fs] = np.array([g[1] for g in got]) - x[fs]; x = x + gaussian_filter1d(more, soft, axis=0); first = got if want < 0.1 else first
    d['fingersR'] = x; np.savez(path, **d)
    q = np.array([g[2:] for g in got]); print('FINGERS', len(fs), 'pictures; through the sheet before: fingers %.1f mm, thumb %.1f; after: %.1f, %.1f; worst after in' % (max(g[2] for g in first), max(g[3] for g in first), q[:, 2].max(), q[:, 3].max()), [(g[0] + 1, round(max(g[4], g[5]), 1)) for g in got if max(g[4], g[5]) > 1.8], '| fastest finger %.1f degrees a picture' % np.abs(np.diff(x, axis=0)).max())


if __name__ == '__main__':
    main()
