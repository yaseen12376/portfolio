"""The collection: he goes round the jars.

  python acts/shelf.py [--quick] [name ...]      writes build/3d/character/P/anim/shelf_<name>.npz

He waits in the gap between two jars, on one leg, a hand in his pocket, looking into the one at his right on the page (R) or at its left (L). Everything here begins and ends in one of
the two, exactly, so the page can play it in any order (src/sections/shelf-cameo.js):

restR restL   he stands and breathes, his eyes go over the jar
turn          from L, past you, to R: his feet stay, his weight goes over (backwards: from R to L)
youR youL     he looks round at you"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from acts import shelf_set as G
from acts.case import CALM, CLEAR, Act
from acts.gait import carriage, evened, ride, strides
from acts.moves import *
from acts.poses import CHIN_R
from scipy.interpolate import CubicSpline
from scipy.spatial.transform import Rotation as rot

FPS = 30
E = X.E
FEET = dict(L=(0.100, -0.014, 22.0), R=(-0.100, 0.014, -20.0))      # open to both jars: he turns over them
W = dict(      # how he stands, facing either: hips (x, y), then turns (round to his left +, up +, to one side) of hips, chest and head
    R=dict(pel=(-0.052, 0.012), pY=16.0, pU=-0.5, pT=4.8, cY=27.0, cU=-3.0, cT=-4.4, hY=44.0, hU=-17.0, hT=-3.0),
    L=dict(pel=(0.052, 0.002), pY=-16.0, pU=-0.5, pT=-4.8, cY=-27.0, cU=-3.0, cT=4.4, hY=-44.0, hU=-17.0, hT=3.0))
LOOK = dict(R=np.array([0.66, -0.20, 0.42]), L=np.array([-0.66, -0.20, 0.42]))      # what he looks at, over the floor
MILD = dict(E['small'], smileL=0.38, smileR=0.32, browOutL=0.15, browOutR=0.15)


def swap(t, a, b, u):
    """From facing a to facing b as u goes 0..1, one part of him after another: his eyes and head first, his weight, his chest, his hips."""
    A_, B_ = W[a], W[b]; late = lambda d: S5(d, 1.0 - 0.22 + d, u) if isinstance(u, np.ndarray) else u; f = lambda n, d: A_[n] + (B_[n] - A_[n]) * late(d)
    return dict(pel=np.array(A_['pel'])[None] + (np.array(B_['pel']) - A_['pel'])[None] * late(0.10)[:, None], **{n: f(n, d) for n, d in dict(pY=0.14, pU=0.14, pT=0.12, cY=0.08, cU=0.08, cT=0.10, hY=0.0, hU=0.0, hT=0.04).items()})


class Shelf(Act):
    """A piece at the shelf: how he stands, plus what is told over it (all 0 at both ends)."""

    def __init__(self, rig, long, base, prints=None, own=True):
        P = dict(L=[(0, 0, *FEET['L'])], R=[(0, 0, *FEET['R'])]) if prints is None else prints; super().__init__(rig, long, P, G.camera, G.LENS); self.q = {n: (np.repeat(np.array(v, float)[None], self.N, 0) if n == 'pel' else np.full(self.N, float(v))) for n, v in W[base].items()} if isinstance(base, str) else base; self.base = base
        self.win = self.win if own else 0 * self.win

    def pose(self, down=0.0, sh=(1.0, 1.0), swing=None, **more):
        """more: name = [(moment, by how much), ...], over how he stands."""
        q = {n: v + (np.stack([self.k(*[(a, b[i]) for a, b in more[n]]) for i in (0, 1)], 1) if n == 'pel' else self.k(*more[n])) if n in more else v for n, v in self.q.items()}; pel = np.concatenate([q['pel'], np.zeros((self.N, 1))], 1); d = self.k(*down) if isinstance(down, list) else np.zeros(self.N) + down
        self.body(pel, d, q['pY'], q['pU'], q['pT'], q['cY'], q['cU'], q['cT'], q['hY'], q['hU'], q['hT']); self.hang = self.arms(dict(L=1.6 * (self.br - 0.5) + sh[0], R=1.6 * (self.br - 0.5) + sh[1]), swing); return self.b

    def rest_arms(self, fl=None, fr=None):
        """His left in his pocket, his right loose at his side."""
        b, N = self.b, self.N; fl = self.fing((0, 'inpocket'), (1, 'inpocket')) if fl is None else fl; fr = self.fing((0, 'rest'), (1, 'rest')) if fr is None else fr
        (wp, HP), _ = b.pocket('L'); b.arm('L', wp, HP, np.ones(N), unit(b.way('chest', [0.72, 0.25, -0.55]))); Wr.relax(self.rig, self.R, self.pel, 'L', b.tips('L', fl, 'knuckles'), np.ones(N), 0 * self.t, fps=FPS); b.see(); return fl, fr

    def finish(self, fl, fr, ex, blink, first, *at, slide=None, pocketL=None, **more):
        ex[:, X.CI['blinkL']] = ex[:, X.CI['blinkR']] = blinks(self.t, blink); fl_ = np.array([0, 0, self.fl]); us = self.CAM + darts(self.t, 5, 0.6) * self.win[:, None]; spot = lambda q: us if isinstance(q, str) else np.asarray(q, float) + fl_
        gz, hd = self.gaze(ex, spot(first), *[(m, spot(q)) for m, q in at]); return self.done(fl, fr, ex, gz, hd, 0 * self.t if slide is None else slide, 0 * self.t + 1 if pocketL is None else pocketL, 0 * self.t, **more)


def rest(rig, look, s='R', long=5.0):
    """He stands there: breathes, shifts, looks from one thing in the jar to another."""
    a = Shelf(rig, long, s); g = 1 if s == 'R' else -1; o = lambda *v: [(0, 0.0), *v, (long, 0.0)]
    a.pose(hY=o((0.9, 0.0), (1.5, -3.0 * g), (3.0, -3.0 * g), (3.7, 1.5 * g), (4.3, 0.0)), hU=o((0.9, 0.0), (1.5, 2.6), (3.0, 2.6), (3.7, -1.2), (4.3, 0.0)), hT=o((1.2, 0.0), (2.2, 1.2 * g), (3.4, 0.0)), pT=o((1.6, 0.0), (2.6, 0.7 * g), (4.0, 0.0)))
    fl, fr = a.rest_arms(); ex = acting(a.t, (0, MILD), (1.3, dict(MILD, browOutL=0.4, browOutR=0.35, smileL=0.45)), (3.1, MILD)); p = LOOK[s]
    return a.finish(fl, fr, ex, ((1.36, 1.0), (4.0, 0.95)), p, (1.30, p + [-0.08 * g, 0.0, 0.14]), (2.3, p + [0.05 * g, 0.0, 0.10]), (3.42, p + [0.02 * g, 0, -0.10]), (4.1, p))


def turn_(rig, look, long=1.6):
    """From the jar on the left to the one on the right."""
    t = np.arange(round(long * FPS) + 1) / FPS; u = t / long; a = Shelf(rig, long, swap(t, 'L', 'R', u), own=False); o = lambda *v: [(0, 0.0), *v, (long, 0.0)]
    a.pose(down=o((0.36, -0.003), (0.80, -0.010), (1.30, 0.0)), hU=o((0.30, 3.0), (0.80, 9.0), (1.28, 2.0)), cU=o((0.8, 2.0),)); fl, fr = a.rest_arms(); ex = acting(t, (0, MILD), (0.28, dict(E['warm'])), (1.0, MILD)); p, q = LOOK['L'], LOOK['R']
    return a.finish(fl, fr, ex, ((0.26, 1.0),), p, (0.10, 'us'), (0.86, q))


def you(rig, look, s='R', long=2.6):
    """He looks round at you, glad to have company, and back into the jar."""
    a = Shelf(rig, long, s, own=False); g = 1 if s == 'R' else -1; o = lambda *v: [(0, 0.0), *v, (long, 0.0)]; T0, T1 = 0.10, 1.66
    a.pose(hY=o((T0, 0.0), (T0 + 0.56, -35.0 * g), (T1, -35.0 * g), (T1 + 0.64, 0.0)), hU=o((T0, 0.0), (T0 + 0.28, 11.0), (T0 + 0.60, 16.0), (0.98, 16.0), (1.14, 13.4), (1.34, 16.0), (T1, 16.0), (T1 + 0.60, 0.0)), hT=o((T0, 0.0), (T0 + 0.60, 6.0 * g), (T1, 6.0 * g), (T1 + 0.60, 0.0)),
           cY=o((T0 + 0.12, 0.0), (T0 + 0.80, -9.0 * g), (T1 + 0.05, -9.0 * g), (T1 + 0.75, 0.0)), cU=o((T0 + 0.1, 0.0), (T0 + 0.8, 1.6), (T1, 1.6), (T1 + 0.7, 0.0)), pY=o((T0 + 0.2, 0.0), (T0 + 0.9, -3.0 * g), (T1 + 0.1, -3.0 * g), (T1 + 0.8, 0.0)))
    fl, fr = a.rest_arms(); ex = acting(a.t, (0, MILD), (0.30, 'warm'), (0.92, dict(E['warm'], browOutL=0.5, browOutR=0.45)), (T1 + 0.05, MILD)); return a.finish(fl, fr, ex, ((T0 + 0.10, 1.0), (T1 + 0.08, 1.0)), LOOK[s], (T0, 'us'), (T1, LOOK[s]))


# ── what he does at each jar ──
# <id>: into it (0..cut) and once through it (cut..end), which ends as it began; the page plays the first part backwards to let go.
def hold(b, s, d, shape, tip=None, of='chest'):
    """A hand held at a place on him (as poses.py has it: his wrist there, or `tip` of the hand): its wrist, its turn and where the elbow points."""
    v = lambda x: b.way(of, x); H = b.hand(s, v(d['fingers']), v(d['palm'])); at = b.on(of, d['at']); return at if tip is None else b.wrist(s, at, H, shape, tip), H, b.way('chest', d['elbow'])


class At(Shelf):
    """At a jar: `cut` seconds to get into it, and then once through what he does."""
    stays = True      # (it ends as it was at `cut`, not at rest)


    def __init__(self, rig, long, cut, base, breaths=1, step=None):
        super().__init__(rig, long, base, None if step is None else {s: [(0, 0, *FEET[s]), *step.get(s, [])] for s in 'LR'}, own=False); self.cut = cut; u = np.clip((self.t - cut) / (long - cut), 0, 1); self.br = 0.5 + 0.5 * np.sin(2 * np.pi * breaths * u); self.g = 1 if base == 'R' else -1; self.look = None

    def go(self, to, *more):
        """[(moment, value)] over how he stands: nothing at first, `to` from the cut on and at the end, and `more` between."""
        return [(0, 0.0), (0.08, 0.0), (self.cut - 0.12, to), (self.cut, to), *[(self.cut + a, to + v) for a, v in more], (self.T, to)]

    def reach(self, s, look, f, ks, w, tip, touch, elbow, away=None, other=None):
        """Hand s goes where ks says ([(when, wrist, turn, bow)], from where it hangs, or out of his pocket); touch: when `tip` of it is on something; elbow: where that points
        (one direction, or one a frame). The other hand stays where it was. Prints how far it falls short, in px of the page."""
        b, N, rig = self.b, self.N, self.rig; o = 'LR'['RL'.index(s)]; k0 = [(0, *self.hang[s], b.zero)]; pk = unit(b.way('chest', [0.72, 0.25, -0.55]))
        if s == 'L':
            (wp, HP), (wq, HQ) = b.pocket('L'); k0 = [(0, wp, HP, b.zero), ((0.06, 0.38), wq, HQ, b.zero)]; u = ss(0.34, 0.86, self.t)[:, None]; elbow = pk * (1 - u) + unit(np.broadcast_to(np.asarray(elbow, float), (N, 3))) * u; w = np.ones(N)
        else:
            (wp, HP), _ = b.pocket('L'); b.arm('L', wp, HP, np.ones(N), pk); Wr.relax(rig, self.R, self.pel, 'L', b.tips('L', other, 'knuckles'), np.ones(N), 0 * self.t, fps=FPS)
        q, h = b.path(k0 + ks); b.arm(s, q, h, w, elbow); miss = np.linalg.norm(b.p[:, IX['hand.' + s]] - q, axis=1) * (np.asarray(w) > 0.99) * (touch > 0.5) * G.SIZE; print('  reach %s: %.1f px short at %.2f s' % (s, miss.max(), self.t[miss.argmax()]))
        hold_ = np.clip(1 - ss(0.20, 0.40, self.t) + touch, 0, 1) if s == 'L' else touch; T = b.tips(s, f, tip); T = np.where((self.t > 0.5)[:, None], T, b.tips('L', f, 'knuckles')) if s == 'L' else T; Wr.relax(rig, self.R, self.pel, s, T, hold_, 0 * self.t, fps=FPS); b.see()
        fl, fr = (f, other) if s == 'L' else (other, f)
        self.away(self.look, fl, fr, (s, 'body', away or (0.2, self.T), 0.003)) if self.look is not None else None; return fl, fr

    def end(self, fl, fr, ex, blink, first, *at, **more):
        return self.finish(fl, fr, ex, blink, first, *at, cut=np.array([round(self.cut * FPS)]), **more)


ARMS = dict(L=dict(at=(-0.036, -0.150, 0.402), fingers=(-0.95, 0.05, 0.14), palm=(0.08, 0.99, 0.08), elbow=(0.62, -0.25, -0.75)), R=dict(at=(0.050, -0.118, 0.385), fingers=(0.95, 0.16, 0.10), palm=(-0.12, 0.98, -0.10), elbow=(-0.62, -0.25, -0.75)))      # folded: his wrists


def athletevision(rig, look):
    """The sit-ups: he folds his arms like a coach, counts three with small nods and a finger on his sleeve, and is satisfied."""
    a = At(rig, 5.4, 1.30, 'L'); t, g, c = a.t, a.g, a.cut; one = (0.55, 1.50, 2.45); nod = lambda v, late=0.0: [x for q in one for x in ((q - 0.24 + late, 0.0), (q + late, v), (q + 0.26 + late, 0.25 * v))]
    a.pose(cY=a.go(5.0, (2.9, 0.0), (3.4, 1.5), (3.9, 0.0)), cU=a.go(4.0, (0.4, 0.0), (2.9, -0.6), (3.35, 1.0)), cT=a.go(-1.0), pT=a.go(0.4), hY=a.go(3.0, (2.75, 0.0), (3.2, 2.0), (3.8, 0.0)), hU=a.go(4.0, *nod(-6.4), (3.20, 3.6), (3.55, -1.0), (3.85, 0.0)), hT=a.go(2.0, (0.6, 0.5), (1.6, -0.8), (2.6, 0.4), (3.3, 2.5), (3.9, 0.0)), sh=(1.0 + 2.2 * ss(0.5, 1.2, t), 1.0 + 2.2 * ss(0.5, 1.2, t)))
    b, N = a.b, a.N; cv = lambda d: b.way('chest', d); (wp, HP), (wq, HQ) = b.pocket('L'); hR, HR = a.hang['R']; tap = sum(np.sin(np.pi * np.clip((t - c - x + 0.16) / 0.30, 0, 1)) ** 2 for x in one)
    fl = a.fing((0, 'inpocket'), (0.24, 'inpocket'), (0.52, 'rest'), (0.90, 'rest'), (1.26, 'hold')); d = np.zeros(20); d[0:3] = -17.0, 6.0, 2.0; d[4] = -3.0; fl = fl + tap[:, None] * d; fr = a.fing((0, 'rest'), (0.6, 'rest'), (1.10, 'hold'))
    w1, H1, e1 = hold(b, 'L', ARMS['L'], 'hold'); w2, H2, e2 = hold(b, 'R', ARMS['R'], 'hold'); out = unit(cv([0.72, 0.25, -0.55])); u = ss(0.34, 0.90, t)[:, None]
    q, h = b.path([(0, wp, HP, b.zero), ((0.06, 0.38), wq, HQ, b.zero), ((0.56, 1.30), w1, H1, cv([0.050, -0.110, -0.020]))]); b.arm('L', q, h, np.ones(N), out * (1 - u) + e1 * u)
    q, h = b.path([(0, hR, HR, b.zero), ((0.12, 0.98), w2, H2, cv([-0.020, -0.075, 0.0]))]); b.arm('R', q, h, ss(0.10, 0.30, t), e2)
    Wr.relax(rig, a.R, a.pel, 'L', b.tips('L', fl, 'knuckles'), 1 - 0.7 * ss(0.20, 0.40, t) * (1 - ss(0.95, 1.20, t)), 0 * t, fps=FPS); Wr.relax(rig, a.R, a.pel, 'R', b.tips('R', fr, 'knuckles'), ss(0.70, 0.95, t), 0 * t, fps=FPS); b.see()
    a.away(look, fl, fr, ('R', 'body', (0.3, a.T), 0.003), ('L', 'body', (0.3, a.T), 0.003)) if look is not None else None
    say = dict(MILD, press=0.10, open=0.16, oh=0.10); shut = dict(MILD, press=0.35, browOutL=0.30, browInL=0.1); ks = [(0, MILD), (0.35, shut)]
    for x in one:
        ks += [(c + x - 0.22, say, 0.6), (c + x + 0.10, shut, 0.7)]
    ex = acting(t, *ks, (c + 3.05, dict(E['small'], browOutL=0.75, browOutR=0.65, smileL=0.70, smileR=0.50, press=0.3)), (c + 3.70, shut)); p = LOOK['L']; man = p + [0.02, 0, -0.14]
    return a.end(fl, fr, ex, ((0.30, 1.0), (c + 1.02, 1.0), (c + 2.95, 1.0)), p, (0.26, man), (c + 0.34, man + [0, 0, 0.10]), (c + 0.62, man), (c + 1.28, man + [0, 0, 0.10]), (c + 1.56, man), (c + 2.24, man + [0, 0, 0.10]), (c + 2.52, man), (c + 3.0, man + [0.06, 0, 0.02]), (c + 3.6, man), pocketL=1 - ss(0.16, 0.36, t))


def attendance(rig, look):
    """The door's camera: he draws himself up and lets it see him, one side and the other; it knows him, and he nods."""
    a = At(rig, 4.6, 0.90, 'R'); t, c = a.t, a.cut
    a.pose(pY=a.go(9.0), pT=a.go(-3.2), pel=[(x, np.array([0.036, -0.008]) * v) for x, v in ((0, 0), (0.08, 0), (0.80, 1), (a.T, 1))], cY=a.go(13.0), cU=a.go(5.6, (2.5, 0.0), (2.85, 0.8), (3.4, 0.0)), cT=a.go(4.0), hY=a.go(12.0, (0.62, 0.0), (0.98, -9.0), (1.32, -9.0), (1.76, 6.0), (2.12, 6.0), (2.48, 0.0)), hU=a.go(17.0, (0.62, 0.0), (0.98, 1.0), (1.76, 1.0), (2.60, 0.0), (2.78, 2.6), (3.02, -7.5), (3.36, 0.0)), hT=a.go(3.0, (0.98, 1.2), (1.76, -1.2), (2.4, 0.0)), sh=(1.0 - 1.4 * ss(0.3, 0.8, t), 1.0 - 1.4 * ss(0.3, 0.8, t)))
    fl, fr = a.rest_arms(); post = dict(browInL=0.30, browInR=0.30, browOutL=0.40, browOutR=0.40, press=0.60, lid=0.18, smileL=0.10, smileR=0.06); ex = acting(t, (0, MILD), (0.22, post), (c + 2.42, dict(E['notice'], smileL=0.45, smileR=0.32, press=0.2)), (c + 2.86, dict(E['warm'], smileL=0.80, smileR=0.62)), (c + 3.30, post, 1.2)); lens = np.array([0.66, -0.26, 0.70])
    return a.end(fl, fr, ex, ((0.26, 1.0), (c + 1.14, 1.0), (c + 2.96, 1.0)), LOOK['R'], (0.18, lens))


