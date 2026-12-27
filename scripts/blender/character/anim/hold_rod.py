"""His right fist round the reading glass's handle. The hand closes as a real one does: the handle lies in the palm first, across the roots of the fingers; then each finger closes round it
joint by joint until it touches, and the thumb comes over from the other side.

  python hold_rod.py [--rad 0.0112] [--oblique 0.5] [--at 0.056] [--out x.json]      prints the hold for acts/toolkit.py: the fingers, and where the handle runs through the hand

oblique: how much of the handle runs along the hand (0: straight across the palm); at: how far from the wrist it crosses the middle of the palm. All in the hand's own axes: across (to the thumb),
along, out of the palm; in his size."""
import itertools
import json
import os
import sys

import numpy as np
from scipy.optimize import least_squares

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hands import FING, PART, bent, ss
from stage import *

arg = lambda k, d: type(d)(sys.argv[sys.argv.index(k) + 1]) if k in sys.argv else d
PRESS = 0.0010      # how far flesh gives way
SKIN = 0.0122       # how thick a finger is round its middle line (the hand's own size)


def finger(h, j, on, a1, a2, a3, sp):
    """Points `on` of finger j, bent (hands.py, Hand.shape, for one finger alone), in the hand's axes and his size."""
    f = h.fing[j]; p = h.q[on] - f['k']; t, z, y = p @ f['d'], p @ f['n'], p @ f['x']; L, r = f['L'], 0.0115; a1, a2, a3, sp = np.radians([a1, a2, a3, sp])
    U, Z, _ = bent(t, z, [(0.004, a1, 0.019), (PART[0] * L, a2, r), (PART[1] * L, a3, r * 0.9)]); w = ss(-0.012, 0.020, t); c, s = np.cos(sp * w), np.sin(sp * w); U, y = U * c - y * s, U * s + y * c
    return (f['k'] + f['d'] * U[:, None] + f['n'] * Z[:, None] + f['x'] * y[:, None]) * h.s


def close(h, j, c, a, R):
    """Finger j round the handle (c: a place on its middle line, a: its way)."""
    f = h.fing[j]; q = h.q; p = q - f['k']; t, n, L = p @ f['d'], p @ f['n'], f['L']; own = np.nonzero(h.w[:, j] > 0.75)[0]; own = own[t[own] > 0.10 * L]; tt = t[own] / L; pad = n[own] > 0.35 * n[f['m']].max(); seg = [pad & (tt > lo) & (tt < hi) for lo, hi in ((0.16, 0.44), (0.46, 0.73), (0.80, 0.99))]
    up = np.array([0, 0, 1.0]); up = unit(up - a * (up @ a)); fro = np.cross(up, a); fro = fro * np.sign(fro[1])      # out of the palm; toward the fingertips

    def look(x):
        v = finger(h, j, own, *x); w = v - c; w = w - (w @ a)[:, None] * a; d = np.linalg.norm(w, axis=1); g = d - R; return g, w / d[:, None], v

    def cost(x, sure=True):
        g, w, v = look(x); near = [g[m].min() for m in seg]; tip = w[seg[2]].mean(0); o = [600 * k * (y + PRESS * 0.5) for k, y in zip((0.5, 1.0, 1.2), near)]; o += list(900 * np.sort(np.minimum(g + 1.6 * PRESS, 0))[:8])
        o += [6 * min(tip @ up - 0.45, 0), 3 * min(w[seg[1]].mean(0) @ fro - 0.0, 0)]      # its end lies on the far side of the handle, its middle in front of it
        a1, a2, a3, sp = x; o += [0.10 * sp, 0.03 * (a3 - 0.55 * a2), 0.25 * max(a2 - 105, 0), 0.25 * max(a3 - 62, 0), 0.25 * max(-a3, 0), 0.25 * max(a1 - 88, 0), 0.25 * max(5 - a2, 0)]; return np.array(o)
    S = [(float((cost(x) ** 2).sum()), x) for x in itertools.product(range(-10, 91, 10), range(20, 111, 10), (15, 35, 55), (0,))]; S.sort(key=lambda k: k[0]); best = min((least_squares(cost, np.array(x, float), diff_step=1e-3, x_scale=10.0) for _, x in S[:4]), key=lambda o: o.cost); g, w, v = look(best.x); return best.x, best.cost, [round(1000 * float(g[m].min()), 1) for m in seg], round(float(w[seg[2]].mean(0) @ up), 2)


def middle(h, m, t, L, v, at):
    return np.array([(lambda w: (w / w.sum()) @ v)(m * np.exp(-((t - c * L) / (0.07 * L)) ** 2)) for c in at])


