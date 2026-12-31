"""A case study: he shows you the piece, and lifts the glass off it.

  python acts/case.py [--quick] [present lift ...]      writes build/3d/character/P/anim/case_<name>.npz

present   glasses up, he leans in, a hand on his thigh, finds the bit he likes, and turns to you, his palm open to it
lift      two steps in; the ball in one hand, the other on the glass's side; his knees give, it comes up; across in front of him and down at his other
          side. One hand rests on it as on a stick, the other shows you the piece, and goes to his pocket. Then the whole way back.
Each begins and ends as he stands beside the jar (STAND), so the page may play them in any order; between `take`s he holds the glass."""
import os
import sys

import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.spatial.transform import Rotation as Ro

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from acts import case_set as G
from acts.moves import *
from acts import gait
from acts.poses import POCKET_R, THIGH_L

FPS = 30
S, WS = (-0.545, -0.050), 14.0                          # where he stands beside it, and which way
FEET = dict(R=place(S, WS, -0.058, 0.004, -18), L=place(S, WS, 0.098, -0.050, 20))
US = 10.0                                               # the way to you from there, degrees
STAND = dict(pel=(WS - 4, 0.8, 5.0), chest=(WS - 2, 1.6, -4.6), head=(US - 3, -1.0, 4.2), shL=0.0, shR=1.0)
E = X.E
# from hold_ball.py: the fingers, and where the middle of what they hold is in the hand (across, along, out of the palm)
POSE.setdefault('cap', dict(index=(37, 45.5, 21.2, 4), middle=(34.9, 44.2, 20.8, 0), ring=(35.4, 44.1, 19.9, -3), little=(43.3, 49.5, 21.4, -7), thumb=(-16, 44, 22.4, 19.9)))      # a hand resting on it, as on a stick
POSE.setdefault('grip_ball', POSE['cap'])
POSE.setdefault('on_dome', dict(index=(12.4, 12.6, 6.2, 3), middle=(12.9, 13.8, 6.8, 0), ring=(12.8, 13.9, 7, -2), little=(12.4, 15, 7.1, -6), thumb=(-10, 2.5, -0.4, 2.6)))      # flat on the glass's round top
CAP, DOME = (-0.0034, 0.0540, 0.0238), (0.0206, 0.0315, 0.2013)
GRIP = CAP      # (he lifts it with the same hold: his palm over the ball, his fingers down round it. Only its back touched by his fingertips, it looked as if it slipped away)
CALM = dict(E['small'], smileL=0.42, smileR=0.34)
CLEAR = (0.060, 0.012, -0.020)      # how far out, forward and up a hand passes his sweater, on the way to a pocket


class Act:
    """The parts every piece here has: his feet, his hips over them, and what he does by himself."""

    def __init__(self, rig, long, prints, camera=G.camera, lens=G.LENS, win=True, clock=None):
        self.t = np.arange(round(long * FPS) + 1) / FPS if clock is None else clock; self.rig, self.T, self.N = rig, long, len(self.t); self.fl = rig.floor; self.win = ss(0, 0.8, self.t) * (1 - ss(long - 0.8, long, self.t))      # (nothing of his own at both ends: there he stands exactly as in every other piece)
        self.br = 0.5 + (breath(self.t, 3.8, 0.4) - 0.5) * self.win; self.prints = prints; self.feet = steps(rig, prints, self.t); self.on = {s: self.feet[s][3] for s in 'LR'}; self.R = np.tile(np.eye(3), (self.N, len(BONES), 1, 1)); self.CAM, self.AT = camera(self.N, self.fl); self.lens = lens

    def k(self, *a):
        return keys(self.t, *a, (self.T, a[-1][1])) if a[-1][0] < self.T else keys(self.t, *a)

    def own(self, seed, amp, **q):
        return life(self.t, seed, amp, **q) * self.win

    def over(self, print_, s, yaw, dx, dy):
        """Hips over foot s."""
        return ankle(self.rig, print_, s) + turn(np.array([yaw]))[0] @ [dx, dy, 0]

    def stroll(self, w0, w1, sway=0.26, ahead=0.012):
        """Where his hips are, and which way they face, from his steps alone: between his feet, a little to the one he stands on. w0, w1: how much of him is on
        his left foot at both ends. (xy, yaw)"""
        t = self.t; mid = []; P = self.prints
        for s, g in (('L', -1), ('R', 1)):
            mid += [(0.5 * (q[0] + q[1]), 0.5 + g * sway) for q in P[s][1:]]
        mid = sorted(mid); u = [0.0, mid[0][0] - 0.45] + [m[0] for m in mid] + [mid[-1][0] + 0.45, self.T]; v = [w0, w0] + [m[1] for m in mid] + [w1, w1]; w = gaussian_filter1d(np.interp(t, u, v), 2.5, mode='nearest')[:, None]; y = {s: yawof(self.feet[s][1]) for s in 'LR'}
        f = {s: self.feet[s][0] + turn(y[s])[:, :, 1] * -ahead for s in 'LR'}; xy = w * f['L'] + (1 - w) * f['R']; xy[:, 2] = 0; return gaussian_filter1d(xy, 2.2, axis=0, mode='nearest'), gaussian_filter1d(0.5 * (y['L'] + y['R']), 4.0, mode='nearest')

    def body(self, pel, down, pY, pU, pT, cY, cU, cT, hY, hU, hT, reach=0.9955):
        R, IXc = self.R, IX['chest']; pY, pU, pT = pY + self.own(1, 0.45), pU, pT + self.own(2, 0.25); cU = cU + 1.1 * (self.br - 0.5); cT = cT + self.own(4, 0.3); hY, hU, hT = hY + self.own(7, 0.8), hU + self.own(8, 0.55), hT + self.own(9, 0.45)
        R[:, 0] = turn(pY, pU, pT); R[:, IXc] = turn(cY, cU, cT); R[:, IX['waist']] = half(R[:, 0], R[:, IXc], 0.5); pel = pel.copy(); pel[:, 2] = (tall(self.rig, R, pel, self.feet, self.on, reach, FPS) if self.ride is None else self.ride(R, pel)) + down; pel[:, 2] = pel[:, 2] if self.even is None else self.even(pel[:, 2]); self.pel = pel; self.c = (cY, cU, cT); self.b = Body(self.rig, self.t, R, pel)
        R[:, IX['head']] = turn(hY, hU, hT); nk = turn(hY, np.where(hU < cU, cU + 0.15 * (hU - cU), hU), hT); R[:, IX['neck']] = half(R[:, IXc], nk, 0.45); self.pY = pY

    def arms(self, sh, swing=None):
        most, back = getattr(self, 'most', None), getattr(self, 'open', 0.0); loose(self.b, *self.c, sh, most=most, back=back, even=self.even)
        for s, x in (swing or {}).items():      # (x: how far forward he swings it, degrees; or, as gait.carriage has it, that, the elbow and how far out)
            loose(self.b, *self.c, sh, hang=(3.5 + x[0], *x[1:]) if isinstance(x, tuple) else (3.5 + x, 12.0 + 0.55 * np.maximum(x, -4)), only=s, most=most, back=back, even=self.even)
        knee = {s: yawof(self.feet[s][1]) * 0.62 + self.pY * 0.38 for s in 'LR'}; legs(self.rig, self.R, self.pel, self.feet, knee); self.b.see(); return {s: (self.b.p[:, IX['hand.' + s]].copy(), self.R[:, IX['hand.' + s]].copy()) for s in 'LR'}

    def fing(self, *a):
        return self.k(*[(x, handvec(POSE[n] if isinstance(n, str) else n)) for x, n in a])

    def near(self, s, mid, H, tip, on, long=0.291):
        """The hand rolls round what it holds (its middle, and where that is in the hand) until the wrist is within his arm's reach: (wrist, turn)."""
        v = -np.einsum('fij,j->fi', H, np.asarray(tip, float) @ self.rig.hands['LR'.index(s)].F); c = np.linalg.norm(v[0]); u = v / c; w = self.b.p[:, IX['uparm.' + s]] - mid; D = np.linalg.norm(w, axis=1); w = w / D[:, None]; t0 = np.arccos(np.clip((u * w).sum(1), -1, 1)); t1 = np.arccos(np.clip((c * c + D * D - long * long) / (2 * c * D), -1, 1))
        a = np.degrees(t0 - t1); a = np.where(on > 0.01, 4.0 * np.logaddexp(0, a / 4.0), 0.0); a = np.radians(gaussian_filter1d(np.minimum(a, np.degrees(t0)), 3)); Q = Ro.from_rotvec(unit(np.cross(u, w) + 1e-9) * a[:, None]).as_matrix(); H = Q @ H; return mid + np.einsum('fij,fj->fi', Q, v), H

    def gaze(self, ex, first, *at):
        """first, then (moment, where): his eyes jump."""
        hd = self.b.p[:, IX['head']] + [0, 0, 0.10]; g = np.broadcast_to(first, (self.N, 3)) + 0.0
        for a, q in at:
            j = ss(a, a + 0.07, self.t)[:, None]; g = g * (1 - j) + q * j
        return eyes(self.R[:, IX['head']], hd, g, ex), hd

    stays = False
    ride = None      # how high his hips are when he walks (gait.py)
    even = None      # makes a value the same at every step he repeats (gait.evened)

    def away(self, look, fl, fr, *at):
        """at: (side, 'body' or 'jeans', (from, to), room): then his hand stays clear of his clothes; to the end if he ends in what he does (`stays`)."""
        for s, what, win, room in at if look is not None else ():
            self.b.give(look, s, what, win, dict(L=fl, R=fr)[s], room, on=ss(0.10, 0.36, self.t) * (1 if self.stays else 1 - ss(self.T - 0.70, self.T - 0.44, self.t)))
        self.b.wrists()

    def outside(self, look, g, s, fingers, on, air=0.0006, over=False):
        """Hand s lies on the glass and not in it: it gives way by as much as its deepest finger is inside. on (F): while it holds the glass. over: it comes and goes over the ball, so it gives way upward."""
        if look is None:
            return
        i = 'LR'.index(s); v = look.hands(i, fingers); O = look.parts['hand' + s]['O']; w = IX['hand.' + s]; fr = np.nonzero(on > 0.01)[0]
        for _ in range(3):
            P = self.rig.skin(v[fr], O, self.rig.helpers(self.R[fr], self.b.p[fr])); deep, way = np.zeros(self.N), np.zeros((self.N, 3))
            for k, f in enumerate(fr):
                if over:
                    deep[f] = max(air - g.gap(f, P[k].astype(float)).min(), 0); way[f] = [0, 0, 1]; continue
                q = (P[k] - g.c[f]) @ g.M[f]; c = q * [1, 1, 0] + [0, 0, 1] * np.maximum(q - G.WALL, 0); r = np.linalg.norm(c, axis=1); j = r.argmin(); deep[f] = max(G.RIM + air - r[j], 0) if q[j, 2] > 0 else 0; way[f] = g.M[f] @ (c[j] / max(r[j], 1e-9))
            way = gaussian_filter1d(way, 3, axis=0); way /= np.maximum(np.linalg.norm(way, axis=1, keepdims=True), 1e-9); far = gaussian_filter1d(maximum_filter1d(deep, 7), 2.0) * on; self.b.arm(s, self.b.p[:, w] + way * far[:, None], self.R[:, w].copy(), (on > 0.01).astype(float), self.b.out(s)); print('  hand', s, 'was in the glass by up to %.1f px' % (deep.max() * G.SIZE))

    def done(self, fl, fr, ex, gaze, hd, slide, pocketL, pocketR, **more):
        self.b.wrists(); return dict(R=self.R, root=self.pel, joints=self.b.p, fingersL=fl, fingersR=fr, face=ex, gaze=gaze, slide=slide, fps=FPS, floor=self.fl, cam=self.CAM, cam_at=self.AT, cam_lens=self.lens, size=np.array([1440, 900]), pocketL=pocketL, pocketR=pocketR, onL=self.on['L'], onR=self.on['R'], head=hd, az=0 * self.t, **more)


