"""What every act on the page needs: steps, hands that travel from place to place, loose arms, blinks, eyes that go no further than eyes go.

All times are in seconds of the act's own clock `u`; everything has one row per frame."""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import expressions as X
import wrist as Wr
from acts.poses import CHIN_R, POCKET_L
from acts.test_film import HANG, RIM
from clear import *
from walkbase import *
import pose  # noqa: F401  (its hand shapes)

S5 = lambda a, b, x: (lambda w: w ** 3 * (10 - 15 * w + 6 * w * w))(np.clip((x - a) / (b - a), 0, 1))
PX = 560      # pixels to a unit of him, for what is printed


def place(at, yaw, x, y, w):
    """A foot at (x, y, turned by w) of someone who stands at `at` facing `yaw`, on the floor."""
    q = turn(np.array([yaw]))[0] @ [x, y, 0]; return at[0] + q[0], at[1] + q[1], yaw + w


def steps(rig, prints, u, more=None):
    """prints: {side: [(from, to, x, y, yaw[, bow])]}: where each foot is put down, when it is on its way there, and how far it swings out round the
    foot he stands on (to its own right, seen along its way; negative: to its left). more: {side: (heel up, turn)}: what the foot does besides, about its ball.
    Returns {side: (ankle, foot, toe, on)}."""
    r = {}; J = rig.J; fl = rig.floor; N = len(u)
    for s, P in prints.items():
        a, b = J[IX['foot.' + s]], J[IX['toe.' + s]]; fw = unit((b - a) * [1, 1, 0]); heel, ball, tip = a - fw * 0.036, b * 1.0, b + fw * 0.040; heel[2] = ball[2] = tip[2] = fl; xy = np.repeat(np.array(P[0][2:4], float)[None], N, 0); yaw = np.full(N, float(P[0][4])); up = np.zeros(N); air = np.zeros(N); on = np.ones(N, bool)
        for (_, _, x0, y0, w0, *_), (ta, tb, x1, y1, w1, *bow) in zip(P[:-1], P[1:]):
            v = np.clip((u - ta) / (tb - ta), 0, 1); m = S5(0.08, 1.0, v); xy += m[:, None] * [x1 - x0, y1 - y0]; far = np.hypot(x1 - x0, y1 - y0); xy += (np.sin(np.pi * m) ** 1.3 * (bow[0] if bow else 0))[:, None] * (unit(np.array([y1 - y0, x0 - x1])) if far > 1e-4 else np.zeros(2)); yaw += S5(0.0, 0.94, v) * (w1 - w0); on &= ~((v > 0.02) & (v < 0.98)); d = tb - ta
            back = np.dot([x1 - x0, y1 - y0], [np.sin(np.radians(w0)), -np.cos(np.radians(w0))]) < -0.3 * far; peel = ss(ta - 0.16, ta + 0.20 * d, u) * (1 - ss(ta + 0.24 * d, ta + 0.80 * d, u)); land = ss(ta + 0.62 * d, ta + 0.86 * d, u) * (1 - ss(tb - 0.02, tb + (0.20 if back else 0.10), u))
            up += -(8 + 25 * far) * peel - (9 + 20 * far) * land if back else -(15 + 60 * far) * peel + 7.0 * land; air += (0.016 + 0.05 * far) * np.sin(np.pi * np.clip(v * 1.04 - 0.02, 0, 1)) ** 1.5      # (a step back lands on the ball of the foot, the heel comes down after)
        up = gaussian_filter1d(up, 1.9) - (more[s][0] if more and s in more else 0); yaw = yaw + (more[s][1] if more and s in more else 0); air = gaussian_filter1d(air, 1.2); Rf = turn(yaw, up); Rt = turn(yaw, np.where(up < 0, 0.12 * up, up)); lo = np.stack([np.einsum('fij,j->fi', Rf, x - b)[:, 2] for x in (heel, ball)] + [np.einsum('fij,j->fi', Rt, x - b)[:, 2] for x in (tip, ball)], 1).min(1); bp = np.c_[xy, fl - lo + air]; r[s] = (bp - np.einsum('fij,j->fi', Rf, b - a), Rf, Rt, on)
    return r