def fit(rig, ob, at, R, az=0.0):
    h = rig.hands[1]; J = rig.J[IX['hand.R']]; q = h.q; local = lambda x: (h.shape(np.asarray(x, float)) - J) @ h.F.T; a = unit(np.array([np.sqrt(1 - ob * ob - az * az), ob, az])); flat = q * h.s
    palm = (h.tw < 0.35) & (q[:, 1] > 0.040) & (q[:, 1] < 0.104) & (q[:, 2] > -0.010) & (np.abs(q[:, 0]) < 0.045)

    def lie(v):      # how high it lies on the palm
        lo, hi = 0.0, 0.06
        for _ in range(30):
            z = (lo + hi) / 2; w = v[palm] - [0, at, z]; w = w - (w @ a)[:, None] * a; g = np.sort(np.linalg.norm(w, axis=1) - R)[:4].mean(); lo, hi = (z, hi) if g < -PRESS else (lo, z)
        return z
    pose = np.zeros(20); v = flat
    for _ in range(3):      # (the palm gives as the fingers close)
        c = np.array([0, at, lie(v)]); got = [close(h, j, c, a, R) for j in range(4)]; pose[:16] = np.concatenate([g[0] for g in got]); pose[16:] = pose[16:] if pose[16:].any() else (0, 30, 15, 20); v = local(pose)
    cen = [middle(h, f['m'], (q - f['k']) @ f['d'], f['L'], v, (0.35, 0.5, 0.65, 0.8, 0.92)) for f in h.fing]; T = h.tb; t, n = (q - T['k']) @ T['d'], (q - T['k']) @ T['n']; tm = h.tw > 0.99; L = T['L']; pad = tm & (n > 0.35 * n[tm].max()); end, mid = pad & (t > 0.78 * L), pad & (t > 0.45 * L) & (t < 0.74 * L); up = np.array([0, 0, 1.0]); up = unit(up - a * (up @ a))

    def thumb(x, full=False):
        p = pose.copy(); p[16:] = x; v = local(p); w = v - c; w = w - (w @ a)[:, None] * a; d = np.linalg.norm(w, axis=1); g = d - R; o = [600 * (g[end].min() + PRESS * 0.5), 250 * max(g[mid].min(), 0)] + list(900 * np.sort(np.minimum(g[tm] + 1.6 * PRESS, 0))[:8]); m = middle(h, tm, t, L, v, (0.5, 0.65, 0.8, 0.93))
        gap = np.concatenate([np.linalg.norm(m[:, None] - e[None], axis=2).ravel() for e in cen[:3]]) - 2.0 * SKIN * h.s; o += list(700 * np.sort(np.minimum(gap, 0))[:6]) + [5 * min((w / d[:, None])[end].mean(0) @ up - 0.45, 0), 260 * max(np.linalg.norm(m[-1] - cen[0][-1]) - 2.15 * SKIN * h.s, 0)]      # its end lies beside the index finger's
        ain, ac, k1, k2 = x; o += [0.03 * ain, 0.25 * max(ac - 75, 0), 0.25 * max(k1 - 60, 0), 0.25 * max(k2 - 70, 0), 0.25 * max(-5 - k1, 0), 0.25 * max(-5 - k2, 0), 0.25 * max(abs(ain) - 30, 0), 0.01 * (k1 - k2)]; return (np.array(o), g, gap) if full else np.array(o)
    S = [(float((thumb(x) ** 2).sum()), x) for x in itertools.product((-20, 0, 20), (15, 35, 55, 70), (0, 25, 50), (5, 30, 55))]; S.sort(key=lambda k: k[0]); b = min((least_squares(thumb, np.array(x, float), diff_step=1e-3, x_scale=10.0) for _, x in S[:4]), key=lambda o: o.cost); pose[16:] = b.x; o, g, gap = thumb(b.x, True)
    print('oblique %.2f at %.3f rad %.4f: fingers cost %s gaps mm %s round %s | thumb %.1f end %.1f mm, to the fingers %.1f mm | deepest %.1f mm, %d points over 2 mm in' % (ob, at, R, [round(x[1], 1) for x in got], [x[2] for x in got], [x[3] for x in got], b.cost, 1000 * g[end].min(), 1000 * gap.min(), 1000 * g.min(), int((g < -0.002).sum())))
    return dict(pose=pose.round(1).tolist(), fist=c.round(4).tolist(), axis=a.round(4).tolist(), rad=R)


if __name__ == '__main__':
    r = fit(Rig(), arg('--oblique', 0.5), arg('--at', 0.056), arg('--rad', 0.0112), arg('--lean', 0.0)); p = r['pose']; print("   FIST, AXIS = (%.4f, %.4f, %.4f), np.array([%.4f, %.4f, %.4f])" % (*r['fist'], *r['axis'])); print('   dict(' + ', '.join(f'{n}=({p[4 * i]:g}, {p[4 * i + 1]:g}, {p[4 * i + 2]:g}, {p[4 * i + 3]:g})' for i, n in enumerate((*FING, 'thumb'))) + ')')
    if '--out' in sys.argv:
        json.dump(r, open(arg('--out', ''), 'w'))
