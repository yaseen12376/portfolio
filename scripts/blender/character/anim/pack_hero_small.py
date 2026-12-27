"""The Hero's pictures for phones and tablets: two thirds as wide (1280), from the packed ones.

    python scripts/blender/character/anim/pack_hero_small.py [pack folder]

The page has 21 steps of three layers unpacked at a time: at 1920 px that is half a gigabyte, more than a phone
gives a page. Everything drawn from them goes by parts of the picture, so the sizes in hero.json stay as they are
(src/sections/hero-layers.js: `small`). Also writes the poster, the first step with its layers together.
"""
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

PACK = Path(sys.argv[1] if len(sys.argv) > 1 else 'build/assets/character/hero')
PART = 1280 / 1920
QUALITY = {'set': 74, 'him': 80, 'front': 66, 'look': 80, 'wave': 78, 'slip': 78}
ALPHA = {'front': 40}  # (glass and a pole, both out of focus: all of its weight was in its edges)


def through(im):
    """Its colours times its coverage: mixed as they are seen, no dark or light edge comes from what is transparent."""
    a = np.asarray(im.convert('RGBA'), np.float32) / 255
    return np.dstack([a[..., :3] * a[..., 3:], a[..., 3]])


def smaller(a, size):
    return np.dstack([np.asarray(Image.fromarray(a[..., c]).resize(size, Image.LANCZOS)) for c in range(4)]).clip(0, 1)


def picture(a):
    a = np.dstack([(a[..., :3] / np.maximum(a[..., 3:], 1e-4)).clip(0, 1), a[..., 3]])
    return Image.fromarray((a * 255 + 0.5).astype(np.uint8), 'RGBA')


def one(job):
    path, layer = job
    im = Image.open(path)
    size = [max(1, round(v * PART)) for v in im.size]
    to = PACK / 'small' / layer / path.name
    to.parent.mkdir(parents=True, exist_ok=True)
    out = im.convert('RGB').resize(size, Image.LANCZOS) if im.mode == 'RGB' else picture(smaller(through(im), size))
    out.save(to, quality=QUALITY[layer], alpha_quality=ALPHA.get(layer, 90), method=6)
    return layer, path.stat().st_size, to.stat().st_size


def poster():
    first = sorted((PACK / 'set').glob('f_*.webp'))[0].name
    over = through(Image.open(PACK / 'set' / first))
    for p in (PACK / 'him' / 'f_0001.webp', PACK / 'front' / first):
        if p.exists():
            top = through(Image.open(p))
            over = top + over * (1 - top[..., 3:])
    picture(over).convert('RGB').resize((1600, 900), Image.LANCZOS).save(PACK / 'poster.webp', quality=86, method=6)


if __name__ == '__main__':
    jobs = [(p, layer) for layer in QUALITY for p in sorted((PACK / layer).glob('f_*.webp'))]
    sizes = {}
    with ProcessPoolExecutor(8) as pool:
        for layer, a, b in pool.map(one, jobs, chunksize=8):
            s = sizes.setdefault(layer, [0, 0, 0])
            s[0] += 1; s[1] += a; s[2] += b
    poster()
    for layer, (n, a, b) in sizes.items():
        print(f'{layer}: {n} pictures, {a / 1e6:.1f} MB -> {b / 1e6:.1f} MB')
    print('poster', (PACK / 'poster.webp').stat().st_size // 1024, 'KB')
