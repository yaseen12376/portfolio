"""The shelf in clay: him on the page as it is, between two jars.

  python clay_shelf.py <act.npz ...> <out.jpg> [--frames 0,10,...] [--w 420] [--cols 6] [--bones] [--row row0] [--at 492]      (several acts: their first frames, unless told)
  python clay_shelf.py <act.npz ...> <out dir> --pics [--px 1.7888] [--part 1/4]      <out dir>/<act>/f_0001.png ...: BOX round his place, him alone (for pack_shelf.py)"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import preview as V
import quick as Q
from acts import shelf_set as G
from stage import *

PAGES = os.environ.get('PAGES', '')      # pictures of the page without him: row0, row3, row6, row9
FLOOR = dict(row0=588, row3=588, row6=588, row9=588)      # where the jars' middles stand on them


BOX = (-255, -480, 485, 556)      # px of the page round his place on the floor: what a picture shows


def pics(paths, out, px, part):
    rig = Rig(); look, face = Look(rig), V.X.Face(); k_, n_ = part; W, H = round(G.W * px), round(G.H * px); box = (round((G.AT[0] + BOX[0]) * px), round((G.AT[1] + BOX[1]) * px), round(BOX[2] * px), round(BOX[3] * px))
    for p in paths:
        d = dict(np.load(p)); c = p[:-4] + '_cloth.npz'; d['cloth'] = dict(np.load(c)) if os.path.exists(c) and '--bones' not in sys.argv else None; to = os.path.join(out, os.path.basename(p)[6:-4]); os.makedirs(to, exist_ok=True); f = np.array_split(np.arange(len(d['R'])), n_)[k_ - 1]
        for i in range(0, len(f), 12):
            g = f[i:i + 12]; pts, _ = V.points(rig, look, face, d, g); [Q.picture(look, pts, k, dict(loc=d['cam'][j], at=d['cam_at'][j], lens=float(d['cam_lens']), cut=1, box=box), W, H, 2).save(os.path.join(to, f'f_{j + 1:04d}.png'), compress_level=1) for k, j in enumerate(g)]
        print('PICS', os.path.basename(p)[6:-4], len(f), 'part', k_, flush=True)


def main():
    if '--pics' in sys.argv:
        a = sys.argv[1:]; v = [x for i, x in enumerate(a) if x[:2] != '--' and (i == 0 or a[i - 1] not in ('--px', '--part'))]; pics([x for x in v if x.endswith('.npz')], next(x for x in v if not x.endswith('.npz')), float(V.arg('--px', 1.7888)), tuple(map(int, V.arg('--part', '1/1').split('/')))); return
    arg = V.arg; a = sys.argv[1:]; paths = [x for x in a if x.endswith('.npz')]; out = next(x for x in a if x.endswith('.jpg')); rig = Rig(); look, face = Look(rig), V.X.Face(); row, at = arg('--row', 'row0'), int(arg('--at', 492)); w, cols = int(arg('--w', 420)), int(arg('--cols', 6)); T = []
    pg = Image.open(os.path.join(PAGES, row + '_bare.png')).convert('RGBA').resize((G.W, G.H)); fix = '--follow' not in a; dx, dy = at - G.AT[0], FLOOR[row] + G.FRONT - G.AT[1]
    for p in paths:
        d = dict(np.load(p)); c = p[:-4] + '_cloth.npz'; d['cloth'] = dict(np.load(c)) if os.path.exists(c) and '--bones' not in a else None; f = np.array([int(x) for x in arg('--frames', '0').split(',')]); f = f[f < len(d['R'])]; pts, _ = V.points(rig, look, face, d, f)
        for k, j in enumerate(f):
            him = Q.picture(look, pts, k, dict(loc=d['cam'][j], at=d['cam_at'][j], lens=float(d['cam_lens']), cut=1), G.W, G.H, 1); him = him if isinstance(him, Image.Image) else Image.fromarray(him); im = pg.copy(); im.alpha_composite(Image.new('RGBA', im.size)); lay = Image.new('RGBA', im.size); go = float(d['px'][j]) if 'px' in d else 0.0; lay.paste(him.convert('RGBA'), (round(dx + go), round(dy))); im.alpha_composite(lay)
            cx = at + (0 if fix else round(go)); im = im.crop((cx - 300, 90, cx + 300, 690)).resize((w, w), Image.LANCZOS).convert('RGB'); ImageDraw.Draw(im).text((8, 6), '%s %.2f s' % (os.path.basename(p)[6:-4], j / 30), fill=(255, 220, 120)); T.append(im)
    o = Image.new('RGB', (min(cols, len(T)) * w, -(-len(T) // cols) * w)); [o.paste(t, (k % cols * w, k // cols * w)) for k, t in enumerate(T)]; o.save(out, quality=90); print(o.size)


if __name__ == '__main__':
    main()
