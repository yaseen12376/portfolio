"""Experience in clay: him, his mug, his glasses when they steam up, and the line he sits on.   (looks and page pictures; the finished ones are exp_him.py's)

  python clay_exp.py <act.npz> <out.jpg> --frames 0,10,... [--bones] [--cols 6] [--w 380] [--crop x0,y0,x1,y1]
  python clay_exp.py <act.npz> <out dir> --pics [--px 1.5] [--part 1/4] [--frames 0,10] [--bones]      f_0001.png ...: BOX of the page, on nothing"""
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import clay_case as C
import preview as V
from stage import *

BOX = (1070, -20, 1440, 570)
LINE = 375      # the line he sits on, page px at 1440 x 900 (pose exp_a)


def turned(pr, n=40):
    pr = np.array(pr, float); a = np.arange(n) / n * 2 * np.pi; v = np.stack([pr[:, :1] * np.cos(a), pr[:, :1] * np.sin(a), np.repeat(pr[:, 1:], n, 1)], -1).reshape(-1, 3); i, j = np.meshgrid(np.arange(len(pr) - 1), np.arange(n), indexing='ij'); k = (j + 1) % n; return v, np.stack([i * n + j, i * n + k, (i + 1) * n + k, (i + 1) * n + j], -1).reshape(-1, 4)


def tube(c, r, n=12):
    c = np.asarray(c, float); t = np.gradient(c, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True); s = np.array([0, 1.0, 0]); a = np.cross(t, s); a /= np.linalg.norm(a, axis=1, keepdims=True); b = np.cross(t, a); w = np.arange(n) / n * 2 * np.pi; v = (c[:, None] + r * (a[:, None] * np.cos(w)[None, :, None] + b[:, None] * np.sin(w)[None, :, None])).reshape(-1, 3); i, j = np.meshgrid(np.arange(len(c) - 1), np.arange(n), indexing='ij'); k = (j + 1) % n; return v, np.stack([i * n + j, i * n + k, (i + 1) * n + k, (i + 1) * n + j], -1).reshape(-1, 4)


A_ = np.linspace(-0.5 * np.pi, 0.5 * np.pi, 24)
MUG = dict(mug=(*turned([(0.0005, 0.0), (0.030, 0.0), (0.0365, 0.003), (0.0385, 0.012), (0.0390, 0.082), (0.0380, 0.0865), (0.0365, 0.0868), (0.0352, 0.082), (0.0345, 0.012), (0.0005, 0.008)]), (0.84, 0.82, 0.78)), ear=(*tube(np.stack([-0.036 - 0.028 * np.cos(A_) ** 0.8, 0 * A_, 0.044 + 0.026 * np.sin(A_)], 1), 0.0058), (0.84, 0.82, 0.78)), coffee=(*turned([(0.0005, 0.076), (0.0353, 0.076)]), (0.10, 0.05, 0.03)))


def panes(look):
    """The two panes of his glasses, as he was modelled: flat, a little proud of the frame's middle."""
    r = {}
    for n in ('glassesrim', 'glassesrim.001'):
        v = look.parts[n]['v']; c = (v.min(0) + v.max(0)) / 2; x = v - c; _, _, W = np.linalg.svd(x[::7], full_matrices=False); e, f, nn = W; nn = nn * (-1 if nn[1] > 0 else 1); a = np.arange(48) / 48 * 2 * np.pi; rad = np.percentile(np.linalg.norm(x, axis=1), 30); ring = c + rad * (np.cos(a)[:, None] * e + np.sin(a)[:, None] * f) + nn * 0.002; inner = c + 0.5 * (ring - c) + nn * 0.004
        r[n.replace('rim', 'pane')] = (np.concatenate([ring, inner, [c + nn * 0.005]]), np.array([[i, (i + 1) % 48, 48 + (i + 1) % 48, 48 + i] for i in range(48)] + [[48 + i, 48 + (i + 1) % 48, 96, 96] for i in range(48)]))
    return r


