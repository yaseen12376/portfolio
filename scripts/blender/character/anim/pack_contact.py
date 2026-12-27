"""Contact, from laid pictures (lay_contact.py) to what the page loads (src/sections/contact-layers.js).

  python pack_contact.py <dir with leans_0001.png, act_..., paper_0001.png, contact_box.json> <A: dir of the acts> [--q 80] [--final] [--out <dir>]      writes build/assets/character/contact/

leans.bin, act.bin   his pictures, one after another (WebP), each cut to what is in it
manifest.json        views: where they lie (em from the foot of the glass card's left edge); sets: how many, and how far he has moved up to each (way);
                     paper: the sheet as it lies, and where in it a tap counts; sheet, camera: how it leaves his fingers, for contact-sheet.js
paper, still, print  the sheet on the floor; him, for phones; the résumé's first page"""
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from acts import contact_set as G
from pack_case import way

OUT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), *['..'] * 4, 'build', 'assets', 'character', 'contact'))
GLOW = [0.583, 0.503, 0.609]      # the light of the hall on the finished sheet in his hand (red, green, blue), of what the page's own gives it in the same pose (contact-sheet.js)
arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
OUT = os.path.abspath(arg('--out', OUT))


def around(im, least=2):
    a = np.asarray(im)[..., 3] > least; y, x = np.nonzero(a.any(1))[0], np.nonzero(a.any(0))[0]; return int(x[0]), int(y[0]), int(x[-1]) + 1, int(y[-1]) + 1


def main(src, A):
    q = int(arg('--q', 80)); os.makedirs(OUT, exist_ok=True); info = json.load(open(f'{src}/contact_box.json')); px, b = info['px'], info['box']; v = G.load(); here = os.path.dirname(G.FILE); pic = lambda n, i: Image.open(f'{src}/{n}_{i + 1:04d}.png').convert('RGBA'); size = pic('leans', 0).size; F, bins, sets = {}, {}, {}

    def one(n, i):
        im = pic(n, i); c = around(im); o = BytesIO(); im.crop(c).save(o, 'WEBP', quality=q, alpha_quality=92, method=4); return dict(at=[c[0], c[1]]), o.getvalue()
    for n in G.NAMES:
        d = np.load(f'{A}/contact_{n}.npz'); N = len(d['R']) - (n == 'leans'); sets[n] = dict(n=N, view='glass', every=1, way=way(d, N)); at = 0      # (a loop's last picture is its first)
        with open(f'{OUT}/{n}.bin', 'wb') as fh, ThreadPoolExecutor(6) as e:
            for i, (f, data) in enumerate(e.map(lambda i: one(n, i), range(N))):
                F[f'{n}_{i:03d}'] = dict(f, file=[at, len(data)], **{'in': n}); at += len(data); fh.write(data)
        bins[n] = at; print(n, N, 'pictures', round(at / 1e6, 1), 'MB', flush=True)
    em = lambda c: [*G.em(b[0] + c[0] / px, b[1] + c[1] / px), round((c[2] - c[0]) / px / G.EM, 5), round((c[3] - c[1]) / px / G.EM, 5)]; whole = (0, 0, *size)
    p = pic('paper', 0); c = around(p); p.crop(c).save(f'{OUT}/paper.webp', quality=88, alpha_quality=95, method=6); t = around(p, 200); grow = 0.07; box = em(c); k = px * G.EM; tap = [round((t[0] - c[0]) / k - grow, 4), round((t[1] - c[1]) / k - 2 * grow, 4), round((t[2] - c[0]) / k + grow, 4), round((t[3] - c[1]) / k + grow, 4)]
    pic('leans', 0).save(f'{OUT}/still.webp', quality=86, alpha_quality=95, method=6); im = Image.open(f'{here}/print.png').convert('RGB'); im.resize((1200, round(1200 * im.height / im.width)), Image.LANCZOS).save(f'{OUT}/print.webp', quality=84, method=6)
    json.dump(dict(clay='--final' not in sys.argv, views=dict(glass=dict(px=list(size), **{'from': [0, 0]}, box=em(whole))), sets=sets, bins=bins, frames=F, paper=dict(box=box, tap=tap), sheet={**json.load(open(f'{here}/flight.json')), **({'glow': GLOW} if '--final' in sys.argv else {})}, camera=dict(f=round(v['f'] / G.EM, 5), mid=G.em(*v['axis']))), open(f'{OUT}/manifest.json', 'w'), separators=(',', ':'))
    print('PACKED', len(F), 'pictures of', size, 'view', em(whole), 'paper', box, tap, {x: os.path.getsize(f'{OUT}/{x}') // 1024 for x in ('paper.webp', 'still.webp', 'print.webp', 'manifest.json')}, 'KB')


if __name__ == '__main__':
    main(*sys.argv[1:3])
