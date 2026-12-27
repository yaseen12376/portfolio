"""A hand round a ball, or flat on a dome: where the ball's middle must be in the hand (across, along, out of the palm), and how far each finger bends, so that
every pad touches and nothing goes in.   python hold_ball.py   prints the grips of the case study (acts/case.py: GRIP, CAP, DOME)"""
import os
import sys

import numpy as np
from scipy.optimize import least_squares

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from acts import case_set as G
from hands import vec
from pose import POSE
from stage import *


def fit(rig, s, r, pose, C, pads, soft=0.0012, keep=0.0006, near=0.0):
    """pads: weights of the four fingers' ends, the thumb's, the palm. C: a first guess."""
    i = 'LR'.index(s); h = rig.hands[i]; J = rig.J[IX['hand.' + s]]; p0 = vec(POSE[pose] if isinstance(pose, str) else pose); q = h.q
    ends = [f['m'] & ((q - f['k']) @ f['d'] > f['L'] - 0.030) for f in h.fing] + [(h.tw > 0.99) & ((q - h.tb['k']) @ h.tb['d'] > h.tb['L'] - 0.030)]; palm = (h.tw < 0.5) & (q[:, 1] > 0.035) & (q[:, 1] < 0.080) & (q[:, 2] > 0.004)

    def make(x):
        p = p0.copy(); d = x[3:] * 30
        for j in range(4):
            p[4 * j] += d[2 * j]; p[4 * j + 1] += d[2 * j + 1]; p[4 * j + 2] += 0.45 * d[2 * j + 1]
        p[17] += d[8]; p[18] += d[9]; p[19] += 0.6 * d[9]; return p

    def gaps(x):
        v = (h.shape(make(x)) - J) @ h.F.T; return np.linalg.norm(v - x[:3], axis=1) - r

    def cost(x):
        g = gaps(x); e = [w * (g[m].min() + soft) * 40 for w, m in zip(pads, ends + [palm])]; inside = np.minimum(g + 1.5 * soft, 0); return np.r_[e, 12 * np.sqrt((inside ** 2).sum() + 1e-12), np.sort(inside)[:12] * 30, keep * 30 * x[3:], near * (x[:3] - C)]
    best = min((least_squares(cost, np.r_[np.asarray(C) + dc, np.zeros(10)], diff_step=1e-3, x_scale=np.r_[np.full(3, 0.02), np.ones(10)], max_nfev=60) for dc in ([0, 0, 0], [0, 0, 0.008], [0, -0.01, 0.004])), key=lambda o: o.cost)
    g = gaps(best.x); print('%s %s: middle %s; pads %s palm %.4f; deepest %.4f, %d points in' % (s, pose if isinstance(pose, str) else '', np.round(best.x[:3], 4), np.round([g[m].min() for m in ends], 4), g[palm].min(), g.min(), (g < -0.003).sum())); p = np.round(make(best.x), 1)
    print('   dict(at=(%.4f, %.4f, %.4f), index=(%g, %g, %g, %g), middle=(%g, %g, %g, %g), ring=(%g, %g, %g, %g), little=(%g, %g, %g, %g), thumb=(%g, %g, %g, %g))' % (*best.x[:3], *p)); return best.x[:3], p


if __name__ == '__main__':
    rig = Rig()
    CAP = dict(index=(22, 34, 16, 4), middle=(26, 38, 18, 0), ring=(30, 40, 18, -3), little=(32, 42, 18, -7), thumb=(-16, 22, 6, 10)); w = sys.argv[1:] or ['side', 'cap', 'knob']
    if 'side' in w:
        fit(rig, 'R', G.RIM, 'steady', (0.0, 0.080, 0.215), (1, 1, 1, 0.8, 0.6, 1.2))
    if 'cap' in w:      # the ball in the hollow of the palm, the fingers down over it
        fit(rig, 'R', G.BALL, CAP, (0.002, 0.070, 0.044), (0.5, 0.8, 0.5, 0.2, 0.5, 2.0))
    if 'knob' in w:      # the ball between the thumb and the fingers
        fit(rig, 'L', G.BALL, 'knob', (0.006, 0.092, 0.046), (1, 1, 0.8, 0.0, 1.2, 0.0), keep=0.003, near=2.0)
