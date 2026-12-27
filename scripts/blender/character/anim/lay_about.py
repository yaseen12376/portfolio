"""About's finished pictures (about_him.py) made ready for pack_about.py.

  him    all of him, with the soft shadow of his shoes on the floor under him and his reflection in it
  over   what of him is nearer than the letters, with the shadow his hands cast on them: the page lays it over the headline

  python lay_about.py <dir with about/, about_think/ ... each with him/ (or him_steady/) and near/> <out dir> [--loose] [--jobs 6]      --loose: a few pictures only, for a look

His hands over the letters are the same picture cut out by the mask, not a second one, so nothing differs where the two lie on each other. The
letters are the page's live text; about_word.png (scripts/qa/about-word.mjs) is their exact shape, turned here as the word is in each frame."""
import json
import os
import shutil
import sys
from multiprocessing import Pool

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from acts import about_set as G

PIECES = ('about', 'about_think', 'about_glance', 'about_again', 'about_look'); ACTS = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), *['..'] * 4, 'build', '3d', 'character', 'P', 'anim'))
W, H = (round((G.BOX[2 + i] - G.BOX[i]) * G.PX) for i in (0, 1)); em = lambda x, y: np.array([(x - G.BOX[0]) * G.PX, (y - G.BOX[1]) * G.PX])


def on_floor(p, d, f):
    """Points, dropped straight down onto the floor -> pixels."""
    q = np.c_[p[:, :2], np.full(len(p), float(d['floor']))] - d['cam'][f].astype(float); k = G.AWAY / G.EM / q[:, 1]; return np.stack([(G.MID + q[:, 0] * k - G.BOX[0]) * G.PX, (G.FLOOR - G.EYE / G.EM - q[:, 2] * k - G.BOX[1]) * G.PX], 1)


def reflection(a, d, f):
    """Him in the polished floor, colours weighted by how solid they are. Each shoe is turned over about the line where it stands itself: toes are nearer to us than heels."""
    x = np.arange(W); line = np.full(W, np.nan)
    for s in SOLES:
        p = on_floor(s[f].astype(float), d, f); c = np.round(p[:, 0]).astype(int); ok = (c >= 0) & (c < W); low = np.full(W, -np.inf); np.maximum.at(low, c[ok], p[ok, 1]); low[~np.isfinite(low)] = np.nan; line = np.fmax(line, low)
    on = np.isfinite(line); line = cv2.GaussianBlur(np.interp(x, x[on], line[on]).astype(np.float32)[None], (0, 0), 0.030 * G.PX, borderType=cv2.BORDER_REPLICATE)[0]; pre = np.dstack([a[..., :3] * a[..., 3:], a[..., 3]]); gy, gx = np.mgrid[0:H, 0:W].astype(np.float32); far = gy - line[None]
    r = cv2.remap(pre, gx, 2 * line[None] - gy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT); r[far < -1] = 0; k = np.clip(far / (0.55 * G.PX), 0, 1)[..., None]; r = cv2.GaussianBlur(r, (0, 0), 0.008 * G.PX) * (1 - k) + cv2.GaussianBlur(r, (0, 0), 0.045 * G.PX) * k; fade = np.clip(1 - far / (0.80 * G.PX), 0, 1); return r * (0.36 * fade * fade * (far > -4))[..., None]


