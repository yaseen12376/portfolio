"""Experience: he sits on the timeline, a mug in his hand, one foot swinging a little, and reads along (pose exp_a).

  python acts/experience.py [reads] [toasts] [rides]      writes build/3d/character/P/anim/exp_<what>.npz

reads    a loop. His eyes go along the lines beside him, his head after them; once he looks over to you, and back to where he was.
toasts   you point at him: his eyes, then his head come to you; he raises the mug, a small nod; he drinks, and his glasses steam up. He lowers the mug and
         sits there behind two white panes, not a bit put out; they clear from the middle, and his eyes are on you, a brow up. Back to the lines.
rides    the line swings under him (scrolling does that): one turn of the swing in TURNS pictures, for each of FORCE strengths. His back takes it up, his
         shins trail, and the mug stays where it was.

Beside the usual, each has `mug` (F, 4, 4: where it is, bottom in the middle, handle at -x) and `fog` (F: how white his glasses are). What he sits on is the page's."""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from scipy.spatial.transform import Rotation as Ro

from acts.moves import *

FPS = 30
TURNS, FORCE = 24, 8
MUG = dict(high=0.0868, wide=0.0365)      # its rim
LIP = np.array([0.0, -0.1815, 0.6325])      # where a rim rests, as he was modelled
HOLD = np.array([-0.063, 0.0, 0.044])       # the middle of his fist, in the mug's own terms: the mug's ear turns in it a little, as one does


def pose_(n):
    return np.load(os.path.join(B.D, 'P', 'anim', f'pose_exp_{n}.npz'))


def fist(rig, p, R, lean):
    """The mug in his right hand, as props.py puts it into the still poses: (its bottom, its ways as columns)."""
    j = IX['hand.R']; W = [R[j] @ x for x in rig.hands[1].F]; c = p[j] + 0.052 * W[1] + 0.024 * W[2]; to = unit((W[2] + 0.8 * W[1]) * [1, 1, 0]); up = unit(np.array([0, 0, 1.0]) + lean * to); x = unit(to - up * (to @ up)); return c + x * 0.063 - up * 0.044, np.stack([x, np.cross(up, x), up], 1)


class Seat(Clip):
    """He sits: hips where they are, his left hand on the line, his shins hanging from the knees, the right hand wherever the mug goes."""

    def __init__(self, rig, long):
        d = pose_('a'); super().__init__(rig, d, 0, long, FPS); self.at0, self.M0 = fist(rig, self.p0[0], self.R0[0], -0.05); j = IX['hand.R']; self.local = self.M0.T @ self.R0[0, j]; self.grip = self.M0.T @ (self.p0[0, j] - self.at0); b = pose_('b'); self.toast = fist(rig, b['joints'][0], b['R'][0], 0.10); self.ear = self.toast[1].T @ b['R'][0, j] @ self.local.T

    def body(self, chest, head, sh, shins, mug, down=0.0, elbow=None, ear=None):
        """chest, head: (yaw, up, tilt) on top of the pose; shins: {side: (swing of the shin, more of the foot)}, degrees, forward +; mug: (bottom (F, 3), ways (F, 3, 3)); ear: turns (F, 3, 3) of his fist about the mug's ear."""
        R, R0, p0, t = self.R, self.R0, self.p0, self.u; z = 0 * t; ch, hd, ws = IX['chest'], IX['head'], IX['waist']; Tp = lambda x: np.swapaxes(x, 1, 2); C, H = turn(*chest), turn(*head); Pv = turn(0.18 * chest[0], 0.12 * chest[1], 0.25 * chest[2]) @ R0[:, 0]; Rc, Rh = C @ R0[:, ch], H @ R0[:, hd]
        self.pel = self.o['root'] + np.stack([z, z, z + down], 1); R[:, 0] = Pv; R[:, ch] = Rc; R[:, hd] = Rh; R[:, ws] = half(Pv, Rc, 0.5) @ Tp(half(R0[:, 0], R0[:, ch], 0.5)) @ R0[:, ws]; R[:, IX['neck']] = half(Rc, Rh, 0.45) @ Tp(half(R0[:, ch], R0[:, hd], 0.45)) @ R0[:, IX['neck']]
        for s, g in (('L', 1), ('R', -1)):
            R[:, IX['clav.' + s]] = C @ R0[:, IX['clav.' + s]] @ turn(z, z, -g * sh[s])
            for b in ('uparm.', 'loarm.', 'hand.'):
                R[:, IX[b + s]] = C @ R0[:, IX[b + s]]
            R[:, IX['thigh.' + s]] = R0[:, IX['thigh.' + s]]; ax = unit(np.cross(p0[0, IX['shin.' + s]] - p0[0, IX['thigh.' + s]], p0[0, IX['foot.' + s]] - p0[0, IX['shin.' + s]])); a, f = (np.broadcast_to(x, t.shape) for x in shins[s]); Q = round_(ax, -a); F = round_(ax, -a - f)
            R[:, IX['shin.' + s]] = Q @ R0[:, IX['shin.' + s]]; R[:, IX['foot.' + s]] = F @ R0[:, IX['foot.' + s]]; R[:, IX['toe.' + s]] = F @ R0[:, IX['toe.' + s]]
        self.see(); j = IX['hand.L']; self.arm('L', p0[:, j] + [0, 0, 1.0] * (z + down)[:, None], R0[:, j].copy(), np.ones(self.N), self.pole0('L'))
        q, M = mug; Q = M if ear is None else M @ ear; self.arm('R', q + np.einsum('fij,j->fi', M, HOLD) + np.einsum('fij,j->fi', Q, self.grip - HOLD), Q @ self.local, np.ones(self.N), self.pole0('R') if elbow is None else elbow); self.mug = np.repeat(np.eye(4)[None], self.N, 0); self.mug[:, :3, :3] = M; self.mug[:, :3, 3] = q

    def pole0(self, s):
        p = self.p0; return unit(p[:, IX['loarm.' + s]] - (p[:, IX['uparm.' + s]] + p[:, IX['hand.' + s]]) / 2)

    def rest(self, off=0.0):
        """The mug where it is as he reads."""
        return self.at0 + np.broadcast_to(np.asarray(off, float), (self.N, 3)), np.repeat(self.M0[None], self.N, 0)

    def lips(self, tip):
        """The mug at his lips, tipped by so many degrees (F)."""
        a = np.radians(tip); z = 0 * a; up = np.stack([z, np.sin(a), np.cos(a)], 1); n = np.stack([z, np.cos(a), -np.sin(a)], 1); x = unit(np.array([0.93, 0.36, 0]) - up * (up @ np.array([0.93, 0.36, 0]))[:, None]); M = np.stack([x, np.cross(up, x), up], 2); H = self.R[:, IX['head']]; q = LIP - n * MUG['wide'] - up * MUG['high']; return self.p[:, IX['head']] + np.einsum('fij,fj->fi', H, q - self.rig.J[IX['head']]), H @ M


