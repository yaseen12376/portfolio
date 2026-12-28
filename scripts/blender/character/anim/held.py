"""The small things he takes from his models: a hard hat no bigger than a bottle's cap to him, a slip of paper. In the models' own measure (metres; three.js: y up).

An act that has one carries <thing> (frames, 0..1: it is in his fingers), <thing>_at (frames, 3) and <thing>_M (frames, 3, 3): where its middle is in his world, and its
turn (x across, y away, z up). mesh(thing) -> points in his units, quads, its colour (light, not code values)."""
import numpy as np

HAT = [(0.0, 0.18), (0.07, 0.176), (0.12, 0.155), (0.16, 0.11), (0.185, 0.055), (0.19, 0.014), (0.228, 0.006), (0.228, -0.002), (0.19, -0.004), (0.17, 0.05), (0.11, 0.13), (0.0, 0.155)]      # kit/site.py: hard_hat (and its inside)
SLIP = (0.60, 0.32)      # long, high (src/three/scenes/mind-giant.js)
THINGS = ('hat', 'slip')


def lathe(profile, n=36):
    a = np.arange(n) * 2 * np.pi / n; v = np.array([[r * np.cos(x), r * np.sin(x), z] for r, z in profile for x in a]); q = [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for k in range(len(profile) - 1) for i in range(n)]; return v, np.array(q)


def box(lo, hi):
    v = np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])], float); return v, np.array([(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])


def mesh(thing, k):
    """k: a metre of the model in his world."""
    if thing == 'hat':
        v, q = lathe(HAT); w, r = box((-0.015, -0.17, 0.10), (0.015, 0.17, 0.192)); w[:, 2] = np.where(np.abs(w[:, 1]) > 0.1, w[:, 2] - 0.055, w[:, 2]); return np.concatenate([v, w]) * k, np.concatenate([q, r + len(v)]), (0.86, 0.50, 0.03)
    n, m = 14, 3; x, y = np.meshgrid(np.linspace(-0.5, 0.5, n), np.linspace(-0.5, 0.5, m)); v = np.stack([x * SLIP[0], 0.10 * SLIP[0] * (x + 0.5) ** 2 + 0 * y, y * SLIP[1]], -1).reshape(-1, 3); q = np.array([(j * n + i, (j + 1) * n + i, (j + 1) * n + i + 1, j * n + i + 1) for j in range(m - 1) for i in range(n - 1)]); return v * k, q, (0.86, 0.82, 0.72)



def paper(path, text='\u20b94,37,000'):
    """What is written on the slip, as src/three/scenes/mind-giant.js has it."""
    from PIL import Image, ImageDraw, ImageFont
    im = Image.new('RGB', (960, 512), '#f6efdc'); g = ImageDraw.Draw(im); f, r = (ImageFont.truetype(f'C:/Windows/Fonts/{n}.ttf', 152) for n in ('segoeprb', 'segoeuib')); one = lambda c: r if c == '\u20b9' else f; x = 480 - sum(one(c).getlength(c) for c in text) / 2      # (the hand it is written in has no rupee sign: a browser takes another's, too)
    for c in text:
        g.text((x, 310), c, '#b3261e', one(c), 'ls'); x += one(c).getlength(c)
    g.rectangle((140, 372, 820, 384), '#b3261e'); im.save(path)


def gone(d):
    """From which of an act's frames on the model's own is missing, because he has it or has given it away: (frames,)."""
    return np.maximum.accumulate(d['hat'] > 0.5) if 'hat' in d else np.zeros(1 << 16, bool)


def points(d, f, k):
    """{thing: ((len(f), n, 3), quads, colour, seen (len(f),))} of an act's frames f."""
    r = {}
    for t in THINGS:
        if t + '_at' in d:
            v, q, c = mesh(t, k); r[t] = (np.einsum('fij,nj->fni', d[t + '_M'][f], v) + d[t + '_at'][f][:, None], q, c, d[t][f] > 0.5)
    return r
