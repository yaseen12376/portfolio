"""The Work office that checks its answers: he stands tall over his model, a hand on the archive's roof, and tries to slip a made-up figure past it.

  WORK=finmind python acts/mind.py [--quick]      writes build/3d/character/P/anim/mind_slip.npz

His other hand is in his pocket. He looks at you: watch this. The hand comes out with a slip of paper between two fingers, a figure on it that he has made up; he shows it to you, leans
over and lets it fall on the belt. It rides to the checks. The one for figures goes red and sends it back, as it should. He looks at you over his glasses, his palm open: you see.
Then the hand goes back into its pocket. Begins and ends in the pose the loops (site_more.py) are made from.

`slip` (frames, 0..1): the paper is in his fingers; `slip_at`, `slip_M`: where, and how it is turned. From the frame he lets go it is the page's, live."""
import os
import sys

import numpy as np

os.environ.setdefault('WORK', 'finmind')
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from acts import work_set as G
from acts.case import CLEAR, Act, E
from acts.moves import *

FPS, LONG = 30, 11.4
SAW, YOU, OUT, SHOW, GO, THERE, DROP, UP, CAUGHT, SEE, HOME, IN = 0.16, 0.94, 1.62, 2.60, 3.66, 4.62, 4.94, 5.20, 6.86, 7.66, 8.80, 10.30      # he looks up; at you; his hand leaves the pocket; the slip; leans over; is there; lets go; comes up; it is caught; you see; the hand goes home; is in
FEET = dict(L=(0.066, -0.055, 12.0), R=(-0.066, 0.040, -24.0)); ASIDE = (-0.176, 0.020, -18.0)
LEFT, OVER = (0.66, 0.34), 0.038      # where on the roof his left lies
STRAIGHT = 27.0      # degrees
BELT = np.array([2.90, 0.82, -1.20])      # the belt's corner (metres), where the slip is to land
FALL = np.array([2.98, 2.10, -1.34])      # ... and where he lets go of it
GATE, LANE = (2.90, 1.0, 0.0), (2.90, 0.9, -0.75)      # the checks, and the belt on the way there
FLAT = dict(index=(-1, 2, 1, 4), middle=(-3, 3, 1, 0), ring=(-3, 3, 2, -3), little=(-3, 4, 2, -7), thumb=(-10, 4, 2, 4))
BETWEEN = dict(index=(5, 12, 6, 1.5), middle=(9, 13, 6, -1.5), ring=(44, 52, 25, 0), little=(52, 58, 28, 0), thumb=(6, 34, 18, 18))      # a slip between his first two fingers
LET = dict(index=(6, 12, 6, 6), middle=(20, 24, 11, -4), ring=(42, 50, 24, 0), little=(50, 56, 27, 0), thumb=(2, 28, 14, 14))
HEAD = (-32.0, -17.0)
for n_, v_ in (('between', BETWEEN), ('let_slip', LET)):
    POSE.setdefault(n_, v_)
ROOM = (-1.6, 1.0, 1.2)      # where he looks while nothing asks for him: the visitors at the table and the counters