def round_(ax, deg):
    """Turns about one axis, degrees per frame."""
    a = np.radians(deg)[:, None, None]; K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]]); return np.eye(3) + np.sin(a) * K + (1 - np.cos(a)) * (K @ K)


def reads(rig):
    c = Seat(rig, 10.0); t, T1, k, N = c.u, c.T, c.k, c.N; cyc = lambda n, ph=0.0: np.sin(2 * np.pi * n * t / T1 + ph) - np.sin(ph); j = lambda a, d=0.07: ss(a, a + d, t)[:, None]; you = S5(5.05, 5.70, t) * (1 - S5(7.30, 8.05, t)); br = 0.5 - 0.5 * np.cos(2 * np.pi * 3 * t / T1)
    line = np.zeros(N)      # along three lines, from their left to their right, and back in a blink
    for a, b in ((0.35, 1.75), (1.90, 3.25), (3.40, 4.80), (8.35, 9.45)):
        line += np.where((t >= a) & (t < b), (t - a) / (b - a), 0)
    late = gaussian_filter1d(line, 5); row = 0.5 * ss(1.80, 1.95, t) + 0.5 * ss(3.30, 3.45, t) - ss(7.6, 8.2, t); chest = (1.0 * cyc(1, 0.6) + 5.0 * you, 1.1 * cyc(3, -1.2), 0.8 * cyc(1, 2.0) - 1.0 * you); head = (0.9 * cyc(2, 1.1) + 5.0 * late + 30.0 * you, 0.8 * cyc(3, -2.0) - 1.6 * row * (1 - you) + 13.5 * you, 0.9 * cyc(1, 2.6) + 2.0 * you)
    foot = {'L': (4.2 * cyc(4, 0.2), 3.0 * cyc(4, -0.9)), 'R': (1.6 * cyc(4, 2.4) + 0.8 * cyc(1, 0.4), 1.4 * cyc(4, 1.4))}; c.body(chest, head, dict(L=0.8 * cyc(3, -1.2), R=0.8 * cyc(3, -1.2)), foot, c.rest(np.stack([0 * t, 0 * t, 0.0016 * br], 1)))
    g0 = c.o['gaze']; across = unit(np.array([0.80, -0.60, 0])); gz = g0 + across * ((line - 0.0) * 0.52)[:, None] - np.array([0, 0, 0.055]) * row[:, None]; us = c.o['cam'] + darts(t, 9, 0.0); w = j(5.00) * (1 - j(7.24)); c.wrists(); ex, gaze, hh = c.face(((0, None), (5.15, dict(E_('small'), smileL=0.70, smileR=0.55, browOutL=0.45, browOutR=0.30)), (7.45, None)), blinks(t, ((0.30, 0.9), (3.32, 0.9), (5.02, 1.1), (7.26, 1.0))), gz * (1 - w) + us * w)
    return c.done('reads', fingersL=c.o['fingersL'], fingersR=c.o['fingersR'], face=ex, gaze=gaze, head=hh, mug=c.mug, fog=np.zeros(N))