def ankle(rig, q, s):
    """Where the ankle is over the floor when the ball of foot s stands at q (x, y, yaw)."""
    return np.r_[np.array(q[:2]), 0] - turn(np.array([q[2]]))[0] @ ((rig.J[IX['toe.' + s]] - rig.J[IX['foot.' + s]]) * [1, 1, 0])


def shins(p, n=20):
    """How far apart his shins are, each frame, along their lengths at the closest."""
    k = np.linspace(0, 1, n)[:, None]; a, b = (p[:, None, IX['shin.' + s]] * (1 - k) + p[:, None, IX['foot.' + s]] * k for s in 'LR'); return np.linalg.norm(a[:, :, None] - b[:, None], axis=-1).min((1, 2))


def round_(p, feet, gone, want=0.092, most=0.085):
    """The foot in the air goes round the leg he stands on, by what is missing between the shins while it passes; feet are changed in place, those on the floor stay. gone: {} at first, how far each has gone round so far."""
    miss = np.maximum(want - shins(p), 0); side = p[:, IX['thigh.L']] - p[:, IX['thigh.R']]; side = unit(side * [1, 1, 0]); left = 0.0
    for s, g in (('L', 1), ('R', -1)):
        air = ~feet[s][3]; i = 0
        while i < len(air):
            if not air[i]:
                i += 1; continue
            j = i
            while j < len(air) and air[j]:
                j += 1
            v = (np.arange(i, j) - i + 1) / (j - i + 1); w = np.sin(np.pi * v) ** 1.5; k = w > 0.55; m = min((miss[i:j][k] / w[k]).max() if k.any() else 0.0, most - gone.get((s, i), 0.0)); gone[s, i] = gone.get((s, i), 0.0) + m; left = max(left, m); feet[s][0][i:j] += g * side[i:j] * (m * w)[:, None]; i = j
    return left


def soft(d, most=0.006):
    """No further than `most`, with no corner: a leg that cannot reach does not snap straight."""
    l = np.linalg.norm(d, axis=1, keepdims=True); return d * most * np.tanh(l / most) / np.maximum(l, 1e-9)


def legs(rig, R, pel, feet, knees, poles=None):
    """Legs sent to the feet, and there exactly: a leg that is nearly straight stops a hair short of where it is sent, so it is sent that much further."""
    p = carry(rig, R, pel, feet, knees)
    for s in 'LR':
        an, Rf, Rt, _ = feet[s]; y = np.radians(knees[s]); pole = np.stack([np.sin(y), -np.cos(y), 0 * y + 0.05], 1) if poles is None else poles[s]; goal = an.copy()
        for _ in range(12):
            goal = an + soft(goal - an + an - rig.limb(R, p, s, 'leg', goal, pole, Rf)); p = rig.fk(R, pel)
        R[:, IX['toe.' + s]] = Rt
    return p