def film(rig, look=None):
    a = Act(rig, LONG, dict(L=[(0, 0, *FEET['L'])], R=[(0, 0, *FEET['R']), (GO + 0.04, GO + 0.60, *ASIDE), (UP + 0.20, UP + 0.80, *FEET['R'])]), G.camera, G.LENS); t, k, N, z = a.t, a.k, a.N, np.zeros(a.N); g = G.Set(rig.floor)
    heel = k((0, 0.0), (GO + 0.42, 0.0), (THERE, 18.0), (UP, 18.0), (UP + 0.3, 0.0), (LONG, 0.0)); a.feet = steps(rig, a.prints, t, dict(L=(heel, 0 * t)))
    # ---- his weight: on his left leg, tall; over the model; tall again
    P0, P1, PO = (np.array(x) for x in ((0.004, 0.040, 0), (-0.190, 0.020, 0), (0.006, 0.036, 0)))
    pel = k((0, P0), (YOU, P0), (YOU + 0.6, P0 + [0.006, -0.004, 0]), (GO - 0.04, P0 + [0.004, -0.006, 0]), (GO + 0.22, P0 + [0.014, -0.004, 0]), (THERE, P1), (DROP + 0.10, P1), (UP, P1 + [0.006, 0.002, 0]), (UP + 0.90, PO), (HOME, PO), (IN, P0), (LONG, P0)); down = k((0, 0.0), (GO, 0.0), (GO + 0.26, -0.005), (THERE, 0.0), (UP, 0.0), (UP + 0.42, -0.004), (UP + 0.95, 0.0), (LONG, 0.0))
    pY = k((0, -8.0), (GO, -8.0), (THERE, -2.0), (UP, -2.0), (UP + 0.8, -5.0), (HOME, -5.0), (IN, -8.0), (LONG, -8.0)); pU = k((0, -4.0), (GO, -4.0), (THERE, -26.0), (UP, -26.0), (UP + 0.8, -4.0), (LONG, -4.0)); pT = k((0, -5.0), (GO, -5.0), (THERE, 3.0), (UP, 3.0), (UP + 0.8, -5.0), (LONG, -5.0))
    cY = k((0, -12.0), (0.28, -12.0), (0.86, -14.0), (YOU + 0.04, -14.0), (YOU + 0.60, -7.0), (SHOW, -4.0), (GO, -5.0), (GO + 0.24, -9.0), (THERE, 20.0), (UP, 19.0), (UP + 0.80, -8.0), (CAUGHT, -9.0), (SEE - 0.1, -4.0), (HOME, -4.0), (IN, -12.0), (LONG, -12.0))
    cU = k((0, -7.0), (0.30, -7.0), (0.84, -9.0), (YOU + 0.06, -9.0), (YOU + 0.60, -3.5), (SHOW, -4.5), (GO, -5.0), (GO + 0.22, -3.0), (THERE, -52.0), (DROP + 0.12, -53.0), (UP, -51.0), (UP + 0.86, -10.0), (CAUGHT, -13.0), (SEE - 0.1, -4.0), (SEE + 0.5, -5.0), (HOME, -4.5), (IN, -7.0), (LONG, -7.0))
    cT = k((0, 5.0), (YOU, 5.0), (YOU + 0.55, 3.0), (SHOW, 4.0), (GO, 4.0), (THERE, 14.0), (UP, 13.5), (UP + 0.8, 4.0), (CAUGHT, 3.0), (SEE, 6.0), (HOME, 5.5), (IN, 5.0), (LONG, 5.0))
    hY = k((0, HEAD[0]), (0.20, HEAD[0]), (0.70, -38.0), (YOU - 0.08, -38.0), (YOU + 0.42, -2.0), (OUT + 0.20, -2.0), (OUT + 0.62, -13.0), (SHOW - 0.10, -13.0), (SHOW + 0.28, -1.0), (GO - 0.12, -1.0), (GO + 0.42, -26.0), (THERE, -30.0), (UP, -29.0), (UP + 0.5, -26.0), (UP + 1.3, -19.0), (CAUGHT, -18.0), (SEE - 0.36, -18.0), (SEE + 0.08, 0.0), (HOME + 0.2, 0.0), (IN - 0.3, HEAD[0]), (LONG, HEAD[0]))
    hU = k((0, HEAD[1]), (0.20, HEAD[1]), (0.70, -20.0), (YOU - 0.06, -20.0), (YOU + 0.44, 2.0), (OUT + 0.20, 1.0), (OUT + 0.62, -18.0), (SHOW - 0.10, -17.0), (SHOW + 0.30, 0.0), (SHOW + 0.62, -4.0), (GO - 0.12, 0.0), (GO + 0.44, -26.0), (THERE, -30.0), (DROP + 0.3, -34.0), (UP + 0.5, -28.0), (UP + 1.3, -25.0), (CAUGHT, -24.0), (CAUGHT + 0.24, -28.5), (SEE - 0.36, -25.0), (SEE + 0.10, -5.0), (SEE + 0.60, -7.0), (HOME, -3.0), (IN - 0.2, HEAD[1]), (LONG, HEAD[1]))
    hT = k((0, 4.0), (0.3, 4.0), (0.7, 2.0), (YOU, 2.0), (YOU + 0.46, 6.0), (OUT + 0.6, 2.0), (SHOW + 0.3, 7.5), (GO, 7.0), (THERE, 9.0), (UP, 8.0), (UP + 0.8, 1.0), (CAUGHT, -1.0), (SEE, 5.0), (SEE + 0.5, 8.0), (HOME, 6.0), (IN, 4.0), (LONG, 4.0))
    a.body(pel, down, pY, pU, pT, cY, cU, cT, hY, hU, hT, reach=0.9885); b = a.b; hv, cv = (lambda d, w=w: b.way(w, d) for w in ('head', 'chest')); pv = lambda d: b.way('pelvis', d)
    a.arms(dict(L=1.2 * (a.br - 0.5) + k((0, 2.0), (GO, 2.0), (THERE, 6.0), (UP, 6.0), (UP + 0.7, 2.0), (LONG, 2.0)), R=1.2 * (a.br - 0.5) + k((0, 0.0), (OUT, 0.0), (SHOW, 3.0), (THERE, 9.0), (UP, 9.0), (UP + 0.7, 2.0), (SEE, 4.0), (HOME, 3.0), (IN, 0.0), (LONG, 0.0))))
    # ---- his left lies on the roof all the time
    n, fr_ = g.way(G.MID, [0, 1, 0]), g.way(G.MID, [0, 0, 1]); low = gaussian_filter1d(ss(GO + 0.2, THERE, t) * (1 - ss(UP, UP + 0.7, t)), 3)[:, None]; HL = b.hand('L', fr_ - n * np.tan(np.radians(4.0)) * low, -n); wl = b.wrist('L', np.repeat((g.roof(*LEFT) + n * OVER)[None], N, 0), HL, 'lay', 'knuckles'); b.arm('L', wl, HL, np.ones(N), unit(cv([0.62, 0.45, -0.60]) * (1 - low) + cv([0.80, 0.45, 0.0]) * low)); fl = a.fing((0, FLAT), (LONG, FLAT))
    # ---- his right: the pocket; the slip, before his chest; over the belt; open to you; the pocket
    (wp, HP), (wq, HQ) = b.pocket('R', CLEAR); j_ = lambda q: b.p[:, IX['chest']] + cv(np.array(q, float) - rig.J[IX['chest']])
    H1 = b.hand('R', cv([-0.20, -0.20, 0.96]), cv([0.95, -0.22, 0.15])); w1 = j_([-0.206, -0.178, 0.452])      # (the slip stands up from his fingers, its face to you)
    bob = 0.006 * np.sin(np.pi * np.clip((t - SHOW - 0.34) / 0.44, 0, 1)) ** 2; w1 = w1 + np.outer(bob, [0, -0.4, 1.0])
    H2 = b.hand('R', np.array([-0.30, -0.62, -0.72]), np.array([0.60, 0.46, -0.65])); tw = b.tips('R', np.repeat(handvec(BETWEEN)[None], N, 0), 1)[0]; w2 = np.repeat(g.pt(FALL)[None], N, 0) - np.einsum('fij,j->fi', H2, tw)
    wg = j_([-0.205, -0.190, 0.380]); wu = j_([-0.190, -0.215, 0.330]); Hu = b.hand('R', cv([0.30, -0.86, -0.30]), cv([0.10, -0.30, -0.95]))      # (palm down, loose, not far from where it let go)
    H3 = b.hand('R', cv([-0.66, -0.70, 0.26]), cv([0.16, -0.30, 0.94])); w3 = j_([-0.226, -0.176, 0.346]) + cv([-0.004, -0.004, -0.006]) * np.sin(np.pi * np.clip((t - SEE - 0.10) / 0.5, 0, 1))[:, None] ** 2
    q_, h_ = b.path([(0, wp, HP, b.zero), ((OUT, OUT + 0.42), wq, HQ, b.zero), ((OUT + 0.32, SHOW - 0.06), w1, H1, cv([-0.030, -0.045, 0.0])), (GO, w1, H1, b.zero), ((GO + 0.02, GO + 0.62), wg, slerp(H1, H2, np.full(N, 0.6)), b.zero), ((GO + 0.40, THERE + 0.06), w2, H2, cv([-0.015, 0.0, 0.016])), (UP - 0.04, w2, H2, b.zero),
                     ((UP, UP + 0.80), wu, Hu, cv([-0.02, 0.0, 0.03])), (SEE - 0.42, wu, Hu, b.zero), ((SEE - 0.42, SEE + 0.08), w3, H3, cv([-0.010, -0.012, 0.0])), (HOME, w3, H3, b.zero), ((HOME, HOME + 0.84), wq, HQ, cv([-0.030, -0.040, 0.0])), ((HOME + 0.78, IN), wp, HP, b.zero)])
    m = lambda *v: gaussian_filter1d(k(*v), 3)[:, None]; e0 = unit(cv([-0.72, 0.25, -0.55])); b.arm('R', q_, h_, np.ones(N), unit(e0 * m((0, 1.0), (OUT + 0.3, 1.0), (OUT + 0.8, 0.0), (HOME + 0.3, 0.0), (HOME + 0.9, 1.0), (LONG, 1.0)) + unit(cv([-0.46, 0.16, -0.87])) * m((0, 0.0), (OUT + 0.3, 0.0), (OUT + 0.8, 1.0), (GO + 0.1, 1.0), (GO + 0.8, 0.0), (UP, 0.0), (UP + 0.7, 1.0), (HOME + 0.3, 1.0), (HOME + 0.9, 0.0), (LONG, 0.0)) + unit(cv([-0.85, 0.35, 0.20])) * m((0, 0.0), (GO + 0.1, 0.0), (GO + 0.8, 1.0), (UP, 1.0), (UP + 0.7, 0.0), (LONG, 0.0))))
    fr = a.fing((0, 'inpocket'), (OUT + 0.10, 'inpocket'), (OUT + 0.42, 'between'), (DROP - 0.03, 'between'), (DROP + 0.07, 'let_slip'), (UP + 0.10, 'let_slip'), (UP + 0.70, 'rest'), (SEE - 0.30, 'rest'), (SEE + 0.02, 'open'), (HOME, 'open'), (HOME + 0.46, 'slip'), (HOME + 0.84, 'slip'), (IN - 0.08, 'inpocket'), (LONG, 'inpocket'))
    pocket = 1 - ss(OUT, OUT + 0.30, t) + ss(IN - 0.36, IN - 0.04, t); belt = ss(GO + 0.60, THERE, t) * (1 - ss(UP, UP + 0.5, t)); show = ss(SHOW - 0.3, SHOW, t) * (1 - ss(GO, GO + 0.3, t)); Wr.relax(rig, a.R, a.pel, 'R', np.where((pocket > 0.02)[:, None], b.tips('R', fr, 'knuckles'), b.tips('R', fr, 1)), np.clip(pocket + belt + 0.2 * show, 0, 1), 0 * t, fps=FPS); Wr.relax(rig, a.R, a.pel, 'L', b.tips('L', fl, 'knuckles'), np.ones(N), 0 * t, fps=FPS, keep=Wr.SURFACE); b.see()
    if look is not None:
        for win in ((OUT + 0.34, SHOW), (GO, THERE), (UP, SEE), (HOME, HOME + 0.8)):
            b.give(look, 'R', 'body', win, fr, 0.004)
    # ---- the slip, between his first two fingers: it stands out past their ends, and hangs when they point down
    j = IX['hand.R']; hd_ = rig.hands[1]; tips = np.stack([0.5 * (hd_.tip(fr[i], 0)[0] + hd_.tip(fr[i], 1)[0]) - rig.J[j] for i in range(N)]); F_ = np.einsum('fij,kj->fki', a.R[:, j], hd_.F); across, along, palm = F_[:, 0], F_[:, 1], F_[:, 2]; fing = unit(along + 0.45 * palm); held_ = b.p[:, j] + np.einsum('fij,fj->fi', a.R[:, j], tips)
    Z_ = fing; X_ = unit(palm - Z_ * (Z_ * palm).sum(1, keepdims=True)); Y_ = np.cross(Z_, X_); up = (S5(OUT + 0.42, SHOW - 0.06, t) * (1 - S5(GO, GO + 0.34, t)))[:, None]; c_, s_ = np.cos(np.radians(STRAIGHT) * up), np.sin(np.radians(STRAIGHT) * up); Y_, Z_ = Y_ * c_ - Z_ * s_, Z_ * c_ + Y_ * s_      # (while he shows it, it stands straighter than his fingers do: the figure is to be read)
    M = np.stack([X_, Y_, Z_], -1); slip_at = held_ + Z_ * (0.5 * 0.32 - 0.07 - 0.03 * up) * G.K + X_ * 0.08 * G.K; slip = ((t >= OUT + 0.10) & (t < DROP)).astype(float)
    # ---- his face, and what he looks at
    us = a.CAM + darts(t, 12, 0.0) * a.win[:, None]
    small = dict(E['small'], browOutL=0.35, browOutR=0.3, smileL=0.45, smileR=0.35); idea = dict(E['small'], browOutL=0.7, browInL=0.3, smileL=0.6, smileR=0.3, knit=0.1); sly = dict(E['small'], browOutR=0.95, browOutL=0.30, browInR=0.35, smileL=0.55, smileR=0.90, squintL=0.30, squintR=0.15); made = dict(E['small'], browOutL=0.85, browOutR=0.85, browInL=0.5, browInR=0.5, press=0.45, smileL=0.45, smileR=0.40); into = dict(E['small'], browOutR=0.5, browOutL=0.3, smileL=0.5, press=0.3); wait = dict(E['small'], browOutR=0.75, browOutL=0.40, squintL=0.25, smileL=0.35, smileR=0.5, press=0.35); yes = dict(E['notice'], smileL=0.75, smileR=0.60, wideL=0.15, wideR=0.15)
    ex = acting(t, (0, small), (SAW, idea), (YOU, sly), (OUT + 0.36, into), (SHOW + 0.06, made), (GO, into, 1.1), (UP + 0.10, wait), (CAUGHT, yes), (SEE - 0.10, 'over'), (SEE + 0.44, dict(E['over'], smileL=0.85, smileR=0.60, squintL=0.25, squintR=0.2)), (HOME + 0.1, 'warm'), (IN - 0.6, small, 1.2)); bl = blinks(t, ((YOU + 0.02, 1.0), (OUT + 0.42, 1.0), (SHOW + 0.10, 1.0), (GO + 0.20, 1.0), (UP + 0.24, 1.1), (SEE - 0.26, 1.0), (HOME + 0.10, 1.0), (IN - 0.44, 1.0)))
    ex[:, X.CI['blinkL']] = ex[:, X.CI['blinkR']] = bl; eye = b.p[:, IX['head']] + [0, 0, 0.10]; to = lambda q: eye + 4.0 * unit(g.pt(np.array(q, float)) - eye); rest = to(ROOM); mine = eye + 4.0 * unit(slip_at - eye); ride = S5(DROP + 0.4, CAUGHT, t)[:, None]; way = eye + 4.0 * unit(g.pt(np.array(BELT) * (1 - ride) + np.array(GATE) * ride) - eye)
    gz, hd = a.gaze(ex, rest, (SAW, to(GATE)), (YOU, us), (OUT + 0.40, mine), (SHOW + 0.10, us), (GO + 0.04, to(FALL)), (DROP + 0.06, way), (SEE - 0.24, us), (HOME + 0.34, rest))
    d = a.done(fl, fr, ex, gz, hd, z, z, np.clip(1 - ss(OUT + 0.06, OUT + 0.20, t) + ss(IN - 0.30, IN - 0.14, t), 0, 1), slip=slip, slip_at=slip_at, slip_M=M, marks=np.array([SAW, YOU, OUT, SHOW, GO, THERE, DROP, UP, CAUGHT, SEE, HOME, IN])); p = b.p; i0 = round(DROP * FPS) - 1; q = (slip_at[i0] - g.o) @ G.TURN / G.K + G.MID
    print('  he lets go of the slip at', q.round(3), '(metres), turned', (G.TURN.T @ M[i0]).round(3).tolist()); kn = p[:, IX['hand.L']] + np.einsum('fij,fj->fi', a.R[:, IX['hand.L']], b.tips('L', fl, 'knuckles')); e = np.linalg.norm(kn - kn[0], axis=1) * G.SIZE; print('  the knuckles of his left stay on the roof within %.1f px (worst at %.2f s)' % (e.max(), t[e.argmax()])); return d


if __name__ == '__main__':
    from stage import Look
    rig = Rig(); d = film(rig, None if '--quick' in sys.argv else Look(rig)); np.savez(os.path.join(B.D, 'P', 'anim', 'mind_slip.npz'), **d); print('ACT', len(d['R']), 'frames; its ends apart by %.3f px' % (np.linalg.norm(d['joints'][0] - d['joints'][-1], axis=1).max() * PX))
