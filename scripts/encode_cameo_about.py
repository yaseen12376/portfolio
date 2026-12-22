"""About's cameo: the act and the idle moves, for src/sections/about-cameo.js.

The headline's "system," is the page's own text. He stands behind it and in
front of it at once, so every frame was rendered twice (build_hero.py
front_pass): all of him (f_####.png, drawn under the word), and what is nearer
the viewer than the letters, with his shadow on them (front_####.png, over
it). Both go in one picture per frame, so one decode always has the two
layers of one moment: the front layer is packed into a corner of the frame he
never reaches.

  - The front layer is cut to the letters (a little wider): anywhere else the
    layer under it shows the same, and where the cut goes through him the
    denoiser leaves a thin cool line.
  - Size: twice the page's px at the headline's largest (72 px to the em).

Writes public/about-cameo/<clip>/f_####.webp and manifest.json:
  fps, size       of the packed picture, px
  box             where it goes, in em of the headline, from the word's
                  origin (its left edge, on the baseline; y down)
  over            the front layer: where in the picture (px), and its box (em)
  bouts           {name: {n, hub, entry}}: `size` before the act, `lean` after;
                  entry: the frames close enough to the hub to cut from
  act             {n, word}: the word's angle at every frame (degrees)

usage: python scripts/encode_cameo_about.py [--q 80] [--clay 1] [--jobs 8]
Each clip is read from its lit render if that is complete, or with --clay 1
from its clay stand-in (about_clay_frames.py).
"""
import glob, json, math, os, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, maximum_filter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HERO = os.path.join(ROOT, 'scripts', 'blender', 'hero')
ANIM = os.path.join(HERO, 'anim')
sys.path[:0] = [os.path.join(ROOT, 'scripts'), ANIM, HERO]
OUT = os.path.join(ROOT, 'public', 'about-cameo')

EM = 144.0           # px to the em in the files: 2 x 72
PAD = 4              # px round what he covers
NEAR = 6             # px the front layer goes past the letters
PIVOT = (0.20, 0.30)  # the nail, em (about_act_rig.py)


def geometry():
    """The render's frame in em of the headline (about_on_page.py's camera)."""
    import about_act_rig as B
    import clips as CL
    c, (fw, fh) = CL.ABOUT_CAM, CL.ABOUT_FRAME['res']
    side = B.SIZE * c['dist'] / (c['lens'] / 36.0)           # the frame's square, em
    assert tuple(B.PIVOT) == PIVOT
    s = EM / (fw / side)                                     # file px to one of the render's
    # the word's origin in the render's px
    return s, ((side / 2 - B.M_EDGE - c['target'][0] * B.SIZE) * fw / side, fh - fw / 2)


def clean(a):
    a[:2] = a[-2:] = 0                                       # the denoiser's edge
    a[:, :2] = a[:, -2:] = 0
    a[a[..., 3] < 3] = 0
    return a


def scaled(im, s, x, y, gx, gy, w, h):
    """`im`, whose corner is at (x, y) in the crop's px, on the files' grid."""
    e = (gx / s - x, gy / s - y, (gx + w) / s - x, (gy + h) / s - y)
    return np.asarray(im.resize((w, h), Image.LANCZOS, box=e))


def letters(th, at, gx, gy, w, h):
    """The word's coverage on the grid, th degrees clockwise about its nail."""
    m = Image.open(os.path.join(ANIM, 'about_word.png')).convert('L')      # 200 px to the em, its origin at (100, 300)
    a, k = math.radians(th), EM / 200.0
    cx, cy = 100 + PIVOT[0] * 200, 300 - PIVOT[1] * 200
    px, py = at[0] - gx + PIVOT[0] * EM, at[1] - gy - PIVOT[1] * EM
    c, n = math.cos(a) / k, math.sin(a) / k
    m = m.transform((w, h), Image.AFFINE, (c, n, cx - c * px - n * py, -n, c, cy + n * px - c * py), Image.BICUBIC)
    return np.asarray(m, np.float32) / 255


def job(q):
    """One frame on the grid: (him, front), each RGBA uint8."""
    d, i, th, s, at, (bx, by, bw, bh), (fx, fy, fw, fh) = q
    read = lambda p: Image.fromarray(clean(np.asarray(Image.open(p).convert('RGBA')).copy()), 'RGBA')
    w, h = int(bw * s), int(bh * s)
    him = scaled(read(os.path.join(d, f'f_{i:04d}.png')), s, 0, 0, 0, 0, w, h).copy()
    gx, gy = math.ceil((fx - bx) * s), math.ceil((fy - by) * s)
    gw, gh = int((fx - bx + fw) * s) - gx, int((fy - by + fh) * s) - gy
    over = scaled(read(os.path.join(d, f'front_{i:04d}.png')), s, fx - bx, fy - by, gx, gy, gw, gh).copy()
    near = maximum_filter(letters(th, at, gx, gy, gw, gh), 2 * NEAR + 1)
    near = np.clip(gaussian_filter(near, 1.2) * 1.6 - 0.3, 0, 1)
    over[..., 3] = (over[..., 3] * near + 0.5).astype(np.uint8)
    for a in (him, over):
        a[a[..., 3] < 3] = 0
    return him, over, (gx, gy)


def extent(q):
    him, over, g = job(q)
    return him[..., 3] > 0, over[..., 3] > 0, g


