"""How he walks: his heel comes down first, the knee gives as his weight arrives, he goes over a leg that is nearly straight, and pushes off from his toes.

strides   what each foot does, from its prints (as moves.steps, which is for shifting about where he stands)
ride      how high his hips are: as high as the leg he stands on, at the bend its knee has at that moment
carriage  what his hips, chest and arms do meanwhile, as recorded from men who walk briskly. A step is 0.8 of a leg or more: short quick ones look unsure of themselves"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from acts.moves import *

STRIKE, PUSH = 20.0, 62.0      # how far his toes are up as his heel lands, and his heel as his toes leave, at a full stride (degrees)
KNEE = ((-0.6, 7.0), (0.0, 6.0), (0.24, 14.0), (0.55, 6.0), (0.85, 4.0), (1.05, 8.0), (1.4, 14.0), (3.0, 14.0))      # the bend of the knee he stands on, by steps since that foot landed
STAND = 9.0      # ... and when he only stands
# Three brisk walks (Carnegie Mellon's recordings 08_02, 08_05, 07_01), averaged over two steps: 0 as his left heel lands, pi as his right does. (mean, (harmonic, cosine, sine), ...), degrees
CYCLE = dict(hipY=(0.0, (1, 6.62, 4.05), (3, 0.92, -0.44)), hipT=(0.0, (1, -5.17, 1.82), (3, -1.20, -0.50)), chY=(0.0, (1, -4.21, -0.95), (3, 0.62, -0.81)), chT=(0.0, (1, -1.26, -3.61), (3, 0.60, -0.25)),
             arm=(-1.5, (1, -32.88, -7.59), (2, 0.96, -1.09), (3, -1.58, -0.98)), elbow=(27.7, (1, -16.28, -9.84), (2, 1.53, 2.81), (3, 2.15, 0.94)), out=(1.6, (1, -6.97, -4.66)))
TOP = 0.499      # his hips are never higher over the floor than this: he turns on the ball of a foot without going up on it


def cycle(name, ph):
    m, *h = CYCLE[name]; return m + sum(c * np.cos(k * ph) + d * np.sin(k * ph) for k, c, d in h)


def carriage(ph, w=1.0):
    """ph: as in CYCLE. What to add to the way he goes, times w: hips and chest (yaw, tilt), against each other, and each arm (how far forward, bend of the elbow on top of the 24 degrees it was modelled with, how far out), w = 0: hanging."""
    side = {s: (w * 0.82 * cycle('arm', ph + o), 12.0 * (1 - w) + w * (0.88 * cycle('elbow', ph + o) - 21.0), w * (1.5 + 0.45 * cycle('out', ph + o))) for s, o in (('L', 0.0), ('R', np.pi))}
    return dict(pY=-w * cycle('hipY', ph), pT=-w * 0.80 * cycle('hipT', ph), cY=-w * 1.35 * cycle('chY', ph), cT=-w * 0.75 * cycle('chT', ph), arms=side)


def full(P0, P1):
    """How much of a full stride it is from one print to the next, and whether he goes forward in it."""
    d = np.array(P1[2:4]) - P0[2:4]; far = np.hypot(*d); th = np.radians(0.5 * (P0[4] + P1[4])); return min(far / 0.62, 1.0), far > 1e-4 and d @ [np.sin(th), -np.cos(th)] > -0.2 * far


def strides(rig, prints, u, beat, more=None):
    """prints, more: as moves.steps. beat: seconds from one landing to the next."""
    r = {}; J = rig.J; fl = rig.floor; N = len(u)
    for s, P in prints.items():
        a, b = J[IX['foot.' + s]], J[IX['toe.' + s]]; fw = unit((b - a) * [1, 1, 0]); heel, ball, tip = a - fw * 0.036, b * 1.0, b + fw * 0.040; heel[2] = ball[2] = tip[2] = fl; foot = np.linalg.norm(ball - heel)
        xy = np.repeat(np.array(P[0][2:4], float)[None], N, 0); yaw = np.full(N, float(P[0][4])); up = np.zeros(N); air = np.zeros(N); on = np.ones(N, bool)
        for p0, p1 in zip(P[:-1], P[1:]):
            ta, tb = p1[:2]; bow = p1[5] if len(p1) > 5 else 0; d = tb - ta; v = np.clip((u - ta) / d, 0, 1); q, ahead = full(p0, p1); D = np.array(p1[2:4]) - p0[2:4]; far = np.hypot(*D)
            m = ss(0.0, 1.0, v ** 0.94); xy += m[:, None] * D + (np.sin(np.pi * m) ** 1.3 * bow)[:, None] * (unit(np.array([D[1], -D[0]])) if far > 1e-4 else np.zeros(2)); yaw += S5(0.04, 0.92, v) * (p1[4] - p0[4]); on &= ~((v > 0.02) & (v < 0.985))
            k = np.clip((u - ta + 0.62 * beat) / (0.68 * beat), 0, 1); peel = (k * k * (3 - 2 * k)) ** 1.35 * (1 - ss(ta + 0.16 * d, ta + 0.82 * d, u))      # (the heel comes up slowly, then all at once; in the air the foot levels out)
            up -= (12 + (PUSH - 12) * q) * peel
            if ahead:
                up += STRIKE * q * ss(ta + 0.50 * d, ta + 0.90 * d, u) * (1 - ss(tb + 0.02 * beat, tb + 0.24 * beat, u))
            air += (0.010 + 0.010 * q) * np.sin(np.pi * v) ** 1.4
        up = gaussian_filter1d(up, 0.9); air = gaussian_filter1d(air, 0.9)
        if more and s in more:
            up = up - more[s][0]; yaw = yaw + more[s][1]
        w = np.radians(yaw); way = np.stack([np.sin(w), -np.cos(w)], 1); xy = xy - way * (foot * (1 - np.cos(np.radians(np.maximum(up, 0)))))[:, None]      # (it rolls down about its heel, not its ball)
        Rf = turn(yaw, up); Rt = turn(yaw, np.where(up < 0, 0.12 * up, up)); lo = np.stack([np.einsum('fij,j->fi', Rf, x - b)[:, 2] for x in (heel, ball)] + [np.einsum('fij,j->fi', Rt, x - b)[:, 2] for x in (tip, ball)], 1).min(1); bp = np.c_[xy, fl + air - lo]
        r[s] = (bp + np.einsum('fij,j->fi', Rf, a - b), Rf, Rt, on)
    return r


def evened(f3, b, f0):
    """x (F, ...) -> the same, but from picture f3, where he is under way, to f0, where he begins to stop, every two steps (of b pictures) are alike, and what comes before and after goes
    over into them. Then the way out, any number of steps and a stop can be put together as the page needs them. Which two: those a round after f3."""
    i = np.arange(f0 - f3 + 1); r = 2 * b

    def f(x):
        x = np.asarray(x, float); at = f3 + r; o = np.ones((1,) * (x.ndim - 1)); turn_ = ((i % r) / r)[(...,) + (None,) * (x.ndim - 1)]; same = x[at + i % r] - (x[at + r] - x[at]) * turn_ * o; y = x.copy(); fr = np.arange(len(x))
        y[:f3] += np.multiply.outer(1 - S5(0, 15, f3 - fr[:f3]), same[0] - x[f3]); y[f0 + 1:] += np.multiply.outer(1 - S5(0, 15, fr[f0 + 1:] - f0), same[-1] - x[f0]); y[f3:f0 + 1] = same; return y
    return f


def ride(rig, R, pel, feet, prints, u, beat):
    """The hips' height for each picture (z)."""
    p = rig.fk(R, pel); Z, Wt, most = {}, {}, {}
    for s in 'LR':
        l1, l2 = rig.len['shin.' + s], rig.len['foot.' + s]; P = prints[s]; k = np.full(len(u), STAND); w = np.ones(len(u))
        for i, p1 in enumerate(P[1:]):
            q, ahead = full(P[i], p1); ta, tb = p1[:2]; x = (u - tb) / beat; end = P[i + 2][0] if i + 2 < len(P) else 1e9; c = np.interp(x, *zip(*KNEE)); c = STAND + (c - STAND) * q * (1 if ahead else 0.5); j = u > 0.5 * (ta + tb); k = np.where(j, c, k)
            w *= 1 - ss(ta - 0.24 * beat, ta - 0.02 * beat, u) * (1 - ss(tb - 0.03 * beat, tb + 0.22 * beat, u))      # (his weight has left it before it does)
        k = gaussian_filter1d(k, 1.0); d = np.sqrt(l1 ** 2 + l2 ** 2 + 2 * l1 * l2 * np.cos(np.radians(k))); h = p[:, IX['thigh.' + s]]; a = feet[s][0]; e = ((h - a)[:, :2] ** 2).sum(1); off = a[:, 2] - (h[:, 2] - pel[:, 2])
        Z[s] = off + np.sqrt(np.maximum(d ** 2 - e, 0.04 * d ** 2)); Wt[s] = w + 1e-4; most[s] = off + np.sqrt(np.maximum((0.9975 * (l1 + l2)) ** 2 - e, 0.04 * d ** 2))
    z = gaussian_filter1d((Z['L'] * Wt['L'] + Z['R'] * Wt['R']) / (Wt['L'] + Wt['R']), 1.3, mode='nearest')
    over = np.max([np.where(feet[s][3], z - most[s], 0) for s in 'LR'], 0); over = np.maximum(over, 0)      # (never higher than a foot on the floor lets him)
    z = z - gaussian_filter1d(maximum_filter1d(over, 5), 1.4, mode='nearest'); top = rig.floor + TOP; return top - 0.004 * np.logaddexp(0, (top - z) / 0.004)