KNOCK, PALM = 'knuckles', (0.004, 0.046, 0.012)
POSE.setdefault('knock', dict(POSE['fist'], index=(46, 84, 44, 0), middle=(58, 88, 46, 0)))
POSE.setdefault('loose_open', {k: tuple(v + (7.0 if i < 3 and k != 'thumb' else 0.0) for i, v in enumerate(q)) for k, q in POSE['open'].items()})
RIM_L = dict(at=(0.1040, -0.1580, 0.7350), fingers=(-0.10, -0.30, 0.95), palm=(-0.97, 0.20, -0.02), elbow=(0.62, -0.10, -0.78))


def observex(rig, look):
    """The camera over the porch watches him: he takes his glasses down a little to see it properly, leans out of its picture, and leans back in with a raised brow."""
    a = At(rig, 5.6, 1.30, 'R'); t, c = a.t, a.cut; down = 0.0105 * ss(0.98, 1.26, t); aside = [(0.70, 0.0), (0.95, -0.15), (1.50, 1.0), (2.15, 1.0), (2.75, -0.10), (3.05, 0.0)]; v = lambda q: [(x, q * w) for x, w in aside]
    a.pose(pel=[(x, np.array([-0.026, 0.004]) * w) for x, w in [(0, 0), (c + 0.5, 0)] + [(c + x, w) for x, w in aside] + [(a.T, 0)]], pT=a.go(0.6, *v(2.2)), pY=a.go(2.0), cY=a.go(3.0, *v(-3.0)), cU=a.go(3.0), cT=a.go(-0.5, *v(-7.0)), hY=a.go(4.0, *v(3.0)), hU=a.go(1.0, *v(-2.0)), hT=a.go(-2.0, *v(-9.0)), down=a.go(0.0, *v(-0.006)), sh=(1.0 + 3.0 * ss(0.5, 1.1, t), 1.0))
    b, N = a.b, a.N; cv, hv = (lambda d, w=w: b.way(w, d) for w in ('chest', 'head')); (wp, HP), (wq, HQ) = b.pocket('L'); fr = a.fing((0, 'rest'), (1, 'rest')); fl = a.fing((0, 'inpocket'), (0.24, 'inpocket'), (0.52, 'rest'), (0.72, 'rest'), (1.02, 'pinch'))
    at = b.on('head', RIM_L['at']) - hv([0, 0, 1.0]) * down[:, None]; H = b.hand('L', hv(RIM_L['fingers']), hv(RIM_L['palm'])); w1 = b.wrist('L', at, H, 'pinch'); u = ss(0.34, 0.86, t)[:, None]
    q, h = b.path([(0, wp, HP, b.zero), ((0.06, 0.38), wq, HQ, b.zero), ((0.34, 1.02), w1, H, cv([0.045, -0.060, 0.0]))]); b.arm('L', q, h, np.ones(N), unit(cv([0.72, 0.25, -0.55])) * (1 - u) + unit(cv(RIM_L['elbow'])) * u)
    tL = np.where((t > 0.62)[:, None], b.tips('L', fl, 0), b.tips('L', fl, 'knuckles')); Wr.relax(rig, a.R, a.pel, 'L', tL, np.clip(1 - ss(0.20, 0.40, t) + ss(0.80, 1.0, t), 0, 1), 0 * t, fps=FPS); b.see(); a.away(look, fl, fr, ('L', 'body', (0.2, 1.1), 0.003)) if look is not None else None
    over = dict(E['over'], browInR=0.4, browOutR=0.75, browInL=0.0, browOutL=0.2, press=0.35, smileL=0.35, smileR=0.15); ex = acting(t, (0, MILD), (0.16, dict(E['notice'], smileL=0.2, smileR=0.15)), (0.86, over), (c + 0.80, dict(over, press=0.6, smileL=0.45, squintL=0.2, squintR=0.2)), (c + 2.35, dict(over, browOutR=1.0, browInR=0.6, browOutL=0.0, smileL=0.75, smileR=0.30)), (c + 3.55, over)); lens = np.array([0.74, -0.24, 0.66])
    return a.end(fl, fr, ex, ((0.20, 1.0), (c + 0.62, 1.0), (c + 3.42, 1.0)), LOOK['R'], (0.14, lens), slide=down, pocketL=1 - ss(0.16, 0.36, t))


