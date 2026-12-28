"""The Work store, while nobody tests anything: hand on the roof, the other at his beard, from the first frame of the act and back to it exactly.

  python acts/work_more.py [watches] [you] [follows]      writes build/3d/character/P/anim/store_<piece>.npz

watches   he minds his store: his eyes go from one shopper to the next and his head comes after them, a finger taps the roof twice, something pleases him.
you       you point at him or arrive: his eyes come up to you, then his face, a warm look, a nod at the store, and back to it.
follows   somebody comes in: he sees them at the door, follows them over the line, his brow goes up as they are counted, and he nods."""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from acts import work_set as G
from acts.moves import *

ROOM, DEEP, LINE, STREET, TABLE, INSIDE, SHELF = G.ROOM, G.TILL, G.DOOR, G.STREET, G.TABLE, G.INSIDE, (-0.4, 1.2, -1.6)


class Stand(Clip):
    def __init__(self, rig, act, long):
        super().__init__(rig, act, 0, long); t, T1 = self.u, self.T; self.cyc = lambda n, ph=0.0: np.sin(2 * np.pi * n * t / T1 + ph) - np.sin(ph)

    def hold(self, chest, head, down, over, sh, fl=None):
        """His body moves; his left stays on the roof, his right at his beard."""
        self.move(chest, head, down, over, sh, held=''); j = IX['hand.L']; e0 = unit(self.p0[:, IX['loarm.L']] - (self.p0[:, IX['uparm.L']] + self.p0[:, j]) / 2); self.arm('L', self.p0[:, j], self.R0[:, j], np.ones(self.N), e0); self.stay('R', 'head')
        self.ease('L', self.tips('L', self.o['fingersL'] if fl is None else fl, 'knuckles'), np.ones(self.N), (4.0, 4.0, 4.0)); self.ease('R', self.tips('R', self.o['fingersR'], 0), np.ones(self.N))
        q = np.linalg.norm(self.p[:, j] - self.p0[:, j], axis=1); print('  his left hand moves %.2f px on the roof' % (q.max() * G.SIZE))

    def at(self, way):      # (a place in the store, or one per frame)
        e = self.p[:, IX['head']] + [0, 0, 0.10]; return e + 4.0 * unit(G.Set(self.rig.floor).pt(np.asarray(way, float)) - e)

    def look(self, *ks):
        """[(moment, where)]: the eyes jump there, in two or three pictures, and are never quite still."""
        g = self.o['gaze'] + 0.0
        for a, w in ks:
            j = ss(a, a + 0.075, self.u)[:, None]; g = g * (1 - j) + (w if isinstance(w, np.ndarray) else self.at(w)) * j
        return g + 0.35 * darts(self.u, 9, 0.0) * (1 - self.ends(0.3))[:, None]


def taps(c, when):
    """His first finger lifts off the roof and comes down again."""
    w = sum(np.sin(np.pi * np.clip((c.u - x) / 0.22, 0, 1)) ** 2 for x in when)[:, None]; d = np.zeros(20); d[0:3] = -15.0, 5.0, 2.0; d[4] = -3.0; return c.o['fingersL'] + w * d


def watches(rig, act):
    """Three looks into the room, and after each he is back where he began: so he can turn to you, or to the door, within three seconds of being asked."""
    c = Stand(rig, act, 10.0); t, k = c.u, c.k; br = 0.5 - 0.5 * np.cos(2 * np.pi * 3 * t / c.T); calm = 1 - 0.92 * np.exp(-((t - 7.45) / 0.75) ** 4); cyc = lambda n, ph=0.0: c.cyc(n, ph) * calm      # (his slow sway rests where he is back)
    chest = (0.7 * cyc(1, 0.4) + k((0.9, 0.0), (1.7, -3.0), (2.4, -2.4), (3.15, 0.0), (3.8, 0.0), (4.6, 3.4), (5.5, 6.4), (6.2, 5.8), (7.1, 0.0), (7.8, 0.0), (8.5, -1.8), (9.4, 0.0)), 1.4 * br + 0.4 * cyc(1, 2.0), 0.6 * cyc(1, 1.1)); sway = (0.0030 * cyc(1, 0.9), 0.0016 * cyc(2, 0.2))
    head = (k((0.70, 0.0), (1.42, -8.0), (2.40, -7.0), (3.05, 0.0), (3.74, 0.0), (4.44, 13.0), (4.92, 13.6), (5.60, 23.0), (6.26, 22.0), (7.02, 0.0), (7.80, 0.0), (8.44, -5.0), (8.96, -4.4), (9.6, 0.0)) + 0.4 * cyc(3, 0.3), k((0.72, 0.0), (1.42, 2.6), (2.40, 1.8), (3.05, 0.0), (3.76, 0.0), (4.40, -8.0), (4.90, -7.0), (5.58, -3.2), (5.78, -2.8), (5.98, -5.8), (6.24, -2.6), (7.02, 0.0), (7.84, 0.0), (8.44, -4.2), (8.96, -3.6), (9.6, 0.0)) + 0.4 * cyc(4, 1.0), k((0.8, 0.0), (1.5, -2.0), (2.4, -1.6), (3.1, 0.0), (3.8, 0.0), (4.5, 1.8), (5.6, 3.0), (6.2, 2.2), (7.1, 0.0), (7.9, 0.0), (8.5, -1.2), (9.5, 0.0)) + 0.4 * cyc(1, 2.6))
    fl = taps(c, (4.62, 4.94)); c.hold(chest, head, -0.0012 * br, sway, dict(L=1.0 * br + 0.3 * cyc(1, 0.2), R=1.4 * br), fl)
    ex, gaze, hh = c.face(((0, None), (0.9, dict(X.E['small'], browOutR=0.30, browOutL=0.15, smileL=0.45, smileR=0.32, press=0.15)), (2.75, None), (3.80, dict(X.E['small'], browOutR=0.62, browOutL=0.30, knit=0.18, smileL=0.42, smileR=0.25)), (5.75, dict(X.E['warm'], smileL=0.90, smileR=0.62, browOutL=0.45)), (6.9, None), (8.1, dict(X.E['small'], browOutL=0.34, browOutR=0.18, smileL=0.50, smileR=0.36)), (9.1, None)), blinks(t, ((0.70, 1.0), (3.76, 1.0), (6.80, 1.0))), c.look((0.62, DEEP), (1.70, TABLE), (2.62, ROOM), (3.68, LINE), (4.70, (3.0, 1.0, 0.8)), (4.98, STREET), (6.72, ROOM), (7.74, SHELF), (9.04, ROOM)))
    return c.done('watches', fingersL=fl, fingersR=c.o['fingersR'], face=ex, gaze=gaze, head=hh)


