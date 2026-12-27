"""About in clay, for the page: him in two pictures, all of him and what of him is nearer than the letters.

  python clay_about.py <A: dir of the acts> <out dir> [--px 150] [--bones] [--only about,about_think,...] [--every 1] [--part 1/4]

The pictures are cut to where he moves in any of them (box, in em of the headline from its top left corner: acts/about_set.py), so the page
lays them on the headline at any size. Writes him/<name>_0001.png, over/<name>_0001.png and about_box.json."""
import json
import os
import sys
import time

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import preview as V
import quick as Q
from acts import about_set as G
from clear import facing
from stage import *

PIECES = ('about', 'about_think', 'about_glance', 'about_again', 'about_look')
arg = V.arg


def see(v, cam):
    """Points -> (em right, em down, 1 / depth)."""
    d = v - cam; k = G.AWAY / G.EM / d[..., 1]; return np.stack([G.MID + d[..., 0] * k, G.FLOOR - G.EYE / G.EM - d[..., 2] * k, 1 / d[..., 1]], -1)


def bounds(rig, look, face, d):
    b = []
    for a in range(0, len(d['R']), 60):
        f = np.arange(a, min(a + 60, len(d['R'])), 4); pts, _ = V.points(rig, look, face, d, f); b += [see(v[:, ::7].astype(float), d['cam'][f[0]])[..., :2].reshape(-1, 2) for v in pts.values()]
    b = np.concatenate(b); return np.r_[b.min(0), b.max(0)]


def draw(look, pts, k, cam, box, px, ss=2):
    W, H = (round((box[2 + i] - box[i]) * px) for i in (0, 1)); x, y, z = np.eye(3); key, rim = unit(-0.75 * x + 0.65 * z - 0.85 * y), unit(0.9 * x + 0.35 * z + 0.7 * y); P, C, T, n0 = [], [], [], 0
    for n, v in pts.items():
        p = v[k].astype(float); q = look.parts[n]['q']; N = facing(p, q); to = unit(cam - p); N = N * np.sign((N * to).sum(1, keepdims=True) + 1e-9) if n.startswith(('brow', 'hem')) else N; e = np.maximum((N * to).sum(1), 0)
        s = 0.30 + 0.62 * np.maximum(N @ key, 0) + 0.18 * np.maximum(N[:, 2], 0) + 0.55 * np.maximum(N @ rim, 0) * (1 - e) ** 2; C.append(np.clip((np.asarray(look.parts[n]['col']) * 1.15 + 0.02) * s[:, None], 0, 1) ** (1 / 2.2)); P.append((see(p, cam) - [box[0], box[1], 0]) * [px * ss, px * ss, 1]); T.append(np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]]) + n0); n0 += len(p)
    im, zb = Q.draw(np.concatenate(P), np.zeros((1, 3)), np.concatenate(C).astype(np.float32), np.concatenate(T).astype(np.int64), W * ss, H * ss, 16); on = zb > 0; near = on & (zb > 1 / -cam[1]); g = lambda a: Image.fromarray((np.clip(np.dstack([im, a * 1.0]), 0, 1) * 255).astype(np.uint8), 'RGBA').resize((W, H), Image.LANCZOS); return g(on), g(near)


def main():
    A, out = sys.argv[1:3]; px = int(arg('--px', 150)); rig = Rig(); look = Look(rig); face = V.X.Face(); names = [n for n in arg('--only', ','.join(PIECES)).split(',') if os.path.exists(f'{A}/{n}.npz')]; acts = {}
    for n in names:
        d = dict(np.load(f'{A}/{n}.npz')); c = f'{A}/{n}_cloth.npz'; d['cloth'] = dict(np.load(c)) if os.path.exists(c) and '--bones' not in sys.argv else None; acts[n] = d
    f = os.path.join(out, 'about_box.json'); old = json.load(open(f)) if os.path.exists(f) and '--only' in sys.argv else None; b = np.array([bounds(rig, look, face, d) for d in acts.values()]); box = np.r_[b[:, :2].min(0) - 0.08, b[:, 2:].max(0) + 0.08] if not old else np.array(old['box']); box = np.round(box * px) / px; [os.makedirs(os.path.join(out, k), exist_ok=True) for k in ('him', 'over')]; info = old or dict(px=px, box=box.tolist(), pieces={})
    for n, d in acts.items():
        t0 = time.time(); fr = np.arange(0, len(d['R']), int(arg('--every', 1))); k, n_ = map(int, arg('--part', '1/1').split('/')); fr = np.array_split(fr, n_)[k - 1]; seen = 0
        for a in range(0, len(fr), 40):
            g = fr[a:a + 40]; pts, _ = V.points(rig, look, face, d, g)
            for k, i in enumerate(g):
                all_, near = draw(look, pts, k, d['cam'][i].astype(float), box, px); all_.save(f'{out}/him/{n}_{i + 1:04d}.png', compress_level=1); p = f'{out}/over/{n}_{i + 1:04d}.png'
                if np.asarray(near)[..., 3].max() > 6:
                    near.save(p, compress_level=1); seen += 1
                elif os.path.exists(p):
                    os.remove(p)
        info['pieces'][n] = dict(count=len(d['R']), fps=float(d['fps']), tilt=[round(float(x), 3) for x in d['tilt']] if 'tilt' in d and np.ndim(d['tilt']) else None); print(f'CLAY {n} {len(fr)} pictures, {seen} with something before the letters, {time.time() - t0:.0f} s', flush=True)
    json.dump(info, open(f, 'w')); print('BOX', box.round(3).tolist())


if __name__ == '__main__':
    main()
