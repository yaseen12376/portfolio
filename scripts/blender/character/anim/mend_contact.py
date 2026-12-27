"""Contact: a sliver of his sweater that comes through the skin between thumb and hand while his arms are folded, painted over with the skin round it.

  python mend_contact.py <frames dir> <out dir> [--jobs 3]      a picture without the sliver is copied as it is; each mended one is printed with where and how many pixels

A sliver is red that lies wholly inside skin where his thumb leaves the hand (WEB; OPENS, as his arms open): between his fingers the sleeve is rightly seen. And the other way round, FLECKS: crumbs of skin
that come through the sleeve for a picture or two."""
import argparse
import glob
import os
import shutil
from concurrent.futures import ProcessPoolExecutor

import cv2
import numpy as np

WEB = (738, 503, 48, 38)            # x, y, w, h, arms folded
OPENS = {17: (738, 515, 30, 25), 18: (715, 515, 50, 25), 19: (700, 515, 50, 25), 20: (690, 515, 36, 25)}
FLECKS = {23: (655, 505, 90, 60), 24: (655, 505, 90, 60)}
MOST = 45                           # pixels: a sliver is small


def holes(inside, most, far=1e9):
    """The pieces of what is not `inside` that never reach the edge of the box, and are small; none right of `far`, where the thumb's own shadow is."""
    n, l, s, _ = cv2.connectedComponentsWithStats((~inside).astype(np.uint8), 4); h, w = inside.shape; m = np.zeros((h, w), bool); at = []
    for i in range(1, n):
        x, y, a, b, k = s[i]
        if k <= most and x + a / 2 <= far and x > 0 and y > 0 and x + a < w and y + b < h: m |= l == i; at.append((int(x + a / 2), int(y + b / 2), int(k)))
    return m, at


def one(job):
    src, dst, f = job; i = cv2.imread(src, -1); done = []; act = 'act' in src.replace('\\', '/').split('/'); W = []
    if not act or f < 9 or f > 249: W.append((WEB, False))
    if act and f in OPENS: W.append((OPENS[f], False))
    if act and f in FLECKS: W.append((FLECKS[f], True))
    for (x, y, w, h), inv in W:
        c = i[y:y + h, x:x + w]; B, G, R = (c[..., k].astype(int) for k in range(3)); rich = G * 100 > R * 50; m = np.zeros((h, w), bool); at = []
        for k in ((30,) if inv else (44, 40, 36)):                       # red against skin; the shadow under the thumb lies between them (0.45 to 0.6), and may join a sliver to the sleeve outside at one and not at the next
            skin = (G * 100 > R * k) | (c[..., 3] < 250); m1, a1 = holes(~skin if inv else skin, MOST, 40 if x == WEB[0] and w == WEB[2] else 1e9); m |= m1; at = max(at, a1, key=lambda q: sum(z[2] for z in q))
        if not at: continue
        wide = cv2.dilate(m.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))) > 0; good = ((~rich if inv else rich) & ~wide).astype(np.float32); v = c[..., :3].astype(np.float32)
        n = cv2.GaussianBlur(good, (0, 0), 2.0); f1 = cv2.GaussianBlur(v * good[..., None], (0, 0), 2.0) / np.maximum(n, 1e-6)[..., None]      # filled from true skin only
        soft = np.minimum(cv2.GaussianBlur(wide.astype(np.float32), (0, 0), 0.7) * 1.6, 1)[..., None] * (n > 1e-4)[..., None]; soft[~wide & (rich if inv else ~rich)] = 0
        c[..., :3] = np.clip(v + (f1 - v) * soft + 0.5, 0, 255).astype(np.uint8); done += [(x + q, y + r, k) for q, r, k in at]
    if done: cv2.imwrite(dst, i)
    else: shutil.copyfile(src, dst)
    return f, done


if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('src'); p.add_argument('out'); p.add_argument('--jobs', type=int, default=3); a = p.parse_args(); os.makedirs(a.out, exist_ok=True)
    J = [(s, os.path.join(a.out, os.path.basename(s)), int(os.path.basename(s)[2:6])) for s in sorted(glob.glob(a.src + '/f_*.png'))]
    with ProcessPoolExecutor(a.jobs) as e: r = [x for x in e.map(one, J, chunksize=8) if x[1]]
    print(len(J), 'pictures,', len(r), 'mended:', ' '.join(f"{f}:{'+'.join(f'{x},{y}({k})' for x, y, k in d)}" for f, d in r))
