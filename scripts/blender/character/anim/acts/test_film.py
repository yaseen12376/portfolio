"""The test of how he moves, 10 seconds: he stands thinking, notices you, pushes his glasses up, walks four steps over, and opens a hand.

  python acts/test_film.py      writes build/3d/character/P/anim/test_film.npz (his bones, fingers, face, eyes and glasses per frame)"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import expressions as X
import wrist as Wr
from mocap import Clip
from walkbase import *
from clear import *

FPS, N = 30, 300
t = np.arange(N) / FPS
YAW = 37.0                                        # the way he walks: toward us, to the right of the picture
START = np.array([-0.74, 0.62, 0.0])
SWING = 66.0      # degrees for each unit between his feet
LENS, SIZE = 60.0, (1080, 1080)
high = keys(t, (0, 0.93), (2.9, 0.90), (4.7, 1.49), (6.6, 1.47), (10, 1.42)); aim = keys(t, (0, [-0.68, 0.60, 0.555]), (2.9, [-0.67, 0.60, 0.565]), (4.6, [-0.44, 0.22, 0.350]), (6.4, [-0.20, 0.0, 0.350]), (10, [-0.225, 0.0, 0.346])); back = np.array([0.055, -1.0, 0.035]); back /= np.linalg.norm(back)
CAM = aim + back * (high * LENS / 24)[:, None]      # (sensor 36 x 24)


# under the lower outer corner of the right rim, where a finger lifts a pair of glasses
RIM = np.array([-0.0890, -0.1640, 0.7020])
HANG = 22.0      # degrees a hanging hand turns in


def base(rig):
    """The recording under it: standing, four steps, a stop (two recordings joined in mid-stride), read at the film's moments."""
    a, b = Clip('36_02'), Clip('16_34'); f = a.fps; A = laid(rig, a, round(11.92 * f), round(13.88 * f)); C = laid(rig, b, round(1.47 * f), len(b.P) - 1)
    def straight(R, p, i, j):
        d = p[j] - p[i]; return spun(R, p, -np.degrees(np.arctan2(d[0], -d[1])), p[0] * [1, 1, 0], np.zeros(3))
    A = straight(*A, 40, len(A[0]) - 1); C = straight(*C, 0, 20); M = join(A, C, 0.32 * f); return *clean(*M), f


