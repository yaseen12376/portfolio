"""A clip drawn as a crop, laid on the whole picture and back (steady.py needs the whole one).

  python crop_clip.py wide <crops dir> <out dir> l,t,r,b [strip dir l,t,r,b]      a second crop, drawn above the first: they pass into each other where they overlap
  python crop_clip.py crop <whole dir> <out dir> l,t,r,b
--width: of the whole picture (1920)"""
import os
import sys

import numpy as np
from PIL import Image

W = int(sys.argv.pop(sys.argv.index('--width') + 1)) if '--width' in sys.argv else 1920; sys.argv = [a for a in sys.argv if a != '--width']; H = W * 9 // 16
box = lambda s: (lambda b: (int(b[0] * W), H - int((1 - b[1]) * H), int(b[2] * W) - int(b[0] * W), int((1 - b[1]) * H) - int((1 - b[3]) * H)))([float(v) for v in s.split(',')])
how, src, out = sys.argv[1:4]; x, y, w, h = box(sys.argv[4]); os.makedirs(out, exist_ok=True); fs = sorted(f for f in os.listdir(src) if f.endswith('.png'))


def laid(path, b):
    im = np.asarray(Image.open(path).convert('RGBA'), np.float32) / 255; assert im.shape[:2] == (b[3], b[2]), (path, im.shape, b); o = np.zeros((H, W, 4), np.float32); im = im.copy(); im[..., :3] *= im[..., 3:]; o[b[1]:b[1] + b[3], b[0]:b[0] + b[2]] = im; return o


for f in fs:
    if how == 'wide':
        o = laid(os.path.join(src, f), (x, y, w, h))
        if len(sys.argv) > 6:
            t = box(sys.argv[6]); u = laid(os.path.join(sys.argv[5], f), t); k = np.clip((np.arange(H) + 0.5 - y - 2) / (t[1] + t[3] - y - 4), 0, 1)[:, None, None]; o = o * k + u * (1 - k)
        o[..., :3] /= np.maximum(o[..., 3:], 1e-5); im = Image.fromarray((np.clip(o, 0, 1) * 255 + 0.5).astype(np.uint8), 'RGBA')
    else:
        im = Image.open(os.path.join(src, f)).convert('RGBA').crop((x, y, x + w, y + h))
    im.save(os.path.join(out, f), compress_level=1)
print(how, len(fs), (x, y, w, h))
