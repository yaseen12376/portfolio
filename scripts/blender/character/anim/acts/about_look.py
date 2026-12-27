"""He follows the cursor in About: the act's last frame, with his head and eyes turned to every cell of a grid (as acts/hero_look.py).

  python acts/about_look.py [--maps]     writes about_look.npz, about_look_cloth.npz and about_look.json (after acts/about.py and cloth.py);
                                         with --maps also about_look_flow.npz, how the picture moves from cell to cell

The places are in em of the headline from its top left corner, like everything in About (acts/about_set.py)."""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import expressions as X
from clay_about import see
from hero_look import GX, GY, LIDS, rot
from stage import *

FRAME, YAW, UP, EYES, EYEU = 440, 24.0, 9.0, 13.0, 7.0      # degrees at the grid's edge: the head, and the eyes further than it


def main():
    A = os.path.join(B.D, 'P', 'anim'); d = dict(np.load(A + '/about.npz')); c = np.load(A + '/about_cloth.npz'); rig = Rig(); look = Look(rig); per = {k: v for k, v in d.items() if np.ndim(v) and len(v) == len(d['R'])}; one = {k: v for k, v in d.items() if k not in per}; G = GX * GY; n = G * len(LIDS); f = np.full(n, FRAME); o = {k: v[f].copy() for k, v in per.items()}; o.pop('tilt', None)
    gx, gy = (np.tile(g.ravel(), len(LIDS)) for g in np.meshgrid(np.linspace(-1, 1, GX), np.linspace(1, -1, GY))); R0, root = o['R'].copy(), o['root']; p0 = rig.fk(R0, root); R = o['R']; h, k = IX['head'], IX['neck']; z = np.tile([0, 0, 1.0], (n, 1))
    # turned about the upright, seen from where the camera is: + is to the picture's right, and up
    cam = d['cam'][f]; to = unit((cam - p0[:, h]) * [1, 1, 0]); right = np.cross(z, to); spin = lambda w: rot(z, np.radians(gx * YAW * w)) @ rot(right, np.radians(-gy * UP * w)); R[:, h] = spin(1.0) @ R0[:, h]; R[:, k] = spin(0.5) @ R0[:, k]; p = rig.fk(R, root)
    hd = p[:, h] + [0, 0, 0.10]; g0 = cam - hd; o['gaze'] = hd + np.einsum('fij,fj->fi', rot(z, np.radians(gx * (YAW + EYES))) @ rot(right, np.radians(-gy * (UP + EYEU))), g0); o['joints'] = p; o['head'] = hd; o['face'][:, X.CI['lid']] += np.clip(gy * EYEU / 28, -1, 0.6); lids = np.repeat(LIDS, G); o['face'][:, X.CI['blinkL']] = lids; o['face'][:, X.CI['blinkR']] = lids
    # clothes: as they lie in that frame, carried along by what moved
    was, now = (look.at(q, root, (o['fingersL'], o['fingersR']), gaze=o['gaze'], face=None)[0] for q in (R0, R)); cl = {}
    for q in c.files:
        x = c[q]; x = x[f] if len(x) == len(d['R']) else x; cl[q] = (x + (now[q] - was[q])).astype(np.float32) if q in now and np.shape(now[q]) == np.shape(x) else x
    all_, eye = [], []
    for q, v in now.items():
        if np.shape(v) != np.shape(was[q]) or v.ndim != 3:
            continue
        mv = np.linalg.norm(v[:G] - was[q][:G], axis=2).max(0) > 4e-4; e = lambda w: see(w.astype(float), cam[0])[..., :2].reshape(-1, 2)
        if mv.any():
            all_.append(e(v[:G][:, mv]))
        if q.startswith('glasses') and 'temple' not in q:
            eye.append(e(v[:G]))
    box = lambda q, m: [round(float(x), 3) for x in np.r_[np.concatenate(q).min(0) - m, np.concatenate(q).max(0) + m]]; place = dict(frame=FRAME, first=0, move=box(all_, 0.14), eyes=box(eye, 0.03)); one['still'] = 1; np.savez(A + '/about_look.npz', **o, **one); np.savez(A + '/about_look_cloth.npz', **cl); json.dump(dict(gx=GX, gy=GY, lids=len(LIDS), places=dict(rest=place)), open(A + '/about_look.json', 'w')); print('LOOK', n, 'cells', place)
    if '--maps' in sys.argv:
        import flow
        import preview as V
        from quick import draw
        import cv2
        dd = dict(o, **one, cloth=cl); pts, _ = V.points(rig, look, V.X.Face(), dd, np.arange(G)); b = place['move']; wide = b[2] - b[0]; W, H = flow.ACROSS, round(flow.ACROSS * (b[3] - b[1]) / wide); P, T, n0 = [], [], 0
        for q, v in pts.items():
            t = look.parts[q]['q']; e = see(v.astype(float), cam[0]); P.append(np.stack([(e[..., 0] - b[0]) / wide, (e[..., 1] - b[1]) / wide, e[..., 2]], -1)); T.append(np.concatenate([t[:, [0, 1, 2]], t[:, [0, 2, 3]]]) + n0); n0 += v.shape[1]
        P, T = np.concatenate(P, 1).reshape(GY, GX, -1, 3), np.concatenate(T).astype(np.int64); D = np.stack([np.gradient(P[..., :2], axis=1), np.gradient(P[..., :2], axis=0)], -2); F = np.zeros((G, H, W, 4), np.float32); s = 3
        for i in range(G):
            a = D[i // GX, i % GX].reshape(-1, 4).astype(np.float32); q = P[i // GX, i % GX] * [W * s, W * s, 1] - [0.5, 0.5, 0]; A1, zb = draw(q, np.zeros((1, 3)), a[:, :3], T, W * s, H * s, 16); A2, _ = draw(q, np.zeros((1, 3)), a[:, [3, 3, 3]], T, W * s, H * s, 16); m = (zb > 0).astype(np.float32); k_ = cv2.resize(m, (W, H), interpolation=cv2.INTER_AREA); F[i] = flow.spread(cv2.resize(np.dstack([A1, A2[..., :1]]) * m[..., None], (W, H), interpolation=cv2.INTER_AREA) / np.maximum(k_, 1e-3)[..., None], k_ > 0.02)
        np.savez_compressed(A + '/about_look_flow.npz', rest=F); print('MAPS', F.shape, 'one cell moves him by up to %.1f %% of the crop, %.1f px where 1em is 100' % (100 * np.abs(F).max(), np.abs(F).max() * wide * 100))


if __name__ == '__main__':
    main()