def palm_open(b, cv, up=0.0):
    """His left, open toward the piece."""
    return b.hand('L', np.array([0.84, -0.50, 0.12]), np.array([-0.16, -0.36, 0.92]))


def present(rig, look):
    IN = (-0.352, -0.082, 52.0); a = Act(rig, 8.1, dict(L=[(0, 0, *FEET['L']), (1.56, 1.98, *IN), (3.96, 4.42, *FEET['L'])], R=[(0, 0, *FEET['R'])])); t, k, N = a.t, a.k, a.N; s = STAND; z = np.zeros(N)
    P0 = a.over(FEET['R'], 'R', WS, 0.026, 0.004); aL, aR = ankle(rig, IN, 'L'), ankle(rig, FEET['R'], 'R'); PM = aR * 0.40 + aL * 0.60 + [0.0, 0.028, 0]
    pel = k((0, P0), (1.36, P0), (1.56, P0 - 0.06 * (PM - P0)), (2.20, PM), (2.9, PM + [0.006, 0, 0]), (3.74, PM), (3.90, PM + 0.05 * (PM - P0)), (4.52, P0 + [-0.003, 0, 0]), (4.9, P0), (7.2, P0)); down = k((0, 0.0), (1.30, 0.0), (1.55, -0.004), (2.24, -0.026), (2.9, -0.028), (3.72, -0.027), (3.92, -0.030), (4.40, 0.0), (7.2, 0.0))
    pY = k((0, s['pel'][0]), (0.62, s['pel'][0]), (1.30, WS + 10), (2.16, 44), (3.76, 45), (4.50, WS - 3), (6.6, WS - 3), (7.5, s['pel'][0])); pU = k((0, s['pel'][1]), (0.9, 0.4), (1.5, 0.0), (2.30, -13), (3.72, -13.4), (4.40, 1.0), (7.2, s['pel'][1])); pT = k((0, 5.0), (1.40, 5.0), (1.66, 6.4), (2.02, -1.6), (2.3, -2.6), (3.74, -2.4), (4.0, -3.4), (4.36, 5.0), (4.6, 5.6), (7.2, 5.0))
    cY = k((0, s['chest'][0]), (0.60, s['chest'][0]), (1.26, WS + 18), (2.2, 56), (3.74, 57), (4.50, WS), (5.1, WS + 5), (6.45, WS + 6), (7.4, s['chest'][0])); cU = k((0, 1.6), (0.72, 1.4), (1.16, 2.4), (1.50, 1.4), (2.32, -24), (2.9, -26), (3.70, -25), (4.36, 3.4), (4.74, 2.2), (6.6, 2.4), (7.4, 1.6)); cT = k((0, -4.6), (1.2, -3.0), (2.3, 2.0), (3.7, 1.6), (4.50, -5.4), (6.6, -5.0), (7.4, -4.6))
    hY = k((0, US - 3), (0.34, US - 3), (0.98, 54), (1.5, 58), (2.3, 66), (2.86, 56), (3.12, 56), (3.56, 70), (3.76, 70), (4.54, US - 8), (5.20, US - 6), (6.36, US - 6), (6.80, 32), (7.10, 32), (7.62, US - 3)); hU = k((0, -1.0), (0.36, -1.6), (0.98, -14), (1.40, -12), (2.3, -25), (2.9, -30), (3.3, -22), (3.74, -22), (4.40, 1.8), (4.96, -0.6), (5.30, 1.6), (5.56, -2.2), (5.90, 0.8), (6.36, 0.4), (6.80, -7), (7.12, -7), (7.62, -1.0))
    hT = k((0, 4.2), (0.98, 1.0), (1.5, 0.0), (2.3, 3.0), (2.86, -4.0), (3.12, -4.0), (3.56, 5.0), (3.74, 5.0), (4.40, 6.4), (6.36, 5.4), (6.86, 1.0), (7.62, 4.2)); a.body(pel, down, pY, pU, pT, cY, cU, cT, hY, hU, hT); b = a.b; hv, cv, pv = (lambda d, w=w: b.way(w, d) for w in ('head', 'chest', 'pelvis'))
    hang = a.arms(dict(L=1.6 * (a.br - 0.5) + k((0, 0.0), (0.6, 0.0), (1.14, 6.5), (1.6, 1.0), (2.3, 3.5), (3.7, 3.5), (4.4, 1.0), (4.9, 2.4), (6.3, 2.0), (7.2, 0.0)), R=1.6 * (a.br - 0.5) + 1.0))
    # his left: up to the glasses, down on his thigh, open toward the piece, and down
    slide = k((0, 0.0), (0.05, 0.0), (0.62, 0.0048), (1.14, 0.0052), (1.20, 0.0054), (1.44, 0.0)); fl = a.fing((0, 'rest'), (0.62, 'rest'), (1.08, 'push'), (1.46, 'push'), (1.86, 'rest'), (2.22, 'lay'), (3.86, 'lay'), (4.22, 'rest'), (4.72, 'open'), (6.44, 'open'), (7.04, 'rest')); fr = a.fing((0, 'inpocket'), (1, 'inpocket'))
    m = np.array([-1.0, 1, 1]); H1 = b.hand('L', hv(np.array([0.26, -0.22, 0.94]) * m), hv(np.array([0.80, 0.56, -0.10]) * m)); w1 = b.wrist('L', b.on('head', np.array(RIM) * m) - hv([0, 0, 1.0]) * slide[:, None], H1, 'push')
    thigh = lambda d: b.way('thigh.L', d); H2 = b.hand('L', thigh([-0.30, -0.42, -0.86]), thigh([-0.22, 0.95, -0.22])); w2 = b.wrist('L', b.p[:, IX['thigh.L']] + thigh([0.022, -0.074, -0.120]), H2, 'lay', 'knuckles')
    H3 = palm_open(b, cv); w3 = b.p[:, IX['uparm.L']] + turn(k((0, 0.0), (1, 0.0)) + WS)[:] @ np.array([0.135, -0.165, -0.105]) + np.array([0, 0, 1.0]) * k((0, 0.0), (5.0, 0.0), (5.26, 0.010), (5.56, -0.004), (6.0, 0.002), (6.4, 0.0))[:, None]; hL, HL = hang['L']
    q, h = b.path([(0, hL, HL, b.zero), ((0.60, 1.14), w1, H1, cv([0.045, -0.050, -0.010])), (1.42, w1, H1, b.zero), ((1.46, 2.18), w2, H2, cv([0.055, -0.055, 0.0])), (3.78, w2, H2, b.zero), ((3.90, 4.88), w3, H3, cv([-0.012, -0.040, -0.030])), (6.40, w3, H3, b.zero), ((6.46, 7.26), hL, HL, cv([0.035, -0.030, 0.0]))])
    push, on_, open_ = ss(1.02, 1.18, t) * (1 - ss(1.40, 1.52, t)), ss(2.02, 2.24, t) * (1 - ss(3.78, 3.98, t)), ss(4.6, 5.0, t) * (1 - ss(6.4, 6.7, t)); use = ss(0.58, 0.78, t) * (1 - ss(7.14, 7.34, t)); e1, e2 = ss(1.5, 2.1, t)[:, None], ss(3.95, 4.6, t)[:, None]
    b.arm('L', q, h, use, (unit(cv([0.50, -0.05, -0.88])) * (1 - e1) + unit(cv([0.88, 0.46, 0.05])) * e1) * (1 - e2) + unit(cv([0.52, 0.45, -0.72])) * e2)
    (wp, HP), _ = b.pocket('R'); b.arm('R', wp, HP, np.ones(N), unit(cv([-0.72, 0.25, -0.55])))
    early = (t < 1.8)[:, None]; tL = np.where(early, b.tips('L', fl, 0), b.tips('L', fl, 'knuckles')); Wr.relax(rig, a.R, a.pel, 'L', tL, np.clip(push + on_ + 0.6 * open_, 0, 1), HANG * (1 - ss(0.5, 0.9, t) + ss(6.9, 7.4, t)), fps=FPS); Wr.relax(rig, a.R, a.pel, 'R', b.tips('R', fr, 'knuckles'), np.ones(N), z, fps=FPS); b.see()
    # face: he likes what he finds
    look_ = dict(E['focus'], squintL=0.45, squintR=0.45, knit=0.35, press=0.25, smileL=0.10, smileR=0.10, lid=0.0); found = dict(E['notice'], smileL=0.55, smileR=0.45, browOutL=0.7, browOutR=0.6)
    ex = acting(t, (0, CALM), (0.42, dict(E['small'], browInL=0.2, browInR=0.2)), (1.55, look_), (3.02, found, 1.1), (3.80, 'warm', 1.1), (4.46, 'grin', 1.2), (6.55, 'warm'), (7.4, CALM)); bl = blinks(t, ((0.40, 1.0), (2.30, 0.9), (3.84, 1.0), (6.42, 1.0))); ex[:, X.CI['blinkL']] = ex[:, X.CI['blinkR']] = bl
    f = lambda x, y, zz: np.array([x, y, a.fl + zz]); us = a.CAM + darts(t, 4, 0.6) * a.win[:, None]; gz, hd = a.gaze(ex, us, (0.26, f(0, -0.05, 0.40)), (2.22, f(-0.06, -0.05, 0.18)), (2.62, f(0.07, -0.04, 0.16)), (3.24, f(0.03, 0.0, 0.34)), (3.74, us), (6.40, f(0.0, -0.05, 0.26)), (7.16, us))
    return a.done(fl, fr, ex, gz, hd, slide, z, 0 * t + 1)


