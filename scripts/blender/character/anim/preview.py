"""Clay pictures of an act: python preview.py <act.npz> <out dir> [--frames 0,10,20 | --all 1] [--res 640x360] [--cam film|follow|side|face] [--jobs 3]"""
import os
import subprocess
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from stage import *
import expressions as X

BL = 'C:/Program Files/Blender Foundation/Blender 5.2/blender.exe'
arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d


def points(rig, look, face, d, f):
    """Every clay mesh at frames f of act d."""
    o = np.array([face.shape(x) for x in d['face'][f]]); pts, p = look.at(d['R'][f], d['root'][f], (d['fingersL'][f], d['fingersR'][f]), gaze=d['gaze'][f], face=o); H = rig.helpers(d['R'][f], p); h = np.zeros((1, 2 * len(BONES) - 1 + EXTRA)); h[0, IX['head']] = 1; op = d['face'][f][:, X.CI['open']]
    for nm, v, q, j in face.teeth():
        O = np.repeat(h, len(v), 0); look.parts[nm] = dict(v=v, q=q, O=O, col=np.broadcast_to(np.array([.95, .93, .88] if 'teeth' in nm else [.6, .2, .2]), (len(v), 3)), sub=0); pts[nm] = rig.skin(np.array([face.jawed(v, x if j else 0, h_, j) for x, h_ in zip(op, d['face'][f][:, X.CI['oh']])]), O, H).astype(np.float32)
    for sg in (1, -1):
        b = look.parts[f'brow{sg}']; t, u = face.hold(b['v']); pts[f'brow{sg}'] = rig.skin(b['v'] + np.einsum('pk,fpkj->fpj', u, (o - face.v)[:, t]), b['O'], H).astype(np.float32)
    sl = d['slide'][f]
    for n, b in look.parts.items():      # the glasses slip along the nose
        if n.startswith('glasses'):
            pts[n] = rig.skin(b['v'] + (sl[:, None] * np.array([0, -0.45, -1.0]))[:, None], b['O'], H).astype(np.float32)
    if d.get('cloth'):      # the simulated clothes, if there are any
        for n, x in d['cloth'].items():
            pts[n] = x[f]
    return pts, p


def cams(kind, d, f, p, rig):
    c = d['cam']; m = (rig.floor + rig.top) / 2
    if kind == 'film':
        return dict(name='film', loc=c[f].tolist(), at=d['cam_at'][f].tolist(), lens=float(d['cam_lens']))
    if kind == 'face':
        h = p[:, IX['head']] + [0, 0, 0.12]; e = h + unit(c[f] - h) * 2.2; return dict(name='face', loc=e.tolist(), at=h.tolist(), lens=85)
    r = p[:, 0] * [1, 1, 0] + [0, 0, m]; a = {'follow': [0, -5.2, 0.1], 'side': [5.2, 0, 0.1], 'left': [-5.2, 0, 0.1]}[kind]; return dict(name=kind, loc=(r + a).tolist(), at=r.tolist(), lens=85)


if __name__ == '__main__':
    d = dict(np.load(sys.argv[1])); c_ = sys.argv[1][:-4] + '_cloth.npz'; d['cloth'] = dict(np.load(c_)) if os.path.exists(c_) and '--bones' not in sys.argv else None; out = sys.argv[2]; rig = Rig(); look = Look(rig); face = X.Face(); n = len(d['R']); f = np.arange(0, n, int(arg('--every', 1))) if '--all' in sys.argv else np.array([int(x) for x in arg('--frames', '0').split(',')]); os.makedirs(out, exist_ok=True); jobs = []; step = 60 if len(f) > 60 else max(8, -(-len(f) // 4))
    for a in range(0, len(f), step):
        g = f[a:a + step]; pts, p = points(rig, look, face, d, g); path = os.path.join(out, f'part{a}.npz'); save(path, look, pts, [cams(k, d, g, p, rig) for k in arg('--cam', 'film').split(',')]); sub = os.path.join(out, f'p{a}'); jobs.append((subprocess.Popen([BL, '-b', '--factory-startup', '--python', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'clay.py'), '--', path, sub, '--res', arg('--res', '640x360')], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True), sub, g, path))
        while sum(j[0].poll() is None for j in jobs) >= int(arg('--jobs', 4)):
            time.sleep(0.1)
    for j, sub, g, path in jobs:
        s = j.communicate()[0]
        if 'Error' in s or 'Traceback' in s:
            print(s[-1500:])
        for x in os.listdir(sub):
            c, i = x[:-4].rsplit('_', 1); os.replace(os.path.join(sub, x), os.path.join(out, f'{c}_{g[int(i) - 1] + 1:04d}.png'))
        os.rmdir(sub); os.remove(path)
    print('PREVIEW', len(f), 'frames')