class Seen:
    """Everything of an act that is drawn."""

    def __init__(self, path, bones=False):
        self.d = d = dict(np.load(path)); c = path[:-4] + '_cloth.npz'; d['cloth'] = dict(np.load(c)) if os.path.exists(c) and not bones else None; self.rig, self.look, self.face = Rig(), None, V.X.Face(); self.look = Look(self.rig); self.panes = panes(self.look)
        self.more = {n: dict(q=q, col=np.broadcast_to(np.array(col), (len(v), 3))) for n, (v, q, col) in MUG.items()} | {n: dict(q=q, col=np.broadcast_to(np.array((0.86, 0.87, 0.90)), (len(v), 3))) for n, (v, q) in self.panes.items()}

    def points(self, f):
        d = self.d; [self.look.parts.pop(n, None) for n in self.more]; pts, p = V.points(self.rig, self.look, self.face, d, f); self.look.parts.update(self.more); M = d['mug'][f]; hd = IX['head']
        for n, (v, _, _) in MUG.items():
            pts[n] = np.einsum('fij,nj->fni', M[:, :3, :3], v) + M[:, None, :3, 3]
        self.pane = {n: np.einsum('fij,nj->fni', d['R'][f][:, hd], v - self.rig.J[hd]) + p[:, None, hd] for n, (v, _) in self.panes.items()}; return pts

    def draw(self, shot, pts, k, f):
        """Picture k of those asked for (the act's f): RGBA. The panes over it as white as they are."""
        a, _ = shot.draw(self.look, pts, k, None, f, self.rig.floor, jar=False); w = float(self.d['fog'][f])
        if w > 0.004:
            b, _ = shot.draw(self.look, {**pts, **self.pane}, k, None, f, self.rig.floor, jar=False); x, y = np.asarray(a).astype(float), np.asarray(b).astype(float); a = Image.fromarray((x + (y - x) * 0.90 * w + 0.5).astype(np.uint8), 'RGBA')
        return a


def main():
    arg = V.arg; s = Seen(sys.argv[1], '--bones' in sys.argv); d = s.d
    if '--pics' in sys.argv:
        out = sys.argv[2]; os.makedirs(out, exist_ok=True); k_, n_ = map(int, arg('--part', '1/1').split('/')); f = np.array([int(x) for x in arg('--frames', '').split(',') if x] or range(len(d['R']))); f = np.array_split(f, n_)[k_ - 1]; shot = C.Shot(d, BOX, float(arg('--px', 1.5)))
        for a in range(0, len(f), 12):
            g = f[a:a + 12]; pts = s.points(g); [s.draw(shot, pts, k, i).save(os.path.join(out, f'f_{i + 1:04d}.png')) for k, i in enumerate(g)]
        if k_ == 1:      # where the mug's rim is, page px, for its steam; how strong the swing is and where in it
            M = d['mug']; top = M[:, :3, 3] + 0.0868 * M[:, :3, 2]; q = shot.see(top)[:, :2] / shot.s + [BOX[0], BOX[1]]; json.dump(dict(box=BOX, line=LINE, mug=np.round(q, 1).tolist(), fog=np.round(d['fog'], 3).tolist(), n=len(M)), open(os.path.join(out, 'where.json'), 'w'))
        print('PICS', len(f), 'of', BOX, 'part', k_); return
    f = np.array([int(x) for x in arg('--frames', '0').split(',')]); f = f[f < len(d['R'])]; pts = s.points(f); cr = [int(x) for x in arg('--crop', '1070,10,1420,560').split(',')]; w, cols = int(arg('--w', 320)), int(arg('--cols', 6)); shot = C.Shot(d, cr, w / (cr[2] - cr[0])); T_ = []; k_ = w / (cr[2] - cr[0])
    for k, i in enumerate(f):
        a = s.draw(shot, pts, k, i); im = Image.new('RGBA', a.size, (30, 25, 50, 255)); D_ = ImageDraw.Draw(im); y = (LINE - cr[1]) * k_; D_.line([(0, y), (im.width, y)], fill=(190, 180, 235, 255), width=2); im.alpha_composite(a); D_.text((8, 6), '%.2f s' % (i / 30), fill=(255, 220, 120)); T_.append(im.convert('RGB'))
    h = T_[0].height; o = Image.new('RGB', (cols * w, -(-len(T_) // cols) * h)); [o.paste(im, (j % cols * w, j // cols * h)) for j, im in enumerate(T_)]; o.save(sys.argv[2], quality=90); print(o.size)


if __name__ == '__main__':
    main()
