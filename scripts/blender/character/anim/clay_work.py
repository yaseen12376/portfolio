"""The Work store in clay: him on the page as it is, behind what of the store stands before him. (WORK=constructsafe, WORK=finmind: the other two models.)

  python clay_work.py <act.npz ...> <out.jpg> [--frames 0,10,...] [--crop x0,y0,x1,y1] [--w 420] [--cols 4] [--bones] [--flat: on the plain store, not the page]      (several acts or poses: their first frames, unless told)
  python clay_work.py <act.npz> <out dir> --pics [--px 2] [--part 1/4]      f_0001.png ...: BOX of the page, him alone, cut where the store hides him"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import held
import preview as V
import quick as Q
from acts import work_set as G
import cv2
from stage import *
from clear import facing

BOX = (1136, 50, 1432, 522)      # what of the page his pictures are
PLATE = os.path.join(G.HERE, '..', '..', '..', '..', '..', 'build', 'review', 'work', 'held_line', 'held_page.png')
LEGS = ('trousers', 'upper', 'sole', 'lace', 'pocket', 'hem.t', 'sock')
DOME = lambda m: (np.abs(m[:, 0] - 3.06) < 0.12) & (np.abs(m[:, 2] + 0.10) < 0.12) & (m[:, 1] > 2.2) & (G.CLIP == 'store')      # (the entrance's camera hangs in the air: his hand passes before it)


class Shot:
    def __init__(self, floor, box, px, ss=2):
        self.g = g = G.Set(floor); self.box, self.s, self.ss = box, px * ss, ss; self.W, self.H = round((box[2] - box[0]) * px), round((box[3] - box[1]) * px)
        v, _ = g.store(); m = v.reshape(-1, 3, 3).mean(1); own = g.taken()[~DOME(m)]; v = v.reshape(-1, 3, 3)[~DOME(m)].reshape(-1, 3); q = self.see(g.pt(v)); t = np.arange(len(q)).reshape(-1, 3); k = (q[t][:, :, 0].max(1) > 0) & (q[t][:, :, 0].min(1) < self.W * ss) & (q[t][:, :, 1].max(1) > 0) & (q[t][:, :, 1].min(1) < self.H * ss)
        deep = lambda q, t: Q.draw(q, np.zeros((1, 3)), np.zeros((len(q), 3), np.float32), t.astype(np.int64), self.W * ss, self.H * ss, 16)[1]; self.zbs = [deep(q, t[k])]; self.zbs.append(deep(q, t[k & ~own]) if own.any() else self.zbs[0]); self.zb = self.zbs[0]      # (with the thing he takes away, and without)
        self.roof = deep(self.see(np.array([g.roof(a, b, 0.02) for a, b in ((-0.8, -0.8), (1.8, -0.8), (1.8, 1.8), (-0.8, 1.8))])), np.array([(0, 1, 2), (0, 2, 3)]))

    def see(self, p):
        q = self.g.see(p); return np.stack([(q[:, 0] - self.box[0]) * self.s, (q[:, 1] - self.box[1]) * self.s, 1 / q[:, 2]], 1)

    def flat(self):
        """The store alone, in its plain colours: a ground to try him on."""
        v, c = self.g.store(); q = self.see(self.g.pt(v)); t = np.arange(len(q)).reshape(-1, 3); w = self.g.pt(v).reshape(-1, 3, 3); n = np.cross(w[:, 1] - w[:, 0], w[:, 2] - w[:, 0]); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12); lit = 0.45 + 0.35 * np.abs(n[:, 2]) + 0.25 * np.abs(n @ unit(np.array([-0.7, -0.7, 0.2]))); col = np.clip(np.asarray(c, float)[:, :3] * lit[:, None], 0, 1) ** (1 / 2.2); im, _ = Q.draw(q, np.zeros((1, 3)), np.repeat(col, 3, 0).astype(np.float32), t.astype(np.int64), self.W * self.ss, self.H * self.ss, 16); im = np.where(self.zb[..., None] > 0, im, np.array([0.11, 0.09, 0.14])); return Image.fromarray((np.clip(im.reshape(self.H, self.ss, self.W, self.ss, 3).mean((1, 3)), 0, 1) * 255).astype(np.uint8)).convert('RGBA')

    def shade(self, pts, k):
        """What his hands and sleeves keep of the light on the roof: soft, and softer the higher they are over it."""
        g = self.g; o, u, w = g.roof(0, 0), g.roof(1, 0), g.roof(0, 1); u, w = u - o, w - o; n = unit(np.cross(w, u)); n = n * np.sign(n[2]); q = np.concatenate([v[k] for m, v in pts.items() if m.startswith(('hand', 'nail', 'sweater', 'cuff', 'body', 'top'))]).astype(float) - o; c = np.linalg.solve(np.stack([u, w, n], 1), q.T).T; T = (144, 96); dark = np.zeros((T[1], T[0]), np.float32)
        for lo, hi, sig, full in ((-0.004, 0.014, 1.6, 0.62), (0.014, 0.045, 4.0, 0.42), (0.045, 0.110, 9.0, 0.30)):
            j = (c[:, 2] > lo) & (c[:, 2] <= hi) & (np.abs(c[:, 0] - 0.5) < 0.8) & (np.abs(c[:, 1] - 0.5) < 0.8); pad = 48; m = np.zeros((T[1] + 2 * pad, T[0] + 2 * pad), np.float32); m[np.clip((c[j, 1] * T[1]).astype(int) + pad, 0, m.shape[0] - 1), np.clip((c[j, 0] * T[0]).astype(int) + pad, 0, m.shape[1] - 1)] = 1; m = cv2.GaussianBlur(cv2.dilate(m, np.ones((5, 5))), (0, 0), sig)[pad:-pad, pad:-pad]; dark = 1 - (1 - dark) * (1 - full * np.clip(m, 0, 1))
        to = self.see(np.array([g.roof(a, b) for a, b in ((0, 0), (1, 0), (1, 1), (0, 1))]))[:, :2].astype(np.float32); M = cv2.getPerspectiveTransform(np.float32([(0, 0), (T[0], 0), (T[0], T[1]), (0, T[1])]), to); return cv2.warpPerspective(dark, M, (self.W * self.ss, self.H * self.ss), flags=cv2.INTER_LINEAR) * (self.zb <= self.roof)      # (on the roof: not on what stands there before it)

    def draw(self, look, pts, k):
        """Him, colours and how much of him is seen. The store is before his legs, and before whatever else of him is behind it."""
        self.zb = self.zbs[int(look.gone[k])]; W, H = self.W * self.ss, self.H * self.ss; x, y, z = self.g.right, self.g.up, self.g.fwd; key, rim = unit(-0.75 * x + 0.65 * y - 0.85 * z), unit(0.9 * x + 0.35 * y + 0.7 * z); P, C, T, n0, I = [], [], [], 0, []
        for n, v in pts.items():
            p = v[k].astype(float); q = look.parts[n]['q']; N = facing(p, q); to = unit(self.g.loc - p); N = N * np.sign((N * to).sum(1, keepdims=True) + 1e-9) if n.startswith(('brow', 'hem')) else N; e_ = np.maximum((N * to).sum(1), 0)
            s = 0.30 + 0.62 * np.maximum(N @ key, 0) + 0.18 * np.maximum(N[:, 2], 0) + 0.55 * np.maximum(N @ rim, 0) * (1 - e_) ** 2; C.append(np.clip((np.asarray(look.parts[n]['col']) * 1.15 + 0.02) * s[:, None], 0, 1) ** (1 / 2.2)); P.append(self.see(p)); T.append(np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]]) + n0); n0 += len(p); I.append(np.full((len(p), 3), 1.0 if n.startswith(LEGS) else 0.0))
        P, T = np.concatenate(P), np.concatenate(T).astype(np.int64); im, zb = Q.draw(P, np.zeros((1, 3)), np.concatenate(C).astype(np.float32), T, W, H, 16); leg, _ = Q.draw(P, np.zeros((1, 3)), np.concatenate(I).astype(np.float32), T, W, H, 16); self.deep = (zb, leg[..., 0] > 0.5); on = (zb > 0) & np.where(leg[..., 0] > 0.5, self.zb <= 0, zb > self.zb)
        on &= (self.zb <= 0) | (cv2.morphologyEx(on.astype(np.uint8), cv2.MORPH_OPEN, np.ones((5, 5), np.uint8)) > 0)      # (what shines through the hair-thin gaps between the model's walls)
        sh = self.shade(pts, k); a = np.dstack([np.clip(im, 0, 1) * on[..., None], np.where(on, 1.0, sh)]).astype(np.float32); r = a.reshape(self.H, self.ss, self.W, self.ss, 4).mean((1, 3)); r[..., :3] /= np.maximum(r[..., 3:], 1e-4); return Image.fromarray((np.clip(r, 0, 1) * 255 + 0.5).astype(np.uint8), 'RGBA')


def points(rig, look, face, d, f):
    """preview.py's, and what he has in his fingers."""
    [look.parts.pop(n, None) for n in held.THINGS]; pts, p = V.points(rig, look, face, d, f); look.gone = held.gone(d)[f]
    for n, (v, q, c, on) in held.points(d, f, G.K).items():
        look.parts[n] = dict(q=q, col=c); pts[n] = np.where(on[:, None, None], v, np.array([0, -50.0, 0]))      # (not in his fingers: far behind the camera's back)
    return pts, p


