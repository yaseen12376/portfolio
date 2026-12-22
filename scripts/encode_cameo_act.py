"""An act for a section's cameo, beside its idle (encode_cameo.py, run first).

Reads the act's render (f_####.png + crop.json: its crop may be bigger than
the idle's) and its event frames (anim/<name>_act_events.json), and writes
public/<name>-cameo/act/f_####.webp and the manifest's `act`:
  n, size, box     as the idle's: the box in fractions of the canvas square
  events           {frame: name}, what the page does as each frame plays
  stills           the frames that tell it without movement (reduced motion)
Its alpha is kept whole (the idle's is cut to 16 steps): he reaches over a
bright store, where his shadow showed the steps as contour lines. It costs
about 20 kB a frame.

usage: python scripts/encode_cameo_act.py work <render dir> [--q 80] [--square 1024/1152]
"""
import glob, json, os, sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ANIM = os.path.join(ROOT, 'scripts', 'blender', 'hero', 'anim')
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
from encode_contact_lean import load  # noqa: E402  (the catcher's clean-up)

PAD = 6                                              # px round what he covers
STILLS = {'work': [40, 104, 130, 166, 228]}          # "watch this", over the line, dancing, "counted once", home


def events(E):
    out = {E['notice']: 'notice', 66: 'curtain', 190: 'curtain_off', E['look']: 'look', E['home']: 'home'}
    out.update({k: 'naive' for k in E['naive']})
    out.update({k: 'in' for k in E['real_in']})
    out.update({k: 'out' for k in E['real_out']})
    assert len(out) == 5 + len(E['naive']) + len(E['real_in']) + len(E['real_out']), 'two events on one frame'
    return {str(k): out[k] for k in sorted(out)}


def main():
    name, src = sys.argv[1:3]
    arg = lambda k, d=None: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
    q = int(arg('--q', 80))
    num, den = (float(x) for x in arg('--square', '1024/1152').split('/'))
    E = json.load(open(os.path.join(ANIM, f'{name}_act_events.json')))
    n = len(json.load(open(os.path.join(ANIM, f'{name}_act.json'), encoding='utf-8'))['frames'])
    C = json.load(open(os.path.join(src, 'crop.json')))
    (fw, fh), (rx, ry, rw, rh) = C['frame'], C['box']
    side = fw * num / den                            # the canvas square: the frame's bottom left
    path = lambda i: os.path.join(src, f'f_{i:04d}.png')
    miss = [i for i in range(1, n + 1) if not os.path.exists(path(i))]
    if miss:
        raise SystemExit(f'{len(miss)} of {n} frames missing, the first {miss[0]}')

    with ThreadPoolExecutor(4) as ex:
        ims = list(ex.map(lambda i: load(path(i)), range(1, n + 1)))
    b = np.array([im.getbbox() for im in ims])
    x0, y0 = (max(0, int(v) - PAD) for v in b[:, :2].min(0))
    x1, y1 = min(rw, int(b[:, 2].max()) + PAD), min(rh, int(b[:, 3].max()) + PAD)

    out = os.path.join(ROOT, 'public', f'{name}-cameo')
    d = os.path.join(out, 'act')
    os.makedirs(d, exist_ok=True)
    for f in glob.glob(os.path.join(d, 'f_*.webp')):
        os.remove(f)

    def write(t):
        p = os.path.join(d, f'f_{t:04d}.webp')
        ims[t].crop((x0, y0, x1, y1)).save(p, 'WEBP', quality=q, alpha_quality=100, method=6)
        return os.path.getsize(p)
    with ThreadPoolExecutor(4) as ex:
        size = sum(ex.map(write, range(n)))
    r = lambda v: round(v, 6)
    f = os.path.join(out, 'manifest.json')
    M = json.load(open(f))
    M['act'] = dict(n=n, size=[x1 - x0, y1 - y0],
                    box=[r((rx + x0) / side), r((ry + y0 - (fh - side)) / side), r((x1 - x0) / side), r((y1 - y0) / side)],
                    events=events(E), stills=STILLS.get(name, []))
    json.dump(M, open(f, 'w'))
    print(f'{d}: {n} frames of {x1 - x0}x{y1 - y0}, {size / 1e6:.1f} MB ({size / n / 1000:.0f} kB each)', M['act']['box'])


if __name__ == '__main__':
    main()