def lift(rig, look):
    """Off: 0 to SHOWN. He holds it: TAKE. And back."""
    A, F, WF = (-0.360, 0.005), (-0.470, 0.045), 6.0; D = np.array([-0.700, -0.136, 0.0])      # where he lifts from; where he stands with the glass at his side; where it stands
    L1, R1 = (-0.266, 0.184, 72.0), (-0.322, -0.168, 46.0); L2, R2 = place(F, WF, 0.096, -0.016, 20), place(F, WF, -0.080, 0.066, -26); RM = (-0.612, 0.0, 16.0)
    a = Act(rig, 15.0, dict(L=[(0, 0, *FEET['L']), (0.60, 1.04, *L1, 0.02), (2.98, 3.46, *L2), (10.16, 10.66, *L1, 0.02), (13.24, 13.68, *FEET['L'])], R=[(0, 0, *FEET['R']), (1.06, 1.50, *R1), (2.40, 2.92, *R2), (10.78, 11.30, *R1), (12.76, 13.16, *RM), (13.66, 13.98, *FEET['R'], 0.012)])); t, k, N = a.t, a.k, a.N; s = STAND; z = np.zeros(N)
    up = np.array([0, 0, 1.0])
    # ---- his weight
    ank = lambda q, s: ankle(rig, q, s); P0 = a.over(FEET['R'], 'R', WS, 0.026, 0.004); aL1, aR1, aL2, aR2 = ank(L1, 'L'), ank(R1, 'R'), ank(L2, 'L'), ank(R2, 'R'); PA = 0.52 * aL1 + 0.48 * aR1 + [-0.030, 0.0, 0]; on1 = aL1 + [-0.062, -0.040, 0]; on2 = aR2 + [0.040, -0.022, 0]; PD = 0.45 * aL2 + 0.55 * aR2 + [0.0, 0.006, 0]; PF = a.over(R2, 'R', WF, 0.018, -0.048); aRM = ank(RM, 'R')
    p1, p2 = a.over(FEET['R'], 'R', WS, 0.034, 0.0), a.over(R1, 'R', 50, 0.030, 0.010); f0 = a.over(FEET['L'], 'L', WS, -0.030, 0.004)
    pel = k((0, P0), (0.44, P0), (0.62, p1), (1.06, on1), (1.20, on1), (1.62, PA), (2.10, PA), (2.40, on1), (2.62, on1 + [-0.012, 0, 0]), (2.96, on2), (3.10, on2), (3.60, PD), (4.24, PD), (4.62, 0.5 * (PD + PF)), (5.10, PF), (8.90, PF), (9.44, PD), (9.90, PD), (10.18, on2), (10.34, on2), (10.72, on1), (10.96, on1), (11.50, PA), (12.54, PA), (12.78, 0.72 * aL1 + 0.28 * aR1 + [-0.050, -0.010, 0]), (13.18, 0.30 * aL1 + 0.70 * aRM), (13.34, a.over(RM, 'R', 36, 0.034, 0.004)), (13.64, 0.5 * ank(FEET['L'], 'L') + 0.5 * aRM), (13.80, ank(FEET['L'], 'L') + [-0.040, 0.02, 0]), (14.14, P0), (15.0, P0))
    down = k((0, 0.0), (0.5, 0.0), (0.66, -0.004), (1.2, -0.006), (1.60, -0.034), (1.96, -0.074), (2.10, -0.072), (2.66, -0.004), (3.0, -0.008), (3.50, -0.014), (4.22, -0.078), (4.46, -0.076), (5.02, 0.0), (9.0, 0.0), (9.42, -0.060), (9.72, -0.080), (9.88, -0.076), (10.48, -0.010), (11.4, -0.006), (12.46, -0.074), (12.66, -0.070), (13.04, -0.008), (13.5, -0.004), (13.9, 0.0), (15.0, 0.0))
    pY = k((0, s['pel'][0]), (0.40, s['pel'][0]), (1.10, 44), (1.60, 58), (2.20, 58), (2.96, 16), (3.50, -8), (4.20, -22), (4.90, WF + 1), (8.80, WF + 1), (9.46, -20), (9.9, -20), (10.5, 12), (11.14, 50), (12.62, 58), (13.20, 46), (13.68, 20), (14.2, s['pel'][0]), (15.0, s['pel'][0]))
    pU = k((0, 0.8), (0.7, 0.4), (1.60, -15), (1.98, -22), (2.66, -2), (3.4, -3), (4.22, -21), (4.46, -20), (5.02, 1.0), (8.9, 1.0), (9.44, -18), (9.74, -22), (10.50, -3), (11.5, -3), (12.48, -22), (12.68, -20), (13.4, 0.0), (15.0, 0.8)); pT = k((0, 5.0), (0.56, 5.0), (0.80, 3.0), (1.06, -3.0), (1.60, 0.0), (2.30, -2.4), (2.60, -3.0), (2.96, 3.0), (3.60, 0.0), (4.40, 0.0), (5.05, 5.0), (8.9, 5.0), (9.44, 0.0), (10.14, 2.6), (10.36, 3.0), (10.76, -3.0), (11.4, 0.0), (12.6, 0.0), (12.80, -2.2), (13.20, 1.0), (13.40, 3.4), (13.72, -1.0), (14.16, 5.0), (15.0, 5.0))
    cY = k((0, s['chest'][0]), (0.42, s['chest'][0]), (1.12, 52), (1.60, 72), (2.16, 70), (2.80, 32), (3.36, -4), (3.80, -30), (4.24, -46), (4.44, -44), (5.02, WF + 14), (6.6, WF + 16), (8.70, WF + 15), (9.42, -44), (9.86, -42), (10.34, -14), (10.80, 26), (11.40, 56), (12.50, 71), (12.72, 69), (13.14, 56), (13.66, 20), (14.3, s['chest'][0]), (15.0, s['chest'][0]))
    cU = k((0, 1.6), (0.6, 1.2), (1.14, -5), (1.62, -31), (1.98, -37), (2.20, -29), (2.80, 5.0), (3.30, 4.0), (3.80, -10), (4.24, -33), (4.48, -31), (4.98, 1.0), (5.30, -0.6), (8.80, -1.0), (9.42, -30), (9.72, -35), (9.90, -31), (10.50, -4.0), (10.96, 5.0), (11.60, 3.0), (12.10, -16), (12.52, -37), (12.70, -34), (13.36, 2.6), (13.9, 1.6), (15.0, 1.6)); cT = k((0, -4.6), (0.9, -2.0), (1.6, 3.0), (2.0, 4.0), (2.8, -3.0), (3.4, -2.0), (4.24, 3.0), (5.05, -8.0), (8.8, -8.0), (9.44, 3.0), (10.3, -2.0), (11.2, -3.0), (12.0, 2.0), (12.6, 3.0), (13.4, -3.0), (14.0, -4.6), (15.0, -4.6))
    HF = 9.0      # the way to you from where he stands with the glass
    hY = k((0, US - 3), (0.20, US - 3), (0.76, 58), (1.60, 74), (2.10, 74), (2.80, 40), (3.36, 4), (4.22, -50), (4.44, -50), (4.86, 26), (5.12, 30), (5.52, HF - 5), (6.60, HF - 4), (7.10, 30), (7.90, 34), (8.30, 32), (8.42, 30), (8.92, -46), (9.80, -50), (10.3, -18), (10.76, 22), (11.40, 62), (12.50, 74), (13.04, 70), (13.58, US - 2), (14.1, US - 3), (15.0, US - 3))
    hU = k((0, -1.0), (0.22, -1.6), (0.76, -11), (1.60, -22), (1.98, -23), (2.60, -4), (2.90, -2), (3.4, -9), (4.22, -25), (4.44, -22), (4.90, -10), (5.12, -11), (5.54, 1.6), (5.90, -0.6), (6.14, -2.4), (6.44, 0.8), (6.62, 0.4), (7.10, -11), (7.9, -13), (8.44, -10), (8.92, -20), (9.76, -25), (10.4, -9), (11.0, -5), (11.62, -8), (12.2, -23), (12.60, -24), (12.98, -18), (13.56, 1.4), (14.0, -1.0), (15.0, -1.0))
    hT = k((0, 4.2), (0.76, 0.0), (1.6, 4.0), (2.8, -2.0), (4.22, 3.0), (4.90, 0.0), (5.52, 4.6), (6.6, 4.4), (7.1, 1.0), (7.9, 1.5), (8.4, 1.0), (8.92, 2.0), (9.8, 3.0), (11.0, 0.0), (12.5, 4.0), (12.98, 2.0), (13.56, 5.4), (14.1, 4.2), (15.0, 4.2)); a.body(pel, down, pY, pU, pT, cY, cU, cT, hY, hU, hT); b = a.b; cv, pv = (lambda d, w=w: b.way(w, d) for w in ('chest', 'pelvis'))
    # ---- the glass: straight up off its base; held close before him, and it goes round as he does; down at his side; and the same way back
    c0 = np.array(G.ON); xy = a.pel[:, :2] + np.einsum('fij,fj->fi', turn(gaussian_filter1d(cY, 4)), np.stack([k((0, 0.02), (2.2, 0.02), (3.3, 0.0), (15.0, 0.0)), -k((0, 0.345), (2.4, 0.345), (3.0, 0.352), (11.2, 0.352), (15.0, 0.345)), z], 1))[:, :2]; w = lambda t0, t1: S5(t0, t1, t)[:, None]; go, there = np.where(t < 7, S5(2.06, 2.92, t), 1 - S5(10.84, 12.06, t))[:, None], np.where(t < 7, S5(3.34, 4.18, t), 1 - S5(9.78, 10.66, t))[:, None]
    zz = k((0, c0[2]), (1.98, c0[2]), (2.18, c0[2] + 0.034), (2.74, 0.300), (3.30, 0.285), (3.86, 0.120), (4.26, 0.0), (9.70, 0.0), (9.90, 0.034), (10.24, 0.140), (10.80, 0.285), (11.62, 0.300), (12.22, c0[2] + 0.045), (12.54, c0[2]), (15.0, c0[2])); c = np.c_[(c0[:2] * (1 - go) + xy * go) * (1 - there) + D[:2] * there, zz]; mv = (t > 2.0) & (t < 4.24) | (t > 9.72) & (t < 12.52); c = np.where(mv[:, None], gaussian_filter1d(c, 1.6, axis=0), c)
    lean = k((0, [0, 0.0]), (1.98, [0, 0]), (2.46, [-6, 0]), (2.90, [-6, 4]), (3.40, [0, 7]), (3.90, [4, 4]), (4.26, [0, 0]), (9.70, [0, 0]), (10.16, [4, 4]), (10.80, [0, 7]), (11.50, [-6, 3]), (12.16, [-2, 0]), (12.52, [0, 0])) + G.upright(c, a.fl); g = G.Glass(c, lean, z, a.fl); ball = g.ball()
    hang = a.arms(dict(L=1.6 * (a.br - 0.5) + k((0, 0.0), (0.9, 0.0), (1.6, 5.0), (1.98, 1.0), (2.7, 8.0), (3.4, 7.0), (4.24, 4.0), (4.9, 0.0), (5.4, 2.0), (6.9, 1.0), (8.0, 0.0), (9.4, 4.0), (9.7, 1.0), (10.9, 8.0), (11.6, 8.0), (12.5, 2.0), (13.2, 0.0), (15.0, 0.0)), R=1.6 * (a.br - 0.5) + k((0, 1.0), (1.5, 2.0), (2.7, 3.0), (4.2, 1.0), (4.9, 3.0), (8.8, 3.0), (9.7, 1.0), (11.2, 3.0), (12.5, 1.0), (15.0, 1.0))))
    # ---- his left: on the ball; off it once it stands, open toward the piece, into its pocket; and again
    fl = a.fing((0, 'rest'), (0.95, 'rest'), (1.34, 'open'), (1.66, 'grip_ball'), (4.26, 'grip_ball'), (4.44, 'open'), (4.86, 'rest'), (5.44, 'open'), (6.70, 'open'), (7.24, 'slip'), (7.62, 'slip'), (7.96, 'inpocket'), (8.36, 'inpocket'), (8.62, 'slip'), (8.90, 'rest'), (9.14, 'open'), (9.46, 'grip_ball'), (12.58, 'grip_ball'), (12.76, 'open'), (13.20, 'rest'), (15.0, 'rest'))
    phi = np.radians(np.clip(gaussian_filter1d(cY, 4) - 84, -152, -10)); el = np.radians(k((0, 16), (1.98, 16), (2.76, 2), (3.4, 6), (4.26, 18), (9.7, 18), (10.4, 6), (11.6, 2), (12.5, 16), (15.0, 16)))
    fw = np.stack([np.cos(phi) * np.cos(el), np.sin(phi) * np.cos(el), -np.sin(el)], 1); pal = np.stack([-np.cos(phi) * np.sin(el), -np.sin(phi) * np.sin(el), -np.cos(el)], 1); HB = b.hand('L', fw, pal); wb, HB = a.near('L', ball, HB, GRIP, (t > 1.0) & (t < 4.9) | (t > 8.8) & (t < 13.2)); off = up * 0.085 - fw * 0.050; hL, HL = hang['L']; H3 = palm_open(b, cv); w3 = b.p[:, IX['uparm.L']] + np.array([0.150, -0.150, -0.125]) + up * k((0, 0.0), (5.55, 0.0), (5.80, 0.010), (6.12, -0.004), (6.5, 0.0), (15.0, 0.0))[:, None]
    (wp, HP), (wq, HQ) = b.pocket('L', CLEAR); Hv = b.hand('L', cv([-0.30, -0.80, -0.35]), cv([-0.80, 0.20, -0.45])); wv_ = b.p[:, IX['uparm.L']] + cv([-0.005, -0.190, -0.120])      # (by way of here: before him, palm in)
    q, h = b.path([(0, hL, HL, b.zero), ((0.80, 1.52), wb + off, HB, cv([0.020, -0.060, 0.020])), ((1.28, 1.74), wb, HB, b.zero), ((4.28, 4.70), wb + 0.8 * off, HB, b.zero), ((4.40, 5.14), wv_, Hv, cv([0.0, -0.050, 0.020])), ((4.74, 5.62), w3, H3, cv([0.0, -0.020, -0.010])), (6.66, w3, H3, b.zero), ((6.70, 7.62), wq, HQ, cv([0.050, -0.040, 0.0])), ((7.58, 8.06), wp, HP, b.zero), ((8.34, 8.72), wq, HQ, b.zero), ((8.50, 9.14), wv_, Hv, cv([0.035, -0.030, 0.0])), ((8.82, 9.50), wb + 0.8 * off, HB, cv([0.0, -0.020, 0.020])), ((9.26, 9.62), wb, HB, b.zero), ((12.60, 13.02), wb + 0.8 * off, HB, b.zero), ((12.70, 13.70), hL, HL, cv([0.030, -0.045, 0.0]))])
    grip = ss(1.50, 1.70, t) * (1 - ss(4.28, 4.44, t)) + ss(9.40, 9.58, t) * (1 - ss(12.60, 12.76, t)); pock = ss(7.7, 7.98, t) * (1 - ss(8.40, 8.60, t)); opn = ss(5.1, 5.5, t) * (1 - ss(6.66, 6.90, t)); use = ss(0.84, 1.06, t) * (1 - ss(13.5, 13.7, t)); w_ = np.clip(grip + 0.0, 0, 1); w_ = gaussian_filter1d(w_, 5)[:, None]; pk = gaussian_filter1d(np.clip(ss(6.9, 7.6, t) * (1 - ss(8.5, 9.0, t)), 0, 1), 3)[:, None]
    b.arm('L', q, h, use, unit(cv([0.78, 0.34, -0.42])) * w_ + unit(cv([0.72, 0.25, -0.55])) * pk * (1 - w_) + unit(cv([0.55, 0.45, -0.72])) * (1 - pk) * (1 - w_))
    # ---- his right: out of its pocket, on the glass's side, up onto the ball when it stands; and again
    fr = a.fing((0, 'inpocket'), (0.24, 'inpocket'), (0.50, 'slip'), (0.80, 'rest'), (1.34, 'on_dome'), (4.56, 'on_dome'), (4.84, 'open'), (5.14, 'open'), (5.34, 'cap'), (8.66, 'cap'), (8.84, 'open'), (9.16, 'open'), (9.46, 'on_dome'), (12.70, 'on_dome'), (13.0, 'rest'), (13.80, 'rest'), (14.08, 'slip'), (14.38, 'inpocket'), (15.0, 'inpocket'))
    az = np.clip(gaussian_filter1d(cY, 4) - 40, -86, 28); hh = k((0, 0.375), (1.98, 0.375), (2.76, 0.270), (3.4, 0.280), (4.26, 0.385), (9.7, 0.385), (10.36, 0.290), (11.6, 0.270), (12.5, 0.375), (15.0, 0.375)); at, out = g.side(az, hh, 0.004); ar = np.radians(az); tan = np.stack([np.sin(ar), -np.cos(ar), 0 * ar], 1); upw = np.cross(out, tan); upw *= np.sign(upw[:, 2:3]); e_ = np.radians(k((0, 24), (1.98, 24), (2.76, 20), (3.36, 10), (4.26, -10), (9.7, -10), (10.96, 10), (11.6, 20), (15.0, 24)))[:, None]
    to = unit(at - b.p[:, IX['uparm.R']]); to = unit(to - out * (to * out).sum(1, keepdims=True)); HS = b.hand('R', unit(gaussian_filter1d(0.62 * to + 0.38 * (tan * np.cos(e_) + upw * np.sin(e_)), 3, axis=0)), -out); mid = g.c + g.way([0, 0, G.WALL]); ws, HS = a.near('R', mid, HS, DOME, (t > 0.8) & (t < 5.0) | (t > 8.9) & (t < 13.2)); away = out * 0.075; round_ = out * 0.070 + up * 0.045
    HC = b.hand('R', np.array([-0.30, -0.80, -0.52]), np.array([0.08, -0.52, -0.85])); wc, HC = a.near('R', ball, HC, CAP, (t > 4.5) & (t < 9.4)); (wp, HP), (wq, HQ) = b.pocket('R', CLEAR); hR, HR = hang['R']; Hr = b.hand('R', cv([0.10, -0.62, -0.78]), cv([0.90, 0.10, 0.10])); wr_ = b.p[:, IX['uparm.R']] + cv([-0.074, -0.130, -0.215])      # (by way of here: beside him, palm in)
    q, h = b.path([(0, wp, HP, b.zero), ((0.18, 0.58), wq, HQ, b.zero), ((0.40, 1.04), wr_, Hr, cv([-0.040, -0.030, 0.0])), ((0.76, 1.48), ws + away, HS, cv([-0.030, -0.045, 0.010])), ((1.24, 1.68), ws, HS, b.zero), ((4.36, 4.90), ws + 0.7 * away, HS, b.zero), ((4.52, 5.22), wc + up * 0.040, HC, round_), ((4.94, 5.28), wc + up * 0.0045, HC, b.zero), ((8.76, 9.14), wc + up * 0.042, HC, b.zero), ((8.78, 9.50), ws + 1.3 * away, HS, round_), ((9.12, 9.70), ws, HS, b.zero), ((12.56, 13.00), ws + away, HS, b.zero), ((12.68, 13.54), wr_, Hr, cv([0.0, -0.030, 0.0])), ((13.36, 14.08), wq, HQ, cv([-0.040, -0.020, 0.0])), ((14.04, 14.46), wp, HP, b.zero)])
    side = ss(1.30, 1.52, t) * (1 - ss(4.40, 4.94, t)) + ss(9.18, 9.58, t) * (1 - ss(12.58, 13.16, t)); cap = ss(5.06, 5.22, t) * (1 - ss(8.96, 9.10, t)); pr = 1 - ss(0.20, 0.50, t) + ss(14.08, 14.38, t); w1 = gaussian_filter1d(np.clip(side, 0, 1), 5)[:, None]; w2 = gaussian_filter1d(np.clip(cap, 0, 1), 5)[:, None]
    b.arm('R', q, h, np.ones(N), unit(cv([-0.72, 0.25, -0.60])) * w1 + unit(cv([-0.86, 0.30, -0.30])) * w2 + unit(cv([-0.72, 0.25, -0.55])) * np.clip(1 - w1 - w2, 0, 1))
    # ---- wrists
    isb = ((t > 1.2) & (t < 4.6) | (t > 9.1) & (t < 13.1))[:, None]; tL = np.where(isb, b.tips('L', fl, GRIP), b.tips('L', fl, 'knuckles')); iss = ((t > 1.0) & (t < 4.98) | (t > 9.15) & (t < 13.4))[:, None]; isc = ((t >= 4.98) & (t <= 9.15))[:, None]; tR = np.where(iss, b.tips('R', fr, DOME), np.where(isc, b.tips('R', fr, CAP), b.tips('R', fr, 'knuckles')))
    Wr.relax(rig, a.R, a.pel, 'L', tL, np.clip(grip + pock + 0.6 * opn, 0, 1), HANG * (1 - ss(0.8, 1.1, t) + ss(13.3, 13.8, t)), fps=FPS); Wr.relax(rig, a.R, a.pel, 'R', tR, np.clip(side + cap + pr, 0, 1), z, fps=FPS); b.see()
    a.away(look, fl, fr, ('R', 'body', (0.48, 1.30), 0.004), ('R', 'jeans', (0.50, 1.30), 0.004), ('L', 'body', (6.9, 7.72), 0.004), ('L', 'body', (8.56, 9.10), 0.004), ('R', 'jeans', (12.9, 13.9), 0.004), ('R', 'body', (12.9, 14.18), 0.004)); a.outside(look, g, 'R', fr, np.clip(side, 0, 1)); near_ = lambda *w: np.clip(sum(ss(x - 0.12, x, t) * (1 - ss(y, y + 0.12, t)) for x, y in w), 0, 1); a.outside(look, g, 'L', fl, near_((4.29, 4.50), (12.61, 12.90)), -0.0045, True); p = b.p
    for s_, goal, tp, wins in (('L', ball, GRIP, ((1.74, 4.26), (9.62, 12.60))), ('R', mid, DOME, ((1.68, 4.48), (9.62, 12.58))), ('R', ball, CAP, ((5.26, 8.90),))):
        d = np.linalg.norm(p[:, IX['hand.' + s_]] + np.einsum('fij,fj->fi', a.R[:, IX['hand.' + s_]], b.tips(s_, dict(L=fl, R=fr)[s_], tp)) - goal, axis=1) * G.SIZE
        for x0, x1 in wins:
            m = (t > x0) & (t < x1); '--more' in sys.argv and print('   ', [(round(u, 2), round(v)) for u, v in zip(t[m][::6], d[m][::6])]); print('  hand', s_, 'on the glass %.2f-%.2f s: off by up to %.2f px at %.2f s' % (x0, x1, d[m].max(), t[m][d[m].argmax()]))
    # ---- face
    work = dict(E['focus'], knit=0.35, squintL=0.35, squintR=0.35, press=0.45, lid=0.0); hold_ = dict(E['focus'], press=0.75, browInL=-0.35, browInR=-0.35, knit=0.6, puff=0.12, lid=0.0); ease_ = dict(E['small'], browOutL=0.35, browOutR=0.30, press=0.2)
    ex = acting(t, (0, CALM), (0.30, dict(E['small'], browInL=0.15, browInR=0.15)), (1.55, work), (1.98, hold_), (2.85, ease_), (3.9, work), (4.34, 'small'), (5.0, 'warm'), (5.50, 'grin', 1.2), (6.9, dict(E['small'], smileL=0.5, smileR=0.4)), (8.60, dict(E['small'], press=0.2)), (9.72, hold_), (10.7, ease_), (12.2, work), (12.80, 'small'), (13.44, 'warm', 1.1), (14.3, CALM)); bl = blinks(t, ((0.26, 1.0), (2.96, 0.9), (4.62, 1.0), (6.96, 1.0), (8.48, 1.0), (10.72, 0.9), (13.16, 1.0))); ex[:, X.CI['blinkL']] = ex[:, X.CI['blinkR']] = bl
    f = lambda x, y, zz: np.array([x, y, a.fl + zz]); us = a.CAM + darts(t, 4, 0.6) * a.win[:, None]; rim = g.c + g.way([0.10, -0.10, 0.0]); foot = np.array([*D[:2], a.fl]) + [0.08, 0.0, 0.02]
    gz, hd = a.gaze(ex, us, (0.12, ball), (1.80, rim), (2.46, ball - up * 0.10), (2.98, foot + up * 0.30), (3.62, foot), (4.66, f(0.0, -0.04, 0.24)), (5.24, us), (6.88, f(0.02, -0.04, 0.22)), (7.70, f(-0.06, -0.06, 0.18)), (8.44, ball), (9.62, foot), (10.16, f(-0.10, -0.10, 0.22)), (11.3, f(0, 0, 0.10)), (12.1, rim), (12.96, f(0.0, -0.05, 0.40)), (13.20, us))
    return a.done(fl, fr, ex, gz, hd, 0 * t, pock_(t, ((7.62, 7.80, 8.40, 8.56),)), pr, glass_c=c, glass_lean=lean, marks=np.array([1.98, 4.26, 5.90, 8.30, 9.70, 12.52]), glass=g.page(a.fl))


