"""Five seconds of his face, close: he is thinking, notices you, smiles, grins, and settles into a warm smile.   python acts/portrait.py"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import expressions as X
from act import *
from stage import D

FPS, N = 30, 156


def main():
    rig = Rig(); t = np.arange(N) / FPS; br = breath(t, 3.6, 0.5); R = np.tile(np.eye(3), (N, len(BONES), 1, 1)); root = np.repeat(rig.J[:1], N, 0); at = np.array([0, -0.02, 0.722]); cam = at + np.array([-0.20, -1.95, 0.02])
    see = keys(t, (0, 0.0), (0.98, 0.0), (1.46, 1.0), (6, 1.0)); toY = np.degrees(np.arctan2(cam[0], -cam[1]))
    # head: a small dip before he turns to you, another before the grin; the tilt comes with the smile
    hY = 21 * (1 - see) + toY * see + keys(t, (0, 0.0), (2.55, 0.0), (3.05, 2.5), (6, 1.5)) + life(t, 21, 0.7); hU = keys(t, (0, 5.0), (0.92, 5.0), (1.16, 1.2), (1.56, 2.6), (2.30, 1.6), (2.52, -1.2), (2.98, 3.6), (3.6, 2.6), (6, 1.8)) + 0.5 * (br - 0.5) + life(t, 22, 0.5); hT = keys(t, (0, 4.5), (0.95, 4.5), (1.52, -1.5), (2.45, -1.0), (3.08, -5.6), (4.0, -4.6), (6, -4.2)) + life(t, 23, 0.5)
    cY, cU, cT = 0.30 * follow(hY, 1 / FPS, 1.5, 0.85), 1.4 * (br - 0.5) + keys(t, (0, -0.5), (2.35, -0.5), (2.95, 1.6), (6, 1.0)), -0.22 * follow(hT, 1 / FPS, 1.5, 0.85)
    R[:, IX['chest']] = turn(cY, cU, cT); R[:, IX['head']] = turn(hY, hU, hT); R[:, IX['neck']] = half(R[:, IX['chest']], R[:, IX['head']], 0.45); R[:, IX['waist']] = half(R[:, 0], R[:, IX['chest']], 0.5)
    for s, g in (('L', 1), ('R', -1)):
        R[:, IX['clav.' + s]] = R[:, IX['chest']] @ turn(0 * t, 0, -g * (1.0 * br + keys(t, (0, 0.0), (2.5, 0.0), (2.95, 2.4), (3.8, 0.8), (6, 0.6))))
        for b in ('uparm', 'loarm', 'hand'):
            R[:, IX[b + '.' + s]] = turn(0.5 * cY, 0.3 * cU, 0.4 * cT)
    ex = acting(t, (0, dict(X.E['think'], side=-0.45, press=0.40)), (1.00, 'notice'), (1.42, 'small', 1.15), (2.36, dict(X.E['small'], press=0.40, smileL=0.50, smileR=0.36)), (2.52, 'grin', 1.1), (3.95, dict(X.E['warm'], open=0.0), 1.35)); C = X.CI; bl = np.zeros(N)
    for b, long in ((0.34, 1.0), (1.08, 0.8), (2.46, 1.0), (4.06, 1.25)):
        d = t - b; bl = np.maximum(bl, np.where(d < 0, ss(-0.085, -0.005, d), 1 - ss(0.035 * long, 0.19 * long, d)))
    ex[:, C['blinkL']] = ex[:, C['blinkR']] = bl; hd = rig.fk(R, root)[:, IX['head']] + [0, 0, 0.10]; e = keys(t, (0, 0.0), (0.94, 0.0), (1.05, 1.0), (6, 1.0))[:, None]; away = hd + np.array([1.0, -1.5, 0.62]) + keys(t, (0, [0.0, 0, 0]), (0.50, [0.0, 0, 0]), (0.58, [-0.24, 0, -0.10]), (6, [-0.24, 0, -0.10])); dart = np.zeros((N, 3)); g = np.random.default_rng(8); q = np.cumsum(np.r_[1.4, g.uniform(0.5, 1.1, 8)])
    for a, b in zip(q[:-1], q[1:]):
        dart[(t >= a) & (t < b)] = g.normal(0, 1, 3) * [0.05, 0, 0.03]
    gaze = away * (1 - e) + (cam + dart) * e; q = np.einsum('fji,fj->fi', R[:, IX['head']], gaze - hd); ex[:, C['lid']] += np.clip(np.degrees(np.arctan2(q[:, 2], np.hypot(q[:, 0], q[:, 1]))) / 28, -1, 0.6); fing = np.repeat(handvec(POSE['rest'])[None], N, 0)
    path = os.path.join(D, 'P', 'anim', 'portrait.npz'); np.savez(path, R=R, root=root, joints=rig.fk(R, root), fingersL=fing, fingersR=fing, face=ex, gaze=gaze, slide=np.zeros(N), fps=FPS, floor=rig.floor, cam=np.repeat(cam[None], N, 0), cam_at=np.repeat(at[None], N, 0), cam_lens=92.0, size=np.array((900, 900))); print('PORTRAIT', N)


if __name__ == '__main__':
    main()
