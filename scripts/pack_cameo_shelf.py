"""The collection's frames for the page: public/shelf-cameo/<part>.bin (the frames' WebPs one after another:
`ways` is how he gets about, then one part for each jar, fetched as its row comes near) and manifest.json (for
each frame which part, where in it, where in his box it goes, for a blink where his eyes open; for each set how
far along the floor each frame is; for each jar what he does there and where it shows on the glass).
What the jars hide of him is scripts/build_shelf_glass.py's.

usage: python scripts/pack_cameo_shelf.py <atlas dir> --clay    (clay frames, shelf_atlas.py)
       python scripts/pack_cameo_shelf.py                       (the lit render, build_shelf.py's; all else is in anim/shelf_scene.json)
       [--from <dir>] [--out <dir>] [--q 82] [--jobs 4]
Clay frames are marked so: the page then shows them only from the dev server, never on the built site."""
import sys, json, os, math, pickle
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(ROOT, 'scripts', 'blender', 'hero', 'anim'))
from eye_lids import openings  # noqa: E402
arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
clay, quality, out = '--clay' in sys.argv, int(arg('--q', 82)), arg('--out', os.path.join(ROOT, 'public', 'shelf-cameo'))
if clay:
    BOX, px, src = [-2.8, 4.1, 5.6, 6.2], float(arg('--px', 67)), sys.argv[1]
else:
    SC = json.load(open(os.path.join(ROOT, 'scripts', 'blender', 'hero', 'anim', 'shelf_scene.json'))); LIT = {f['name']: dict(f, i=i + 1) for i, f in enumerate(SC['frames'])}
    BOX, px, src = SC['box'], float(SC['px']), arg('--from', os.path.join(ROOT, '_source-frames', 'blender', 'shelf_hero'))
FEATHER = 8                                             # px over which a lit blink's patch runs into the frame it is on
import shelf_rig as X  # noqa: E402
import build_shelf_glass as GL  # noqa: E402
D = X.FRAME / 2 / math.tan(math.radians(X.FOV / 2)) * X.K


def seen(p):
    """A point of his world on the screen: his units from the middle of a jar's picture, down."""
    x, y, z = p[0], p[1], p[2] - X.ZS - X.MID * X.K; a = math.radians(X.PITCH); k = D / (D + y * math.cos(a) - z * math.sin(a))
    return [round(float(x * k), 4), round(float(-(z * math.cos(a) + y * math.sin(a)) * k), 4)]


def shown(M, S):
    """For what shows on the glass: where his hand touches it in each frame of `do`, his breath, and the dome's outline."""
    for n, a in M['acts'].items():
        tip = a.pop('tip'); side = dict(zip(('L', 'R'), (-1, 1)))[a['side']]; a['free'] = not tip['in'][str(a['n'])]
        hand = 'R'
        if n in ('airdraw', 'indoor-tracking', 'kps-cleano'):
            a['tip'] = [seen(tip['in'][str(a['n'])][hand][:3])] + [seen(tip['do'][str(f)][hand][:3]) for f in range(1, a['do'] + 1)]
        if 'breath' in a['marks']:
            st = S[n + '.do'][a['marks']['breath']][0]; P = X.pose(st['rot'], st['loc']); a['mouth'] = seen(X.deform(P, 'head', [0.0, -1.02, -0.62])[0] + np.array([side * 0.10, 0, 0]))
    from scipy.spatial import ConvexHull
    q = np.vstack([GL.ring(GL.DOME, GL.BASE_H)] + [GL.ring(GL.DOME * math.cos(a), GL.BASE_H + GL.WALL + GL.DOME * math.sin(a)) for a in np.linspace(0, 1.5, 24)]) * X.K + [0, 0, X.ZS]
    q = np.array([seen(p) for p in q]); M['dome'] = q[ConvexHull(q).vertices].tolist(); M['floor'] = seen([0, 0, X.ZS])[1]; M['units'] = X.FRAME * X.K; M['glass'] = dict(steps=GL.STEPS, cols=GL.COLS, size=GL.SIZE)


