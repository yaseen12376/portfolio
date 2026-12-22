"""The Toolkit's frames for the page: public/toolkit-cameo/frames.bin (every
frame's WebP, one after another: one download, not 849) and manifest.json (for
each frame, where in that file it is, where in his box it goes, how he holds
the handle, for a blink where his eyes open, and how the sets join).
A frame that differs little from another is only a patch on it ("on"): the
turns of his head on `look`'s middle one, a blink on its own frame.

usage: python scripts/pack_cameo_toolkit.py                       (the lit render)
       python scripts/pack_cameo_toolkit.py <atlas dir> --clay    (clay frames, toolkit_atlas.py)
       [--from <dir>] [--eyes <dir>] [--out <dir>] [--q 82]
Clay frames are marked so: the page then shows them only from the dev server,
never on the built site."""
import sys, json, glob, os
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from eye_lids import openings  # noqa: E402
arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
clay, quality = '--clay' in sys.argv, int(arg('--q', 82))
out = arg('--out', os.path.join(ROOT, 'public', 'toolkit-cameo'))
FEATHER = 10                                            # px over which a patch runs into the frame it is on

if clay:
    src = sys.argv[1]
    meta = json.load(open(src + '/meta.json')); BOX = [-2.45, 3.55, 4.65, 5.65]; middle = meta['joins']['down1'][0]
    F, px = {}, None
    for f in sorted(glob.glob(src + '/part_*.json')):
        p = json.load(open(f)); px = p['px']; F.update({n: dict(hold=q['hold']) for n, q in p['frames'].items()})
    whole = lambda n: np.asarray(Image.open(f'{src}/{n}.png')).astype(np.float32)
else:
    S = json.load(open(os.path.join(ROOT, 'scripts', 'blender', 'hero', 'anim', 'toolkit_scene.json')))
    src = arg('--from', os.path.join(ROOT, '_source-frames', 'blender', 'toolkit_hero'))
    meta, BOX, middle, px, (W, H) = S['meta'], S['box'], S['middle'], S['px'], S['frame']
    F = {f['name']: dict(i=i + 1, box=f['box'], hold=f.get('hold')) for i, f in enumerate(S['frames'])}
    for n, f in F.items():
        f['hold'] = f['hold'] or F[n[:-1]]['hold']
    # His eyes, traced again without the lamps mirrored over his pupils: laid into the frames they belong to.
    sys.path.insert(0, os.path.join(ROOT, 'scripts', 'blender', 'hero', 'anim'))
    from toolkit_eyes import eyes
    again = arg('--eyes', src.rstrip('/\\').replace('toolkit_hero', 'toolkit_eyes_hero'))
    EYES = {n: (f'{again}/f_{i + 1:04d}.png', b) for i, (n, b) in enumerate(eyes(S))} if again != src and os.path.isdir(again) else {}
    gone = [n for n, e in EYES.items() if not os.path.exists(e[0])]
    if gone:
        raise SystemExit(f'{len(gone)} of {len(EYES)} pairs of eyes not rendered yet ({gone[0]} first)')

    def seen(n, a, x, y):
        """Frame n (its part of the picture begins at x, y) with its new eyes, soft at the edges."""
        if n not in EYES:
            return a
        file, (ex, ey, ew, eh) = EYES[n]
        e = np.asarray(Image.open(file).convert('RGBA')).astype(np.float32)
        assert e.shape[:2] == (eh, ew), (n, e.shape, (eh, ew))
        r = lambda k: np.minimum(1, (np.minimum(np.arange(k), np.arange(k)[::-1]) + 0.5) / FEATHER)
        m = np.outer(r(eh), r(ew)); m = m * m * (3 - 2 * m)
        x0, y0 = max(ex, x), max(ey, y); x1, y1 = min(ex + ew, x + a.shape[1]), min(ey + eh, y + a.shape[0])
        A, E = a[y0 - y:y1 - y, x0 - x:x1 - x], e[y0 - ey:y1 - ey, x0 - ex:x1 - ex]; m = m[y0 - ey:y1 - ey, x0 - ex:x1 - ex, None]
        al = A[..., 3:] * (1 - m) + E[..., 3:] * m
        c = (A[..., :3] * A[..., 3:] * (1 - m) + E[..., :3] * E[..., 3:] * m) / np.maximum(al, 1e-3)
        a = a.copy(); a[y0 - y:y1 - y, x0 - x:x1 - x] = np.dstack([c, al])
        return a

    short = [n for n, f in F.items() if not os.path.exists(f'{src}/f_{f["i"]:04d}.png')]
    if short:
        raise SystemExit(f'{len(short)} of {len(F)} frames not rendered yet ({short[0]} first)')

    def whole(n):
        """A frame in his whole box: its own part of the picture, run into the frame it was traced for at the edges."""
        f = F[n]; x, y, w, h = f['box']
        a = np.asarray(Image.open(f'{src}/f_{f["i"]:04d}.png').convert('RGBA')).astype(np.float32)
        assert a.shape[:2] == (h, w), (n, a.shape, f['box'])
        a = seen(n, a, x, y)
        a[a[..., 3] < 3] = 0
        under = on(n)
        if not under:
            b = np.zeros((H, W, 4), np.float32); b[y:y + h, x:x + w] = a
            b[:2] = 0; b[y + h - 1:y + h] = 0           # (the denoiser's edge)
            return b
        b = (mid if under == middle else whole(under)).copy()
        m = np.ones((h, w), np.float32); r = (np.arange(FEATHER) + 0.5) / FEATHER; r = r * r * (3 - 2 * r)
        if y > 0: m[:FEATHER] *= r[:, None]
        if y + h < H: m[-FEATHER:] *= r[::-1, None]
        if x > 0: m[:, :FEATHER] *= r
        if x + w < W: m[:, -FEATHER:] *= r[::-1]
        # mixed as light, not as straight colours (a clear pixel has none)
        pre = lambda q: np.dstack([q[..., :3] * q[..., 3:] / 255, q[..., 3]])
        c = pre(b[y:y + h, x:x + w]) * (1 - m[..., None]) + pre(a) * m[..., None]
        b[y:y + h, x:x + w] = np.dstack([c[..., :3] * 255 / np.maximum(c[..., 3:], 1e-3), c[..., 3]])
        return b


