"""The building site's and the office's loops, while he does nothing in them himself: from the first frame of his act and back to it exactly.

  WORK=constructsafe|finmind python acts/site_more.py [watches] [you] [follows]      writes build/3d/character/P/anim/{site,mind}_<piece>.npz

watches   the site: over the groundworks, the site office, the one on the boards. The office: the counters, the belt, the checks. Something pleases him.
you       you point at him or arrive: his eyes come up to you, then his face, a warm look, a nod at the model, and back to it.
follows   the site: somebody comes in by the gate, and he sees them checked. The office: an answer rides through the checks; his brow goes up as it passes, and he nods."""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from acts import work_set as G
from acts.moves import *
from acts.work_more import Stand, taps

SITE = G.CLIP == 'site'; S = X.E['small']
ACT = 'site_hats' if SITE else 'mind_slip'
# places in the models (metres, as he sees them), and how far his head goes to them from where it rests: (yaw, up, tilt)
if SITE:
    ROOM, NEAR, FAR, LAST, WAY = (1.6, 1.0, 1.6), (-1.55, 1.2, 3.25), (-4.7, 1.2, -3.0), (2.25, 4.5, -1.55), ((-7.2, 1.0, 2.1), (-5.6, 1.0, 2.05), (-3.6, 1.0, 1.2))
    H_NEAR, H_FAR, H_LAST, H_YOU, H_IN, H_ON = (-5, -3.5, 1.5), (-15, 5.5, -2.5), (-9, 10, -1.5), (26.5, 21.5, -5.5), (-13, -1, -2.0), (-5, -4, 1.0)
else:
    ROOM, NEAR, FAR, LAST, WAY = (-1.6, 1.0, 1.2), (2.90, 0.9, -0.6), (-4.6, 1.2, -1.4), (2.90, 1.0, 0.0), ((2.90, 0.9, -1.0), (2.90, 1.0, 0.0), (2.90, 0.9, 1.3))
    H_NEAR, H_FAR, H_LAST, H_YOU, H_IN, H_ON = (13, -9, 2.0), (-8, 2.5, -2.0), (12, -7, 1.5), (31, 19, 2.0), (14, -9, 2.5), (10, -5, 0.5)


class Lean(Stand):
    def hold(self, chest, head, down, over, sh, fl=None):
        """His body moves; his left stays on the model, and so does his right, or it is in his pocket."""
        self.move(chest, head, down, over, sh, held='' if SITE else 'R'); e = {s: unit(self.p0[:, IX['loarm.' + s]] - (self.p0[:, IX['uparm.' + s]] + self.p0[:, IX['hand.' + s]]) / 2) for s in 'LR'}
        for s in 'LR' if SITE else 'L':
            j = IX['hand.' + s]; self.arm(s, self.p0[:, j], self.R0[:, j], np.ones(self.N), e[s]); self.ease(s, self.tips(s, self.o['fingers' + s] if s == 'R' or fl is None else fl, 'knuckles'), np.ones(self.N), (4.0, 4.0, 4.0)); q = np.linalg.norm(self.p[:, j] - self.p0[:, j], axis=1); print('  hand %s moves %.2f px on the model' % (s, q.max() * G.SIZE))


def way(c, legs):
    """legs: [(from, there by, how far his head goes)]: his head goes there and stays until it goes on. All three turns."""
    ks = []; was = (0.0, 0.0, 0.0)
    for a, b, h in legs:
        ks += [(a, was), (b, h)]; was = h
    return tuple(c.k(*[(a, h[i]) for a, h in ks]) for i in range(3))


