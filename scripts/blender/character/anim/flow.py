"""How the picture moves from one cell of the cursor grid to the next, so the page can show every angle between them.

  python flow.py <hero_look.npz> [--test <dir of the drawn cells>]      writes <hero_look>_flow.npz

Per cell and pixel of its crop: where the point of him that is seen there goes when he looks one cell further right, and one further down
(in parts of the crop's width). Drawn from the model itself on the processor, so it knows the glasses, the eyes and the hand from the rest.

Where his forearm is a picture of its own (forearm.py), the maps are of him without it, and one more layer says how the forearm goes: with the
look all the way to the right, and all the way down."""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cv2
import preview as V
import quick as Q
from stage import *

ACROSS = 96      # the maps' own width; they are smooth, the pictures carry the detail


def spread(F, m):
    """Values carried out over the empty part, smoothly (coarse to fine)."""
    a, w = [F * m[..., None]], [m.astype(np.float32)]
    while min(a[-1].shape[:2]) > 2:
        h, k = a[-1].shape[:2]; s = ((k + 1) // 2, (h + 1) // 2); a.append(cv2.resize(cv2.GaussianBlur(a[-1], (5, 5), 1.0), s, interpolation=cv2.INTER_AREA)); w.append(cv2.resize(cv2.GaussianBlur(w[-1], (5, 5), 1.0), s, interpolation=cv2.INTER_AREA))
    g = a[-1] / np.maximum(w[-1], 1e-6)[..., None]
    for x, y in zip(a[-2::-1], w[-2::-1]):
        g = cv2.resize(g, x.shape[1::-1], interpolation=cv2.INTER_LINEAR); k = np.clip(y, 0, 1)[..., None]; g = x + g * (1 - k) if x is a[0] else np.where(y[..., None] > 1e-3, x / np.maximum(y, 1e-3)[..., None], g) * k + g * (1 - k)
    return g


def forearm(rig, look, pts):
    """Which triangles, as they come in maps(), are his right forearm and hand: surely, and not at all."""
    from forearm import along
    T = along(rig, look); t = np.concatenate([(lambda x, q: np.concatenate([x[q[:, [0, 1, 2]]].max(1), x[q[:, [0, 2, 3]]].max(1)]))(T.get(n, np.full(pts[n].shape[1], -9.0)), look.parts[n]['q']) for n in pts]); return t > 0.10, t < 0.22


def maps(path):
    d = dict(np.load(path)); d['cloth'] = dict(np.load(path[:-4] + '_cloth.npz')); L = json.load(open(path[:-4] + '.json')); GX, GY = L['gx'], L['gy']; G = GX * GY; rig = Rig(); look = Look(rig); face = V.X.Face(); out = {}
    for name, pl in L['places'].items():
        f = pl['first'] + np.arange(G); pts, _ = V.points(rig, look, face, d, f); eye, at = d['cam'][f[0]], d['cam_at'][f[0]]; fw = unit(at - eye); rx = unit(np.cross(fw, [0, 0, 1.0])); up = np.cross(rx, fw); lens = float(d['cam_lens']); b = pl['move']; wide = b[2] - b[0]; W, H = ACROSS, round(ACROSS * (b[3] - b[1]) * 9 / 16 / wide)
        P, T, n0 = [], [], 0
        for n, v in pts.items():
            q = look.parts[n]['q']; e = v.astype(float) - eye; z = e @ fw; P.append(np.stack([((0.5 + lens / 24 * 9 / 16 * (e @ rx) / z) - b[0]) / wide, ((0.5 - lens / 24 * (e @ up) / z) - b[1]) * 9 / 16 / wide, 1 / z], -1)); T.append(np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]]) + n0); n0 += v.shape[1]
        P, T = np.concatenate(P, 1).reshape(GY, GX, -1, 3), np.concatenate(T).astype(np.int64); D = np.stack([np.gradient(P[..., :2], axis=1), np.gradient(P[..., :2], axis=0)], -2); o = np.zeros((G, H, W, 4), np.float32); s = 3
        arm = os.path.exists(path[:-4] + '_wear/forearm.npz') and np.abs(np.diff(pts['handR'][:G:GY + 4], axis=0)).max() > 1e-4
        if arm:
            on, off = forearm(rig, look, pts); TA, T = T[on], T[off]
        for c in range(G):
            j, i = divmod(c, GX); p = P[j, i] * [W * s, W * s, 1] - [0.5, 0.5, 0]; a = D[j, i].reshape(-1, 4).astype(np.float32); A1, zb = Q.draw(p, np.zeros((1, 3)), a[:, :3], T, W * s, H * s, 16); A2, _ = Q.draw(p, np.zeros((1, 3)), a[:, [3, 3, 3]], T, W * s, H * s, 16); m = (zb > 0).astype(np.float32); F = np.dstack([A1, A2[..., :1]]); k = cv2.resize(m, (W, H), interpolation=cv2.INTER_AREA); F = cv2.resize(F * m[..., None], (W, H), interpolation=cv2.INTER_AREA) / np.maximum(k, 1e-3)[..., None]; o[c] = spread(F, k > 0.02)
        if arm:      # a look anywhere moves it by x times the first and y times the second
            used = np.unique(TA); q = P[:, :, used, :2]; x, y = (v.ravel() for v in np.meshgrid(np.linspace(-1, 1, GX), np.linspace(-1, 1, GY))); M = np.stack([x, y], 1); d_ = (q - q[GY // 2, GX // 2]).reshape(G, -1); k = np.linalg.lstsq(M, d_, rcond=None)[0]; off_ = np.abs(d_ - M @ k).max() * wide * 1920; D2 = np.zeros((P.shape[2], 4), np.float32); D2[used] = k.reshape(2, -1, 2).transpose(1, 0, 2).reshape(-1, 4)
            p = P[GY // 2, GX // 2] * [W * s, W * s, 1] - [0.5, 0.5, 0]; A1, zb = Q.draw(p, np.zeros((1, 3)), D2[:, :3], TA, W * s, H * s, 16); A2, _ = Q.draw(p, np.zeros((1, 3)), D2[:, [3, 3, 3]], TA, W * s, H * s, 16); m = (zb > 0).astype(np.float32); k = cv2.resize(m, (W, H), interpolation=cv2.INTER_AREA); F = cv2.resize(np.dstack([A1, A2[..., :1]]) * m[..., None], (W, H), interpolation=cv2.INTER_AREA) / np.maximum(k, 1e-3)[..., None]
            F = spread(F, k > 0.5); F = cv2.GaussianBlur(F, (0, 0), W / 40); o = np.concatenate([o, F[None].astype(np.float32)]); print('his forearm goes by up to %.1f px at 1920, and a picture of it moved so is off by %.2f at most' % (np.abs(D2).max() * wide * 1920, off_))
        out[name] = o; print(name, 'maps', o.shape, 'one cell moves him by up to %.1f %% of the crop, %.1f px at 1920' % (100 * np.abs(o).max(), np.abs(o).max() * wide * 1920))
    return out, L


def warp(im, F, dx, dy):
    """im: a cell, premultiplied; as it would be dx, dy cells further on."""
    h, w = im.shape[:2]; f = cv2.resize(F, (w, h), interpolation=cv2.INTER_LINEAR); d = f[..., :2] * dx + f[..., 2:] * dy; y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    for _ in range(2):      # what is seen here came from there
        e = cv2.remap(d, x - d[..., 0] * w, y - d[..., 1] * w, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE) if _ else d
    return cv2.remap(im, x - e[..., 0] * w, y - e[..., 1] * w, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)


if __name__ == '__main__':
    path = sys.argv[1]; M, L = maps(path); np.savez_compressed(path[:-4] + '_flow.npz', **M)  # (a layer a cell, and one for the forearm where it is apart)
    if '--test' in sys.argv:
        from PIL import Image
        src = sys.argv[sys.argv.index('--test') + 1]; GX = L['gx']; rows = []
        for name, pl in L['places'].items():
            def cell(j, i):
                a = np.asarray(Image.open(os.path.join(src, 'f_%04d.png' % (pl['first'] + j * GX + i + 1))).convert('RGBA'), np.float32) / 255; a[..., :3] *= a[..., 3:]; return a
            e = {k: [] for k in ('nearest', 'mixed', 'moved')}
            for j, i in ((1, 1), (2, 2), (2, 4), (3, 6), (2, 7), (1, 5)):
                t = cell(j, i); l, r = cell(j, i - 1), cell(j, i + 1); a, b_ = warp(l, M[name][j * GX + i - 1], 1, 0), warp(r, M[name][j * GX + i + 1], -1, 0); g = dict(nearest=l, mixed=(l + r) / 2, moved=(a + b_) / 2)
                for k, v in g.items():
                    m = t[..., 3] > 0.5; e[k].append(-10 * np.log10(((v - t)[m] ** 2).mean()))
                if (j, i) in ((2, 2), (3, 6)):
                    x0, y0, x1, y1 = [int(round(v)) for v in ((pl['eyes'][0] - pl['move'][0]) * 1280 - 25, (pl['eyes'][1] - pl['move'][1]) * 720 - 60, (pl['eyes'][2] - pl['move'][0]) * 1280 + 25, (pl['eyes'][3] - pl['move'][1]) * 720 + 60)]; x0, y0 = max(x0, 0), max(y0, 0); rows.append(np.concatenate([cv2.resize((np.clip(v[y0:y1, x0:x1, :3] + 0.12 * (1 - v[y0:y1, x0:x1, 3:]), 0, 1) * 255).astype(np.uint8), (520, 430), interpolation=cv2.INTER_LANCZOS4) for v in (t, g['mixed'], g['moved'])], 1))
            print(name, 'a hidden cell from its two neighbours, dB (higher is closer):', {k: round(float(np.mean(v)), 1) for k, v in e.items()})
        Image.fromarray(np.concatenate(rows)).save(os.environ['S'] + '/fl.png')
