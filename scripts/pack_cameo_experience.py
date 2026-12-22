"""The Experience frames for the page: public/experience-cameo/frames.bin (every
frame's WebP, one after another) and manifest.json (where each is in that file
and in his box, for a blink where his eyes open, and how the sets join), and still.webp, him at rest, for
phones and reduced motion.

His head, the arm with the mug and his feet are moved apart from one another
on the page (src/sections/experience-cameo.js), so each frame is cut to the
part it is for: every pixel is shared out among body, head, arm and feet by
weights that add up to 1 everywhere, and a part's frame is the picture times
that part's weight. Added up again they are the picture. The weights run over
from one part to the next where neither changes anything; that is measured
on the clay frames: here for themselves, by anim/exp_export.py for the lit ones
(anim/exp_windows.npz), each of which is traced only where its weight is.

usage: python scripts/pack_cameo_experience.py <atlas dir> --clay      (clay frames, exp_atlas.py)
       python scripts/pack_cameo_experience.py                         (the lit render)
       [--from <dir>] [--out <dir>] [--q 84]
Clay frames are marked so: the page then shows them only from the dev server."""
import sys, json, glob, os
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt, gaussian_filter
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from eye_lids import openings  # noqa: E402
arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
clay, quality = '--clay' in sys.argv, int(arg('--q', 84))
out = arg('--out', os.path.join(ROOT, 'public', 'experience-cameo'))
BOX = [-1.9, float(arg('--top', 4.60)), 3.9, 5.70]       # as exp_sprite.py has it
HEAD, WHOLE = ('look', 'warm', 'mind'), ('cheers', 'toast', 'sip', 'drink', 'done')
PARTS = ('head', 'arm', 'foot')
SEEN = 3                                                # levels: what counts as a change

if clay:
    src = sys.argv[1]; meta = json.load(open(src + '/meta.json'))
    names = sorted(os.path.basename(f)[:-4] for f in glob.glob(src + '/*_*.png'))
    px = np.asarray(Image.open(f'{src}/{names[0]}.png')).shape[1] / BOX[2]; px = float(round(px))

    def straight(n):
        return np.asarray(Image.open(f'{src}/{n}.png')).astype(np.float32)
else:
    S = json.load(open(os.path.join(ROOT, 'scripts', 'blender', 'hero', 'anim', 'exp_scene.json')))
    src = arg('--from', os.path.join(ROOT, '_source-frames', 'blender', 'experience_hero'))
    meta, BOX, px = S['meta'], list(S['box']), float(S['px'])
    F = {f['name']: dict(i=i + 1, box=f['box'], of=f.get('of')) for i, f in enumerate(S['frames'])}
    names = sorted([*F, *S['still']])
    short = [n for n, f in F.items() if not os.path.exists(f'{src}/f_{f["i"]:04d}.png')]
    if short:
        raise SystemExit(f'{len(short)} of {len(F)} frames not rendered yet ({short[0]} first)')
    FEATHER = 8                                         # px over which a blink's patch runs into the frame it is on

    def straight(n):
        """A lit frame, whole: what wasn't traced for it is him at rest (a blink: the frame it is a blink of)."""
        if n in S['still']:
            n = S['middle']
        f = F[n]; x, y, w, h = f['box']; W, H = S['frame']
        a = np.asarray(Image.open(f'{src}/f_{f["i"]:04d}.png').convert('RGBA')).astype(np.float32)
        assert a.shape[:2] == (h, w), (n, a.shape, f['box'])
        faint = a[..., 3] < 3; line = np.ones((h, w), bool); line[2:-2, 2:-2] = False
        a[faint | (line & (a[..., 3] < 16))] = 0        # (the denoiser leaves a faint dark line along what was traced)
        if f['of']:
            b = straight(f['of']).copy(); e = lambda k: np.minimum(1, (np.minimum(np.arange(k), np.arange(k)[::-1]) + 0.5) / FEATHER)
            m = np.outer(e(h), e(w))[..., None]; m = m * m * (3 - 2 * m)
            b[y:y + h, x:x + w] = b[y:y + h, x:x + w] * (1 - m) + a * m      # (well inside his face: both are solid there)
            return b
        b = np.zeros((H, W, 4), np.float32) if n == S['middle'] or part(n) == 'whole' else straight(S['middle']).copy()
        b[y:y + h, x:x + w] = a
        if n == S['middle'] or part(n) == 'whole':
            b[:2] = 0                                   # (the denoiser's edge)
        return b

middle = f"look_{meta['nodes']['mid']:02d}"
LEV0 = f"lev_{int(np.argmin(np.abs(np.array(meta['lev'])))):02d}"
part = lambda n: 'lids' if n.endswith('b') else 'head' if n.startswith(HEAD) else 'arm' if n.startswith('lev') else 'foot' if n.startswith('foot') else 'whole'


def pre(n):
    """A frame, its colours times its alpha (a clear pixel has none)."""
    a = straight(n); a[..., :3] *= a[..., 3:] / 255
    return a


