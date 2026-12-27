"""His single loose hairs, taken off drawn pictures: over big white letters they look like scratches.

  python wisps.py <frames dir> <act>.npz <act>_wear [--to <out dir>] [--jobs 4] [--only 1,75]      without --to: in place (doing it twice changes nothing more)

Round his head, what is thinner than a lock and further than a pixel or two from the rest of him goes. What is solid (his glasses, seen from the side) stays. (A new render can leave them
out itself: `fly=0`, contact_him.py.)"""
import os
import sys
from multiprocessing import Pool

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rig import IX

ROUND = 0.30      # how far round the middle of his head (parts of a unit of him)
disc = lambda n: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (n, n))


def spots(act, wear):
    """The middle of his head in each picture, and how far round it."""
    s, z = np.load(act, allow_pickle=True), np.load(os.path.join(wear, 'scene.npz')); u = lambda v: v / np.linalg.norm(v, axis=-1, keepdims=True); i = IX['head']; p = s['joints'][:, i].astype(float) + s['R'][:, i].astype(float) @ np.array([0, 0, 0.13]); loc, at = z['cam'].astype(float), z['cam_at'].astype(float)
    d = u(at - loc); x = u(np.cross(d, [0, 0, 1.0])); y = np.cross(x, d); q = p - loc; dot = lambda a, b: (a * b).sum(-1); W, H = (int(v) for v in z['size']); k = float(z['lens']) / 24 * H; far = dot(q, d)
    return np.stack([z['axis'][0] * W + k * dot(q, x) / far, z['axis'][1] * H - k * dot(q, y) / far], 1), ROUND * k / far


def one(a):
    src, out, (cx, cy), r = a; cv2.setNumThreads(1); im = cv2.imread(src, cv2.IMREAD_UNCHANGED); h, w = im.shape[:2]; x0, x1, y0, y1 = max(int(cx - 1.3 * r), 0), min(int(cx + 1.3 * r), w), max(int(cy - 1.3 * r), 0), min(int(cy + 1.3 * r), h); gone = 0.0
    if x1 - x0 > 20 and y1 - y0 > 20:
        al = im[y0:y1, x0:x1, 3].astype(np.float32); core = np.clip((cv2.morphologyEx(al, cv2.MORPH_OPEN, disc(5)) - 60) * (255 / 195), 0, 255); hard = (al > 235).astype(np.uint8); n, lab, st, _ = cv2.connectedComponentsWithStats(hard, connectivity=8); big = np.isin(lab, np.nonzero(st[:, cv2.CC_STAT_AREA] >= 60)[0][1:]) if n > 1 else hard * 0
        solid = cv2.morphologyEx(big.astype(np.uint8), cv2.MORPH_OPEN, disc(3)); keep = cv2.GaussianBlur(np.maximum(cv2.dilate(core, disc(5)), cv2.dilate(solid, disc(5)) * 255.0), (0, 0), 0.6)
        gy, gx = np.mgrid[y0:y1, x0:x1].astype(np.float32); on = np.clip((1.2 - np.hypot(gx - cx, gy - cy) / r) / 0.15, 0, 1); new = al + on * (np.minimum(al, keep) - al); gone = float((al - new).sum() / 255); im = im.copy(); im[y0:y1, x0:x1, 3] = np.round(new).astype(np.uint8)
    cv2.imwrite(out, im); return gone


if __name__ == '__main__':
    opt = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d; src, act, wear = sys.argv[1:4]; to = opt('--to', src); os.makedirs(to, exist_ok=True); at, r = spots(act, wear); only = opt('--only', '')
    fs = [f for f in sorted(os.listdir(src)) if f.endswith('.png') and (not only or str(int(f[2:6])) in only.split(','))]
    with Pool(min(int(opt('--jobs', 4)), len(fs))) as p:
        d = p.map(one, [(os.path.join(src, f), os.path.join(to, f), at[int(f[2:6]) - 1], r[int(f[2:6]) - 1]) for f in fs], chunksize=4)
    print('WISPS', len(fs), 'pictures; hair taken off, px in each: %.0f on average, %.0f at most' % (np.mean(d), max(d)))
