"""The Hero's three layers, from Blender's pictures to what the page loads (src/sections/hero-layers.js).

  python pack_hero.py <frames dir with set/ him/ front/> [--him dir] [--look dir] [--width 1280] [--q 82]      writes build/assets/character/hero/"""
import json
import os
import shutil
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), *['..'] * 4))
arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
OPEN = 60


def melt(im, under, at, size, px=12):
    """A crop whose outer pixels pass into the picture it will lie on (not where the crop ends with the picture itself)."""
    a, b = (np.asarray(x.convert('RGBA'), np.float32) / 255 for x in (im, under)); h, w = a.shape[:2]; X, Y = np.arange(w) + 0.5, np.arange(h) + 0.5; far = 1e6
    d = np.minimum(np.minimum(X if at[0] > 0 else far, w - X if at[0] + w < size[0] else far)[None], np.minimum(Y if at[1] > 0 else far, h - Y if at[1] + h < size[1] else far)[:, None]); k = np.clip(d / px, 0, 1); k = (k * k * (3 - 2 * k))[..., None]; al = a[..., 3:] * k + b[..., 3:] * (1 - k)
    c = (a[..., :3] * a[..., 3:] * k + b[..., :3] * b[..., 3:] * (1 - k)) / np.maximum(al, 1e-5); return Image.fromarray((np.clip(np.concatenate([c, al], 2), 0, 1) * 255 + 0.5).astype(np.uint8), 'RGBA')


def flows(o, places):
    """How the picture moves from cell to cell (flow.py), for the page to make every look between them: right | down, a cell under the other."""
    M = np.load(os.path.join(ROOT, 'build', '3d', 'character', 'P', 'anim', 'hero_look_flow.npz')); size = 0
    for k, v in places.items():
        F = M[k]; most = float(np.abs(F).max()); b = np.round(F / most * 127 + 128).astype(np.uint8); b = np.concatenate([b[..., :2], b[..., 2:]], 2).reshape(-1, F.shape[2] * 2, 2); p = os.path.join(o, f'flow_{k}.webp'); Image.fromarray(np.dstack([b, np.full(b.shape[:2], 128, np.uint8)])).save(p, lossless=True, method=6); v['flow'] = round(most, 6); size += os.path.getsize(p)
    return round(size / 1e6, 2)


def lens():
    """Where the camera is at every step and what it looks at, heights from the floor: the page stands words in the room with it."""
    d = np.load(os.path.join(ROOT, 'build', '3d', 'character', 'P', 'anim', 'hero.npz')); up = np.array([0, 0, float(d['floor'])]); return [[round(float(x), 4) for x in np.r_[c - up, a - up]] for c, a in zip(d['cam'], d['cam_at'])]