def watches(rig, act):
    c = Lean(rig, act, 10.0); t, k = c.u, c.k; br = 0.5 - 0.5 * np.cos(2 * np.pi * 3 * t / c.T); calm = 1 - 0.92 * np.exp(-((t - 7.45) / 0.75) ** 4); cyc = lambda n, ph=0.0: c.cyc(n, ph) * calm; part = lambda h, q: tuple(q * x for x in h)
    head = way(c, ((0.72, 1.42, H_FAR), (2.40, 3.05, (0, 0, 0)), (3.74, 4.42, H_NEAR), (5.05, 5.66, H_LAST), (6.26, 7.02, (0, 0, 0)), (7.84, 8.46, part(H_NEAR, 0.4)), (8.96, 9.6, (0, 0, 0)))); head = (head[0] + 0.4 * cyc(3, 0.3), head[1] + 0.4 * cyc(4, 1.0), head[2] + 0.4 * cyc(1, 2.6))
    q = way(c, ((0.86, 1.70, part(H_FAR, 0.24)), (2.40, 3.15, (0, 0, 0)), (3.80, 4.62, part(H_NEAR, 0.24)), (5.10, 5.80, part(H_LAST, 0.24)), (6.20, 7.10, (0, 0, 0)), (7.80, 8.50, part(H_NEAR, 0.1)), (8.90, 9.4, (0, 0, 0)))); chest = (q[0] + 0.7 * cyc(1, 0.4), 0.4 * q[1] + 1.4 * br + 0.4 * cyc(1, 2.0), q[2] + 0.6 * cyc(1, 1.1)); fl = taps(c, (4.70, 4.96) if SITE else (8.60, 8.86))
    c.hold(chest, head, -0.0012 * br, (0.0030 * cyc(1, 0.9), 0.0016 * cyc(2, 0.2)), dict(L=1.0 * br + 0.3 * cyc(1, 0.2), R=1.2 * br), fl)
    ex, gaze, hh = c.face(((0, None), (0.9, dict(S, browOutR=0.30, browOutL=0.15, smileL=0.45, smileR=0.32, press=0.15)), (2.75, None), (3.80, dict(S, browOutR=0.62, browOutL=0.30, knit=0.18, smileL=0.42, smileR=0.25)), (5.45, dict(X.E['warm'], smileL=0.90, smileR=0.62, browOutL=0.45)), (6.9, None), (8.1, dict(S, browOutL=0.34, browOutR=0.18, smileL=0.50, smileR=0.36)), (9.1, None)), blinks(t, ((0.70, 1.0), (3.72, 1.0), (6.80, 1.0))), c.look((0.62, FAR), (2.62, ROOM), (3.66, NEAR), (4.98, LAST), (6.72, ROOM), (7.74, NEAR), (9.04, ROOM)))
    return c.done('watches', fingersL=fl, fingersR=c.o['fingersR'], face=ex, gaze=gaze, head=hh)


def you(rig, act):
    c = Lean(rig, act, 3.8); t, k = c.u, c.k; br = 0.5 - 0.5 * np.cos(2 * np.pi * t / c.T); y, u, l = H_YOU
    chest = (k((0.22, 0.0), (0.86, 0.10 * y), (2.35, 0.09 * y), (3.2, 0.0)), k((0.22, 0.0), (0.86, 2.4 if SITE else 0.8), (2.35, 2.1 if SITE else 0.7), (3.25, 0.0)) + 0.8 * br, k((0.9, -1.4), (2.3, -1.1), (3.2, 0.0)))
    head = (k((0.16, 0.0), (0.68, 1.03 * y), (1.00, y), (2.05, y), (2.72, 0.02 * y), (3.3, 0.0)), k((0.16, 0.0), (0.40, -1.0), (0.76, u + 1.0), (1.14, u), (1.34, u - 4.0), (1.60, u + 0.6), (2.05, u), (2.74, -0.8), (3.3, 0.0)), k((0.7, l), (2.05, 1.1 * l), (2.7, 0.0)))
    c.hold(chest, head, k((0.9, 0.0016), (2.3, 0.0010)), (k((0.9, 0.0040), (2.2, 0.0034)), k((0.9, 0.0030), (2.2, 0.0020))) if SITE else (k((0.9, -0.0010)), k((0.9, -0.0030), (2.2, -0.0020))), dict(L=0.8 * br, R=0.8 * br)); us = c.o['cam'] + darts(t, 12, 0.0)
    ex, gaze, hh = c.face(((0, None), (0.12, dict(X.E['warm'], smileL=0.92, smileR=0.74, browOutL=0.55, browOutR=0.62, browInL=0.30, browInR=0.30)), (2.12, None)), blinks(t, ((0.18, 1.0), (2.10, 1.0))), c.look((0.10, us), (2.06, ROOM)))
    return c.done('you', fingersL=c.o['fingersL'], fingersR=c.o['fingersR'], face=ex, gaze=gaze, head=hh)


