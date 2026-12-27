"""The Hero. Two seconds that play when the page opens, then six the scroll moves through.

  python acts/hero.py [name]      writes build/3d/character/P/anim/hero.npz

opening  deep in thought, a hand on his beard; his eyes find you, then his head.
scroll   the camera goes round him to his left and away. He keeps you in sight and pushes his glasses up; a sheet of glass passes between
         you; when you are past the way he stands he turns after you, three small steps, and is at ease, a hand in his pocket.
         A light comes on over one shoulder, he looks; over the other, he looks; the third finds him. He smiles at you.

On the floor, angles are the camera's: 0 in front of the plinth (-y), + round to his left (+x)."""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import expressions as X
import wrist as Wr
from acts.poses import CHIN_R
from acts.test_film import HANG, RIM
from clear import *
from walkbase import *
import pose  # noqa: F401  (its hand shapes)

FPS, OPEN, RUN = 30, 60, 180
N = OPEN + RUN
t = np.arange(N) / FPS
u = t - OPEN / FPS                                # the scroll's own clock: 0 where it starts
LENS, SIZE = 50.0, (1920, 1080)
S5 = lambda a, b, x: (lambda w: w ** 3 * (10 - 15 * w + 6 * w * w))(np.clip((x - a) / (b - a), 0, 1))

# ---- our camera
AZ = -80 + 80 * S5(0.08, 3.25, u)
FAR = 1.80 + 1.52 * S5(0.25, 3.40, u) + 0.06 * S5(3.4, 6.0, u)
side = np.stack([np.cos(np.radians(AZ)), np.sin(np.radians(AZ)), 0 * t], 1); out = np.stack([np.sin(np.radians(AZ)), -np.cos(np.radians(AZ)), 0 * t], 1)


def camera(floor):
    aside = 0.185 * (1 - S5(0.5, 2.9, u)); at = -side * aside[:, None]; at[:, 2] = floor + keys(u, (-2, 0.930), (0.3, 0.930), (3.3, 0.670), (6, 0.660)); eye = at + out * FAR[:, None]; eye[:, 2] = floor + keys(u, (-2, 1.030), (0.3, 1.030), (3.3, 1.010), (6, 1.000)); return eye, at


def steps(rig, prints):
    """prints: {side: [(from, to, x, y, yaw[, bow])]}: where each foot is put down, when it is on its way there, and how far it swings out round the
    foot he stands on (to its own right, seen along its way; negative: to its left). Returns {side: (ankle, foot, toe, on)}."""
    r = {}; J = rig.J; fl = rig.floor
    for s, P in prints.items():
        a, b = J[IX['foot.' + s]], J[IX['toe.' + s]]; fw = unit((b - a) * [1, 1, 0]); heel, ball, tip = a - fw * 0.036, b * 1.0, b + fw * 0.040; heel[2] = ball[2] = tip[2] = fl; xy = np.repeat(np.array(P[0][2:4], float)[None], N, 0); yaw = np.full(N, float(P[0][4])); up = np.zeros(N); air = np.zeros(N); on = np.ones(N, bool)
        for (_, _, x0, y0, w0, *_), (ta, tb, x1, y1, w1, *bow) in zip(P[:-1], P[1:]):
            v = np.clip((u - ta) / (tb - ta), 0, 1); m = S5(0.08, 1.0, v); xy += m[:, None] * [x1 - x0, y1 - y0]; xy += (np.sin(np.pi * m) ** 1.3 * (bow[0] if bow else 0))[:, None] * unit(np.array([y1 - y0, x0 - x1])); yaw += S5(0.0, 0.94, v) * (w1 - w0); far = np.hypot(x1 - x0, y1 - y0); on &= ~((v > 0.02) & (v < 0.98))
            d = tb - ta; peel = ss(ta - 0.16, ta + 0.20 * d, u) * (1 - ss(ta + 0.24 * d, ta + 0.80 * d, u)); up -= (15 + 60 * far) * peel; up += 7.0 * ss(ta + 0.62 * d, ta + 0.86 * d, u) * (1 - ss(tb - 0.02, tb + 0.10, u)); air += (0.016 + 0.05 * far) * np.sin(np.pi * np.clip(v * 1.04 - 0.02, 0, 1)) ** 1.5
        up = gaussian_filter1d(up, 1.9); air = gaussian_filter1d(air, 1.2); Rf = turn(yaw, up); Rt = turn(yaw, np.where(up < 0, 0.12 * up, up)); lo = np.stack([np.einsum('fij,j->fi', Rf, x - b)[:, 2] for x in (heel, ball)] + [np.einsum('fij,j->fi', Rt, x - b)[:, 2] for x in (tip, ball)], 1).min(1); bp = np.c_[xy, fl - lo + air]; r[s] = (bp - np.einsum('fij,j->fi', Rf, b - a), Rf, Rt, on)
    return r