def pock_(t, w):
    return sum(ss(a, b, t) * (1 - ss(c, d, t)) for a, b, c, d in w)


def next_(rig, look):
    """At the page's end he stands before the arrow, his hand on his beard, reading what's next. You're here: he steps out of the way, and shows you on."""
    N0, W0, N1, W1 = (-0.400, 0.0), -24.0, (0.0, 0.0), -10.0; L0, R0, L1, R1 = place(N0, W0, 0.058, 0.0, 14), place(N0, W0, -0.092, -0.045, -26), place(N1, W1, 0.058, 0.0, 16), place(N1, W1, -0.108, -0.050, -28)
    La, Ra = (-0.128, -0.006, 8.0), (-0.292, -0.022, -20.0)
    a = Act(rig, 6.4, dict(L=[(0, 0, *L0), (0.80, 1.14, *La), (1.42, 1.76, *L1)], R=[(0, 0, *R0), (1.12, 1.44, *Ra), (1.74, 2.06, *R1)]), G.arrow_camera, G.ARROW_LENS); t, k, N = a.t, a.k, a.N; z = np.zeros(N); up = np.array([0, 0, 1.0])
    PL, PR, P1 = a.over(L0, 'L', W0, -0.024, 0.002), a.over(R0, 'R', W0, 0.030, 0.010), a.over(L1, 'L', W1, -0.024, 0.002); aL1 = ankle(rig, L1, 'L')
    aLa, aRa = ankle(rig, La, 'L'), ankle(rig, Ra, 'R')
    pel = k((0, PL), (0.44, PL), (0.78, PR + [0.034, 0, 0]), (1.12, 0.62 * aLa + 0.38 * ankle(rig, R0, 'R')), (1.26, aLa + [-0.030, 0, 0]), (1.44, 0.5 * aLa + 0.5 * aRa + [0.03, 0, 0]), (1.74, 0.62 * aL1 + 0.38 * aRa), (1.92, aL1 + [-0.034, 0, 0]), (2.24, P1 + [0.005, 0, 0]), (2.7, P1), (6.4, P1)); down = k((0, 0.0), (0.42, 0.0), (0.68, -0.008), (1.0, -0.006), (1.30, -0.002), (1.60, -0.006), (1.94, -0.004), (2.3, 0.0), (2.62, -0.005), (3.2, 0.0), (6.4, 0.0))
    pY = k((0, W0 + 4), (0.52, W0 + 4), (0.96, -6), (1.36, 8), (1.80, 4), (2.34, W1 + 4), (6.4, W1 + 4)); pU = k((0, -1.0), (0.8, -1.5), (1.3, 0.0), (2.4, -2.0), (4.2, -2.0), (5.2, -0.5), (6.4, -0.5)); pT = k((0, -5.0), (0.46, -5.0), (0.78, 2.6), (1.24, -2.0), (1.46, 1.0), (1.90, -4.0), (2.3, -5.2), (6.4, -5.0))
    cY = k((0, W0 - 4), (0.40, W0 - 4), (0.92, -4), (1.36, 10), (1.78, 2), (2.40, W1 - 11), (4.3, W1 - 10), (5.2, W1 - 2), (6.4, W1 - 2)); cU = k((0, -3.0), (0.36, -3.0), (0.60, 2.0), (1.1, 0.0), (1.5, 1.0), (2.10, 1.6), (2.56, -5.6), (3.10, -3.0), (4.3, -2.6), (5.1, 1.0), (6.4, 1.0)); cT = k((0, 4.6), (0.5, 4.2), (0.9, -2.0), (1.36, -1.0), (1.9, 3.0), (2.4, 6.2), (4.3, 5.8), (5.2, 4.6), (6.4, 4.6))
    hY = k((0, -38), (0.16, -38), (0.54, 1), (0.84, 2), (1.12, 20), (1.40, 18), (1.86, -26), (2.30, -30), (2.56, -30), (2.98, -3), (4.2, -4), (5.0, 0), (6.4, 0)); hU = k((0, -7.0), (0.18, -7.6), (0.54, 2.0), (0.84, 0.0), (1.16, -5.0), (1.44, -4.0), (1.88, -1.0), (2.54, -4.6), (2.98, 1.0), (3.22, 2.0), (3.46, -4.6), (3.76, 0.6), (4.3, 0.0), (5.1, 0.0), (6.4, 0.0)); hT = k((0, -5.0), (0.54, 3.0), (1.2, 0.0), (1.9, 3.0), (2.98, 6.0), (4.3, 5.4), (5.1, -3.6), (6.4, -3.6))
    a.body(pel, down, pY, pU, pT, cY, cU, cT, hY, hU, hT); b = a.b; hv, cv = (lambda d, w=w: b.way(w, d) for w in ('head', 'chest')); hang = a.arms(dict(L=1.6 * (a.br - 0.5) + 1.0, R=1.6 * (a.br - 0.5) + k((0, 2.0), (0.6, 1.0), (1.2, 0.0), (2.4, 2.6), (4.2, 2.2), (5.1, 0.0), (6.4, 0.0))))
    fl = a.fing((0, 'inpocket'), (1, 'inpocket')); fr = a.fing((0, 'chin'), (0.60, 'chin'), (1.02, 'rest'), (1.92, 'rest'), (2.42, 'open'), (4.24, 'open'), (4.84, 'rest'), (6.4, 'rest'))
    H1 = b.hand('R', hv(CHIN_R['fingers']), hv(CHIN_R['palm'])); w1 = b.wrist('R', b.on('head', CHIN_R['at']), H1, 'chin'); H3 = b.hand('R', np.array([-0.88, -0.46, 0.06]), np.array([0.16, -0.40, 0.90])); w3 = b.p[:, IX['uparm.R']] + np.array([-0.170, -0.118, -0.150]) + up * k((0, 0.0), (2.62, 0.0), (2.88, 0.010), (3.20, -0.004), (3.6, 0.0), (6.4, 0.0))[:, None]; hR, HR = hang['R']
    q, h = b.path([(0, w1, H1, b.zero), (0.56, w1, H1, b.zero), ((0.58, 1.30), hR, HR, cv([-0.030, -0.045, 0.0])), ((1.84, 2.64), w3, H3, cv([0.010, -0.050, -0.020])), (4.20, w3, H3, b.zero), ((4.24, 5.10), hR, HR, cv([-0.020, -0.035, 0.0]))]); chin, opn = 1 - ss(0.54, 0.78, t), ss(2.2, 2.6, t) * (1 - ss(4.2, 4.5, t)); use = 1 - ss(1.12, 1.34, t) * (1 - ss(1.80, 2.0, t)) - ss(4.96, 5.16, t); e = opn[:, None]; e = gaussian_filter1d(e, 5, axis=0)
    c0 = gaussian_filter1d(chin, 5)[:, None]; b.arm('R', q, h, use, unit(cv(CHIN_R['elbow'])) * c0 + unit(cv([-0.50, 0.46, -0.74])) * e + unit(cv([-0.60, 0.40, -0.70])) * np.clip(1 - c0 - e, 0, 1)); (wp, HP), _ = b.pocket('L'); b.arm('L', wp, HP, np.ones(N), unit(cv([0.72, 0.25, -0.55])))
    tR = np.where((t < 0.9)[:, None], b.tips('R', fr, 0), b.tips('R', fr, 'knuckles')); Wr.relax(rig, a.R, a.pel, 'R', tR, np.clip(chin + 0.6 * opn, 0, 1), HANG * (ss(0.9, 1.3, t) * (1 - ss(1.9, 2.3, t)) + ss(4.6, 5.1, t)), fps=FPS); Wr.relax(rig, a.R, a.pel, 'L', b.tips('L', fl, 'knuckles'), np.ones(N), z, fps=FPS); b.see()
    read = dict(E['think'], lid=0.0, browOutR=0.7, knit=0.25); ex = acting(t, (0, read), (0.14, dict(E['notice'], smileL=0.3, smileR=0.3)), (0.84, dict(E['small'], smileL=0.6, smileR=0.5, browOutL=0.3, browOutR=0.3)), (2.0, 'warm'), (2.96, 'grin', 1.2), (4.5, 'warm'), (5.3, CALM)); bl = blinks(t, ((0.30, 1.0), (1.72, 1.0), (2.80, 0.9), (4.46, 1.0))); ex[:, X.CI['blinkL']] = ex[:, X.CI['blinkR']] = bl
    f = lambda x, y, zz: np.array([x, y, a.fl + zz]); us = a.CAM + darts(t, 5, 0.6) * a.win[:, None]; gz, hd = a.gaze(ex, f(-1.10, -0.10, 0.70), (0.08, us), (0.98, f(0.30, -0.8, 0.30)), (1.70, f(*G.ARROW)), (2.84, us))
    return a.done(fl, fr, ex, gz, hd, 0 * t, 0 * t + 1, z, marks=np.array([0.08, 0.92, 2.6, 4.3]))


