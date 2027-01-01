"""He follows the cursor: the Hero's first and last scroll frames, with his head and eyes turned to every cell of a grid.

  python acts/hero_look.py      writes hero_look.npz and hero_look_cloth.npz (after acts/hero.py and cloth.py)

Per place the grid comes four times: eyes open, then in steps to shut (for those only the eyes are drawn again).

At the first frame his hand is on his beard: the head turns little there, the eyes do the rest, and the hand follows the chin some of the way."""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import expressions as X
from stage import *

GX, GY = 9, 5
WITH = 0.6      # how much of the chin's way the hand goes
LIDS = (0.0, 0.36, 0.72, 1.0)      # eyes open, two thirds, one third, shut: each a full grid
AT = dict(top=dict(frame=60, yaw=9.0, up=5.0, eyes=17.0, eyeu=9.0), end=dict(frame=239, yaw=21.0, up=9.0, eyes=13.0, eyeu=7.0))


def rot(ax, a):
    """Turns about ax (F, 3) by a (F) radians."""
    x, y, z = ax.T; o = 0 * x; K = np.stack([o, -z, y, z, o, -x, -y, x, o], 1).reshape(-1, 3, 3); return np.eye(3) + np.sin(a)[:, None, None] * K + (1 - np.cos(a))[:, None, None] * (K @ K)


