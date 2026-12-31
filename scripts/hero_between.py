"""How every point of the Hero's layers goes from one step to the next: build/assets/character/hero/between_<layer>.webp and between.json,
which publish-him.mjs puts where the page takes them from.

In the middle of the scroll the room goes 30 to 45 px from one picture to the next. At speed nobody sees that; as the scroll runs out
each picture is seen on its own, and it ticked to a stop. With these maps the page draws what lies between two pictures (src/character/
sheet.js): both moved to where their points are by then, and mixed, as his look already is (flow.py).

Nothing is guessed from the pictures: comparing them lost his hand where it is quick, and that was seen twice. The camera of every step
is known, and so are the room's measures (anim/hero_set.py) and his own points (anim/preview.py). What is seen in the floor is taken for what
it mirrors, as far below it.

A map is GX x GY points of a picture, right in the left half and down in the right one (128: stays, 255: as far as `most` says, px of the
full picture), one step under the other; steps where nothing moves have none.

usage: python scripts/hero_between.py [set,him,front]      (no Blender needed; under a minute)"""
import json, os, sys
from multiprocessing import Pool
import cv2
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..'); sys.path.insert(0, os.path.join(HERE, 'blender', 'character', 'anim'))
D = os.path.join(ROOT, 'build', 'assets', 'character', 'hero'); ACT = os.path.join(ROOT, 'build', '3d', 'character', 'P', 'anim', 'hero.npz')
GX, GY = 160, 90; FINE = 3; W, H = GX * FINE, GY * FINE; WIDE = 1920          # the map; how much finer it is worked out; the picture
STILL = 0.25                                             # px: less than this, everywhere, is standing still
info = json.load(open(f'{D}/hero.json')); first, count = info['opening'], info['count']
Z = np.load(ACT); CAM, AT, LENS, FLOOR = Z['cam'].astype(float), Z['cam_at'].astype(float), float(Z['cam_lens']) / 24, float(Z['floor'])
unit = lambda v: v / np.linalg.norm(v)
PLINTH, PAVE = 0.66, FLOOR - 0.10
NEAR = dict(at=-69, r=1.34, w=0.74, h=1.80, face=-52); PANES = (dict(at=146, r=2.35, w=0.82, h=1.86, face=-20), dict(at=217, r=2.75, w=0.86, h=1.98, face=20))
spot = lambda a, r: np.array([np.sin(np.radians(a)) * r, -np.cos(np.radians(a)) * r, 0.0])


def eye(k):
    fw = unit(AT[k] - CAM[k]); x = unit(np.cross(fw, [0, 0, 1.0])); return CAM[k], fw, x, np.cross(x, fw)


def seen(P, k):
    """Points of the room in picture k: x, y in its own pixels, and how deep."""
    o, fw, x, y = eye(k); d = P - o; z = d @ fw; s = LENS * WIDE * 9 / 16; return np.stack([WIDE / 2 + s * (d @ x) / z, WIDE * 9 / 32 - s * (d @ y) / z], -1), z


def rays(k):
    o, fw, x, y = eye(k); s = LENS * H; v, u = np.mgrid[0:H, 0:W] + 0.5; return o, (fw + ((u - W / 2) / s)[..., None] * x - ((v - H / 2) / s)[..., None] * y).reshape(-1, 3)


def box(o, d, at, yaw, w, deep, h):
    """How far along each ray a standing box is (it stands on its middle)."""
    a = np.radians(yaw); R = np.array([[np.cos(a), np.sin(a), 0], [-np.sin(a), np.cos(a), 0], [0, 0, 1]]); p, q = R @ (o - at), d @ R.T; q = np.where(np.abs(q) < 1e-9, 1e-9, q); lo, hi = (np.array([-w / 2, -deep / 2, 0]) - p) / q, (np.array([w / 2, deep / 2, h]) - p) / q
    n, f = np.minimum(lo, hi).max(1), np.maximum(lo, hi).min(1); return np.where((f > np.maximum(n, 0)) & (n > 0), n, np.inf)


