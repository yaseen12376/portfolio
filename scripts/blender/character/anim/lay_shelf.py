"""The jars' finished pictures (shelf_him.py) made ready for pack_shelf.py: he stands on the hall's polished floor, with his shadow and what it mirrors of him.

  python lay_shelf.py <dir with restL/, claims/ ... each with him/ (or him_steady/)> <out dir> [--jobs 6]      <out dir>/<x>/f_0001.png ...

Shadow and reflection are the case study's (lay_case.py), in clay_shelf.py's box: that has room for them under his feet."""
import os
import sys
from multiprocessing import Pool

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lay_case as LC

arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d


def init(n):
    cv2.setNumThreads(1); LC.DOWN = 0; w = os.path.join(LC.ACTS, f'shelf_{n}_wear'); s = dict(np.load(os.path.join(w, 'scene.npz'))); go = s['go']; s['cam'], s['cam_at'] = s['cam'] - np.stack([go, 0 * go, 0 * go], 1), s['cam_at'] - np.stack([go, 0 * go, 0 * go], 1); LC.E = LC.Eye(s); raw = [np.load(os.path.join(w, k + '.npy'), mmap_mode='r') for k in ('soleL', 'soleR')]
    LC.soles = lambda f: [np.asarray(q[f], float) - [go[f], 0, 0] for q in raw]      # (his camera goes along with him)


def one(x):
    f, src, to = x; E = LC.E; a = cv2.imread(src, cv2.IMREAD_UNCHANGED).astype(np.float32) / 255; assert a.shape == (E.h, E.W, 4), (src, a.shape, (E.h, E.W)); sh, r = LC.shadow(f)[..., None], LC.reflection(a, f); g = np.dstack([r[..., :3] + LC.WARM * sh * (1 - r[..., 3:]), r[..., 3:] + sh * (1 - r[..., 3:])]); o = np.dstack([a[..., :3] * a[..., 3:], a[..., 3]]) + g * (1 - a[..., 3:])
    cv2.imwrite(to, (np.clip(np.dstack([o[..., :3] / np.maximum(o[..., 3:], 1e-5), o[..., 3]]), 0, 1) * 255 + 0.5).astype(np.uint8), [cv2.IMWRITE_PNG_COMPRESSION, 1])


def main(src, out, jobs):
    for n in sorted(os.listdir(src)):
        h = next((p for p in (os.path.join(src, n, k) for k in ('him_steady', 'him')) if os.path.isdir(p)), None)
        if h:
            fs = sorted(x for x in os.listdir(h) if x.endswith('.png')); os.makedirs(os.path.join(out, n), exist_ok=True)
            with Pool(min(jobs, len(fs)), init, (n,)) as p:
                p.map(one, [(int(x[2:6]) - 1, os.path.join(h, x), os.path.join(out, n, x)) for x in fs], chunksize=4); print('LAID', n, len(fs), flush=True)


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], int(arg('--jobs', 6)))