def adraf(rig, look):
    """A face half real, half made: he puts a hand to his beard, looks from one half to the other, and doesn't quite believe it."""
    a = At(rig, 5.8, 1.10, 'L'); t, c = a.t, a.cut
    a.pose(pY=a.go(-3.0), cY=a.go(-5.0, (0.6, 0.0), (1.4, -2.0), (2.6, 1.0), (4.0, 0.0)), cU=a.go(-4.5, (0.6, 0.0), (1.4, -2.5), (2.7, -2.0), (3.6, 0.6), (4.2, 0.0)), cT=a.go(1.0), hY=a.go(-3.0, (0.35, 0.0), (0.9, -5.0), (1.55, -5.0), (2.15, 4.0), (2.72, 4.0), (2.98, -4.0), (3.24, 3.2), (3.50, -1.6), (3.8, 0.0)), hU=a.go(-4.0, (0.5, 0.0), (1.2, -3.0), (2.7, -2.0), (3.6, 1.5), (4.2, 0.0)), hT=a.go(-4.0, (0.35, 0.0), (1.0, 5.5), (1.55, 5.5), (2.2, -4.5), (2.75, -4.5), (3.5, 0.6), (4.0, 0.0)), sh=(1.0, 1.0 + 2.4 * ss(0.4, 1.0, t)))
    b, N = a.b, a.N; cv, hv = (lambda d, w=w: b.way(w, d) for w in ('chest', 'head')); fl = a.fing((0, 'inpocket'), (1, 'inpocket')); fr = a.fing((0, 'rest'), (0.5, 'rest'), (0.98, 'chin')); hR, HR = a.hang['R']; (wp, HP), _ = b.pocket('L'); b.arm('L', wp, HP, np.ones(N), unit(cv([0.72, 0.25, -0.55])))
    H = b.hand('R', hv(CHIN_R['fingers']), hv(CHIN_R['palm'])); w1 = b.wrist('R', b.on('head', CHIN_R['at']), H, 'chin', CHIN_R.get('tip', 0)); q, h = b.path([(0, hR, HR, b.zero), ((0.12, 1.00), w1, H, cv([-0.045, -0.075, 0.0]))]); b.arm('R', q, h, ss(0.10, 0.30, t), unit(cv(CHIN_R['elbow'])))
    Wr.relax(rig, a.R, a.pel, 'R', b.tips('R', fr, CHIN_R.get('tip', 0)), ss(0.76, 0.98, t), 0 * t, fps=FPS); Wr.relax(rig, a.R, a.pel, 'L', b.tips('L', fl, 'knuckles'), np.ones(N), 0 * t, fps=FPS); b.see(); a.away(look, fl, fr, ('R', 'body', (0.2, 1.1), 0.003)) if look is not None else None
    doubt = dict(E['doubt'], frown=0.20, side=0.35, smileL=0.15); ex = acting(t, (0, MILD), (0.40, dict(E['focus'], squintL=0.30, squintR=0.30, press=0.2)), (c - 0.05, doubt), (c + 1.60, dict(E['focus'], squintL=0.45, squintR=0.35, press=0.35, browOutR=0.45)), (c + 2.75, dict(doubt, side=0.65, browOutL=0.8, smileL=0.35)), (c + 3.70, doubt)); p = LOOK['L']; real, made = p + [-0.055, 0, 0.03], p + [0.060, 0, 0.03]
    return a.end(fl, fr, ex, ((0.28, 1.0), (c + 1.62, 1.0), (c + 3.60, 1.0)), LOOK['L'], (0.24, p), (c + 0.28, real), (c + 1.10, real + [0, 0, -0.05]), (c + 1.60, made), (c + 2.30, made + [0, 0, -0.05]), (c + 2.72, real), (c + 3.4, p))