def hall(o, d):
    """The fins, the sheets behind him and the wall."""
    a, b, c = (d[:, :2] ** 2).sum(1), d[:, :2] @ o[:2], o[:2] @ o[:2] - 64.0; t = (-b + np.sqrt(np.maximum(b * b - a * c, 0))) / a
    for r, step, deep, off in ((3.5, 15.0, 0.52, 4.0), (5.3, 10.0, 0.50, 0.0)):
        for phi in np.arange(20 + off, 262, step):
            t = np.minimum(t, box(o, d, spot(phi, r) + [0, 0, PAVE], phi, 0.31, deep, 6.0))
    return t


def room(k):
    """Where what is seen in picture k is, for every ray."""
    o, d = rays(k); t = hall(o, d); down = d[:, 2] < -1e-6; g = np.where(down, (PAVE - o[2]) / np.where(down, d[:, 2], -1), np.inf); P = o + d * t[:, None]; low = g < t
    if low.any():      # the floor: the hall once more, upside down below it
        m = np.array([1, 1, -1.0]); P[low] = (o * m + [0, 0, 2 * PAVE] + (d[low] * m) * hall(o * m + [0, 0, 2 * PAVE], d[low] * m)[:, None]) * m + [0, 0, 2 * PAVE]
    for p in PANES:      # what is etched in the sheets is seen before what lies behind them
        s = box(o, d, spot(p['at'], p['r']) + [0, 0, PAVE], p['face'], p['w'] + 0.03, 0.03, p['h'] + 0.05); on = s < np.minimum(t, g); P[on] = o + d[on] * s[on, None]
    return P, np.ones(len(P))


def nearest(k):
    """The sheet and the camera on its pole between him and us. Out of focus they are wider than they are: beyond them, their own plane."""
    o, d = rays(k); s = box(o, d, spot(NEAR['at'], NEAR['r']) + [0, 0, PAVE], NEAR['face'], NEAR['w'] + 0.03, 0.03, NEAR['h'] + 0.05); P = o + d * np.where(np.isfinite(s), s, 0)[:, None]; on = np.isfinite(s).astype(float)
    at = np.array([0.418, -2.0, FLOOR + 1.122]); to = unit(np.array([0, 0, FLOOR + 0.98]) - at)
    for a, h, r in ((at - to * 0.03, 1.6, 0.030), (at + [0, 0, -0.045], 0.09, 0.05)):
        q = box(o, d, a, np.degrees(np.arctan2(to[1], to[0])) + 90, 2 * r, 2 * r, h); m = q < np.where(on > 0, s, np.inf); P[m] = o + d[m] * q[m, None]; on[m] = 1; s = np.where(m, q, s)
    return P, on


def wake():
    global FIG, V, Q
    import preview as V
    import quick as Q
    from stage import Look, Rig
    z = {k: Z[k] for k in Z.files}; z['cloth'] = dict(np.load(ACT[:-4] + '_cloth.npz')); r = Rig(); FIG = (r, Look(r), V.X.Face(), z)


def his(k):
    """Each of his points, and his plinth: from picture k to the next."""
    r, look, face, z = FIG; pts, _ = V.points(r, look, face, z, np.array([k, k + 1])); P, C, T, n0 = [], [], [], 0; a = np.linspace(0, 2 * np.pi, 97)[:-1]; ring = lambda q, h: np.stack([q * np.sin(a), -q * np.cos(a), 0 * a + FLOOR + h], 1); i = np.arange(96)
    top = np.concatenate([ring(0.001, 0), ring(PLINTH, 0), ring(PLINTH, -0.1)]); quads = np.concatenate([np.stack([i + 96 * j, (i + 1) % 96 + 96 * j, (i + 1) % 96 + 96 * (j + 1), i + 96 * (j + 1)], 1) for j in (0, 1)])
    for v, q in [(np.stack([top, top]), quads)] + [(v, look.parts[n]['q']) for n, v in pts.items()]:
        (p0, z0), (p1, _) = seen(v[0].astype(float), k), seen(v[1].astype(float), k + 1); P.append(np.stack([p0[:, 0] * W / WIDE, p0[:, 1] * W / WIDE, 1 / z0], 1)); C.append(np.c_[p1 - p0, np.ones(len(p0))]); T.append((np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]]) if q.shape[1] == 4 else q) + n0); n0 += len(p0)
    im, zb = Q.draw(np.concatenate(P), np.zeros((1, 3)), np.concatenate(C).astype(np.float32), np.concatenate(T).astype(np.int64), W, H, 4); return im[..., :2], (zb > 0).astype(np.float32)


