"""The case study's finished pictures (case_him.py) made ready for pack_case.py: he stands on the hall's polished floor.

  him    all of him, with the soft shadow of his shoes under him and his reflection in the floor; and the same for the glass, once he has set it down beside him
  over   what of him is nearer than the jar and its glass, no further than a little past their outline: the page lays it over the live jar

  python lay_case.py <dir with lift/, lost/ ... each with him/ (or him_steady/) and near/> <out dir> [--only lift,...] [--loose] [--jobs 6]      --loose: what there is, for a look

The boxes are clay_case.py's, with DOWN more under his feet for the reflection. case_box.json says so to pack_case.py."""
import json
import os
import shutil
import sys
from multiprocessing import Pool

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from acts import case_set as G

HERE = os.path.dirname(os.path.abspath(__file__)); CH = os.path.abspath(os.path.join(HERE, *['..'] * 4, 'build', '3d', 'character', 'P')); ACTS = os.path.join(CH, 'anim')
DOWN = 80      # px of the page: how far the floor is shown under a view's box
EDGE = 3       # px of the page: how far past the jar's outline what lies over it still goes
WARM = np.float32([0.030, 0.010, 0.012])      # (blue, green, red) of the shade on the floor


class Eye:
    """The page's camera on a view, in pixels of the laid picture."""

    def __init__(self, s):
        self.fl = float(s['floor']); self.loc, at = s['cam'][0].astype(float), s['cam_at'][0].astype(float); u = lambda v: v / np.linalg.norm(v); self.z = u(at - self.loc); self.x = u(np.cross(self.z, [0, 0, 1.0])); self.y = np.cross(self.x, self.z)
        self.px = float(s['px']); self.W, self.h = (int(x) for x in s['size']); self.H = self.h + round(DOWN * self.px); self.k = float(s['lens']) / 24 * self.h; self.mid = s['axis'][0] * self.W, s['axis'][1] * self.h
        self.U = self.k / abs(float(self.z @ (np.array([0, 0, self.fl]) - self.loc)))      # pixels to a unit of him, where he stands

    def see(self, p):
        q = np.asarray(p, float) - self.loc; dz = q @ self.z; return np.stack([self.mid[0] + self.k * (q @ self.x) / dz, self.mid[1] - self.k * (q @ self.y) / dz], -1)

    def floor(self, p):
        """Points, dropped straight down onto the floor."""
        return self.see(np.c_[p[:, :2], np.full(len(p), self.fl)])


def soles(f):
    return [np.asarray(s[f], float) for s in SOLES]


def reflection(a, f):
    """Him in the polished floor, colours weighted by how solid they are. Each shoe is turned over about the line where it stands itself."""
    W, H, U = E.W, E.H, E.U; x = np.arange(W); line = np.full(W, np.nan)
    for v in soles(f):
        p = E.floor(v); c = np.round(p[:, 0]).astype(int); ok = (c >= 0) & (c < W); low = np.full(W, -np.inf); np.maximum.at(low, c[ok], p[ok, 1]); low[~np.isfinite(low)] = np.nan; line = np.fmax(line, low)
    on = np.isfinite(line)
    if not on.any():
        return np.zeros((H, W, 4), np.float32)
    line = cv2.GaussianBlur(np.interp(x, x[on], line[on]).astype(np.float32)[None], (0, 0), 0.0072 * U, borderType=cv2.BORDER_REPLICATE)[0]; pre = np.dstack([a[..., :3] * a[..., 3:], a[..., 3]]); gy, gx = np.mgrid[0:H, 0:W].astype(np.float32); far = gy - line[None]
    r = cv2.remap(pre, gx, 2 * line[None] - gy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT); r[far < -1] = 0; k = np.clip(far / (0.13 * U), 0, 1)[..., None]; r = cv2.GaussianBlur(r, (0, 0), 0.0019 * U) * (1 - k) + cv2.GaussianBlur(r, (0, 0), 0.0108 * U) * k; fade = np.clip(1 - far / (0.175 * U), 0, 1); return r * (0.34 * fade * fade * (far > -4))[..., None]


