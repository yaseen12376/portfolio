"""Two short clips from the Hero's last frame, and back to it: he waves hello, and his glasses slip when he is startled.

  python acts/hero_more.py wave|slip [name]      writes build/3d/character/P/anim/hero_wave.npz or hero_slip.npz (after acts/hero.py)

wave  a small breath up, then the forearm rises from the elbow, which stays by his side; two and a half easy swings, the hand trailing; down.
slip  a click: he starts, his glasses slide down his nose; he looks at you over them, a beat; one finger pushes them up, and he smiles about it."""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import expressions as X
import wrist as Wr
from acts.hero import S5
from acts.test_film import RIM
from clear import *
from walkbase import *
import pose  # noqa: F401  (its hand shapes)

FPS, LAST = 30, 239
LONG = dict(wave=2.9, slip=3.5)


def film(which, rig=None, look=None):
    rig = rig or Rig(); A = os.path.join(B.D, 'P', 'anim'); d = np.load(A + '/hero.npz'); N = round(LONG[which] * FPS) + 1; t = np.arange(N) / FPS; T1 = t[-1]; J = rig.J; per = [k for k in d.files if np.ndim(d[k]) and len(d[k]) == len(d['R'])]; o = {k: np.repeat(d[k][LAST:LAST + 1], N, 0) for k in per}; one = {k: d[k] for k in d.files if k not in per}
    R0, root0 = o['R'].copy(), o['root'].copy(); p0 = rig.fk(R0, root0); R, pel = o['R'], o['root']; k_ = lambda *k: keys(t, (0, 0.0), *k, (T1, 0.0)); br = np.sin(np.pi * t / T1) ** 2 * np.sin(2 * np.pi * t / 3.4); ident = np.tile(np.eye(3), (N, 1, 1)); wave = which == 'wave'
    # ---- the body: what it does on top of how it stands. (yaw, up, tilt)
    if wave:
        cY, cU, cT = k_((0.22, 0.8), (0.70, -3.6), (1.75, -3.0), (2.45, 0.6)), k_((0.20, -1.2), (0.62, 2.2), (1.75, 1.6), (2.35, -0.5)), k_((0.70, 2.4), (1.75, 2.0), (2.5, -0.2))
        hY, hU, hT = k_((0.20, 1.0), (0.66, -3.0), (1.80, -2.0)), k_((0.16, -2.2), (0.55, 3.6), (0.95, 1.6), (1.80, 1.2), (2.30, -1.4)), k_((0.25, 0.5), (0.80, 6.0), (1.80, 5.0))
        down, over, sh = k_((0.22, -0.0028), (0.62, 0.0005), (1.8, 0.0)), k_((0.70, 0.0050), (1.8, 0.0045)), k_((0.25, 0.5), (0.70, 4.0), (1.75, 3.0))
    else:
        cY, cU, cT = k_((0.10, 0.0), (0.24, 2.0), (0.70, 1.0), (1.55, -3.0), (2.10, -2.0)), k_((0.13, 4.4), (0.42, -2.6), (0.95, -2.0), (1.60, 1.4), (2.15, 2.0)), k_((0.24, -1.0), (1.60, 1.8), (2.20, 1.2))
        hY, hU, hT = k_((0.16, 1.0), (0.60, -2.0), (1.10, -2.0), (1.75, 1.0)), k_((0.12, 4.6), (0.40, -11.5), (0.62, -9.6), (1.20, -9.0), (1.62, -7.0), (1.90, 4.6), (2.30, 1.2)), k_((0.40, 3.0), (1.15, 4.5), (1.90, -1.5), (2.5, -0.6))
        down, over, sh = k_((0.12, 0.0010), (0.34, -0.0045), (0.80, -0.0025), (1.90, 0.0008)), k_((0.24, -0.0030), (1.60, 0.0040), (2.20, 0.0030)), k_((0.12, 5.5), (0.42, 1.0), (1.45, 5.0), (1.90, 4.0), (2.40, 0.0))
    pel = pel + np.stack([over, 0 * t, down + 0.0010 * br], 1); C = turn(cY, cU + 0.7 * br, cT); H = turn(hY, hU, hT)
    ch, hd, ws = IX['chest'], IX['head'], IX['waist']; Rc = C @ R0[:, ch]; Rh = H @ R0[:, hd]; Pv = turn(0.25 * cY, 0.15 * cU, 0.2 * cT) @ R0[:, 0]; R[:, 0] = Pv; R[:, ch] = Rc; R[:, ws] = half(Pv, Rc, 0.5); R[:, IX['neck']] = half(Rc, Rh, 0.45) @ np.swapaxes(half(R0[:, ch], R0[:, hd], 0.45), 1, 2) @ R0[:, IX['neck']]; R[:, hd] = Rh
    # (at rest exactly as he stood: half() of the same two turns gives the same)
    R[:, ws] = R[:, ws] @ np.swapaxes(half(R0[:, 0], R0[:, ch], 0.5), 1, 2) @ R0[:, ws]
    for s, g in (('L', 1), ('R', -1)):
        a = sh if s == 'R' or not wave else 0.25 * sh; R[:, IX['clav.' + s]] = C @ R0[:, IX['clav.' + s]] @ turn(0 * t, 0, -g * a); arm_ = C @ turn(0 * t, (1.6 if s == 'R' else 0.0) * ss(0.0, 0.12, t) * np.gradient(gaussian_filter1d(cU, 2.0)), 0)
        for b in ('uparm.', 'loarm.', 'hand.'):
            R[:, IX[b + s]] = arm_ @ R0[:, IX[b + s]]
    # ---- the feet stay where they are
    p = rig.fk(R, pel)
    for s in 'LR':
        a, m, e = (p0[:, IX[b + '.' + s]] for b in ('thigh', 'shin', 'foot')); goal = e.copy(); pole = unit(m - (a + e) / 2)
        for _ in range(12):      # (a leg nearly straight stops a hair short of where it is sent: sent that much further)
            goal += e - rig.limb(R, p, s, 'leg', goal, pole, R0[:, IX['foot.' + s]]); p = rig.fk(R, pel)
        R[:, IX['toe.' + s]] = R0[:, IX['toe.' + s]]
    p = rig.fk(R, pel); cv = lambda v: np.einsum('fij,j->fi', Rc, np.asarray(v, float)); hv = lambda v: np.einsum('fij,j->fi', Rh, np.asarray(v, float)); mid = lambda s: unit(p[:, IX['loarm.' + s]] - (p[:, IX['uparm.' + s]] + p[:, IX['hand.' + s]]) / 2)

    def arm(s, target, turned, w, pole):
        Q = R.copy(); pp = rig.fk(Q, pel); rig.limb(Q, pp, s, 'arm', target, unit(pole), turned)
        for b in ('uparm', 'loarm', 'hand'):
            R[:, IX[b + '.' + s]] = slerp(R[:, IX[b + '.' + s]], Q[:, IX[b + '.' + s]], w)

    def path(ks):
        q, h = ks[0][1].copy(), ks[0][2].copy()
        for (ta, _, _, _), (tb, P_, H_, arc) in zip(ks[:-1], ks[1:]):
            w = S5(ta, tb, t); q = q * (1 - w[:, None]) + P_ * w[:, None] + np.sin(np.pi * w)[:, None] * arc; h = slerp(h, H_, w)
        return q, h

    # ---- his left hand stays in its pocket: it goes with the hips
    j = IX['hand.L']; at = p[:, 0] + np.einsum('fij,fj->fi', Pv @ np.swapaxes(R0[:, 0], 1, 2), p0[:, j] - p0[:, 0]); e0 = unit(p0[:, IX['loarm.L']] - (p0[:, IX['uparm.L']] + p0[:, j]) / 2); arm('L', at, Pv @ np.swapaxes(R0[:, 0], 1, 2) @ R0[:, j], np.ones(N), e0); p = rig.fk(R, pel)
    # ---- his right hand
    i, zero = IX['hand.R'], np.zeros((N, 3)); hang, Hh = p[:, i].copy(), R[:, i].copy(); ex = np.repeat(o['face'][:1], N, 0); rest = ex.copy(); pose_ = lambda *k: keys(t, *[(a, handvec(POSE[n]) if isinstance(n, str) else n) for a, n in k]); f0 = o['fingersR'][0]
    if wave:
        lu, lf = rig.len['loarm.R'], rig.len['hand.R']; easy = ss(0.50, 0.80, t) * (1 - ss(1.72, 2.10, t)); ph = 2 * np.pi * 1.75 * (t - 0.62); swing = np.sin(ph) * easy * (13.5 - 3.5 * ss(1.0, 1.8, t)); trail = np.sin(ph - 0.75) * easy * 7.5
        el = p[:, IX['uparm.R']] + lu * unit(cv([-0.50, -0.24, -0.83])); fw = lambda a: np.stack([-np.sin(np.radians(a)), 0 * t - 0.34, np.cos(np.radians(a))], 1); f1 = unit(fw(17 + swing)); w1 = el + lf * f1; f2 = unit(fw(5 + swing - trail) + [0, 0.20, 0]); H1 = handturn(rig, 1, f2, unit(np.tile([0.18, -0.98, 0.04], (N, 1))))
        q, h = path([(0.20, hang, Hh, zero), (0.80, w1, H1, cv([-0.045, -0.055, 0.0])), (1.72, w1, H1, zero), (2.50, hang, Hh, cv([-0.035, -0.050, 0.0]))]); up = (ss(0.22, 0.72, t) * (1 - ss(1.86, 2.44, t)))[:, None]; pole = mid('R') * (1 - up) + unit(cv([-0.72, 0.30, -0.62])) * up; arm('R', q, h, ss(0.12, 0.24, t) * (1 - ss(2.50, 2.66, t)), pole)
        fr = pose_((0, f0), (0.24, f0), (0.72, 0.62 * handvec(POSE['open']) + 0.38 * handvec(POSE['rest'])), (1.75, 0.55 * handvec(POSE['open']) + 0.45 * handvec(POSE['rest'])), (2.40, f0), (T1, f0)); held, slide, tip = 0 * t, 0 * t, None
        acts_ = ((0, rest[0]), (0.10, dict(X.E['notice'], smileL=0.70, smileR=0.62, wideL=0.18, wideR=0.18)), (0.42, 'grin', 1.1), (2.05, rest[0])); blinks = ((0.10, 0.9), (2.02, 1.1))
    else:
        slide = keys(t, (0, 0.0), (0.12, 0.0), (0.22, 0.0095), (0.36, 0.0150), (0.52, 0.0160), (1.53, 0.0160), (1.86, 0.0), (T1, 0.0)); on_ = p[:, hd] + hv(RIM - J[hd]) - hv([0, 0, 1.0]) * slide[:, None]; H2 = handturn(rig, 1, hv([0.26, -0.22, 0.94]), hv([0.80, 0.56, -0.10])); w2 = wristfor(rig, 1, on_, H2, POSE['push'], 0)
        q, h = path([(0.80, hang, Hh, zero), (1.50, w2, H2, cv([-0.045, -0.070, -0.010])), (1.90, w2, H2, zero), (2.78, hang, Hh, cv([-0.030, -0.052, -0.030]))]); h = slerp(h, handturn(rig, 1, cv([0.16, -0.62, -0.62]), cv([0.86, 0.10, -0.10])), 0.80 * np.sin(np.pi * S5(1.92, 2.76, t))); up = (ss(0.86, 1.40, t) * (1 - ss(2.0, 2.62, t)))[:, None]; pole = mid('R') * (1 - up) + unit(cv([-0.42, -0.10, -0.90])) * up; arm('R', q, h, ss(0.72, 0.84, t) * (1 - ss(2.78, 2.94, t)), pole)
        flinch = 0.55 * handvec(POSE['open']) + 0.45 * f0; fr = pose_((0, f0), (0.06, f0), (0.22, flinch), (0.62, f0), (0.80, f0), (1.28, 'push'), (1.92, 'push'), (2.36, f0), (T1, f0)); held = ss(1.22, 1.50, t) * (1 - ss(1.88, 2.16, t)); tip = np.stack([rig.hands[1].tip(fr[k], 0)[0] - J[i] for k in range(N)])
        acts_ = ((0, rest[0]), (0.03, dict(X.E['surprise'], open=0.26, oh=0.50, wideL=0.75, wideR=0.75)), (0.50, dict(X.E['over'], browInL=0.35, browInR=0.55, browOutR=0.95, smileL=0.30, smileR=0.12, press=0.35)), (1.40, dict(X.E['small'], squintL=0.45, squintR=0.45)), (1.92, 'grin', 1.1)); blinks = ((0.09, 0.7), (0.74, 0.95), (1.74, 1.2))
    p = rig.fk(R, pel); loose = 1 - ss(0.12, 0.30, t) * (1 - ss(T1 - 0.45, T1 - 0.15, t)); keepR = R.copy(); Wr.relax(rig, R, pel, 'R', tip, np.maximum(held, 0), None, fps=FPS)
    for b in ('uparm.R', 'loarm.R', 'hand.R'):      # (at both ends he hangs it exactly as he did)
        R[:, IX[b]] = slerp(R[:, IX[b]], keepR[:, IX[b]], loose)
    p = rig.fk(R, pel); fl = o['fingersL']
    if look is not None:
        for what, room in (('jeans', 0.004), ('body', 0.004)):
            off = clear(rig, look, R, pel, 'R', fr, what, (0, T1), room); off -= off[0] * (1 - ss(0, 0.3, t))[:, None] + off[-1] * ss(T1 - 0.3, T1, t)[:, None]; w = ss(0.02, 0.60, gaussian_filter1d(maximum_filter1d((np.linalg.norm(off, axis=1) > 1e-4).astype(float), 25), 6.0, mode='nearest')) * ss(0, 0.25, t) * (1 - ss(T1 - 0.25, T1, t)); print('  gives way to the', what, 'by up to %.1f px' % (np.linalg.norm(off, axis=1).max() * 560)); arm('R', p[:, i] + off, R[:, i].copy(), w, mid('R')); p = rig.fk(R, pel)
    for s in 'LR':
        a = Wr.angles(rig, R, p, s); print('  wrist', s, 'bend %+.0f..%+.0f tilt %+.0f..%+.0f twist %+.0f..%+.0f' % tuple(v for k in range(3) for v in (a[:, k].min(), a[:, k].max())), ' past a limit:', int((Wr.over(a) > 0).sum()))
    # ---- face and eyes: on you all along
    ks = [(a, X.vec(X.E[e]) if isinstance(e, str) else X.vec(e) if isinstance(e, dict) else e, *r) for a, e, *r in acts_]; ex = acting(t, *[(a, {c: float(v[X.CI[c]]) for c in X.CH if c not in ('blinkL', 'blinkR', 'lid')}, *r) for a, v, *r in ks], living=0.0); lid0 = rest[0, X.CI['lid']]; bl = np.zeros(N)
    for b, long in blinks:
        e = t - b; bl = np.maximum(bl, np.where(e < 0, ss(-0.075, -0.005, e), 1 - ss(0.035 * long, 0.19 * long, e)))
    hh = p[:, hd] + [0, 0, 0.10]; gaze = o['cam'] + (o['gaze'] - o['cam']) * (1 - ss(0.05, 0.3, t) * (1 - ss(T1 - 0.3, T1, t)))[:, None]; g_ = np.einsum('fji,fj->fi', R[:, hd], gaze - hh); g0 = np.einsum('ji,j->i', R0[0, hd], o['gaze'][0] - p0[0, hd] - [0, 0, 0.10]); el_ = lambda v: np.degrees(np.arctan2(v[..., 2], np.hypot(v[..., 0], v[..., 1]))); ex[:, X.CI['lid']] = lid0 + np.clip((el_(g_) - el_(g0)) / 28, -1, 0.6); ex[:, X.CI['blinkL']] = bl; ex[:, X.CI['blinkR']] = bl
    ease = (1 - ss(0, 0.12, t) * (1 - ss(T1 - 0.4, T1 - 0.05, t)))[:, None]; keepB = ex[:, :2].copy(); ex = ex * (1 - ease) + rest * ease; ex[:, :2] = keepB
    o.update(R=R, root=pel, joints=p, fingersL=fl, fingersR=fr, face=ex, gaze=gaze, slide=slide, head=hh); o.update(one); o['fps'] = FPS
    jump = max(np.degrees(np.arccos(np.clip((np.trace(np.swapaxes(R[k], 1, 2) @ R0[0], axis1=1, axis2=2) - 1) / 2, -1, 1))).max() for k in (0, -1)); print('  from his last frame: %.3f deg, %.2f px, face %.3f' % (jump, max(np.abs(p[k] - p0[0]).max() for k in (0, -1)) * 560, max(np.abs(ex[k] - rest[0]).max() for k in (0, -1)))); return o


if __name__ == '__main__':
    from stage import Look
    w = sys.argv[1]; rig = Rig(); d = film(w, rig, Look(rig)); np.savez(os.path.join(B.D, 'P', 'anim', (sys.argv[2] if len(sys.argv) > 2 else 'hero_' + w) + '.npz'), **d); print('ACT', w, len(d['R']), 'frames')
