"""Toolkit: he looks at whatever you point at, the glass up beside him.

  python acts/toolkit_look.py [--maps]      (after acts/toolkit.py, cloth.py and toolkit_joins.py)

tool_look   as he is when ready, his head and eyes turned to every cell of a grid, four times: eyes open, then in steps shut (as acts/hero_look.py); the page moves between the cells
tool_down   the way down to the line from three of those looks (WAYS): only his head and neck differ
tool_shut   the pictures of `path` with his eyes shut, for blinks
--maps      also tool_look_flow.npz: how the picture moves from cell to cell"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import expressions as X
from acts import toolkit as TK
from acts import toolkit_set as G
from hero_look import LIDS, rot
from acts.moves import S5
from stage import *

YAWS, PITCHES = np.linspace(-52, 20, 11), np.linspace(8, -32, 5)      # where he can look, degrees from straight at us: to the picture's right +, up +
HEAD, EYES = (0.62, 0.55), (0.30, 0.40)      # how much of that his head does, and his eyes on top of it
WAYS, LEVEL = (1, 4, 7), 3      # the columns, and the row, his way down begins at


def main():
    A = os.path.join(B.D, 'P', 'anim'); d = dict(np.load(A + '/tool_all.npz')); c = dict(np.load(A + '/tool_all_cloth.npz')) if os.path.exists(A + '/tool_all_cloth.npz') else {}; rig = Rig(); look = Look(rig); F = len(d['R']); per = {k: v for k, v in d.items() if np.ndim(v) and len(v) == F}; one = {k: v for k, v in d.items() if k not in per}; h, k = IX['head'], IX['neck']
    GX, GY = len(YAWS), len(PITCHES); g = GX * GY; w = TK.WHEN; yy, pp = (np.tile(q.ravel(), len(LIDS)) for q in np.meshgrid(YAWS, PITCHES))

    def turned(f, yaw, pitch, much, lids=None):
        """The act's pictures f with his head turned; much: how much of it (1 ready, 0 as it is there)."""
        n = len(f); o = {q: v[f].copy() for q, v in per.items()}; R0, root = o['R'].copy(), o['root']; p0 = rig.fk(R0, root); R = o['R']; up = np.tile([0, 0, 1.0], (n, 1)); right = np.tile([1.0, 0, 0], (n, 1)); a, b = (np.broadcast_to(np.radians(x), (n,)) * much for x in (yaw, pitch))
        spin = lambda s: rot(up, a * HEAD[0] * s) @ rot(right, -b * HEAD[1] * s); R[:, h] = spin(1.0) @ R0[:, h]; R[:, k] = spin(0.5) @ R0[:, k]; p = rig.fk(R, root); hd = p[:, h] + [0, 0, 0.10]; g0 = d['cam'][f] - hd; e = hd + np.einsum('fij,fj->fi', rot(up, a * (HEAD[0] + EYES[0])) @ rot(right, -b * (HEAD[1] + EYES[1])), g0); m = np.broadcast_to(much, (n,))[:, None]; o['gaze'] = e * m + o['gaze'] * (1 - m)
        o['joints'], o['head'] = p, hd; o['face'][:, X.CI['lid']] += np.clip(np.degrees(b) * EYES[1] / 28, -1, 0.6)
        if lids is not None:
            o['face'][:, X.CI['blinkL']] = o['face'][:, X.CI['blinkR']] = lids
        hands = (o['fingersL'], o['fingersR']); was, now = (look.at(q, root, hands, gaze=o['gaze'], face=None)[0] for q in (R0, R)); cl = {q: (x[f] + (now[q] - was[q])).astype(np.float32) for q, x in c.items() if x.ndim == 3 and len(x) == F and q in now and np.shape(now[q]) == np.shape(x[f])}; return o, cl, was, now

    def save(name, o, cl, **more):
        np.savez(f'{A}/{name}.npz', **{q: v for q, v in o.items()}, **{**one, **more}); cl and np.savez(f'{A}/{name}_cloth.npz', **cl); print(name, len(o['R']))
    n = g * len(LIDS); o, cl, was, now = turned(np.full(n, w['down']), yy, pp, 1.0, np.repeat(LIDS, g)); save('tool_look', o, cl, still=1); px = lambda v: G.see(v.astype(float), rig.floor).reshape(-1, 2) * G.UNIT; all_, eye = [], []
    for q, v in now.items():
        if np.shape(v) != np.shape(was[q]) or v.ndim != 3:
            continue
        mv = np.linalg.norm(v[:g] - was[q][:g], axis=2).max(0) > 4e-4
        if mv.any():
            all_.append(px(v[:g][:, mv]))
        if q.startswith('glasses') and 'temple' not in q:
            eye.append(px(v[:g]))
    box = lambda q, m: [round(float(x), 2) for x in np.r_[np.concatenate(q).min(0) - m, np.concatenate(q).max(0) + m]]; place = dict(move=box(all_, 8), eyes=box(eye, 3))
    json.dump(dict(gx=GX, gy=GY, lids=len(LIDS), yaws=YAWS.tolist(), pitches=PITCHES.tolist(), ways=WAYS, level=LEVEL, places=dict(ready=place)), open(A + '/tool_look.json', 'w')); print('LOOK', n, 'cells, page px', place)
    f = np.arange(w['down'], w['path'] + 1); m = 1 - S5(0, 1, np.linspace(0, 1, len(f))); o, cl, *_ = turned(np.tile(f, 3), np.repeat(YAWS[list(WAYS)], len(f)), PITCHES[LEVEL], np.tile(m, 3)); save('tool_down', o, cl, per=len(f))
    f = np.arange(w['path'], w['push'] + TK.PUSH + 1); o, cl, *_ = turned(f, 0.0, 0.0, 0.0, 1.0); save('tool_shut', o, cl)
    if '--maps' in sys.argv:
        import cv2
        import flow
        import preview as V
        from quick import draw
        o, cl, *_ = turned(np.full(g, w['down']), yy[:g], pp[:g], 1.0); dd = dict(o, **one, cloth=cl or None); pts, _ = V.points(rig, look, V.X.Face(), dd, np.arange(g)); b = place['move']; wide = b[2] - b[0]; W, H = flow.ACROSS, round(flow.ACROSS * (b[3] - b[1]) / wide); P, Q, n0 = [], [], 0; far = G.LENS / 24 * G.H / G.SIZE
        for q, v in pts.items():
            if q.startswith(('trousers', 'sole', 'upper', 'lace', 'hem')):
                continue
            t = look.parts[q]['q']; e = G.see(v.astype(float), rig.floor) * G.UNIT; P.append(np.stack([(e[..., 0] - b[0]) / wide, (e[..., 1] - b[1]) / wide, 1 / (far + v[..., 1])], -1)); Q.append(np.concatenate([t[:, [0, 1, 2]], t[:, [0, 2, 3]]]) + n0); n0 += v.shape[1]
        P, Q = np.concatenate(P, 1).reshape(GY, GX, -1, 3), np.concatenate(Q).astype(np.int64); D = np.stack([np.gradient(P[..., :2], axis=1), np.gradient(P[..., :2], axis=0)], -2); M = np.zeros((g, H, W, 4), np.float32); s = 3
        for i in range(g):
            a = D[i // GX, i % GX].reshape(-1, 4).astype(np.float32); q = P[i // GX, i % GX] * [W * s, W * s, 1] - [0.5, 0.5, 0]; A1, zb = draw(q, np.zeros((1, 3)), a[:, :3], Q, W * s, H * s, 16); A2, _ = draw(q, np.zeros((1, 3)), a[:, [3, 3, 3]], Q, W * s, H * s, 16); on = (zb > 0).astype(np.float32); k_ = cv2.resize(on, (W, H), interpolation=cv2.INTER_AREA); M[i] = flow.spread(cv2.resize(np.dstack([A1, A2[..., :1]]) * on[..., None], (W, H), interpolation=cv2.INTER_AREA) / np.maximum(k_, 1e-3)[..., None], k_ > 0.02)
        np.savez_compressed(A + '/tool_look_flow.npz', ready=M); print('MAPS', M.shape, 'one cell moves him by up to %.1f px' % (np.abs(M).max() * wide))


if __name__ == '__main__':
    main()
