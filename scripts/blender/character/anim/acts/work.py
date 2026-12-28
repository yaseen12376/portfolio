"""The Work store: he stands behind his model of it as an architect does, and tests his own counter.

  python acts/work.py [--quick]      writes build/3d/character/P/anim/store_counts.npz

One hand on the brick roof, the other at his beard, he watches the shoppers. Someone is counted at the door; he looks at you: watch this. He leans over, and one
fingertip crosses the line: counted. Then he wags it on the line to fool it, the way anyone would test a thing they had built. A plain line would count him again
and again; his does not. He looks at the count, comes up, looks at you over his glasses, and holds up one finger. The same finger pushes the glasses up again.
Begins and ends in the pose the loops (work_more.py) are made from.

What the counter sees of him is the middle of his hand (`dx`, metres past the line, less than 0 inside): the page's own rule, 12 cm clear of the line before it
counts, is run over the finished movement, and the pictures it counts in are kept (`events`)."""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from acts import work_set as G
from acts.case import Act, E
from acts.moves import *

FPS, LONG = 30, 11.6
SAW, YOU, GO, THERE, IN, WAG, STOP, OUT, ONE, PUSH, CHIN = 0.16, 1.02, 2.10, 3.16, 3.52, 4.34, 5.96, 6.52, 7.62, 9.36, 10.62      # he sees it; looks at you; goes; is there; in; wags; stops; out; one finger; the glasses; his beard
FEET = dict(L=(0.062, -0.085, 3.0), R=(-0.051, 0.055, -25.0)); ASIDE = (-0.200, 0.030, -16.0)      # ... and where his right goes to lean past the building's corner
HAND, OVER = (0.72, 0.46), 0.038      # where on the roof his left lies, and how high its knuckles are over it (what is under them of the hand)
HIGH, DEEP = 1.95, -0.64      # his fingertip over the line, and where along it (metres)
MID_GO = (-0.90, 0.20, -0.40)      # where his elbow goes through on the way out
HEAD = (-36.0, -17.0)      # which way his head faces while he watches: to his right, up
TILT = -5.0      # he stands on his left leg: that hip is the higher one
FLAT = dict(index=(-1, 2, 1, 4), middle=(-3, 3, 1, 0), ring=(-3, 3, 2, -3), little=(-3, 4, 2, -7), thumb=(-10, 4, 2, 4))      # his fingers, lying on it
LIFT = 4.0      # how much the heel of his left comes up while he leans over
OVER_P, OVER_Y, OVER_U, OVER_T, HEEL = (-0.196, 0.026, 0), 22.0, -54.0, 14.0, 22.0      # leaning over: his hips, his chest's turn, bow and tilt, and the heel of his left
GATHER, UP = (-0.205, -0.180, 0.352), (-0.205, -0.170, 0.400)      # and his hand, before his chest, on the way there and back
BOW_GO = [-0.015, 0.0, 0.012]      # and the arc of his hand
CLEAR = 0.12             # the counter's dead band


def counted(dx, fps=FPS):
    """What a plain line, and what his own, makes of him: [(frame, what)]."""
    r, side, real = [], dx[0] > 0, dx[0] > 0
    for f, x in enumerate(dx):
        if (x > 0) != side:
            side = x > 0; r.append((f, 'naive'))
        if real and x < -CLEAR:
            real = False; r.append((f, 'in'))
        elif not real and x > CLEAR:
            real = True; r.append((f, 'out'))
    return r


