"""What he does by himself in a case study while nothing happens: four short loops, each from a frame of an act and back to it exactly.

  python acts/case_more.py [stands holds waits aside]      writes build/3d/character/P/anim/case_<loop>.npz (after acts/case.py)

stands  beside the jar, a hand in his pocket: he breathes, his weight goes over a little, he looks at the piece and back to you
holds   one hand on the glass at his side: the same, and a finger of it taps, once
waits   before the arrow, his hand on his beard, reading
aside   beside the arrow, out of your way"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from acts import case_set as G
from acts.moves import *

FPS, LONG = 30, 5.0
FROM = dict(stands=('lift', 0), holds=('lift', round(8.30 * FPS)), waits=('next', 0), aside=('next', -1))


def loop(which, rig):
    of, f0 = FROM[which]; act = np.load(os.path.join(B.D, 'P', 'anim', f'case_{of}.npz')); c = Clip(rig, act, f0 % len(act['R']), LONG); t, T1, k, N = c.u, c.T, c.k, c.N; zero = 0 * t; cyc = lambda n, ph=0.0: np.sin(2 * np.pi * n * t / T1 + ph) - np.sin(ph)      # (whole turns: the end is the start)
    fl, fr = c.o['fingersL'], c.o['fingersR']; g0 = c.o['gaze']; us = c.o['cam'] + darts(t, dict(stands=6, holds=8, waits=9, aside=11)[which], 0.0); br = 0.5 - 0.5 * np.cos(2 * np.pi * t / T1 * 1.0); j = lambda a: ss(a, a + 0.07, t)[:, None]; sway = (0.0040 * cyc(1), 0.0015 * cyc(1, 0.6)); low = -0.0012 * br
    chest = (0.9 * cyc(1), 1.1 * cyc(1, -1.2) + 0.2 * cyc(2), 0.7 * cyc(1, 0.6)); sh = dict(L=1.1 * cyc(1, -1.2), R=1.1 * cyc(1, -1.2)); more = {k_: c.o[k_] for k_ in ('glass_c', 'glass_lean', 'glass') if k_ in c.o}
    if which == 'stands':
        c.move(chest, (k((1.10, 0.0), (1.55, 15.0), (2.70, 16.0), (3.20, 0.5), (3.9, -0.8)), k((0.7, 0.8), (1.55, -4.6), (2.7, -4.0), (3.2, 0.8), (4.0, 0.2)), k((1.55, -2.2), (2.7, -1.8), (3.3, 0.8))), low, sway, sh, held='R')
        gaze = us * (1 - j(1.02)) + (np.array([0.0, 0, rig.floor + 0.26])) * j(1.02); gaze = gaze * (1 - j(2.72)) + us * j(2.72); words = ((0, None), (1.2, dict(X.E['small'], smileL=0.5, smileR=0.42, browOutL=0.2)), (3.6, None)); bl = blinks(t, ((0.98, 1.0), (3.02, 1.0)))
    elif which == 'holds':
        c.move(chest, (k((1.3, 0.0), (1.85, -20.0), (2.9, -21.0), (3.5, -1.0), (4.2, 0.3)), k((0.9, 0.6), (1.85, 8.0), (2.9, 7.4), (3.5, 0.6)), k((1.85, 2.4), (2.9, 2.0), (3.6, -0.4))), 0.5 * low, (0.5 * sway[0], 0.5 * sway[1]), sh, held='L')
        i = IX['hand.R']; c.arm('R', c.p0[:, i], c.R0[:, i].copy(), np.ones(N), unit(c.p0[:, IX['loarm.R']] - (c.p0[:, IX['uparm.R']] + c.p0[:, i]) / 2)); tap = 11.0 * (np.exp(-((t - 3.72) / 0.055) ** 2) + np.exp(-((t - 3.98) / 0.055) ** 2)); fr = fr.copy(); fr[:, 0] -= tap
        gaze = g0 * (1 - j(1.24)) + us * j(1.24); gaze = gaze * (1 - j(2.92)) + g0 * j(2.92); words = ((0, None), (1.36, 'warm'), (3.2, None)); bl = blinks(t, ((1.20, 1.0), (3.30, 1.0)))
    elif which == 'waits':
        c.move(chest, (k((1.4, -5.0), (2.5, -6.0), (3.6, 1.0)), k((1.3, -1.4), (2.6, 0.6), (3.8, 0.8)), k((1.5, 3.4), (2.7, 4.2), (3.9, -0.4))), low, sway, sh, held='L'); c.stay('R', 'head'); rub = 0.0034 * np.sin(2 * np.pi * 3 * t / T1); c.arm('R', c.p[:, IX['hand.R']] + c.way('head', [0.15, 0, 1.0]) * rub[:, None], c.R[:, IX['hand.R']].copy(), np.ones(N), c.out('R'))
        e = S5(0.7, 2.1, t) * (1 - S5(3.1, 4.4, t)); gaze = g0 + np.array([0.55, 0, 0.02]) * e[:, None]; words = ((0, None), (1.1, dict(X.E['think'], lid=0.0, browOutR=1.0, knit=0.30, side=-0.4)), (3.3, None)); bl = blinks(t, ((0.62, 1.0), (3.05, 1.0)))
    else:
        c.move(chest, (k((0.9, 0.0), (1.38, -18.0), (2.30, -19.0), (2.86, 0.8), (3.6, 0.0)), k((0.8, 0.6), (1.38, -2.6), (2.3, -2.0), (2.9, 0.8)), k((1.38, 2.6), (2.3, 2.2), (3.0, -0.4))), low, sway, sh, held='L')
        gaze = us * (1 - j(0.82)) + (G.ARROW + [0, 0, rig.floor]) * j(0.82); gaze = gaze * (1 - j(2.34)) + us * j(2.34); words = ((0, None), (0.9, dict(X.E['small'], browOutL=0.3, browOutR=0.2, smileL=0.5, smileR=0.4)), (2.3, 'warm'), (3.9, None)); bl = blinks(t, ((0.78, 1.0), (2.60, 1.0)))
    c.wrists(); ex, gaze, hh = c.face(words, bl, gaze); return c.done(which, fingersL=fl, fingersR=fr, face=ex, gaze=gaze, head=hh, **more)


if __name__ == '__main__':
    rig = Rig()
    for w in [x for x in sys.argv[1:] if not x.startswith('--')] or FROM:
        d = loop(w, rig); np.savez(os.path.join(B.D, 'P', 'anim', f'case_{w}.npz'), **d); print('LOOP', w, len(d['R']), 'frames')