def you(rig, act):
    c = Stand(rig, act, 3.8); t, k, cyc = c.u, c.k, c.cyc; br = 0.5 - 0.5 * np.cos(2 * np.pi * t / c.T)
    chest = (k((0.22, 0.0), (0.86, 3.4), (2.35, 3.0), (3.2, 0.0)), k((0.22, 0.0), (0.86, 1.6), (2.35, 1.4), (3.25, 0.0)) + 0.8 * br, k((0.9, -1.8), (2.3, -1.4), (3.2, 0.0)))
    head = (k((0.16, 0.0), (0.68, 34.5), (1.00, 33.0), (2.05, 33.0), (2.72, 0.6), (3.3, 0.0)), k((0.16, 0.0), (0.40, -1.0), (0.76, 18.0), (1.14, 16.2), (1.34, 12.4), (1.60, 17.0), (2.05, 16.4), (2.74, -0.8), (3.3, 0.0)), k((0.7, 2.4), (2.05, 2.8), (2.7, 0.0)))
    c.hold(chest, head, k((0.9, 0.0016), (2.3, 0.0010)), (k((0.9, 0.0060), (2.2, 0.0050)), k((0.9, 0.0030), (2.2, 0.0020))), dict(L=0.8 * br, R=1.0 * br)); us = c.o['cam'] + darts(t, 12, 0.0)
    ex, gaze, hh = c.face(((0, None), (0.12, dict(X.E['warm'], smileL=0.92, smileR=0.74, browOutL=0.55, browOutR=0.62, browInL=0.30, browInR=0.30)), (2.12, None)), blinks(t, ((0.18, 1.0), (2.10, 1.0))), c.look((0.10, us), (2.06, ROOM)))
    return c.done('you', fingersL=c.o['fingersL'], fingersR=c.o['fingersR'], face=ex, gaze=gaze, head=hh)


def follows(rig, act):
    c = Stand(rig, act, 4.4); t, k, cyc = c.u, c.k, c.cyc; br = 0.5 - 0.5 * np.cos(2 * np.pi * t / c.T)
    chest = (k((0.3, 0.0), (0.95, 6.5), (2.5, -1.5), (3.1, -1.5), (3.9, 0.0)), k((0.3, 0.0), (0.95, -3.0), (2.3, -2.4), (3.6, 0.0)) + 0.7 * br, k((1.0, 1.4), (2.5, -1.2), (3.8, 0.0)))
    head = (k((0.18, 0.0), (0.74, 23.0), (1.00, 22.6), (2.30, 1.0), (3.05, 0.4), (3.85, 0.0)), k((0.18, 0.0), (0.74, -3.6), (1.4, -8.4), (2.2, -4.6), (2.48, -8.6), (2.78, -3.6), (3.05, -3.4), (3.8, 0.0)), k((0.7, 3.0), (1.6, 1.0), (2.4, -2.4), (3.8, 0.0)))
    c.hold(chest, head, k((1.0, -0.0014), (2.4, 0.0)), (k((1.0, -0.0040), (2.5, -0.0060)), k((1.0, -0.0040), (2.4, 0.0))), dict(L=0.8 * br, R=1.0 * br)); w = S5(0.95, 2.15, t); u_ = S5(0.95, 1.50, t)[:, None]; v_ = S5(1.40, 2.15, t)[:, None]; walk = c.at((np.array(STREET) * (1 - u_) + np.array(LINE) * u_) * (1 - v_) + np.array(INSIDE) * v_)
    ex, gaze, hh = c.face(((0, None), (0.12, dict(X.E['notice'], smileL=0.50, smileR=0.34, wideL=0.2, wideR=0.2)), (0.9, dict(X.E['small'], browOutR=0.45, browOutL=0.2)), (1.55, dict(X.E['small'], browOutR=0.95, browOutL=0.75, browInL=0.3, browInR=0.35, smileL=0.78, smileR=0.52)), (3.1, None)), blinks(t, ((0.16, 0.9), (2.30, 1.0))), c.look((0.08, walk), (3.10, ROOM)))
    return c.done('follows', fingersL=c.o['fingersL'], fingersR=c.o['fingersR'], face=ex, gaze=gaze, head=hh)


PIECES = dict(watches=watches, you=you, follows=follows)

if __name__ == '__main__':
    rig = Rig(); act = np.load(os.path.join(B.D, 'P', 'anim', 'store_counts.npz'))
    for w in [x for x in sys.argv[1:] if not x.startswith('--')] or PIECES:
        d = PIECES[w](rig, act)
        for x in ('dx', 'wag', 'marks', 'events', 'what'):
            d.pop(x, None)
        np.savez(os.path.join(B.D, 'P', 'anim', f'store_{w}.npz'), **d); print('PIECE', w, len(d['R']), 'frames')