def follows(rig, act):
    c = Lean(rig, act, 4.4); t, k = c.u, c.k; br = 0.5 - 0.5 * np.cos(2 * np.pi * t / c.T); a, b = H_IN, H_ON; out, line, inside = (np.array(x, float) for x in WAY)
    chest = (k((0.3, 0.0), (0.95, 0.28 * a[0]), (2.5, 0.28 * b[0]), (3.1, 0.2 * b[0]), (3.9, 0.0)), k((0.3, 0.0), (0.95, 0.3 * a[1]), (2.3, 0.3 * b[1]), (3.6, 0.0)) + 0.7 * br, k((1.0, 1.0), (2.5, -0.8), (3.8, 0.0)))
    head = (k((0.18, 0.0), (0.74, 1.03 * a[0]), (1.00, a[0]), (2.30, b[0]), (3.05, b[0]), (3.85, 0.0)), k((0.18, 0.0), (0.74, a[1]), (1.4, 0.5 * (a[1] + b[1])), (2.2, b[1]), (2.48, b[1] - 4.5), (2.78, b[1]), (3.05, b[1]), (3.8, 0.0)), k((0.7, a[2]), (2.4, b[2]), (3.8, 0.0)))
    c.hold(chest, head, k((1.0, -0.0014), (2.4, 0.0)), (k((1.0, -0.0030), (2.5, -0.0040)), k((1.0, -0.0030), (2.4, 0.0))), dict(L=0.8 * br, R=0.8 * br)); u_ = S5(0.80, 1.50, t)[:, None]; v_ = S5(1.50, 2.30, t)[:, None]; walk = c.at((out * (1 - u_) + line * u_) * (1 - v_) + inside * v_)
    ex, gaze, hh = c.face(((0, None), (0.12, dict(X.E['notice'], smileL=0.50, smileR=0.34, wideL=0.2, wideR=0.2)), (0.9, dict(S, browOutR=0.45, browOutL=0.2, knit=0.15)), (1.55, dict(S, browOutR=0.95, browOutL=0.75, browInL=0.3, browInR=0.35, smileL=0.78, smileR=0.52)), (3.1, None)), blinks(t, ((0.16, 0.9), (2.30, 1.0))), c.look((0.08, walk), (3.10, ROOM)))
    return c.done('follows', fingersL=c.o['fingersL'], fingersR=c.o['fingersR'], face=ex, gaze=gaze, head=hh)


PIECES = dict(watches=watches, you=you, follows=follows)

if __name__ == '__main__':
    rig = Rig(); act = np.load(os.path.join(B.D, 'P', 'anim', ACT + '.npz'))
    for w in [x for x in sys.argv[1:] if not x.startswith('--')] or PIECES:
        d = PIECES[w](rig, act)
        for x in ('dx', 'wag', 'marks', 'events', 'what', 'hat', 'hat_at', 'hat_M', 'slip', 'slip_at', 'slip_M'):
            d.pop(x, None)
        np.savez(os.path.join(B.D, 'P', 'anim', f'{G.CLIP}_{w}.npz'), **d); print('PIECE', w, len(d['R']), 'frames')