class Body:
    """A body in the making: R (turns), pel (hips), p (joints)."""

    def __init__(self, rig, u, R, pel):
        self.rig, self.u, self.R, self.pel, self.N = rig, u, R, pel, len(u); self.zero = np.zeros((self.N, 3)); self.see()

    def see(self):
        self.p = self.rig.fk(self.R, self.pel); return self.p

    def way(self, b, d):
        """A direction (or one per frame) in a part's own frame."""
        d = np.asarray(d, float); return np.einsum('fij,j->fi' if d.ndim == 1 else 'fij,fj->fi', self.R[:, IX[b]], d)

    def on(self, b, q):
        """A place on a part, given where it is as he was modelled."""
        return self.p[:, IX[b]] + self.way(b, np.asarray(q, float) - self.rig.J[IX[b]])

    def hand(self, s, fingers, palm):
        return handturn(self.rig, 'LR'.index(s), np.broadcast_to(fingers, (self.N, 3)), np.broadcast_to(palm, (self.N, 3)))

    def wrist(self, s, at, H, shape, tip=0):
        """Where the wrist is when a fingertip, the knuckles, or a place in the hand (across, along, out of the palm) is at `at`."""
        i = 'LR'.index(s)
        return at - np.einsum('fij,j->fi', H, np.asarray(tip, float) @ self.rig.hands[i].F) if isinstance(tip, tuple) else wristfor(self.rig, i, at, H, POSE[shape], tip)

    def pocket(self, s='L', clear=(0.0, 0.0, 0.0)):
        """His fingers in the pocket, and over it: ((wrist, turn), (wrist, turn)). clear: how much further out, forward and up he holds the hand over it, to pass his sweater."""
        pv = lambda d: self.way('pelvis', d); m = np.array([1.0 if s == 'L' else -1.0, 1, 1]); in_ = self.p[:, 0] + pv(np.array(POCKET_L['at']) * m - self.rig.J[0]); HP = self.hand(s, pv(np.array(POCKET_L['fingers']) * m), pv(np.array(POCKET_L['palm']) * m)); wp = self.wrist(s, in_, HP, 'inpocket', 'knuckles')
        HQ = self.hand(s, pv(np.array([-0.02, -0.22, -0.97]) * m), pv(np.array([-0.95, 0.30, 0.05]) * m)); wq = self.wrist(s, in_ - pv(np.array([-0.24, -0.10, -0.96]) * m) * 0.092 + pv(np.array([0.006 + clear[0], -0.006 - clear[1], clear[2]]) * m), HQ, 'inpocket', 'knuckles'); return (wp, HP), (wq, HQ)

    def path(self, ks):
        """[(moment, points per frame, turns per frame, bow)]: from each to the next, resting at each. (from, to) as the moment: under way only then."""
        q, h = ks[0][1].copy(), ks[0][2].copy(); end = lambda k: k[0] if np.ndim(k[0]) == 0 else k[0][1]
        for k0, k1 in zip(ks[:-1], ks[1:]):
            a, b = (end(k0), k1[0]) if np.ndim(k1[0]) == 0 else k1[0]; w = S5(a, b, self.u); q = q * (1 - w[:, None]) + k1[1] * w[:, None] + np.sin(np.pi * w)[:, None] * k1[3]; h = slerp(h, k1[2], w)
        return q, h

    def out(self, s):
        """The way his elbow points now."""
        p = self.p; return unit(p[:, IX['loarm.' + s]] - (p[:, IX['uparm.' + s]] + p[:, IX['hand.' + s]]) / 2)

    def arm(self, s, at, H, w, pole):
        Q = self.R.copy(); pp = self.rig.fk(Q, self.pel); self.rig.limb(Q, pp, s, 'arm', at, unit(pole), H)
        for b in ('uparm', 'loarm', 'hand'):
            self.R[:, IX[b + '.' + s]] = slerp(self.R[:, IX[b + '.' + s]], Q[:, IX[b + '.' + s]], w)
        return self.see()

    def tips(self, s, fingers, f):
        """What of hand s must stay where it is, from the wrist, as the hand is at rest."""
        i = 'LR'.index(s); h = self.rig.hands[i]; J = self.rig.J[IX['hand.' + s]]
        if isinstance(f, tuple):
            return np.repeat((np.asarray(f, float) @ h.F)[None], self.N, 0)
        if f == 'knuckles':
            return np.repeat(((h.wr + (0.5 * (h.fing[1]['k'] + h.fing[2]['k'])) @ h.F * h.s) - J)[None], self.N, 0)
        return np.stack([h.tip(fingers[k], f)[0] - J for k in range(self.N)])

    def give(self, look, s, what, window, fingers, room=0.004, fps=30, on=1.0):
        """A hand gives way to his clothes. on (F): 0 where it must stay exactly where it is."""
        off = clear(self.rig, look, self.R, self.pel, s, fingers, what, window, room) * (on if np.ndim(on) == 0 else on[:, None]); i = IX['hand.' + s]; w = ss(0.02, 0.60, gaussian_filter1d(maximum_filter1d((np.linalg.norm(off, axis=1) > 1e-4).astype(float), 25), 6.0, mode='nearest')); print('  hand', s, 'gives way to the', what, 'by up to %.1f px' % (np.linalg.norm(off, axis=1).max() * PX)); self.arm(s, self.p[:, i] + off, self.R[:, i].copy(), w, self.out(s))

    def wrists(self):
        for s in 'LR':
            a = Wr.angles(self.rig, self.R, self.p, s); o = Wr.over(a).max(1); print('  wrist', s, 'bend %+.0f..%+.0f tilt %+.0f..%+.0f twist %+.0f..%+.0f' % tuple(v for k in range(3) for v in (a[:, k].min(), a[:, k].max())), ' past a limit in %d frames%s' % ((o > 0.5).sum(), ', most %.0f deg at %.2f s' % (o.max(), self.u[o.argmax()]) if (o > 0.5).any() else ''))


