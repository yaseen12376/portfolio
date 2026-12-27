"""Toolkit in clay: him and the handle in his fist, without what is behind the line and under it.   (looks and page pictures; the finished ones are toolkit_him.py's)

  python clay_toolkit.py <act.npz> <out.jpg> --frames 0,10,... [--bones] [--cols 6] [--w 420] [--crop x0,y0,x1,y1]
  python clay_toolkit.py <act.npz> <out dir> --pics [--px 1.8] [--part 1/4] [--frames 0,10] [--bones]      f_0001.png ...: BOX round his place on the line, on nothing"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import preview as V
import quick as Q
from acts import toolkit_set as G
from clay_exp import turned
from clear import facing
from stage import *

BOX = (-190, -352, 370, 470)      # page px: left, over the line, wide, high
BUTT, NOSE, RAD = 0.066, 0.086, 0.0112      # the handle, from the middle of his fist
ROD = turned([(0.0005, -BUTT - 0.003), (0.0085, -BUTT - 0.003), (RAD, -BUTT + 0.002), (RAD, NOSE - 0.016), (RAD + 0.0012, NOSE - 0.014), (RAD + 0.0012, NOSE - 0.003), (0.0095, NOSE), (0.0005, NOSE)], 32)
METAL = np.array([(0.05, 0.05, 0.06)] * 32 * 4 + [(0.55, 0.56, 0.62)] * 32 * 4)


def rod(h):
    """The handle's points for each picture: h (F, 6): the middle of his fist, and which way it points."""
    c, d = h[:, :3], h[:, 3:]; x = unit(np.cross(d, [0.0, 1.0, 0.02])); return c[:, None] + np.einsum('nk,fkj->fnj', ROD[0], np.stack([x, np.cross(d, x), d], 1))


def hold(h, floor, tall=None):
    """What the page needs of the handle (src/sections/toolkit-cameo.js): its nose, its angle and how long a unit along it looks, how the glass's width lies, how high the glass looks."""
    c, d = h[:, :3], unit(h[:, 3:]); n = c + d * NOSE; k = G.SIZE / G.UNIT; a = G.see(n, floor); v = (G.see(n + 0.1 * d, floor) - a) / (0.1 * k); s = np.hypot(*v.T); x = np.array([1.0, 0, 0]) - d * d[:, :1]; x /= np.linalg.norm(x, axis=1, keepdims=True); return np.column_stack([a, np.degrees(np.arctan2(v[:, 0], v[:, 1])), s, x[:, 0], -x[:, 2], np.minimum(1, s) if tall is None else tall])


class Shot:
    def __init__(self, floor, box, px, ss=2):
        self.box, self.s, self.ss, self.fl = box, px * ss, ss, floor; self.W, self.H = round(box[2] * px), round(box[3] * px); self.d = G.LENS / 24 * G.H / G.SIZE

    def see(self, p):
        q = G.see(p, self.fl) * G.UNIT; return np.stack([(q[:, 0] - self.box[0]) * self.s, (q[:, 1] - self.box[1]) * self.s, 1 / (self.d + p[:, 1])], 1)

    def draw(self, look, pts, k):
        W, H = self.W * self.ss, self.H * self.ss; x, y, z = np.eye(3)[[0, 2, 1]]; loc = np.array([0, -self.d, self.fl + G.LINE]); key, rim = unit(-0.75 * x + 0.65 * y - 0.85 * z), unit(0.9 * x + 0.35 * y + 0.7 * z); P, C, T, n0 = [], [], [], 0
        for n, v in pts.items():
            if n.startswith(('sole', 'upper', 'lace')):
                continue
            p = v[k].astype(float); q = look.parts[n]['q']; N = facing(p, q); to = unit(loc - p); N = N * np.sign((N * to).sum(1, keepdims=True) + 1e-9) if n.startswith(('brow', 'hem')) else N; e_ = np.maximum((N * to).sum(1), 0)
            s = 0.30 + 0.62 * np.maximum(N @ key, 0) + 0.18 * np.maximum(N[:, 2], 0) + 0.55 * np.maximum(N @ rim, 0) * (1 - e_) ** 2; C.append(np.clip((np.asarray(look.parts[n]['col']) * 1.15 + 0.02) * s[:, None], 0, 1) ** (1 / 2.2)); P.append(self.see(p)); T.append(np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]]) + n0); n0 += len(p)
        im, zb = Q.draw(np.concatenate(P), np.zeros((1, 3)), np.concatenate(C).astype(np.float32), np.concatenate(T).astype(np.int64), W, H, 16); under = (np.arange(H) >= -self.box[1] * self.s)[:, None]; on = (zb > 0) & (~under | (zb > 1 / (self.d + G.EDGE))); a = np.dstack([np.clip(im, 0, 1) * on[..., None], on]).astype(np.float32)
        r = a.reshape(self.H, self.ss, self.W, self.ss, 4).mean((1, 3)); r[..., :3] /= np.maximum(r[..., 3:], 1e-4); return Image.fromarray((np.clip(r, 0, 1) * 255 + 0.5).astype(np.uint8), 'RGBA')


