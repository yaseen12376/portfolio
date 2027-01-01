"""The Work store's finished pictures (work_him.py) made ready for pack_work.py: under him, what his hands and sleeves keep of the light on the roof.

  python lay_work.py <dir with counts/ watches/ you/ follows/, each with him/ or him_steady/> <out dir> [--jobs 4]      <out dir>/<clip>/f_0001.png ...

The shade is clay_work.py's (Shot.shade), worked out from where he is. The store has cut him already; what shines through its seams (it is a shell, its walls
meet in hair-thin gaps) is taken out where clay_work.py shows nothing of him, and so is a crumb of him in a hole of the model (whole)."""
import os
import sys
from multiprocessing import Pool

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import clay_work as C
import preview as V
from stage import *

ACTS = os.path.join(C.G.HERE, '..', '..', '..', '..', '..', 'build', '3d', 'character', 'P', 'anim')
CLIPS = (dict(store='counts', site='hats', mind='slip')[C.G.CLIP], 'watches', 'you', 'follows')


def whole(al):
    """Him without the crumbs a hole in the model shows of his jeans: a few px, far from the rest of him, there on one picture and gone on the next."""
    k, l, s, _ = cv2.connectedComponentsWithStats((al > 0.04).astype(np.uint8), connectivity=8)
    if k < 3:
        return al
    big = 1 + int(np.argmax(s[1:, 4])); far = cv2.distanceTransform((l != big).astype(np.uint8), cv2.DIST_L2, 5)
    for i in range(1, k):
        if i != big and s[i, 4] < 60 and far[l == i].min() > 40:
            al = np.where(cv2.dilate((l == i).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0, 0, al)
    return al


def shut(px):
    """The store's passage is closed at its back since January 2027, and these pictures were taken while it was open: his leg showed through it, over whoever
    walked there. What shows of his jeans goes: dark, and bluer than red; the arm he reaches down with is neither. px: a picture, BGRA 0..255, changed."""
    b, r, al = px[..., 0].astype(int), px[..., 2].astype(int), px[..., 3]; low = np.arange(px.shape[0])[:, None] > 0.69 * px.shape[0]
    k, l, s, _ = cv2.connectedComponentsWithStats((low & (al > 4) & (b >= r) & (px[..., :3].max(-1) < 112)).astype(np.uint8), connectivity=8)
    jeans = np.isin(l, [i for i in range(1, k) if s[i, 4] > 8]); near = cv2.dilate(jeans.astype(np.uint8), np.ones((7, 7), np.uint8)) > 0
    px[jeans | (near & low & (r < b + 14))] = 0      # (its soft edge with it, and nothing of the hand before it)
    k, l, s, _ = cv2.connectedComponentsWithStats((px[..., 3] > 4).astype(np.uint8), connectivity=8)
    for i in range(1, k):      # crumbs of that edge that hang on nothing
        if s[i, 1] > 0.69 * px.shape[0] and s[i, 4] < 400:
            px[l == i] = 0
    return px


def some(x):
    src, act, out, fs = x; cv2.setNumThreads(1); rig = Rig(); look, face = Look(rig), V.X.Face(); d = C.load(act, False); w = cv2.imread(os.path.join(src, fs[0]), cv2.IMREAD_UNCHANGED).shape[1]; shot = C.Shot(rig.floor, C.BOX, w / (C.BOX[2] - C.BOX[0]), 1)
    for i in range(0, len(fs), 10):
        g = fs[i:i + 10]; pts, _ = C.points(rig, look, face, d, np.array([int(n[2:6]) - 1 for n in g]))
        for k, n in enumerate(g):
            a = cv2.imread(os.path.join(src, n), cv2.IMREAD_UNCHANGED).astype(np.float32) / 255; assert a.shape[:2] == (shot.H, shot.W), (n, a.shape, (shot.H, shot.W)); al = a[..., 3]; shot.draw(look, pts, k); zb, leg = shot.deep; on = (zb > 0) & np.where(leg, shot.zb <= 0, zb > shot.zb); gap = (shot.zb > 0) & (cv2.dilate(on.astype(np.uint8), np.ones((7, 7), np.uint8)) == 0); al = whole(al * (1 - cv2.GaussianBlur(gap.astype(np.float32), (0, 0), 0.7))); sh = shot.shade(pts, k); o = al + sh * (1 - al)
            px = np.round(np.clip(np.dstack([a[..., :3] * (al / np.maximum(o, 1e-4))[..., None], o]), 0, 1) * 255).astype(np.uint8)
            cv2.imwrite(os.path.join(out, n), shut(px) if C.G.CLIP == 'store' else px)
    return len(fs)


def main():
    src, out = sys.argv[1:3]; jobs = int(V.arg('--jobs', 4))
    for n in CLIPS:
        h = next((p for p in (os.path.join(src, n, k) for k in ('him_steady', 'him')) if os.path.isdir(p)), None)
        if not h:
            print('NOT THERE', n); continue
        fs = sorted(x for x in os.listdir(h) if x.endswith('.png')); os.makedirs(os.path.join(out, n), exist_ok=True); parts = [list(p) for p in np.array_split(fs, min(jobs, len(fs)))]
        with Pool(len(parts)) as p:
            print('LAID', n, sum(p.map(some, [(h, os.path.join(ACTS, f'{C.G.CLIP}_{n}.npz'), os.path.join(out, n), q) for q in parts])), flush=True)


if __name__ == '__main__':
    main()