def loose(b, cY, cU, cT, sh=None, hang=(3.5, 12.0), only='LR', most=None, back=0.0, even=None):
    """Arms that hang, and trail the turns of the chest (hang: how far forward, the elbow's bend and, if given, how far out; back: his shoulders drawn back, degrees; most: degrees a second they answer to; a quick turn would throw them out; even: makes what is smoothed over time the same at every step, see gait.evened)."""
    even = even or (lambda x: x); spin = follow(np.gradient(cY) * 30, 1 / 30, 1.9, 0.65); spin = spin if most is None else most * np.tanh(spin / most); wide = hang[2] if len(hang) > 2 else 0.0; late = even(follow(spin, 1 / 30, 2.4, 0.75)); spin = even(spin); lean = turn(cY, 0.25 * cU, 0.35 * cT); t0 = 0 * cY
    for s in only:
        g = 1 if s == 'L' else -1; b.R[:, IX['clav.' + s]] = b.R[:, IX['chest']] @ turn(t0 + g * back, 0, -g * (t0 if sh is None else sh[s])); b.R[:, IX['uparm.' + s]] = lean @ turn(t0, hang[0] - g * 0.085 * spin, -g * (1.5 + wide + 0.030 * np.abs(spin))); b.R[:, IX['loarm.' + s]] = b.R[:, IX['uparm.' + s]] @ turn(t0, hang[1] + 0.07 * np.abs(late), 0); b.R[:, IX['hand.' + s]] = b.R[:, IX['loarm.' + s]] @ turn(t0, 5.0, 0)


def blinks(u, at):
    """at: [(moment, how long: 1 is usual)]"""
    bl = np.zeros(len(u))
    for b, long in at:
        d = u - b; bl = np.maximum(bl, np.where(d < 0, ss(-0.085, -0.005, d), 1 - ss(0.035 * long, 0.19 * long, d)))
    return bl


def darts(u, seed=4, start=-1.0):
    """The small jumps of eyes that look into yours."""
    d = np.zeros((len(u), 3)); g = np.random.default_rng(seed); at = np.cumsum(np.r_[start, g.uniform(0.5, 1.3, 60)])
    for a, b in zip(at[:-1], at[1:]):
        d[(u >= a) & (u < b)] = g.normal(0, 1, 3) * [0.045, 0.045, 0.030]
    return d


def eyes(head, hd, gaze, face, most=27.0):
    """Eyes go no further than eyes go, and the lids go with them. Changes `face`; returns where he looks."""
    v = np.einsum('fji,fj->fi', head, gaze - hd); r = np.linalg.norm(v, axis=1); off = np.degrees(np.arccos(np.clip(-v[:, 1] / r, -1, 1))); m = most * np.tanh(off / most); k = np.sin(np.radians(m)) / np.maximum(np.sin(np.radians(off)), 1e-6); v = np.stack([v[:, 0] / r * k, -np.cos(np.radians(m)), v[:, 2] / r * k], 1)
    gaze = np.where((off > 3)[:, None], hd + np.einsum('fij,fj->fi', head, v) * r[:, None], gaze); g = np.einsum('fji,fj->fi', head, gaze - hd); face[:, X.CI['lid']] += np.clip(np.degrees(np.arctan2(g[:, 2], np.hypot(g[:, 0], g[:, 1]))) / 28, -1, 0.6); return gaze


