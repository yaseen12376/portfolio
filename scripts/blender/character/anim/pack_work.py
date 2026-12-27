"""The Work store's act and pieces for the page (src/sections/work-cameo.js, ?him=new): pictures of him alone on nothing, a second of them to a file.

  python pack_work.py [--from <dir with counts/ watches/ you/ follows/>] [--q 82] [--scale 1] [--out <dir>]

Writes build/assets/character/work/: <clip>/p24_##.bin (src/character/clip-parts.js: 24 sizes, then the files), manifest.json (where his box lies on the store's
square, the frames other pieces may cut in on, and what the store does on which frame of the act)."""
import io
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from acts import work as W
from acts import work_set as G
from clay_work import BOX
from rig import *
import expressions as X

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', '..')); PART = 24
arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
CLIPS = dict(floor='watches', you='you', door='follows', act='counts')      # what the page calls them: what they are here
NEAR, LID = 5.0, 0.12      # px a joint may be from the shared pose for another piece to cut in, and his lids


def main():
    src, q, k = arg('--from', os.path.join(ROOT, 'build', 'review', 'character', 'work', 'clay')), int(arg('--q', 82)), float(arg('--scale', 1)); out = arg('--out', os.path.join(ROOT, 'build', 'assets', 'character', 'work')); anim = os.path.join(ROOT, 'build', '3d', 'character', 'P', 'anim'); acts = {c: np.load(os.path.join(anim, f'store_{n}.npz')) for c, n in CLIPS.items()}
    hub = acts['act']; J = [IX[n] for n in ('head', 'hand.L', 'hand.R', 'uparm.L', 'uparm.R')]; B = [X.CI['blinkL'], X.CI['blinkR']]; M = dict(fps=int(hub['fps']), bouts={}); total = 0
    unit_ = lambda v: v / np.linalg.norm(v, axis=-1, keepdims=True)

    def packed(f):
        im = Image.open(f).convert('RGBA'); im = im if k == 1 else im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS); b = io.BytesIO(); im.save(b, 'WEBP', quality=q, alpha_quality=90, method=5); return b.getvalue(), im.size

    for c, name in CLIPS.items():
        d = acts[c]; n = len(d['R']) - 1; files = [os.path.join(src, name, f'f_{i + 1:04d}.png') for i in range(n)]; miss = [f for f in files if not os.path.exists(f)]      # (the last is the first again)
        if miss:
            raise SystemExit(f'{len(miss)} of {n} pictures of {name} are missing, the first {miss[0]}')
        with ThreadPoolExecutor(8) as ex:
            got = list(ex.map(packed, files))
        os.makedirs(os.path.join(out, c), exist_ok=True)
        for old in os.listdir(os.path.join(out, c)):
            os.remove(os.path.join(out, c, old))
        for p in range(0, n, PART):
            g = [b for b, _ in got[p:p + PART]]; head = np.zeros(PART, '<u4'); head[:len(g)] = [len(b) for b in g]
            with open(os.path.join(out, c, f'p{PART}_{p // PART:02d}.bin'), 'wb') as f:
                f.write(head.tobytes()); [f.write(b) for b in g]
        if c == 'floor':      # (his first picture on its own as well: the page shows it before the first second is in)
            with open(os.path.join(out, c, 'f_0000.webp'), 'wb') as f:
                f.write(got[0][0])
        size = sum(len(b) for b, _ in got); total += size; way = lambda e, i: unit_(e['gaze'][i] - e['head'][i]); near = [i for i in range(n) if np.linalg.norm(d['joints'][i, J] - hub['joints'][0, J], axis=1).max() * G.SIZE < NEAR and np.abs(d['face'][i, B] - hub['face'][0, B]).max() < LID and np.degrees(np.arccos(np.clip(way(d, i) @ way(hub, 0), -1, 1))) < 4]
        print('%-6s %3d pictures, %.1f MB, %d to cut in on' % (c, n, size / 1e6, len(near))); side = got[0][1]; box = [(BOX[0] - G.BOX[0]) / G.BOX[2], (BOX[1] - G.BOX[1]) / G.BOX[2], (BOX[2] - BOX[0]) / G.BOX[2], (BOX[3] - BOX[1]) / G.BOX[2]]; box = [round(x, 6) for x in box]
        if c != 'act':
            M['bouts'][c] = dict(n=n, entry=near); M['size'], M['box'] = list(side), box; continue
        f = lambda t: round(t * M['fps']); ev = {f(W.GO + 0.50): 'curtain', f(W.STOP + 0.12): 'look', f(W.OUT + 0.22): 'curtain_off', f(W.ONE - 0.10): 'home'}
        for i, w in zip(d['events'].tolist(), d['what'].tolist()):      # (two things on one frame: the second a frame later)
            while i in ev:
                i += 1
            ev[i] = w
        M['act'] = dict(n=n, size=list(side), box=box, events={str(i): ev[i] for i in sorted(ev)}, stills=[f(x) for x in (W.YOU + 0.8, W.IN + 0.45, W.WAG + 0.66, W.STOP + 0.35, W.ONE + 0.5)])
    json.dump(M, open(os.path.join(out, 'manifest.json'), 'w'), separators=(',', ':')); print('PACKED %.1f MB' % (total / 1e6), M['size'], M['box'], M['act']['events'])


if __name__ == '__main__':
    main()