ROUND = (12, 0.46, 118), (54, 0.56, 124), (100, 0.40, 76), (146, 0.56, 26)      # his steps behind the empty jar: how far round, how far out, the way that foot points


def lost(rig, look):
    """The page that isn't there: an empty jar. He taps on it, and waits; goes round it and looks in from the other side; looks at you: nothing. Back, and his
    hand out to the closest match."""
    IN = (-0.352, -0.082, 52.0); Q, WQ = (0.470, 0.030), -40.0; LQ, RQ = place(Q, WQ, 0.092, -0.046, 16), place(Q, WQ, -0.084, 0.016, -18); ring = lambda th, r, w: (-r * np.cos(np.radians(th)), r * np.sin(np.radians(th)), w); T0, T1 = 3.00, 9.30      # when he goes, and comes back
    # six steps round it: one to turn, three long ones, two that stop him; when each foot lands, from then on
    LAND = np.array([0.36, 0.92, 1.46, 2.00, 2.56, 3.145]); n = len(LAND); beat = 0.54; off = [-0.16] + [LAND[i - 1] + 0.12 * (LAND[i] - LAND[i - 1]) for i in range(1, n)]; flip = lambda q: (-q[0], q[1], -q[2], *(-v for v in q[3:]))
    way = [ring(*q[:3]) + tuple(q[3:]) for q in ROUND]
    seq = list(zip('RLRL', way)) + [('R', RQ), ('L', LQ)]; back = list(zip('LRLR', map(flip, way))) + [('L', FEET['L']), ('R', FEET['R'])]
    P = dict(L=[(0, 0, *FEET['L']), (0.92, 1.36, *IN)], R=[(0, 0, *FEET['R'])]); mids = {}
    for t0, S_ in ((T0, seq), (T1, back)):
        mids[t0] = [(t0 - 0.30, 0.5 * (np.array(P['L'][-1][2:5]) + P['R'][-1][2:5]))]
        for i, (s, q) in enumerate(S_):
            P[s].append((t0 + off[i], t0 + LAND[i], *q)); mids[t0].append((t0 + LAND[i], 0.5 * (np.array(P['L'][-1][2:5]) + P['R'][-1][2:5])))
    END1, END2 = T0 + LAND[-1], T1 + LAND[-1]; a = Act(rig, END2 + 3.75, P); a.most = 22.0; t, k, N = a.t, a.k, a.N; s = STAND; z = np.zeros(N); up = np.array([0, 0, 1.0]); a.feet = gait.strides(rig, P, t, beat); a.on = {x: a.feet[x][3] for x in 'LR'}
    # ---- his weight: between his feet at every landing, and a little over the one he stands on in between; where he stands, as he stands
    xy, yw = np.zeros((N, 3)), np.zeros(N)
    for t0, m in mids.items():
        c = PchipInterpolator([x for x, _ in m], np.array([v for _, v in m])); j = t >= t0 - 0.6 if t0 > T0 else t < T1 - 0.6; v = c(np.clip(t[j], m[0][0], m[-1][0])); xy[j, :2] = v[:, :2]; yw[j] = v[:, 2]
    yw[t < T0 - 0.30] = 0.5 * (FEET['L'][2] + FEET['R'][2]) + (yw[t < T0 - 0.30] - 0.5 * (FEET['L'][2] + FEET['R'][2])) * ss(0.92, 1.36, t[t < T0 - 0.30]); xy, yw = gaussian_filter1d(xy, 2.6, axis=0, mode='nearest'), gaussian_filter1d(yw, 4.0, mode='nearest'); y0, y1 = yw[0], yw[-1]
    go = ss(T0 - 0.25, T0 + 0.45, t) * (1 - ss(END1 - 0.55, END1 + 0.05, t)) + ss(T1 - 0.25, T1 + 0.45, t) * (1 - ss(END2 - 0.55, END2 + 0.05, t))      # (walking)
    phase = np.pi * np.interp(t, np.r_[T0 - 0.26, T0 + LAND, T1 - 0.26, T1 + LAND], np.r_[-0.5, np.arange(n) + 0.5, 0.5, np.arange(n) + 1.5]); st = np.cos(phase) * go; c = gait.carriage(phase + 0.5 * np.pi, 0.9 * go)      # (st +1: his right foot is on its way)
    c_, s_ = np.cos(np.radians(yw)), np.sin(np.radians(yw)); xy += np.stack([-c_, -s_, z], 1) * (-0.016 * st)[:, None] - np.stack([s_, -c_, z], 1) * (0.046 * go)[:, None]
    xy[:, :2] += xy[:, :2] / np.linalg.norm(xy[:, :2], axis=1)[:, None] * (0.030 * np.exp(-((t - 11.12) / 0.24) ** 2) + 0.012 * np.exp(-((t - 4.82) / 0.24) ** 2))[:, None]      # (his swinging hand clear of the glass, behind it)
    a.ride = lambda R, p_: tall(rig, R, p_, a.feet, a.on, 0.9955, FPS) * (1 - go) + gait.ride(rig, R, p_, a.feet, P, t, beat) * go
    P0 = a.over(FEET['R'], 'R', WS, 0.026, 0.004); PM = 0.40 * ankle(rig, FEET['R'], 'R') + 0.60 * ankle(rig, IN, 'L') + [0.0, 0.028, 0]; PQ = a.over(LQ, 'L', WQ, -0.026, 0.002); w = lambda *v: k(*v)[:, None]; A, M_, Z_ = w((0, 1.0), (0.74, 1.0), (1.50, 0.0), (END2 - 0.30, 0.0), (END2 + 0.25, 1.0)), w((0, 0.0), (0.92, 0.0), (1.56, 1.0), (2.72, 1.0), (T0 + 0.22, 0.0)), w((0, 0.0), (END1 - 0.25, 0.0), (END1 + 0.30, 1.0), (T1 - 0.34, 1.0), (T1 + 0.10, 0.0))
    pel = P0 * A + (1 - A) * (PM * M_ + (1 - M_) * (PQ * Z_ + (1 - Z_) * xy)); pel = gaussian_filter1d(pel, 2.0, axis=0, mode='nearest'); pel[0], pel[-1] = P0, P0
    down = k((0, 0.0), (0.86, 0.0), (1.10, -0.004), (1.62, -0.026), (2.70, -0.027), (T0 + 0.1, -0.006), (T0 + 0.5, 0.0), (END1 - 0.2, 0.0), (END1 + 0.45, -0.020), (7.05, -0.020), (7.60, 0.0), (T1, 0.0), (a.T, 0.0))
    pY = yw + k((0, s['pel'][0] - y0), (0.9, s['pel'][0] - y0), (1.6, 18), (2.7, 18), (T0 + 0.3, 0.0), (END1 - 0.2, 0.0), (END1 + 0.3, 2.0), (T1 - 0.2, 2.0), (T1 + 0.2, 0.0), (END2 - 0.2, 0.0), (END2 + 0.5, s['pel'][0] - y1), (a.T, s['pel'][0] - y1)) + c['pY']
    pU = k((0, 0.8), (0.9, 0.0), (1.64, -12), (2.68, -12.5), (T0 + 0.25, 0.0), (END1 - 0.2, 0.0), (END1 + 0.45, -10), (7.05, -10), (7.62, 0.6), (T1, 0.0), (T1 + 0.4, 0.2), (END2 - 0.3, 0.2), (END2 + 0.4, 0.8), (a.T, 0.8)); pT = k((0, 5.0), (0.86, 5.0), (1.06, 5.6), (1.5, -1.0), (2.7, -2.0), (T0 + 0.2, 0.0), (END1 - 0.1, 0.0), (END1 + 0.45, -4.4), (T1 - 0.3, -4.6), (T1 + 0.1, 0.0), (END2 - 0.2, 0.0), (END2 + 0.35, 5.0), (a.T, 5.0)) + c['pT']
    lead = np.interp(t + 0.13, t, yw); cY = lead + k((0, s['chest'][0] - lead[0]), (0.6, s['chest'][0] - lead[0]), (1.6, 32), (2.7, 32), (T0 + 0.35, 0.0), (END1 - 0.2, 0.0), (END1 + 0.3, -3), (7.05, -3), (7.70, 12), (8.9, 12), (T1 + 0.2, 0.0), (END2 - 0.2, 0.0), (END2 + 0.45, -4.0), (END2 + 0.95, s['chest'][0] - y1 - 9), (END2 + 2.35, s['chest'][0] - y1 - 8), (END2 + 3.15, s['chest'][0] - y1), (a.T, s['chest'][0] - y1)) + c['cY']
    cU = k((0, 1.6), (0.7, 1.4), (1.70, -24), (2.05, -25), (2.70, -24), (T0 + 0.32, 0.6), (END1 - 0.3, 0.6), (END1 + 0.5, -25), (7.00, -26), (7.62, 3.0), (8.8, 2.4), (T1 + 0.3, 1.4), (END2 - 0.2, 1.4), (END2 + 0.5, 2.4), (END2 + 1.1, 1.0), (END2 + 3.0, 1.6), (a.T, 1.6)); cT = k((0, -4.6), (0.9, -3.0), (1.7, 2.0), (2.3, -1.6), (2.7, -1.6), (T0 + 0.3, 0.0), (END1 - 0.1, 0.0), (END1 + 0.5, 4.0), (7.0, 4.0), (7.7, 5.4), (8.9, 5.0), (T1 + 0.2, 0.0), (END2 - 0.1, 0.0), (END2 + 0.4, -4.6), (END2 + 0.95, -2.0), (END2 + 2.4, -2.4), (END2 + 3.1, -4.6), (a.T, -4.6)) + c['cT']
    # his head: on the jar all the way round, as far as a neck goes; on you; on the closest match
    b0 = gaussian_filter1d(cY, 3); jar = np.degrees(np.unwrap(np.arctan2(-pel[:, 0], pel[:, 1]))); jar = b0 + 62 * np.tanh(((jar - b0 + 180) % 360 - 180) / 62)
    J = k((0, 0.0), (0.30, 0.0), (0.92, 1.0), (7.16, 1.0), (7.58, 0.0), (8.70, 0.0), (9.10, 1.0), (T1 + 1.5, 1.0), (END2 - 0.6, 0.0), (a.T, 0.0)); H0 = k((0, US - 3), (7.0, -10), (T1 + 1.0, -6), (END2 - 0.5, US - 2), (END2 + 0.16, US - 2), (END2 + 0.62, -36), (END2 + 1.16, -38), (END2 + 1.60, US - 6), (END2 + 2.7, US - 5), (END2 + 3.3, US - 3), (a.T, US - 3)); hY = J * jar + (1 - J) * H0
    hU = k((0, -1.0), (0.32, -1.8), (0.94, -13), (1.70, -25), (2.12, -25), (2.44, -21), (2.76, -22), (T0 + 0.35, -13), (END1 - 0.4, -13), (END1 + 0.5, -26), (6.45, -29), (7.12, -27), (7.60, 1.0), (7.86, -2.6), (8.12, 0.6), (8.72, 0.0), (9.10, -9), (T1 + 1.4, -9), (END2 - 0.6, -2.0), (END2 + 0.6, -3.0), (END2 + 1.6, 1.4), (END2 + 1.86, -3.0), (END2 + 2.12, 0.4), (END2 + 3.3, -1.0), (a.T, -1.0)); hT = k((0, 4.2), (0.94, 0.0), (1.7, 4.0), (2.16, 4.0), (2.52, -7.0), (2.80, -7.0), (T0 + 0.3, 0.0), (END1, 0.0), (END1 + 0.5, -4.0), (6.10, -4.0), (6.50, 6.0), (7.1, 6.0), (7.62, 7.4), (8.7, 7.0), (T1 + 0.2, 0.0), (END2, 1.0), (END2 + 0.6, 4.0), (END2 + 1.6, 6.0), (END2 + 3.2, 4.2), (a.T, 4.2))
    shr = k((0, 0.0), (7.42, 0.0), (7.74, 9.0), (8.30, 8.0), (8.80, 0.0), (a.T, 0.0))      # (a small shrug)
    swing = {x: gait.carriage(phase + 0.5 * np.pi, go * (1 - ss(END1 - 0.75, END1 - 0.30, t) * (1 - ss(T1 + b_, T1 + b_ + 0.5, t))))['arms'][x] for x, b_ in (('L', 0.6), ('R', 0.1))}; a.open = 5.0 * go
    walked = lambda: (a.body(pel, down, pY, pU, pT, cY, cU, cT, hY, hU, hT), a.arms(dict(L=1.6 * (a.br - 0.5) + 0.8 * shr + k((0, 0.0), (1.0, 2.0), (1.7, 5.0), (2.7, 4.0), (T0 + 0.3, 0.0), (a.T, 0.0)), R=1.6 * (a.br - 0.5) + shr + k((0, 1.0), (END2 + 0.4, 1.0), (END2 + 1.0, 3.0), (END2 + 2.4, 2.6), (END2 + 3.1, 1.0), (a.T, 1.0))), swing))[1]; hang = walked(); gone = {}
    for _ in range(12):      # his legs pass each other with room between them
        if round_(a.b.p, a.feet, gone) < 0.002:
            break
        hang = walked()
    print('  round the leg he stands on, mm:', {'%s %d' % k_: round(1000 * v) for k_, v in gone.items() if v > 0.001}); b = a.b; hv, cv = (lambda d_, w_=w_: b.way(w_, d_) for w_ in ('head', 'chest'))
    # ---- his left: a fingertip taps on the glass, twice; into its pocket on the other side
    g = G.Glass(np.repeat([G.ON], N, 0), np.zeros((N, 2)), z, a.fl); tap = lambda at: np.exp(-((t - at) / 0.055) ** 2); far = 0.026 * (1 - np.minimum(1, tap(1.86) + tap(2.10))); at, out = g.side(k((0, 24.0), (1, 24.0)), k((0, 0.350), (1, 0.350)), 0.0); fl = a.fing((0, 'rest'), (0.95, 'rest'), (1.55, 'touch'), (2.66, 'touch'), (3.10, 'rest'), (T0 + 0.55, 'stride'), (END1 - 0.60, 'stride'), (END1 - 0.10, 'slip'), (END1 + 0.12, 'slip'), (END1 + 0.40, 'inpocket'), (T1 + 0.1, 'inpocket'), (T1 + 0.36, 'slip'), (T1 + 0.80, 'stride'), (END2 - 0.30, 'stride'), (END2 + 0.30, 'rest'), (a.T, 'rest'))
    Ht = b.hand('L', unit(np.array([0.80, -0.10, -0.42]) + 0 * out), unit(-out + [0.1, 0, -0.55])); wt = b.wrist('L', at + out * far[:, None], Ht, 'touch'); hL, HL = hang['L']; (wp, HP), (wq, HQ) = b.pocket('L', CLEAR)
    q, h = b.path([(0, hL, HL, b.zero), ((0.92, 1.68), wt, Ht, cv([0.030, -0.050, 0.010])), (2.60, wt, Ht, b.zero), ((2.62, 3.30), hL, HL, cv([0.020, -0.035, 0.0])), ((END1 - 0.60, END1 - 0.02), wq, HQ, cv([0.045, -0.030, 0.0])), ((END1 - 0.02, END1 + 0.40), wp, HP, b.zero), ((T1 + 0.04, T1 + 0.36), wq, HQ, b.zero), ((T1 + 0.32, T1 + 0.95), hL, HL, cv([0.045, -0.020, 0.0]))]); tp = ss(1.40, 1.66, t) * (1 - ss(2.58, 2.80, t)); pkL = ss(END1 + 0.02, END1 + 0.32, t) * (1 - ss(T1 + 0.10, T1 + 0.34, t))
    use = ss(0.90, 1.10, t) * (1 - ss(3.14, 3.34, t)) + ss(END1 - 0.60, END1 - 0.40, t) * (1 - ss(T1 + 0.78, T1 + 0.98, t)); f1 = gaussian_filter1d(tp, 5)[:, None]; b.arm('L', q, h, use, unit(cv([0.62, 0.36, -0.68])) * f1 + unit(cv([0.72, 0.25, -0.55])) * (1 - f1))
    # ---- his right: out of its pocket as he goes, and free; on his beard on the other side, then open: nothing; free on the way back; out to the closest match; in its pocket
    fr = a.fing((0, 'inpocket'), (T0 - 0.14, 'inpocket'), (T0 + 0.12, 'slip'), (T0 + 0.56, 'stride'), (END1 - 0.62, 'stride'), (END1 + 0.10, 'chin'), (7.24, 'chin'), (7.72, 'open'), (8.62, 'open'), (9.06, 'rest'), (T1 + 0.40, 'stride'), (END2 - 0.10, 'stride'), (END2 + 0.98, 'open'), (END2 + 2.30, 'open'), (END2 + 2.72, 'slip'), (END2 + 3.0, 'slip'), (END2 + 3.26, 'inpocket'), (a.T, 'inpocket'))
    H1 = b.hand('R', hv(CHIN_R['fingers']), hv(CHIN_R['palm'])); w1 = b.wrist('R', b.on('head', CHIN_R['at']), H1, 'chin'); H2 = b.hand('R', cv([-0.62, -0.74, 0.08]), cv([0.10, -0.30, 0.94])); w2 = b.p[:, IX['uparm.R']] + cv([-0.120, -0.180, -0.150]); H3 = b.hand('R', np.array([-0.86, -0.48, 0.12]), np.array([0.16, -0.34, 0.92])); w3 = b.p[:, IX['uparm.R']] + np.array([-0.172, -0.126, -0.128]) + up * k((0, 0.0), (END2 + 1.10, 0.0), (END2 + 1.34, 0.010), (END2 + 1.66, -0.004), (END2 + 2.0, 0.0), (a.T, 0.0))[:, None]; (wp, HP), (wq, HQ) = b.pocket('R', CLEAR)
    hR, HR = hang['R']; q, h = b.path([(0, wp, HP, b.zero), ((T0 - 0.18, T0 + 0.14), wq, HQ, b.zero), ((T0 + 0.10, T0 + 0.74), hR, HR, cv([-0.045, -0.020, 0.0])), ((END1 - 0.62, END1 + 0.22), w1, H1, cv([-0.050, -0.060, 0.0])), (7.16, w1, H1, b.zero), ((7.18, 7.86), w2, H2, cv([-0.010, -0.050, -0.010])), (8.56, w2, H2, b.zero), ((8.58, T1 + 0.30), hR, HR, cv([-0.050, -0.040, 0.0])), ((END2 + 0.30, END2 + 1.12), w3, H3, cv([-0.030, -0.055, 0.0])), (END2 + 2.24, w3, H3, b.zero), ((END2 + 2.26, END2 + 2.98), wq, HQ, cv([-0.045, -0.040, 0.0])), ((END2 + 2.96, END2 + 3.32), wp, HP, b.zero)])
    pr = 1 - ss(T0 - 0.18, T0 + 0.08, t) + ss(END2 + 3.02, END2 + 3.26, t); chin = ss(END1 - 0.04, END1 + 0.20, t) * (1 - ss(7.16, 7.40, t)); opn = ss(7.5, 7.84, t) * (1 - ss(8.56, 8.84, t)) + ss(END2 + 0.74, END2 + 1.08, t) * (1 - ss(END2 + 2.24, END2 + 2.50, t)); c1, c2 = (gaussian_filter1d(np.clip(x, 0, 1), 5)[:, None] for x in (chin, opn))
    ur = 1 - ss(T0 + 0.56, T0 + 0.76, t) * (1 - ss(END1 - 0.66, END1 - 0.46, t)) - ss(T1 + 0.12, T1 + 0.32, t) * (1 - ss(END2 + 0.26, END2 + 0.46, t)); b.arm('R', q, h, ur, unit(cv(CHIN_R['elbow'])) * c1 + unit(cv([-0.52, 0.45, -0.72])) * c2 + unit(cv([-0.72, 0.25, -0.55])) * np.clip(1 - c1 - c2, 0, 1))
    mid_ = ((t > 1.2) & (t < 2.9))[:, None]; tL = np.where(mid_, b.tips('L', fl, 0), b.tips('L', fl, 'knuckles')); ch = ((t > END1 - 0.3) & (t < 7.5))[:, None]; tR = np.where(ch, b.tips('R', fr, 0), b.tips('R', fr, 'knuckles')); Wr.relax(rig, a.R, a.pel, 'L', tL, np.clip(tp + pkL, 0, 1), HANG * (1 - use), fps=FPS); Wr.relax(rig, a.R, a.pel, 'R', tR, np.clip(pr + chin + 0.6 * opn, 0, 1), HANG * (1 - ur), fps=FPS); b.see()
    a.away(look, fl, fr, ('L', 'body', (0.8, 1.5), 0.004), ('L', 'body', (2.7, 3.4), 0.004), ('L', 'body', (END1 - 0.7, END1 + 0.06), 0.004), ('R', 'body', (T0 - 0.02, T0 + 0.90), 0.004), ('R', 'body', (END1 - 0.74, END1), 0.004), ('R', 'body', (8.7, T1 + 0.46), 0.004), ('L', 'body', (T1 + 0.26, T1 + 1.0), 0.004), ('R', 'body', (END2 + 0.26, END2 + 1.1), 0.004), ('R', 'body', (END2 + 2.3, END2 + 3.06), 0.004)); p = b.p
    dd = np.linalg.norm(p[:, IX['hand.L']] + np.einsum('fij,fj->fi', a.R[:, IX['hand.L']], b.tips('L', fl, 0)) - at - out * far[:, None], axis=1) * G.SIZE; m = (t > 1.74) & (t < 2.56); print('  his fingertip on the glass: off by up to %.2f px' % dd[m].max())
    # ---- face
    ask = dict(E['notice'], browInL=0.5, browInR=0.5, browOutL=0.6, browOutR=0.6, smileL=0.1, smileR=0.1); peer = dict(E['focus'], squintL=0.4, squintR=0.4, knit=0.3, press=0.3, side=0.2, lid=0.0); empty = dict(E['over'], browInL=0.9, browInR=0.95, browOutL=0.5, browOutR=0.6, press=0.55, smileL=0.40, smileR=0.10, side=0.45)
    ex = acting(t, (0, CALM), (0.34, ask), (1.55, peer), (2.24, dict(ask, press=0.3)), (T0 + 0.3, dict(E['small'], browOutL=0.4, browOutR=0.3, press=0.2)), (END1 + 0.2, dict(E['doubt'], browInL=0.4, browOutL=0.6, browInR=0.5, browOutR=0.7, squintL=0, side=0.2, frown=0.2, press=0.3)), (7.26, empty, 1.1), (8.9, 'small'), (END2 + 0.3, 'warm'), (END2 + 1.5, 'grin', 1.1), (END2 + 2.9, CALM)); bl = blinks(t, ((0.32, 1.0), (1.60, 0.9), (T0 + 0.10, 1.0), (4.9, 0.9), (END1 + 0.3, 1.0), (7.20, 1.1), (9.04, 1.0), (T1 + 1.62, 0.9), (END2 + 0.24, 1.0), (END2 + 1.30, 1.0), (END2 + 2.90, 1.0))); ex[:, X.CI['blinkL']] = ex[:, X.CI['blinkR']] = bl
    f = lambda x, y_, zz: np.array([x, y_, a.fl + zz]); us = a.CAM + darts(t, 7, 0.6) * a.win[:, None]; inn = f(0.0, 0.0, 0.20)
    gz, hd = a.gaze(ex, us, (0.20, inn + [0, 0, 0.12]), (2.30, f(0.06, 0.0, 0.14)), (2.58, f(-0.05, 0.02, 0.24)), (T0 + 0.2, inn), (END1 + 0.6, f(-0.06, 0, 0.14)), (6.44, f(0.06, 0.02, 0.18)), (7.14, us), (8.74, inn), (T1 + 1.7, us), (END2 + 0.18, f(-1.6, -0.5, 0.55)), (END2 + 1.24, us))
    return a.done(fl, fr, ex, gz, hd, 0 * t, pkL, pr, marks=np.array([T0, END1, 7.6, T1, END2, END2 + 1.1]))


ALL = dict(present=present, lift=lift, next=next_, lost=lost)
if __name__ == '__main__':
    from stage import Look
    rig = Rig(); look = None if '--quick' in sys.argv else Look(rig)
    for n in [x for x in sys.argv[1:] if not x.startswith('--')] or ALL:
        d = ALL[n](rig, look); np.savez(os.path.join(B.D, 'P', 'anim', f'case_{n}.npz'), **d); q = d['joints']; print('ACT', n, len(d['R']), 'frames; its ends apart by %.3f px' % (np.linalg.norm(q[0] - q[-1], axis=1).max() * G.SIZE))
