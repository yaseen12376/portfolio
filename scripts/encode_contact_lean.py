"""The Contact lean and résumé act for the page (src/sections/contact-lean.js).

Reads two renders of the anim stage, same camera, transparent film
(build_hero.py --clip contact_act,contact_idle_wide --catcher 1):
  <dir>/contact_idle_wide_hero[_clay]/f_####.png + props.json    the idle loop
  <dir>/contact_act_hero[_clay]/f_####.png + props.json          the act (lit, else clay)
and writes public/contact-lean/:
  idle/f_####.webp, act/f_####.webp    both cropped to one box (their union);
                                       a lit render's catcher shadows cleaned
                                       first (load)
  paper.webp                           the résumé on the floor, cut from the
                                       act's first frame (the page draws it in
                                       the idle, where the render has none)
  manifest.json                        fps, the render size and the crop; the
      card proxy's front-left edge (x, top, bottom; render px), which the page
      lays on the real card's left edge; the idle's anchor frame (the act's
      first and last frames, anim/splice_act_idle.py) and the idle frames
      close enough to it to cut into the act from (`entry`); the act's
      `handoff` (its first frame with no sheet: the page's flying sheet takes
      over) and the sheet's corners on the frame before it (`quad`); with
      anim/contact_paper.npz, also the sheet's pose there (`sheet`: its
      centre on screen, its long side's length face-on and its turn in the
      camera, as a CSS rotation), so the page's sheet starts as the render's
      left it, edge-on and all, and turns to you as it flies.

usage: python scripts/encode_contact_lean.py <render dir> [--idle <render dir>] [--q 82]
       (--idle: where the idle render is, when it isn't beside the act)
"""
import glob, json, os, sys
import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ANIM = os.path.join(ROOT, 'scripts', 'blender', 'hero', 'anim')
OUT = os.path.join(ROOT, 'public', 'contact-lean')
ENTRY_PX = 8.0       # an idle frame this close to the anchor (joints, render px) can cut into the act
PX_PER_UNIT = 200.0  # the act frame's scale, near enough (he is ~4.4 units, ~880 px)
CATCHER_MIN = 6      # shadow alpha (of 255) below this is dropped (load)
ALPHA_Q = 70         # WebP alpha quality: the cleaned shadows are smooth enough for lossy alpha


def frames(d):
    return sorted(glob.glob(os.path.join(d, 'f_*.png')))


def load(p):
    """A frame, its shadow catcher's alpha cleaned (no change to clay, which
    has none). The lit render's catcher lays his soft shadows on the floor
    and the card as black at part alpha, out to the frame's edges, with a
    veil of sampling noise across the floor (alpha 1-5) that a dark page
    can't show. Left raw, that noise is most of a frame's bytes (~90 KB, not
    ~30) and puts the crop at the whole frame, and the shadow would stop at
    the frame's edge on the page. So in the shadow (black, part alpha) the
    alpha is smoothed (sigma 2 px, its own pixels only), faded out over the
    frame's last 48 px, and the faintest dropped. His own pixels, the hair's
    soft edges included, are left as rendered."""
    from scipy.ndimage import gaussian_filter
    a = np.asarray(Image.open(p).convert('RGBA'), float)
    rgb, al = a[..., :3], a[..., 3] / 255
    shadow = (al < 0.9) & (rgb.max(-1) < 10)
    if not shadow.any():
        return Image.fromarray(a.astype(np.uint8), 'RGBA')
    w = shadow.astype(float)
    num, den = gaussian_filter(al * w, 2.0), gaussian_filter(w, 2.0)
    al2 = np.where(shadow, num / np.maximum(den, 1e-3), al)
    H, W = al.shape
    yy, xx = np.mgrid[0:H, 0:W]
    ramp = np.clip(np.minimum.reduce([xx, W - 1 - xx, yy, H - 1 - yy]) / 48.0, 0, 1)
    al2 = np.where(shadow, al2 * ramp * ramp * (3 - 2 * ramp), al2)
    al2 = np.where(shadow & (al2 * 255 < CATCHER_MIN), 0, al2)
    a[..., 3] = np.clip(al2 * 255 + 0.5, 0, 255)
    a[..., :3] = np.where(shadow[..., None], 0, rgb)
    return Image.fromarray(a.astype(np.uint8), 'RGBA')


