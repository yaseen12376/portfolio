"""The tab's icon: his face, cut from the hero's first frame and its own
overlay crops (public/hero/alive), so it is the same render.

  awake   looking at you           aside   off to one side (you left the tab)
  drowsy  lids half down           asleep  shut

usage: python scripts/make_tab_faces.py   ->  public/tab/*.png
"""
import json
import os

import numpy as np
from PIL import Image, ImageDraw

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'public')
BOX = (740, 250, 1180, 690)  # brows to chin: his eyes are still two pixels each at 16
N = 64
FACES = dict(
    awake=None,
    aside=('top_gaze', dict(gx=22, gy=0)),
    drowsy=('top_blink', dict(gx=0, gy=0, phase=0.55)),
    asleep=('top_blink', dict(gx=0, gy=0, phase=1)),
)


def main():
    m = json.load(open(os.path.join(ROOT, 'hero/alive/manifest.json')))
    frame = Image.open(os.path.join(ROOT, 'hero/desktop/f_0000.webp')).convert('RGB')
    os.makedirs(os.path.join(ROOT, 'tab'), exist_ok=True)
    # a rounded square, drawn big so its corners are smooth
    mask = Image.new('L', (N * 8, N * 8))
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, N * 8 - 1, N * 8 - 1), N * 8 * 0.24, fill=255)
    mask = mask.resize((N, N), Image.LANCZOS)
    for name, want in FACES.items():
        im = frame.copy()
        if want:
            set_, q = want
            S = m['sets'][set_]
            x, y, w, h = S['rect']['desktop']
            i = min(range(len(S['cells'])), key=lambda i: sum(abs(S['cells'][i].get(k, 0) - v) for k, v in q.items()))
            base = f'hero/alive/desktop/{set_}/'
            cell = Image.open(os.path.join(ROOT, base, f'c_{i:03d}.webp')).convert('RGB').resize((w, h))
            im.paste(cell, (x, y), Image.open(os.path.join(ROOT, base, 'mask.webp')).resize((w, h)).split()[-1])
        im = im.crop(BOX).resize((N, N), Image.LANCZOS)
        # The frame is lit for a dark stage; on a tab strip it needs the lift.
        a = (np.asarray(im).astype(float) / 255) ** 0.72
        g = a.mean(axis=2, keepdims=True)
        a = np.clip(g + (a - g) * 1.12, 0, 1)
        out = Image.fromarray((a * 255 + 0.5).astype(np.uint8)).convert('RGBA')
        out.putalpha(mask)
        p = os.path.join(ROOT, 'tab', f'{name}.png')
        out.save(p, optimize=True)
        print(name, os.path.getsize(p), 'bytes')


if __name__ == '__main__':
    main()