class Seen:
    def __init__(self, path, bones=False):
        self.d = d = dict(np.load(path)); c = path[:-4] + '_cloth.npz'; d['cloth'] = dict(np.load(c)) if os.path.exists(c) and not bones else None; self.rig = Rig(); self.look, self.face = Look(self.rig), V.X.Face()

    def points(self, f):
        self.look.parts.pop('rod', None); pts, _ = V.points(self.rig, self.look, self.face, self.d, f); self.look.parts['rod'] = dict(q=ROD[1], col=METAL); pts['rod'] = rod(self.d['handle'][f]); return pts


def main():
    arg = V.arg; s = Seen(sys.argv[1], '--bones' in sys.argv); d = s.d; fl = s.rig.floor
    if '--pics' in sys.argv:
        out = sys.argv[2]; os.makedirs(out, exist_ok=True); k_, n_ = map(int, arg('--part', '1/1').split('/')); f = np.array([int(x) for x in arg('--frames', '').split(',') if x] or range(len(d['R']))); f = np.array_split(f, n_)[k_ - 1]; shot = Shot(fl, BOX, float(arg('--px', 1.8)))
        for a in range(0, len(f), 12):
            g = f[a:a + 12]; pts = s.points(g); [shot.draw(s.look, pts, k).save(os.path.join(out, f'f_{i + 1:04d}.png')) for k, i in enumerate(g)]
        print('PICS', len(f), 'of', BOX, 'part', k_); return
    f = np.array([int(x) for x in arg('--frames', '0').split(',')]); f = f[f < len(d['R'])]; pts = s.points(f); cr = [int(x) for x in arg('--crop', '-190,-352,180,118').split(',')]; w, cols = int(arg('--w', 420)), int(arg('--cols', 6)); k_ = w / (cr[2] - cr[0]); shot = Shot(fl, (cr[0], cr[1], cr[2] - cr[0], cr[3] - cr[1]), k_); T_ = []; ho = hold(d['handle'][f], fl)
    for k, i in enumerate(f):
        a = shot.draw(s.look, pts, k); im = Image.new('RGBA', a.size, (30, 25, 50, 255)); D_ = ImageDraw.Draw(im); y = -cr[1] * k_; D_.line([(0, y), (im.width, y)], fill=(190, 180, 235, 255), width=2); im.alpha_composite(a); o = Image.new('RGBA', a.size); D_ = ImageDraw.Draw(o); x, y, an, s_, wx, wy, tl = ho[k]; u = G.UNIT * k_; an = np.radians(an); q = lambda e, g: ((x - cr[0] / G.UNIT + np.sin(an) * e * s_ + wx * g) * u, (y - cr[1] / G.UNIT + np.cos(an) * e * s_ + wy * g) * u)
        D_.line([q(0, 0), q(0.10, 0)], fill=(200, 200, 215, 255), width=4); D_.polygon([q(0.10, -1.2), q(0.10, 1.2), q(1.40, 1.2), q(1.40, -1.2)], outline=(230, 230, 245, 255), fill=(200, 200, 230, 40), width=3); im.alpha_composite(o); D_ = ImageDraw.Draw(im); D_.text((8, 6), str(i), fill=(255, 220, 120)); T_.append(im.convert('RGB'))
    h = T_[0].height; o = Image.new('RGB', (cols * w, -(-len(T_) // cols) * h)); [o.paste(im, (j % cols * w, j // cols * h)) for j, im in enumerate(T_)]; o.save(sys.argv[2], quality=90); print(o.size)


if __name__ == '__main__':
    main()
