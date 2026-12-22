"""His bouts for a section's cameo (src/character/clip-player.js `bouts`).

Reads one lit render of a clip made of moves end to end, cropped to him
(build_hero.py with the clip's `crop`: f_####.png + crop.json), and the
frames it was rendered from (scripts/blender/hero/anim/<name>_idle.json),
and writes public/<name>-cameo/:
  <bout>/f_####.webp   each move, all in one box (what he covers, the union)
  manifest.json        fps; `square`, `box`: where the box lies on the
      section's canvas, in fractions of the canvas square (the render's
      bottom left); bouts: n, and `entry`, the frames whose pose is close to
      the shared first one, where the page may cut to another move

usage: python scripts/encode_cameo.py work <render dir> [--q 80] [--square 1024/1152]
"""
import glob, json, os, sys
import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ANIM = os.path.join(ROOT, 'scripts', 'blender', 'hero', 'anim')
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
sys.path.insert(0, ANIM)
from encode_contact_lean import load, ALPHA_Q  # noqa: E402  (the catcher's clean-up)

ENTRY = 0.04         # world units his nose or a shoulder may be from the shared pose (~6 px of the render)
ENTRY_LID = 0.12     # and his lids
PAD = 6              # px round what he covers


def near_hub(frames, a, n):
    """Frames of a bout close enough to the shared pose to cut from."""
    from rigfk import pose, joints_posed, REST
    tup = lambda d: {b: tuple(v) for b, v in d.items()}

    def pts(f):
        P = pose(tup(f['rot']), tup(f['loc']))
        M = P['head'] @ np.linalg.inv(REST['head'])
        j = joints_posed(P)
        return np.array([M[:3, :3] @ np.array([0.0, -0.75, -0.2]) + M[:3, 3], j['shoulder.L'], j['shoulder.R']])
    hub = pts(frames[a])
    return [t for t in range(n) if np.linalg.norm(pts(frames[a + t]) - hub, axis=1).max() < ENTRY
            and abs(frames[a + t]['blink'] - frames[a]['blink']) < ENTRY_LID]


def main():
    name, src = sys.argv[1:3]
    arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
    q = int(arg('--q', 80))
    num, den = (float(x) for x in arg('--square', '1024/1152').split('/'))
    J = json.load(open(os.path.join(ANIM, f'{name}_idle.json'), encoding='utf-8'))
    C = json.load(open(os.path.join(src, 'crop.json')))
    (fw, fh), (rx, ry, rw, rh) = C['frame'], C['box']
    side = fw * num / den                                   # the canvas square: the frame's bottom left
    total = sum(n for _, n in J['bouts'].values())
    have = {int(os.path.basename(f)[2:6]): f for f in glob.glob(os.path.join(src, 'f_*.png'))}
    miss = [i for i in range(1, total + 1) if i not in have]
    if miss:
        raise SystemExit(f'{len(miss)} of {total} frames missing, the first {miss[0]}')

    ims, x0, y0, x1, y1 = {}, rw, rh, 0, 0
    for i in range(1, total + 1):
        ims[i] = load(have[i])
        b = ims[i].getbbox()
        x0, y0, x1, y1 = min(x0, b[0]), min(y0, b[1]), max(x1, b[2]), max(y1, b[3])
    x0, y0, x1, y1 = max(0, x0 - PAD), max(0, y0 - PAD), min(rw, x1 + PAD), min(rh, y1 + PAD)

    out = os.path.join(ROOT, 'public', f'{name}-cameo')
    size, bouts = 0, {}
    for b, (a, n) in J['bouts'].items():
        d = os.path.join(out, b)
        os.makedirs(d, exist_ok=True)
        for f in glob.glob(os.path.join(d, 'f_*.webp')):
            os.remove(f)
        for t in range(n):
            p = os.path.join(d, f'f_{t:04d}.webp')
            ims[a + t + 1].crop((x0, y0, x1, y1)).save(p, 'WEBP', quality=q, alpha_quality=ALPHA_Q, method=6)
            size += os.path.getsize(p)
        bouts[b] = dict(n=n, entry=near_hub(J['frames'], a, n))
        print(f'{b:8s} {n} frames, cuts out from {len(bouts[b]["entry"])} of them')
    r = lambda v: round(v, 6)
    M = dict(fps=J['fps'], size=[x1 - x0, y1 - y0],
             box=[r((rx + x0) / side), r((ry + y0 - (fh - side)) / side), r((x1 - x0) / side), r((y1 - y0) / side)], bouts=bouts)
    f = os.path.join(out, 'manifest.json')
    act = json.load(open(f)).get('act') if os.path.exists(f) else None    # encode_cameo_act.py's, kept
    json.dump({**M, 'act': act} if act else M, open(f, 'w'))
    print(f'{out}: {total} frames of {x1 - x0}x{y1 - y0}, {size / 1e6:.1f} MB ({size / total / 1000:.0f} kB each)', M['box'])


if __name__ == '__main__':
    main()