OUT_R = np.array([0.30, 0.45, -0.84])      # where his right elbow points when he reaches into the picture's left (never along the arm itself, or it flips)
IN_L = dict(R=[(0.06, 0.54, -0.220, 0.040, -46)], L=[(0.50, 0.94, -0.060, -0.058, -14)])      # a step up to the jar at the left
FREE = (0.30, 0.30, 0.30)


def claims(rig, look):
    """The claims file: he steps up and reads along two lines of it with a fingertip on the glass, and has found the place."""
    a = At(rig, 6.2, 1.50, 'L', step=IN_L); a.look = look; t, c = a.t, a.cut; j = G.Jar(a.fl, -1); lines = [(0.35, 0.0), (1.38, 1.0), (1.92, 0.0), (2.98, 1.0), (3.70, 1.0), (4.30, 0.0)]; along = a.k(*[(0, 0.0), (c, 0.0)] + [(c + x, v) for x, v in lines]); low = a.k((0, 0.0), (c + 1.38, 0.0), (c + 1.92, 1.0), (c + 3.70, 1.0), (c + 4.30, 0.0))
    lift = 0.022 * sum(np.sin(np.pi * np.clip((t - c - x0) / (x1 - x0), 0, 1)) for x0, x1 in ((1.38, 1.92), (3.70, 4.30))); tap = 0.016 * np.sin(np.pi * np.clip((t - c - 3.16) / 0.26, 0, 1)); f = [(x, 1.0 - 2.0 * v) for x, v in lines]
    a.pose(pel=[(x, np.array([-0.216, -0.004]) * v) for x, v in ((0, 0), (0.10, 0), (1.12, 1), (a.T, 1))], pY=a.go(-24.0), pU=a.go(-3.0), pT=a.go(3.0), cY=a.go(-24.0, *[(x, 1.4 * v) for x, v in f[1:-1]], (4.3, 0.0)), cU=a.go(-13.0), cT=a.go(-4.0), hY=a.go(-16.0, (0.35, 0.0), (1.45, 7.0), (1.85, 0.0), (2.95, 7.0), (3.3, 7.0), (3.9, 0.0)), hU=a.go(-9.0, (1.45, 0.0), (1.85, -2.0), (3.0, -2.0), (3.28, 1.5), (3.6, -2.0), (4.2, 0.0)), hT=a.go(1.0, (2.9, 0.0), (3.3, -2.5), (4.0, 0.0)), sh=(1.0, 1.0))
    b = a.b; fr = a.fing((0, 'rest'), (0.55, 'rest'), (1.20, 'point')); fl = a.fing((0, 'inpocket'), (1, 'inpocket')); az, z = 20 + 24 * along, 0.74 - 0.085 * low; at = j.glass(az, z, (0.004 + lift + tap)[:, None]); H = b.hand('R', unit([-0.70, 0.36, -0.30]), unit([-0.30, -0.05, -0.95])); w1 = b.wrist('R', at, H, 'point')
    fl, fr = a.reach('R', look, fr, [((0.46, 1.36), w1, H, np.array([0.0, -0.050, 0.030]))], ss(0.40, 0.62, t), 0, ss(1.10, 1.34, t), OUT_R, other=fl)
    read = dict(E['focus'], squintL=0.22, squintR=0.22, press=0.25); ex = acting(t, (0, MILD), (0.45, read), (c + 3.02, dict(E['notice'], smileL=0.55, smileR=0.40, browOutL=0.6, browOutR=0.55)), (c + 3.85, read)); word = j.glass(20 + 26 * along, 0.62 - 0.085 * low, -0.10) - [0, 0, a.fl]; k = lambda x: word[round((c + x) * FPS)]
    return a.end(fl, fr, ex, ((0.42, 1.0), (c + 1.62, 1.0), (c + 3.80, 1.0)), LOOK['L'], (0.16, k(0.3)), *[(c + x, k(x)) for x in (0.62, 0.90, 1.18, 1.62, 2.10, 2.40, 2.70, 2.96)], (c + 3.86, k(4.3)))


def neernaadi(rig, look):
    """The rain: he holds a hand out for it, looks up at the cloud, and finds his palm dry."""
    a = At(rig, 5.2, 1.20, 'R'); a.look = look; t, c = a.t, a.cut; bob = 0.004 * np.sin(np.pi * np.clip((t - c - 1.62) / 0.34, 0, 1)); up = [(0.25, 0.0), (0.75, 1.0), (1.45, 1.0), (1.95, -0.55), (2.85, -0.55), (3.45, 0.0)]; v = lambda q: [(x, q * w) for x, w in up]
    a.pose(pY=a.go(3.0), cY=a.go(4.0), cU=a.go(-1.0, *v(2.4)), cT=a.go(0.6), hY=a.go(2.0, *v(3.0)), hU=a.go(2.0, *v(13.0)), hT=a.go(1.0, *v(3.0)), sh=(1.0 + 1.2 * ss(0.5, 1.1, t), 1.0))
    b = a.b; cv = lambda d: b.way('chest', d); fr = a.fing((0, 'rest'), (1, 'rest')); fl = a.fing((0, 'inpocket'), (0.24, 'inpocket'), (0.54, 'rest'), (1.10, 'open'), (c + 1.9, 'open'), (c + 2.3, 'loose_open'), (c + 2.8, 'open')); H = b.hand('L', unit(cv([0.42, -0.90, 0.10])), unit(cv([-0.10, -0.05, 1.0]))); w1 = b.on('chest', [0.190, -0.185, 0.372]) - np.array([0, 0, 1.0]) * bob[:, None]
    fl, fr = a.reach('L', look, fl, [((0.34, 1.14), w1, H, cv([0.050, -0.050, 0.0]))], None, 'knuckles', 0 * t, cv([0.45, 0.35, -0.82]), away=(0.3, 1.1), other=fr)
    ex = acting(t, (0, MILD), (0.45, dict(E['notice'], smileL=0.2, smileR=0.2)), (c + 0.50, dict(E['notice'], browOutL=0.7, browOutR=0.7, smileL=0.3, smileR=0.25)), (c + 1.75, dict(MILD, browOutR=0.6, browInR=0.2, press=0.3)), (c + 2.45, dict(E['warm'], smileL=0.7, smileR=0.5)), (c + 3.4, dict(E['notice'], smileL=0.2, smileR=0.2))); cloud = np.array([0.66, -0.10, 0.62]); palm = (b.p[round((c + 2.2) * FPS), IX['hand.L']] - [0, 0, a.fl]) + [0.03, -0.05, 0.03]
    return a.end(fl, fr, ex, ((0.30, 1.0), (c + 0.32, 1.0), (c + 1.60, 1.0), (c + 3.05, 1.0)), LOOK['R'], (0.16, cloud), (c + 0.30, cloud + [0, 0, 0.12]), (c + 1.52, palm), (c + 3.0, cloud), pocketL=1 - ss(0.16, 0.36, t))


