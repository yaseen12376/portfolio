"""Toolkit's finished pictures (toolkit_him.py) made ready for pack_toolkit.py: what hangs over the bench's edge throws a soft shadow on its front.

  python lay_toolkit.py <dir with tool_all/, tool_look/ ... each with him/ (or him_steady/)> <out dir> [--jobs 6]      <out dir>/<x>/f_0001.png ..."""
import os
import sys
from multiprocessing import Pool

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from clay_toolkit import BOX

arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
DARK, FALL, SOFT = 0.62, (2.0, 5.0), (2.2, 6.5)      # how dark; how far it falls (right, down) and how soft it is, near him and farther off, page px


def one(x):
    src, to = x; a = cv2.imread(src, cv2.IMREAD_UNCHANGED).astype(np.float32) / 255; h, w = a.shape[:2]; k = w / BOX[2]; line = -BOX[1] * k; assert abs(h / k - BOX[3]) < 1.5, (src, a.shape)
    under = np.clip(np.arange(h) - line, 0, 1)[:, None].astype(np.float32); al = a[..., 3] * under; s = 0
    for soft, m, d in ((SOFT[0], 0.5, 0.45), (SOFT[1], 0.6, 1.0)):
        s = s + m * cv2.GaussianBlur(cv2.warpAffine(al, np.float32([[1, 0, FALL[0] * k * d], [0, 1, FALL[1] * k * d]]), (w, h)), (0, 0), soft * k)
    s = np.clip(s, 0, 1) * DARK * under; o = a[..., 3] + s * (1 - a[..., 3]); c = a[..., :3] * a[..., 3:] / np.maximum(o, 1e-5)[..., None]
    cv2.imwrite(to, (np.clip(np.dstack([c, o]), 0, 1) * 255 + 0.5).astype(np.uint8), [cv2.IMWRITE_PNG_COMPRESSION, 1])


def main(src, out, jobs):
    for n in sorted(os.listdir(src)):
        h = next((p for p in (os.path.join(src, n, k) for k in ('him_steady', 'him')) if os.path.isdir(p)), None)
        if h:
            fs = sorted(x for x in os.listdir(h) if x.endswith('.png')); os.makedirs(os.path.join(out, n), exist_ok=True)
            with Pool(min(jobs, len(fs))) as p:
                p.map(one, [(os.path.join(h, x), os.path.join(out, n, x)) for x in fs], chunksize=4); print('LAID', n, len(fs), flush=True)


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], int(arg('--jobs', 6)))
