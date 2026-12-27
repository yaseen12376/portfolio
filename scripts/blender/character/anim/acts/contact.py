"""Contact: you ask for the resume, and he gets it for you.

  python acts/contact.py [--quick]      writes build/3d/character/P/anim/contact_act.npz

He leans on the card, arms folded (contact_more.py `leans`; pose contact_a). His eyes find the sheet on the floor. He pushes off with his shoulder, and one long step
takes him down on a knee, his other foot still where it stood. Two fingers take the sheet by its corner. Up again; he reads a line, it will do, and you get a
nod; he winds up, steps in, and deals it to you like a card. A step back, his shoulder finds the card, his arms fold.
Begins and ends as `leans` does, so the page can go from the one into the other."""
import os
import sys

import numpy as np
from scipy.interpolate import PchipInterpolator

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from acts.case import Act, E
from acts.moves import *

FPS, LONG = 30, 9.2
CLEAR = 0.9
OUT = 0.12      # his fingers leave the pocket so long after WIND
PICK, UP, READ, NOD, WIND, DEAL, FREE, BACK = 1.86, 2.16, 3.40, 4.66, 5.20, 5.62, 5.73, 6.50      # his fingers have the corner; he rises; reads; it will do; winds up; the flick; it is off; he goes back
PACE = ((0, 0), (1.0, 1.0), (2.2, 2.2), (3.20, 3.20), (3.90, 4.44), (4.40, 4.98), (5.4, 5.98), (6.6, 7.18), (7.6, 8.18), (LONG - 0.58, LONG))      # (seconds that pass, seconds of the story below): he is a quick reader
WK, WC, WD = -66.0, -20.0, 6.0      # which way he faces: on his knee, reading, dealing
PINCH = (0, 4)                      # the fingers that take it: first finger and thumb
# to read it he holds it properly (hold_sheet.py): how the page lies in his hand, and where; and how it stands before him: turned to him, leaning back, its top to the side; from his chest
REL, GRIP = np.array([[-0.9373, 0.3301, 0.1118], [-0.3483, -0.8998, -0.2627], [0.0139, -0.2851, 0.9584]]), np.array([0.01946, -0.0263, -0.06232])
WOUND_OFF, OFF = (((0.0, 0.42, 1.0), -24), ((0.30, 0.10, 1.0), -146)), np.array([-0.172, -0.186, -0.112])      # wound up, and as it leaves him (under); and where his wrist is then, from his shoulder
READS = dict(yaw=15.0, lean=0.60, roll=-13.0, at=(-0.085, -0.245, 0.338))


def pose_(n):
    return np.load(os.path.join(B.D, 'P', 'anim', f'pose_contact_{n}.npz'))


def seen(d, s, part):
    """Hand s of a pose as seen from a part of him: (where, turn, which way the elbow points)."""
    j, R = d['joints'][0], d['R'][0]; b, h = IX[part], IX['hand.' + s]; T_ = R[b].T; return T_ @ (j[h] - j[b]), T_ @ R[h], T_ @ unit(j[IX['loarm.' + s]] - (j[IX['uparm.' + s]] + j[h]) / 2)


def under(rig, face, spin):
    """His right hand under the page as he holds it: face: the way its print looks; spin: where his fingers point, seen from above (0: the picture's right, -90: toward us)."""
    n, a = unit(np.asarray(face, float)), np.radians(spin); f = np.array([np.cos(a), np.sin(a), 0.0]); f = unit(f - n * (f @ n)); m = REL[:, 2]; g = rig.hands[1].F[1]; g = unit(g - m * (g @ m)); return np.stack([f, np.cross(n, f), n], 1) @ np.stack([g, np.cross(m, g), m], 1).T