def on(n):
    return n[:-1] if n.endswith('b') else middle if n.startswith('look') and n != middle else None


def one(n):
    a = np.clip(whole(n) + 0.5, 0, 255).astype(np.uint8); under = on(n)
    if under:
        below = np.clip((whole(under) if n.endswith('b') else mid) + 0.5, 0, 255).astype(np.uint8)
        m = (np.abs(a.astype(int) - below) > 3).any(2) & ((a[..., 3] > 0) | (below[..., 3] > 0))
    else:
        m = a[..., 3] > 0
    y, x = np.nonzero(m.any(1))[0], np.nonzero(m.any(0))[0]
    b = (int(x[0]), int(y[0]), int(x[-1]) + 1, int(y[-1]) + 1) if len(x) else (0, 0, 1, 1)
    p = f'{out}/_{n}.webp'
    Image.fromarray(a).crop(b).save(p, quality=quality, alpha_quality=100, method=4, exact=False)
    data = open(p, 'rb').read(); os.remove(p)
    r = dict(at=[round(b[0] / px + BOX[0], 4), round(b[1] / px - BOX[1], 4)], hold=F[n]['hold'])
    if under:
        r['on'] = under
    if n.endswith('b'):
        r['eyes'] = openings(below, a, px)
    return n, r, (b[2] - b[0]) * (b[3] - b[1]) * 4, data


if __name__ == '__main__':
    os.makedirs(out, exist_ok=True)
    mid = whole(middle)
    with ThreadPoolExecutor(int(arg('--jobs', 4))) as ex:
        Q = list(ex.map(one, sorted(F)))
    for f in glob.glob(out + '/*.webp'):                # (as they were kept before)
        os.remove(f)
    k = 0
    with open(out + '/frames.bin', 'wb') as fh:
        for n, r, _, d in Q:
            r['file'] = [k, len(d)]; k += len(d); fh.write(d)
    M = dict(px=px, box=BOX, clay=clay, bytes=k, **meta, frames={n: r for n, r, _, _ in Q})
    json.dump(M, open(out + '/manifest.json', 'w'), separators=(',', ':'))
    print(f'{len(Q)} frames, {k / 1e6:.1f} MB; unpacked {sum(q[2] for q in Q) / 1e6:.0f} MB')