def floor_shadow(d, f):
    """How dark the floor is under him, 0..1: tight and dark where a sole touches, wide and faint where it is lifted, and a breath of shade under all of him."""
    fl = float(d['floor']); S = 2; out = np.zeros((H // S, W // S), np.float32); all_ = []
    for s in SOLES:
        v = s[f].astype(float); h = v[:, 2] - fl
        for up, dark, sx, sy in ((0.012, 0.80, 0.030, 0.012), (0.035, 0.46, 0.085, 0.030), (9.0, 0.30, 0.20, 0.060)):
            p = v[h < up]
            if len(p) < 6:
                continue
            lift = float(np.clip(1 - max(h.min(), 0) / (0.03 if up < 1 else 0.14), 0, 1)); m = np.zeros_like(out); cv2.fillConvexPoly(m, np.round(cv2.convexHull((on_floor(p, d, f) / S).astype(np.float32)) * 16).astype(np.int32), 1.0, cv2.LINE_AA, 4); m = cv2.GaussianBlur(m, (0, 0), sigmaX=sx * G.PX / S, sigmaY=sy * G.PX / S); out = 1 - (1 - out) * (1 - np.clip(m * dark * lift, 0, 1))
        all_.append(on_floor(v, d, f).mean(0) / S)
    c = np.mean(all_, 0); y, x = np.mgrid[0:H // S, 0:W // S]; w = 0.62 + 0.5 * abs(all_[0][0] - all_[1][0]) * S / G.PX; r = ((x - c[0]) / (w * G.PX / S)) ** 2 + ((y - c[1]) / (0.13 * G.PX / S)) ** 2; out = 1 - (1 - out) * (1 - 0.34 * np.exp(-1.6 * r)); out = cv2.resize(out.astype(np.float32), (W, H), interpolation=cv2.INTER_LINEAR); e = np.clip((H - 1 - np.arange(H)) / (0.12 * G.PX), 0, 1); return out * (e * e * (3 - 2 * e))[:, None]


def cast(near, tilt):
    """The shadow of what is before the letters, on the letters: 0..1. The light comes from the right, above and in front of him."""
    n = em(G.WORD[0] + G.NAIL[0], G.WORD[1] - G.NAIL[1]); word = cv2.warpAffine(WORD, cv2.getRotationMatrix2D(tuple(n.tolist()), -tilt, 1.0), (W, H), flags=cv2.INTER_LINEAR); sh = np.zeros_like(near)
    for dx, dy, s, dark in ((-0.018, 0.030, 0.018, 0.42), (-0.055, 0.085, 0.060, 0.34)):
        m = cv2.GaussianBlur(cv2.warpAffine(near, np.float32([[1, 0, dx * G.PX], [0, 1, dy * G.PX]]), (W, H)), (0, 0), s * G.PX); sh = 1 - (1 - sh) * (1 - m * dark)
    return sh * word


def init(n):
    global D, SOLES, WORD
    cv2.setNumThreads(1); D = dict(np.load(os.path.join(ACTS, n + '.npz'))); SOLES = [np.load(os.path.join(ACTS, n + '_wear', k + '.npy'), mmap_mode='r') for k in ('soleL', 'soleR')]; WORD = cv2.imread(os.path.join(ACTS, 'about_word.png'), cv2.IMREAD_UNCHANGED)[..., 3].astype(np.float32) / 255; assert WORD.shape == (H, W), 'the word was drawn for another box: run scripts/qa/about-word.mjs'


def under(a, sh, ink):
    """Picture a (straight alpha, 0..1) over a shadow of this colour."""
    al = a[..., 3] + sh * (1 - a[..., 3]); c = a[..., :3] * a[..., 3:] + np.asarray(ink, np.float32) * (sh * (1 - a[..., 3]))[..., None]; return np.dstack([c / np.maximum(al, 1e-5)[..., None], al])


def one(x):
    n, f, src, near, out = x; a = cv2.imread(src, cv2.IMREAD_UNCHANGED).astype(np.float32) / 255; assert a.shape == (H, W, 4), (src, a.shape); t = '%s_%04d.png' % (n, f + 1); put = lambda k, im: cv2.imwrite(os.path.join(out, k, t), (np.clip(im, 0, 1) * 255 + 0.5).astype(np.uint8), [cv2.IMWRITE_PNG_COMPRESSION, 1]); sh = floor_shadow(D, f); r = reflection(a, D, f); al = r[..., 3:] + sh[..., None] * (1 - r[..., 3:]); g = np.dstack([(r[..., :3] + np.float32([0.030, 0.010, 0.012]) * sh[..., None] * (1 - r[..., 3:])), al]); o = np.dstack([a[..., :3] * a[..., 3:], a[..., 3]]); o = o + g * (1 - a[..., 3:]); put('him', np.dstack([o[..., :3] / np.maximum(o[..., 3:], 1e-5), o[..., 3]]))
    if not (near and os.path.exists(near)):
        return 0
    m = np.minimum(a[..., 3], cv2.imread(near, cv2.IMREAD_UNCHANGED)[..., 3].astype(np.float32) / 255); put('over', under(np.dstack([a[..., :3], m]), cast(m, float(D['tilt'][f])), (0.20, 0.07, 0.10))); return 1


def main(src, out, loose, jobs):
    info = dict(px=G.PX, box=list(G.BOX), pieces={})
    for k in ('him', 'over'):
        shutil.rmtree(os.path.join(out, k), ignore_errors=True); os.makedirs(os.path.join(out, k))
    for n in PIECES:
        d = np.load(os.path.join(ACTS, n + '.npz')); F = len(d['cam']); h = next((p for p in (os.path.join(src, n, k) for k in ('him_steady', 'him')) if os.path.isdir(p)), None); m = os.path.join(src, n, 'near'); info['pieces'][n] = dict(count=F, fps=float(d['fps']), tilt=[round(float(x), 3) for x in d['tilt']] if 'tilt' in d.files else None)
        if not h:
            assert loose, n + ' is missing'; continue
        fs = sorted(x for x in os.listdir(h) if x.endswith('.png')); assert loose or len(fs) == F, (n, len(fs), 'pictures of', F)
        with Pool(min(jobs, len(fs)), init, (n,)) as p:
            print('LAID', n, len(fs), 'pictures,', sum(p.map(one, [(n, int(x[2:6]) - 1, os.path.join(h, x), os.path.join(m, x) if n != 'about_look' else None, out) for x in fs], chunksize=4)), 'with something before the letters', flush=True)
    json.dump(info, open(os.path.join(out, 'about_box.json'), 'w'))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], '--loose' in sys.argv, int(sys.argv[sys.argv.index('--jobs') + 1]) if '--jobs' in sys.argv else 6)