def E_(n):
    return X.E[n]


def toasts(rig):
    c = Seat(rig, 8.8); t, T1, k, N = c.u, c.T, c.k, c.N; cyc = lambda n, ph=0.0: np.sin(2 * np.pi * n * t / T1 + ph) - np.sin(ph); j = lambda a, d=0.07: ss(a, a + d, t)[:, None]; full = lambda *a: keys(t, *a)
    chest = (k((0.12, 0.0), (0.95, 11.0), (2.0, 10.0), (3.0, 8.0), (4.6, 8.0), (6.9, 8.5), (8.2, 0.0)), k((0.45, -0.6), (1.10, 3.0), (1.62, 1.2), (2.55, -1.0), (3.20, 3.6), (3.75, 1.4), (4.8, 0.6), (6.6, 1.6), (8.2, 0.0)), k((0.95, -2.0), (2.6, -0.5), (4.8, -1.5), (6.8, -1.6), (8.2, 0.0)))
    head = (k((0.10, 0.0), (0.70, 33.0), (2.0, 32.0), (2.75, 25.0), (3.7, 25.0), (4.55, 31.0), (6.9, 32.0), (7.75, 0.0)), k((0.10, 0.0), (0.32, -2.0), (0.85, 14.0), (1.28, 14.5), (1.50, 7.5), (1.80, 13.0), (2.70, 7.0), (3.30, 17.0), (3.70, 13.0), (4.50, 11.5), (5.3, 11.0), (6.30, 11.0), (6.75, 14.0), (7.0, 13.0), (7.8, 0.0)), k((0.8, 1.5), (1.5, 2.5), (2.8, 0.0), (4.6, 1.0), (6.2, 1.0), (6.70, 4.5), (7.9, 0.0)))
    foot = {'L': (4.2 * cyc(3, 0.2) + k((1.0, 0.0), (1.45, 5.0), (2.0, 0.0)), 3.0 * cyc(3, -0.9)), 'R': (1.6 * cyc(3, 2.4), 1.4 * cyc(3, 1.4))}; sh = dict(L=0.8 * cyc(3, -1.2), R=k((1.1, 3.5), (2.0, 3.0), (3.2, 4.0), (4.7, 0.0)))
    c.body(chest, head, sh, foot, c.rest()); rest = c.rest(); q, M = c.toast; tq = c.p[:, IX['chest']] + np.einsum('fij,j->fi', turn(0.35 * chest[0]), q - pose_('b')['joints'][0, IX['chest']]); dip = turn(0 * t, 0 * t, 0 * t); lean = k((1.28, 0.0), (1.52, 9.0), (1.86, 0.0)); toward = unit((c.o['cam'][0] - q) * [1, 1, 0]); dip = round_(np.cross([0, 0, 1.0], toward), lean); tM = dip @ np.repeat(M[None], N, 0); tip = full((0, 9.0), (2.72, 9.0), (3.28, 40.0), (3.50, 40.0), (3.86, 6.0), (T1, 6.0))
    lq, lM = c.lips(tip); cv = lambda d: np.einsum('fij,j->fi', c.R[:, IX['chest']], np.asarray(d, float)); m = c.path([(0, *rest, c.zero), ((0.42, 1.24), tq, tM, cv([-0.012, -0.035, -0.012])), ((1.86, 2.66), lq, lM, cv([-0.010, -0.040, -0.010])), ((3.80, 4.90), *rest, cv([-0.016, -0.050, 0.0]))])
    up = S5(0.42, 1.24, t) * (1 - S5(3.80, 4.90, t)); drink = S5(1.86, 2.66, t) * (1 - S5(3.80, 4.70, t)); w1, w2 = (up * (1 - drink))[:, None], drink[:, None]; pole = unit(c.pole0('R') * (1 - np.maximum(up, drink))[:, None] + unit(cv([-0.80, -0.10, -0.52])) * w1 + unit(cv([-0.67, -0.25, -0.67])) * w2); full_ = S5(2.72, 3.28, t) * (1 - S5(3.50, 3.86, t)); mid = np.sin(np.pi * S5(1.86, 2.80, t)) + np.sin(np.pi * S5(3.72, 4.60, t)); ear = Ro.from_euler('xyz', np.stack([-24.0 * up * (1 - full_), -10.0 * mid, -15.0 * drink - 14.0 * mid], 1), degrees=True).as_matrix(); c.body(chest, head, sh, foot, m, elbow=pole, ear=ear); c.wrists()
    fog = S5(2.72, 3.55, t) * (1 - S5(5.45, 7.05, t)); us = c.o['cam'] + darts(t, 11, 0.0); g0 = c.o['gaze']; w = j(0.10) * (1 - j(7.10)); over = np.einsum('fij,j->fi', c.R[:, IX['head']], np.array([0.0, -1.0, -0.55])) + c.p[:, IX['head']]; d = j(2.10, 0.1) * (1 - j(3.62, 0.1)); gz = (g0 * (1 - w) + us * w) * (1 - d) + over * d
    calm = dict(E_('small'), smileL=0.34, smileR=0.24, press=0.30, squintL=0.05, squintR=0.05, browOutL=0.55, browOutR=0.45, browInL=0.30, browInR=0.26); ex, gaze, hh = c.face(((0, None), (0.16, dict(E_('notice'), smileL=0.45, smileR=0.35)), (0.62, 'warm'), (2.10, dict(E_('small'), pout=0.25, smileL=0.20, smileR=0.15)), (2.62, dict(pout=0.55, open=0.10, browOutL=0.15)), (3.86, dict(press=0.60, smileL=0.30, smileR=0.25)), (4.55, calm), (6.20, dict(E_('over'), smileL=0.62, smileR=0.35, browOutR=0.95, browInR=0.55)), (6.95, 'small'), (7.7, None)), np.maximum(blinks(t, ((0.12, 1.0), (4.20, 1.0), (6.50, 1.0), (7.14, 1.0))), ss(2.86, 3.06, t) * (1 - ss(3.44, 3.62, t))), gz)
    return c.done('toasts', fingersL=c.o['fingersL'], fingersR=c.o['fingersR'], face=ex, gaze=gaze, head=hh, mug=c.mug, fog=fog)