class Clip(Body):
    """A short piece that starts from one frame of an act and comes back to it exactly."""

    def __init__(self, rig, act, frame, long, fps=30):
        d = act; N = round(long * fps) + 1; u = np.arange(N) / fps; self.T = u[-1]; per = [k for k in d.files if np.ndim(d[k]) and len(d[k]) == len(d['R'])]; self.o = {k: np.repeat(d[k][frame:frame + 1], N, 0) for k in per}; self.one = {k: d[k] for k in d.files if k not in per}
        super().__init__(rig, u, self.o['R'].copy(), self.o['root'].copy()); self.R0, self.p0 = self.R.copy(), self.p.copy()

    def k(self, *a):
        """Values that are nothing at both ends."""
        return keys(self.u, (0, 0.0), *a, (self.T, 0.0))

    def ends(self, long=0.3):
        """1 at both ends, 0 between."""
        return 1 - ss(0, long, self.u) * (1 - ss(self.T - long, self.T, self.u))

    def move(self, chest, head, down, over, sh, held='L', feet=None):
        """What the body does on top of how it stands. chest, head: (yaw, up, tilt); down, over: his weight; sh: {side: shoulder up}; held: hands that stay where they are (in a pocket).
        feet: from steps(), when one of them goes somewhere."""
        R, R0, p0, t = self.R, self.R0, self.p0, self.u; ch, hd, ws = IX['chest'], IX['head'], IX['waist']; Tp = lambda x: np.swapaxes(x, 1, 2); C, H = turn(*chest), turn(*head); Pv = turn(0.25 * chest[0], 0.15 * chest[1], 0.2 * chest[2]) @ R0[:, 0]
        self.pel = self.o['root'] + np.stack([over[0], over[1], down], 1); Rc, Rh = C @ R0[:, ch], H @ R0[:, hd]; R[:, 0] = Pv; R[:, ch] = Rc; R[:, hd] = Rh; R[:, ws] = half(Pv, Rc, 0.5) @ Tp(half(R0[:, 0], R0[:, ch], 0.5)) @ R0[:, ws]; R[:, IX['neck']] = half(Rc, Rh, 0.45) @ Tp(half(R0[:, ch], R0[:, hd], 0.45)) @ R0[:, IX['neck']]
        for s, g in (('L', 1), ('R', -1)):
            R[:, IX['clav.' + s]] = C @ R0[:, IX['clav.' + s]] @ turn(0 * t, 0, -g * sh[s])
            for b in ('uparm.', 'loarm.', 'hand.'):
                R[:, IX[b + s]] = C @ R0[:, IX[b + s]]
        feet = feet or {}; at = {s: feet.get(s, (p0[:, IX['foot.' + s]], R0[:, IX['foot.' + s]], R0[:, IX['toe.' + s]], np.ones(self.N, bool))) for s in 'LR'}
        if feet:      # as high as the legs allow, all the way
            z = tall(self.rig, R, self.pel, at, {s: at[s][3] for s in 'LR'}, 0.9955, 30); self.pel[:, 2] += z - z[0] * (1 - ss(0, self.T, t)) - z[-1] * ss(0, self.T, t)
        p = self.see()
        for s in 'LR':      # the feet stay where they are, or go where they are sent
            a, m, e0 = (p0[:, IX[b + '.' + s]] for b in ('thigh', 'shin', 'foot')); e, Rf, Rt, _ = at[s]; e = e + (e0[:1] - e[:1]) * self.ends(0.4)[:, None]; goal = e.copy(); pole = unit(m - (a + e0) / 2)
            for _ in range(12):
                goal = e + soft(goal - e + e - self.rig.limb(R, p, s, 'leg', goal, pole, Rf)); p = self.rig.fk(R, self.pel)
            R[:, IX['toe.' + s]] = Rt; w = self.ends(0.4)
            for b in ('thigh.', 'shin.', 'foot.', 'toe.'):      # (at both ends exactly as he stood)
                R[:, IX[b + s]] = slerp(R[:, IX[b + s]], R0[:, IX[b + s]], w)
        self.see()
        for s in held:
            self.stay(s, 'pelvis')

    def stay(self, s, part):
        """Hand s goes with a part of him: his hips when it is in a pocket, his head when it is on his beard."""
        j, b = IX['hand.' + s], IX[part]; M = self.R[:, b] @ np.swapaxes(self.R0[:, b], 1, 2); at = self.p[:, b] + np.einsum('fij,fj->fi', M, self.p0[:, j] - self.p0[:, b]); q = self.p0; e0 = unit(q[:, IX['loarm.' + s]] - (q[:, IX['uparm.' + s]] + q[:, j]) / 2); self.arm(s, at, M @ self.R0[:, j], np.ones(self.N), e0)

    def ease(self, s, touch, held, keep=(0.8, 0.8, 0.8)):
        """The wrist shares its turn with the arm, but both ends stay as they were."""
        was = self.R.copy(); Wr.relax(self.rig, self.R, self.pel, s, touch, np.clip(held, 0, 1), None, fps=30, keep=keep); w = 1 - ss(0.12, 0.30, self.u) * (1 - ss(self.T - 0.45, self.T - 0.15, self.u))
        for b in ('uparm.', 'loarm.', 'hand.'):
            self.R[:, IX[b + s]] = slerp(self.R[:, IX[b + s]], was[:, IX[b + s]], w)
        self.see()

    def face(self, words, bl, gaze_):
        """words: [(moment, expression or None for how he looked, how slowly)]. gaze_: where he looks (already without the ends)."""
        t, T1 = self.u, self.T; o = self.o; rest = o['face'][0]; hd = IX['head']; full = lambda e: X.vec(X.E[e]) if isinstance(e, str) else rest if e is None else X.vec(e); ks = [(a, {c: float(full(e)[X.CI[c]]) for c in X.CH if c not in ('blinkL', 'blinkR', 'lid')}, *r) for a, e, *r in words]; ex = acting(t, *ks, living=0.0)
        hh = self.p[:, hd] + [0, 0, 0.10]; g0 = o['gaze'] + 0.0; w = self.ends(0.25)[:, None]; gaze = gaze_ * (1 - w) + g0 * w; probe = np.zeros((self.N, len(X.CI))); gaze = eyes(self.R[:, hd], hh, gaze, probe); base = np.zeros((self.N, len(X.CI))); eyes(self.R0[:, hd], self.p0[:, hd] + [0, 0, 0.10], g0, base); lid = X.CI['lid']; ex[:, lid] = rest[lid] + probe[:, lid] - base[:, lid]; ex[:, X.CI['blinkL']] = bl; ex[:, X.CI['blinkR']] = bl
        e = (1 - ss(0, 0.12, t) * (1 - ss(T1 - 0.4, T1 - 0.05, t)))[:, None]; keep = ex[:, [X.CI['blinkL'], X.CI['blinkR']]].copy(); ex = ex * (1 - e) + rest * e; ex[:, [X.CI['blinkL'], X.CI['blinkR']]] = keep; return ex, gaze, hh

    def done(self, name, **more):
        R0, p0, R, p = self.R0, self.p0, self.R, self.p; o = dict(self.o); o.update(R=R, root=self.pel, joints=p, **more); o.update(self.one); rest = self.o['face'][0]
        jump = max(np.degrees(np.arccos(np.clip((np.trace(np.swapaxes(R[k], 1, 2) @ R0[0], axis1=1, axis2=2) - 1) / 2, -1, 1))).max() for k in (0, -1)); print('  %s: from that frame and back to it %.3f deg, %.2f px, face %.3f' % (name, jump, max(np.abs(p[k] - p0[0]).max() for k in (0, -1)) * PX, max(np.abs(more['face'][k] - rest).max() for k in (0, -1)))); return o
