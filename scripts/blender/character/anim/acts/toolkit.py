"""Toolkit: he fetches what you point at, a reading glass on a handle in his fist.

  python acts/toolkit.py [--quick]      writes build/3d/character/P/anim/tool_all.npz

The page's script takes him from picture to picture by where the pointer is, so this is no film: it is every way he can go, one after another (WHEN), and pack_toolkit.py picks from it.

ready   the glass up beside him, his other hand on the line
down    he tips it over toward us, as one lowers a sword, and leans over the line
path    his arm hangs straight down over it; deeper and deeper, until his chest is nearly on the line and his weight on the other hand
push    a bit more
open    he cocks his wrist and flicks it: the handle shoots out
shut    a snap upward: it slides home
walk    two steps each way, upright and long, the glass hanging over the line, his other arm swinging beside him (gait.py)"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from acts import toolkit_set as G
from acts.case import Act, CALM
from acts.gait import carriage, evened
from acts.moves import *
from edge import over as over_edge

FPS = 30
E = X.E
FEET = dict(L=(0.105, 0.010, 20.0), R=(-0.100, -0.020, -14.0))
# from hold_rod.py (--oblique 0.52 --at 0.056): his fist round the handle, which lies in the palm across the roots of the fingers; its middle in the hand (across, along, out of the palm) and the way it runs through it
POSE['torch'] = dict(index=(26.1, 36.1, 54, -5.6), middle=(45.1, 54.7, 49.8, -2.8), ring=(61.1, 48.3, 43.1, 0.9), little=(77.6, 17.8, 28.8, 0.2), thumb=(-10.7, 51.3, 1.1, 17.7))
FIST, AXIS = (0.0, 0.0560, 0.0155), np.array([0.8542, 0.5200, 0.0])
# how he is: hips (x, y, down), turns (round to his left +, up +, tilt) of hips, chest, head; his fist (x, y, over the line), which way the handle points (degrees up from straight down,
# toward us; side: over to his right) and the palm; shoulders up
P = dict(
    ready=dict(pel=(0.030, 0.000), down=0.0, pY=-10.0, pU=0.0, pT=-4.0, cY=-12.0, cU=2.0, cT=4.0, hY=-2.0, hU=-2.0, hT=-3.0, at=(-0.225, -0.215, 0.105), up=138.0, side=-0.30, palm=(0.74, -0.60, -0.26), shR=2.0, shL=1.0),
    easy=dict(pel=(0.010, 0.022), down=-0.006, pY=-12.0, pU=-10.0, pT=0.0, cY=-18.0, cU=-22.0, cT=-4.0, hY=-22.0, hU=-28.0, hT=2.0, at=(-0.233, -0.255, 0.048), up=13.0, side=-0.05, palm=(-0.35, 0.85, -0.40), shR=2.0, shL=2.0),
    mid=dict(pel=(0.022, 0.056), down=-0.036, pY=-14.0, pU=-18.0, pT=2.0, cY=-22.0, cU=-38.0, cT=-10.0, hY=-24.0, hU=-37.0, hT=4.0, at=(-0.240, -0.262, -0.036), up=13.0, side=-0.05, palm=(-0.35, 0.85, -0.40), shR=-5.0, shL=4.0),
    far=dict(pel=(0.036, 0.084), down=-0.100, pY=-16.0, pU=-24.0, pT=6.0, cY=-26.0, cU=-56.0, cT=-18.0, hY=-26.0, hU=-43.0, hT=8.0, at=(-0.243, -0.262, -0.100), up=13.0, side=-0.05, palm=(-0.35, 0.85, -0.40), shR=-13.0, shL=8.0),
    # walking, to his right (picture left) and to his left: he goes back from the line a little, so that he can turn to where he goes and his arm can swing; the glass hangs over the line beside him
    right=dict(pel=(0.010, 0.125), down=-0.006, pY=-58.0, pU=0.0, pT=0.0, cY=-49.0, cU=1.0, cT=0.0, hY=-66.0, hU=-7.0, hT=0.0, at=(-0.220, -0.050, 0.110), up=13.0, side=-0.05, palm=(-0.35, 0.85, -0.40), shR=2.0, shL=0.0),
    left=dict(pel=(-0.010, 0.040), down=-0.006, pY=52.0, pU=0.0, pT=0.0, cY=38.0, cU=1.0, cT=0.0, hY=56.0, hU=-7.0, hT=0.0, at=(-0.160, -0.262, 0.070), up=13.0, side=-0.05, palm=(-0.35, 0.85, -0.40), shR=2.0, shL=0.0))
END, PUSH, DOWN, REST_AT = 56, 12, 14, 30      # as the page's script counts them (M in the manifest)
OPEN, SHUT, GO, TO, STEP = (19, 10, REST_AT), (11, 4, 0), 13, 13, 14
# one after another, the picture each begins at: every way he can go, once. Of a walk the page repeats the two steps after he has set off, and he stops after an even number of steps or an
# odd one (half_): it is made with four and with five, so that the steps have settled
WHEN = dict(ready=0, down=8, path=22, push=78, open=98, rise=117, shut=138)
at_ = 158
for s_ in 'LR':
    WHEN.update({'go' + s_: at_, 'walk' + s_: at_ + GO, f'to{s_}0': at_ + GO + 4 * STEP, 'half_' + s_: at_ + GO + 4 * STEP + TO + 8, f'to{s_}{STEP}': at_ + 2 * GO + 9 * STEP + TO + 8}); at_ += 2 * (GO + TO) + 9 * STEP + 16
LONG = at_


def handle(up, side):
    """The way the handle points: up degrees from straight down, over toward us; side: how much of it goes to his right."""
    a = np.radians(up); s = np.clip(side, -0.95, 0.95); c = np.sqrt(1 - s * s); return np.stack([s * np.ones_like(a), -np.sin(a) * c, -np.cos(a) * c], -1)


def ways(rig):
    F = np.array(rig.hands[1].F, float); return F / np.linalg.norm(F, axis=1, keepdims=True)


def HANDLE(rig):
    """The handle in his right hand, as he is modelled."""
    return unit(AXIS @ ways(rig))


def fist(b, d, palm):
    """The turn of his right hand, its fist round a handle that points along d (F, 3), the palm toward `palm`."""
    F = ways(b.rig); a = HANDLE(b.rig); m = unit(F[2] - a * (F[2] @ a)); d = unit(d); n = unit(palm - d * (palm * d).sum(1, keepdims=True)); return np.stack([d, n, np.cross(d, n)], 2) @ np.stack([a, m, np.cross(a, m)], 1).T


def course():
    """Per picture: how far along the path (0..1), how much he is ready, how much he walks to either side and where in the two steps he is."""
    f = np.arange(LONG + 1.0); w = WHEN; c = lambda a, b: np.clip((f - a) / (b - a), 0, 1); e = lambda a, b: S5(a, b, f)
    u = c(w['path'], w['path'] + END); u = np.where(f > w['push'] + PUSH, 1.0, u); g = c(w['open'] + 10, w['open'] + 19); g = g * g * (3 - 2 * g); u = np.where(f >= w['open'], 1 + g * (REST_AT / END - 1), u); u = np.where(f >= w['rise'], REST_AT / END * (1 - e(w['rise'], w['rise'] + 16)), u); walk, turn_ = {}, {}
    for s in 'LR':
        a, z = w['go' + s], w[f'to{s}0']; b, y = w['half_' + s], w[f'to{s}{STEP}']; h = lambda q: q * q * (3 - 2 * q); walk[s] = np.where(f < b, h(c(a, a + GO)) * (1 - h(c(z, z + TO))), h(c(b, b + GO)) * (1 - h(c(y, y + TO)))); turn_[s] = np.where(f < b, f - (a + GO), f - (b + GO)) / (2 * STEP) * 2 * np.pi
    return f, u, 1 - e(w['down'], w['down'] + DOWN), walk, turn_


def main():
    rig = Rig(); f, u, r, walk, ph = course(); w = WHEN; a = Act(rig, LONG / FPS, dict(L=[(0, 0, *FEET['L'])], R=[(0, 0, *FEET['R'])]), camera=G.camera, lens=G.LENS); a.win = 0 * a.win; a.br = 0 * a.br + 0.5; N, t = a.N, a.t; o = np.ones(N); assert N == len(f)
    from scipy.interpolate import PchipInterpolator as Pc
    over = lambda *at: np.interp(f, [x[0] for x in at], [x[1] for x in at]); ov = lambda *at: keys(t, *[(x / FPS, v) for x, v in at])
    push = ov((w['push'], 0.0), (w['push'] + PUSH, 1.0), (w['push'] + PUSH + 7, 0.0)); O, H_ = w['open'], w['shut']; cock = ov((O, 0.0), (O + 7, 1.0), (O + 10, -0.55), (O + 19, 0.0)); snap = ov((H_, 0.0), (H_ + 4, 1.0), (H_ + SHUT[0], 0.0))

    def v(n, c=None):
        g = lambda m: P[m][n] if c is None else P[m][n][c]; x = Pc([0, 0.5, 1.0], [g('easy'), g('mid'), g('far')])(u); x = x * (1 - r) + g('ready') * r
        for s, m in (('L', 'right'), ('R', 'left')):      # (the page's L: to the left of the picture)
            x = x * (1 - walk[s]) + g(m) * walk[s]
        return x
    q = {n: v(n) for n in ('down', 'pY', 'pU', 'pT', 'cY', 'cU', 'cT', 'hY', 'hU', 'hT', 'up', 'side', 'shR', 'shL')}; q.update({n: np.stack([v(n, c) for c in range(len(P['ready'][n]))], 1) for n in ('pel', 'at', 'palm')})
    go = np.maximum(walk['L'], walk['R']); c = carriage(np.where(walk['L'] > 0, ph['L'], ph['R']), go); p = np.where(walk['L'] > 0, ph['L'], ph['R'])
    q['down'] -= go * 0.011 * np.cos(2 * p - 0.5); q['pel'][:, 0] += go * 0.010 * np.sin(p); q['cU'] += go * 0.9 * np.cos(2 * p + 0.6); q['hU'] -= go * 0.7 * np.cos(2 * p + 0.3); q['hT'] -= 0.22 * c['cT']; q['at'][:, 2] -= go * 0.006 * np.cos(2 * p - 0.9); q['at'][:, 0] += go * 0.008 * np.sin(p - 0.4)
    for n in ('pY', 'pT', 'cY', 'cT'):
        q[n] = q[n] + c[n] * (0.8 if n == 'cY' else 1)      # (his right arm holds the glass over the line: his chest turns a little less)
    # a bit more, the flick and the snap
    q['cU'] -= 4.0 * push; q['cT'] -= 3.0 * push; q['down'] -= 0.010 * push; q['hU'] += 7.0 * push; q['hT'] += 4.0 * push; q['shL'] += 5.0 * push; q['at'][:, 2] -= 0.004 * push; up_, dn_ = np.maximum(cock, 0), np.maximum(-cock, 0)
    q['at'] += up_[:, None] * [-0.034, 0.012, 0.085] + dn_[:, None] * [0.012, -0.010, -0.010]; q['up'] += 20.0 * up_ - 16.0 * dn_; q['side'] += -0.10 * up_ + 0.05 * dn_; q['cU'] += 5.0 * up_ - 2.0 * dn_; q['cT'] += 4.0 * up_ - 2.0 * dn_; q['hU'] += 4.0 * up_; q['hT'] -= 4.0 * up_; q['shR'] += 7.0 * up_
    q['at'][:, 2] += 0.070 * snap; q['at'][:, 0] -= 0.012 * snap; q['up'] -= 6.0 * snap; q['cU'] += 5.0 * snap; q['hU'] += 5.0 * snap; q['shR'] += 6.0 * snap; q['hT'] -= 2.0 * snap
    pel = np.c_[q['pel'], 0 * t]; a.body(pel, q['down'], *[q[n] for n in ('pY', 'pU', 'pT', 'cY', 'cU', 'cT', 'hY', 'hU', 'hT')]); b = a.b; a.open = 6.0 * go; spans = [(w[k_ + s_] + GO, w[f'to{s_}{e_}']) for s_ in 'LR' for k_, e_ in (('go', 0), ('half_', STEP))]

    def even(x):      # (what is smoothed over time is the same at every step)
        for f3, f0 in spans:
            x = evened(f3, STEP, f0)(x)
        return x
    a.arms(dict(L=q['shL'], R=q['shR'])); x_, y_, z_ = c['arms']['L']; loose(b, *a.c, dict(L=q['shL'], R=q['shR']), hang=(3.5 + x_ + 5.0 * walk['L'], y_ * (1 - 0.7 * walk['L']) + 54.0 * walk['L'], z_ - 3.0 * walk['L']), only='L', most=getattr(a, 'most', None), back=a.open, even=even); b.see()      # (to the page's left that hand passes over the line, not through it)
    d = handle(q['up'], q['side']); arc = np.sin(np.pi * np.clip((f - w['down']) / DOWN, 0, 1)) * (f < w['path']); at = q['at'] + arc[:, None] * [-0.030, -0.045, 0.015] + [0, 0, a.fl + G.LINE]
    # his palm goes round with the handle, all the way at the same side of it: from the hold at ready to the hold over the line by the shorter turn
    H = fist(b, d, q['palm']); lo, hi = w['down'], w['path']; H[lo:hi + 1] = slerp(np.repeat(H[lo:lo + 1], hi - lo + 1, 0), np.repeat(H[hi:hi + 1], hi - lo + 1, 0), S5(0, 1, np.linspace(0, 1, hi - lo + 1))); d = np.einsum('fij,j->fi', H, HANDLE(rig)); pole = unit(b.way('chest', [-0.80, 0.42, -0.30]) * (1 - r)[:, None] + b.way('chest', [-0.45, 0.60, -0.62]) * r[:, None]); ax = unit(AXIS)
    Wr.settle(rig, a.R, b.p, 'R', at, H, POSE['torch'], FIST, pole, keep=3.0 * (np.eye(3) - np.outer(ax, ax)) + 0.22 * np.outer(ax, ax), smooth=1.5); b.see(); d = np.einsum('fij,j->fi', a.R[:, IX['hand.R']], HANDLE(rig))
    HL = b.hand('L', np.array([0.05, -0.62, -0.78]), np.array([-0.12, 0.70, -0.70])); up = np.sin(np.pi * go) ** 1.2; slip = np.stack([-0.020 * walk['L'] + 0.010 * walk['R'], 0.075 * go, 0.034 * up], 1); wl = b.wrist('L', np.repeat([[0.262, -0.178, a.fl + G.LINE]], N, 0) + slip, HL, 'drape', 'knuckles'); b.arm('L', wl, HL, 1 - go, np.repeat(unit(np.array([0.35, 0.92, -0.1]))[None], N, 0))      # (his elbow goes back, not out: only so can a palm lie on an edge)
    fl = a.fing((0, 'drape'), (1, 'drape')); Wr.relax(rig, a.R, a.pel, 'L', b.tips('L', fl, 'knuckles'), 1 - go, None, fps=FPS, keep=np.array([0.25, 0.8, 0.6]) * (1 - 0.95 * S5(0, 0.6, go))[:, None]); b.see()
    fl, into = over_edge(rig, a.R[:, IX['hand.L']], b.p[:, IX['hand.L']], 'L', POSE['drape'], a.fl + G.LINE, G.EDGE); print('  his resting fingers: into the bench by up to', (1000 * (into * (go < 0.01)[:, None]).max(0)).round(1), 'mm'); free = S5(0.0, 0.7, go)[:, None]; fl = fl * (1 - free) + a.fing((0, 'rest'), (1, 'rest')) * free      # (walking, the arm hangs)
    fr = a.fing((0, 'torch'), (1, 'torch')); read = dict(E['focus'], browInL=-0.4, browInR=-0.3, press=0.5, smileL=0.35, lid=-0.2); T = lambda x: x / FPS
    calm, deep, more, glad, off = (X.vec(x) for x in (CALM, dict(read, press=0.70, squintL=0.45, squintR=0.55), dict(read, press=1.0, squintL=0.75, squintR=0.85, browInL=-0.6, browInR=-0.6), dict(E['small'], browOutL=0.7, browOutR=0.6, smileL=0.7, smileR=0.5, lid=-0.2), dict(CALM, lid=-0.2)))
    m = lambda x, y, w_: x * (1 - w_[:, None]) + y * w_[:, None]; ex = m(m(np.repeat(X.vec(read)[None], N, 0), deep, u), calm, r); ex = m(ex, more, push); ex = m(ex, glad, ov((O + 5, 0.0), (O + 10, 1.0), (O + 13, 0.9), (O + 19, 0.0))); ex = m(ex, off, go); ex[:, X.CI['blinkL']] = ex[:, X.CI['blinkR']] = 0
    fx = np.stack([b.p[:, IX['hand.R']][:, 0] - 0.30, 0 * t - 0.75, a.fl + 0.36 + 0 * t], 1); gz = a.CAM * r[:, None] + fx * (1 - r)[:, None]; hd = b.p[:, IX['head']] + [0, 0, 0.10]
    for s, g in (('L', -1), ('R', 1)):
        gz = gz * (1 - walk[s])[:, None] + (hd + [g * 0.9, -0.75, -0.42]) * walk[s][:, None]
    gz = eyes(a.R[:, IX['head']], hd, gz, ex); res = a.done(fl, fr, ex, gz, hd, 0 * t, 0 * t, 0 * t); c = np.einsum('fij,j->fi', a.R[:, IX['hand.R']], np.array(FIST) @ rig.hands[1].F) + b.p[:, IX['hand.R']]; res['handle'] = np.concatenate([c, d], 1); res['off'] = np.linalg.norm(c - at, axis=1) * G.SIZE
    np.savez(os.path.join(B.D, 'P', 'anim', 'tool_all.npz'), **res); print('TOOL', N, 'pictures; his fist is off where it is sent by', {n: round(float(res['off'][x:x + 12].max()), 1) for n, x in w.items()}, 'px')


if __name__ == '__main__':
    main()