def clip_dir(base, name):
    # the lit render (<clip>_hero) over the clay stand-in (<clip>_hero_clay)
    for d in (name + '_hero', name + '_hero_clay'):
        if os.path.isdir(os.path.join(base, d)):
            return os.path.join(base, d)
    sys.exit(f'no {name} render in {base}')


def entry_frames(anchor):
    sys.path.insert(0, ANIM)
    from rigfk import pose, joints_posed
    idle = json.load(open(os.path.join(ANIM, 'contact_idle.json'), encoding='utf-8'))['frames']

    def J(fr):
        j = joints_posed(pose({b: tuple(v) for b, v in fr['rot'].items()}, {b: tuple(v) for b, v in fr['loc'].items()}))
        return np.array([j[k] for k in sorted(j)])

    JI = np.array([J(f) for f in idle])
    d = np.linalg.norm(JI - JI[anchor], axis=2).max(1) * PX_PER_UNIT
    return [int(i) for i in np.where(d < ENTRY_PX)[0]]


def sheet_pose(t, W, H):
    """The simulated sheet at act frame index t, as the page needs it: its
    centre (render px), its long side's length face-on (render px), and the
    rotation (3x3, rows, CSS axes: x right, y down, z to you) that takes the
    page's flat sheet (its height on the sheet's long side) to it. The
    sheet's two faces and ends look alike that small, so of the four ways to
    lay the page's sheet on it, the one nearest no turn."""
    p = os.path.join(ANIM, 'contact_paper.npz')
    if not os.path.exists(p):
        return None
    sys.path.insert(0, ANIM)
    import act_rig as A
    sys.path.insert(0, os.path.dirname(ANIM))
    from clips import ACT_FRAME
    z = np.load(p)
    nx, ny = int(z['nx']), int(z['ny'])
    unit = lambda v: v / np.linalg.norm(v)
    fw = unit(A.CAM_T - A.CAM)
    cr = unit(np.cross(fw, A.UP))
    cu = np.cross(cr, fw)
    lens, shift = ACT_FRAME['lens'], ACT_FRAME['shift']
    fpx = lens / 36.0 * max(W, H)

    def at(k):
        V = z['verts'][k]
        mid = (V[:len(V) // 2] + V[len(V) // 2:]) / 2
        g = mid.reshape(ny, nx, 3)
        c = mid.mean(0)
        L = float(np.linalg.norm(g[ny // 2, -1] - g[ny // 2, 0]))
        xy = A.project(c, w=W, h=H, lens=lens, shift=(-shift[0], -shift[1]))[0]
        return g, xy, fpx * L / float((c - A.CAM) @ fw)

    g, xy1, long1 = at(t)
    _, xy0, long0 = at(t - 1)
    # the page's sheet shows up a frame on (the first frame without the
    # render's): where this one would be by then, at its speed
    cx, cy = 2 * xy1 - xy0
    long_ = max(2 * long1 - long0, 0.5 * long1)
    aL = unit((g[:, -1] - g[:, 0]).mean(0))
    aS = (g[-1] - g[0]).mean(0)
    aS = unit(aS - (aS @ aL) * aL)
    css = lambda v: np.array([v @ cr, -(v @ cu), -(v @ fw)])
    best = None
    for sx in (1, -1):
        for sy in (1, -1):
            R = np.stack([css(sx * aS), css(sy * aL)], 1)
            R = np.concatenate([R, np.cross(R[:, 0], R[:, 1])[:, None]], 1)
            if best is None or np.trace(R) > np.trace(best):
                best = R
    ang = np.degrees(np.arccos(np.clip((np.trace(best) - 1) / 2, -1, 1)))
    print(f'sheet at the hand-off: centre ({cx:.0f}, {cy:.0f}), long side {long_:.0f} px face-on, '
          f'turned {ang:.0f} deg from facing you, faces you {abs(best[2, 2]):.2f}')
    # and how it is moving (render px per frame), so the page's sheet carries on
    # at that speed instead of stopping in the air
    v = xy1 - xy0
    print(f'  moving {v.round(1)} px/frame ({np.linalg.norm(v) * 24:.0f} px/s), its long side growing {long1 - long0:+.1f} px/frame')
    return dict(c=[round(float(cx), 1), round(float(cy), 1)], long=round(float(long_), 1),
                v=[round(float(v[0]), 2), round(float(v[1]), 2)], grow=round(float(long1 - long0), 2),
                fpx=round(fpx, 1), R=[[round(float(a), 4) for a in r] for r in best])


def main(base, q=82, idle_base=None):
    di, da = clip_dir(idle_base or base, 'contact_idle_wide'), clip_dir(base, 'contact_act')
    fi, fa = frames(di), frames(da)
    W, H = Image.open(fi[0]).size
    # the union box of everything drawn
    box = [W, H, 0, 0]
    left = W
    for k, f in enumerate(fi + fa):
        a = np.asarray(load(f).getchannel('A'))
        ys, xs = np.nonzero(a > 4)
        if len(xs):
            box = [min(box[0], xs.min()), min(box[1], ys.min()), max(box[2], xs.max()), max(box[3], ys.max())]
            if k < len(fi):
                left = min(left, int(xs.min()))
    pad = 4
    x0, y0 = max(0, box[0] - pad), max(0, box[1] - pad)
    x1, y1 = min(W, box[2] + pad + 1), min(H, box[3] + pad + 1)
    crop = [int(x0), int(y0), int(x1 - x0), int(y1 - y0)]
    for sub, fs in (('idle', fi), ('act', fa)):
        od = os.path.join(OUT, sub)
        os.makedirs(od, exist_ok=True)
        for old in glob.glob(os.path.join(od, '*.webp')):
            os.remove(old)
        for k, f in enumerate(fs):
            load(f).crop((x0, y0, x1, y1)).save(os.path.join(od, f'f_{k:04d}.webp'), quality=q, method=4, alpha_quality=ALPHA_Q)
    # the card proxy and the sheet
    P = json.load(open(os.path.join(da, 'props.json'), encoding='utf-8'))
    cname = next(k for k in P if k != 'paper')
    c = P[cname][min(P[cname], key=int)]
    card = dict(x=round((c[0][0] + c[4][0]) / 2 * W, 2), top=round(c[4][1] * H, 2), bottom=round(c[0][1] * H, 2))
    pq = P.get('paper', {})
    quad0 = np.array(pq['1'])[:, :2] * [W, H]
    px0, py0 = np.floor(quad0.min(0) - 6).astype(int)
    px1, py1 = np.ceil(quad0.max(0) + 6).astype(int)
    load(fa[0]).crop((px0, py0, px1, py1)).save(os.path.join(OUT, 'paper.webp'), quality=90, method=4)
    # props.json frames are 1-based strings; corners 0 and 4 of the card
    # proxy are its front-left edge (bottom, top), the nearer vertical pair
    shown = sorted(int(k) for k in pq)                        # frames with the sheet
    gone = next((f for f in range(shown[0], len(fa) + 1) if str(f) not in pq), len(fa) + 1)
    handoff = gone - 1                                        # 0-based: the first frame without it
    quad = [[round(x * W, 1), round(y * H, 1)] for x, y, _ in pq[str(gone - 1)]]
    splice = json.load(open(os.path.join(ANIM, 'contact_act_splice.json'), encoding='utf-8'))
    anchor = int(splice['idle_anchor'])
    entry = entry_frames(anchor)
    M = dict(fps=24, render=[W, H], crop=crop, card=card,
             idle=dict(n=len(fi), anchor=anchor, entry=entry, left=left),
             act=dict(n=len(fa), handoff=handoff, quad=quad),
             paper=dict(box=[int(px0), int(py0), int(px1 - px0), int(py1 - py0)]))
    pose = sheet_pose(handoff - 1, W, H)
    if pose:
        M['act']['sheet'] = pose
    json.dump(M, open(os.path.join(OUT, 'manifest.json'), 'w'), indent=1)
    size = sum(os.path.getsize(p) for p in glob.glob(os.path.join(OUT, '**', '*.webp'), recursive=True))
    print(f'wrote {OUT}: {len(fi)} idle + {len(fa)} act frames, crop {crop}, {size / 1e6:.1f} MB; '
          f'entry {len(entry)}/{len(fi)}, handoff {handoff}, card {card}')


if __name__ == '__main__':
    q = int(sys.argv[sys.argv.index('--q') + 1]) if '--q' in sys.argv else 82
    idle = sys.argv[sys.argv.index('--idle') + 1] if '--idle' in sys.argv else None
    main(sys.argv[1], q, idle)
