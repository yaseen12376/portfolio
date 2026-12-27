"""His ten expressions, head and shoulders, each with the tilt of the head that belongs to it.   python acts/sheet.py"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import expressions as X
from act import *
from stage import D, Look

# name, face, head (yaw, up, tilt), where he looks (left, up; metres at arm's length), glasses slipped
FACES = [('rest', 'rest', (0, 0, 0), (0, 0), 0), ('small', 'small', (-3, 1, -2.5), (0, 0), 0), ('grin', 'grin', (2, 2.5, 4.5), (0, 0), 0), ('surprise', 'surprise', (0, 4, 0), (0, 0), 0.002), ('think', 'think', (14, 5, 5), (0.75, 0.50), 0),
         ('doubt', 'doubt', (-7, -2, -6), (0, 0), 0), ('focus', 'focus', (5, -7, 1), (0.05, -0.42), 0.001), ('notice', 'notice', (4, 2, 3), (0, 0), 0), ('over', 'over', (-2, -9, 1.5), (0, 0), 0.016), ('blink', 'blink', (0, -1, 0), (0, 0), 0)]


def main():
    rig = Rig(); look = Look(rig); F = len(FACES); p0 = rig.J[IX['head']] + [0, 0, 0.10]; R = np.tile(np.eye(3), (F, len(BONES), 1, 1)); root = np.repeat(rig.J[:1], F, 0); at = np.array([0, -0.02, 0.738]); cam = at + np.array([0.0, -1.95, 0.03])
    for f, (_, _, h, _, _) in enumerate(FACES):
        R[f, IX['head']] = turn(*h); R[f, IX['neck']] = turn(h[0] * 0.45, h[1] * 0.4, h[2] * 0.4); R[f, IX['chest']] = turn(h[0] * 0.12, 0, -h[2] * 0.15)
    ex = np.array([X.vec(X.E[e]) for _, e, _, _, _ in FACES]); gaze = np.array([cam if g == (0, 0) else p0 + np.array([g[0], -1.2, g[1]]) for _, _, _, g, _ in FACES]); fing = np.repeat(handvec(POSE['rest'])[None], F, 0); p = rig.fk(R, root)
    path = os.path.join(D, 'P', 'anim', 'sheet.npz'); np.savez(path, R=R, root=root, joints=p, fingersL=fing, fingersR=fing, face=ex, gaze=gaze, slide=np.array([s for *_, s in FACES], float), fps=30, still=1, floor=rig.floor, cam=np.repeat(cam[None], F, 0), cam_at=np.repeat(at[None], F, 0), cam_lens=77.0, size=np.array((640, 640)))
    pts, _ = look.at(R, root); np.savez(path[:-4] + '_cloth.npz', **{n: pts[n] for n in ('sweater', 'trousers', 'hem')}); print('SHEET', F)


if __name__ == '__main__':
    main()