def indoor(rig, look):
    """The tracker: he raps the glass twice with a knuckle and listens to it ring."""
    a = At(rig, 5.0, 1.40, 'L', step=dict(R=[(0.06, 0.54, -0.222, 0.026, -34)], L=[(0.48, 0.92, -0.062, -0.034, 2)])); a.look = look; t, c = a.t, a.cut; j = G.Jar(a.fl, -1); hits = (0.42, 0.72); off = 0.040 - 0.040 * sum(np.exp(-((t - c - x) / 0.050) ** 2) for x in hits); off = off * (1 - ss(c + 0.80, c + 1.2, t)) + 0.052 * ss(c + 0.80, c + 1.2, t) * (1 - ss(c + 2.9, c + 3.5, t)) + 0.040 * ss(c + 2.9, c + 3.5, t); ear = [(0.82, 0.0), (1.30, 1.0), (2.50, 1.0), (3.05, 0.0)]; v = lambda q: [(x, q * w) for x, w in ear]
    a.pose(pel=[(x, np.array([-0.228, 0.004]) * w) for x, w in ((0, 0), (0.10, 0), (1.10, 1), (a.T, 1))], pY=a.go(-12.0), pU=a.go(-1.0), pT=a.go(3.5), cY=a.go(-13.0, *v(4.0)), cU=a.go(-7.0, *v(-2.0)), cT=a.go(-6.0, *v(-2.0)), hY=a.go(-10.0, *v(26.0)), hU=a.go(-4.0, (0.3, 0.0), *v(5.0)[0:3], (2.68, 1.0), (2.86, -3.0), (3.15, 0.0)), hT=a.go(0.0, *v(-13.0)), sh=(1.0, 1.0))
    b = a.b; fr = a.fing((0, 'rest'), (0.5, 'rest'), (1.10, 'knock')); fl = a.fing((0, 'inpocket'), (1, 'inpocket')); at = j.glass(38, 0.80, 0.0)[None] + j.way(np.array([0.265, -0.340, 0.93]), [0.62, -0.78, 0.10]) * off[:, None]; H = b.hand('R', unit([-0.70, 0.40, 0.22]), unit([-0.22, 0.10, -0.97])); w1 = b.wrist('R', at, H, 'knock', KNOCK)
    fl, fr = a.reach('R', look, fr, [((0.42, 1.28), w1, H, np.array([0.0, -0.050, 0.020]))], ss(0.36, 0.58, t), KNOCK, ss(1.05, 1.26, t), OUT_R, other=fl)
    hark = dict(E['focus'], browOutL=0.45, browOutR=0.60, press=0.25, squintL=0.12, squintR=0.12); ex = acting(t, (0, MILD), (0.40, dict(MILD, press=0.2)), (c + 0.95, hark), (c + 2.55, dict(E['warm'], smileL=0.72, smileR=0.52)), (c + 3.2, dict(MILD, press=0.2))); spot = j.glass(38, 0.80, 0.0) - [0, 0, a.fl]; afar = np.array([0.15, -0.95, 0.50])
    return a.end(fl, fr, ex, ((0.36, 1.0), (c + 1.02, 1.0), (c + 2.56, 1.0)), LOOK['L'], (0.18, spot), (c + 1.02, afar), (c + 2.52, spot), marks=np.round((np.array(hits) + c) * FPS), spot=G.spot('indoor', a.fl))


def courier(rig, look):
    """The parcel: he leans on the jar with one hand, ankles crossed, looks out for it, drums his fingers once, and goes on waiting."""
    st = dict(R=[(0.06, 0.50, -0.150, 0.028, -10)], L=[(0.56, 1.12, -0.196, -0.062, -4, -0.02)]); a = At(rig, 6.2, 1.60, 'L', step=st); a.look = look; t, c = a.t, a.cut; j = G.Jar(a.fl, -1); up = ss(0.92, 1.24, t); tip = 34.0 * up; a.feet = steps(rig, a.prints, t, dict(L=(tip, 0 * t))); see = [(0.35, 0.0), (0.95, 1.0), (2.25, 1.0), (2.95, 0.0)]; v = lambda q: [(x, q * w) for x, w in see]
    a.pose(pel=[(x, np.array([-0.209, 0.016]) * w) for x, w in ((0, 0), (0.10, 0), (1.30, 1), (a.T, 1))], pY=a.go(15.0), pT=a.go(8.6), cY=a.go(18.0, *v(8.0)), cU=a.go(3.0), cT=a.go(-9.0, *v(1.0)), hY=a.go(14.0, *v(50.0)), hU=a.go(5.0, *v(12.0)), hT=a.go(1.0, *v(4.0)), sh=(1.0, 1.0 + 5.0 * ss(0.8, 1.5, t)))
    b = a.b; drum = np.zeros((a.N, 20)); fl = a.fing((0, 'inpocket'), (1, 'inpocket'))
    for i, m in enumerate((3, 2, 1, 0)):      # (little finger first)
        for q in (0.0, 0.46):
            z_ = np.sin(np.pi * np.clip((t - c - 1.30 - q - 0.075 * i) / 0.20, 0, 1)) ** 2; drum[:, 4 * m] -= 15.0 * z_
    fr = a.fing((0, 'rest'), (0.6, 'rest'), (1.36, 'on_dome')) + drum; g_ = np.array([np.sin(np.radians(44)) * 0.62, -np.cos(np.radians(44)) * 0.62, 0.79]); at = np.repeat(j.glass(44, 0.955, 0.0)[None], a.N, 0); H = b.hand('R', unit([-0.86, 0.30, 0.10]), unit([-0.22, 0.22, -0.95])); w1 = b.wrist('R', at, H, 'on_dome', PALM)
    fl, fr = a.reach('R', look, fr, [((0.50, 1.46), w1, H, np.array([-0.020, -0.045, 0.060]))], ss(0.44, 0.70, t), PALM, ss(1.20, 1.44, t), np.array([-0.30, 0.55, -0.78]), other=fl)
    ease_ = dict(E['small'], smileL=0.50, smileR=0.25, side=0.15); ex = acting(t, (0, MILD), (0.5, ease_), (c + 0.70, dict(E['notice'], browOutL=0.55, browOutR=0.55, smileL=0.3, smileR=0.2)), (c + 1.6, dict(MILD, press=0.45, side=0.3, browOutR=0.4)), (c + 2.7, ease_)); road = np.array([1.5, -1.2, 0.95]); box = LOOK['L']
    return a.end(fl, fr, ex, ((0.40, 1.0), (c + 0.55, 1.0), (c + 2.42, 1.0)), LOOK['L'], (c + 0.36, road), (c + 1.32, road + [-0.35, 0, 0.05]), (c + 1.95, road), (c + 2.40, box), under=np.round(tip, 2))


def mission(rig, look):
    """The drone's field: he bends down to it as at a museum's glass, fingertips on the dome. His breath mists it; he sees that, and draws back a little."""
    a = At(rig, 5.8, 1.50, 'L', step=IN_L); a.look = look; t, c = a.t, a.cut; j = G.Jar(a.fl, -1); back = [(1.55, 0.0), (1.95, 1.0), (3.00, 1.0), (3.85, 0.0)]; v = lambda q: [(x, q * w) for x, w in back]
    a.pose(pel=[(x, np.array([-0.202, 0.028]) * w) for x, w in ((0, 0), (0.10, 0), (1.30, 1), (a.T, 1))], pY=a.go(-27.0), pU=a.go(-13.0, *v(1.5)), pT=a.go(2.6), cY=a.go(-24.0), cU=a.go(-25.0, *v(4.5)), cT=a.go(-2.0), hY=a.go(-14.0, (0.35, 0.0), (0.95, 5.0), (1.5, 5.0), *v(2.0)[1:3], (3.85, 0.0)), hU=a.go(-10.0, (0.30, 0.0), (0.95, -3.0), (1.5, -3.0), (1.95, 5.0), (3.0, 5.0), (3.85, 0.0)), hT=a.go(1.0, *v(-3.5)), down=a.go(-0.010, *v(0.002)), sh=(1.0, 1.0))
    b = a.b; fl = a.fing((0, 'inpocket'), (1, 'inpocket')); fr = a.fing((0, 'rest'), (0.6, 'rest'), (1.32, 'on_dome')); at = np.repeat(j.glass(46, 0.900, 0.0)[None], a.N, 0); H = b.hand('R', unit([-0.80, 0.40, 0.18]), unit([-0.40, 0.42, -0.82])); w1 = b.wrist('R', at, H, 'on_dome', PALM)
    fl, fr = a.reach('R', look, fr, [((0.50, 1.40), w1, H, np.array([-0.010, -0.050, 0.050]))], ss(0.44, 0.68, t), PALM, ss(1.16, 1.38, t), OUT_R, other=fl)
    see = dict(E['focus'], squintL=0.18, squintR=0.18, browOutL=0.3, browOutR=0.3, smileL=0.25, smileR=0.2); ex = acting(t, (0, MILD), (0.45, see), (c + 1.10, dict(see, open=0.10, oh=0.22, smileL=0.05, smileR=0.05)), (c + 1.70, dict(E['notice'], browOutL=0.65, browOutR=0.60, smileL=0.35, smileR=0.25)), (c + 2.15, dict(E['warm'], smileL=0.72, smileR=0.50)), (c + 3.3, see)); d = np.array([-0.56, 0.05, 0.36]); mist = np.array([-0.52, 0.02, 0.60])
    return a.end(fl, fr, ex, ((0.40, 1.0), (c + 1.62, 1.0), (c + 3.02, 1.0)), LOOK['L'], (0.18, d), (c + 0.40, d + [0.06, 0, 0.05]), (c + 0.95, d + [-0.05, 0, 0.0]), (c + 1.66, mist), (c + 3.04, d), marks=np.round((np.array([1.20]) + c) * FPS), spot=G.spot('mission', a.fl))


