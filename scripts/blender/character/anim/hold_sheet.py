"""How his right hand holds a sheet of paper to read it: the four fingers lie on its back, the thumb on its print, near its lower right corner.

  python hold_sheet.py [--spin 25] [--out x.json]      prints the hold for acts/contact.py and paper.py

spin: how far the fingers point up the page, in degrees (0: straight in from its right edge). The sheet is paper.py's own, curl and all. Everything in the hand's own axes: across (to the
thumb), along, out of the palm; in his size."""
import json
import os
import sys

import numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation as Ro

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paper as P
from hands import FING
from stage import *

arg = lambda k, d: type(d)(sys.argv[sys.argv.index(k) + 1]) if k in sys.argv else d
PRESS = 0.0008      # how far flesh gives way
EASY = np.array([26, 20, 9, 2, 28, 22, 10, 0, 31, 25, 11, -2, 34, 28, 13, -5, 0, 34, 6, 6], float)      # what a hand does by itself when it lies along something


class Section:
    """The sheet seen from its foot: a line that curls up at its right."""

    def __init__(self):
        s = np.linspace(0, P.WIDE, 401); a = np.radians(P.CURL) * (s / P.WIDE) ** 2; d = s[1]; self.s = s; self.x = np.r_[0, np.cumsum(np.cos(a[:-1])) * d]; self.z = np.r_[0, np.cumsum(np.sin(a[:-1])) * d]; self.a = a; self.g = np.array([np.interp(P.AT[0], s, self.x), P.AT[1], np.interp(P.AT[0], s, self.z)])

    def off(self, q):
        """Points in the sheet's own axes (right, up, print), from where it is held: how far over the print (-: behind it), how far along from its left edge, how far up."""
        w = q + self.g; k = np.argmin((w[:, None, 0] - self.x) ** 2 + (w[:, None, 2] - self.z) ** 2, axis=1); a = self.a[k]; return -np.sin(a) * (w[:, 0] - self.x[k]) + np.cos(a) * (w[:, 2] - self.z[k]), self.s[k] + np.cos(a) * (w[:, 0] - self.x[k]) + np.sin(a) * (w[:, 2] - self.z[k]), w[:, 1]


