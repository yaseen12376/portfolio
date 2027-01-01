"""The Hero's first rest, his hand on his chin: his forearm as a picture of its own, and his looks without it (after hero_set.py --part, and pack_hero.py).

  python pack_arm.py <frames dir with him/ look/ rest/ arm/> <left,top,right,bottom of the two parts' pictures, 0..1> [--q 86] [--dry]

rest/him/f_0001..0045.png: him without the forearm in every look, arm/him/f_0023.png: the forearm as he looks straight ahead; both only the part of the
picture where the forearm is. Above it his looks stay the pictures they were. Writes look/f_*.webp, look/arm_top.webp, the maps and hero.json."""
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pack_hero import ROOT, arg, flows

MELT = 14


def load(p):
    a = np.asarray(Image.open(p).convert('RGBA'), np.float32) / 255; a = a.copy(); a[..., :3] *= a[..., 3:]; return a


def save(a, p, q):
    al = a[..., 3:]; c = np.where(al > 1e-4, a[..., :3] / np.maximum(al, 1e-4), 0); Image.fromarray((np.clip(np.concatenate([c, al], 2), 0, 1) * 255 + 0.5).astype(np.uint8), 'RGBA').save(p, quality=q, alpha_quality=95, method=5); return os.path.getsize(p)


def main():
    src, b = sys.argv[1], [float(x) for x in sys.argv[2].split(',')]; q = int(arg('--q', 86)); out = os.path.join(ROOT, 'build', 'assets', 'character', 'hero'); info = json.load(open(os.path.join(out, 'hero.json'))); look = info['look']; top = look['places']['top']; cells = look['gx'] * look['gy']; mid = cells // 2; w, h = info['width'], info['width'] * 9 // 16
    at = [int(b[0] * w) - top['move'][0], h - int((1 - b[1]) * h) - top['move'][1]]; W, H = top['move'][2:]; rest = lambda i: load(os.path.join(src, 'rest', 'him', 'f_%04d.png' % (i + 1))); arm = load(os.path.join(src, 'arm', 'him', 'f_%04d.png' % (mid + 1))); hh, ww = arm.shape[:2]; assert ww == W and at[0] == 0 and at[1] + hh <= H, (arm.shape, at, top['move'])
    under = load(os.path.join(src, 'him', 'f_%04d.png' % (top['step'] + 1)))[top['move'][1]:top['move'][1] + H, top['move'][0]:top['move'][0] + W]; X, Y = np.arange(W) + 0.5, np.arange(H) + 0.5; d = np.minimum(np.minimum(X, W - X)[None], np.minimum(Y, H - Y)[:, None]); edge = np.clip(d / 12, 0, 1); edge = (edge * edge * (3 - 2 * edge))[..., None]      # (the crop's rim passes into the scroll's own picture, as in pack_hero.py)
    k = np.clip((np.arange(hh) + 0.5) / MELT, 0, 1); k = (k * k * (3 - 2 * k))[:, None, None]

    def cell(i):
        a = load(os.path.join(src, 'look', 'him', 'f_%04d.png' % (i + 1))); p = a[at[1]:at[1] + hh]; p[:] = rest(i) * k + p * (1 - k); return a

    # straight ahead, one over the other, they are the picture they are made from
    a = cell(mid); p = a[at[1]:at[1] + hh]; both = arm + p * (1 - arm[..., 3:]); was = load(os.path.join(src, 'look', 'him', 'f_%04d.png' % (mid + 1)))[at[1]:at[1] + hh]; e = np.abs(both - was).max(-1) * 255; print('the two over each other against the one picture: %.2f levels on average, %.1f %% of it more than 12 off' % (e.mean(), 100 * (e > 12).mean())); Image.fromarray((np.clip(np.concatenate([was, both, np.repeat(np.minimum(e / 60, 1)[..., None], 4, 2)], 1)[..., :3], 0, 1) * 255).astype(np.uint8)).save(os.path.join(src, 'arm_check.png')); assert e.mean() < 2.0, 'they do not fit'
    if '--dry' in sys.argv:
        return
    ys, xs = np.nonzero(arm[..., 3] > 0.004); m = 6; x0, y0, x1, y1 = max(xs.min() - m, 0), max(ys.min() - m, 0), min(xs.max() + m + 1, ww), min(ys.max() + m + 1, hh); cut = arm[y0:y1, x0:x1].copy(); cut[0] = cut[-1] = 0; cut[:, 0] = cut[:, -1] = 0
    top['arm'] = [int(x0), int(y0 + at[1]), int(x1 - x0), int(y1 - y0)]; n = save(cut, os.path.join(out, 'look', 'arm_top.webp'), q + 4)
    with ThreadPoolExecutor(6) as ex:
        size = sum(ex.map(lambda i: save(cell(i) * edge + under * (1 - edge), os.path.join(out, 'look', 'f_%04d.webp' % (top['first'] + i + 1)), q), range(cells)))
    f = flows(os.path.join(out, 'look'), look['places']); json.dump(info, open(os.path.join(out, 'hero.json'), 'w')); print('PACKED his forearm', top['arm'], n // 1024, 'KB, his looks', size // 1024, 'KB, the maps', f, 'MB')


if __name__ == '__main__':
    main()
