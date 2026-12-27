"""Three short pieces of About, each from a frame of the act and back to it.

  python acts/about_more.py think|glance|again [name]      writes build/3d/character/P/anim/about_<piece>.npz (after acts/about.py)

think   before the act, over and over: his eyes read along the crooked word, his fingers move on his beard.
glance  after it, now and then: he looks over at the glass that runs, a small nod, and back to you.
again   you knock the word crooked: he hears it, looks at it, at you over his glasses, steps over and puts it back with one finger."""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from acts.about_set import *
from acts.moves import *
from acts.about import S as HERE, WE

FPS = 30
LONG = dict(think=5.0, glance=3.4, again=4.5)
FRAME = dict(think=0, glance=-1, again=-1)
DROP = 3.4      # degrees: how far it falls when you knock it


def film(which, rig=None, look=None):
    rig = rig or Rig(); act = np.load(os.path.join(B.D, 'P', 'anim', 'about.npz')); c = Clip(rig, act, FRAME[which] % len(act['R']), LONG[which]); t, T1, k, N = c.u, c.T, c.k, c.N; fl0 = rig.floor; zero = 0 * t; cyc = lambda n, ph=0.0: np.sin(2 * np.pi * n * t / T1 + ph) - np.sin(ph)      # (whole turns: the end is the start)
    slide = c.o['slide']; fr, fl = c.o['fingersR'], c.o['fingersL']; more = {}; us = c.o['cam'] + darts(t, 6, 0.0); TILT = np.repeat(act['tilt'][FRAME[which]], N); g0 = c.o['gaze']
    if which == 'think':
        c.move((0.8 * cyc(1), 0.9 * cyc(1, 1.2) + 0.5 * cyc(2), 0.6 * cyc(1, 0.6)), (k((1.4, -6.5), (2.5, -7.5), (3.6, 1.0)), k((1.3, -1.8), (2.6, 0.6), (3.8, 1.2)), k((1.5, 5.0), (2.7, 6.0), (3.9, -0.6))), 0.0010 * cyc(1, 0.8), (0.0020 * cyc(1), 0.0012 * cyc(1, 0.5)), dict(L=0.6 * cyc(1, 1.2), R=0.6 * cyc(1, 1.2)))
        c.stay('R', 'head'); rub = 0.0034 * np.sin(2 * np.pi * 3 * t / T1); c.arm('R', c.p[:, IX['hand.R']] + c.way('head', [0.15, 0, 1.0]) * rub[:, None], c.R[:, IX['hand.R']].copy(), np.ones(N), c.out('R'))
        e = S5(0.7, 2.1, t) * (1 - S5(3.1, 4.4, t)); far = on_word(0.3, 0.3, TILT, fl0); gaze = on_word(0.4 + 2.1 * e, 0.3, TILT, fl0); words = ((0, None), (1.1, dict(X.E['think'], lid=0.0, browOutR=1.0, knit=0.35, side=-0.55)), (3.3, None)); bl = blinks(t, ((0.62, 1.0), (3.05, 1.0)))
    elif which == 'glance':
        c.move((k((0.55, 5.0), (0.95, 9.0), (1.85, 9.5), (2.75, -1.0)), k((0.3, -0.6), (0.9, 1.6), (1.9, 1.0), (2.6, 0.4)), k((0.9, -2.0), (1.9, -1.6))), (k((0.18, 1.5), (0.80, 42.0), (1.30, 45.5), (1.95, 46.0), (2.55, -1.8), (2.9, 0.6)), k((0.25, -1.4), (0.85, 0.8), (1.28, 1.6), (1.50, -4.4), (1.76, 0.8), (2.2, -2.0), (2.7, 0.8)), k((0.80, 6.0), (1.95, 5.4), (2.6, -0.8))), k((0.4, -0.0014), (1.3, 0.0006), (2.2, -0.0012)), (k((0.9, 0.0060), (1.9, 0.0064), (2.8, -0.0008)), zero), dict(L=k((0.9, 1.0), (2.0, 0.6)), R=k((0.9, 1.4), (2.0, 0.8))))
        glass = np.repeat(world(10.6, 1.2, fl0)[None], N, 0) + [0, -0.50, 0]; j = lambda a: ss(a, a + 0.07, t)[:, None]; gaze = us * (1 - j(0.12)) + glass * j(0.12); gaze = gaze * (1 - j(2.02)) + us * j(2.02); words = ((0, None), (0.20, 'notice'), (0.85, 'warm', 1.2), (2.05, dict(X.E['grin'], open=0.30)), (2.6, None)); bl = blinks(t, ((0.16, 1.0), (2.06, 1.1)))
    else:
        fall = lambda x: DROP * (1 - np.exp(-4.2 * x) * np.cos(8.48 * x)) * (x > 0); T0, P0, P1, P2 = 2.18, 2.36, 2.74, 2.98      # his fingertip on it, pushing, level, away
        TILT = fall(t - 0.06) * (1 - S5(P0, P1, t)) - 0.10 * np.exp(-((t - P1 - 0.02) / 0.05) ** 2)
        home, there = place(HERE, WE, -0.092, -0.046, -22), place((HERE[0] - 0.185, HERE[1] - 0.078), WE - 10, -0.080, -0.070, -14); feet = steps(rig, dict(R=[(0, 0, *home), (1.34, 1.84, *there), (3.04, 3.58, *home)]), t)
        c.move((k((0.16, 1.2), (0.62, -11.0), (0.98, -7.0), (1.36, -8.0), (2.06, -10.0), (P1, -6.0), (P2, -8.0), (3.86, 0.8)), k((0.14, 2.6), (0.60, -1.0), (1.30, 0.8), (2.10, -6.5), (P1, -5.2), (3.70, 0.6)), k((0.62, 1.6), (1.32, 2.0), (2.06, -4.0), (P1, -4.0), (3.7, 0.6))), (k((0.12, 0.0), (0.56, -46.0), (0.88, -47.0), (1.22, -2.0), (1.52, -3.0), (1.94, -48.0), (P1, -49.0), (P2 - 0.04, -48.0), (3.46, 1.0)), k((0.13, 2.4), (0.55, -9.0), (0.88, -10.0), (1.16, -4.0), (1.30, -9.5), (1.56, -8.0), (2.0, -15.0), (P1, -14.0), (3.2, -3.0), (3.60, 1.0)), k((0.6, 6.0), (0.9, 7.0), (1.3, 3.5), (1.6, 3.5), (2.1, 2.0), (3.5, 0.0))), k((0.14, 0.0012), (0.4, -0.0025), (1.2, -0.0010), (1.45, -0.0060), (2.1, -0.0050), (P1, -0.0035), (3.3, -0.0050), (3.9, 0.0006)), (k((0.6, -0.0060), (1.16, 0.0060), (1.32, 0.0070), (2.06, -0.1760), (P1, -0.1800), (P2, -0.1740), (3.80, 0.0010)), k((2.06, -0.0860), (P1, -0.0880), (3.6, 0.0))), dict(L=k((0.14, 2.0), (0.6, 0.0)), R=k((0.14, 2.0), (0.6, 0.0), (2.0, 5.0), (P1, 5.0), (3.6, 0.0))), feet=feet); more = dict(onR=feet['R'][3])
        a_ = np.radians(TILT); wv = lambda d: np.stack([d[0] * np.cos(a_) + d[2] * np.sin(a_), d[1] + zero, -d[0] * np.sin(a_) + d[2] * np.cos(a_)], 1); Hn = c.hand('R', wv([-0.86, -0.20, 0.36]), wv([-0.10, -0.80, 0.42])); tipat = on_word(2.72, -0.118, TILT, fl0) - wv([0, 0, 1.0]) * 0.0100; wn = c.wrist('R', tipat, Hn, 'one'); i = IX['hand.R']; hang, Hh = c.p[:, i].copy(), c.R[:, i].copy(); cv = lambda d: c.way('chest', d)
        q, h = c.path([(1.40, hang, Hh, c.zero), ((1.42, T0 - 0.10), wn + [0.014, 0, -0.026], Hn, cv([-0.02, -0.04, -0.02])), ((T0 - 0.14, T0 + 0.05), wn, Hn, c.zero), ((P2, P2 + 0.20), wn + [0.014, 0, -0.022], Hn, c.zero), ((P2 + 0.14, 4.10), hang, Hh, cv([-0.02, -0.035, 0.0]))]); up = (ss(1.45, 2.05, t) * (1 - ss(P2 + 0.15, 3.95, t)))[:, None]; c.arm('R', q, h, ss(1.36, 1.48, t) * (1 - ss(4.08, 4.22, t)), c.out('R') * (1 - up) + unit(cv([-0.42, 0.40, -0.82])) * up)
        f0 = fr[0]; one = handvec(POSE['one']); fr = keys(t, (0, f0), (1.44, f0), (2.0, one), (P2 + 0.05, one), (P2 + 0.55, f0), (T1, f0)); held = ss(1.85, 2.10, t) * (1 - ss(P2, P2 + 0.3, t)); c.ease('R', c.tips('R', fr, 0), held); d = (c.p[:, i] + np.einsum('fij,fj->fi', c.R[:, i], c.tips('R', fr, 0)) - tipat)[(t > T0 + 0.06) & (t < P2 - 0.01)] * PX; print('  his fingertip on the word: off by up to %.2f px' % np.linalg.norm(d, axis=1).max())
        if look is not None:
            for what in ('jeans', 'body'):
                c.give(look, 'R', what, (0.2, 1.9), fr); c.give(look, 'R', what, (P2 + 0.2, T1 - 0.1), fr)
        slide = keys(t, (0, 0.0), (0.10, 0.0), (0.24, 0.0040), (3.5, 0.0040), (T1, 0.0)); end = on_word(2.6, 0.2, TILT, fl0); j = lambda a: ss(a, a + 0.07, t)[:, None]; gaze = us * (1 - j(0.14)) + end * j(0.14); gaze = gaze * (1 - j(1.02)) + us * j(1.02); gaze = gaze * (1 - j(1.66)) + end * j(1.66); gaze = gaze * (1 - j(P2 + 0.02)) + us * j(P2 + 0.02)
        words = ((0, None), (0.10, dict(X.E['notice'], wideL=0.7, wideR=0.7, open=0.10, smileL=0.1, smileR=0.1)), (0.62, dict(X.E['small'], browOutL=0.5, browOutR=0.3, press=0.3)), (1.04, dict(X.E['over'], browOutR=1.0, browInR=0.55, smileL=0.70, smileR=0.25)), (1.70, dict(X.E['small'], press=0.5, squintL=0.4, squintR=0.4)), (P1, dict(X.E['small'], browOutL=0.4, browOutR=0.4)), (P2 + 0.05, 'grin', 1.1), (3.85, None)); bl = blinks(t, ((0.12, 0.8), (1.62, 1.0), (P2 + 0.0, 1.1)))
    if which != 'again' and look is not None:
        c.give(look, 'R', 'jeans', (0.2, T1 - 0.2), fr) if which == 'glance' else None
    if which == 'again':
        f = int(2.4 * FPS); print('  shoulder to wrist', np.linalg.norm(c.p[f, IX['uparm.R']] - wn[f]).round(3), 'of', round(rig.len['loarm.R'] + rig.len['hand.R'], 3))
    c.wrists(); ex, gaze, hh = c.face(words, bl, gaze); return c.done(which, fingersL=fl, fingersR=fr, face=ex, gaze=gaze, slide=slide, head=hh, tilt=TILT, **more)


if __name__ == '__main__':
    from stage import Look
    w = sys.argv[1]; rig = Rig(); d = film(w, rig, Look(rig) if '--quick' not in sys.argv else None); np.savez(os.path.join(B.D, 'P', 'anim', 'about_' + w + '.npz'), **d); print('ACT', w, len(d['R']), 'frames')
