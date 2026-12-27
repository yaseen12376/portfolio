"""Simple things in his hands for the key poses, and which pixels of him lie in front of the page.   python props.py <out dir>   writes props.json and front_<id>.png (1440 x 900)"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, 'acts')]
import poses as PP
import preview as V
import quick as Q
from pose import *
from stage import D, Look

FRONT = dict(work_a='L', work_b='LR', work_c='L', tool_a='LR', tool_b='LR')      # the arms that lie on what he stands behind


def mat(x, y, z, o):
    M = np.eye(4); M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = x, y, z, o; return M.tolist()


def main():
    from PIL import Image
    out = sys.argv[1]; os.makedirs(out, exist_ok=True); rig = Rig(); look = Look(rig); A = os.path.join(D, 'P', 'anim'); d = dict(np.load(os.path.join(A, 'poses.npz'))); d['cloth'] = dict(np.load(os.path.join(A, 'poses_cloth.npz'))); ids = [s['id'] for s in PP.POSES]; un = lambda v: np.asarray(v, float) / np.linalg.norm(v); things = {}

    def hand(i, sd):      # where a fist closes, and its ways: toward the thumb, along the fingers, out of the palm
        h = IX['hand.' + sd]; Fr = rig.hands[0 if sd == 'L' else 1].F; W = np.stack([d['R'][i, h] @ x for x in Fr]); return d['joints'][i, h] + 0.052 * W[1] + 0.024 * W[2], W

    def add(id, kind, M, **k):
        things.setdefault(id, []).append(dict(kind=kind, M=M, **k))
    for id in ('exp_a', 'exp_b'):
        c, W = hand(ids.index(id), 'R'); to = W[2] + 0.8 * W[1]; to[2] = 0; to = un(to); up = un(np.array([0, 0, 1.0]) + (0.10 * to if id == 'exp_b' else -0.05 * to)); x = un(to - up * (to @ up)); add(id, 'mug', mat(x, np.cross(up, x), up, c + x * 0.063 - up * 0.044))
    for id, ln, mix in (('tool_a', 0.10, 0.62), ('tool_b', 0.10, 0.10)):
        c, W = hand(ids.index(id), 'R'); a = un(W[0] * np.sqrt(1 - mix ** 2) + W[1] * mix); cam = un(d['cam'][ids.index(id)] - c); n = un(cam - a * (cam @ a) + 0.25 * np.cross(a, cam)); add(id, 'glass', mat(np.cross(a, n), a, n, c), length=ln)
    i = ids.index('contact_b'); c, W = hand(i, 'R'); fl = rig.floor; tip = d['joints'][i, IX['hand.R']] + 0.10 * W[1] + 0.03 * W[2]; x = un([-0.94, -0.34, 0]); add('contact_b', 'paper', mat(x, np.cross([0, 0, 1.0], x), [0, 0, 1.0], [tip[0], tip[1], fl + 0.003]), lift=float(tip[2] - fl), way='floor')
    i = ids.index('contact_c'); c, W = hand(i, 'R'); tip = d['joints'][i, IX['hand.R']] + 0.090 * W[1] + 0.030 * W[2]; f = d['R'][i, IX['chest']] @ np.array([0, -1.0, 0]); f = un([f[0], f[1], 0]); up = un(np.array([0, 0, 1.0]) + 0.95 * f); n = un(-f + up * (f @ up)); x = np.cross(up, n); add('contact_c', 'paper', mat(x, up, n, tip - x * 0.070 * np.sign(x[0]) * -1 + up * 0.080), way='held')
    i = ids.index('contact_d'); c, W = hand(i, 'R'); n = un([0.25, -0.55, 0.80]); up = un(np.array([-0.35, -0.75, 0.2]) - n * (np.array([-0.35, -0.75, 0.2]) @ n)); add('contact_d', 'paper', mat(np.cross(up, n), up, n, d['joints'][i, IX['hand.R']] + np.array([-0.235, -0.215, 0.060])), way='flying')
    json.dump(dict(ids=ids, things=things), open(os.path.join(out, 'props.json'), 'w'))
    f = np.array([ids.index(k) for k in FRONT]); pts, p = V.points(rig, look, X.Face(), d, f); was = {n: look.parts[n]['col'] for n in pts}
    for k, id in enumerate(FRONT):
        for n in pts:
            v = look.parts[n]['v']; on = np.zeros(len(v)); arm = not n.startswith(('trousers', 'upper', 'lace', 'sole', 'pocket'))
            for sd in FRONT[id]:
                sg = 1 if sd == 'L' else -1; on = np.maximum(on, arm * (sg * v[:, 0] > 0.105) * (v[:, 2] < 0.335) * (v[:, 2] > 0.02))
            look.parts[n]['col'] = np.repeat(on[:, None], 3, 1)
        cam = dict(loc=d['cam'][f[k]], at=d['cam_at'][f[k]], lens=float(d['cam_lens']), cut=1); a = np.asarray(Q.picture(look, pts, k, cam, PP.W_, PP.H_, 2)).astype(float); m = np.clip((a[..., 0] - 105) / 30, 0, 1) * (a[..., 3] / 255); Image.fromarray((m * 255).astype(np.uint8)).save(os.path.join(out, f'front_{id}.png'))
        for n in pts:
            look.parts[n]['col'] = was[n]
    print('PROPS', {k: [x['kind'] for x in v] for k, v in things.items()})


if __name__ == '__main__':
    main()