def shadow(f):
    """How dark the floor is under him, 0..1: tight and dark where a sole touches, wide and faint where it is lifted, and a breath of shade under all of him."""
    S = 2; W, H, U = E.W, E.H, E.U; out = np.zeros((H // S, W // S), np.float32); mid = []
    for v in soles(f):
        h = v[:, 2] - E.fl
        for up, dark, sx, sy in ((0.012, 0.80, 0.0072, 0.0040), (0.035, 0.46, 0.0204, 0.0095), (9.0, 0.30, 0.048, 0.020)):
            p = v[h < up]
            if len(p) < 6:
                continue
            lift = float(np.clip(1 - max(h.min(), 0) / (0.03 if up < 1 else 0.14), 0, 1)); m = np.zeros_like(out); cv2.fillConvexPoly(m, np.round(cv2.convexHull((E.floor(p) / S).astype(np.float32)) * 16).astype(np.int32), 1.0, cv2.LINE_AA, 4); m = cv2.GaussianBlur(m, (0, 0), sigmaX=sx * U / S, sigmaY=sy * U / S); out = 1 - (1 - out) * (1 - np.clip(m * dark * lift, 0, 1))
        mid.append(E.floor(v).mean(0) / S)
    c = np.mean(mid, 0); y, x = np.mgrid[0:H // S, 0:W // S]; w = 0.149 * U + 0.5 * abs(mid[0][0] - mid[1][0]) * S; r = ((x - c[0]) / (w / S)) ** 2 + ((y - c[1]) / (0.048 * U / S)) ** 2; out = 1 - (1 - out) * (1 - 0.34 * np.exp(-1.6 * r)); out = cv2.resize(out.astype(np.float32), (W, H), interpolation=cv2.INTER_LINEAR); e = np.clip((H - 1 - np.arange(H)) / (0.029 * U), 0, 1); q = np.clip(np.minimum(np.arange(W), W - 1 - np.arange(W)) / (0.03 * U), 0, 1); return out * (e * e * (3 - 2 * e))[:, None] * (q * q * (3 - 2 * q))[None]


def stood_down(f):
    """The glass, set down beside him, on the polished floor (the page draws the glass itself, live): a thin line of shade where it stands, and its edges mirrored under
    it. Colours weighted by how solid they are, and the shade; None while it is on its base or high up."""
    if 'glass_M' not in S_:      # (by the arrow there is none)
        return None
    M, at = S_['glass_M'][f].astype(float), S_['glass_at'][f].astype(float); up = at[2] - E.fl; near = float(np.clip(1 - up / 0.10, 0, 1)) ** 2
    if np.hypot(*at[:2]) < 0.35 or near < 0.01:
        return None
    U = E.U; a = np.linspace(0, 2 * np.pi, 96, endpoint=False); rim = G.RIM * np.stack([np.cos(a), np.sin(a), 0 * a], 1) @ M.T + at; down = [0, 0, up]; pts = lambda q: np.round(q.astype(np.float32) * 16).astype(np.int32); sh = np.zeros((E.H, E.W), np.float32)
    for wide, dark, soft in ((0.030, 0.30, 0.016), (0.008, 0.62, 0.0035)):      # (a breath of shade round it, and the line it stands on)
        m = np.zeros_like(sh); cv2.polylines(m, [pts(E.see(rim - down))], True, 1.0, max(1, round(wide * U)), cv2.LINE_AA, 4); m = cv2.GaussianBlur(m, (0, 0), (soft + 0.5 * up) * U); sh = 1 - (1 - sh) * (1 - dark * near * np.clip(m, 0, 1))
    v = G.DOME[0] @ M.T + at; v = v * [1, 1, -1] + [0, 0, 2 * E.fl]; hull = cv2.convexHull(E.see(v).astype(np.float32)); r = np.zeros_like(sh); cv2.polylines(r, [np.round(hull * 16).astype(np.int32)], True, 1.0, max(1, round(0.0055 * U)), cv2.LINE_AA, 4)
    y0 = E.see(at[None] - down)[0, 1]; gy = np.mgrid[0:E.H, 0:E.W][0]; far = np.clip((gy - y0) / (0.20 * U), 0, 1); r = (cv2.GaussianBlur(r, (0, 0), 0.0022 * U) * (1 - far) + cv2.GaussianBlur(r, (0, 0), 0.008 * U) * far) * (1 - far) ** 1.4 * np.clip((gy - y0) / (0.022 * U), 0, 1) * 0.40 * near
    edge = np.clip((E.W - np.arange(E.W)) / 20, 0, 1) * np.clip(np.arange(E.W) / 20, 0, 1); return np.dstack([r * 0.98, r * 0.86, r * 0.90, r]) * edge[:, None], sh * edge


def outline(f):
    """Where the jar and its glass are, and EDGE round them."""
    m = np.zeros((E.H, E.W), np.uint8); M, at = S_['glass_M'][f].astype(float), S_['glass_at'][f].astype(float)
    for (v, _), R, o in ((G.DOME, M, at), (G.KNOB, M, at), (G.FOOT, np.eye(3), np.array([0, 0, E.fl]))):
        cv2.fillConvexPoly(m, np.round(cv2.convexHull(E.see(v @ R.T + o).astype(np.float32)) * 16).astype(np.int32), 255, cv2.LINE_AA, 4)
    r = max(1, round(EDGE * E.px)); return cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))).astype(np.float32) / 255