def main():
    src = sys.argv[1]; out = os.path.join(ROOT, 'build', 'assets', 'character', 'hero'); W = int(arg('--width', 1280)); H = W * 9 // 16; q = int(arg('--q', 82)); empty = []; size = {}
    # (<layer>_was: what pack_hero_small.py kept of the one before; it would put that back over these)
    for k in ('set', 'him', 'front'):
        d = arg('--him', os.path.join(src, k)) if k == 'him' else os.path.join(src, k); o = os.path.join(out, k); shutil.rmtree(o, ignore_errors=True); shutil.rmtree(o + '_was', ignore_errors=True); os.makedirs(o); fs = sorted(x for x in os.listdir(d) if x.endswith('.png'))

        def one(x):
            im = Image.open(os.path.join(d, x)); n = int(x[2:6])
            if k == 'front' and np.asarray(im)[..., 3].max() < 6:
                empty.append(n); return 0
            im = im.convert('RGB' if k == 'set' else 'RGBA'); im = im if k == 'set' or im.width == W else im.resize((W, H), Image.LANCZOS); p = os.path.join(o, x[:-4] + '.webp'); im.save(p, quality=dict(set=q - 6, him=q, front=q - 14)[k], alpha_quality=90 if k == 'him' else 70, method=4); return os.path.getsize(p)
        with ThreadPoolExecutor(8) as e:
            size[k] = round(sum(e.map(one, fs)) / 1e6, 2)
    # his head and eyes turned to every cell of a grid (acts/hero_look.py): crops of the first and the last scroll frame
    look, d = None, os.path.join(src, 'look', 'him')
    if os.path.isdir(d) and '--plain' not in sys.argv:
        look = json.load(open(os.path.join(ROOT, 'build', '3d', 'character', 'P', 'anim', 'hero_look.json'))); o = os.path.join(out, 'look'); shutil.rmtree(o, ignore_errors=True); os.makedirs(o); im = Image.open(os.path.join(src, 'him', 'f_0001.png')); w, h = im.size; assert w == W, 'the crops are drawn for the full size only'
        rect = lambda b: [int(b[0] * w), h - int((1 - b[1]) * h), int(b[2] * w) - int(b[0] * w), int((1 - b[1]) * h) - int((1 - b[3]) * h)]

        still = lambda f: Image.open(os.path.join(arg('--him', os.path.join(src, 'him')), 'f_%04d.png' % (f + 1))); cells = look['gx'] * look['gy']; under, at = {}, {}
        for k, v in look['places'].items():      # what each crop lies on: the scroll's own frame, or for the blinks the open eyes of the same look
            m, e = rect(v['move']), rect(v['eyes']); fr = still(v['frame']).crop((m[0], m[1], m[0] + m[2], m[1] + m[3]))
            for i in range(cells * look['lids']):
                n = v['first'] + i; at[n] = m if i < cells else e; under[n] = (lambda fr=fr: fr) if i < cells else (lambda n=v['first'] + i % cells, m=m, e=e: Image.open(os.path.join(src, 'look', 'him', 'f_%04d.png' % (n + 1))).crop((e[0] - m[0], e[1] - m[1], e[0] - m[0] + e[2], e[1] - m[1] + e[3])))

        for k, v in look['places'].items():      # looking straight ahead he is the scroll's own picture: any difference is a mistake in the light or the pose
            f = lambda im: (lambda x: x[..., :3] * x[..., 3:] / 255)(np.asarray(im.convert('RGBA'), np.float32)); a, b = f(Image.open(os.path.join(d, 'f_%04d.png' % (v['first'] + cells // 2 + 1)))), f(under[v['first']]()); off = abs(float((a - b)[b.max(-1) > 40].mean())); assert off < 1.5, f'{k}: his looks are {off:.1f} levels off the picture they lie on'

        def crop(x):
            p = os.path.join(o, x[:-4] + '.webp'); im = Image.open(os.path.join(d, x)); n = int(x[2:6]) - 1; im = melt(im, under[n](), at[n], (w, h), 12 if at[n][2] > 150 else 5); im.convert('RGBA').save(p, quality=q + 4, alpha_quality=95, method=4); return os.path.getsize(p), im.size, int(x[2:6]) - 1
        with ThreadPoolExecutor(8) as e:
            r = list(e.map(crop, sorted(os.listdir(d))))
        size['look'] = round(sum(x[0] for x in r) / 1e6, 2)
        for k, v in look['places'].items():
            v.update(step=v.pop('frame'), move=rect(v['move']), eyes=rect(v['eyes'])); bad = [s for _, s, i in r if v['first'] <= i < v['first'] + look['gx'] * look['gy'] * look['lids'] and list(s) != (v['move'] if i < v['first'] + look['gx'] * look['gy'] else v['eyes'])[2:]]; assert not bad, (k, v, bad[:2])
        size['maps'] = flows(o, look['places'])
        # the wave and the slip (acts/hero_more.py): clips of the part that moves, from the last frame and back to it
        more = json.load(open(os.path.join(ROOT, 'build', '3d', 'character', 'P', 'anim', 'hero_more.json'))) if os.path.exists(os.path.join(ROOT, 'build', '3d', 'character', 'P', 'anim', 'hero_more.json')) else {}; look['clips'] = {}
        for name, b in more.items():
            d = os.path.join(src, name, 'him'); o = os.path.join(out, name); shutil.rmtree(o, ignore_errors=True)
            if os.path.isdir(d):
                os.makedirs(o); m = rect(b); fr = still(look['places']['end']['step']).crop((m[0], m[1], m[0] + m[2], m[1] + m[3])); fr.load(); under = {i: (lambda fr=fr: fr) for i in range(999)}; at = {i: m for i in range(999)}
                with ThreadPoolExecutor(8) as e:
                    r = list(e.map(crop, sorted(os.listdir(d))))
                size[name] = round(sum(x[0] for x in r) / 1e6, 2); look['clips'][name] = dict(count=len(r), fps=30, move=rect(b)); assert all(list(s) == look['clips'][name]['move'][2:] for _, s, _ in r), (name, r[0], rect(b))
    # how far left his hair reaches when the scroll starts (0..1): his name is sized to end just behind it
    fs = sorted(os.listdir(os.path.join(out, 'him'))); al = np.asarray(Image.open(os.path.join(out, 'him', fs[OPEN if len(fs) > OPEN else 0])))[..., 3]; hair = round(float(np.nonzero((al[: int(H * 0.36)] > 128).any(0))[0].min() / W), 4)
    n = len([x for x in os.listdir(os.path.join(out, 'him'))]); info = dict(count=n, opening=OPEN, width=W, bare=sorted(empty), look=look, hair=hair, cam=lens()); json.dump(info, open(os.path.join(out, 'hero.json'), 'w')); print('PACKED', n, 'frames', size, 'MB; nothing in front in', len(empty))


if __name__ == '__main__':
    main()