def write(q):
    q, p, (x0, y0, x1, y1), (u0, v0, u1, v1), (px, py), quality = q
    him, over, _ = job(q)
    H, W = him.shape[:2]
    out = np.zeros((y1 - y0, x1 - x0, 4), np.uint8)
    a, b = him[max(0, y0):min(H, y1), max(0, x0):min(W, x1)], over[v0:v1, u0:u1]
    out[max(0, -y0):max(0, -y0) + a.shape[0], max(0, -x0):max(0, -x0) + a.shape[1]] = a
    out[py:py + b.shape[0], px:px + b.shape[1]] = b
    Image.fromarray(out, 'RGBA').save(p, 'WEBP', quality=quality, alpha_quality=100, method=4)   # 6: thirty times as slow, 6% smaller
    return os.path.getsize(p)


def corner(used, w, h):
    """Where a w x h block fits in what is never used: (x, y), the lowest, then the leftmost."""
    S = np.pad(used.astype(np.int64).cumsum(0).cumsum(1), ((1, 0), (1, 0)))
    H, W = used.shape
    if h > H or w > W:
        return None
    n = S[h:, w:] - S[:-h, w:] - S[h:, :-w] + S[:-h, :-w]
    y, x = np.where(n == 0)
    if not len(y):
        return None
    k = np.lexsort((x, -y))[0]
    return int(x[k]), int(y[k])


def near_hub(frames):
    from encode_cameo import near_hub as f
    return f(frames, 0, len(frames))


def main():
    arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
    quality, clay, jobs = int(arg('--q', 80)), arg('--clay', '0') == '1', int(arg('--jobs', 8))
    act = json.load(open(os.path.join(ANIM, 'about_act.json'), encoding='utf-8'))
    moves = json.load(open(os.path.join(ANIM, 'about_idle.json'), encoding='utf-8'))['moves']
    s, word_at = geometry()

    def source(clip, n):
        for d in (f'{clip}_hero', f'{clip}_hero_clay')[:2 if clay else 1]:
            d = os.path.join(ROOT, '_source-frames', 'blender', d)
            if all(os.path.exists(os.path.join(d, f'{p}_{i:04d}.png')) for i in range(1, n + 1) for p in ('f', 'front')):
                return d, json.load(open(os.path.join(d, 'crop.json')))
        raise SystemExit(f'{clip}: no complete render')
    Q = []                                                   # (clip, frame, job)
    for clip, parts in (('about_act', [('act', act['frames'])]), ('about_idle', [(k, v['frames']) for k, v in moves.items()])):
        d, C = source(clip, sum(len(f) for _, f in parts))
        box = tuple(C['box'])
        assert Q == [] or box == Q[0][2][5], 'the two renders are cropped differently'
        at = tuple((word_at[k] - box[k]) * s for k in (0, 1))
        i = 0
        print(clip, 'from', os.path.basename(d))
        for name, frames in parts:
            for t, fr in enumerate(frames):
                i += 1
                Q.append((name, t, (d, i, fr['word'], s, at, box, tuple(C['front']))))

    with ProcessPoolExecutor(jobs) as ex:
        him = over = None
        for a, b, g in ex.map(extent, [q for *_, q in Q], chunksize=8):
            him, over = (a, b) if him is None else (him | a, over | b)
        span = lambda m: (np.where(m.any(0))[0][[0, -1]], np.where(m.any(1))[0][[0, -1]])
        (x0, x1), (y0, y1) = span(him)
        (u0, u1), (v0, v1) = span(over)
        x0, y0, x1, y1 = int(x0) - PAD, int(y0) - PAD, int(x1) + 1 + PAD, int(y1) + 1 + PAD
        u0, v0, u1, v1 = max(0, int(u0) - 1), max(0, int(v0) - 1), int(u1) + 2, int(v1) + 2
        w, h = u1 - u0, v1 - v0
        pad = np.pad(him, ((16, 16 + h), (16 + w, 16)))      # what is used, with room about it
        view = lambda: maximum_filter(pad[y0 + 16:y1 + 16, x0 + 16 + w:x1 + 16 + w], 2 * PAD + 1)
        spot = corner(view(), w, h)
        while spot is None:                                  # no corner is free: widen to the left
            x0 -= 8
            spot = corner(view(), w, h)
        for name in {n for n, *_ in Q}:
            os.makedirs(os.path.join(OUT, name), exist_ok=True)
            for f in glob.glob(os.path.join(OUT, name, 'f_*.webp')):
                os.remove(f)
        todo = [(q, os.path.join(OUT, n, f'f_{t:04d}.webp'), (x0, y0, x1, y1), (u0, v0, u1, v1), spot, quality) for n, t, q in Q]
        size = sum(ex.map(write, todo, chunksize=8))

    at = Q[0][2][4]
    r = lambda v: round(float(v), 5)
    em = lambda x, y, w, h: [r((x - at[0]) / EM), r((y - at[1]) / EM), r(w / EM), r(h / EM)]
    M = dict(fps=act.get('fps', 24), size=[x1 - x0, y1 - y0], box=em(x0, y0, x1 - x0, y1 - y0),
             over=dict(at=[spot[0], spot[1], w, h], box=em(g[0] + u0, g[1] + v0, w, h)),
             bouts={k: dict(n=len(v['frames']), hub=v['hub'], entry=near_hub(v['frames'])) for k, v in moves.items()},
             act=dict(n=len(act['frames']), word=[round(f['word'], 3) for f in act['frames']]))
    json.dump(M, open(os.path.join(OUT, 'manifest.json'), 'w'))
    print(f'{len(Q)} frames of {M["size"]}, {size / 1e6:.1f} MB ({size / len(Q) / 1000:.0f} kB each); front {w}x{h} at {spot}; box {M["box"]}')


if __name__ == '__main__':
    main()