def init(n):
    global E, S_, SOLES
    cv2.setNumThreads(1); w = os.path.join(ACTS, f'case_{n}_wear'); S_ = dict(np.load(os.path.join(w, 'scene.npz'))); E = Eye(S_); SOLES = [np.load(os.path.join(w, k + '.npy'), mmap_mode='r') for k in ('soleL', 'soleR')]


def one(x):
    n, f, src, near, out = x; a = cv2.imread(src, cv2.IMREAD_UNCHANGED).astype(np.float32) / 255; assert a.shape == (E.h, E.W, 4), (src, a.shape, (E.h, E.W)); more = lambda im: np.concatenate([im, np.zeros((E.H - E.h, *im.shape[1:]), np.float32)]); a = more(a); t = '%s_%04d.png' % (n, f + 1); put = lambda k, im: cv2.imwrite(os.path.join(out, k, t), (np.clip(im, 0, 1) * 255 + 0.5).astype(np.uint8), [cv2.IMWRITE_PNG_COMPRESSION, 1])
    sh = shadow(f)[..., None]; r = reflection(a, f); w = stood_down(f)
    if w:
        sh = 1 - (1 - sh) * (1 - w[1][..., None]); r = r + w[0] * (1 - r[..., 3:])
    g = np.dstack([r[..., :3] + WARM * sh * (1 - r[..., 3:]), r[..., 3:] + sh * (1 - r[..., 3:])]); o = np.dstack([a[..., :3] * a[..., 3:], a[..., 3]]) + g * (1 - a[..., 3:]); put('him', np.dstack([o[..., :3] / np.maximum(o[..., 3:], 1e-5), o[..., 3]])); p = os.path.join(out, 'over', t)
    if not (near and os.path.exists(near)):
        os.path.exists(p) and os.remove(p); return 0
    m = np.minimum(a[..., 3], more(cv2.imread(near, cv2.IMREAD_UNCHANGED)[..., 3].astype(np.float32) / 255)) * outline(f)
    if m.max() < 0.03:
        os.path.exists(p) and os.remove(p); return 0
    put('over', np.dstack([a[..., :3], m])); return 1


def main(src, out, only, loose, jobs):
    box = json.load(open(os.path.join(CH, 'case_clay', 'case_box.json')))['box']; px = None; [os.makedirs(os.path.join(out, k), exist_ok=True) for k in ('him', 'over')]
    for n in only:
        h = next((p for p in (os.path.join(src, n, k) for k in ('him_steady', 'him')) if os.path.isdir(p)), None); m = os.path.join(src, n, 'near')
        if not h:
            assert loose, n + ' is missing'; continue
        s = np.load(os.path.join(ACTS, f'case_{n}_wear', 'scene.npz')); F = len(s['cam']); q = float(s['px']); assert px in (None, q), 'not all are drawn at one size'; px = q; fs = sorted(x for x in os.listdir(h) if x.endswith('.png')); assert loose or len(fs) in (F, F - 1, (F + 1) // 2), (n, len(fs), 'pictures of', F)
        with Pool(min(jobs, len(fs)), init, (n,)) as p:
            print('LAID', n, len(fs), 'pictures,', sum(p.map(one, [(n, int(x[2:6]) - 1, os.path.join(h, x), os.path.join(m, x), out) for x in fs], chunksize=4)), 'with something before the jar', flush=True)
    json.dump(dict(px=px, down=DOWN, box={v: [b[0], b[1], b[2], b[3] + DOWN] for v, b in box.items()}), open(os.path.join(out, 'case_box.json'), 'w'))


if __name__ == '__main__':
    arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
    main(sys.argv[1], sys.argv[2], arg('--only', ','.join(G.VIEW)).split(','), '--loose' in sys.argv, int(arg('--jobs', 6)))