def rides(rig):
    """Strength by strength, weakest first; one turn of the swing each, the picture TURNS later the same moment a little stronger. At angle 0 the line is lowest."""
    n = TURNS * FORCE; c = Seat(rig, (TURNS * (FORCE + 1)) / FPS); c.N, f = c.N, np.arange(c.N); a = 2 * np.pi * f / TURNS; s = np.clip((f / TURNS), 0, FORCE) / FORCE      # (s: how strong, growing all the time; the page picks by both)
    low, late, later = (s * np.cos(a - np.radians(x)) for x in (0, 70, 130)); push = s * np.cos(a - np.radians(25)); chest = (1.2 * late, -3.4 * push, 1.4 * late); head = (-0.8 * late, 1.6 * push - 1.6 * late, -1.6 * late)
    c.body(chest, head, dict(L=3.2 * push, R=-2.4 * push), {'L': (13.0 * late, 7.0 * later), 'R': (10.0 * s * np.cos(a - np.radians(88)), 6.0 * s * np.cos(a - np.radians(150)))}, c.rest(np.stack([0 * a, 0 * a, 0.034 * low], 1))); c.wrists(); o = c.o; o['cam'], o['cam_at'] = o['cam'], o['cam_at']
    ex = np.repeat(o['face'][:1], c.N, 0); hh = c.p[:, IX['head']] + [0, 0, 0.10]; r = dict(o); r.update(R=c.R, root=c.pel, joints=c.p, face=ex, gaze=o['gaze'], head=hh, mug=c.mug, fog=np.zeros(c.N)); r.update(c.one); r['swing'] = np.stack([s, a % (2 * np.pi)], 1); print('  rides: %d pictures, his foot swings up to %.0f px, the mug stays within %.1f px' % (n, np.ptp(c.p[-TURNS:, IX['toe.L']], 0).max() * PX, np.ptp(c.mug[-TURNS:, 2, 3]) * PX)); return r


if __name__ == '__main__':
    rig = Rig(); what = [a for a in sys.argv[1:] if a[0] != '-'] or ['reads', 'toasts', 'rides']
    for n in what:
        d = dict(reads=reads, toasts=toasts, rides=rides)[n](rig); np.savez(os.path.join(B.D, 'P', 'anim', f'exp_{n}.npz'), **d); print('EXP', n, len(d['R']), 'frames')
