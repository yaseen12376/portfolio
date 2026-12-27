"""Clay pictures without Blender or the graphics card, for while a render runs.   python quick.py <act.npz> <out dir> [--frames 0,10,20 | --every 3] [--res 480x480] [--cam film|follow|side|left|face] [--bones]"""
import os
import sys

import numpy as np
from numba import njit, prange
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import preview as V
from clear import facing
from stage import *


@njit(parallel=True, fastmath=True, cache=True)
def draw(P, N, C, tri, W, H, bands):
    """P: points on the picture (x, y, 1 / depth). Each band of rows has its own thread."""
    im = np.zeros((H, W, 3), np.float32); zb = np.zeros((H, W), np.float32)
    for b in prange(bands):
        lo, hi = H * b // bands, H * (b + 1) // bands
        for k in range(len(tri)):
            i, j, l = tri[k]; y0 = max(lo, int(np.ceil(min(P[i, 1], P[j, 1], P[l, 1])))); y1 = min(hi - 1, int(np.floor(max(P[i, 1], P[j, 1], P[l, 1]))))
            if y0 > y1:
                continue
            x0 = max(0, int(np.ceil(min(P[i, 0], P[j, 0], P[l, 0])))); x1 = min(W - 1, int(np.floor(max(P[i, 0], P[j, 0], P[l, 0])))); a = (P[j, 0] - P[i, 0]) * (P[l, 1] - P[i, 1]) - (P[l, 0] - P[i, 0]) * (P[j, 1] - P[i, 1])
            if x0 > x1 or abs(a) < 1e-9:
                continue
            for y in range(y0, y1 + 1):
                for x in range(x0, x1 + 1):
                    u = ((P[j, 0] - x) * (P[l, 1] - y) - (P[l, 0] - x) * (P[j, 1] - y)) / a; v = ((P[l, 0] - x) * (P[i, 1] - y) - (P[i, 0] - x) * (P[l, 1] - y)) / a; w = 1 - u - v
                    if u < 0 or v < 0 or w < 0:
                        continue
                    z = u * P[i, 2] + v * P[j, 2] + w * P[l, 2]
                    if z > zb[y, x]:
                        zb[y, x] = z
                        for c in range(3):
                            im[y, x, c] = u * C[i, c] + v * C[j, c] + w * C[l, c]
    return im, zb


def picture(look, pts, f, cam, W, H, ss_=2):
    loc, at = np.array(cam['loc'], float), np.array(cam['at'], float); z = unit(at - loc); x = unit(np.cross(z, [0, 0, 1.0])); y = np.cross(x, z); k = cam.get('lens', 85) / 24 * H * ss_; PP, CC, TT, n0 = [], [], [], 0; bx, by, bw, bh = cam.get('box', (0, 0, W, H))      # (box: only that part of the picture is drawn; with `cut`)
    key, rim = unit(-0.75 * x + 0.65 * y - 0.85 * z), unit(0.9 * x + 0.35 * y + 0.7 * z)
    for n, v in pts.items():
        p = v[f].astype(float); q = look.parts[n]['q']; N = facing(p, q); d = p - loc; dz = d @ z; to = unit(loc - p); N = N * np.sign((N * to).sum(1, keepdims=True) + 1e-9) if n.startswith(('brow', 'hem')) else N; e = np.maximum((N * to).sum(1), 0)
        s = 0.30 + 0.62 * np.maximum(N @ key, 0) + 0.18 * np.maximum(N[:, 2], 0) + 0.55 * np.maximum(N @ rim, 0) * (1 - e) ** 2; CC.append(np.clip((np.asarray(look.parts[n]['col']) * 1.15 + 0.02) * s[:, None], 0, 1) ** (1 / 2.2)); PP.append(np.stack([(W / 2 - bx) * ss_ + k * (d @ x) / dz, (H / 2 - by) * ss_ - k * (d @ y) / dz, 1 / dz], 1)); TT.append(np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]]) + n0); n0 += len(p)
    fl = look.rig.floor; im, zb = draw(np.concatenate(PP), np.zeros((1, 3)), np.concatenate(CC).astype(np.float32), np.concatenate(TT).astype(np.int64), bw * ss_, bh * ss_, 16)
    if cam.get('cut'):      # him alone, to lay on a page
        return Image.fromarray((np.clip(np.dstack([im, (zb > 0) * 1.0]), 0, 1) * 255).astype(np.uint8), 'RGBA').resize((bw, bh), Image.LANCZOS)
    gy, gx = np.mgrid[0:H * ss_, 0:W * ss_]; ray = z + ((gx - W * ss_ / 2) / k)[..., None] * x - ((gy - H * ss_ / 2) / k)[..., None] * y
    im = np.where((zb > 0)[..., None], im, np.where((ray[..., 2] < -1e-4)[..., None], [0.36, 0.35, 0.40], [0.62, 0.61, 0.67])); return Image.fromarray((np.clip(im, 0, 1) * 255).astype(np.uint8)).resize((W, H), Image.LANCZOS)


def near(kind, p):
    """'loarm.L:40:0.30': close on a joint, from 40 degrees to his left of the front, 0.30 high in the picture."""
    b, a, h = (kind.split(':') + ['0.3'])[:3]; q = p[:, IX[b]]; a = np.radians(float(a)); way = np.array([np.sin(a), -np.cos(a), 0.12]); return dict(name=kind.replace(':', '_').replace('.', ''), loc=(q + way * 2.5).tolist(), at=q.tolist(), lens=24 * 2.5 / float(h))


def main():
    path, out = sys.argv[1:3]; arg = V.arg; d = dict(np.load(path)); c_ = path[:-4] + '_cloth.npz'; d['cloth'] = dict(np.load(c_)) if os.path.exists(c_) and '--bones' not in sys.argv else None; rig = Rig(); look = Look(rig); face = V.X.Face(); os.makedirs(out, exist_ok=True); W, H = (int(x) for x in arg('--res', '480x480').split('x'))
    f = np.array([int(x) for x in arg('--frames', '').split(',')]) if '--frames' in sys.argv else np.arange(0, len(d['R']), int(arg('--every', 3)))
    for a in range(0, len(f), 40):
        g = f[a:a + 40]; pts, p = V.points(rig, look, face, d, g)
        for kind in arg('--cam', 'film').split(','):
            c = V.cams(kind, d, g, p, rig) if ':' not in kind else near(kind, p)
            for k, fr in enumerate(g):
                picture(look, pts, k, dict(c, loc=c['loc'][k] if np.ndim(c['loc']) > 1 else c['loc'], at=c['at'][k] if np.ndim(c['at']) > 1 else c['at']), W, H).save(os.path.join(out, f"{c['name']}_{fr + 1:04d}.png"))


if __name__ == '__main__':
    main()
