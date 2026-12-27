"""Experience, from pictures of him (clay_exp.py --pics, or the finished ones) to what the page loads (src/sections/experience-layers.js).

  python pack_exp.py <dir with reads/ toasts/ rides/: f_0001.png ..., where.json> <A: dir of the acts> [--q 80] [--final] [--out <dir>]      writes build/assets/character/experience/

reads.bin, toasts.bin, rides.bin   his pictures, one after another (WebP), each cut to what is in it
manifest.json   views: where they lie, in em from the point of the line he sits on; sets: how many, how far he has moved up to each (way), where the mug's
                rim is in each (mug: em from there, for its steam), how white his glasses are (fog); rides: so many pictures to a turn of the swing, so many
                turns from still to strongest
still.webp      him, for phones"""
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from acts.experience import FORCE, TURNS
from pack_case import way

OUT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), *['..'] * 4, 'build', 'assets', 'character', 'experience'))
EM, SEAT = 100, 1275      # page px at 1440 x 900: one em; where on the line he sits
arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
OUT = arg('--out', OUT)


def around(im, least=2):
    a = np.asarray(im)[..., 3] > least; y, x = np.nonzero(a.any(1))[0], np.nonzero(a.any(0))[0]; return int(x[0]), int(y[0]), int(x[-1]) + 1, int(y[-1]) + 1


def main(src, A):
    q = int(arg('--q', 80)); os.makedirs(OUT, exist_ok=True); F, bins, sets = {}, {}, {}; pic = lambda n, i: Image.open(f'{src}/{n}/f_{i + 1:04d}.png').convert('RGBA')

    def one(n, i):
        im = pic(n, i); c = around(im); o = BytesIO(); im.crop(c).save(o, 'WEBP', quality=q, alpha_quality=92, method=4); return dict(at=[c[0], c[1]]), o.getvalue()
    for n in ('reads', 'toasts', 'rides'):
        w = json.load(open(f'{src}/{n}/where.json')); d = np.load(f'{A}/exp_{n}.npz'); N = len(d['R']) - (n == 'reads'); assert w['n'] == len(d['R'])      # (a loop's last picture is its first)
        sets[n] = dict(n=N, view='line', every=1, way=way(d, N), mug=[[round((x - SEAT) / EM, 3), round((y - w['line']) / EM, 3)] for x, y in w['mug'][:N]]); at = 0
        if max(w['fog']) > 0:
            sets[n]['fog'] = w['fog'][:N]
        with open(f'{OUT}/{n}.bin', 'wb') as fh, ThreadPoolExecutor(6) as e:
            for i, (f, data) in enumerate(e.map(lambda i: one(n, i), range(N))):
                F[f'{n}_{i:03d}'] = dict(f, file=[at, len(data)], **{'in': n}); at += len(data); fh.write(data)
        bins[n] = at; print(n, N, 'pictures', round(at / 1e6, 1), 'MB', flush=True)
    sets['rides'].update(turns=TURNS, force=FORCE); size = pic('reads', 0).size; x0, y0, x1, y1 = w['box']; box = [round(v / EM, 4) for v in (x0 - SEAT, y0 - w['line'], x1 - x0, y1 - y0)]
    pic('reads', 0).save(f'{OUT}/still.webp', quality=86, alpha_quality=95, method=6)
    json.dump(dict(clay='--final' not in sys.argv, views=dict(line=dict(px=list(size), **{'from': [0, 0]}, box=box)), sets=sets, bins=bins, frames=F), open(f'{OUT}/manifest.json', 'w'), separators=(',', ':'))
    print('PACKED', len(F), 'pictures of', size, 'box', box, {x: os.path.getsize(f'{OUT}/{x}') // 1024 for x in ('still.webp', 'manifest.json')}, 'KB')


if __name__ == '__main__':
    main(*sys.argv[1:3])
