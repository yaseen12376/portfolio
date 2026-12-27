"""About: he sets "system," straight. Fourteen seconds that play by themselves, once.

  python acts/about.py [name]      writes build/3d/character/P/anim/about.npz

He stands before a word that hangs crooked, thumb and finger on his beard, and follows its slope with his head. His eyes come to you: you see it too.
Glasses up, two steps in, one hand on top, one under; he takes the weight, and lifts it from his legs. It stays. Back again, one eye shut, his flat hand held up beside the letters for a level: not quite.
One step, one fingertip under the comma, one last degree. The glass beside him lights up; he looks over at it, and then, content, at you."""
import os
import sys

import numpy as np
from scipy.spatial.transform import Rotation as Ro

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from acts.about_set import *
from acts.moves import *

FPS, LONG = 30, 14.4
PACE = ((0, 0), (3.0, 3.0), (4.75, 4.45), (14.7, 14.4))      # (seconds that pass, seconds of the story below): he takes his time walking up to it
from scipy.interpolate import PchipInterpolator
N = round(PACE[-1][0] * FPS)
t = PchipInterpolator(*np.array(PACE).T)(np.arange(N) / FPS)
S, A, C = (0.190, 0.095), (-0.050, 0.070), (-0.016, 0.056)      # where he stands to look, to lift, to nudge
WS, WA, WC, WE = -42.0, -48.0, -48.0, -14.0                   # and which way
TAKE, LIFT, UP, FREE = 4.72, 5.02, 6.16, 6.62                 # he takes the weight, lifts, has it up, lets go
TOUCH, PUSH, TRUE, OFF = 10.22, 10.44, 10.86, 11.12           # his fingertip on it, pushing, level, away

TILT = keys(t, (0, OUT), (TAKE, OUT), (LIFT - 0.02, OUT + 0.45), (UP, LEFT_ - 0.40), (FREE - 0.06, LEFT_ - 0.12), (FREE + 0.26, LEFT_ + 0.16), (FREE + 0.62, LEFT_), (PUSH, LEFT_), (TRUE, -0.10), (TRUE + 0.24, 0.0), (LONG, 0.0))


