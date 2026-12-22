"""Contact stage figure -> public/contact-stage/ (the motion test).

He stands on the Contact section's stage (src/sections/contact-stage.js):
one transparent render of the full figure, and over it crops where his head
and eyes turn toward a point on the page, and where he blinks. build_hero.py
renders them (clips.py: contact_cut frame 1 is the base; contact_head and
contact_blink are region renders on the same seed, --catcher 1):

    python -I scripts/encode_contact.py [--src _source-frames/blender]
           [--cut dir] [--out public/contact-stage] [--debug dir]

--cut: the folder of the base render (default <src>/contact_cut_hero). With
no head and blink renders beside it, only the base ships (he stands still).

1. The base. The stage floor renders as a shadow catcher, so the render's
   alpha holds his shadow over the whole floor. The shadow is kept as a pool
   round his feet (an ellipse, capped), and the rest of the floor drops out.
   Shadow pixels are the ones with no colour (the catcher writes black).
2. A mask per set: where any of its cells differ from what they sit on (the
   base for the head turns; the head turn with the same look for the
   blinks), grown, feathered, and faded out at the region's edge (a region
   render's denoiser sees only the region, so its edge pixels differ even
   where nothing moved), then cut to its bounding box.
3. Each cell cropped to its set's box, as it was rendered (straight RGBA
   WebP), and the set's mask once (lossless alpha). The page draws a cell
   through the mask: base x (1 - m) + cell x m, so outside the mask the base
   shows unchanged and no cell edge can show as a seam.
"""
import json
import os
import sys

import numpy as np
from PIL import Image, ImageFilter


def arg(k, d):
    return sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d


SRC = arg('--src', '_source-frames/blender')
OUT = arg('--out', 'public/contact-stage')
DEBUG = arg('--debug', None)
URL = '/' + OUT.replace('\\', '/').split('public/', 1)[-1]

SHADOW = dict(cap=0.62, rx=0.22, ry=0.05)  # pool: radii as fractions of the frame width
THRESH = 0.035  # a cell differs where premultiplied RGBA moves more than this
GROW, FEATHER, EDGE = 5, 3, 14  # px: grow the difference, blur it, fade at the region edge
QUALITY = int(arg('--quality', 86))


def load(path):
    return np.asarray(Image.open(path).convert('RGBA')).astype(np.float32) / 255.0


def premul(a):
    return np.concatenate([a[..., :3] * a[..., 3:], a[..., 3:]], -1)


def save_rgba(a, path, **kw):
    Image.fromarray(np.clip(a * 255 + 0.5, 0, 255).astype(np.uint8), 'RGBA').save(path, 'WEBP', **kw)


def clean_base(a):
    """Keep his figure whole; keep the catcher's shadow only as a pool round
    his feet."""
    h, w = a.shape[:2]
    A = a[..., 3]
    colour = a[..., :3].max(-1)
    # Below the floor's horizon, colourless alpha is shadow. Higher up it is
    # either a black hair tip (beside coloured hair: kept) or a stray speck
    # of the catcher (dropped).
    rows = np.arange(h)[:, None]
    dark = (colour < 0.006) & (A > 0)
    core = Image.fromarray(((colour >= 0.006) & (A > 0.02)).astype(np.uint8) * 255, 'L')
    near = np.asarray(core.filter(ImageFilter.MaxFilter(13))) > 0
    a = a.copy()
    a[..., 3] = np.where(dark & (rows <= 0.45 * h) & ~near, 0.0, A)
    A = a[..., 3]
    shadow = dark & (rows > 0.45 * h)
    # His feet: the lowest rows of coloured (figure) pixels.
    fig = (A > 0.5) & ~shadow
    ys, xs = np.nonzero(fig)
    sole = ys.max()
    feet = xs[ys > sole - 0.04 * h]
    cx, cy = (feet.min() + feet.max()) / 2.0, sole - 0.012 * h
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    d = ((xx - cx) / (SHADOW['rx'] * w)) ** 2 + ((yy - cy) / (SHADOW['ry'] * w)) ** 2
    pool = np.clip(1.0 - d, 0.0, 1.0) ** 1.5
    out = a.copy()
    out[..., 3] = np.where(shadow, np.minimum(A, SHADOW['cap']) * pool, A)
    out[..., :3] = np.where(shadow[..., None], 0.0, a[..., :3])
    return out, dict(feet=[float(cx), float(sole)])