WIPE = (0.80, -0.50, 0.28), (0.48, 0.39, -0.78), (-0.05, 0.75, -0.66)      # the flat hand on the glass: where its fingers, its palm and the elbow point


def cleano(rig, look):
    """The cleaned pitch: a smudge on the glass. He wipes it with a flat hand, twice round, lifts it away and looks along the glass: it gleams."""
    a = At(rig, 5.6, 1.40, 'R', step=dict(L=[(0.06, 0.54, 0.244, 0.060, 36)], R=[(0.48, 0.92, 0.084, 0.006, -2)])); a.look = look; t, c = a.t, a.cut; j = G.Jar(a.fl, 1); AZ, UP = G.SPOTS['cleano'][1:3]; w = 2 * np.pi * np.clip(a.k((0, 0.0), (c + 0.15, 0.0), (c + 0.95, 1.0), (c + 1.75, 2.0), (a.T, 2.0)), 0, 2); amp = ss(c + 0.10, c + 0.40, t) * (1 - ss(c + 1.45, c + 1.75, t)); off = a.k((0, 0.0), (c + 1.75, 0.0), (c + 2.20, 1.0), (c + 3.15, 1.0), (c + 3.85, 0.0), (a.T, 0.0)); see = [(1.75, 0.0), (2.30, 1.0), (3.10, 1.0), (3.75, 0.0)]; v = lambda q: [(x, q * y) for x, y in see]
    a.pose(pel=[(x, np.array([0.250, 0.040]) * y) for x, y in ((0, 0), (0.10, 0), (1.18, 1), (a.T, 1))], pY=a.go(16.0), pU=a.go(-2.0, *v(0.5)), pT=a.go(-3.5), cY=a.go(15.0), cU=a.go(-8.0, *v(2.5)), cT=a.go(4.0, *v(1.5)), hY=a.go(8.0, *v(-5.0)), hU=a.go(-3.0, *v(3.0)), hT=a.go(0.0, *v(9.0)), sh=(1.0 + 1.6 * ss(0.5, 1.1, t), 1.0))
    b = a.b; fr = a.fing((0, 'rest'), (1, 'rest')); fl = a.fing((0, 'inpocket'), (0.24, 'inpocket'), (0.54, 'rest'), (0.80, 'rest'), (1.24, 'on_dome'), (c + 1.75, 'on_dome'), (c + 2.2, 'rest'), (c + 3.1, 'rest'), (c + 3.8, 'on_dome')); az, z = AZ + 13 * np.sin(w) * amp, UP + 0.055 * (np.cos(w) - 1) * amp; at = j.glass(az, z, 0.0) + off[:, None] * np.array([-0.080, -0.050, 0.020]); H = b.hand('L', unit(WIPE[0]), unit(WIPE[1])); w1 = b.wrist('L', at, H, 'on_dome', PALM)
    fl, fr = a.reach('L', look, fl, [((0.34, 1.32), w1, H, np.array([0.020, -0.060, 0.030]))], None, PALM, ss(1.08, 1.30, t) * (1 - off), np.array(WIPE[2]), other=fr)
    rub = dict(E['focus'], press=0.40, squintL=0.15, squintR=0.15); ex = acting(t, (0, MILD), (0.40, rub), (c + 1.80, dict(rub, squintL=0.55, squintR=0.20, press=0.2)), (c + 2.42, dict(E['warm'], smileL=0.72, smileR=0.52, browOutL=0.55, browOutR=0.5)), (c + 3.3, rub)); spot = G.spot('cleano', a.fl) - [0, 0, a.fl]
    return a.end(fl, fr, ex, ((0.36, 1.0), (c + 0.62, 0.95), (c + 1.86, 1.0), (c + 3.12, 1.0)), LOOK['R'], (0.18, spot), (c + 1.95, spot + [0.03, 0, -0.03]), (c + 2.36, spot + [-0.02, 0, 0.03]), (c + 3.1, spot), marks=np.round((np.array([2.30]) + c) * FPS), spot=G.spot('cleano', a.fl), pocketL=1 - ss(0.16, 0.36, t))


ORBIT = dict(mid=(0.262, -0.170, 0.700), wide=0.092, high=0.040, tilt=24.0)      # the ring he draws in the air: over the floor, seen from the front


def airdraw(rig, look):
    """Drawing on air: he lifts a finger, draws the ring the little hand in the jar draws, and lets it hang there; he looks at it, and at you."""
    a = At(rig, 6.0, 1.30, 'R'); a.look = look; t, c = a.t, a.cut; go = a.k((0, 0.0), (c + 0.15, 0.0), (c + 1.55, 1.0), (a.T, 1.0)); w = -(2 * np.pi * 1.04 * go) + np.radians(30); back = a.k((0, 0.0), (c + 1.60, 0.0), (c + 2.10, 1.0), (c + 3.30, 1.0), (c + 4.10, 0.0), (a.T, 0.0)); w = w + 2 * np.pi * 0.04 * ss(c + 1.75, c + 3.2, t); q = np.radians(ORBIT['tilt']); e = np.stack([ORBIT['wide'] * np.cos(w), 0 * w, ORBIT['high'] * np.sin(w)], 1); at = np.array(ORBIT['mid']) + [0, 0, a.fl] + np.stack([e[:, 0] * np.cos(q) - e[:, 2] * np.sin(q), 0 * w, e[:, 0] * np.sin(q) + e[:, 2] * np.cos(q)], 1) + back[:, None] * np.array([-0.085, -0.010, -0.085])
    us_ = [(1.95, 0.0), (2.45, 1.0), (3.25, 1.0), (3.85, 0.0)]; v = lambda x: [(m, x * y) for m, y in us_]
    a.pose(pel=[(x, np.array([0.016, -0.002]) * w) for x, w in ((0, 0), (0.10, 0), (1.10, 1), (a.T, 1))], pY=a.go(-3.0), cY=a.go(-6.0, (0.15, 0.0), (0.8, -3.5), (1.55, 0.0)), cU=a.go(2.0), cT=a.go(-0.5), hY=a.go(-12.0, (0.15, 0.0), (0.80, -5.0), (1.50, 1.0), *v(-26.0)[1:]), hU=a.go(6.0, *v(7.0)), hT=a.go(0.0, *v(4.0)), sh=(1.0 + 2.6 * ss(0.5, 1.1, t), 1.0))
    b = a.b; fr = a.fing((0, 'rest'), (1, 'rest')); fl = a.fing((0, 'inpocket'), (0.24, 'inpocket'), (0.52, 'rest'), (0.68, 'rest'), (1.10, 'point'), (c + 1.7, 'point'), (c + 2.2, 'open'), (c + 3.2, 'open'), (c + 3.9, 'point')); H = b.hand('L', unit([0.42, -0.62, 0.66]), unit([-0.30, -0.72, -0.62])); H2 = b.hand('L', unit([0.62, -0.62, 0.40]), unit([-0.10, -0.52, 0.85])); H = slerp(H, H2, 0.55 * back); w1 = b.wrist('L', at, H, 'point')
    fl, fr = a.reach('L', look, fl, [((0.34, 1.20), w1, H, np.array([0.040, -0.060, 0.0]))], None, 0, ss(1.00, 1.18, t) * (1 - ss(c + 1.6, c + 1.9, t)) + ss(c + 3.9, c + 4.3, t), np.array([0.50, 0.15, -0.85]), other=fr)
    draw = dict(E['focus'], squintL=0.15, squintR=0.15, press=0.30, browOutR=0.35, smileL=0.2, smileR=0.1); ex = acting(t, (0, MILD), (0.35, draw), (c + 1.62, dict(E['notice'], smileL=0.4, smileR=0.3, browOutL=0.5, browOutR=0.5)), (c + 2.25, dict(E['warm'], smileL=0.80, smileR=0.62)), (c + 3.35, draw)); mid = np.array(ORBIT['mid']); tip = lambda x: at[round((c + x) * FPS)] - [0, 0, a.fl]
    return a.end(fl, fr, ex, ((0.24, 1.0), (c + 1.70, 1.0), (c + 3.30, 1.0)), LOOK['R'], (0.14, tip(0.0)), *[(c + x, tip(x + 0.08)) for x in (0.45, 0.72, 0.98, 1.24)], (c + 1.62, mid), (c + 2.12, 'us'), (c + 3.25, tip(4.4)), pen=np.round(np.array([0.15, 1.55]) * FPS + c * FPS), line=at[round((c + 0.10) * FPS):round((c + 1.58) * FPS)], pocketL=1 - ss(0.16, 0.36, t))