def film(rig, look=None):
    pa, pb, pc, pd = (pose_(n) for n in 'abcd'); fl0 = rig.floor; O = lambda yaw, x, y: (turn(np.array([yaw]))[0] @ [x, y, 0])[:2]
    # ---- where he is: his right foot stays where it stands while he goes down, and he comes back to it
    aL, aR = (*pa['joints'][0, IX['toe.L']][:2], -6.0), (*pa['joints'][0, IX['toe.R']][:2], 2.0); K = np.array(aR[:2]) - O(WK, -0.050, 0.130)
    kL = place(K, WK, 0.062, -0.145, 8); cR = (-0.345, -0.070, -34.0); C = np.array(cR[:2]) - O(WC, -0.058, 0.0); cL = place(C, WC, 0.105, -0.050, 14); Dd = np.array(cR[:2]) - O(WD, -0.085, 0.100); dL = place(Dd, WD, 0.070, -0.130, 12)
    clock = PchipInterpolator(*np.array(PACE).T); t = clock(np.arange(round(PACE[-1][0] * FPS) + 1) / FPS); t[-1] = LONG; q = lambda *a: keys(t, *a, (LONG, a[-1][1]))
    more = dict(L=(q((0, 34.0), (0.56, 34.0), (0.86, 0.0), (7.36, 0.0), (7.80, 34.0)), 0 * t), R=(q((0, 0.0), (0.92, 0.0), (1.68, 66.0), (2.30, 66.0), (2.74, 20.0), (3.02, 0.0), (5.52, 0.0), (5.84, 40.0), (6.44, 42.0), (6.92, 0.0)), q((0, 0.0), (0.92, 0.0), (1.60, -52.0), (2.44, -52.0), (2.92, 0.0))))
    prints = dict(L=[(0, 0, *aL), (0.54, 1.04, *kL), (3.00, 3.42, *cL), (5.30, 5.62, *dL), (7.16, 7.68, *aL)], R=[(0, 0, *aR), (2.50, 3.00, *cR, 0.030), (6.52, 7.08, *aR, -0.040)])
    a = Act(rig, LONG, prints, lambda n, fl: (np.repeat(pa['cam'], n, 0), np.repeat(pa['cam_at'], n, 0)), float(pa['cam_lens']), clock=t); a.feet = steps(rig, prints, t, more); k, N, z = a.k, a.N, np.zeros(a.N); up = np.array([0, 0, 1.0])
    # ---- his weight
    H = lambda o, yaw, x, y: np.r_[np.asarray(o, float) + O(yaw, x, y), 0]; PA = pa['root'][0] * [1, 1, 0]; PK, PC, PW, PD = H(K, WK, -0.010, 0.050), H(C, WC, -0.045, 0.0), H(C, WC, -0.050, 0.020), H(Dd, WD, 0.030, -0.060); PK1 = H(K, WK, 0.030, -0.030)
    pel = k((0, PA), (0.40, PA), (0.64, PA + [-0.018, -0.012, 0]), (1.04, 0.45 * PA + 0.55 * PK), (1.72, PK), (2.14, PK), (2.56, PK1), (3.04, 0.45 * PK1 + 0.55 * PC), (3.44, PC), (WIND - 0.06, PC), (WIND + 0.14, PW), (DEAL + 0.30, PD), (6.42, PD + [-0.010, -0.008, 0]), (6.70, PD + [0.02, 0.035, 0]), (7.10, 0.70 * PA + 0.30 * PD), (7.62, PA + [-0.004, 0, 0]), (8.0, PA), (LONG, PA))
    down = k((0, 0.0), (0.44, 0.0), (0.70, -0.006), (1.0, -0.014), (3.0, -0.010), (3.46, 0.0), (WIND, 0.0), (WIND + 0.30, -0.010), (DEAL + 0.16, -0.006), (6.4, -0.004), (6.9, -0.010), (7.6, -0.002), (8.1, 0.0), (LONG, 0.0)); knee = k((0, 0.0), (0.92, 0.0), (1.74, 1.0), (2.18, 1.0), (2.96, 0.0), (LONG, 0.0))
    A_ = dict(pel=(10.0, 0.0, 7.0), chest=(4.0, 1.0, 9.0), head=(0.0, -2.0, -7.0))
    pY = k((0, 10.0), (0.42, 10.0), (1.10, WK + 14), (1.70, WK), (2.20, WK), (2.74, WK + 14), (3.36, WC - 4), (WIND, WC - 4), (WIND + 0.20, WC + 10), (DEAL + 0.18, WD + 10), (6.42, WD + 10), (6.86, 34), (7.30, 24), (7.86, 10.0), (LONG, 10.0)); pU = k((0, 0.0), (0.6, 0.0), (1.1, -8.0), (1.78, -30.0), (2.10, -29.0), (2.60, -10.0), (3.2, 1.0), (WIND, 1.0), (WIND + 0.28, 2.0), (DEAL + 0.14, -4.0), (6.3, -4.0), (7.0, -2.0), (7.7, 0.0), (LONG, 0.0)); pT = k((0, 7.0), (0.36, 7.0), (0.74, -2.0), (1.3, 0.0), (2.4, 0.0), (2.76, -3.0), (3.44, 5.0), (WIND, 5.0), (WIND + 0.30, 4.0), (DEAL + 0.14, 2.0), (6.4, 2.0), (6.86, -3.0), (7.22, 2.0), (7.90, 7.0), (LONG, 7.0))
    cY = k((0, 4.0), (0.32, 4.0), (1.02, WK + 10), (1.66, WK + 20), (2.20, WK + 18), (2.80, WK + 16), (3.46, WC + 4), (WIND - 0.04, WC + 4), (DEAL - 0.10, 44.0), (DEAL + 0.10, 28.0), (DEAL + 0.26, 25.0), (6.36, 21.5), (6.84, 36.0), (7.34, 16.0), (7.92, 4.0), (LONG, 4.0)); cU = k((0, 1.0), (0.5, -1.0), (1.0, -16.0), (1.74, -59.0), (1.96, -59.5), (2.24, -51.0), (2.76, -14.0), (3.30, 2.0), (WIND - 0.06, 1.0), (DEAL - 0.12, 3.0), (DEAL + 0.14, -8.0), (6.36, -4.8), (7.0, -4.0), (7.7, 0.6), (8.2, 1.0), (LONG, 1.0)); cT = k((0, 9.0), (0.34, 9.0), (0.82, 0.0), (1.74, -14.0), (2.12, -13.0), (2.8, 1.0), (3.44, -6.0), (WIND, -6.0), (WIND + 0.32, -3.0), (DEAL + 0.14, 2.0), (6.4, 2.0), (6.9, -1.0), (7.40, 6.0), (7.94, 9.0), (LONG, 9.0))
    hY = k((0, 0.0), (0.12, 0.0), (0.52, -52), (0.90, -58), (1.60, WK - 8), (2.24, WK - 8), (2.86, WC - 22), (3.40, WC - 2), (NOD - 0.22, WC), (NOD + 0.06, WC - 1), (NOD + 0.22, -5), (WIND + 0.10, -4), (DEAL, 4), (DEAL + 0.24, -3), (6.40, -3), (6.80, 44), (7.24, 40), (7.74, 2), (8.4, 0.0), (LONG, 0.0)); hU = k((0, -2.0), (0.12, -2.0), (0.52, -14), (1.0, -26), (1.72, -58), (1.96, -59), (2.40, -40), (3.02, -18), (3.42, -20), (4.16, -22), (NOD - 0.34, -20), (NOD - 0.18, -16), (NOD, -25), (NOD + 0.22, -1.0), (WIND + 0.16, 1.0), (DEAL + 0.10, -3.0), (6.38, -0.6), (6.84, -9), (7.3, -6), (7.8, -1.0), (8.3, -2.0), (LONG, -2.0)); hT = k((0, -7.0), (0.14, -7.0), (0.60, 2.0), (1.70, 4.0), (2.3, 3.0), (3.40, 6.0), (4.02, 6.0), (4.34, 2.0), (NOD + 0.24, 5.0), (WIND + 0.2, 4.0), (DEAL + 0.20, 4.0), (6.40, 7.0), (6.84, 0.0), (7.8, -6.0), (8.3, -7.0), (LONG, -7.0))
    a.body(pel, down, pY, pU, pT, cY, cU, cT, hY, hU, hT, reach=0.9945); KZ = fl0 + 0.222; a.pel[:, 2] = np.where(knee > 0, a.pel[:, 2] * (1 - knee) + KZ * knee, a.pel[:, 2]); wa = 1 - ss(0.30, 0.62, t) + ss(7.60, 8.10, t); a.pel[:, 2] += (pa['root'][0, 2] - a.pel[:, 2]) * wa; b = a.b; b.see()
    hang = a.arms(dict(L=1.4 * (a.br - 0.5) + k((0, 0.0), (1.2, 4.0), (2.2, 4.0), (3.2, 0.0), (LONG, 0.0)), R=1.4 * (a.br - 0.5) + k((0, 0.0), (1.2, -2.0), (PICK, -17.0), (2.3, -11.0), (3.0, 1.0), (WIND, 1.0), (WIND + 0.3, 5.0), (DEAL + 0.12, 3.0), (6.4, 2.0), (7.4, 0.0), (LONG, 0.0))))
    # his knees: over his feet; on the way down the right one goes to the floor beside his left foot; where he leans, as in the pose
    poles = {}
    for s in 'LR':
        y = np.radians(yawof(a.feet[s][1]) * 0.62 + a.pY * 0.38); v = np.stack([np.sin(y), -np.cos(y), 0 * y + 0.05], 1); j0 = pa['joints'][0]; va = unit(j0[IX['shin.' + s]] - (j0[IX['thigh.' + s]] + j0[IX['foot.' + s]]) / 2); v = v * (1 - wa[:, None]) + va * wa[:, None]
        if s == 'R':
            w = gaussian_filter1d(ss(1.0, 1.5, t) * (1 - ss(2.3, 2.8, t)), 2)[:, None]; v = v * (1 - w) + (turn(np.array([WK]))[0] @ unit(np.array([-0.15, -0.62, -0.72]))) * w
        poles[s] = unit(v)
    legs(rig, a.R, a.pel, a.feet, dict(L=z, R=z), poles); b.see()
    part = lambda s, x, P: (b.p[:, IX[P]] + b.way(P, x[0]), a.R[:, IX[P]] @ x[1], b.way(P, x[2])); cv = lambda d: b.way('chest', d); hands = {s: b.p[:, IX['hand.' + s]].copy() for s in 'LR'}
    # ---- his right hand: off his arm, down to the corner; the sheet up before him; across to his left, and out
    (rA, RA, eA), (rC, RC, eC), (rD, RD, eD) = part('R', seen(pa, 'R', 'chest'), 'chest'), part('R', seen(pc, 'R', 'chest'), 'chest'), part('R', seen(pd, 'R', 'chest'), 'chest'); fr = a.fing((0, 'hold'), (0.46, 'hold'), (0.86, 'rest'), (1.36, 'rest'), (1.66, 'touch'), (PICK, 'pinch'), (UP + 0.16, 'pinch'), (3.14, 'sheet'), (FREE - 0.05, 'sheet'), (FREE + 0.10, 'open'), (6.42, 'open'), (6.92, 'rest'), (7.56, 'rest'), (8.12, 'hold'), (LONG, 'hold'))
    grip = 0.5 * (b.tips('R', a.fing((0, 'pinch'), (1, 'pinch')), PINCH[0]) + b.tips('R', a.fing((0, 'pinch'), (1, 'pinch')), PINCH[1])); W = turn(np.array([WK]))[0]; at = np.r_[K, fl0] + W @ np.array([-0.086, -0.212, 0.049]); Hp = b.hand('R', W @ unit(np.array([-0.05, -0.42, -0.90])), W @ unit(np.array([0.55, 0.72, -0.36]))); rP = at - np.einsum('fij,fj->fi', Hp, grip)
    # (the page before his eyes, and his hand on it)
    away = unit(cv([0, -1, 0]) * [1, 1, 0]) @ turn(np.array([READS['yaw']]))[0].T; pu = unit(up + READS['lean'] * away); pr = np.cross(away, up); c_, s_ = np.cos(np.radians(READS['roll'])), np.sin(np.radians(READS['roll'])); page = np.stack([pr * c_ + pu * s_, pu * c_ - pr * s_, np.cross(pr, pu)], 2)
    RS = page @ REL.T; rS = b.p[:, IX['chest']] + cv(np.array(READS['at']) - rig.J[IX['chest']]) - RS @ GRIP; own = ss(UP + 0.16, 3.14, t)      # (from here on the page and his hand are one, thumb on top, till he lets it go)
    Hw, RD = (np.repeat(under(rig, *x)[None], N, 0) for x in WOUND_OFF); rD = b.p[:, IX['uparm.R']] + OFF; rW = b.p[:, IX['chest']] + cv(np.array([0.030, -0.205, 0.330]) - rig.J[IX['chest']]); hR, HR = hang['R']; lift = np.array([0, 0, 0.035])
    q_, h_ = b.path([(0, rA, RA, b.zero), ((0.62, 1.44), 0.5 * hR + 0.5 * (rP + [0, 0, 0.12]), slerp(HR, Hp, 0.5), cv([-0.030, -0.060, 0.0])), ((0.78, PICK - 0.06), rP + lift * 0.4, Hp, cv([-0.02, -0.03, 0.0])), ((PICK - 0.16, PICK), rP, Hp, b.zero), ((UP - 0.16, UP + 0.20), rP + lift, Hp, b.zero), ((UP, 3.42), rS, RS, cv([-0.030, -0.050, 0.0])), ((WIND - 0.06, DEAL - 0.08), rW, Hw, cv([0.0, -0.030, -0.030])), ((DEAL - 0.15, DEAL + 0.17), rD, RD, cv([-0.02, -0.050, 0.010])), ((6.34, 7.16), hR, HR, cv([-0.030, -0.03, 0.0])), ((6.78, 7.74), rA, RA, cv([-0.030, 0.0, 0.0]))])
    m = lambda *v: gaussian_filter1d(k(*v), 3)[:, None]; pole = eA * m((0, 1.0), (0.5, 1.0), (0.9, 0.0), (7.3, 0.0), (8.1, 1.0), (LONG, 1.0)) + unit(cv([-0.62, 0.45, -0.45])) * m((0, 0.0), (0.5, 0.0), (0.9, 1.0), (2.3, 1.0), (3.1, 0.0), (LONG, 0.0)) + eC * m((0, 0.0), (2.3, 0.0), (3.1, 1.0), (WIND, 1.0), (DEAL - 0.1, 0.0), (LONG, 0.0)) + unit(cv([-0.62, -0.10, -0.60])) * m((0, 0.0), (WIND, 0.0), (DEAL - 0.1, 1.0), (DEAL + 0.1, 0.0), (LONG, 0.0)) + eD * m((0, 0.0), (DEAL - 0.1, 0.0), (DEAL + 0.1, 1.0), (6.4, 1.0), (7.1, 0.0), (LONG, 0.0)) + b.out('R') * m((0, 0.0), (6.4, 0.0), (7.1, 1.0), (7.3, 1.0), (8.1, 0.0), (LONG, 0.0))
    b.arm('R', q_, h_, np.ones(N), unit(pole))
    # ---- his left: off his other arm, onto his knee, into his pocket; loose for the throw; folded again (it lies on top: first out, last in; crossing.py)
    (lA, LA, fA) = part('L', seen(pa, 'L', 'chest'), 'chest'); KW = turn(np.array([WK]))[0]; LB = b.hand('L', KW @ unit(np.array([-0.34, -0.80, -0.52])), KW @ unit(np.array([-0.05, 0.46, -0.88]))); lB = b.wrist('L', b.p[:, IX['shin.L']] + KW @ np.array([-0.002, -0.030, 0.061]), LB, 'lay', 'knuckles'); fB = np.broadcast_to(KW @ unit(np.array([0.68, 0.72, 0.10])), (N, 3)); fl = a.fing((0, 'hold'), (0.50, 'hold'), (0.90, 'rest'), (1.24, 'rest'), (1.66, 'lay'), (2.34, 'lay'), (2.74, 'rest'), (3.00, 'rest'), (3.24, 'slip'), (3.34, 'slip'), (3.60, 'inpocket'), (WIND - 0.10, 'inpocket'), (WIND + 0.08, 'slip'), (WIND + 0.36, 'rest'), (7.30, 'rest'), (7.90, 'hold'), (LONG, 'hold')); hL, HL = hang['L']; (wp, HP), (wq, HQ) = b.pocket('L', (0.030, 0.010, 0.0)); aw = HP @ rig.hands[0].F[1]; off = wq - wp; off = off - aw * (off * aw).sum(1, keepdims=True); wo = wp - aw * 0.092 + off * CLEAR      # (wo: drawn out of it the way it went in, a little away from him)
    q_, h_ = b.path([(0, lA, LA, b.zero), ((0.30, 1.30), 0.6 * hL + 0.4 * lB, slerp(HL, LB, 0.4), cv([0.030, -0.130, 0.0])), ((0.80, 1.72), lB, LB, cv([0.020, -0.020, 0.0])), ((2.18, 3.14), hL, HL, cv([0.030, -0.020, 0.0])), ((2.66, 3.38), wq, HQ, cv([0.020, -0.010, 0.0])), ((3.26, 3.62), wp, HP, b.zero), ((WIND - 0.10, WIND + 0.19), wo, HP, b.zero), ((WIND + 0.02, DEAL + 0.20), hL, HL, cv([0.040, -0.010, 0.0])), (6.90, hL, HL, b.zero), ((7.18, 8.20), lA, LA, cv([0.030, -0.130, -0.02]))])
    pole = fA * m((0, 1.0), (0.5, 1.0), (1.0, 0.0), (7.0, 0.0), (7.8, 1.0), (LONG, 1.0)) + fB * m((0, 0.0), (0.5, 0.0), (1.0, 1.0), (2.2, 1.0), (2.74, 0.0), (LONG, 0.0)) + unit(cv([0.36, 0.80, -0.48])) * m((0, 0.0), (2.74, 0.0), (3.20, 1.0), (WIND, 1.0), (DEAL + 0.1, 0.0), (LONG, 0.0)) + b.out('L') * m((0, 0.0), (2.2, 0.0), (2.74, 1.0), (3.20, 0.0), (WIND, 0.0), (DEAL + 0.1, 1.0), (7.0, 1.0), (7.8, 0.0), (LONG, 0.0)); b.arm('L', q_, h_, np.ones(N), unit(pole))
    pk = ss(3.36, 3.60, t) * (1 - ss(WIND + 0.02, WIND + 0.24, t)); held = ss(PICK - 0.10, PICK, t) * (1 - ss(FREE - 0.02, FREE + 0.10, t)); lay = ss(1.60, 1.76, t) * (1 - ss(2.30, 2.46, t)); fold = 1 - ss(0.44, 0.60, t) + ss(8.0, 8.2, t); trail = 1 - np.clip(fold + held + lay + pk, 0, 1)
    grip = grip * (1 - own[:, None]) + GRIP * own[:, None]; tR = 0.5 * (b.tips('R', fr, PINCH[0]) + b.tips('R', fr, PINCH[1])); tR = tR * (1 - own[:, None]) + GRIP * own[:, None]; Wr.relax(rig, a.R, a.pel, 'R', tR, np.clip(held + fold, 0, 1), 0 * t, fps=FPS); Wr.relax(rig, a.R, a.pel, 'L', b.tips('L', fl, 'knuckles'), np.clip(pk + lay + fold, 0, 1), 0 * t, fps=FPS); b.see()
    if look is not None:
        for s, what, win, room in (('R', 'body', (0.5, 1.5), 0.004), ('L', 'body', (0.55, 1.2), 0.004), ('R', 'jeans', (1.0, 3.2), 0.004), ('R', 'body', (2.2, WIND), 0.004), ('L', 'body', (2.4, 3.3), 0.004), ('R', 'body', (WIND, FREE), 0.004), ('L', 'body', (WIND, 7.4), 0.004), ('R', 'body', (6.4, 7.5), 0.004)):
            b.give(look, s, what, win, dict(L=fl, R=fr)[s], room, on=np.where(held > 0.99, 0.0, 1.0) if (s, what) == ('R', 'jeans') else 1.0)
    # ---- both ends are the lean itself
    e = 1 - ss(0.0, 0.26, t) + ss(LONG - 0.42, LONG - 0.04, t); R0 = np.repeat(pa['R'], N, 0)
    for j in range(len(BONES)):
        a.R[:, j] = slerp(a.R[:, j], R0[:, j], e)
    a.pel[:] = a.pel * (1 - e[:, None]) + pa['root'] * e[:, None]; b.see(); b.wrists(); p = b.p
    for s in 'LR':
        x = p[:, IX['foot.' + s]] - a.feet[s][0]; f = a.on[s] & (e < 0.01); print('  foot', s, 'off where it is put by up to %.1f px' % (np.linalg.norm(x[f], axis=1).max() * PX))
    sh = p[np.searchsorted(t, PICK), IX['uparm.R']]; print('  from his shoulder to where his wrist should be %.3f, his arm is %.3f' % (np.linalg.norm(sh - rP[np.searchsorted(t, PICK)]), rig.len['loarm.R'] + rig.len['hand.R'])); gap = np.linalg.norm(p[:, IX['hand.R']] + np.einsum('fij,fj->fi', a.R[:, IX['hand.R']], grip) - at, axis=1) * PX; i0 = np.searchsorted(t, PICK); print('  his fingers to the corner, a picture each from 3 before he has it:', np.round(gap[i0 - 3:i0 + 6], 1)); print('  his knee over the floor at the bottom: %.3f; the corner is %.1f px from his fingers' % (p[np.searchsorted(t, PICK), IX['shin.R'], 2] - fl0, np.linalg.norm(p[:, IX['hand.R']] + np.einsum('fij,fj->fi', a.R[:, IX['hand.R']], grip) - at, axis=1)[np.searchsorted(t, PICK)] * PX))
    # ---- face
    want = dict(E['notice'], smileL=0.30, smileR=0.25); bend = dict(E['small'], press=0.45, squintL=0.2, squintR=0.2, lid=0.0); read = dict(E['small'], browOutL=0.40, browOutR=0.30, smileL=0.35, smileR=0.15, press=0.30); good = dict(E['small'], browOutL=0.70, browOutR=0.60, smileL=0.80, smileR=0.45, press=0.40); aim = dict(E['small'], smileL=0.7, smileR=0.5, squintL=0.35, squintR=0.35, browInL=-0.2, browInR=-0.2)
    ex = acting(t, (0, pa['face'][0] * 0 + pa['face'][0] if False else 'warm'), (0.10, want), (1.0, bend), (3.0, read), (NOD - 0.30, good), (NOD + 0.20, 'warm'), (WIND + 0.10, aim), (DEAL + 0.06, 'grin', 1.1), (6.8, 'small'), (7.9, 'warm', 1.2)); bl = blinks(t, ((0.20, 1.0), (2.72, 1.0), (NOD + 0.10, 1.1), (6.66, 1.0))); ex[:, X.CI['blinkL']] = ex[:, X.CI['blinkR']] = bl
    us = a.CAM + darts(t, 12, 0.0) * a.win[:, None]; sheet = np.r_[C, fl0] + np.array([-0.08, -0.36, 0.72]); line = ((t - READ) * 1.7) % 1.0; line = np.where((t > READ) & (t < NOD - 0.3), np.where(line < 0.86, line / 0.86, 1 - (line - 0.86) / 0.14) - 0.5, 0.0)[:, None] * b.way('head', [0.075, 0, 0]) + up * (-0.020 * np.clip(t - READ, 0, 1.3))[:, None]
    gz, hd = a.gaze(ex, us, (0.12, np.r_[K, fl0] + W @ np.array([-0.05, -0.34, 0.0])), (1.0, at), (2.30, sheet), (READ, sheet + line), (NOD + 0.04, us), (6.60, np.array([0.10, -0.05, fl0 + 0.55])), (7.66, us)); e1 = e[:, None]; face = ex * (1 - e1) + pa['face'] * e1; face[:, [X.CI['blinkL'], X.CI['blinkR']]] = ex[:, [X.CI['blinkL'], X.CI['blinkR']]]; gz = gz * (1 - e1) + pa['gaze'] * e1; fv = lambda x, s: x * (1 - e1) + pa['fingers' + s] * e1
    d = a.done(fv(fl, 'L'), fv(fr, 'R'), face, gz, hd, 0 * t, ((t > 3.43) & (t < WIND + OUT)) * 1.0, z, marks=np.interp([PICK, UP, READ, NOD, WIND, DEAL, FREE], t, np.arange(N) / FPS)); d['corner'] = p[:, IX['hand.R']] + np.einsum('fij,fj->fi', a.R[:, IX['hand.R']], grip); d['rel'], d['own'], d['pocket_deep'] = REL, own, 0.025; i0 = np.searchsorted(t, PICK); d['lies'] = d['corner'][i0:i0 + 5].mean(0); print('  the corner lies %.3f over the floor' % (d['lies'][2] - fl0)); return d


if __name__ == '__main__':
    from stage import Look
    rig = Rig(); d = film(rig, None if '--quick' in sys.argv else Look(rig)); np.savez(os.path.join(B.D, 'P', 'anim', 'contact_act.npz'), **d); print('ACT', len(d['R']), 'frames; its ends apart by %.3f px' % (np.linalg.norm(d['joints'][0] - d['joints'][-1], axis=1).max() * PX))
