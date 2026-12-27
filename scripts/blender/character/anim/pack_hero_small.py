"""The Hero's pictures for phones and tablets: two thirds as wide (1280), from the packed ones. And the first ones everybody gets, a third
as wide (640): the whole scroll in some 2 MB, so he goes with it from the start, and is sharp as soon as the real ones are here.

    python scripts/blender/character/anim/pack_hero_small.py [pack folder] [--only tiny]

The page has 21 steps of three layers unpacked at a time: at 1920 px that is half a gigabyte, more than a phone
gives a page. Everything drawn from them goes by parts of the picture, so the sizes in hero.json stay as they are
(src/sections/hero-layers.js: `small`). Also writes the poster, the first step with its layers together.

Before that what is in front of him is calmed: the sheet of glass and the pole, out of focus and right before the lens, were kept in 16
steps of coverage, strewn like sand. It could be seen, and it is what a picture of 500 KB was made of; as the even veil it is it has 15.

And half/: the room at half its width, for the steps where it is so far out of focus that nobody could tell (LOST). There it goes past at its
quickest, and each picture sent to the graphics card is 2 MB and not 8.
"""
import shutil
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

ONLY = sys.argv[sys.argv.index('--only') + 1] if '--only' in sys.argv else ''
GIVEN = [a for a in sys.argv[1:] if not a.startswith('--') and a != ONLY]
PACK = Path(GIVEN[0] if GIVEN else 'build/assets/character/hero')
PART = 1280 / 1920
QUALITY = {'set': 74, 'him': 80, 'front': 66, 'look': 80, 'wave': 78, 'slip': 78}
LOST = 7  # of 255: what one pixel in a thousand may be off by
TINY = {'set': 62, 'him': 66, 'front': 60}  # (their quality; only of the scroll)
ALPHA = {'front': 100}  # (in fewer steps it is sand again)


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


def tiny(job):
    path, layer = job
    im = Image.open(path)
    out = im.convert('RGB').resize((640, 360), Image.LANCZOS) if layer == 'set' else picture(smaller(through(im), (640, 360)))
    to = PACK / 'tiny' / layer / path.name
    to.parent.mkdir(parents=True, exist_ok=True)
    out.save(to, quality=TINY[layer], alpha_quality=60, method=6)
    return f'tiny {layer}', path.stat().st_size, to.stat().st_size


def half(path):
    a = np.asarray(Image.open(path).convert('RGB'), np.float32)
    small = Image.open(path).convert('RGB').resize((960, 540), Image.BOX)
    to = PACK / 'half' / 'set' / path.name
    to.parent.mkdir(parents=True, exist_ok=True)
    small.save(to, quality=95, method=6)
    back = cv2.resize(np.asarray(Image.open(to).convert('RGB'), np.float32), (1920, 1080), interpolation=cv2.INTER_LINEAR)
    good = np.quantile(np.abs(back - a).max(2), 0.999) <= LOST
    if not good:
        to.unlink()
    return good


def calm(path):
    """Even where it is only sand, as it was where there is an edge."""
    was = PACK / 'front_was' / path.name
    was.parent.mkdir(exist_ok=True)
    if not was.exists():
        shutil.copy2(path, was)
    a = through(Image.open(was)).astype(np.float32)
    even, near, wide = (cv2.GaussianBlur(a, (0, 0), s) for s in (3.2, 1.2, 6))
    steep = cv2.GaussianBlur(np.abs(near - wide).max(-1), (0, 0), 2)[..., None]
    some, much = np.clip((steep - 0.012) / 0.03, 0, 1), np.clip((steep - 0.06) / 0.05, 0, 1)
    out = (even * (1 - some) + near * some) * (1 - much) + a * much
    picture(out.clip(0, 1)).save(path, quality=84, alpha_quality=100, method=6)
    return path.name, was.stat().st_size, path.stat().st_size


def poster():
    first = sorted((PACK / 'set').glob('f_*.webp'))[0].name
    over = through(Image.open(PACK / 'set' / first))
    for p in (PACK / 'him' / 'f_0001.webp', PACK / 'front' / first):
        if p.exists():
            top = through(Image.open(p))
            over = top + over * (1 - top[..., 3:])
    picture(over).convert('RGB').resize((1600, 900), Image.LANCZOS).save(PACK / 'poster.webp', quality=86, method=6)


if __name__ == '__main__':
    sizes = {}
    scroll = min(int(p.stem[2:]) for p in (PACK / 'set').glob('f_*.webp'))
    with ProcessPoolExecutor(8) as pool:
        done = list(pool.map(calm, sorted((PACK / 'front').glob('f_*.webp')), chunksize=4))
        print(f'front, calmed: {sum(a for _, a, _ in done) / 1e6:.1f} MB -> {sum(b for _, _, b in done) / 1e6:.1f} MB')
        rooms = [p for p in sorted((PACK / 'set').glob('f_*.webp')) if int(p.stem[2:]) >= scroll]
        print(f'half the width does for {sum(pool.map(half, rooms, chunksize=8))} of {len(rooms)} rooms')
        first = [(p, layer) for layer in TINY for p in sorted((PACK / layer).glob('f_*.webp')) if int(p.stem[2:]) >= scroll]
        rest = [] if ONLY == 'tiny' else [(p, layer) for layer in QUALITY for p in sorted((PACK / layer).glob('f_*.webp'))]
        for work, jobs in ((tiny, first), (one, rest)):
            for layer, a, b in pool.map(work, jobs, chunksize=8):
                s = sizes.setdefault(layer, [0, 0, 0])
                s[0] += 1; s[1] += a; s[2] += b
    if ONLY != 'tiny':
        poster()
        print('poster', (PACK / 'poster.webp').stat().st_size // 1024, 'KB')
    for layer, (n, a, b) in sizes.items():
        print(f'{layer}: {n} pictures, {a / 1e6:.1f} MB -> {b / 1e6:.1f} MB')