def grow_feather(mask, shape_edge):
    im = Image.fromarray((mask * 255).astype(np.uint8), 'L')
    im = im.filter(ImageFilter.MaxFilter(2 * GROW + 1)).filter(ImageFilter.GaussianBlur(FEATHER))
    m = np.asarray(im).astype(np.float32) / 255.0
    h, w = m.shape
    yy, xx = np.mgrid[0:h, 0:w]
    # Fade at the region's edges, except where the region meets the frame's
    # own edge (nothing outside it to differ from).
    top, left, bottom, right = shape_edge
    dist = np.full((h, w), 1e9, np.float32)
    if not top:
        dist = np.minimum(dist, yy)
    if not left:
        dist = np.minimum(dist, xx)
    if not bottom:
        dist = np.minimum(dist, h - 1 - yy)
    if not right:
        dist = np.minimum(dist, w - 1 - xx)
    return m * np.clip((dist - 2) / EDGE, 0.0, 1.0)


def region_px(region, w):
    return [round(v * w / 2560.0) for v in region]


def bbox(m, pad=2, snap=2):
    ys, xs = np.nonzero(m > 0.003)
    x0, y0, x1, y1 = xs.min() - pad, ys.min() - pad, xs.max() + 1 + pad, ys.max() + 1 + pad
    h, w = m.shape
    return [max(0, int(x0 // snap * snap)), max(0, int(y0 // snap * snap)), min(w, int(-(-x1 // snap) * snap)), min(h, int(-(-y1 // snap) * snap))]


def main():
    cut = arg('--cut', os.path.join(SRC, 'contact_cut_hero'))
    head_dir = os.path.join(SRC, 'contact_head_hero')
    blink_dir = os.path.join(SRC, 'contact_blink_hero')
    raw = load(os.path.join(cut, 'f_0001.png'))
    H, W = raw.shape[:2]
    base, info = clean_base(raw)

    if not os.path.exists(os.path.join(head_dir, 'cells.json')):
        return write(base, info, W, H)
    hmeta = json.load(open(os.path.join(head_dir, 'cells.json')))
    hx, hy, hw, hh = region_px(hmeta['region'], W)
    hcells = hmeta['cells']

    def edges(x, y, w, h):
        return (y <= 0, x <= 0, y + h >= H, x + w >= W)

    # Head turns, against the base.
    heads = [load(os.path.join(head_dir, f'f_{i + 1:04d}.png')) for i in range(len(hcells))]
    under = premul(base[hy:hy + hh, hx:hx + hw])
    diff = np.zeros((hh, hw), np.float32)
    for c in heads:
        diff = np.maximum(diff, np.abs(premul(c) - under).max(-1))
    m_head = grow_feather((diff > THRESH).astype(np.float32), edges(hx, hy, hw, hh))
    sets = dict(head=(m_head, hx, hy, hcells, heads))
    # Blinks, against the head turn with the same look (only once every
    # one is rendered: cells.json is written before the first).
    meta = os.path.join(blink_dir, 'cells.json')
    bmeta = json.load(open(meta)) if os.path.exists(meta) else None
    if not bmeta or not all(os.path.exists(os.path.join(blink_dir, f'f_{i + 1:04d}.png')) for i in range(len(bmeta['cells']))):
        return write(base, info, W, H, sets, hmeta)
    bx, by, bw, bh = region_px(bmeta['region'], W)
    bcells = bmeta['cells']
    look_of = {(c['hx'], c['hy']): i for i, c in enumerate(hcells)}
    blinks = [load(os.path.join(blink_dir, f'f_{i + 1:04d}.png')) for i in range(len(bcells))]
    diff = np.zeros((bh, bw), np.float32)
    for c, b in zip(bcells, blinks):
        h = heads[look_of[(c['hx'], c['hy'])]]
        under = premul(h[by - hy:by - hy + bh, bx - hx:bx - hx + bw])
        diff = np.maximum(diff, np.abs(premul(b) - under).max(-1))
    m_blink = grow_feather((diff > THRESH).astype(np.float32), edges(bx, by, bw, bh))
    sets['blink'] = (m_blink, bx, by, bcells, blinks)
    write(base, info, W, H, sets, hmeta)


def write(base, info, W, H, sets=None, hmeta=None):
    # The base crop: his figure and its pool, with a margin, in whole pixels.
    # It holds every cell as well: at the far turns his hair reaches past
    # where it is on the base.
    a = base[..., 3].copy()
    for m, ox, oy, *_ in (sets or {}).values():
        a[oy:oy + m.shape[0], ox:ox + m.shape[1]] = np.maximum(a[oy:oy + m.shape[0], ox:ox + m.shape[1]], m)
    x0, y0, x1, y1 = bbox(a, pad=8, snap=8)
    fx0, fy0, fx1, fy1 = bbox(base[..., 3] > 0.5, pad=0, snap=1)
    os.makedirs(os.path.join(OUT, 'head'), exist_ok=True)
    os.makedirs(os.path.join(OUT, 'blink'), exist_ok=True)
    save_rgba(base[y0:y1, x0:x1], os.path.join(OUT, 'base.webp'), quality=90, method=6)

    def write_set(name, m, ox, oy, cells, imgs):
        r = bbox(m)
        mx0, my0, mx1, my1 = r
        mask = np.zeros((my1 - my0, mx1 - mx0, 4), np.float32)
        mask[..., 3] = m[my0:my1, mx0:mx1]
        save_rgba(mask, os.path.join(OUT, name, 'mask.webp'), lossless=True)
        out = []
        for i, (c, im) in enumerate(zip(cells, imgs)):
            fn = f'{i:03d}.webp'
            save_rgba(im[my0:my1, mx0:mx1], os.path.join(OUT, name, fn), quality=QUALITY, method=6)
            cell = dict(lx=c['hx'], ly=c['hy'], src=f'{URL}/{name}/{fn}')
            if 'phase' in c:
                cell['phase'] = c['phase']
            out.append(cell)
        # The set's box in the base crop's pixels.
        return dict(rect=[ox + mx0 - x0, oy + my0 - y0, mx1 - mx0, my1 - my0], mask=f'{URL}/{name}/mask.webp', cells=out), m

    head = blink = None
    m_head = m_blink = None
    if sets:
        head, m_head = write_set('head', *sets['head'])
        hcells = sets['head'][3]
    if sets and 'blink' in sets:
        blink, m_blink = write_set('blink', *sets['blink'])
    # Between his eyes (measured on the render; before the head cells exist,
    # where it is on the base pose).
    eu, ev = hmeta['anchors']['eyes'] if hmeta else (0.543, 0.244)
    manifest = dict(
        base=dict(src=f'{URL}/base.webp', size=[x1 - x0, y1 - y0]),
        render=dict(size=[W, H], crop=[x0, y0, x1 - x0, y1 - y0]),
        eyes=[round((eu * W - x0) / (x1 - x0), 4), round((ev * H - y0) / (y1 - y0), 4)],
        feet=[round((info['feet'][0] - x0) / (x1 - x0), 4), round((info['feet'][1] - y0) / (y1 - y0), 4)],
        # His body on the base, hair to shoes (crop px): the page sizes and
        # places him by it, whatever margin the crop has.
        figure=[fx0 - x0, fy0 - y0, fx1 - fx0, fy1 - fy0],
    )
    if sets:
        manifest.update(
            lx=sorted({c['hx'] for c in hcells}),
            ly=sorted({c['hy'] for c in hcells}, reverse=True),
            head=head,
        )
    if blink:
        manifest.update(phases=sorted({c['phase'] for c in sets['blink'][3]}), blink=blink)
    with open(os.path.join(OUT, 'manifest.json'), 'w') as fh:
        json.dump(manifest, fh, separators=(',', ':'))
    total = sum(os.path.getsize(os.path.join(dp, f)) for dp, _, fs in os.walk(OUT) for f in fs)
    print(f'base {x1 - x0}x{y1 - y0}, eyes {manifest["eyes"]}, feet {manifest["feet"]}', end='')
    print(f', head box {head["rect"]}, {len(head["cells"])} cells' if head else ', base only', end='')
    print(f', blink box {blink["rect"]}, {len(blink["cells"])} cells' if blink else '', end='')
    print(f', {total / 1e6:.2f} MB')
    if DEBUG:
        os.makedirs(DEBUG, exist_ok=True)
        for n, m in (('head', m_head), ('blink', m_blink)):
            if m is not None:
                Image.fromarray((m * 255).astype(np.uint8)).save(os.path.join(DEBUG, f'mask_{n}.png'))
        bg = Image.new('RGBA', (x1 - x0, y1 - y0), (34, 28, 56, 255))
        bg.alpha_composite(Image.open(os.path.join(OUT, 'base.webp')))
        bg.convert('RGB').save(os.path.join(DEBUG, 'base_on_stage.jpg'), quality=90)


if __name__ == '__main__':
    main()