def weights():
    """Who each pixel belongs to: body, head, arm, feet."""
    if not clay:
        z = np.load(os.path.join(ROOT, 'scripts', 'blender', 'hero', 'anim', 'exp_windows.npz'))
        w = {p: z[p].astype(np.float32) / 65535 for p in PARTS}; w['body'] = np.clip(1 - sum(w.values()), 0, 1)
        return w
    D = {}
    with ThreadPoolExecutor(4) as ex:
        for p in PARTS:
            ns = [n for n in names if part(n) == p]; d = np.zeros((H, W), np.float32)
            for q in ex.map(lambda n: np.abs(pre(n) - mid).max(2), ns):
                np.maximum(d, q, out=d)
            D[p] = d
    for i, a in enumerate(PARTS):
        for b in PARTS[i + 1:]:
            n = int(((D[a] > SEEN) & (D[b] > SEEN)).sum())
            print(f'{a} and {b}: {n} pixels change with both')
    # each part as far as it changes anything, running over in the middle of what's left between two
    far = {p: distance_transform_edt(D[p] <= SEEN) for p in PARTS}
    RUN = 14.0 * px / 132
    w = {}
    for p in PARTS:
        other = np.minimum.reduce([far[q] for q in PARTS if q != p])
        room = np.minimum(RUN, np.maximum(0.45 * (far[p] + other), 0.6))
        u = np.clip(1 - far[p] / room, 0, 1); w[p] = u * u * (3 - 2 * u)
    s = sum(w.values()); big = np.maximum(s, 1)
    w = {p: (v / big).astype(np.float32) for p, v in w.items()}
    w['body'] = np.clip(1 - sum(w.values()), 0, 1)
    return w


def cut(a, w):
    """Straight colours and alpha again, the picture's share in the alpha."""
    c = a.copy(); rgb = a[..., :3] * 255 / np.maximum(a[..., 3:], 1e-3)
    c[..., :3] = rgb; c[..., 3] = a[..., 3] * w
    return np.clip(c + 0.5, 0, 255).astype(np.uint8)


def store(n, c, box):
    x0, y0, x1, y1 = box; p = f'{out}/_{n}.webp'
    Image.fromarray(c).crop(box).save(p, quality=quality, alpha_quality=100, method=4, exact=False)
    data = open(p, 'rb').read(); os.remove(p)
    return n, dict(at=[x0, y0]), (x1 - x0) * (y1 - y0) * 4, data


def bounds(m, pad=0):
    y, x = np.nonzero(m.any(1))[0], np.nonzero(m.any(0))[0]
    return (max(0, int(x[0]) - pad), max(0, int(y[0]) - pad), min(W, int(x[-1]) + 1 + pad), min(H, int(y[-1]) + 1 + pad)) if len(x) else (0, 0, 1, 1)


def one(n):
    if n == 'body':
        c = cut(mid, w['body']); return store(n, c, bounds(c[..., 3] > 0))
    p, a = part(n), pre(n)
    if p == 'lids':                                     # well inside his face: simply over it
        b = pre(n[:-1]); box = bounds(np.abs(a - b).max(2) > SEEN, 3)
        r = store(n, cut(a, 1.0), box); r[1]['eyes'] = openings(b, a, px)
        return r
    c = cut(a, 1 - w['foot'] if p == 'whole' else w[p]); r = store(n, c, bounds(c[..., 3] > 0))
    if p == 'whole':
        r[1]['whole'] = 1
    return r


if __name__ == '__main__':
    os.makedirs(out, exist_ok=True)
    mid = pre(middle); H, W = mid.shape[:2]; w = weights()
    if '--weights' in sys.argv:                         # (a picture of who has what)
        Image.fromarray(np.clip(mid[..., 3:] * np.dstack([w['head'], w['arm'], w['foot']]), 0, 255).astype(np.uint8)).save(arg('--weights', ''))
    # put together again, is it the picture?
    back = sum(cut(pre(n), v).astype(np.float32)[..., 3:] * np.dstack([cut(pre(n), v)[..., :3] / 255.0, np.ones((H, W))]) for n, v in ((middle, w['body']), (middle, w['head']), (LEV0, w['arm']), (f"foot_{meta['foot']:02d}", w['foot'])))
    print(f'added up again: at most {np.abs(back - mid).max():.1f} levels off, {np.abs(back - mid).mean():.3f} on average')
    with ThreadPoolExecutor(4) as ex:
        Q = list(ex.map(one, ['body'] + names))
    k = 0
    with open(out + '/frames.bin', 'wb') as fh:
        for n, r, _, d in Q:
            r['file'] = [k, len(d)]; k += len(d); fh.write(d)
    a = straight(middle); Image.fromarray(np.clip(a + 0.5, 0, 255).astype(np.uint8)).save(out + '/still.webp', quality=88, alpha_quality=100, method=6)
    M = dict(px=px, box=[BOX[0], BOX[1], W / px, H / px], clay=clay, bytes=k, **meta, frames={n: r for n, r, _, _ in Q})
    json.dump(M, open(out + '/manifest.json', 'w'), separators=(',', ':'))
    size = lambda f: sum(q[2] for q in Q if f(q[0])) / 1e6
    print(f"{len(Q)} frames, {k / 1e6:.1f} MB; unpacked: arm {size(lambda n: part(n) == 'arm'):.1f}, feet {size(lambda n: part(n) == 'foot'):.1f}, heads {size(lambda n: part(n) == 'head'):.0f}, whole {size(lambda n: n != 'body' and part(n) == 'whole'):.0f} MB")
