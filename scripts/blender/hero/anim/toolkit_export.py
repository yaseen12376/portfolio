"""Everything Blender needs for the Toolkit's lit frames, in one file it can read without scipy:
toolkit_scene.json: the fist's finger table, the handle's shape, and every frame with its pose, its anchor
for the page and the part of the picture to trace. A turn of his head is traced only round his head, a blink
only round his eyes (what differs in the clay frames, and room for his hair and for his head's shadow).

usage: python toolkit_export.py <atlas dir>      (toolkit_atlas.py's: states.pkl, meta.json, part_*.json and the clay frames)"""
import os, sys, json, glob, math, pickle
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import toolkit_rig as T  # noqa: E402
from toolkit_sprite import BOX, DIST  # noqa: E402

CLAY = BOX
BOX = (CLAY[0], 4.05, CLAY[2], CLAY[3] + 4.05 - CLAY[1])     # taller: walking and down low his hair (3.82) went out of the top of the clay frames
PX = 160                                                # a unit in the lit frames; the box is then whole pixels: 744 x 984
W, H = round(BOX[2] * PX), round(BOX[3] * PX)
assert abs(W - BOX[2] * PX) < 1e-6 and abs(H - BOX[3] * PX) < 1e-6
R = lambda q, n=5: [round(float(x), n) for x in q]


def lathe(n=96):
    """The handle: two metal ends and a ringed rubber grip, along +z from the middle of his fist: (points, quads, is it rubber)."""
    w = T.WAND; b, e, r = w.BUTT, w.NOSE, w.RAD
    metal = lambda z0, z1, big, c=0.008: [(big - c, z0), (big - 0.3 * c, z0 + 0.3 * c), (big, z0 + c), (big, z1 - c), (big - 0.3 * c, z1 - 0.3 * c), (big - c, z1)]
    g0, g1 = -b + 0.055, e - 0.125
    grip = []
    for k in range(int(round((g1 - g0) / 0.030))):      # shallow rings, so that light catches along it
        z = g0 + 0.030 * k
        grip += [(r - 0.0030, z + 0.001), (r, z + 0.006), (r, z + 0.024), (r - 0.0030, z + 0.029)]
    prof = [(0.0, -b - 0.03), (0.046, -b - 0.03), (0.052, -b - 0.026)] + metal(-b - 0.018, -b + 0.05, 0.066) + grip + metal(e - 0.12, e - 0.02, 0.070) + [(0.060, e - 0.016), (0.058, e - 0.002), (0.050, e), (0.0, e)]
    t = np.linspace(0, 2 * math.pi, n, endpoint=False); p = np.array(prof)
    V = np.stack([p[:, 0, None] * np.cos(t), p[:, 0, None] * np.sin(t), np.repeat(p[:, 1:2], n, 1)], -1).reshape(-1, 3)
    i, j = np.meshgrid(np.arange(len(p) - 1), np.arange(n), indexing='ij'); k = (j + 1) % n
    Q = np.stack([i * n + j, i * n + k, (i + 1) * n + k, (i + 1) * n + j], -1).reshape(-1, 4)
    z = p[:, 1]; rub = [(g0 - 1e-6 <= min(a, c) and max(a, c) <= g1 + 0.03) for a, c in zip(z[:-1], z[1:])]
    return V, Q, np.repeat(rub, n)


def main():
    src = sys.argv[1]
    S, J = pickle.load(open(src + '/states.pkl', 'rb')); meta = json.load(open(src + '/meta.json'))
    hold, cpx = {}, None
    for f in glob.glob(src + '/part_*.json'):
        p = json.load(open(f)); cpx = p['px']; hold.update({n: q['hold'] for n, q in p['frames'].items()})
    read = lambda n: np.asarray(Image.open(f'{src}/{n}.png')).astype(int)
    middle = meta['joins']['down1'][0]; mid = read(middle)

    def box(m, l, t, r, b):
        """Where m is, in units of the box, with room round it; then whole pixels of the lit frame."""
        y, x = np.nonzero(m.any(1))[0], np.nonzero(m.any(0))[0]
        up = BOX[1] - CLAY[1]                           # (a frame cut off at the top there goes to the top here)
        x0, y0, x1, y1 = x[0] / cpx - l, (y[0] / cpx - t + up) if y[0] else 0.0, (x[-1] + 1) / cpx + r, (y[-1] + 1) / cpx + b + up
        x0, y0, x1, y1 = max(0, math.floor(x0 * PX)), max(0, math.floor(y0 * PX)), min(W, math.ceil(x1 * PX)), min(H, math.ceil(y1 * PX))
        return [x0, y0, x1 - x0, y1 - y0]

    def one(q):
        n, i, st, twin = q; nm = f'{n}_{i:02d}'; a = read(nm); out = []
        if n == 'look' and nm != middle:
            b = box((np.abs(a - mid) > 3).any(2), 0.22, 0.16, 0.22, 0.30)
        else:
            b = box(a[..., 3] > 0, 0.24, 0.16, 0.24, 0.06)
        fr = dict(name=nm, rot={k: R(v) for k, v in st['rot'].items()}, loc={k: R(v) for k, v in st['loc'].items()}, gaze_at=R(st['gaze_at']), face={k: round(float(v), 4) for k, v in st['face'].items()},
                  blink=st['blink'], box=b, hold=hold[nm])
        out.append(fr)
        if twin:
            out.append(dict(name=nm + 'b', of=nm, blink=1.0, box=box((np.abs(read(nm + 'b') - a) > 3).any(2), 0.10, 0.08, 0.10, 0.08)))
        return out
    with ThreadPoolExecutor(4) as ex:
        F = [f for o in ex.map(one, [(n, i, st, t) for n, s in S.items() for i, (st, t) in s.items()]) for f in o]
    # as they are rendered: whole poses first, so that a long run can be judged early; then heads; then blinks
    F.sort(key=lambda f: 2 if 'of' in f else 1 if f['name'].startswith('look') and f['name'] != middle else 0)
    V, Q, rub = lathe()
    v = T.WAND.in_rest((V, np.zeros_like(V), None, None))[0]
    json.dump(dict(px=PX, box=BOX, frame=[W, H], dist=DIST, line=float(T.ZS), middle=middle, meta=meta, hand=T.WAND.TABLE,
                   handle=dict(v=[R(x) for x in v], q=Q.tolist(), rubber=[int(x) for x in rub]), frames=F), open(os.path.join(HERE, 'toolkit_scene.json'), 'w'), separators=(',', ':'))
    for lab, sel in (('whole', lambda f: 'of' not in f and not f['name'].startswith('look')), ('head turns', lambda f: 'of' not in f and f['name'].startswith('look')), ('blinks', lambda f: 'of' in f)):
        a = [f['box'][2] * f['box'][3] for f in F if sel(f)]; print(f'{lab}: {len(a)} frames, {np.mean(a) / 1000:.0f} thousand pixels each')
    print('line', T.ZS, 'handle ends', np.round(v.min(0), 3), np.round(v.max(0), 3), os.path.getsize(os.path.join(HERE, 'toolkit_scene.json')) // 1024, 'kB')


if __name__ == '__main__':
    main()