def fill(F, c):
    """Where nothing is, what is round it (push-pull)."""
    if min(c.shape) <= 2:
        return np.broadcast_to((F * c[..., None]).sum((0, 1)) / (c.sum() + 1e-9), F.shape).copy()
    h, w = c.shape; small = ((w + 1) // 2, (h + 1) // 2); cs = cv2.resize(c, small, interpolation=cv2.INTER_AREA); Fs = cv2.resize(F * c[..., None], small, interpolation=cv2.INTER_AREA) / (cs[..., None] + 1e-9); up = cv2.resize(fill(Fs, np.minimum(1, cs * 2)), (w, h), interpolation=cv2.INTER_LINEAR); k = np.minimum(1, c)[..., None]; return F * k + up * (1 - k)


def fine(job):
    """Layer row, from step k to the next, in the picture's pixels (H x W x 2), and where something of it is."""
    row, k = job
    if row == 'him':
        F, on = his(k)
    else:
        P, on = (room if row == 'set' else nearest)(k); a, _ = seen(P, k); b, z = seen(P, k + 1); on = on * (z > 0.05); F = np.where(on[:, None] > 0, b - a, 0).reshape(H, W, 2).astype(np.float32); on = on.reshape(H, W).astype(np.float32)
    return F, on


def way(job):
    F, on = fine(job)
    if on.sum() < 12:
        return None
    c = cv2.resize(on, (GX, GY), interpolation=cv2.INTER_AREA); f = cv2.resize(F * on[..., None], (GX, GY), interpolation=cv2.INTER_AREA) / (c[..., None] + 1e-9); f = fill(f.astype(np.float32), np.minimum(1, c * 4)); return f if np.linalg.norm(f, axis=2).max() > STILL else None


if __name__ == '__main__':
    rows = sys.argv[1].split(',') if len(sys.argv) > 1 else ['set', 'him', 'front']; path = f'{D}/between.json'; out = json.load(open(path)) if len(sys.argv) > 1 else {}; out.update(gx=GX, gy=GY)
    with Pool(int(os.environ.get("JOBS", 6)), wake) as pool:      # (JOBS=2 beside a render: each takes some 400 MB)
        for row in rows:
            start = 0 if row == 'him' else first; F = pool.map(way, [(row, k) for k in range(start, count - 1)], chunksize=4); at, most, maps = [], [], []
            for f in F:
                m = 0 if f is None else float(np.abs(f).max()) + 1e-3; at.append(len(maps) if f is not None else -1); most.append(round(m, 1))
                if f is not None:
                    maps.append(np.hstack([np.rint(128 + 127 * f[..., j] / m) for j in (0, 1)]).astype(np.uint8))
            tall = 16380 // GY; cols = -(-len(maps) // tall); sheet = np.full((min(len(maps), tall) * GY, cols * 2 * GX), 128, np.uint8)      # (a picture is 16,383 px high at most: then a second column)
            for n, m in enumerate(maps):
                y, x = n % tall * GY, n // tall * 2 * GX; sheet[y:y + GY, x:x + 2 * GX] = m
            Image.fromarray(sheet).convert('RGB').save(f'{D}/between_{row}.webp', quality=92, method=6); out[row] = dict(first=start, at=at, most=most); print(f'{row:6s} {len(maps):3d} of {len(F)} steps move, up to {max(most):.0f} px; {os.path.getsize(f"{D}/between_{row}.webp") // 1024} KB', flush=True)
    json.dump(out, open(path, 'w'), separators=(',', ':'))