def film(rig, look=None):
    a = Act(rig, LONG, dict(L=[(0, 0, *FEET['L'])], R=[(0, 0, *FEET['R']), (GO + 0.06, GO + 0.62, *ASIDE), (OUT + 0.16, OUT + 0.74, *FEET['R'])]), G.camera, G.LENS); t, k, N, z = a.t, a.k, a.N, np.zeros(a.N); g = G.Set(rig.floor); up = np.array([0, 0, 1.0])
    heel = k((0, 0.0), (GO + 0.46, 0.0), (THERE + 0.1, HEEL), (OUT - 0.10, HEEL + 1.0), (OUT + 0.24, 0.0), (LONG, 0.0)); a.feet = steps(rig, a.prints, t, dict(L=(heel, 0 * t)))
    # ---- his weight: on both feet, then over the front one and into the hand on the roof
    P0, PG, PH, P1, PO = (np.array(x) for x in ((-0.012, 0.070, 0), (0.020, 0.066, 0), (-0.040, 0.030, 0), OVER_P, (0.016, 0.030, 0)))
    pel = k((0, P0), (YOU - 0.05, P0), (YOU + 0.55, P0 + [0.012, -0.004, 0]), (GO - 0.06, P0 + [0.012, -0.004, 0]), (GO + 0.20, PG), (GO + 0.52, PH), (THERE - 0.02, P1), (IN + 0.3, P1 + [-0.006, 0, 0]), (WAG + 0.5, P1), (STOP, P1 + [0.004, 0.002, 0]), (OUT - 0.14, P1), (OUT + 0.36, PO + [0.004, 0.002, 0]), (OUT + 0.86, PO), (PUSH, PO + [-0.004, 0, 0]), (CHIN + 0.10, P0), (LONG, P0)); down = k((0, 0.0), (GO - 0.04, 0.0), (GO + 0.24, -0.006), (THERE, 0.0), (OUT, 0.0), (OUT + 0.40, -0.004), (OUT + 0.9, 0.0), (LONG, 0.0))
    # wags: his whole hand about its middle; he grows bolder, then lets it end
    beat = gaussian_filter1d(np.interp(t, [0, WAG, WAG + 0.50, STOP - 0.42, STOP, LONG], [0, 0, 1.0, 2.55, 3.0, 3.0]), 3); size = ss(WAG - 0.02, WAG + 0.24, t) * (1 - ss(STOP - 0.34, STOP + 0.02, t)); wag = size * np.sin(2 * np.pi * beat)
    pY = k((0, -10.0), (GO, -10.0), (THERE, -2.0), (OUT, -2.0), (OUT + 0.7, -4.0), (PUSH, -4.0), (CHIN, -10.0), (LONG, -10.0)); pU = k((0, -12.0), (GO - 0.02, -12.0), (GO + 0.22, -10.0), (THERE, -28.0), (OUT - 0.10, -28.0), (OUT + 0.70, -10.0), (PUSH, -10.0), (CHIN + 0.1, -12.0), (LONG, -12.0)); pT = k((0, TILT), (YOU, TILT), (YOU + 0.5, TILT + 0.8), (GO, TILT + 0.8), (THERE, TILT + 7.0), (OUT, TILT + 7.0), (OUT + 0.7, TILT), (LONG, TILT))
    cY = k((0, -14.0), (0.28, -14.0), (0.86, -17.0), (YOU + 0.04, -17.0), (YOU + 0.56, -9.0), (GO, -9.0), (GO + 0.26, -13.0), (THERE, OVER_Y), (IN + 0.20, OVER_Y + 1.0), (WAG + 0.6, OVER_Y - 1.0), (STOP, OVER_Y), (OUT, OVER_Y - 2.0), (OUT + 0.66, -5.0), (ONE + 0.2, -3.0), (PUSH, -3.0), (CHIN + 0.1, -14.0), (LONG, -14.0)); cU = k((0, -17.0), (0.30, -17.0), (0.84, -18.4), (YOU + 0.06, -18.0), (YOU + 0.56, -14.0), (GO - 0.02, -14.0), (GO + 0.24, -12.0), (THERE, OVER_U), (IN + 0.24, OVER_U - 1.0), (WAG + 0.5, OVER_U + 0.5), (STOP, OVER_U), (OUT - 0.10, OVER_U + 1.0), (OUT + 0.72, -8.5), (ONE + 0.30, -11.0), (PUSH, -11.0), (CHIN, -16.6), (LONG, -17.0)); cT = k((0, 4.0), (YOU, 4.0), (YOU + 0.55, 2.0), (GO, 2.0), (THERE, OVER_T), (WAG, OVER_T + 1.0), (WAG + 0.8, OVER_T - 1.5), (STOP, OVER_T), (OUT, OVER_T - 1.0), (OUT + 0.7, 4.0), (ONE + 0.2, 5.0), (PUSH, 5.0), (CHIN, 4.0), (LONG, 4.0))
    hY = k((0, HEAD[0]), (0.22, HEAD[0]), (0.74, -20.0), (YOU - 0.04, -20.0), (YOU + 0.44, -3.0), (GO - 0.16, -3.0), (GO + 0.40, -27.0), (THERE, -30.0), (IN + 0.2, -32.0), (WAG, -31.0), (WAG + 0.7, -26.0), (STOP - 0.1, -27.0), (STOP + 0.24, -30.0), (OUT, -28.0), (OUT + 0.62, -8.0), (ONE + 0.10, -1.0), (PUSH + 0.5, -2.0), (CHIN + 0.1, HEAD[0]), (LONG, HEAD[0]))
    hU = k((0, HEAD[1]), (0.24, HEAD[1]), (0.74, -27.0), (YOU - 0.02, -27.0), (YOU + 0.46, 0.0), (GO - 0.16, -1.0), (GO + 0.44, -26.0), (THERE, -30.0), (WAG, -28.0), (WAG + 0.7, -30.0), (STOP + 0.24, -26.0), (OUT, -24.0), (OUT + 0.66, -2.0), (ONE + 0.06, -7.0), (ONE + 0.52, -4.0), (ONE + 0.72, -6.4), (PUSH, -4.0), (PUSH + 0.36, 0.0), (CHIN + 0.2, HEAD[1]), (LONG, HEAD[1])); hT = k((0, 6.0), (0.3, 6.0), (0.7, 3.0), (YOU, 3.0), (YOU + 0.46, 7.0), (GO, 7.0), (THERE, 9.0), (IN + 0.2, 11.0), (WAG, 10.0), (WAG + 0.75, -1.0), (STOP - 0.1, 0.0), (STOP + 0.3, 9.0), (OUT, 9.0), (OUT + 0.7, 5.0), (ONE + 0.2, 6.5), (PUSH, 6.0), (CHIN, 6.0), (LONG, 6.0))
    a.body(pel, down, pY, pU, pT, cY + 1.0 * wag, cU, cT, hY, hU, hT + 1.3 * wag, reach=0.9885); b = a.b; hv, cv = (lambda d, w=w: b.way(w, d) for w in ('head', 'chest'))
    hang = a.arms(dict(L=1.2 * (a.br - 0.5) + k((0, 3.0), (GO, 3.0), (THERE, 6.0), (OUT, 6.0), (OUT + 0.7, 2.0), (LONG, 3.0)), R=1.2 * (a.br - 0.5) + k((0, 0.0), (GO, 0.0), (THERE, 8.0), (OUT, 8.0), (OUT + 0.6, 3.0), (PUSH, 5.0), (CHIN, 0.0), (LONG, 0.0))))
    # ---- his left lies on the roof all the time, flat on its slope
    n, fr_ = g.way(G.MID, [0, 1, 0]), g.way(G.MID, [0, 0, 1]); low = gaussian_filter1d(ss(GO + 0.2, THERE, t) * (1 - ss(OUT, OUT + 0.7, t)), 3)[:, None]; HL = b.hand('L', fr_ - n * np.tan(np.radians(LIFT)) * low, -n); wl = b.wrist('L', np.repeat((g.roof(*HAND) + n * OVER)[None], N, 0), HL, 'lay', 'knuckles'); b.arm('L', wl, HL, np.ones(N), unit(cv([0.62, 0.45, -0.60]) * (1 - low) + cv([0.80, 0.45, 0.0]) * low))
    fl = a.fing((0, FLAT), (LONG, FLAT))
    # ---- his right: beard, over the store, the line, up: one; his glasses; his beard
    dx = k((0, 0.46), (THERE - 0.1, 0.46), (IN - 0.16, 0.52), (IN + 0.20, -0.30), (WAG - 0.18, -0.28), (WAG + 0.02, 0.0), (OUT - 0.24, 0.0), (OUT + 0.10, 0.62), (LONG, 0.62)); dx = np.where((t > WAG) & (t < STOP + 0.1), 0.072 * wag, dx); dx = dx + 0.0
    rise = k((0, 0.10), (THERE, 0.0), (OUT - 0.16, 0.0), (OUT + 0.12, 0.35), (LONG, 0.35)); at = g.pt(np.stack([2.85 + dx, HIGH + rise, 0 * dx + DEEP], 1)); side = g.way(np.array([2.85, HIGH, DEEP]), [1, 0, 0]); lean = k((0, 0.0), (IN - 0.2, 0.0), (IN + 0.05, 7.0), (IN + 0.4, -3.0), (WAG, 0.0), (LONG, 0.0))
    f0 = unit(np.array([-0.38, -0.44, -0.80])); H0 = b.hand('R', f0, np.array([0.62, 0.55, -0.50])); ax = unit(np.cross(f0, side)); Hw = Ro.from_rotvec(ax * np.radians(k((0, 16.0), (WAG, 16.0), (STOP - 0.6, 23.0), (LONG, 23.0)) * wag + lean)[:, None]).as_matrix() @ H0; tip = b.tips('R', a.fing((0, 'point'), (1, 'point')), 0)[0]; mid = np.array([0.0, 0.060, 0.0]) @ rig.hands[1].F; wr = at - np.einsum('fij,j->fi', H0, tip - mid) - np.einsum('fij,j->fi', Hw, mid)
    H1 = b.hand('R', hv(CHIN_R['fingers']), hv(CHIN_R['palm'])); rub = 0.0030 * np.sin(2 * np.pi * 0.5 * t) * a.win; w1 = b.wrist('R', b.on('head', CHIN_R['at']) + hv([0.15, 0, 1.0]) * rub[:, None], H1, 'chin')
    slide = k((0, 0.0), (OUT + 0.40, 0.0), (ONE - 0.02, 0.016), (PUSH + 0.04, 0.016), (PUSH + 0.34, 0.0), (LONG, 0.0)); Hp = b.hand('R', hv([0.26, -0.22, 0.94]), hv([0.80, 0.56, -0.10])); wp = b.wrist('R', b.on('head', RIM) - hv([0, 0, 1.0]) * slide[:, None], Hp, 'push')
    tick = np.sin(np.pi * np.clip((t - ONE - 0.62) / 0.34, 0, 1)) ** 2 + 0.6 * np.sin(np.pi * np.clip((t - ONE - 0.98) / 0.32, 0, 1)) ** 2; H2 = b.hand('R', cv([-0.14, -0.08, 0.98]) - cv([0, 0.20, 0]) * tick[:, None], cv([0.25, -0.96, -0.05])); w2 = b.p[:, IX['chest']] + cv(np.array([-0.250, -0.200, 0.540]) - rig.J[IX['chest']]) - b.way('chest', np.array([0, 0.010, 0.004])) * tick[:, None]
    wg = b.p[:, IX['chest']] + cv(np.array(GATHER) - rig.J[IX['chest']])      # his hand comes down before his chest while he bows, and goes out once his shoulder is there
    wu = b.p[:, IX['chest']] + cv(np.array(UP) - rig.J[IX['chest']])
    q_, h_ = b.path([(0, w1, H1, b.zero), ((GO + 0.02, GO + 0.74), wg, slerp(H1, Hw, np.full(N, 0.6)), b.zero), ((GO + 0.44, THERE + 0.14), wr, Hw, cv(BOW_GO)), (OUT, wr, Hw, b.zero), ((OUT - 0.08, OUT + 0.70), wu, slerp(Hw, H2, np.full(N, 0.5)), cv([-0.02, 0.0, 0.03])), ((OUT + 0.34, ONE + 0.04), w2, H2, b.zero), ((PUSH - 0.62, PUSH), wp, Hp, cv([-0.02, -0.040, 0.0])), (PUSH + 0.42, wp, Hp, b.zero), ((PUSH + 0.44, CHIN), w1, H1, hv([-0.030, -0.045, 0.0]))])
    m = lambda *v: gaussian_filter1d(k(*v), 3)[:, None]; e1 = unit(cv(np.array(CHIN_R['elbow'], float))); pole = e1 * m((0, 1.0), (GO + 0.1, 1.0), (GO + 0.8, 0.0), (PUSH - 0.6, 0.0), (PUSH + 0.1, 0.6), (CHIN, 1.0), (LONG, 1.0)) + unit(cv([-0.85, 0.35, 0.20])) * m((0, 0.0), (GO + 0.1, 0.0), (GO + 0.8, 1.0), (OUT - 0.1, 1.0), (OUT + 0.50, 0.0), (LONG, 0.0)) + unit(cv([0.0, 0.20, -0.98])) * m((0, 0.0), (OUT - 0.1, 0.0), (OUT + 0.60, 1.0), (PUSH - 0.6, 1.0), (PUSH + 0.1, 0.4), (CHIN, 0.0), (LONG, 0.0)) + unit(cv(np.array(MID_GO, float))) * 0.9 * ss(GO + 0.02, GO + 0.36, t)[:, None] * (1 - ss(GO + 0.42, GO + 0.82, t))[:, None] + unit(cv([-0.50, 0.45, -0.74])) * 0.7 * ss(OUT, OUT + 0.5, t)[:, None] * (1 - ss(ONE - 0.35, ONE + 0.1, t))[:, None]; b.arm('R', q_, h_, np.ones(N), unit(pole))
    fr = a.fing((0, 'chin'), (GO + 0.04, 'chin'), (GO + 0.42, 'rest'), (THERE - 0.10, 'point'), (OUT + 0.10, 'point'), (ONE - 0.28, 'one'), (PUSH - 0.50, 'one'), (PUSH - 0.04, 'push'), (PUSH + 0.46, 'push'), (PUSH + 0.80, 'rest'), (CHIN, 'chin'), (LONG, 'chin'))
    chin = 1 - ss(GO + 0.02, GO + 0.16, t) + ss(CHIN - 0.10, CHIN + 0.04, t); push = ss(PUSH - 0.08, PUSH, t) * (1 - ss(PUSH + 0.40, PUSH + 0.50, t)); line = ss(GO + 0.50, THERE + 0.10, t) * (1 - ss(OUT, OUT + 0.60, t)); Wr.relax(rig, a.R, a.pel, 'R', b.tips('R', fr, 0), np.clip(chin + push + line, 0, 1), 0 * t, fps=FPS); Wr.relax(rig, a.R, a.pel, 'L', b.tips('L', fl, 'knuckles'), np.ones(N), 0 * t, fps=FPS, keep=Wr.SURFACE); b.see()
    if look is not None:
        for win in ((GO, THERE), (OUT, ONE + 0.2), (PUSH - 0.4, CHIN)):
            b.give(look, 'R', 'body', win, fr, 0.004, on=1 - np.clip(chin + push, 0, 1))
    # ---- his face, and what he looks at
    us = a.CAM + darts(t, 12, 0.0) * a.win[:, None]
    small = dict(E['small'], browOutR=0.45, browOutL=0.2, knit=0.1); saw = dict(E['notice'], smileL=0.55, smileR=0.35, wideL=0.25, wideR=0.25); watch = dict(E['small'], browOutR=0.95, browOutL=0.35, browInR=0.35, smileL=0.80, smileR=0.45, squintL=0.30); into = dict(E['small'], browOutR=0.5, browOutL=0.3, smileL=0.5, press=0.3); yes = dict(E['notice'], smileL=0.70, smileR=0.50, wideL=0.2, wideR=0.2); fool = dict(E['warm'], smileL=0.95, smileR=0.60, browOutL=0.55, browOutR=0.30, squintL=0.50, squintR=0.35); pleased = dict(E['small'], browOutL=0.80, browOutR=0.75, browInL=0.3, browInR=0.3, smileL=0.75, smileR=0.55, press=0.35)
    ex = acting(t, (0, small), (SAW, saw), (YOU, watch), (GO - 0.02, into, 1.2), (IN + 0.06, yes), (WAG - 0.04, fool), (STOP + 0.10, pleased), (OUT + 0.44, 'over'), (ONE + 0.62, dict(E['over'], smileL=0.85, smileR=0.55, squintL=0.3, squintR=0.2)), (PUSH - 0.1, 'warm'), (CHIN - 0.3, small, 1.2)); bl = blinks(t, ((YOU + 0.06, 1.0), (GO + 0.20, 1.0), (WAG - 0.16, 1.0), (OUT + 0.26, 1.1), (PUSH + 0.06, 1.0), (CHIN + 0.36, 1.0)))
    ex[:, X.CI['blinkL']] = ex[:, X.CI['blinkR']] = bl; eye = b.p[:, IX['head']] + [0, 0, 0.10]; to = lambda q: eye + 4.0 * unit(g.pt(np.array(q, float)) - eye); rest, lab = to(G.ROOM), to((2.85, 0.45, -0.10)); fing = eye + 4.0 * unit(at + 0.0 - eye)
    gz, hd = a.gaze(ex, rest, (SAW, to(G.DOOR)), (YOU, us), (GO + 0.06, fing), (IN + 0.42, lab), (WAG - 0.10, fing), (STOP + 0.06, lab), (OUT + 0.30, us), (CHIN - 0.40, rest))
    ev = counted(dx); d = a.done(fl, fr, ex, gz, hd, slide, z, z, dx=dx, wag=wag, marks=np.array([SAW, YOU, GO, THERE, IN, WAG, STOP, OUT, ONE, PUSH, CHIN]), events=np.array([f for f, _ in ev]), what=np.array([w for _, w in ev])); p = b.p; i = IX['hand.R']
    print('  the counters: a plain line %d, his own %s' % (sum(w == 'naive' for _, w in ev), [(f, w) for f, w in ev if w != 'naive']))
    end = lambda s, f, tip_: p[:, IX['hand.' + s]] + np.einsum('fij,fj->fi', a.R[:, IX['hand.' + s]], b.tips(s, f, tip_)); on = (t > THERE + 0.05) & (t < OUT - 0.05); want = wr + np.einsum('fij,j->fi', Hw, tip); e = np.linalg.norm(end('R', fr, 0) - want, axis=1)[on] * G.SIZE; r_ = end('L', fl, 'knuckles'); q = np.linalg.norm(r_ - r_[0], axis=1) * G.SIZE
    print('  his fingertip is up to %.1f px from its place over the line; the knuckles of his left stay on the roof within %.1f px (worst at %.2f s)' % (e.max(), q.max(), t[q.argmax()])); return d


if __name__ == '__main__':
    from stage import Look
    rig = Rig(); d = film(rig, None if '--quick' in sys.argv else Look(rig)); np.savez(os.path.join(B.D, 'P', 'anim', 'store_counts.npz'), **d); print('ACT', len(d['R']), 'frames; its ends apart by %.3f px' % (np.linalg.norm(d['joints'][0] - d['joints'][-1], axis=1).max() * PX))
