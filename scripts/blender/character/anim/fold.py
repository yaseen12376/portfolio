"""A fine pale line in the fold of his left sleeve, at the elbow, taken out of drawn pictures: the knit is folded sharper there than it can be, and the light catches the edge.

  python fold.py <frames dir> <act>.npz <act>_wear [--to <out dir>] [--jobs 4]      without --to: in place (doing it twice changes nothing more)

Only what is paler than its neighbours to both sides, no wider than a few pixels, and only in a soft round spot that follows the elbow."""
import os
import sys
from multiprocessing import Pool

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rig import IX

WIDE, SPOT = 7, 0.046      # how wide a line may be (px), how large the spot is (parts of a unit of him)


def spots(act, wear):
    """The elbow in each picture, and the size of the spot, in pixels."""
    s, z = np.load(act, allow_pickle=True), np.load(os.path.join(wear, 'scene.npz')); u = lambda v: v / np.linalg.norm(v, axis=-1, keepdims=True); p = s['joints'][:, IX['loarm.L']].astype(float); loc, at = z['cam'].astype(float), z['cam_at'].astype(float)
    d = u(at - loc); x = u(np.cross(d, [0, 0, 1.0])); y = np.cross(x, d); q = p - loc; dot = lambda a, b: (a * b).sum(-1); W, H = (int(v) for v in z['size']); k = float(z['lens']) / 24 * H; far = dot(q, d)
    return np.stack([z['axis'][0] * W + k * dot(q, x) / far, z['axis'][1] * H - k * dot(q, y) / far], 1), SPOT * k / far


def one(a):
    src, out, (cx, cy), r = a; cv2.setNumThreads(1); im = cv2.imread(src, cv2.IMREAD_UNCHANGED); h, w = im.shape[:2]; x0, x1, y0, y1 = max(int(cx - 2 * r), 0), min(int(cx + 2 * r), w), max(int(cy - 2 * r), 0), min(int(cy + 2 * r), h); done = 0.0
    if x1 - x0 > 20 and y1 - y0 > 20:
        c = im[y0:y1, x0:x1].astype(np.float32); rgb, al = c[..., :3], c[..., 3]; line = np.zeros(al.shape, np.float32); lum = cv2.GaussianBlur(rgb.mean(2), (0, 0), 0.5)
        tilt = [cv2.getRotationMatrix2D((WIDE // 2, WIDE // 2), t, 1) for t in (0, 18, -18)]; bar = np.zeros((WIDE, WIDE), np.uint8); bar[WIDE // 2] = 1
        line = np.min([lum - cv2.morphologyEx(lum, cv2.MORPH_OPEN, (cv2.warpAffine(bar, m, (WIDE, WIDE), flags=cv2.INTER_NEAREST) > 0).astype(np.uint8)) for m in tilt], 0)
        gy, gx = np.mgrid[y0:y1, x0:x1].astype(np.float32); spot = np.exp(-(((gx - cx) ** 2 + (gy - cy) ** 2) / r ** 2) ** 2); inside = cv2.erode((al > 250).astype(np.uint8), np.ones((7, 7), np.uint8)).astype(np.float32); red = (rgb[..., 2] > 2.0 * rgb[..., 1]).astype(np.float32)
        k = cv2.GaussianBlur(np.clip((line - 2.0) / 4.0, 0, 1) * inside * red, (0, 0), 1.0) * spot; k = np.clip(k * 1.8, 0, 1)[..., None]; low = cv2.blur(rgb, (WIDE + 4, 3)); base = np.minimum(rgb, cv2.GaussianBlur(np.dstack([cv2.morphologyEx(rgb[..., i], cv2.MORPH_OPEN, bar) for i in range(3)]), (0, 0), 1.2) * 0.5 + low * 0.5)
        c[..., :3] = rgb + k * (base - rgb); done = float(k.max()); im = im.copy(); im[y0:y1, x0:x1] = np.clip(np.round(c), 0, 255).astype(np.uint8)
    cv2.imwrite(out, im); return done


if __name__ == '__main__':
    opt = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d; src, act, wear = sys.argv[1:4]; to = opt('--to', src); os.makedirs(to, exist_ok=True); at, r = spots(act, wear); fs = sorted(f for f in os.listdir(src) if f.endswith('.png')); only = opt('--only', '')
    fs = [f for f in fs if not only or str(int(f[2:6])) in only.split(',')]
    with Pool(min(int(opt('--jobs', 4)), len(fs))) as p:
        d = p.map(one, [(os.path.join(src, f), os.path.join(to, f), at[int(f[2:6]) - 1], r[int(f[2:6]) - 1]) for f in fs], chunksize=4)
    print('FOLD', len(fs), 'pictures, a line found in', sum(x > 0.3 for x in d))
