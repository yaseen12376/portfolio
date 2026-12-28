"""The Work building site: he leans on his model with both hands, as a foreman does over the plans, and gives a hard hat to the one who has none.

  WORK=constructsafe python acts/site.py [--quick]      writes build/3d/character/P/anim/site_hats.npz

Both hands lie on the first-floor deck. The camera has found someone on the boards before it without a hat; he sees it, looks at you: watch this. Finger and thumb take a hat
off the stack on the deck, no bigger than a bottle's cap to him, he looks it over, sets it on their head, and a fingertip taps it down. The check turns from red to green.
He comes up, and two fingers go to the brim of a hat he does not wear. Then his hand lies on the deck again.
Begins and ends in the pose the loops (site_more.py) are made from. His world has the model's mirror image (acts/work_set.py): the page turns his pictures over.

`hat` (frames, 0..1): the hat is in his fingers; `hat_at`, `hat_M`: where, and how it is turned. Before that it is the page's, on the deck; after, on their head."""
import os
import sys

import numpy as np

os.environ.setdefault('WORK', 'constructsafe')
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from acts import work_set as G
from acts.case import Act, E
from acts.moves import *

FPS, LONG = 30, 10.8
SAW, YOU, GO, TAKE, LOOK, OVER, GIVE, TAP, SEE, OUT, TIP, BACK = 0.16, 0.96, 1.96, 2.74, 3.30, 3.92, 5.02, 5.66, 5.96, 6.62, 7.62, 8.62      # he sees it; looks at you; goes; has it; looks it over; carries it; lets go; taps it; sees it is right; comes up; tips his hat; goes back to the deck
FEET = dict(L=(0.024, -0.030, 6.0), R=(-0.150, 0.050, -22.0))
LEFT, RIGHT, OVER_L, OVER_R = (0.75, 0.36), (0.325, 0.30), 0.038, 0.038      # where on the deck his hands lie, and how high their knuckles are over it
HAT = np.array([3.92, 3.40 + 2 * 0.075, -2.98])      # the hat he takes, the top one: the middle of its brim (metres)
HEAD_AT = np.array([2.25, 3.24 + 1.545, -1.55])      # ... and where it goes
SEEN = (2.25, 4.5, -1.55)      # where he looks at them
FLAT = dict(index=(-1, 3, 1, 4), middle=(-3, 4, 1, 0), ring=(-3, 4, 2, -3), little=(-3, 5, 2, -7), thumb=(-10, 4, 2, 4))      # his fingers, lying on it
GRIP = dict(index=(42.9, 42.7, 19.2, 2), middle=(49.6, 44.2, 21, 0), ring=(58, 56, 26, 0), little=(66, 62, 30, 0), thumb=(-4, 40.8, 16.8, 16.1)); IN_HAND = (0.0179, 0.0887, 0.0499)      # hold_ball.py, a ball as wide as the hat
WIDE = dict(index=(30, 34, 15, 4), middle=(36, 36, 17, 0), ring=(52, 50, 24, 0), little=(60, 56, 27, 0), thumb=(-16, 28, 10, 10))      # ... about to close on it, or just open
TWO = dict(index=(-2, 5, 3, 0.5), middle=(0, 5, 3, -1), ring=(70, 84, 42, 0), little=(74, 86, 43, 0), thumb=(16, 44, 28, 28))
BROW = (-0.103, -0.142, 0.768)      # his brow's outer end
HEAD = (-24.0, -21.0)
for n_, v_ in (('flat_deck', FLAT), ('grip_hat', GRIP), ('wide_hat', WIDE), ('two', TWO)):
    POSE.setdefault(n_, v_)