def fit(rig, spin):
    h = rig.hands[1]; J = rig.J[IX['hand.R']]; local = lambda x: (h.shape(x) - J) @ h.F.T; sec = Section(); q = h.q; th = h.tw > 0.6; T = h.tb; own = [(h.w[:, j] > 0.75) & ~th for j in range(4)]; along = [(q - f['k']) @ f['d'] / f['L'] for f in h.fing]
    pad = [(q - f['k']) @ f['n'] > 0.35 * ((q - f['k']) @ f['n'])[f['m']].max() for f in h.fing]; end, mid = [own[j] & pad[j] & (along[j] > 0.80) for j in range(4)], [own[j] & pad[j] & (along[j] > 0.46) & (along[j] < 0.73) for j in range(4)]
    tt, tn = (q - T['k']) @ T['d'] / T['L'], (q - T['k']) @ T['n']; tm = h.tw > 0.99; tend = tm & (tn > 0.3 * tn[tm].max()) & (tt > 0.80); some = np.arange(len(q)) % 2 == 0
    # the sheet as it would lie: its right toward his wrist, its print out of the palm
    a = np.radians(spin); right = np.array([np.sin(a), -np.cos(a), 0.0]); up = np.array([np.cos(a), np.sin(a), 0.0]); R0 = np.stack([right, up, np.cross(right, up)], 1); tilt = Ro.from_rotvec(R0[:, 1] * np.radians(np.interp(P.AT[0], sec.s, np.degrees(sec.a)))).as_matrix(); R0 = tilt @ R0; c0 = np.array([0.012, 0.128, 0.030]) * h.s

    def look(x):
        R_ = Ro.from_rotvec(x[:3]).as_matrix() @ R0; c = c0 + x[3:6]; v = local(x[6:]); return R_, c, v, sec.off((v - c) @ R_)

    def cost(x, full=False):
        R_, c, v, (o, s, u) = look(x); on = (s < P.WIDE - 0.002) & (u > -P.TALL / 2); f = lambda m: m & on; e = []
        for j in range(4):      # every finger's end lies on the back, its middle nearly
            e += [500 * (np.sort(-o[end[j]])[:6].mean() - 0.0) * (1.0 if j < 3 else 0.7), 60 * max(np.sort(-o[mid[j]])[:6].mean() - 0.004, 0)]
        e += [500 * np.sort(o[tend])[:6].mean()]; b = f(~th & (h.w.max(1) > 0.5)); t_ = f(th & (h.tw > 0.8)); e += list(700 * np.sort(np.minimum(-o[b] + PRESS, 0))[:14] if b.sum() > 14 else np.zeros(14)); e += list(700 * np.sort(np.minimum(o[t_] + PRESS, 0))[:14] if t_.sum() > 14 else np.zeros(14))
        tip, i_, m_ = v[tend].mean(0), v[end[0]].mean(0), v[mid[1]].mean(0); e += list(30 * (R_.T @ (tip - (0.45 * i_ + 0.25 * v[mid[0]].mean(0) + 0.30 * v[end[1]].mean(0))))[:2])      # his thumb presses against first and middle finger
        e += list(9 * (np.array([s[tend].mean() - P.AT[0], u[tend].mean() - (P.AT[1])])) * 3)      # and that is where the sheet was taken
        p = x[6:]; e += list(0.05 * (p - EASY) * np.r_[np.tile([1, 1, 1, 1.6], 4), 1.0, 0.8, 1.0, 1.0]); e += [0.12 * max(p[k] - 48, 0) for k in (0, 4, 8, 12)] + [0.25 * max(-p[k], 0) for k in (1, 2, 5, 6, 9, 10, 13, 14)] + [0.25 * max(abs(p[16]) - 22, 0), 0.25 * max(p[17] - 60, 0), 0.25 * max(-12 - p[18], 0), 0.25 * max(-12 - p[19], 0)]; e += list(1.6 * x[:3])
        return (np.array(e), o, s, u, v, R_, c) if full else np.array(e)
    best = None
    for tip_ in (0.0, 0.25, -0.25):
        x0 = np.r_[0, 0, 0, 0, 0, 0, EASY]; x0[:3] = R0[:, 1] * tip_; b = least_squares(cost, x0, diff_step=1e-3, x_scale=np.r_[np.full(3, 0.3), np.full(3, 0.02), np.full(20, 12.0)], max_nfev=60); best = b if best is None or b.cost < best.cost else best
    e, o, s, u, v, R_, c = cost(best.x, True); on = (s < P.WIDE - 0.002) & (u > -P.TALL / 2); p = best.x[6:].round(1); b = on & ~th & (h.w.max(1) > 0.5); t_ = on & th & (h.tw > 0.8)
    print('spin %3.0f  cost %6.1f | behind it, ends (mm): %s, thumb over it %.1f | through it: fingers %.1f, thumb %.1f mm | the edge %.0f mm from his web' % (spin, best.cost, ' '.join('%.1f' % (-1000 * np.sort(o[m])[-6:].mean()) for m in end), 1000 * np.sort(o[tend])[:6].mean(), 1000 * max(o[b].max(), 0), 1000 * max(-o[t_].min(), 0), 1000 * (np.linalg.norm(c))))
    return dict(pose=p.tolist(), rel=(h.F.T @ R_).round(5).tolist(), at=(h.F.T @ c).round(5).tolist(), spin=spin, cost=best.cost)


if __name__ == '__main__':
    r = fit(Rig(), arg('--spin', 25.0)); p = r['pose']; print('   sheet=dict(' + ', '.join(f'{n}=({p[4 * i]:g}, {p[4 * i + 1]:g}, {p[4 * i + 2]:g}, {p[4 * i + 3]:g})' for i, n in enumerate((*FING, 'thumb'))) + ')')
    if '--out' in sys.argv:
        json.dump(r, open(arg('--out', ''), 'w'))