def film(rig=None, look=None):
    rig = rig or Rig(); CAM, AT = camera(rig.floor); place = lambda yaw, x, y, w: (*(turn(np.array([yaw]))[0] @ [x, y, 0])[:2], yaw + w); W0, W1 = -56.0, 12.0
    # ---- feet: thinking, his weight on the right; three small steps round to his left; then weight on the left, the right one out
    L0, R0 = place(W0, 0.090, -0.050, 20), place(W0, -0.050, 0.020, -8); Lm = place(-24, 0.120, -0.050, 20); R1 = place(W1, -0.120, -0.055, -24); L1 = place(W1, 0.058, 0.000, 16)
    feet = steps(rig, dict(L=[(0, 0, *L0), (1.48, 2.02, *Lm, 0.020), (2.54, 3.02, *L1)], R=[(0, 0, *R0), (2.00, 2.56, *R1, 0.040)])); on = {s: feet[s][3] for s in 'LR'}
    br = breath(t, 3.7, 0.4); R = np.tile(np.eye(3), (N, len(BONES), 1, 1))
    # ---- hips and chest: the chest goes first, the hips come with the step
    pY = keys(u, (-2, W0 - 4), (1.42, W0 - 4), (1.98, -32), (2.52, -3), (2.98, 13), (3.5, 16), (6, 16)) + life(t, 1, 0.5)
    pT = keys(u, (-2, 3.4), (1.30, 3.4), (1.62, 4.4), (2.02, -2.4), (2.30, -3.2), (2.58, 2.0), (2.98, -4.6), (3.45, -6.2), (6, -6.0)) + life(t, 2, 0.25)
    pU = keys(u, (-2, 0.5), (1.4, 0.5), (2.0, -1.5), (2.9, 0.5), (6, 1.0))
    R[:, 0] = turn(pY, pU, pT)
    cY = keys(u, (-2, W0 + 2), (-1.15, W0 + 2), (-0.55, W0 - 5), (0.9, W0 - 4), (1.30, W0), (1.88, -20), (2.42, 6), (2.92, 14), (3.40, 9), (3.60, 9), (3.98, 0), (4.16, 0), (4.60, 12), (4.78, 11), (5.25, 5), (6, 5)) + life(t, 3, 0.6)
    cU = keys(u, (-2, -1.8), (-1.15, -1.8), (-0.55, 1.2), (0.5, 0.6), (0.95, 1.8), (1.35, 0.8), (1.62, -1.6), (2.2, 0.4), (2.9, 1.8), (4.70, 1.8), (4.95, 3.2), (5.12, 0.8), (5.60, 4.2), (6, 3.6)) + 1.1 * (br - 0.5)
    cT = keys(u, (-2, -4.2), (1.2, -3.4), (1.7, -1.0), (2.1, 2.4), (2.55, -1.2), (3.0, 4.0), (3.5, 5.0), (6, 5.0)) + life(t, 4, 0.3)
    R[:, IX['chest']] = turn(cY, cU, cT); R[:, IX['waist']] = half(R[:, 0], R[:, IX['chest']], 0.5)
    # ---- where his weight is: over the right, over the left as the right comes round, back, and at ease on the left
    an = {s: feet[s][0] for s in 'LR'}; ov = lambda q, yaw, dx, dy: np.r_[q[:2], 0] + turn(np.array([yaw]))[0] @ [dx, dy, 0]; ankle = lambda q, s: np.r_[np.array(q[:2]), 0] - turn(np.array([q[2]]))[0] @ ((rig.J[IX['toe.' + s]] - rig.J[IX['foot.' + s]]) * [1, 1, 0])
    Pa, Pb, Pc, Pd = ov(ankle(R0, 'R'), W0, 0.024, 0.004), ov(ankle(Lm, 'L'), -24, -0.020, 0.004), ov(ankle(R1, 'R'), W1, 0.044, 0.004), ov(ankle(L1, 'L'), W1, -0.018, 0.004); sway = life(t, 5, 0.0024)[:, None] * side + life(t, 6, 0.0018)[:, None] * out
    pel = keys(u, (-2, Pa), (1.22, Pa), (1.60, Pa + 0.10 * (Pa - Pb)), (2.10, Pb), (2.34, Pb), (2.64, Pc), (2.76, Pc), (3.30, Pd), (6, Pd)) + sway; pel[:, 2] = rig.J[0, 2]
    pel[:, 2] = tall(rig, R, pel, feet, on, 0.9965, FPS) + keys(u, (-2, 0.0036), (1.25, 0.0036), (1.55, -0.0050), (2.05, -0.0020), (2.52, -0.0040), (2.95, -0.0050), (3.45, 0.0036), (4.72, 0.0036), (5.05, -0.0008), (5.50, 0.0042), (6, 0.0036)) + 0.0011 * (br - 0.5)
    # ---- head: eyes, then head, then chest; he keeps you in sight as far as a neck goes
    p = rig.fk(R, pel); hd = p[:, IX['head']] + [0, 0, 0.10]; to = CAM - hd; cam = np.degrees(np.unwrap(np.arctan2(to[:, 0], -to[:, 1]))); camu = np.degrees(np.arctan2(to[:, 2], np.hypot(to[:, 0], to[:, 1]))); near = cY + 52 * np.tanh((follow(cam, 1 / FPS, 1.7, 0.95) - cY) / 52)
    see = keys(u, (-2, 0.0), (-1.18, 0.0), (-0.60, 1.0), (6, 1.0)); gl = keys(u, (-2, 0.0), (3.72, 0.0), (4.02, 1.0), (4.16, 1.0), (4.62, 0.0), (6, 0.0)); gr_ = keys(u, (-2, 0.0), (4.18, 0.0), (4.64, 1.0), (4.76, 1.0), (5.20, 0.0), (6, 0.0))
    hY = (W0 + 18 + life(t, 7, 1.0)) * (1 - see) + (near + keys(u, (-2, 8), (0.8, 8), (2.6, 0), (6, 0))) * see; hY = hY * (1 - gl - gr_) - 32 * gl + 24 * gr_
    hU = (6.0 + keys(u, (-2, 0.0), (-1.3, 1.2))) * (1 - see) + 0.8 * camu * see + keys(u, (-2, 0.0), (0.82, 0.0), (1.02, -2.5), (1.32, 3.0), (1.75, 0.0), (3.72, 0.0), (4.0, 5.0), (4.2, 4.0), (4.55, 5.5), (4.80, 5.0), (4.98, 9.0), (5.12, 7.0), (5.42, -2.4), (5.75, 1.2), (6, 0.8)) + life(t, 8, 0.6)
    hT = keys(u, (-2, 6.0), (-1.18, 6.0), (-0.55, -3.0), (0.7, -2.2), (1.7, -2.0), (2.4, 2.5), (3.2, -2.0), (3.72, -2.0), (4.02, 3.0), (4.2, 3.0), (4.58, -3.0), (4.8, -3.0), (5.45, -5.0), (6, -4.2)) + life(t, 9, 0.5)
    R[:, IX['head']] = turn(hY, hU, hT); R[:, IX['neck']] = half(R[:, IX['chest']], R[:, IX['head']], 0.45)
    # ---- arms: they hang, and trail the turn
    spin = follow(np.gradient(cY) * FPS, 1 / FPS, 1.9, 0.65); late = follow(spin, 1 / FPS, 2.4, 0.75); lean = turn(cY, 0.25 * cU, 0.35 * cT)
    for s, g in (('L', 1), ('R', -1)):
        sh = keys(u, (-2, 3.0 if s == 'R' else 0.0), (0.7, 3.0 if s == 'R' else 0.0), (1.05, 7.0 if s == 'R' else 0.0), (1.9, 0.0), (4.80, 0.0), (5.0, 1.8), (5.35, 0.0), (6, 0.0)) + 0.8 * br; R[:, IX['clav.' + s]] = R[:, IX['chest']] @ turn(0 * t, 0, -g * sh)
        R[:, IX['uparm.' + s]] = lean @ turn(0 * t, 3.5 - g * 0.085 * spin, -g * (1.5 + 0.030 * np.abs(spin))); R[:, IX['loarm.' + s]] = R[:, IX['uparm.' + s]] @ turn(0 * t, 12 + 0.07 * np.abs(late), 0); R[:, IX['hand.' + s]] = R[:, IX['loarm.' + s]] @ turn(0 * t, 5.0, 0)
    knee = {s: yawof(feet[s][1]) * 0.62 + pY * 0.38 for s in 'LR'}; p = carry(rig, R, pel, feet, knee)
    # ---- hands by their fingertips
    head, hq, J = R[:, IX['head']], p[:, IX['head']], rig.J; hv = lambda d: np.einsum('fij,j->fi', head, np.asarray(d, float)); on_ = lambda q: hq + hv(np.asarray(q, float) - J[IX['head']]); ch = lambda d: np.einsum('fij,j->fi', R[:, IX['chest']], np.asarray(d, float)); pv = lambda d: np.einsum('fij,j->fi', R[:, 0], np.asarray(d, float)); zero = np.zeros((N, 3))
    pose_ = lambda *k: keys(u, *[(a, handvec(POSE[n])) for a, n in k]); slide = keys(u, (-2, 0.0060), (1.06, 0.0060), (1.12, 0.0064), (1.36, 0.0), (6, 0.0))
    fr = pose_((-2, 'chin'), (0.40, 'chin'), (0.86, 'push'), (1.40, 'push'), (1.78, 'rest'), (3.0, 'rest'), (6, 'rest')); fl = pose_((-2, 'rest'), (2.45, 'rest'), (2.85, 'slip'), (3.17, 'slip'), (3.57, 'inpocket'), (6, 'inpocket'))

    def path(ks):
        """[(moment, points per frame, turns per frame, bow)]: from each to the next, resting at each."""
        q, h = ks[0][1].copy(), ks[0][2].copy()
        for (ta, _, _, _), (tb, P_, H_, arc) in zip(ks[:-1], ks[1:]):
            w = S5(ta, tb, u); q = q * (1 - w[:, None]) + P_ * w[:, None] + np.sin(np.pi * w)[:, None] * arc; h = slerp(h, H_, w)
        return q, h

    def arm(s, target, turned, w, pole):
        Q = R.copy(); pp = rig.fk(Q, pel); rig.limb(Q, pp, s, 'arm', target, unit(pole), turned)
        for b in ('uparm', 'loarm', 'hand'):
            R[:, IX[b + '.' + s]] = slerp(R[:, IX[b + '.' + s]], Q[:, IX[b + '.' + s]], w)

    mid = lambda s: unit(p[:, IX['loarm.' + s]] - (p[:, IX['uparm.' + s]] + p[:, IX['hand.' + s]]) / 2)
    # his right: thumb and finger on the beard, then the rim of his glasses, then down
    rub = 0.0035 * np.sin(2 * np.pi * 0.55 * t) * (1 - ss(-1.35, -0.95, u)); i = IX['hand.R']; H1 = handturn(rig, 1, hv(CHIN_R['fingers']), hv(CHIN_R['palm'])); H2 = handturn(rig, 1, hv([0.26, -0.22, 0.94]), hv([0.80, 0.56, -0.10])); w1 = wristfor(rig, 1, on_(CHIN_R['at']) + hv([0.15, 0, 1.0]) * rub[:, None], H1, POSE['chin'], 0); w2 = wristfor(rig, 1, on_(RIM) - hv([0, 0, 1.0]) * slide[:, None], H2, POSE['push'], 0)
    q, h = path([(0.38, w1, H1, zero), (1.05, w2, H2, ch([-0.030, -0.020, -0.012])), (1.37, w2, H2, zero), (2.42, p[:, i].copy(), R[:, i].copy(), ch([-0.030, -0.052, -0.030]))]); h = slerp(h, handturn(rig, 1, ch([0.16, -0.62, -0.62]), ch([0.86, 0.10, -0.10])), 0.80 * np.sin(np.pi * S5(1.40, 2.40, u))); d1 = ss(1.44, 2.25, u)[:, None]; low = (ss(1.38, 1.70, u) * (1 - ss(1.85, 2.35, u)))[:, None]; pole = (unit(ch([-0.42, -0.10, -0.90])) * (1 - d1) + mid('R') * d1) * (1 - low) + unit(ch([-0.16, 0.42, -0.90])) * low; arm('R', q, h, 1 - ss(2.40, 2.58, u), pole); p = rig.fk(R, pel)
    # his left: over the pocket, then down into it
    j = IX['hand.L']; in_ = p[:, 0] + pv(np.array([0.089, -0.045, 0.172]) - J[0]); HP = handturn(rig, 0, pv([-0.26, -0.14, -0.955]), pv([-0.93, 0.32, 0.18])); wp = wristfor(rig, 0, in_, HP, POSE['inpocket'], 'knuckles'); HQ = handturn(rig, 0, pv([-0.02, -0.22, -0.97]), pv([-0.95, 0.30, 0.05])); wq = wristfor(rig, 0, in_ - pv([-0.24, -0.10, -0.96]) * 0.092 + pv([0.006, -0.006, 0.0]), HQ, POSE['inpocket'], 'knuckles')
    q, h = path([(2.31, p[:, j].copy(), R[:, j].copy(), zero), (2.97, wq, HQ, pv([0.040, -0.010, 0.004])), (3.47, wp, HP, zero)]); d2 = ss(2.31, 3.07, u)[:, None]; arm('L', q, h, ss(2.23, 2.37, u), mid('L') * (1 - d2) + unit(ch([0.66, 0.70, -0.25])) * d2); p = rig.fk(R, pel)
    # ---- wrists share the turn with the arm, and loose hands trail it
    tipof = lambda i_, fv, f: np.stack([rig.hands[i_].tip(fv[k], f)[0] - J[IX['hand.' + 'LR'[i_]]] for k in range(N)]) if f != 'knuckles' else np.repeat(((rig.hands[i_].wr + (0.5 * (rig.hands[i_].fing[1]['k'] + rig.hands[i_].fing[2]['k'])) @ rig.hands[i_].F * rig.hands[i_].s) - J[IX['hand.' + 'LR'[i_]]])[None], N, 0)
    heldR = np.maximum(1 - ss(0.35, 0.62, u), ss(0.77, 1.05, u) * (1 - ss(1.38, 1.68, u))); heldL = ss(2.62, 2.95, u); loose = dict(R=HANG * ss(1.8, 2.5, u), L=HANG * (1 - ss(2.45, 2.95, u)))
    for s, tp, hl in (('R', tipof(1, fr, 0), heldR), ('L', tipof(0, fl, 'knuckles') * ss(1.0, 2.2, u)[:, None], heldL)):
        Wr.relax(rig, R, pel, s, tp, hl, loose[s], fps=FPS)
    p = rig.fk(R, pel)
    if look is not None:      # hands give way to his clothes
        fg = dict(L=fl, R=fr)
        for s, what, win, room in (('L', 'jeans', (0, OPEN / FPS + 2.72), 0.004), ('R', 'jeans', (OPEN / FPS + 1.7, N / FPS), 0.004), ('R', 'body', (OPEN / FPS + 1.3, OPEN / FPS + 2.6), 0.004), ('L', 'body', (OPEN / FPS + 2.3, OPEN / FPS + 3.07), 0.002)):
            off = clear(rig, look, R, pel, s, fg[s], what, win, room); i_ = IX['hand.' + s]; w = ss(0.02, 0.60, gaussian_filter1d(maximum_filter1d((np.linalg.norm(off, axis=1) > 1e-4).astype(float), 25), 6.0, mode='nearest')); print('  hand', s, 'gives way to the', what, 'by up to %.1f px' % (np.linalg.norm(off, axis=1).max() * 560)); arm(s, p[:, i_] + off, R[:, i_].copy(), w, mid(s)); p = rig.fk(R, pel)
    for s in 'LR':
        a = Wr.angles(rig, R, p, s); print('  wrist', s, 'bend %+.0f..%+.0f tilt %+.0f..%+.0f twist %+.0f..%+.0f' % tuple(v for k in range(3) for v in (a[:, k].min(), a[:, k].max())), ' past a limit:', int(Wr.over(a).sum()) if np.ndim(Wr.over(a)) else Wr.over(a))
    # ---- face and eyes
    ex = acting(u, (-2, 'think'), (-1.12, 'notice'), (-0.55, 'small', 1.2), (0.72, dict(X.E['focus'], knit=0.55, squintL=0.5, squintR=0.5, frown=0.2)), (1.40, 'small'), (2.45, 'warm', 1.3), (3.70, 'notice'), (4.86, dict(X.E['notice'], squintL=0.5, squintR=0.55, smileL=0.55, smileR=0.45, wideL=0.0, wideR=0.0)), (5.16, 'grin', 1.15)); bl = np.zeros(N)
    for b, long in ((-1.10, 0.9), (0.98, 1.25), (3.66, 0.9), (4.92, 1.3)):
        d = u - b; bl = np.maximum(bl, np.where(d < 0, ss(-0.085, -0.005, d), 1 - ss(0.035 * long, 0.19 * long, d)))
    ex[:, X.CI['blinkL']] = bl; ex[:, X.CI['blinkR']] = bl; head = R[:, IX['head']]; hd = p[:, IX['head']] + [0, 0, 0.10]
    dart = np.zeros((N, 3)); g = np.random.default_rng(4); at_ = np.cumsum(np.r_[-0.9, g.uniform(0.5, 1.3, 14)])      # small jumps between your eyes
    for a_, b_ in zip(at_[:-1], at_[1:]):
        dart[(u >= a_) & (u < b_)] = g.normal(0, 1, 3) * [0.045, 0.045, 0.030]
    look_ = lambda yaw, up: hd + np.stack([np.sin(np.radians(yaw)) * np.cos(np.radians(up)), -np.cos(np.radians(yaw)) * np.cos(np.radians(up)), np.sin(np.radians(up))], 1) * 3.0; jump = lambda a: ss(a, a + 0.07, u)[:, None]
    gaze = look_(keys(u, (-2, W0 + 40), (-1.62, W0 + 40), (-1.55, W0 + 31), (6, W0 + 31)), keys(u, (-2, 17.0), (-1.62, 17.0), (-1.55, 13.0), (6, 13.0)))
    for a, q in ((-1.18, CAM + dart), (3.64, look_(hY * gl - 58 * gl + (cam - 30) * (1 - gl), 12 + 0 * t)), (4.18, look_(27 * gr_ + 22 + 0 * t, 14 + 0 * t)), (4.78, look_(cam + 4, 30 + 0 * t)), (5.14, CAM + dart)):
        gaze = gaze * (1 - jump(a)) + q * jump(a)
    v = np.einsum('fji,fj->fi', head, gaze - hd); r = np.linalg.norm(v, axis=1); off = np.degrees(np.arccos(np.clip(-v[:, 1] / r, -1, 1))); most = 27.0 * np.tanh(off / 27.0); k = np.sin(np.radians(most)) / np.maximum(np.sin(np.radians(off)), 1e-6); v = np.stack([v[:, 0] / r * k, -np.cos(np.radians(most)), v[:, 2] / r * k], 1); gaze = np.where((off > 3)[:, None], hd + np.einsum('fij,fj->fi', head, v) * r[:, None], gaze)      # no further than eyes go
    g_ = np.einsum('fji,fj->fi', head, gaze - hd); ex[:, X.CI['lid']] += np.clip(np.degrees(np.arctan2(g_[:, 2], np.hypot(g_[:, 0], g_[:, 1]))) / 28, -1, 0.6)
    F_ = dict(R=R, root=pel, joints=p, fingersL=fl, fingersR=fr, face=ex, gaze=gaze, slide=slide, fps=FPS, floor=rig.floor, cam=CAM, cam_at=AT, cam_lens=LENS, size=np.array(SIZE), pocketL=ss(3.11, 3.27, u), pocketR=0 * t, onL=on['L'], onR=on['R'], head=hd, az=AZ)
    # ---- what the room does (hero_set.py): left, right, him, the near sheet; how wide open the lens is; the camera close to ours
    flick = lambda a: 0.16 * ss(a - 0.03, a + 0.03, u) + 0.60 * ss(a + 0.02, a + 0.19, u) + 0.24 * ss(a + 0.12, a + 0.55, u); F_['lights'] = np.stack([flick(3.60), flick(4.14), flick(4.74), 0.25 + 0.55 * ss(0.5, 1.1, u) * (1 - ss(2.0, 2.8, u))], 1); F_['blur'] = keys(u, (-2, 0.75), (0.2, 0.75), (1.5, 0.42), (3.3, 0.18), (6, 0.15)); F_['watch'] = u > 2.2
    return F_


if __name__ == '__main__':
    from stage import Look
    rig = Rig(); d = film(rig, Look(rig)); np.savez(os.path.join(B.D, 'P', 'anim', (sys.argv[1] if len(sys.argv) > 1 else 'hero') + '.npz'), **d); print('ACT', len(d['R']), 'frames')