def film(rig=None, look=None):
    rig = rig or Rig(); fl0 = rig.floor; k = lambda *a: keys(t, *a, (LONG, a[-1][1])); br = breath(t, 3.7, 0.4)
    # ---- feet: his weight on the left; in with the right, the left; back with the left, the right; the right in and out once more; then round to you
    L0, R0 = place(S, WS, 0.058, 0.020, 16), place(S, WS, -0.080, -0.060, -16); L1, R1 = place(A, WA, 0.080, 0.070, 22), place(A, WA, -0.066, -0.120, -10); R3 = place(C, WC, -0.052, -0.095, -8); Rh = place((0.5 * (S[0] + A[0]), 0.095), WA, -0.136, -0.085, -16); Rm = place(A, WA + 2, -0.092, 0.120, -20); L4, R4 = place(S, WE, 0.060, 0.004, 16), place(S, WE, -0.092, -0.046, -22)
    feet = steps(rig, dict(L=[(0, 0, *L0), (3.42, 3.88, *L1), (7.34, 7.84, *L0), (11.92, 12.34, *L4)], R=[(0, 0, *R0), (3.08, 3.48, *Rh), (3.82, 4.20, *R1), (6.90, 7.40, *Rm, -0.040), (7.80, 8.22, *R0), (9.56, 10.06, *R3), (11.28, 11.92, *R4)]), t); on = {s: feet[s][3] for s in 'LR'}
    R = np.tile(np.eye(3), (N, len(BONES), 1, 1))
    # ---- hips and chest
    pY = k((0, WS + 2), (3.00, WS + 2), (3.62, WA - 3), (4.22, WA), (6.88, WA), (7.40, WA + 4), (7.86, WS - 1), (8.22, WS), (9.46, WS), (9.98, WC - 4), (11.20, WC - 3), (11.86, -30), (12.36, WE + 5), (12.95, WE + 3)) + life(t, 1, 0.5)
    pT = k((0, -5.2), (2.84, -5.2), (3.06, -6.2), (3.46, 1.8), (3.60, 2.0), (3.90, -3.0), (4.06, -2.6), (4.40, 0.0), (6.55, 0.0), (6.90, -2.8), (7.14, -2.4), (7.40, 1.8), (7.62, 1.6), (7.92, -4.4), (8.30, -5.6), (9.36, -5.6), (9.58, -6.6), (10.10, 0.2), (11.18, 0.6), (11.46, -3.2), (11.94, 3.0), (12.22, 3.0), (12.82, -5.8)) + life(t, 2, 0.25)
    pU = k((0, 0.6), (3.0, 0.4), (3.9, -1.5), (4.44, -8), (LIFT, -14), (UP, -4), (6.70, -3), (7.3, -1.0), (8.1, 1.2), (9.5, 0.6), (10.12, -4), (11.10, -4), (11.8, -0.6), (12.8, 1.0))
    R[:, 0] = turn(pY, pU, pT)
    cY = k((0, WS + 4), (1.36, WS + 4), (1.96, -29), (2.38, -30), (2.98, WS + 2), (3.56, WA - 8), (4.36, WA - 2), (LIFT, WA - 3), (UP, WA + 4), (6.66, WA + 3), (7.34, WS + 6), (8.06, WS + 5), (9.40, WS + 4), (10.10, WC + 15), (PUSH, WC + 15), (TRUE, WC + 18), (11.14, WC + 16), (11.62, -26), (12.04, 6), (12.50, 12), (12.72, 11), (13.30, WE + 8)) + life(t, 3, 0.6)
    cU = k((0, -1.8), (1.4, -1.6), (1.95, 1.4), (2.50, 1.2), (3.16, 0.6), (3.70, -3), (4.40, -9), (LIFT, -15), (UP, -1.0), (6.60, -0.4), (7.20, 1.6), (8.06, 1.6), (8.60, -2.4), (9.34, -2.6), (10.10, -8.5), (TRUE, -7.5), (11.12, -4), (11.7, 0.6), (12.40, 3.0), (13.2, 3.0)) + 1.1 * (br - 0.5)
    cT = k((0, 4.4), (1.4, 4.0), (2.0, 5.2), (2.95, 4.2), (3.60, -1.2), (4.0, -1.6), (4.5, 2.0), (LIFT, 3.0), (UP, 1.0), (6.7, 0.4), (7.1, -2.0), (7.7, 3.0), (8.2, 5.0), (9.4, 4.4), (10.1, 1.0), (11.1, 1.0), (11.5, 3.0), (11.95, -2.0), (12.3, -1.0), (12.95, 4.8)) + life(t, 4, 0.3)
    R[:, IX['chest']] = turn(cY, cU, cT); R[:, IX['waist']] = half(R[:, 0], R[:, IX['chest']], 0.5)
    # ---- where his weight is
    ov = lambda q, s, yaw, dx, dy: ankle(rig, q, s) + turn(np.array([yaw]))[0] @ [dx, dy, 0]; mid_ = lambda a, b, w: a * (1 - w) + b * w; aL0, aL1, aR1, aR3 = ankle(rig, L0, 'L'), ankle(rig, L1, 'L'), ankle(rig, R1, 'R'), ankle(rig, R3, 'R')
    P0 = ov(L0, 'L', WS, -0.022, 0.006); P1 = ov(R1, 'R', WA, 0.028, 0.018); P1b = ov(L1, 'L', WA, -0.018, -0.004); Ph = ov(Rh, 'R', WA, 0.026, 0.006); Pm = ov(Rm, 'R', WS, 0.026, 0.0); PG = mid_(aL1, aR1, 0.42); PU = mid_(aL1, aR1, 0.52); P3 = mid_(aL0, aR3, 0.56); PR = ov(R4, 'R', WE, 0.030, 0.006); PE = ov(L4, 'L', WE, -0.020, 0.006); sway = np.stack([life(t, 5, 0.0024), life(t, 6, 0.0018), 0 * t], 1)
    pel = k((0, P0), (2.86, P0), (3.06, P0 + 0.10 * (P0 - P1)), (3.50, Ph), (3.60, Ph + 0.2 * (P1b - Ph)), (3.94, P1b), (4.02, P1b), (4.44, PG), (LIFT, PG - 0.03 * (PU - PG)), (UP, PU), (6.54, PU), (6.90, P1b), (7.02, P1b), (7.44, Pm), (7.52, Pm), (7.92, P0), (9.36, P0), (9.60, P0 + 0.06 * (P0 - P3)), (10.16, P3), (PUSH, P3), (TRUE, P3 + 0.05 * (P3 - P0)), (11.06, P3), (11.50, P0), (11.62, P0), (12.02, PR), (12.22, PR), (12.86, PE)) + sway; pel[:, 2] = rig.J[0, 2]
    pel[:, 2] = tall(rig, R, pel, feet, on, 0.9955, FPS) + k((0, 0.0036), (2.95, 0.0036), (3.2, -0.004), (3.9, -0.006), (4.46, -0.022), (LIFT, -0.050), (5.18, -0.048), (UP, -0.0010), (6.55, -0.002), (6.92, -0.006), (7.5, -0.007), (7.95, -0.003), (8.35, 0.0036), (9.38, 0.0030), (9.62, -0.006), (10.15, -0.006), (11.1, -0.005), (11.95, -0.005), (12.25, -0.004), (12.95, 0.0036)) + 0.0011 * (br - 0.5)
    b = Body(rig, t, R, pel)
    # ---- head: eyes, then head, then chest
    CAM, AT = camera(N, fl0); word = lambda r, u_: on_word(r, u_, TILT, fl0)
    hY = k((0, -50), (0.30, -50), (1.05, -57), (1.44, -56), (1.92, -10), (2.42, -9), (2.92, -47), (3.6, -57), (4.4, -60), (LIFT, -59), (UP, -54), (6.62, -55), (7.3, -53), (8.0, -50), (8.56, -41), (9.30, -41), (9.96, -59), (TRUE, -58), (11.08, -57), (11.44, -24), (11.90, 40), (12.46, 45), (12.58, 45), (13.10, -4)) + life(t, 7, 0.9)
    hU = k((0, -5), (0.6, -7), (1.44, -6), (1.66, -8), (1.98, 0.5), (2.42, 0.0), (2.70, -4.5), (3.02, 1.0), (3.4, -9), (4.3, -22), (LIFT, -24), (UP, -14), (6.62, -13), (7.4, -9), (8.2, -8), (8.60, -11), (9.30, -11), (9.9, -20), (TRUE, -18), (11.08, -14), (11.5, -5), (11.94, 1.0), (12.5, 2.0), (12.76, -1.6), (13.16, 1.4)) + life(t, 8, 0.6)
    hT = k((0, 1.0), (0.34, 1.0), (1.05, 10.5), (1.42, 10.0), (1.98, -4.0), (2.40, -3.4), (2.95, 1.0), (4.3, 5.0), (LIFT, 6.0), (UP, 1.0), (6.62, 2.0), (7.6, 0.0), (8.16, -2.0), (8.62, -13.5), (9.28, -13.0), (9.86, 2.0), (TRUE, 0.5), (11.1, 0.0), (11.9, 4.0), (12.5, 3.0), (13.2, -4.4)) + life(t, 9, 0.5)
    R[:, IX['head']] = turn(hY, hU, hT); nk = turn(hY, np.where(hU < cU, cU + 0.15 * (hU - cU), hU), hT); R[:, IX['neck']] = half(R[:, IX['chest']], nk, 0.45)
    # ---- arms: they hang; then each hand by what it touches
    sh = dict(L=0.8 * br + k((0, 0), (3.6, 0), (4.3, 5.0), (LIFT, 1.0), (UP, 5.0), (6.7, 2.0), (7.4, 0.0)), R=0.8 * br + k((0, 3.0), (2.3, 3.0), (2.72, 7.0), (3.3, 2.0), (LIFT, -1.0), (UP, 4.0), (6.9, 0.0), (7.7, 0.0), (8.5, 4.0), (9.3, 4.0), (10.2, 6.5), (11.1, 6.5), (11.6, 0.0)))
    loose(b, cY, cU, cT, sh); knee = {s: yawof(feet[s][1]) * 0.62 + pY * 0.38 for s in 'LR'}; legs(rig, R, pel, feet, knee); b.see(); hangs = {s: (b.p[:, IX['hand.' + s]].copy(), R[:, IX['hand.' + s]].copy()) for s in 'LR'}
    slide = k((0, 0.0060), (2.86, 0.0060), (2.92, 0.0064), (3.12, 0.0)); fing = lambda *a: k(*[(x, handvec(POSE[n])) for x, n in a]); hv, cv, wv = lambda d: b.way('head', d), lambda d: b.way('chest', d), lambda d: turned(d); a_ = np.radians(TILT)

    def turned(d):      # a direction in the picture's own frame that turns with the word
        d = np.asarray(d, float); return np.stack([d[0] * np.cos(a_) + d[2] * np.sin(a_), d[1] + 0 * a_, -d[0] * np.sin(a_) + d[2] * np.cos(a_)], 1)

    fr = fing((0, 'chin'), (2.26, 'chin'), (2.70, 'push'), (3.16, 'push'), (3.62, 'rest'), (3.95, 'rest'), (4.44, 'lay'), (FREE + 0.12, 'lay'), (FREE + 0.62, 'rest'), (7.80, 'rest'), (8.40, 'flat'), (9.40, 'flat'), (9.98, 'one'), (OFF + 0.02, 'one'), (OFF + 0.55, 'rest')); fl = fing((0, 'inpocket'), (2.92, 'inpocket'), (3.24, 'slip'), (3.56, 'rest'), (3.86, 'rest'), (4.26, 'lay'), (FREE - 0.14, 'lay'), (FREE + 0.35, 'rest'), (7.40, 'rest'), (7.84, 'slip'), (8.14, 'slip'), (8.52, 'inpocket'))
    # his right: beard, glasses, under the word, down; then one fingertip under the comma, and down
    rub = 0.0035 * np.sin(2 * np.pi * 0.55 * t) * (1 - ss(1.25, 1.55, t)); H1 = b.hand('R', hv(CHIN_R['fingers']), hv(CHIN_R['palm'])); H2 = b.hand('R', hv([0.26, -0.22, 0.94]), hv([0.80, 0.56, -0.10])); w1 = b.wrist('R', b.on('head', CHIN_R['at']) + hv([0.15, 0, 1.0]) * rub[:, None], H1, 'chin'); w2 = b.wrist('R', b.on('head', RIM) - hv([0, 0, 1.0]) * slide[:, None], H2, 'push')
    UNDER, OVER, PAD = (0.0, 0.100, 0.0085), (0.0, 0.100, 0.0085), 0.0100      # where in the hand the letters lie, and how thick a fingertip is
    Hu = b.hand('R', wv([-0.88, -0.24, 0.30]), wv([0.26, 0.06, 0.96])); wu = b.wrist('R', word(2.26, 0.0) + [0, 0.004, 0], Hu, None, UNDER); down_ = np.array([0.03, 0.02, -0.060])
    Hn = b.hand('R', wv([-0.84, -0.26, 0.34]), wv([-0.10, -0.80, 0.42])); tipat = word(2.72, -0.118) - wv([0, 0, 1.0]) * PAD; wn = b.wrist('R', tipat, Hn, 'one'); hR, HR = hangs['R']
    slope = np.radians(k((0, 0.0), (8.62, 0.0), (8.90, 5.0), (9.04, 5.0), (9.28, -1.0), (9.42, 0.0))); Hf = b.hand('R', np.stack([0 * t - 0.955, 0 * t - 0.29, 0.03 - np.sin(slope)], 1), np.stack([-np.sin(slope), 0 * t + 0.10, 0 * t - 0.99], 1)); level = b.wrist('R', on_word(2.98, TOP + 0.045, 0 * t, fl0) + [0, -0.004, 0], Hf, 'flat', 1); low = 0.55 * hR + 0.45 * level
    q, h = b.path([(0, w1, H1, b.zero), ((2.24, 2.90), w2, H2, cv([-0.030, -0.020, -0.012])), (3.14, w2, H2, b.zero), ((3.18, 4.22), wu + down_, Hu, cv([-0.020, -0.050, -0.040])), ((4.20, 4.60), wu, Hu, b.zero), ((FREE + 0.10, FREE + 0.40), wu + 0.55 * down_, Hu, b.zero), ((FREE + 0.36, 7.70), low, slerp(HR, Hf, 0.35), cv([-0.02, -0.03, -0.01])), ((7.72, 8.52), level, Hf, cv([-0.01, -0.02, 0.0])), ((9.36, TOUCH - 0.14), wn + [0.012, 0, -0.026], Hn, cv([-0.01, -0.02, -0.01])), ((TOUCH - 0.18, TOUCH + 0.06), wn, Hn, b.zero), ((OFF, OFF + 0.24), wn + [0.014, 0, -0.022], Hn, b.zero), ((OFF + 0.18, 12.30), hR, HR, cv([-0.02, -0.035, 0.0]))])
    use = 1 - ss(12.22, 12.42, t); d1 = (ss(3.2, 4.0, t) * (1 - ss(6.9, 7.7, t)))[:, None]; d2_ = (ss(6.9, 7.8, t) * (1 - ss(9.40, 10.0, t)))[:, None]; d2 = (ss(9.45, 10.0, t) * (1 - ss(11.3, 12.1, t)))[:, None]; d0 = (1 - ss(3.2, 4.0, t))[:, None]; pole = unit(cv([-0.42, -0.10, -0.90])) * d0 + unit(cv([-0.55, 0.45, -0.70])) * d1 + unit(cv([-0.42, 0.40, -0.82])) * d2 + unit(cv([-0.50, 0.10, -0.86])) * d2_ + b.out('R') * np.clip(1 - d0 - d1 - d2 - d2_, 0, 1); b.arm('R', q, h, use, pole)
    # his left: out of the pocket, on top of the word, off it, and back into the pocket
    (wp, HP), (wq, HQ) = b.pocket('L'); Ho = b.hand('L', wv([-0.93, 0.26, -0.16]), wv([-0.16, 0.02, -0.98])); wo = b.wrist('L', word(2.30, TOP) + [0, -0.006, 0], Ho, None, OVER); lift = np.array([0.035, -0.030, 0.050]); pv = lambda d: b.way('pelvis', d)
    q, h = b.path([(0, wp, HP, b.zero), ((2.92, 3.34), wq, HQ, b.zero), ((3.26, 4.16), wo + lift, Ho, pv([0.08, -0.09, 0.0])), ((4.10, 4.46), wo, Ho, b.zero), ((FREE - 0.10, FREE + 0.20), wo + 0.8 * lift, Ho, b.zero), ((FREE + 0.14, 7.96), wq, HQ, cv([0.060, -0.030, 0.0]) + pv([0.02, 0, 0])), ((7.94, 8.44), wp, HP, b.zero)])
    e = (ss(3.1, 3.9, t) * (1 - ss(7.0, 7.8, t)))[:, None]; b.arm('L', q, h, np.ones(N), unit(cv([0.66, 0.70, -0.25])) * (1 - e) + unit(cv([0.72, 0.25, -0.55])) * e)
    # ---- wrists share each turn with the arm, and loose hands trail it
    chin, push, under, nudge, flat = 1 - ss(2.22, 2.50, t), ss(2.62, 2.90, t) * (1 - ss(3.14, 3.40, t)), ss(4.05, 4.45, t) * (1 - ss(FREE + 0.12, FREE + 0.50, t)), ss(9.80, 10.12, t) * (1 - ss(OFF, OFF + 0.36, t)), ss(8.20, 8.50, t) * (1 - ss(9.34, 9.60, t)); tR = b.tips('R', fr, 0) * (t < 3.7)[:, None] + b.tips('R', fr, UNDER) * ((t >= 3.7) & (t < 7.7))[:, None] + b.tips('R', fr, 1) * ((t >= 7.7) & (t < 9.7))[:, None] + b.tips('R', fr, 0) * (t >= 9.7)[:, None]
    pocket = 1 - ss(2.92, 3.25, t) + ss(7.60, 7.92, t); over = ss(3.95, 4.30, t) * (1 - ss(FREE - 0.08, FREE + 0.28, t)); tL = np.where(((t > 3.6) & (t < 7.3))[:, None], b.tips('L', fl, OVER), b.tips('L', fl, 'knuckles'))
    Wr.relax(rig, R, pel, 'R', tR, chin + push + under + flat + nudge, HANG * ss(11.7, 12.4, t), fps=FPS); Wr.relax(rig, R, pel, 'L', tL, np.clip(pocket + over, 0, 1), 0 * t, fps=FPS); b.see()
    if look is not None:
        for s, what, win, room in (('L', 'jeans', (3.52, 4.3), 0.002), ('L', 'body', (3.52, 4.3), 0.004), ('L', 'body', (6.7, 7.95), 0.004), ('R', 'jeans', (11.4, LONG), 0.004), ('R', 'body', (3.2, 4.3), 0.004)):
            b.give(look, s, what, win, dict(L=fl, R=fr)[s], room)
    b.wrists(); p = b.p
    for s, q_, tp, win in (('R', word(2.26, 0.0) + [0, 0.004, 0], UNDER, (4.62, FREE + 0.08)), ('L', word(2.30, TOP) + [0, -0.006, 0], OVER, (4.48, FREE - 0.12)), ('R', tipat, 0, (TOUCH + 0.08, OFF - 0.02))):
        m = (t > win[0]) & (t < win[1]); at = p[:, IX['hand.' + s]] + np.einsum('fij,fj->fi', R[:, IX['hand.' + s]], b.tips(s, dict(L=fl, R=fr)[s], tp)); d = (at - q_)[m] * PX; e = np.linalg.norm(d, axis=1); print('  hand', s, 'on the word %.2f-%.2f s: off by up to %.2f px at %.2f s, %s' % (*win, e.max(), t[m][e.argmax()], d[e.argmax()].round(1)))
    # ---- face and eyes
    E = X.E; aim = dict(E['small'], press=0.35, squintL=0.5, knit=0.15, browInL=-0.35, browOutL=0.55, browInR=-0.45, blinkR=0.0, side=-0.35, smileL=0.35, smileR=0.10); strain = dict(E['focus'], press=0.9, lid=0.0, browInL=-0.55, browInR=-0.5, knit=0.8, puff=0.25)
    ex = acting(t, (0, dict(E['think'], lid=0.0)), (1.46, dict(E['over'], smileL=0.62, smileR=0.30, browOutL=0.70, browOutR=0.85)), (2.50, dict(E['small'], browInL=-0.15, browInR=-0.15, squintL=0.35, squintR=0.35)), (3.10, dict(E['focus'], knit=0.55, squintL=0.4, squintR=0.4, frown=0.15, press=0.5, lid=0.0)), (4.62, strain), (UP - 0.10, dict(E['notice'], smileL=0.25, smileR=0.15, wideL=0.2, wideR=0.2), 1.2), (7.0, 'small', 1.2), (8.30, aim), (9.24, dict(E['small'], browOutL=0.75, browOutR=0.55, browInL=0.2, smileL=0.5, smileR=0.25, press=0.3)), (10.0, dict(E['small'], press=0.55, squintL=0.4, squintR=0.4, browInL=-0.2, browInR=-0.2)), (TRUE + 0.02, dict(E['small'], browOutL=0.4, browOutR=0.4)), (11.22, 'notice'), (12.02, 'warm', 1.3), (12.80, 'grin', 1.25))
    bl = blinks(t, ((1.40, 1.0), (4.36, 0.9), (6.86, 1.1), (9.38, 0.9), (12.60, 1.1))); one = keys(t, (0, 0.0), (8.40, 0.0), (8.60, 1.0), (9.18, 1.0), (9.36, 0.0), (LONG, 0.0)); ex[:, X.CI['blinkL']] = bl; ex[:, X.CI['blinkR']] = np.maximum(bl, one); hd = p[:, IX['head']] + [0, 0, 0.10]; jump = lambda a: ss(a, a + 0.07, t)[:, None]
    us = CAM + darts(t, 4, 0.0); end = word(2.5, 0.3); gaze = word(0.4, 0.3) * (1 - S5(0.34, 1.10, t))[:, None] + end * S5(0.34, 1.10, t)[:, None]; glass = np.repeat(world(10.6, 1.2, fl0)[None], N, 0) + [0, -0.50, 0]
    for a, q in ((1.42, us), (2.64, word(2.6, 0.3)), (4.34, word(2.3, 0.0)), (4.90, end), (7.0, word(1.6, 0.3)), (8.56, word(2.5, 0.1)), (8.92, word(0.5, 0.1)), (9.22, word(2.72, 0.0)), (11.22, glass), (12.60, us)):
        gaze = gaze * (1 - jump(a)) + q * jump(a)
    gaze = eyes(R[:, IX['head']], hd, gaze, ex)
    return dict(R=R, root=pel, joints=p, fingersL=fl, fingersR=fr, face=ex, gaze=gaze, slide=slide, fps=FPS, floor=fl0, cam=CAM, cam_at=AT, cam_lens=LENS, size=np.array([1440, 900]), pocketL=1 - ss(2.98, 3.12, t) + ss(8.10, 8.26, t), pocketR=0 * t, onL=on['L'], onR=on['R'], head=hd, az=0 * t, tilt=TILT)