BEAT, S_ = 16, G.GAP / 3              # his walk behind the jars: frames to a step, and px. Three of them take him from one gap to the next, each 0.9 of a leg, as a man walks who knows where he is going (four short ones, 129 a minute, looked unsure)
BEHIND = 0.050                        # his hips are over his ankles, not over the balls of his feet
AIR = 0.80                            # how much of a step a foot is in the air
FIRST = (0.12, 0.43, 138.0, -0.10)      # his first step, behind him: along (of the way to the lane), back, the way that foot points; and how far the next swing of it bows out
WIDE = 0.042                          # how far each foot is put down from the line he goes along


def trip(rig, look, g=1, n=6):
    """Out of the gap, round behind the jar at that side (g: 1 the page's right), n steps along, and out into a gap, to facing the jar at that side. From one gap to the next it is
    five steps, and his feet together. After an even number along he stops on the one foot, after an odd one on the other.

    His hand comes out of the pocket as he turns, both arms swing (gait.carriage), and it goes back in once he stands. The camera goes along with him; `px` is where on the page each
    picture's middle goes, from where he set off, so that a foot on the floor stays on its pixel."""
    N_, F_ = ('L', 'R') if g > 0 else ('R', 'L'); base = 'R' if g > 0 else 'L'; Z = W[base]; LANE = 0.64; D0 = G.LENS / 24 * G.H / G.SIZE; e = np.radians(G.EL); far = lambda y: D0 / (D0 + y * np.cos(e)); S = S_ / G.SIZE / far(LANE); b = BEAT; T_ = b / FPS
    f3 = 27 + 2 * b; land = [27, 27 + b, f3] + [f3 + b * (i + 1) for i in range(n)]; f0 = land[-1]; land += [f0 + b, f0 + 2 * b + 1, f0 + 3 * b + 6]; end = land[-1] + 24; long = end / FPS; L_ = [f / FPS for f in land]; A_, B_ = (N_, F_) if n % 2 == 0 else (F_, N_)
    left = lambda th: np.array([np.cos(np.radians(th)), np.sin(np.radians(th))])      # (his left, when he goes the way th)
    stood = lambda s, x: (x + g * FEET[s][0], FEET[s][1], g * FEET[s][2])

    def made(X3, Xe):
        """The footprints for a lane reached at X3 and a gap at Xe, as if he always went right; and the way he faces at each landing."""
        P = {s: [(0, 0, *stood(s, 0))] for s in 'LR'}; A = X3 - S; x = X3 + S * n; L = Xe - x
        # he goes round to his right all the way: that foot keeps to the inside, the other goes round it
        lane = [(F_ if i % 2 == 0 else N_, X3 + S * (i + 1), LANE + (WIDE if i % 2 else -WIDE), 90.0) for i in range(n)]
        feet = [(N_, FIRST[0] * A, FIRST[1], FIRST[2]), (F_, A, LANE - WIDE, 90.0), (N_, X3, LANE + WIDE, 90.0, FIRST[3])] + lane + [(B_, x + 0.46 * L, 0.305, 50.0) if B_ == F_ else (B_, x + 0.90 * L, 0.520, 56.0, -0.055)] + [(s, *stood(s, Xe)) for s in (A_, B_)]      # the last but one stops him, the last only closes
        for i, (s, *q) in enumerate(feet):
            d = (land[i] - (land[i - 1] if i else 8)) / FPS; P[s].append((L_[i] - d * (0.94 if i == 0 else 0.99 if i == len(feet) - 1 else AIR), L_[i], *q))
        return P, [z[3] for z in feet[:-2]]

    def mids(P):
        """At every landing he is between his feet."""
        return [(v, 0.5 * sum([z for z in P[s] if z[1] <= v + 1e-6][-1][2] for s in P)) for v in L_]

    def page(P):
        """Where the picture's middle must be, px, for the feet that stand to stand; and his middle's own way (world x)."""
        N = end + 1; t = np.arange(N) / FPS; m = mids(P); C = CubicSpline(*zip(*[(0.0, 0.0), (0.30, 0.0)] + m[:-1] + [(L_[-1] + 0.12, m[-1][1]), (long, m[-1][1])]), bc_type='clamped')(t); v = np.zeros(N - 1)
        for i in range(N - 1):      # each picture to the next: by what the standing feet would have moved
            w = [far([z for z in P[s] if z[1] <= t[i] + 1e-6][-1][3]) * G.SIZE for s in P if not any(z[0] < t[i + 1] - 1e-6 and z[1] > t[i] + 1e-6 for z in P[s][1:])]; v[i] = (C[i + 1] - C[i]) * (np.mean(w) if w else v[i - 1] / max(C[i] - C[i - 1], 1e-9) if i else 0)
        return C, np.r_[0, np.cumsum(v)]

    X3, Xe = 0.95, 0.95 + S * n + 0.48
    for _ in range(12):      # the lane's end and the gap where the page has them: half a gap a way, whatever his steps come to
        P, ths = made(X3, Xe); C, px = page(P); X3 += (0.5 * G.GAP - px[f3]) / G.SIZE * 0.9; Xe += ((1 + n / 3) * G.GAP - px[-1]) / G.SIZE * 0.9
    PP = {s: [(a, b_, g * x, y, g * w, *(g * v for v in bow)) for a, b_, x, y, w, *bow in P[s]] for s in P}; t = np.arange(end + 1) / FPS; a = Shelf(rig, long, base, PP); a.win = 0 * t; a.br = 0 * t + 0.5; a.most = 28.0; N = a.N; T1, T2, T3 = L_[-3:]      # (T1: the last step's landing, T2: the one that stops him, T3: his feet are together)
    # the foot he stands on turns under him as he sets off
    turnF = 58.0 * g * S5(0.34, L_[0] + 0.04, t) * (t < L_[1]); heel = 17.0 * ss(0.34, 0.64, t) * (1 - ss(L_[1] - 0.36, L_[1] - 0.10, t)); turnF = np.where(t < L_[1] - 0.40, turnF, 0) + np.where((t >= L_[1] - 0.40) & (t < L_[1]), turnF * (1 - S5(0, 0.94, (t - L_[1] + 0.40) / 0.40)), 0); push = 24.0 * ss(T2 - 0.24, T2 + 0.03, t) * (1 - ss(T2 + 0.12, T2 + 0.42, t))
    a.feet = strides(rig, PP, t, T_, {F_: (heel + push * (B_ == F_), turnF), **({N_: (push, 0 * t)} if B_ == N_ else {})})      # (and the last foot to leave the floor goes up on its toes: it is far behind him as he stops)
    fr = np.arange(N); ph = np.pi * np.interp(fr, land, np.arange(len(land))); ph = np.where(fr < land[0], np.pi * (fr - land[0]) / b, ph); walk = ss(0.30, 0.90, t) * (1 - ss(T1 + 0.12, T3 - 0.02, t)); go = ss(0.14, 0.62, t); come = ss(T1 + 0.10, T3 + 0.36, t)      # (ph: 0 as the near foot lands, pi as the far one does)
    c = carriage(ph if N_ == 'L' else ph + np.pi, walk)
    # his middle: along between his feet, a little over the one he stands on; at the end his weight goes over to the far one, and stays
    q0 = np.array(Z['pel'], float); q1 = q0 + [g * Xe, 0]; ys = [(v, 0.5 * sum([z for z in P[s] if z[1] <= v + 1e-6][-1][3] for s in P)) for v in L_]; ky = [(0.0, q0[1]), (0.30, q0[1] + 0.004)] + ys[:-1] + [(T3 + 0.12, q1[1] - 0.004), (long - 0.1, q1[1]), (long, q1[1])]
    y = CubicSpline(*zip(*ky), bc_type='clamped')(t); x = g * C + q0[0] * (1 - ss(0.20, 0.62, t)) + (q1[0] - g * Xe) * S5(T2 + 0.16, long - 0.10, t); pY = abs(Z['pY'])
    head = [(0.0, pY), (0.22, pY), (L_[0], 106.0)] + [(L_[1] - 0.04, 106.0)] + [(L_[i] - 0.05, 90.0) for i in range(2, 3 + n)] + [(T1 - 0.02, 60.0), (T2 + 0.04, 26.0), (T3, pY), (long, pY)]; th = gaussian_filter1d(np.interp(t, *zip(*head)), 3.8, mode='nearest'); th += (pY - th) * (1 - ss(0.08, 0.30, t)) + (pY - th) * ss(long - 0.5, long - 0.2, t)
    left_ = np.stack([np.cos(np.radians(th)), np.sin(np.radians(th))], 1) * [g, 1]; dir_ = np.stack([np.sin(np.radians(th)) * g, -np.cos(np.radians(th))], 1); pel = np.stack([x, y], 1) + left_ * (walk * 0.014 * np.sin(ph - 0.15))[:, None] - dir_ * (BEHIND * walk)[:, None]
    mix = lambda n, v, d=0.0: Z[n] * (1 - (z := ss(0.14 + d, 0.58 + d, t) * (1 - ss(T1 + 0.10 + d, T3 + 0.30 + d, t)))) + v * z
    # upright, his chest open; hips and shoulders against each other, as recorded
    a.open = 7.0 * walk; a.q = dict(pel=pel, pY=g * th + c['pY'], pU=mix('pU', 0.4 + 0.5 * np.cos(2 * ph - 0.6)), pT=mix('pT', c['pT'], 0.04), cY=g * th + (Z['cY'] - Z['pY']) * (1 - go * (1 - come)) + c['cY'], cU=mix('cU', 1.6 + 0.7 * np.cos(2 * ph + 0.6)), cT=mix('cT', c['cT']), hY=0 * t, hU=0 * t, hT=mix('hT', -0.22 * c['cT']))
    # his head: it knows first where he's going, keeps level, and a little to us; it is at the next jar before he has stopped
    hY = abs(Z['hY']); hy = [(0.0, hY), (0.05, hY), (0.40, 88.0), (L_[0] + 0.05, 100.0), (L_[1], 84.0)] + [(L_[i], 74.0) for i in range(2, 3 + n)] + [(T1 - 0.22, 66.0), (T1 + 0.08, 52.0), (T2, hY), (long, hY)]; a.q['hY'] = g * gaussian_filter1d(a.k(*hy), 2.2, mode='nearest'); a.q['hY'][:3] = Z['hY']; a.q['hY'][-3:] = Z['hY']
    a.q['hU'] = mix('hU', -1.0 + 0.5 * np.cos(2 * ph)) + 4.0 * ss(0.05, 0.25, t) * (1 - ss(0.3, 0.6, t))
    # along the lane every two steps are the same: the page puts his way out, any number of steps and a stop together
    a.even = evened(f3, b, f0); on_ = np.stack([g * C, 0 * C], 1); a.q = {n_: a.even(v - on_) + on_ if n_ == 'pel' else a.even(v) for n_, v in a.q.items()}
    dip = lambda a_, b_, c_, d_, w: w * ss(a_, b_, t) * (1 - ss(c_, d_, t))
    walked = lambda: a.pose(down=-dip(0.18, 0.38, 0.48, 0.74, 0.007) - dip(T2 + 0.02, T2 + 0.18, T2 + 0.24, T3 + 0.10, 0.007) - dip(T3 + 0.02, T3 + 0.18, T3 + 0.24, long - 0.12, 0.003), swing=c['arms']); walked(); gone = {}
    for _ in range(14):      # his legs pass each other with room between them, on the turns too
        if round_(a.b.p, a.feet, gone) < 0.002:
            break
        walked()
    print('  round the leg he stands on, mm:', {'%s %d' % k: round(1000 * v) for k, v in gone.items() if v > 0.001})
    # his left hand comes out of its pocket as he turns, and goes back in when he stands
    B_1, IN = T2 + 0.02, T3 + 0.10; bd = a.b; (wp, HP), (wq, HQ) = bd.pocket('L', CLEAR); q, h = bd.path([(0, wp, HP, bd.zero), ((0.06, 0.36), wq, HQ, bd.zero), ((IN, long - 0.10), wp, HP, bd.zero)]); w = 1 - ss(0.30, 0.66, t) * (1 - ss(B_1, IN + 0.02, t)); bd.arm('L', q, h, w, unit(bd.way('chest', [0.72, 0.25, -0.55])))
    fl = a.fing((0, 'inpocket'), (0.20, 'inpocket'), (0.42, 'slip'), (0.74, 'stride'), (T2 + 0.05, 'stride'), (IN, 'slip'), (IN + 0.24, 'slip'), (long - 0.12, 'inpocket'), (long, 'inpocket')); fr_ = a.fing((0, 'rest'), (0.4, 'rest'), (0.9, 'stride'), (T2, 'stride'), (long - 0.1, 'rest'), (long, 'rest')); Wr.relax(rig, a.R, a.pel, 'L', bd.tips('L', fl, 'knuckles'), w, 0 * t, fps=FPS); bd.see()
    look_ = L_[-3] - 0.16; ex = acting(t, (0, MILD), (0.12, dict(MILD, browOutL=0.4, browOutR=0.4)), (0.8, dict(CALM)), (look_, dict(MILD, browOutL=0.35, browOutR=0.35)), (T3, MILD))
    ex[:, X.CI['blinkL']] = ex[:, X.CI['blinkR']] = blinks(t, ((0.12, 1.0), (look_ + 0.02, 1.0))); fl_ = np.array([0, 0, a.fl]); here = np.stack([g * C, 0 * t, 0 * t], 1); ahead = here + [g * 1.05, -0.24, 0.80] + fl_; k0, k1 = (LOOK[base] + fl_)[None], here + LOOK[base] + fl_; m0, m1 = ss(0.03, 0.10, t)[:, None], ss(look_, look_ + 0.07, t)[:, None]; gz = (k0 * (1 - m0) + ahead * m0) * (1 - m1) + k1 * m1
    hd = a.b.p[:, IX['head']] + [0, 0, 0.10]; gz = eyes(a.R[:, IX['head']], hd, gz, ex); a.CAM = a.CAM + here; a.AT = a.AT + here
    return a.done(fl, fr_, ex, gz, hd, 0 * t, 1 - ss(0.16, 0.36, t) + ss(IN + 0.10, long - 0.14, t), 0 * t, px=g * px, land=np.array(land), cut=np.array([f3, f3 + 2 * b, f3 + 4 * b, f0]))