def load(path, bones):
    d = dict(np.load(path)); c = path[:-4] + '_cloth.npz'; d['cloth'] = dict(np.load(c)) if os.path.exists(c) and not bones else None; return d


def main():
    arg = V.arg; a = [x for x in sys.argv[1:]]; paths = [x for x in a if x.endswith('.npz')]; out = next(x for x in a if not x.endswith('.npz')); rig = Rig(); look, face = Look(rig), V.X.Face(); bones = '--bones' in a
    if '--pics' in a:
        os.makedirs(out, exist_ok=True); d = load(paths[0], bones); k_, n_ = map(int, arg('--part', '1/1').split('/')); f = np.array_split(np.arange(len(d['R'])), n_)[k_ - 1]; shot = Shot(rig.floor, BOX, float(arg('--px', 2)))
        for i in range(0, len(f), 12):
            g = f[i:i + 12]; pts, _ = points(rig, look, face, d, g); [shot.draw(look, pts, k).save(os.path.join(out, f'f_{j + 1:04d}.png')) for k, j in enumerate(g)]
        print('PICS', len(f), 'part', k_); return
    cr = [int(x) for x in arg('--crop', '1010,30,1440,640').split(',')]; w, cols = int(arg('--w', 480)), int(arg('--cols', 4)); px = w / (cr[2] - cr[0]); shot = Shot(rig.floor, cr, px); pg = shot.flat() if '--flat' in a else None
    if pg is None:
        pg = Image.open(PLATE).convert('RGB'); m = pg.width / G.W; pg = pg.crop([round(x * m) for x in cr]).resize((shot.W, shot.H), Image.LANCZOS).convert('RGBA')
    T_ = []
    for p in paths:
        d = load(p, bones); f = np.array([int(x) for x in arg('--frames', '0').split(',')]); f = f[f < len(d['R'])]
        for i in range(0, len(f), 12):
            g = f[i:i + 12]; pts, _ = points(rig, look, face, d, g)
            for k, j in enumerate(g):
                im = pg.copy(); im.alpha_composite(shot.draw(look, pts, k)); ImageDraw.Draw(im).text((8, 6), os.path.basename(p)[:-4] if len(paths) > 1 else '%.2f s' % (j / 30), fill=(255, 220, 120)); T_.append(im.convert('RGB'))
    h = T_[0].height; o = Image.new('RGB', (min(cols, len(T_)) * w, -(-len(T_) // cols) * h)); [o.paste(im, (j % cols * w, j // cols * h)) for j, im in enumerate(T_)]; o.save(out, quality=90); print(o.size)


if __name__ == '__main__':
    main()