def picture(name):
    """A frame, whole."""
    if clay:
        return np.asarray(Image.open(f'{src}/{name}.png').convert('RGBA'))
    f = LIT[name]; x, y, w, h = f['box']; a = np.asarray(Image.open(f'{src}/f_{f["i"]:04d}.png').convert('RGBA')).astype(np.float32); assert a.shape[:2] == (h, w), (name, a.shape, f['box'])
    rim = lambda k: np.pad(np.zeros((h - 2 * k, w - 2 * k), bool), k, constant_values=True); a[(a[..., 3] < 3) | (rim(8) & (a[..., 3] < 16)) | (rim(2) & (a[..., 3] < 64))] = 0      # (the denoiser leaves faint dark lines along what was traced)
    if 'of' in f:                                       # his eyes alone: well inside his face, both are solid there
        b = picture(f['of']).astype(np.float32); e = lambda k: np.minimum(1, (np.minimum(np.arange(k), np.arange(k)[::-1]) + 0.5) / FEATHER)
        m = np.outer(e(h), e(w))[..., None]; m = m * m * (3 - 2 * m); b[y:y + h, x:x + w] = b[y:y + h, x:x + w] * (1 - m) + a * m
    else:
        b = np.zeros((SC['frame'][1], SC['frame'][0], 4), np.float32); b[y:y + h, x:x + w] = a
    return np.clip(b + 0.5, 0, 255).astype(np.uint8)


def one(q):
    n, twin = q; name = n + ('b' if twin else ''); a = picture(name); below = None
    if twin:
        below = picture(n); m = (np.abs(a.astype(int) - below) > 3).any(2)
    else:
        m = a[..., 3] > 0
    y, x = np.nonzero(m.any(1))[0], np.nonzero(m.any(0))[0]; b = (int(x[0]), int(y[0]), int(x[-1]) + 1, int(y[-1]) + 1) if len(x) else (0, 0, 1, 1)
    p = f'{out}/_{name}.webp'; Image.fromarray(a).crop(b).save(p, quality=quality, alpha_quality=100, method=4, exact=False); data = open(p, 'rb').read(); os.remove(p)
    r = dict(at=[round(b[0] / px + BOX[0], 4), round(b[1] / px - BOX[1], 4)])
    if twin:
        r['on'] = n; r['eyes'] = openings(below.astype(np.float32), a.astype(np.float32), px)
    return name, r, (b[2] - b[0]) * (b[3] - b[1]) * 4, data


if __name__ == '__main__':
    os.makedirs(out, exist_ok=True)
    if clay:
        S = pickle.load(open(src + '/states.pkl', 'rb')); M = json.load(open(src + '/meta.json'))
    else:
        short = [n for n, f in LIT.items() if not os.path.exists(f'{src}/f_{f["i"]:04d}.png')]
        if short:
            raise SystemExit(f'{len(short)} of {len(LIT)} frames not rendered yet ({short[0]} first)')
        S, M = {}, SC['meta']
        for n, f in LIT.items():
            if 'of' not in f:
                k, i = n.rsplit('_', 1); S.setdefault(k, {})[int(i)] = (f, 0, 0, int(n + 'b' in LIT))
    shown(M, S)
    parts = {}
    for n, s in S.items():
        for f, (_, _, _, t) in s.items():
            parts.setdefault(n.split('.')[0] if '.' in n else 'ways', []).extend((f'{n}_{f:02d}', b) for b in range(1 + t))
    F, B, un = {}, {}, 0
    for part, names in parts.items():
        with ThreadPoolExecutor(int(arg('--jobs', 4))) as ex:
            Q = list(ex.map(one, names))
        k = 0
        with open(f'{out}/{part}.bin', 'wb') as fh:
            for n, r, u, d in Q:
                r['file'] = [k, len(d)]; r['in'] = part; k += len(d); un += u; fh.write(d); F[n] = r
        B[part] = k
    json.dump(dict(px=px, box=BOX, clay=clay, bins=B, **M, frames=F), open(out + '/manifest.json', 'w'), separators=(',', ':'))
    print(f'{len(F)} frames, {sum(B.values()) / 1e6:.1f} MB (ways {B["ways"] / 1e6:.1f}, the jars {min(v for q, v in B.items() if q != "ways") / 1e6:.1f}..{max(v for q, v in B.items() if q != "ways") / 1e6:.1f}); unpacked {un / 1e6:.0f} MB')