def film(rig=None, look=None):
    rig = rig or Rig(); Rr, pr, f = base(rig); L0 = 3.36                            # the moment the recording starts
    k = 1.10; pr = pr * [k, k, 1]; at = np.clip((t - L0) * f, 0, len(Rr) - 1.001); at0 = np.arange(len(Rr)); fw = np.array([np.sin(np.radians(YAW)), -np.cos(np.radians(YAW)), 0]); sd = np.array([np.cos(np.radians(YAW)), np.sin(np.radians(YAW)), 0]); put = lambda q: START + fw * -q[..., 1:2] + sd * q[..., 0:1]
    # ---- feet: the recording's flights, his own prints
    st = planted(rig, Rr, pr, f); 
    ft = Feet(rig, Rr, pr, f, st); pl = {s: [np.r_[q, y] for q, y in ft.s[s]['prints']] for s in 'LR'}
    new = {s: [q.copy() for q in pl[s]] for s in 'LR'}
    for s, x in (('L', 0.062), ('R', -0.062)):      # a hand's width between them, toes a little out
        for q in new[s]:
            q[0] = x; q[2] = 9 if s == 'L' else -9
    new['L'][0][:] = [0.078, new['R'][0][1] - 0.075, 24]; new['R'][0][0] = -0.052; new['R'][0][2] = -8      # thinking: weight on his right, the left leg eased forward and out
    new['L'][-1][0] = 0.046; new['L'][-1][2] = -13; e = 9.0; ax = lambda yaw: (np.array([np.cos(np.radians(yaw)), np.sin(np.radians(yaw))]), np.array([np.sin(np.radians(yaw)), -np.cos(np.radians(yaw))]))
    s_, f_ = ax(e - YAW); new['R'][-1][:2] = new['L'][-1][:2] - s_ * 0.196 + f_ * 0.056; new['R'][-1][2] = e - YAW - 30      # and at the end he stands open to us, feet apart, weight on his left
    fe = ft.place(new); feet = {}
    Ys = turn(np.full(len(Rr), YAW))
    for s in 'LR':
        an, Rf, Rt, bp = fe[s]; z = an[:, 2:]; w = put(an); w[:, 2:] = z; R1 = Ys @ Rf; R2 = Ys @ Rt; i = np.minimum(at.astype(int), len(an) - 2); u = (at - i)[:, None]; feet[s] = (w[i] * (1 - u) + w[i + 1] * u, slerp(R1[i], R1[i + 1], u[:, 0]), slerp(R2[i], R2[i + 1], u[:, 0]), None)
    # ---- the body: what the recording does around its average, on his own bearing
    O = osc(Rr, f, 1.1); O, _ = sample(O, pr, at); root = sample(Rr, pr, at)[1]; walk = keys(t, (0, 0.0), (3.30, 0.0), (3.80, 1.0), (5.75, 1.0), (6.55, 0.0)); amt = lambda b, g: slerp(np.broadcast_to(np.eye(3), (N, 3, 3)), O[:, IX[b]], g * walk)
    br = breath(t, 3.7, 0.5); R = np.tile(np.eye(3), (N, len(BONES), 1, 1))
    pY = keys(t, (0, YAW - 9), (2.0, YAW - 9), (3.0, YAW - 4), (3.7, YAW), (5.3, YAW - 2), (6.2, 17), (7.0, 13), (7.7, 9), (10, 10)) + life(t, 1, 0.5)
    pT = keys(t, (0, 3.2), (2.4, 3.2), (3.25, 4.2), (3.75, 0.5), (5.5, -1.5), (6.35, -7.0), (7.10, -7.6), (7.7, -8.4), (10, -8.0)) + life(t, 2, 0.25)      # the hip out over the leg he stands on
    pU = keys(t, (0, 2.0), (3.1, 1.5), (3.6, -3.0), (5.2, -2.0), (6.2, 1.5), (10, 1.5))
    R[:, 0] = turn(pY, pU, pT) @ amt('pelvis', 0.9)
    cY = keys(t, (0, YAW + 2), (1.75, YAW + 2), (2.40, YAW - 4), (3.1, YAW - 6), (3.7, YAW - 2), (5.2, YAW - 6), (6.1, 12), (6.95, 10), (7.25, 13), (7.80, -1), (10, 0)) + life(t, 3, 0.7)
    cU = keys(t, (0, -1.5), (1.8, -1.5), (2.3, 2.5), (2.75, 3.0), (3.2, 1.0), (3.6, -1.5), (5.2, 1.0), (6.0, 3.0), (6.9, 3.0), (7.2, 0.5), (7.8, 5.0), (8.4, 4.2), (10, 4.2)) + 1.1 * (br - 0.5)
    cT = keys(t, (0, -4.6), (2.4, -4.0), (3.2, -2.0), (3.7, 0.0), (5.5, 0.0), (6.35, 3.4), (7.0, 3.4), (7.25, 2.0), (7.8, 6.2), (10, 5.6)) + life(t, 4, 0.3)
    R[:, IX['chest']] = turn(cY, cU, cT) @ amt('chest', 0.85); R[:, IX['waist']] = half(R[:, 0], R[:, IX['chest']], 0.5)
    # where the weight is: over the right foot, then with the steps, then over the left
    pel = put(root); an = {s: feet[s][0] for s in 'LR'}; ov = lambda s, dx, dy: an[s] * [1, 1, 0] + sd * dx + fw * dy
    A0 = ov('R', 0.022, 0.012); Z0 = ov('L', -0.016, 0.004); w0 = 1 - ss(3.28, 3.90, t); w1 = ss(5.62, 6.45, t); sway = (life(t, 5, 0.0025)[:, None] * sd + life(t, 6, 0.0020)[:, None] * fw)
    lead = keys(t, (0, 0.0), (2.9, 0.0), (3.32, -0.010), (3.75, 0.0), (10, 0.0))[:, None] * fw      # back a little before he goes
    pel = pel * [1, 1, 0] * (1 - w0 - w1)[:, None] + A0 * w0[:, None] + Z0 * w1[:, None] + sway + lead; top = rig.J[0, 2]
    bob = sample(np.repeat(np.eye(3)[None, None], len(pr), 0), pr, at)[1][:, 2]; bob = bob - keys(t, (0, bob[0]), (3.5, bob[0]), (4.2, bob[(t > 3.9) & (t < 5.4)].mean()), (5.4, bob[(t > 3.9) & (t < 5.4)].mean()), (6.4, bob[-1]), (10, bob[-1]))
    onf = {s: np.interp(at, np.arange(len(ft.s[s]['on'])), ft.s[s]['on'].astype(float)) > 0.5 for s in 'LR'}; load = {'L': (0.978, 0.990), 'R': (0.990, 0.972)}
    pel[:, 2] = top; pel[:, 2] = tall(rig, R, pel, feet, onf, 0.9975, FPS) + keys(t, (0, 0.0040), (2.75, 0.0040), (3.28, -0.0060), (3.62, -0.0025), (5.7, -0.0025), (6.10, -0.0070), (6.65, 0.0040), (6.95, 0.0040), (7.22, -0.0015), (7.75, 0.0048), (10, 0.0040)) + 0.25 * bob + 0.0011 * (br - 0.5)
    # ---- head: the eyes go first, the head after, the chest last
    p = rig.fk(R, pel); hd = p[:, IX['head']] + [0, 0, 0.10]; to = CAM - hd; cam = np.degrees(np.arctan2(to[:, 0], -to[:, 1])); camu = np.degrees(np.arctan2(to[:, 2], np.hypot(to[:, 0], to[:, 1])))
    see = keys(t, (0, 0.0), (1.80, 0.0), (2.30, 1.0), (3.45, 0.94), (3.9, 0.80), (5.2, 0.86), (6.0, 1.0), (10, 1.0)); away = (YAW - 5 + life(t, 7, 1.2), 5.0 + keys(t, (0, 0.0), (0.9, 1.5), (1.7, 0.5)))
    hY = away[0] * (1 - see) + cam * see + keys(t, (0, 0.0), (7.1, 0.0), (7.8, 3.0), (10, 2.0)); hU = away[1] * (1 - see) + camu * see + keys(t, (0, 0.0), (2.50, 0.0), (2.70, -2.5), (2.98, 3.2), (3.35, 0.0), (6.95, 0.0), (7.22, -3.0), (7.75, 2.0), (10, 0.8)) + life(t, 8, 0.6)
    hT = keys(t, (0, 5.5), (1.8, 5.5), (2.35, -3.0), (3.2, -2.0), (4.0, 0.0), (5.6, 0.0), (6.4, 1.0), (7.05, 2.5), (7.25, 3.0), (7.85, -5.5), (8.8, -4.5), (10, -4.5)) + life(t, 9, 0.5)
    R[:, IX['head']] = turn(hY, hU, hT) @ amt('head', 0.35); R[:, IX['neck']] = half(R[:, IX['chest']], R[:, IX['head']], 0.45)
    # ---- arms: hanging and swinging as recorded, closer to him
    step = np.einsum('fi,i->f', an['L'] - an['R'], fw) * keys(t, (0, 0.0), (3.55, 0.0), (4.05, 1.0), (5.85, 1.0), (6.35, 0.0)); swing = follow(step, 1 / FPS, 1.9, 0.80); late = follow(swing, 1 / FPS, 2.6, 0.80)      # each arm with the other leg, a little after it, the forearm after that
    for s, g in (('L', 1), ('R', -1)):
        c = IX['clav.' + s]; sh = keys(t, (0, 2.0 if s == 'R' else 0.0), (2.4, 3.0 if s == 'R' else 0.0), (2.85, 7.0 if s == 'R' else 0.0), (3.5, 0.0), (7.2, 0.0), (7.75, 3.0 if s == 'R' else 0.0), (10, 2.0 if s == 'R' else 0.0)) + 0.8 * br
        R[:, c] = R[:, IX['chest']] @ turn(0 * t, 0, -g * sh); rel = lambda b: sample(steady(T(Rr[:, IX['chest']]) @ Rr[:, IX[b]], 1.5)[:, None], pr, at)[0][:, 0]
        for b, sw in (('uparm', 1.0), ('loarm', 1.0), ('hand', 0.7)):
            q = rel(b + '.' + s); m = steady(q, 40)[:, :]; hang = np.broadcast_to(np.eye(3), q.shape); d = T(half(m, m)) @ q; bend = {'uparm': turn(0 * t, 3.0, g * -1.5), 'loarm': turn(0 * t, 9 + 9 * walk, 0), 'hand': turn(0 * t, 6 + 7 * walk, 0)}[b]
            u_ = -g * SWING * (swing if b == 'uparm' else late); u_ = u_ if b == 'uparm' else u_ + 0.55 * (0.5 * (u_ + np.sqrt(u_ ** 2 + 64.0)) - 4.0)
            R[:, IX[b + '.' + s]] = R[:, IX['chest']] @ turn(0 * t, u_ + 2.0 * walk) @ slerp(hang, d, 0.6 * sw * walk) @ T(turn(0 * t, 0)) @ T(bend) @ np.eye(3)
    p = carry(rig, R, pel, feet, {'L': yawof(feet['L'][1]) * 0.7 + pY * 0.3, 'R': yawof(feet['R'][1]) * 0.7 + pY * 0.3})
    # ---- hands by their fingertips
    head, hq = R[:, IX['head']], p[:, IX['head']]; J = rig.J; on = lambda q: hq + np.einsum('fij,j->fi', head, np.asarray(q, float) - J[IX['head']]); hv = lambda d: np.einsum('fij,j->fi', head, np.asarray(d, float)); ch = lambda d: np.einsum('fij,j->fi', R[:, IX['chest']], np.asarray(d, float))
    cq = lambda q: p[:, IX['chest']] + np.einsum('fij,j->fi', R[:, IX['chest']], np.asarray(q, float) - J[IX['chest']]); F_ = {}
    pose = lambda *k: keys(t, *[(a, handvec(POSE[n]) if isinstance(n, str) else handvec(n)) for a, n in k])
    slide = keys(t, (0, 0.0060), (2.66, 0.0060), (2.72, 0.0064), (2.96, 0.0), (10, 0.0))
    fr = pose((0, 'chin'), (2.02, 'chin'), (2.46, 'push'), (3.02, 'push'), (3.55, 'walk'), (6.0, 'walk'), (6.6, 'rest'), (7.2, 'walk'), (7.72, 'open'), (9.2, 'open'), (10, 'open')); fl = pose((0, 'hold'), (2.3, 'hold'), (2.9, 'walk'), (6.0, 'walk'), (6.38, 'slip'), (6.70, 'slip'), (7.10, 'inpocket'), (10, 'inpocket'))
    # his right: thumb and finger on the beard, then the bridge of the glasses, then open to us
    rub = 0.0035 * np.sin(2 * np.pi * 0.55 * t) * (1 - ss(1.5, 1.9, t)); chin = on([-0.004, -0.184, 0.590]) + hv([0.15, 0, 1.0]) * rub[:, None]; gl = on(RIM) + hv([0, 0.0, -1.0]) * slide[:, None]
    H1 = handturn(rig, 1, hv([0.42, -0.30, 0.86]), hv([0.42, 0.88, 0.10])); H2 = handturn(rig, 1, hv([0.26, -0.22, 0.94]), hv([0.80, 0.56, -0.10]))
    w1_ = wristfor(rig, 1, chin, H1, POSE['chin'], 0); w2_ = wristfor(rig, 1, gl, H2, POSE['push'], 0)
    lift = cq([-0.135, -0.200, 0.520]); G0 = cq([-0.125, -0.165, 0.325]); G1 = cq([-0.236, -0.198, 0.312]); HG0 = handturn(rig, 1, ch([0.35, -0.75, 0.10]), ch([0.62, 0.25, 0.70])); HG1 = handturn(rig, 1, ch([-0.46, -0.85, 0.12]), ch([0.10, 0.06, 0.98]))
    i = IX['hand.R']; hang, Hh = p[:, i].copy(), R[:, i].copy(); eR, eL = (unit(p[:, IX['loarm.' + s]] - (p[:, IX['uparm.' + s]] + p[:, IX['hand.' + s]]) / 2) for s in 'RL')
    # the way between them: where the wrist is, along one curve, and how the hand is turned
    def path(ks):
        """[(moment, points per frame, turns per frame)]: from each to the next, resting at each."""
        q, h = ks[0][1].copy(), ks[0][2].copy()
        for (ta, _, _, _), (tb, P_, H_, arc) in zip(ks[:-1], ks[1:]):
            u = np.clip((t - ta) / (tb - ta), 0, 1); w = u ** 3 * (10 - 15 * u + 6 * u * u); q = q * (1 - w[:, None]) + P_ * w[:, None] + (np.sin(np.pi * w)[:, None] * arc); h = slerp(h, H_, w)
        return q, h
    zero = np.zeros((N, 3)); q, h = path([(0, w1_, H1, zero), ])[0:2] if False else (w1_, H1)
    q, h = path([(1.98, w1_, H1, zero), (2.68, w2_, H2, ch([-0.030, -0.020, -0.012]))]); q2, h2 = path([(2.98, q, h, zero), (3.98, hang, Hh, ch([-0.050, -0.030, 0.0]))]); q3, h3 = path([(6.52, q2, h2, zero), (7.24, G0, HG0, ch([0.0, -0.02, 0])), (7.86, G1, HG1, ch([0.0, -0.030, 0.012]))])
    drift = (life(t, 11, 0.0022)[:, None] * ch([1, 0, 0]) + life(t, 12, 0.0022)[:, None] * ch([0, 0, 1])) * ss(7.7, 8.3, t)[:, None]; q3 = q3 + drift
    use = np.maximum(1 - ss(3.98, 4.16, t), ss(6.34, 6.52, t)); d1, u1 = ss(3.04, 3.85, t)[:, None], ss(6.62, 7.60, t)[:, None]; low_ = (ss(2.98, 3.30, t) * (1 - ss(3.45, 3.95, t)))[:, None]; pole = (unit(ch([-0.42, -0.10, -0.90])) * (1 - d1) + eR * d1 * (1 - u1)) * (1 - low_) + unit(ch([-0.16, 0.42, -0.90])) * low_ + unit(ch([-0.34, 0.46, -0.82])) * u1
    def arm(s, target, turned, w, pole):
        Q = R.copy(); pp = rig.fk(Q, pel); rig.limb(Q, pp, s, 'arm', target, unit(pole), turned)
        for b in ('uparm', 'loarm', 'hand'):
            R[:, IX[b + '.' + s]] = slerp(R[:, IX[b + '.' + s]], Q[:, IX[b + '.' + s]], w)
    arm('R', q3, h3, use, pole); p = rig.fk(R, pel)
    # his left: under the other elbow while he thinks
    e = p[:, IX['loarm.R']]; el = np.einsum('fji,fj->fi', R[:, IX['chest']], e - p[:, IX['chest']]); go = ss(1.55, 1.94, t)[:, None]; el = el * (1 - go) + el[int(1.94 * FPS)] * go; e = p[:, IX['chest']] + np.einsum('fij,fj->fi', R[:, IX['chest']], el); HL = handturn(rig, 0, ch([-0.95, -0.18, 0.05]), ch([0.10, 0.45, 0.88])); wl = e + ch([0.085, -0.028, -0.036]); j = IX['hand.L']; ql, hl = path([(1.99, wl, HL, zero), (2.98, p[:, j].copy(), R[:, j].copy(), ch([0.030, -0.035, 0.0]))])
    dL = ss(2.10, 2.85, t)[:, None]; arm('L', ql, hl, 1 - ss(2.95, 3.12, t), unit(ch([0.70, 0.30, -0.66])) * (1 - dL) + eL * dL); p = rig.fk(R, pel)
    # and at the end his thumb goes into his pocket
    pv = lambda d: np.einsum('fij,j->fi', R[:, 0], np.asarray(d, float)); HP = handturn(rig, 0, pv([-0.26, -0.14, -0.955]), pv([-0.93, 0.32, 0.18])); in_ = p[:, 0] + pv(np.array([0.089, -0.045, 0.172]) - rig.J[0]); wp = wristfor(rig, 0, in_, HP, POSE['inpocket'], 'knuckles')
    HQ = handturn(rig, 0, pv([-0.02, -0.22, -0.97]), pv([-0.95, 0.30, 0.05])); wq = wristfor(rig, 0, in_ - pv([-0.24, -0.10, -0.96]) * 0.092 + pv([0.006, -0.006, 0.0]), HQ, POSE['inpocket'], 'knuckles')      # over the pocket first, then down into it
    qp, hp = path([(5.84, p[:, j].copy(), R[:, j].copy(), zero), (6.50, wq, HQ, pv([0.040, -0.010, 0.004])), (7.00, wp, HP, zero)]); e2 = unit(p[:, IX['loarm.L']] - (p[:, IX['uparm.L']] + p[:, j]) / 2); d2 = ss(5.84, 6.60, t)[:, None]; arm('L', qp, hp, ss(5.76, 5.90, t), e2 * (1 - d2) + unit(ch([0.66, 0.70, -0.25])) * d2); p = rig.fk(R, pel)
    # ---- the wrists: his fingers stay where they are, the arm shares the turn (wrist.py)
    tipof = lambda i, fv, f: np.stack([rig.hands[i].tip(fv[k], f)[0] - rig.J[IX['hand.' + 'LR'[i]]] for k in range(N)]) if f != 'knuckles' else np.repeat(((rig.hands[i].wr + (0.5 * (rig.hands[i].fing[1]['k'] + rig.hands[i].fing[2]['k'])) @ rig.hands[i].F * rig.hands[i].s) - rig.J[IX['hand.' + 'LR'[i]]])[None], N, 0)
    heldR = np.maximum(1 - ss(1.98, 2.25, t), ss(2.40, 2.68, t) * (1 - ss(2.98, 3.30, t))); heldL = np.maximum(1 - ss(1.95, 2.30, t), ss(6.15, 6.48, t)); loose = {'R': HANG * ss(3.4, 4.1, t) * (1 - ss(6.5, 7.0, t)), 'L': HANG * ss(2.6, 3.1, t) * (1 - ss(6.0, 6.5, t))}
    for s, tp, hl_ in (('R', tipof(1, fr, 0), heldR), ('L', tipof(0, fl, 'knuckles') * ss(4.0, 5.0, t)[:, None], heldL)):
        a_, _ = Wr.relax(rig, R, pel, s, tp, hl_, loose[s], fps=FPS); print('  wrist', s, 'bend %+.0f..%+.0f tilt %+.0f..%+.0f twist %+.0f..%+.0f' % tuple(v for k in range(3) for v in (a_[:, k].min(), a_[:, k].max())))
    p = rig.fk(R, pel)
    # ---- hands give way to his clothes; the palm under the elbow presses the sleeve a little
    if look is not None:
        fg = dict(L=fl, R=fr); a_, off, left_ = elbow(rig, look, R, pel, 'L', (0, 2.9)); print('  elbow L turns out by up to %.0f degrees, the wrist comes forward by up to %.1f px; left inside: %.1f px' % (a_.max(), np.linalg.norm(off, axis=1).max() * 551, left_.max()))
        arm('L', p[:, IX['hand.L']] + off, R[:, IX['hand.L']].copy(), 1 - ss(2.95, 3.35, t), swung(rig, p, 'L', a_)); Q = R.copy(); Wr.relax(rig, Q, pel, 'L', None, np.ones(N), None, fps=FPS, keep=(0.3, 0.3, 0.3), elbow=4.0); w = 1 - ss(2.20, 3.10, t)
        for b in ('uparm', 'loarm', 'hand'):
            R[:, IX[b + '.L']] = slerp(R[:, IX[b + '.L']], Q[:, IX[b + '.L']], w)
        p = rig.fk(R, pel)      # (the elbow stays out of the way; the hand turns to suit it)
        for s, what, win, room in (('L', 'sleeve', (0, 2.3), -0.003), ('L', 'body', (1.9, 3.3), 0.005), ('L', 'jeans', (2.5, 6.25), 0.004), ('R', 'jeans', (3.5, 7.1), 0.004), ('L', 'body', (1.9, 3.3), 0.004), ('L', 'body', (5.9, 6.60), 0.002)):
            off = clear(rig, look, R, pel, s, fg[s], what, win, room); i_ = IX['hand.' + s]; mid = unit(p[:, IX['loarm.' + s]] - (p[:, IX['uparm.' + s]] + p[:, i_]) / 2); w = ss(0.02, 0.60, gaussian_filter1d(maximum_filter1d((np.linalg.norm(off, axis=1) > 1e-4).astype(float), 25), 6.0, mode='nearest')); print('  hand', s, 'gives way to the', what, 'by up to %.1f px, at %.2f s' % (np.linalg.norm(off, axis=1).max() * 551, np.linalg.norm(off, axis=1).argmax() / FPS))
            arm(s, p[:, i_] + off, R[:, i_].copy(), w, mid); p = rig.fk(R, pel)
    # ---- face and eyes
    ex = keys(t, *[(a, X.vec(X.E[n]) if isinstance(n, str) else X.vec(n)) for a, n in ((0, 'think'), (1.72, 'think'), (1.98, 'notice'), (2.40, 'notice'), (2.72, 'focus'), (3.05, 'small'), (4.3, 'warm'), (6.2, 'warm'), (6.9, 'small'), (7.12, 'small'), (7.72, 'grin'), (8.7, 'grin'), (9.5, dict(X.E['grin'], open=0.30, teeth=0.6)), (10, dict(X.E['grin'], open=0.28, teeth=0.6)))]); C = X.CI
    ex[:, C['browOutR']] += 0.05 * life(t, 14, 1.0); bl = np.zeros(N)
    for b, long in ((0.55, 1.0), (1.80, 0.8), (2.86, 1.25), (4.95, 1.0), (7.12, 1.0), (9.30, 1.0)):      # quick down, slower up
        d = t - b; bl = np.maximum(bl, np.where(d < 0, ss(-0.085, -0.005, d), 1 - ss(0.035 * long, 0.19 * long, d)))
    ex[:, C['blinkL']] = bl; ex[:, C['blinkR']] = bl
    look = keys(t, (0, [0.95, -1.05, 0.62]), (0.95, [0.95, -1.05, 0.62]), (1.05, [0.70, -1.25, 0.50]), (1.55, [0.70, -1.25, 0.50]), (1.65, [0.86, -1.1, 0.66])); far_ = hd + np.stack([turn(np.full(N, YAW - 40.0)) @ np.array([1.0, 0, 0]) * 0], 0)[0] + look * 2.0
    eyes = keys(t, (0, 0.0), (1.70, 0.0), (1.80, 1.0), (10, 1.0)); dart = np.zeros((N, 3)); g = np.random.default_rng(4); at_ = np.cumsum(np.r_[1.9, g.uniform(0.5, 1.3, 14)])      # small jumps between your eyes
    for a_, b_ in zip(at_[:-1], at_[1:]):
        dart[(t >= a_) & (t < b_)] = g.normal(0, 1, 3) * [0.055, 0, 0.035]
    gaze = far_ * (1 - eyes[:, None]) + (CAM + dart) * eyes[:, None]; g_ = np.einsum('fij,fj->fi', T(head), gaze - hd); up = np.degrees(np.arctan2(g_[:, 2], np.hypot(g_[:, 0], g_[:, 1]))); ex[:, C['lid']] += np.clip(up / 28, -1, 0.6)
    F_ = dict(R=R, root=pel, joints=p, fingersL=fl, fingersR=fr, face=ex, gaze=gaze, slide=slide, fps=FPS, floor=rig.floor, cam=CAM, cam_at=aim, cam_lens=LENS, size=np.array(SIZE))
    F_['pocketL'], F_['pocketR'] = ss(6.64, 6.80, t), 0 * t
    for s in 'LR':
        F_['on' + s] = np.interp(at, np.arange(len(ft.s[s]['on'])), ft.s[s]['on'].astype(float)) > 0.99
    return F_


if __name__ == '__main__':
    from stage import Look
    rig = Rig(); d = film(rig, Look(rig)); np.savez(os.path.join(B.D, 'P', 'anim', (sys.argv[1] if len(sys.argv) > 1 else 'test_film') + '.npz'), **d); print('ACT', len(d['R']), 'frames')