def main():
    A = os.path.join(B.D, 'P', 'anim'); d = dict(np.load(A + '/hero.npz')); c = np.load(A + '/hero_cloth.npz'); rig = Rig(); look = Look(rig); face = X.Face(); per = {k: v for k, v in d.items() if np.ndim(v) and len(v) == len(d['R'])}; one = {k: v for k, v in d.items() if k not in per}
    G = GX * GY; M = G * len(LIDS); f = np.repeat([AT[k]['frame'] for k in AT], M); o = {k: v[f].copy() for k, v in per.items()}; gx, gy = np.meshgrid(np.linspace(-1, 1, GX), np.linspace(1, -1, GY)); R0, root = o['R'].copy(), o['root']; p0 = rig.fk(R0, root); R = o['R']; h, n = IX['head'], IX['neck']; turned = np.zeros((len(f), 2)); eyes = turned.copy()
    for i, (k, a) in enumerate(AT.items()):
        s = slice(i * M, (i + 1) * M); x, y = np.tile(gx.ravel(), len(LIDS)), np.tile(gy.ravel(), len(LIDS)); turned[s] = np.stack([x * a['yaw'], y * a['up']], 1); eyes[s] = np.stack([x * a['eyes'], y * a['eyeu']], 1)
    # turned about the upright, seen from where the camera is: + is to the picture's right, and up
    cam = d['cam'][f]; to = unit((cam - p0[:, h]) * [1, 1, 0]); right = np.cross(np.tile([0, 0, 1.0], (len(f), 1)), to)
    spin = lambda w: rot(np.tile([0, 0, 1.0], (len(f), 1)), np.radians(turned[:, 0] * w)) @ rot(right, np.radians(-turned[:, 1] * w))
    R[:, h] = spin(1.0) @ R0[:, h]; R[:, n] = spin(0.5) @ R0[:, n]; p = rig.fk(R, root)
    # the hand on his beard goes with the chin, part of the way: his elbow rests, the forearm swings a little about it (the page draws it as a picture of its own: pack_arm.py)
    m = f == AT['top']['frame']; i, e_ = IX['hand.R'], IX['loarm.R']; D_ = R[:, h] @ np.swapaxes(R0[:, h], 1, 2); full = p[:, h] + np.einsum('fij,fj->fi', D_, p0[:, i] - p0[:, h]); goal = p0[:, i] + WITH * (full - p0[:, i]); a_, b_ = unit(p0[:, i] - p0[:, e_]), unit(goal - p0[:, e_]); ax = np.cross(a_, b_); by = np.linalg.norm(ax, axis=1); swing = rot(ax / np.maximum(by, 1e-9)[:, None], np.arcsin(np.clip(by, 0, 1)))
    R[m, e_] = (swing @ R0[:, e_])[m]; R[m, i] = (spin(WITH) @ R0[:, i])[m]
    p = rig.fk(R, root); print('his chin moves %.1f mm at most, his hand %.1f' % (1000 * np.linalg.norm(full - p0[:, i], axis=1)[m].max(), 1000 * np.linalg.norm(p[:, i] - p0[:, i], axis=1)[m].max()))
    # eyes: the head turned, and a little further
    hd = p[:, h] + [0, 0, 0.10]; g0 = d['cam'][f] - hd; far = np.linalg.norm(g0, axis=1)[:, None]; e = rot(np.tile([0, 0, 1.0], (len(f), 1)), np.radians(turned[:, 0] + eyes[:, 0])) @ rot(right, np.radians(-(turned[:, 1] + eyes[:, 1]))); o['gaze'] = hd + np.einsum('fij,fj->fi', e, g0 / far) * far; o['joints'] = p; o['head'] = hd
    o['face'][:, X.CI['lid']] += np.clip((turned[:, 1] * 0 + eyes[:, 1]) / 28, -1, 0.6); lids = np.tile(np.repeat(LIDS, G), len(AT)); o['face'][:, X.CI['blinkL']] = lids; o['face'][:, X.CI['blinkR']] = lids
    # clothes: as they lie in that frame, carried along by what moved
    was = look.at(R0, root, (o['fingersL'], o['fingersR']), gaze=o['gaze'], face=None)[0]; now = look.at(R, root, (o['fingersL'], o['fingersR']), gaze=o['gaze'], face=None)[0]; cl = {}
    for k in c.files:
        x = c[k]; x = x[f] if len(x) == len(d['R']) else x; cl[k] = (x + (now[k] - was[k])).astype(np.float32) if k in now and np.shape(now[k]) == np.shape(x) else x; k in now or print('  as it lay:', k)
    # what part of the picture to draw: all that moves, and the eyes alone for the blinks (left, top, right, bottom: 0..1)
    W, H = o.get('size', one.get('size')); lens = float(one['cam_lens']); places = {}
    for i, (k, a) in enumerate(AT.items()):
        c_, t_ = d['cam'][a['frame']], d['cam_at'][a['frame']]; fw = unit(t_ - c_); rx = unit(np.cross(fw, [0, 0, 1.0])); uy = np.cross(rx, fw); see = lambda v: (lambda q: np.stack([0.5 + lens / 24 * H / W * (q @ rx) / (q @ fw), 0.5 - lens / 24 * (q @ uy) / (q @ fw)], -1))(v - c_); s = slice(i * M, i * M + G); all_, eye = [], []
        for n_, v in now.items():
            if np.shape(v) != np.shape(was[n_]) or v.ndim != 3:
                continue
            mv = np.linalg.norm(v[s] - was[n_][s], axis=2).max(0) > 4e-4
            if mv.any():
                all_.append(see(v[s][:, mv]).reshape(-1, 2))
            if n_.startswith('glasses') and 'temple' not in n_:
                eye.append(see(v[s]).reshape(-1, 2))
        box = lambda q, m: [round(float(x), 3) for x in np.r_[np.clip(np.concatenate(q).min(0) - m, 0, 1), np.clip(np.concatenate(q).max(0) + m, 0, 1)]]; places[k] = dict(frame=a['frame'], first=i * M, move=box(all_, np.array([0.02, 0.035])), eyes=box(eye, np.array([0.004, 0.006])))
    one['still'] = 1; np.savez(A + '/hero_look.npz', **o, **one); np.savez(A + '/hero_look_cloth.npz', **cl); json.dump(dict(gx=GX, gy=GY, lids=len(LIDS), places=places), open(A + '/hero_look.json', 'w')); print(places); print('LOOK', len(f), 'cells')


if __name__ == '__main__':
    main()