CLIPS = dict(athletevision=athletevision, attendance=attendance, observex=observex, adraf=adraf, claims=claims, neernaadi=neernaadi, indoor=indoor, mission=mission, cleano=cleano, airdraw=airdraw, courier=courier, tripR=lambda r, l: trip(r, l, 1), tripL=lambda r, l: trip(r, l, -1), oddR=lambda r, l: trip(r, l, 1, 5), oddL=lambda r, l: trip(r, l, -1, 5), restR=lambda r, l: rest(r, l, 'R'), restL=lambda r, l: rest(r, l, 'L'), turn=turn_, youR=lambda r, l: you(r, l, 'R'), youL=lambda r, l: you(r, l, 'L'))


def closed(d, over=18):
    """What he does at a jar is repeated from `cut` to its end: over its last pictures all of him comes back to how he was at `cut`, so that the second time follows on the first."""
    d = dict(d); F = len(d['R']); T = F - 1
    if 'cut' not in d or 'px' in d:
        return d
    u = int(d['cut'][0]); w = ss(T - over, T, np.arange(F, dtype=float))
    for k, x in d.items():
        x = np.asarray(x)
        if x.ndim < 1 or len(x) != F or k[:3] == 'cam' or x.dtype.kind != 'f':
            continue
        if x.shape[-2:] == (3, 3):
            q = rot.from_matrix(x.reshape(-1, 3, 3)); to = rot.from_matrix(np.broadcast_to(x[u], x.shape).reshape(-1, 3, 3)); by = np.repeat(w, x[0].size // 9)[:, None]; d[k] = (rot.from_rotvec((to * q.inv()).as_rotvec() * by) * q).as_matrix().reshape(x.shape).astype(x.dtype); d[k][w == 0] = x[w == 0]
        else:
            v = w.reshape(-1, *[1] * (x.ndim - 1)); d[k] = (x + (x[u] - x) * v).astype(x.dtype)
    return d


def main():
    if '--close' in sys.argv:      # (those that are solved already)
        for n in [x for x in sys.argv[1:] if x[0] != '-']:
            p = os.path.join(B.D, 'P', 'anim', f'shelf_{n}.npz'); d = dict(np.load(p)); e = closed(d); print('CLOSED %-14s' % n, '; '.join('%s %.3f' % (k, np.abs(e[k] - d[k]).max()) for k in e if e[k].dtype.kind == 'f' and np.abs(e[k] - d[k]).max() > 2e-3)); np.savez(p, **e)
        return
    from stage import Look
    a = [x for x in sys.argv[1:] if x[:2] != '--']; rig = Rig(); look = None if '--quick' in sys.argv else Look(rig); ends = {}
    for n in a or CLIPS:
        d = closed(CLIPS[n](rig, look)); np.savez(os.path.join(B.D, 'P', 'anim', f'shelf_{n}.npz'), **d); print('SHELF', n, len(d['R']), 'frames')


if __name__ == '__main__':
    main()
