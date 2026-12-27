"""Contact's pictures (page_contact.py in clay, contact_him.py finished) made ready for pack_contact.py: he and the sheet are on the hall's polished floor.

  python lay_contact.py <dir with leans/, act/, paper/ each with him/ (or him_steady/), act/sheet/> <out dir> [--px 1.25] [--loose] [--jobs 6]

Shadow and reflection are the case study's (lay_case.py); the sheet has a shadow of its own, and none of it is in his reflection: it lies elsewhere on
the floor than he stands, and what is turned over about his soles would show it in the wrong place."""
import json
import os
import sys
from multiprocessing import Pool

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lay_case as LC
from acts import contact_set as G

ACTS = LC.ACTS
arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d


def init(n, px):
    global SHEET, R, NAME
    cv2.setNumThreads(1); v = G.load(); LC.DOWN = G.CARD[3] + G.DOWN - v['box'][3]; LC.E = LC.Eye(dict(cam=np.array([v['loc']]), cam_at=np.array([v['at']]), floor=v['floor'], **G.scene(px))); w = os.path.join(ACTS, 'contact_%s_wear' % ('act' if n == 'paper' else n)); LC.SOLES = [np.load(os.path.join(w, k + '.npy'), mmap_mode='r') for k in ('soleL', 'soleR')]; s = np.load(os.path.join(ACTS, 'contact_act_sheet.npz')); SHEET, R, NAME = s['v'], int(s['held'][1]), n


def sheet_shadow(f):
    """The sheet's own shade: a thin dark line where it lies, wider and fainter as it is lifted."""
    E = LC.E; v = SHEET[f].astype(float); up = v[:, 2] - E.fl; h = float(np.clip(up.mean(), 0, None)); hull = np.round(cv2.convexHull(E.floor(v).astype(np.float32)) * 16).astype(np.int32); out = np.zeros((E.H, E.W), np.float32)
    for dark, soft, grow in ((0.62, 0.0035, 0.5), (0.42, 0.016, 0.9)):
        m = np.zeros_like(out); cv2.fillConvexPoly(m, hull, 1.0, cv2.LINE_AA, 4); m = cv2.GaussianBlur(m, (0, 0), sigmaX=(soft + grow * h) * E.U, sigmaY=(0.5 * soft + 0.4 * grow * h) * E.U); out = 1 - (1 - out) * (1 - m * dark * float(np.exp(-7 * h)))
    return out


def one(x):
    f, src, sheet, out = x; E = LC.E; a = cv2.imread(src, cv2.IMREAD_UNCHANGED).astype(np.float32) / 255; assert a.shape == (E.h, E.W, 4), (src, a.shape, (E.h, E.W)); more = lambda im: np.concatenate([im, np.zeros((E.H - E.h, *im.shape[1:]), np.float32)]); a = more(a); alone = NAME == 'paper'; sh = np.zeros((E.H, E.W), np.float32) if alone else LC.shadow(f); r = np.zeros_like(a)
    if not alone:
        b = a
        if sheet and os.path.exists(sheet):
            b = a.copy(); b[..., 3] *= 1 - more(cv2.imread(sheet, cv2.IMREAD_UNCHANGED)[..., 3].astype(np.float32) / 255)
        r = LC.reflection(b, f)
    if alone or (NAME == 'act' and f <= R):
        sh = 1 - (1 - sh) * (1 - sheet_shadow(f))
    sh = sh[..., None]; g = np.dstack([r[..., :3] + LC.WARM * sh * (1 - r[..., 3:]), r[..., 3:] + sh * (1 - r[..., 3:])]); o = np.dstack([a[..., :3] * a[..., 3:], a[..., 3]]) + g * (1 - a[..., 3:]); cv2.imwrite(os.path.join(out, '%s_%04d.png' % (NAME, f + 1)), (np.clip(np.dstack([o[..., :3] / np.maximum(o[..., 3:], 1e-5), o[..., 3]]), 0, 1) * 255 + 0.5).astype(np.uint8), [cv2.IMWRITE_PNG_COMPRESSION, 1])


def main(src, out, px, loose, jobs):
    os.makedirs(out, exist_ok=True)
    for n in ('paper', *G.NAMES):
        h = next((p for p in (os.path.join(src, n, k) for k in ('him_steady', 'him')) if os.path.isdir(p)), None)
        if not h:
            assert loose, n + ' is missing'; continue
        fs = sorted(x for x in os.listdir(h) if x.endswith('.png')); F = 1 if n == 'paper' else len(np.load(os.path.join(ACTS, f'contact_{n}.npz'))['R']) - (n == 'leans'); assert loose or len(fs) == F, (n, len(fs), 'pictures of', F)
        with Pool(min(jobs, len(fs)), init, (n, px)) as p:
            p.map(one, [(int(x[2:6]) - 1, os.path.join(h, x), os.path.join(src, n, 'sheet', x), out) for x in fs], chunksize=4); print('LAID', n, len(fs), flush=True)
    b = G.load()['box']; json.dump(dict(px=px, box=[b[0], b[1], b[2], G.CARD[3] + G.DOWN]), open(os.path.join(out, 'contact_box.json'), 'w'))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], float(arg('--px', 1.25)), '--loose' in sys.argv, int(arg('--jobs', 6)))