def off_the_knit(d, rig, turn_by=-22.0, back=(-25.0, -8.0)):
    """On its way into the pocket his left thumb would go into the sweater: his wrist turns a little, and the thumb lies back. (Of him, only that hand changes.)"""
    f = np.arange(len(d['R'])); w = S5(242, 250, f) * (1 - S5(261, 268, f)); h = rig.hands[0]; j = IX['hand.L']; ax = unit(h.wr + (0.5 * (h.fing[1]['k'] + h.fing[2]['k'])) @ h.F * h.s - rig.J[j]); d['R'] = np.array(d['R']); d['fingersL'] = np.array(d['fingersL'])
    d['R'][:, j] = d['R'][:, j] @ Ro.from_rotvec(np.radians(turn_by * w)[:, None] * ax).as_matrix(); d['fingersL'][:, 17] += back[0] * w; d['fingersL'][:, 18] += back[1] * w; return d


if __name__ == '__main__':
    from stage import Look
    rig = Rig(); d = off_the_knit(film(rig, Look(rig) if '--quick' not in sys.argv else None), rig); a = [x for x in sys.argv[1:] if not x.startswith('--')]; np.savez(os.path.join(B.D, 'P', 'anim', (a[0] if a else 'about') + '.npz'), **d); print('ACT', len(d['R']), 'frames')