def film(rig, look=None):
    a = Act(rig, LONG, dict(L=[(0, 0, *FEET['L'])], R=[(0, 0, *FEET['R'])]), G.camera, G.LENS); t, k, N, z = a.t, a.k, a.N, np.zeros(a.N); g = G.Set(rig.floor)
    heel = k((0, 0.0), (OVER + 0.2, 0.0), (GIVE - 0.3, 13.0), (SEE, 13.0), (OUT + 0.5, 0.0), (LONG, 0.0)); a.feet = steps(rig, a.prints, t, dict(R=(heel, 0 * t)))
    # ---- his weight: in both hands; in his left alone while the right is away; over the deck; up; and back
    P0, P1, PO, PU = (np.array(x) for x in ((-0.040, 0.092, 0), (-0.028, 0.090, 0), (-0.080, 0.004, 0), (-0.030, 0.046, 0)))
    pel = k((0, P0), (YOU - 0.05, P0), (YOU + 0.5, P0 + [0.006, -0.004, 0]), (GO, P0 + [0.006, -0.004, 0]), (TAKE - 0.1, P1), (LOOK + 0.3, P1 + [0, 0.006, 0]), (GIVE - 0.25, PO), (SEE, PO + [0.002, 0, 0]), (OUT, PO), (OUT + 0.80, PU), (BACK - 0.1, PU), (BACK + 1.05, P0), (LONG, P0)); down = k((0, 0.0), (GO, 0.0), (GO + 0.3, -0.003), (TAKE, 0.0), (OUT, 0.0), (OUT + 0.4, -0.004), (OUT + 0.9, 0.0), (LONG, 0.0))
    pY = k((0, -6.0), (GO, -6.0), (GIVE - 0.2, 2.0), (SEE, 2.0), (OUT + 0.8, -4.0), (BACK, -4.0), (BACK + 1.0, -6.0), (LONG, -6.0)); pU = k((0, -15.0), (GO, -15.0), (TAKE, -16.0), (LOOK + 0.2, -14.0), (GIVE - 0.2, -21.0), (SEE, -21.0), (OUT + 0.8, -9.0), (BACK, -9.0), (BACK + 1.0, -15.0), (LONG, -15.0)); pT = k((0, 1.5), (GO, 1.5), (GIVE - 0.2, 5.5), (SEE, 5.5), (OUT + 0.8, -2.0), (BACK, -2.0), (BACK + 1.0, 1.5), (LONG, 1.5))
    cY = k((0, -8.0), (0.28, -8.0), (0.84, -11.0), (YOU + 0.02, -11.0), (YOU + 0.54, -5.0), (GO - 0.02, -5.0), (TAKE - 0.1, 5.0), (LOOK + 0.2, 0.0), (OVER, 1.0), (GIVE - 0.2, 9.0), (SEE, 8.0), (OUT, 7.0), (OUT + 0.76, -3.0), (TIP, 1.0), (BACK - 0.1, 1.0), (BACK + 1.0, -8.0), (LONG, -8.0))
    cU = k((0, -30.0), (0.30, -30.0), (0.84, -31.5), (YOU + 0.04, -31.0), (YOU + 0.54, -25.5), (GO - 0.02, -25.5), (TAKE - 0.08, -32.0), (LOOK + 0.24, -30.5), (OVER, -30.5), (GIVE - 0.2, -38.0), (TAP, -38.5), (SEE + 0.1, -36.5), (OUT, -34.0), (OUT + 0.80, -17.5), (TIP, -16.5), (TIP + 0.36, -19.0), (BACK - 0.1, -18.0), (BACK + 1.05, -30.0), (LONG, -30.0))
    cT = k((0, -2.0), (YOU, -2.0), (YOU + 0.5, -4.0), (GO, -4.0), (TAKE, 4.0), (LOOK + 0.2, 1.0), (GIVE - 0.2, 9.0), (SEE, 9.0), (OUT + 0.8, -3.0), (TIP + 0.1, -4.5), (BACK, -4.0), (BACK + 1.0, -2.0), (LONG, -2.0))
    hY = k((0, HEAD[0]), (0.20, HEAD[0]), (0.70, -8.0), (YOU - 0.06, -8.0), (YOU + 0.40, 2.0), (GO - 0.10, 2.0), (GO + 0.42, -7.0), (TAKE, -7.0), (LOOK + 0.1, -9.0), (OVER, -9.0), (GIVE - 0.3, -40.0), (TAP, -41.0), (SEE + 0.2, -38.0), (OUT - 0.02, -36.0), (OUT + 0.62, 1.0), (TIP, 3.0), (TIP + 0.34, 0.0), (BACK, 0.0), (BACK + 0.9, HEAD[0]), (LONG, HEAD[0]))
    hU = k((0, HEAD[1]), (0.20, HEAD[1]), (0.70, -31.0), (YOU - 0.04, -31.0), (YOU + 0.42, 1.0), (GO - 0.10, 0.0), (GO + 0.44, -36.0), (TAKE, -37.0), (LOOK + 0.06, -23.0), (OVER - 0.02, -23.0), (GIVE - 0.3, -16.0), (TAP, -17.0), (SEE + 0.2, -11.0), (SEE + 0.44, -16.0), (OUT - 0.02, -12.0), (OUT + 0.66, 0.0), (TIP + 0.04, -1.0), (TIP + 0.34, -9.0), (TIP + 0.80, 0.0), (BACK, 0.0), (BACK + 0.95, HEAD[1]), (LONG, HEAD[1]))
    hT = k((0, 3.0), (0.3, 3.0), (0.7, 1.0), (YOU, 1.0), (YOU + 0.44, -5.0), (GO, -5.0), (TAKE, 5.0), (LOOK + 0.12, -4.0), (OVER, -3.0), (GIVE - 0.2, 5.0), (SEE, 6.0), (SEE + 0.35, -3.0), (OUT, -2.0), (OUT + 0.6, 4.0), (TIP + 0.3, 6.5), (BACK, 5.0), (BACK + 0.9, 3.0), (LONG, 3.0))
    a.body(pel, down, pY, pU, pT, cY, cU, cT, hY, hU, hT, reach=0.9885); b = a.b; hv, cv = (lambda d, w=w: b.way(w, d) for w in ('head', 'chest'))
    a.arms(dict(L=1.0 * (a.br - 0.5) + k((0, 7.0), (GO, 7.0), (GIVE, 8.0), (OUT, 8.0), (OUT + 0.8, 2.0), (BACK, 2.0), (BACK + 1.0, 7.0), (LONG, 7.0)), R=1.0 * (a.br - 0.5) + k((0, 7.0), (GO, 7.0), (TAKE, 4.0), (LOOK, 2.0), (GIVE, 9.0), (SEE, 9.0), (OUT + 0.7, 2.0), (TIP, 5.0), (BACK, 3.0), (BACK + 1.0, 7.0), (LONG, 7.0))))
    # ---- his left lies on the deck all the time
    n = g.way(G.MID, [0, 1, 0]); fl_ = g.way(G.MID, [0.10, 0, 1.0]); HL = b.hand('L', fl_, -n); wl = b.wrist('L', np.repeat((g.roof(*LEFT) + n * OVER_L)[None], N, 0), HL, 'flat_deck', 'knuckles'); b.arm('L', wl, HL, np.ones(N), unit(cv([0.62, 0.55, -0.45]))); fl = a.fing((0, FLAT), (LONG, FLAT))
    # ---- his right: on the deck; the hat, over their head, a tap; the brim of his own; the deck
    fr0 = g.way(G.MID, [-0.62, 0, 1.0]); HR = b.hand('R', fr0, -n); wd = b.wrist('R', np.repeat((g.roof(*RIGHT) + n * OVER_R)[None], N, 0), HR, 'flat_deck', 'knuckles')
    top = np.array([0, 0.035, 0]); Hg = b.hand('R', np.array([0.34, -0.46, -0.82]), np.array([0.70, 0.71, -0.10])); Hs = b.hand('R', np.array([-0.52, -0.62, -0.58]), np.array([0.74, 0.02, -0.67])); hold = lambda q, H: b.wrist('R', np.repeat(g.pt(q + top)[None], N, 0), H, None, IN_HAND)
    wa, wt = hold(HAT + [0, 0.42, -0.06], Hg), hold(HAT, Hg); show = b.p[:, IX['chest']] + cv(np.array([-0.085, -0.250, 0.500]) - rig.J[IX['chest']]); Hv = b.hand('R', cv([0.30, -0.52, 0.30]), cv([0.62, 0.55, -0.40])); wv = b.wrist('R', show, Hv, None, IN_HAND)
    wo, wg = hold(HEAD_AT + [0, 0.70, 0], Hs), hold(HEAD_AT, Hs)
    Hp = b.hand('R', np.array([-0.54, -0.60, -0.59]), np.array([0.62, 0.10, -0.78])); tap = np.sin(np.pi * np.clip((t - TAP + 0.13) / 0.30, 0, 1)) ** 2; wp = b.wrist('R', np.repeat(g.pt(HEAD_AT + [0.02, 0.62, 0.05])[None], N, 0) - np.outer(tap, n) * K_(0.40), Hp, 'point', 0)
    flick = S5(TIP + 0.26, TIP + 0.62, t)[:, None]; H2 = b.hand('R', hv([0.52, -0.08, 0.85]) * (1 - flick) + hv([0.16, -0.44, 0.88]) * flick, hv([0.50, -0.66, -0.56]) * (1 - flick) + hv([0.52, -0.76, -0.38]) * flick); w2 = b.wrist('R', b.on('head', BROW) + hv([-0.045, -0.085, 0.020]) * flick, H2, 'two', 0)
    wc = b.p[:, IX['chest']] + cv(np.array([-0.215, -0.185, 0.505]) - rig.J[IX['chest']])
    q_, h_ = b.path([(0, wd, HR, b.zero), ((GO, GO + 0.56), wa, Hg, cv([0, -0.004, 0.014])), ((GO + 0.44, TAKE), wt, Hg, b.zero), (TAKE + 0.06, wt, Hg, b.zero), ((TAKE + 0.08, LOOK + 0.10), wv, Hv, cv([-0.010, 0.0, 0.0])), (OVER - 0.04, wv, Hv, b.zero), ((OVER, GIVE - 0.30), wo, Hs, cv([0, -0.010, 0.030])), ((GIVE - 0.38, GIVE - 0.03), wg, Hs, b.zero), (GIVE + 0.05, wg, Hs, b.zero), ((GIVE + 0.09, GIVE + 0.42), wp, Hp, b.zero), (SEE + 0.06, wp, Hp, b.zero),
                     ((SEE + 0.12, OUT + 0.34), wc, slerp(Hp, H2, np.full(N, 0.5)), cv([-0.010, -0.010, 0.020])), ((OUT + 0.22, TIP), w2, H2, cv([-0.020, -0.030, 0.0])), (BACK - 0.06, w2, H2, b.zero), ((BACK - 0.04, BACK + 1.10), wd, HR, cv([-0.030, -0.045, 0.030]))])
    m = lambda *v: gaussian_filter1d(k(*v), 3)[:, None]; b.arm('R', q_, h_, np.ones(N), unit(unit(cv([-0.62, 0.55, -0.45])) * m((0, 1.0), (GO + 0.1, 1.0), (GO + 0.6, 0.35), (LOOK, 0.0), (BACK + 0.2, 0.0), (BACK + 0.9, 1.0), (LONG, 1.0)) + unit(cv([-0.66, 0.20, -0.72])) * m((0, 0.0), (GO + 0.1, 0.0), (GO + 0.6, 0.65), (LOOK, 1.0), (OVER, 1.0), (GIVE - 0.2, 0.0), (OUT, 0.0), (OUT + 0.7, 1.0), (BACK + 0.2, 1.0), (BACK + 0.9, 0.0), (LONG, 0.0)) + unit(cv([-0.80, 0.45, -0.28])) * m((0, 0.0), (OVER, 0.0), (GIVE - 0.2, 1.0), (OUT, 1.0), (OUT + 0.7, 0.0), (LONG, 0.0))))
    fr = a.fing((0, FLAT), (GO + 0.10, FLAT), (GO + 0.46, 'wide_hat'), (TAKE - 0.14, 'wide_hat'), (TAKE + 0.02, 'grip_hat'), (GIVE, 'grip_hat'), (GIVE + 0.14, 'wide_hat'), (TAP - 0.22, 'point'), (SEE + 0.10, 'point'), (OUT + 0.24, 'rest'), (TIP - 0.16, 'two'), (BACK, 'two'), (BACK + 0.56, 'rest'), (BACK + 1.02, FLAT), (LONG, FLAT))
    deck = 1 - ss(GO, GO + 0.16, t) + ss(BACK + 0.96, BACK + 1.10, t); has = ss(TAKE - 0.12, TAKE, t) * (1 - ss(GIVE + 0.04, GIVE + 0.16, t)); tapping = ss(TAP - 0.20, TAP - 0.08, t) * (1 - ss(SEE, SEE + 0.12, t)); tip = ss(TIP - 0.10, TIP, t) * (1 - ss(BACK - 0.1, BACK + 0.05, t)); tR = np.where((deck > 0.5)[:, None], b.tips('R', fr, 'knuckles'), np.where((has > 0.02)[:, None], b.tips('R', fr, IN_HAND), b.tips('R', fr, 0)))
    loose = ss(GO + 0.05, GO + 0.35, t) * (1 - ss(BACK + 0.70, BACK + 1.05, t)); Wr.relax(rig, a.R, a.pel, 'R', tR, np.clip(deck + has + tapping + tip, 0, 1), 0 * t, fps=FPS, keep=(0.8 - 0.32 * loose)[:, None] * np.ones(3)); Wr.relax(rig, a.R, a.pel, 'L', b.tips('L', fl, 'knuckles'), np.ones(N), 0 * t, fps=FPS, keep=Wr.SURFACE); b.see()
    if look is not None:
        for win in ((TAKE, OVER + 0.3), (OUT, TIP), (BACK, BACK + 1.0)):
            b.give(look, 'R', 'body', win, fr, 0.004, on=1 - np.clip(deck + tip, 0, 1))
    # ---- the hat, in his fingers: upright on the deck and on their head, leaning with his hand between
    j = IX['hand.R']; F_ = rig.hands[1].F; mid = b.p[:, j] + np.einsum('fij,j->fi', a.R[:, j], np.asarray(IN_HAND) @ F_); up = np.array([0, 0, 1.0]); level = 1 - ss(TAKE + 0.10, LOOK + 0.05, t) * (1 - ss(OVER + 0.1, GIVE - 0.4, t)); own = np.einsum('fij,fkj->fik', a.R[:, j], Hs); lean = slerp(np.tile(np.eye(3), (N, 1, 1)), own, 0.55 * (1 - level)); hat_at = mid - np.einsum('fij,j->fi', lean, up) * top[1] * G.K; hat = ((t >= TAKE) & (t < GIVE)).astype(float)
    # ---- his face, and what he looks at
    us = a.CAM + darts(t, 12, 0.0) * a.win[:, None]
    small = dict(E['small'], browOutR=0.35, browOutL=0.3, knit=0.15); saw = dict(E['notice'], knit=0.35, browInL=0.3, browInR=0.3, smileL=0.15, smileR=0.10, press=0.2); watch = dict(E['small'], browOutL=0.95, browOutR=0.40, browInL=0.35, smileL=0.55, smileR=0.75, squintR=0.25); into = dict(E['small'], browOutR=0.4, browOutL=0.3, smileL=0.35, press=0.4); neat = dict(E['small'], browOutL=0.6, browOutR=0.5, smileL=0.6, smileR=0.4); care = dict(E['focus'], browInL=-0.3, browInR=-0.2, press=0.55, smileL=0.35, frown=0.0, knit=0.35); good = dict(E['warm'], smileL=0.85, smileR=0.65, browOutL=0.45, browOutR=0.45)
    ex = acting(t, (0, small), (SAW, saw), (YOU, watch), (GO - 0.02, into, 1.1), (LOOK - 0.02, neat), (OVER + 0.16, care), (SEE - 0.04, good), (OUT + 0.40, 'warm'), (TIP + 0.20, dict(E['warm'], smileL=0.95, smileR=0.75, browOutL=0.5, browOutR=0.6)), (BACK + 0.1, small, 1.2)); bl = blinks(t, ((YOU + 0.04, 1.0), (GO + 0.16, 1.0), (LOOK + 0.02, 1.0), (SEE + 0.02, 1.0), (OUT + 0.24, 1.1), (TIP + 0.44, 1.2), (BACK + 0.22, 1.0)))
    ex[:, X.CI['blinkL']] = ex[:, X.CI['blinkR']] = bl; eye = b.p[:, IX['head']] + [0, 0, 0.10]; to = lambda q: eye + 4.0 * unit(g.pt(np.array(q, float)) - eye); rest = to(ROOM); mine = eye + 4.0 * unit(mid - eye)
    gz, hd = a.gaze(ex, rest, (SAW, to(SEEN)), (YOU, us), (GO + 0.04, to(HAT)), (TAKE + 0.24, mine), (OVER + 0.06, to(HEAD_AT)), (OUT + 0.28, us), (BACK + 0.10, rest))
    d = a.done(fl, fr, ex, gz, hd, z, z, z, hat=hat, hat_at=hat_at, hat_M=lean, marks=np.array([SAW, YOU, GO, TAKE, LOOK, OVER, GIVE, TAP, SEE, OUT, TIP, BACK])); p = b.p
    i0, i1 = round(TAKE * FPS), round(GIVE * FPS) - 1; pg = lambda q: g.see(q)[..., :2]; print('  the hat: %.1f px from where the page has it when he takes it, %.1f when he lets it go' % tuple(np.linalg.norm(pg(hat_at[i]) - pg(g.pt(q))) for i, q in ((i0, HAT), (i1, HEAD_AT))))
    kn = p[:, IX['hand.L']] + np.einsum('fij,fj->fi', a.R[:, IX['hand.L']], b.tips('L', fl, 'knuckles')); q = np.linalg.norm(kn - kn[0], axis=1) * G.SIZE; print('  the knuckles of his left stay on the deck within %.1f px (worst at %.2f s)' % (q.max(), t[q.argmax()])); return d


K_ = lambda m_: m_ * G.K      # metres of the model, in his world
ROOM = (1.6, 1.0, 1.6)      # where he looks while nothing asks for him: over the groundworks

if __name__ == '__main__':
    from stage import Look
    rig = Rig(); d = film(rig, None if '--quick' in sys.argv else Look(rig)); np.savez(os.path.join(B.D, 'P', 'anim', 'site_hats.npz'), **d); print('ACT', len(d['R']), 'frames; its ends apart by %.3f px' % (np.linalg.norm(d['joints'][0] - d['joints'][-1], axis=1).max() * PX))
