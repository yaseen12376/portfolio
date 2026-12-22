"""His mask on the hero's first and last frames, for the machine view where the
live face can't run (src/character/seen.js): a fill and its edge line, each a
small WebP whose alpha is the shape, laid over the frame by CSS mask.

Reads the live figure's coverage at each frame's own pose, which is the
frame's: in the bench (qa/hero-live.html), heroQA.still('end_rest',
{w: 1920, h: 1080}) posts end_rest_alpha.png.

usage: python scripts/make_seen_masks.py top=<alpha.png> end=<alpha.png>
"""
import os, sys
import numpy as np
from PIL import Image, ImageFilter

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'public', 'hero', 'seen')
LINE = 5  # px across, at 1920 wide

os.makedirs(OUT, exist_ok=True)
for arg in sys.argv[1:]:
    name, src = arg.split('=', 1)
    a = Image.open(src).convert('L')
    assert a.size == (1920, 1080), a.size
    edge = np.asarray(a.filter(ImageFilter.MaxFilter(LINE))).astype(int) - np.asarray(a.filter(ImageFilter.MinFilter(LINE)))
    edge = Image.fromarray(edge.clip(0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.8))
    for kind, m in (('fill', a), ('line', edge)):
        im = Image.new('RGBA', a.size, (255, 255, 255, 0))
        im.putalpha(m)
        p = os.path.join(OUT, f'{name}_{kind}.webp')
        im.save(p, 'WEBP', quality=60, alpha_quality=70, method=6)
        print(p, os.path.getsize(p) // 1000, 'kB')
