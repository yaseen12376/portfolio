"""
Overlay the sculpt on the original hero clip, view by view.

    python scripts/blender/hero/match_ref.py <match-output-dir>

Reads what `build_hero.py --stage match` wrote (clay and skin-mask renders
plus the screen positions of the model's landmarks), fits a 2D similarity
transform from those landmarks to the ones picked in the original frame
(ref_views.json), warps the renders into the frame and writes, per view:

    outlines | sculpt (warped) | 50/50 blend | face diff

The first panel outlines the skin of both on the original (yellow: original,
cyan: sculpt). The diff compares the face regions (skin with eyes and mouth
filled in): green is in both, red only in the original (the sculpt should grow
there), blue only in the sculpt (it should shrink), grey is hidden by hair in
the original and doesn't count.

Runs outside Blender (numpy, scipy, Pillow). The reference frames are pulled out of
the source clip with ffmpeg on first use and cached next to the output.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))


def umeyama(src, dst):
    """Similarity transform (scale s, rotation R, translation t), dst ~ s R src + t."""
    src, dst = np.asarray(src, float), np.asarray(dst, float)
    ms, md = src.mean(0), dst.mean(0)
    sc, dc = src - ms, dst - md
    cov = dc.T @ sc / len(src)
    U, S, Vt = np.linalg.svd(cov)
    D = np.diag([1.0, np.sign(np.linalg.det(U) * np.linalg.det(Vt)) or 1.0])
    R = U @ D @ Vt
    s = np.trace(np.diag(S) @ D) / (sc ** 2).sum(1).mean()
    return s, R, md - s * R @ ms


def warp(img, s, R, t, crop, resample):
    """Warp a render into the reference crop: output pixel (u, v) is reference
    pixel (x0 + u, y0 + v), which the inverse transform maps back to the render."""
    x0, y0, x1, y1 = crop
    Mi = R.T / s
    ti = -Mi @ t
    coef = (Mi[0, 0], Mi[0, 1], Mi[0, 0] * x0 + Mi[0, 1] * y0 + ti[0],
            Mi[1, 0], Mi[1, 1], Mi[1, 0] * x0 + Mi[1, 1] * y0 + ti[1])
    return img.transform((x1 - x0, y1 - y0), Image.AFFINE, coef, resample=resample)


def ref_frame(cache, frame):
    path = os.path.join(cache, f'f{frame:03d}.png')
    if not os.path.exists(path):
        os.makedirs(cache, exist_ok=True)
        src = os.path.join(ROOT, json.load(open(os.path.join(HERE, 'ref_views.json')))['source'])
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', src, '-vf', f'select=eq(n\\,{frame})', '-frames:v', '1', path], check=True)
    return Image.open(path).convert('RGB')


def classify(rgb, clip_y=None):
    """Split an original frame into skin, background and "other" (hair, brows,
    beard, eyes, mouth, sweater).

    The key light is warm and the fill is blue, so lit skin is red-orange
    (B/R ~0.4) and shadowed skin is lilac (B/R up to ~1.7); the background is
    a dark blue-violet (B/R > 2, G < R) and the hair is near-black blue
    (G > R). Skin is told apart by its red channel and a B/R ceiling. The lit
    sweater has skin-like ratios, so everything below the collar line
    (clip_y, in crop pixels) is left out of the comparison.
    """
    a = np.asarray(rgb, np.float32)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    lum = 0.3 * r + 0.59 * g + 0.11 * b
    br = b / np.maximum(r, 1)
    # The backdrop is a smooth, mid-dark violet; hair in deep shadow has the
    # same hue but is near black, and lit hair has texture.
    mean = ndi.uniform_filter(lum, 7)
    sd = np.sqrt(np.maximum(ndi.uniform_filter(lum * lum, 7) - mean * mean, 0))
    bg = (br > 1.7) & (g < r) & (lum > 15) & (lum < 50) & (sd < 2.0)
    skin = (r >= 42) & (br < 1.85) & (lum >= 28)
    skin = ndi.binary_opening(skin, iterations=2)
    lab, n = ndi.label(skin)
    if n:
        sizes = ndi.sum(skin, lab, np.arange(1, n + 1))
        keep = np.concatenate([[False], sizes >= max(sizes.max() * 0.02, 400)])
        # Only pieces of the head: anything clear of the biggest piece's box
        # (a lit fold of the sweater, a glint on the backdrop) is dropped.
        boxes = ndi.find_objects(lab)
        big = boxes[int(np.argmax(sizes))]
        pad = 0.05 * max(skin.shape)
        for i, bx in enumerate(boxes):
            if keep[i + 1] and (bx[0].start > big[0].stop + pad or bx[0].stop < big[0].start - pad or
                                bx[1].start > big[1].stop + pad or bx[1].stop < big[1].start - pad):
                keep[i + 1] = False
        skin = keep[lab]
    face = ndi.binary_fill_holes(ndi.binary_closing(skin, iterations=3))
    valid = np.ones(skin.shape, bool)
    if clip_y is not None:
        valid[int(clip_y):] = False
    # Hair, brows and beard hide skin the sculpt has, so they don't count.
    other = ~bg & ~face
    return skin & valid, face & valid, valid & ~other, bg & valid


def edge_table(name, frame, s, R, t, crop, theirs, mine, bg, step=0.04):
    """Where the outline of the sculpt's face is out from the original's, in
    head units, band by band up the screen.

    Each crop pixel is mapped back into the match render and from there onto
    the camera's right/up axes through the target (H, V: close to world x, z
    in the front view). For every band of V the outermost face pixel of each,
    left and right, is compared. An original edge only counts where it meets
    the background; where hair, brows or beard bound it the real skin edge is
    hidden and the row shows '--'."""
    o, ex, ey = (np.array(frame[k], float) for k in ('origin', 'ex', 'ey'))
    A = np.stack([ex - o, ey - o], 1)
    Ai = np.linalg.inv(A)
    x0, y0, x1, y1 = crop
    yy, xx = np.mgrid[y0:y1, x0:x1]
    ref = np.stack([xx.ravel(), yy.ravel()], 1).astype(float)
    rend = (ref - t) @ R / s                      # inverse similarity, R orthonormal
    hv = (rend - o) @ Ai.T
    tgt = np.array(frame['tgt'], float)
    H = (hv[:, 0] + tgt @ np.array(frame['r'], float)).reshape(theirs.shape)
    V = (hv[:, 1] + tgt @ np.array(frame['u'], float)).reshape(theirs.shape)
    lines = [f'{name}: outline vs original, head units (+ = sculpt sticks out, - = sculpt short; -- = original edge under hair)',
             '     V   | left: orig  mine   diff | right: orig  mine   diff']
    vs = V[theirs | mine]
    if not vs.size:
        return '\n'.join(lines)
    for v in np.arange(np.floor(vs.max() / step) * step, vs.min(), -step):
        band = (V >= v - step / 2) & (V < v + step / 2)
        cells = []
        for side, pick in (('L', np.min), ('R', np.max)):
            th, mi = H[band & theirs], H[band & mine]
            if not th.size or not mi.size:
                cells.append('      .      .       .')
                continue
            e_th, e_mi = pick(th), pick(mi)
            # Is the original's edge against the background?
            out = (H < e_th) & (H > e_th - 0.04) if side == 'L' else (H > e_th) & (H < e_th + 0.04)
            seen = (band & out & bg).sum() > 0.5 * (band & out).sum() and (band & out).any()
            diff = (e_th - e_mi) if side == 'L' else (e_mi - e_th)
            cells.append(f'{e_th:+7.3f} {e_mi:+6.3f} ' + (f'{diff:+7.3f}' if seen else '     --'))
        lines.append(f'  {v:+6.2f} | ' + ' |  '.join(cells))
    return '\n'.join(lines)


def bg_full(rgb, clip_y=None):
    """The backdrop as one piece, so everything else is the head's silhouette
    (with the hair). Backdrop: smooth and blue-violet (B/R > 1.7; the hair,
    even in deep shadow, is ~1.0), with no brightness floor because the
    frame's corners are vignetted near black, and only the large pieces
    (stray specks on the hair or sweater are dropped). Below the collar line
    counts as backdrop."""
    a = np.asarray(rgb, np.float32)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    lum = 0.3 * r + 0.59 * g + 0.11 * b
    br = b / np.maximum(r, 1)
    mean = ndi.uniform_filter(lum, 7)
    sd = np.sqrt(np.maximum(ndi.uniform_filter(lum * lum, 7) - mean * mean, 0))
    bg = (br > 1.7) & (g < r) & (lum < 55) & (sd < 2.5)
    bg = ndi.binary_closing(bg, iterations=2)
    lab, n = ndi.label(bg)
    if n:
        sizes = ndi.sum(bg, lab, np.arange(1, n + 1))
        bg = np.concatenate([[False], sizes > 0.01 * bg.size])[lab]
    head = ndi.binary_fill_holes(ndi.binary_opening(~bg, iterations=3))
    if clip_y is not None:
        head[int(clip_y):] = False
    return ~head


def outline(mask, width=2):
    return mask & ~ndi.binary_erosion(mask, iterations=width)


def main(out, hair_mode=False):
    cfg = json.load(open(os.path.join(HERE, 'ref_views.json')))
    lms = json.load(open(os.path.join(out, 'match_landmarks.json')))
    cache = os.path.join(out, 'ref')
    rows = []
    W = 520
    for name, v in cfg['views'].items():
        if name not in lms:
            continue
        crop = tuple(v['crop'])
        ref = ref_frame(cache, v['frame']).crop(crop)
        keys = [k for k in v['landmarks'] if k in lms[name]]
        s, R, t = umeyama([lms[name][k] for k in keys], [v['landmarks'][k] for k in keys])
        clay = warp(Image.open(os.path.join(out, f'match_{name}_clay.png')).convert('RGB'), s, R, t, crop, Image.BICUBIC)
        mrgba = warp(Image.open(os.path.join(out, f'match_{name}_mask.png')).convert('RGBA'), s, R, t, crop, Image.BILINEAR)
        m = np.asarray(mrgba, float)
        mine_any = m[..., 3] > 127
        clip = v.get('clip_y')
        clip = None if clip is None else clip - crop[1]
        theirs_skin, theirs_face, care, bg = classify(ref, clip)
        mine_skin = mine_any & (m[..., 0] > 127)
        if clip is not None:
            mine_skin[int(clip):] = False
            mine_any[int(clip):] = False
        mine_face = ndi.binary_fill_holes(mine_skin)

        rf = np.asarray(ref, float)
        cl = np.asarray(clay, float)
        blend = np.where(mine_any[..., None], 0.5 * rf + 0.5 * cl, rf).astype(np.uint8)

        # Outlines on the dimmed original: yellow = original skin, cyan = sculpt skin.
        lines = (rf * 0.55).astype(np.uint8)
        lines[outline(theirs_skin, 3)] = (255, 215, 0)
        lines[outline(mine_skin, 3)] = (0, 235, 255)
        lines[outline(theirs_skin, 3) & outline(mine_skin, 3)] = (120, 255, 120)

        diff = np.zeros(rf.shape, np.uint8) + 18
        diff[theirs_face & mine_face] = (70, 150, 80)
        diff[theirs_face & ~mine_face] = (230, 60, 60)
        diff[~theirs_face & mine_face] = (60, 110, 235)
        diff[~care & (diff[..., 0] != 18)] = (110, 110, 110)
        diff = (0.75 * diff + 0.25 * rf).astype(np.uint8)

        panels = [Image.fromarray(lines), clay, Image.fromarray(blend), Image.fromarray(diff)]
        if hair_mode:
            # Hair: the head's silhouette (everything that isn't backdrop) and
            # the hair inside it. Original hair = not backdrop, not face.
            mine_hair = mine_any & (m[..., 1] > 127) & (m[..., 0] < 127)
            theirs_any = ~bg_full(ref, clip)
            theirs_hair = theirs_any & ~theirs_face
            hd = np.zeros(rf.shape, np.uint8) + 18
            hd[theirs_hair & mine_hair] = (70, 150, 80)
            hd[theirs_hair & ~mine_hair] = (230, 60, 60)
            hd[~theirs_hair & mine_hair] = (60, 110, 235)
            hd = (0.7 * hd + 0.3 * rf).astype(np.uint8)
            hd[outline(theirs_any, 3)] = (255, 215, 0)
            hd[outline(mine_any, 3)] = (0, 235, 255)
            panels[3] = Image.fromarray(hd)
            hi = (theirs_hair & mine_hair).sum() / max(1, (theirs_hair | mine_hair).sum())
            si = (theirs_any & mine_any).sum() / max(1, (theirs_any | mine_any).sum())
            print(f'{name}: hair IoU {hi:.3f}, head silhouette IoU {si:.3f}')
            Image.fromarray(hd).save(os.path.join(out, f'match_{name}_hair.jpg'), quality=90)
        for p in panels:
            d = ImageDraw.Draw(p)
            for k in keys:
                rx, ry = v['landmarks'][k]
                mx, my = s * R @ np.array(lms[name][k]) + t
                d.ellipse([rx - crop[0] - 9, ry - crop[1] - 9, rx - crop[0] + 9, ry - crop[1] + 9], outline=(255, 230, 0), width=3)
                d.ellipse([mx - crop[0] - 5, my - crop[1] - 5, mx - crop[0] + 5, my - crop[1] + 5], fill=(0, 230, 255))
        H = int(W * (crop[3] - crop[1]) / (crop[2] - crop[0]))
        row = Image.new('RGB', (W * 4, H + 26), (12, 12, 12))
        for i, p in enumerate(panels):
            row.paste(p.resize((W, H), Image.LANCZOS), (i * W, 26))
        ImageDraw.Draw(row).text((8, 6), f'{name}  (frame {v["frame"]}, az {v["az"]}, el {v["el"]})   outlines: yellow original, cyan sculpt | sculpt | blend | face diff: green both, red grow, blue shrink, grey hidden by hair', fill=(255, 255, 0))
        rows.append(row)
        # Full-resolution panels for close inspection.
        Image.fromarray(blend).save(os.path.join(out, f'match_{name}_blend.jpg'), quality=90)
        Image.fromarray(lines).save(os.path.join(out, f'match_{name}_lines.jpg'), quality=90)
        a, b = theirs_face & care, mine_face & care
        iou = (a & b).sum() / max(1, (a | b).sum())
        print(f'{name}: face IoU {iou:.3f}, scale {s:.3f}, roll {np.degrees(np.arctan2(R[1, 0], R[0, 0])):.1f} deg')
        if '_frame' in lms[name]:
            table = edge_table(name, lms[name]['_frame'], s, R, t, crop, theirs_face, mine_face, bg)
            print(table)
            with open(os.path.join(out, f'match_{name}_edges.txt'), 'w') as f:
                f.write(table + '\n')
    sheet = Image.new('RGB', (W * 4, sum(r.height for r in rows)), (0, 0, 0))
    y = 0
    for r in rows:
        sheet.paste(r, (0, y))
        y += r.height
    sheet.save(os.path.join(out, 'match_sheet.jpg'), quality=90)
    print('wrote', os.path.join(out, 'match_sheet.jpg'))


if __name__ == '__main__':
    main(sys.argv[1], '--hair' in sys.argv[2:])
