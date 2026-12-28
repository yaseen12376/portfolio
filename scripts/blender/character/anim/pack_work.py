"""The act and the pieces of him over one of Work's models, for the page (src/sections/work-cameo.js): pictures of him alone on nothing, a second of them to a file.
(WORK=constructsafe, WORK=finmind: the other two. The site stands mirrored on its page: his pictures are turned over here.)

  python pack_work.py [--from <dir with counts/ watches/ you/ follows/>] [--q 82] [--scale 1] [--out <dir>]

Writes build/assets/character/work/ (or work-constructsafe/, work-finmind/): <clip>/p24_##.bin (src/character/clip-parts.js: 24 sizes, then the files), manifest.json (where his box lies on the store's
square, the frames other pieces may cut in on, and what the store does on which frame of the act)."""
import io
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from acts import work_set as G
if G.CLIP == 'store':
    from acts import work as W
elif G.CLIP == 'site':
    from acts import site as W
else:
    from acts import mind as W
from clay_work import BOX
from rig import *
import expressions as X

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', '..')); PART = 24
arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
NAME = 'work' if G.CLIP == 'store' else 'work-' + G.SITE
CLIPS = dict(floor='watches', you='you', door='follows', act=dict(store='counts', site='hats', mind='slip')[G.CLIP])      # what the page calls them: what they are here
EVENTS = lambda: dict(store=lambda: {W.GO + 0.50: 'curtain', W.STOP + 0.12: 'look', W.OUT + 0.22: 'curtain_off', W.ONE - 0.10: 'home'}, site=lambda: {W.SAW: 'seen', W.TAKE: 'take', W.GIVE: 'give', W.TAP + 0.10: 'check', W.BACK: 'home'}, mind=lambda: {W.GO: 'lean', W.DROP: 'drop', W.CAUGHT: 'caught', W.HOME: 'home'})[G.CLIP]()      # what the model does, and when
STILLS = lambda: dict(store=lambda: (W.YOU + 0.8, W.IN + 0.45, W.WAG + 0.66, W.STOP + 0.35, W.ONE + 0.5), site=lambda: (W.YOU + 0.6, W.TAKE + 0.04, W.GIVE - 0.1, W.TIP + 0.3), mind=lambda: (W.YOU + 0.6, W.SHOW + 0.6, W.DROP - 0.1, W.SEE + 0.5))[G.CLIP]()
NEAR, TURNED, LID = 3.2, 2.5, 0.12      # px a joint may be from the shared pose for another piece to cut in, degrees his head may be turned from it, and his lids


def main():
    src, q, k = arg('--from', os.path.join(ROOT, 'build', 'review', 'character', NAME, 'clay')), int(arg('--q', 82)), float(arg('--scale', 1)); out = arg('--out', os.path.join(ROOT, 'build', 'assets', 'character', NAME)); anim = os.path.join(ROOT, 'build', '3d', 'character', 'P', 'anim'); acts = {c: np.load(os.path.join(anim, f'{G.CLIP}_{n}.npz')) for c, n in CLIPS.items()}
    hub = acts['act']; J = [IX[n] for n in ('head', 'hand.L', 'hand.R', 'uparm.L', 'uparm.R')]; B = [X.CI['blinkL'], X.CI['blinkR']]; M = dict(fps=int(hub['fps']), bouts={}); total = 0
    unit_ = lambda v: v / np.linalg.norm(v, axis=-1, keepdims=True); turned = lambda a, b: np.degrees(np.arccos(np.clip((np.trace(a.T @ b) - 1) / 2, -1, 1)))

    def packed(f):
        im = Image.open(f).convert('RGBA'); im = im.transpose(Image.FLIP_LEFT_RIGHT) if G.MIRROR else im; im = im if k == 1 else im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS); b = io.BytesIO(); im.save(b, 'WEBP', quality=q, alpha_quality=90, method=5); return b.getvalue(), im.size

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
        size = sum(len(b) for b, _ in got); total += size; way = lambda e, i: unit_(e['gaze'][i] - e['head'][i]); near = [i for i in range(n) if np.linalg.norm(d['joints'][i, J] - hub['joints'][0, J], axis=1).max() * G.SIZE < NEAR and turned(d['R'][i, IX['head']], hub['R'][0, IX['head']]) < TURNED and np.abs(d['face'][i, B] - hub['face'][0, B]).max() < LID and np.degrees(np.arccos(np.clip(way(d, i) @ way(hub, 0), -1, 1))) < 4]
        print('%-6s %3d pictures, %.1f MB, %d to cut in on' % (c, n, size / 1e6, len(near))); side = got[0][1]; w_, h_ = G.BOX[2] - G.BOX[0], G.BOX[3] - G.BOX[1]; box = [round(x, 6) for x in ((BOX[0] - G.BOX[0]) / w_, (BOX[1] - G.BOX[1]) / h_, (BOX[2] - BOX[0]) / w_, (BOX[3] - BOX[1]) / h_)]; box[0] = round(1 - box[0] - box[2], 6) if G.MIRROR else box[0]
        if c != 'act':
            M['bouts'][c] = dict(n=n, entry=near); M['size'], M['box'] = list(side), box; continue
        f = lambda t: round(t * M['fps']); ev = {f(t_): w for t_, w in EVENTS().items()}
        for i, w in zip(d['events'].tolist(), d['what'].tolist()) if 'events' in d else ():      # (two things on one frame: the second a frame later)
            while i in ev:
                i += 1
            ev[i] = w
        M['act'] = dict(n=n, size=list(side), box=box, events={str(i): ev[i] for i in sorted(ev)}, stills=[f(x) for x in STILLS()])
        if G.CLIP == 'mind':      # where his slip is as he lets go of it, in the model's metres: from there it is the page's
            i0 = round(W.DROP * M['fps']) - 1; g_ = G.Set(float(d['floor'])); M['act']['drop'] = dict(at=((d['slip_at'][i0] - g_.o) @ G.TURN / G.K + G.MID).round(4).tolist(), axes=(G.TURN.T @ d['slip_M'][i0]).T.round(5).tolist())
    json.dump(M, open(os.path.join(out, 'manifest.json'), 'w'), separators=(',', ':')); print('PACKED %.1f MB' % (total / 1e6), M['size'], M['box'], M['act']['events'])


if __name__ == '__main__':
    main()
