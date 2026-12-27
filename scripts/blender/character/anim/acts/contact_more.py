"""Contact, while nothing happens: he leans on the edge of the card, arms and ankles crossed, from the pose that was signed off and back to it exactly.

  python acts/contact_more.py [leans]      writes build/3d/character/P/anim/contact_<loop>.npz

leans   he breathes, his folded arms with him; he looks over at the card beside him, over it, and back to you with a small smile.
        The shoulder that leans stays on the card's edge all the time."""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from acts.moves import *

FPS, LONG = 30, 8.0
CARD = np.array([0.62, -0.10, 0.52])      # what he looks at on the card: from the shoulder that leans on it, to the picture's right; how high over the floor


def folded(c):
    """His arms stay folded: each hand lies on the other arm, and goes with it as he breathes."""
    for s, o in (('R', 'uparm.L'), ('L', 'chest'), ('R', 'chest')):
        j, b = IX['hand.' + s], IX[o]; M = c.R[:, b] @ np.swapaxes(c.R0[:, b], 1, 2)
        c.arm(s, c.p[:, b] + np.einsum('fij,fj->fi', M, c.p0[:, j] - c.p0[:, b]), M @ c.R0[:, j], np.ones(c.N), unit(c.p0[:, IX['loarm.' + s]] - (c.p0[:, IX['uparm.' + s]] + c.p0[:, j]) / 2))


def leans(rig):
    act = np.load(os.path.join(B.D, 'P', 'anim', 'pose_contact_a.npz')); over = np.zeros(2)
    for turn_ in range(3):      # (the shoulder on the card's edge: what it would move is taken off his hips)
        c = Clip(rig, act, 0, LONG); t, T1, k, N = c.u, c.T, c.k, c.N; cyc = lambda n, ph=0.0: np.sin(2 * np.pi * n * t / T1 + ph) - np.sin(ph); br = 0.5 - 0.5 * np.cos(2 * np.pi * 2 * t / T1); j = lambda a: ss(a, a + 0.07, t)[:, None]
        over = np.zeros((N, 2)) if turn_ == 0 else over; chest = (1.2 * cyc(1, 0.4), 1.7 * cyc(2, -1.2), 0.9 * cyc(1, 1.1)); sh = dict(L=0.5 * cyc(2, -1.2), R=2.0 * cyc(2, -1.2)); drift = (1.5 * cyc(1, 1.9) + 0.6 * cyc(3, 0.3), 1.1 * cyc(2, -2.0) + 0.4 * cyc(3, 1.0), 1.0 * cyc(1, 2.6))      # (he breathes, and his head is never quite still)
        head = (k((1.95, 0.0), (2.60, 23.0), (3.25, 21.5), (4.55, 24.0), (5.25, 1.0), (6.4, -0.8)), k((1.6, 0.7), (2.60, -7.0), (4.5, -8.5), (5.25, 1.4), (6.6, 0.2)), k((2.60, -2.4), (4.5, -3.0), (5.4, 1.4), (6.6, 0.4)))
        head = tuple(h + e for h, e in zip(head, drift)); c.move(chest, head, -0.0014 * br, (over[:, 0], over[:, 1]), sh, held=''); d = c.p[:, IX['uparm.L']] - c.p0[:, IX['uparm.L']]; over = over - d[:, :2]
    print('  the shoulder on the edge moves %.2f px at most' % (np.abs(d[:, 0]).max() * PX)); folded(c)
    us = c.o['cam'] + darts(t, 12, 0.0); at = c.p0[:, IX['uparm.L']] * [1, 1, 0] + CARD + [0, 0, rig.floor]; read = np.stack([0.05 * np.sin(2 * np.pi * 0.9 * (t - 2.5)), 0 * t, -0.12 * S5(2.7, 4.4, t)], 1); gaze = us * (1 - j(1.86)) + (at + read) * j(1.86); gaze = gaze * (1 - j(4.72)) + us * j(4.72)
    c.wrists(); ex, gaze, hh = c.face(((0, None), (2.1, dict(X.E['small'], smileL=0.34, smileR=0.30, browOutR=0.15)), (4.85, dict(X.E['small'], smileL=0.62, smileR=0.48, browOutL=0.40, browOutR=0.25)), (6.6, None)), blinks(t, ((1.82, 1.0), (4.70, 1.1), (7.1, 1.0))), gaze)
    return c.done('leans', fingersL=c.o['fingersL'], fingersR=c.o['fingersR'], face=ex, gaze=gaze, head=hh)


LOOPS = dict(leans=leans)

if __name__ == '__main__':
    rig = Rig()
    for w in [x for x in sys.argv[1:] if not x.startswith('--')] or LOOPS:
        d = LOOPS[w](rig); d.pop('still', None); np.savez(os.path.join(B.D, 'P', 'anim', f'contact_{w}.npz'), **d); print('LOOP', w, len(d['R']), 'frames')
