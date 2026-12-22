"""Draw him without Blender: the same meshes, rig weights, expressions and
blinks as build_hero, posed in numpy and drawn with a small z-buffer, over the
store's own depth. For judging poses and timing while a render has the GPU
(clay shading; no strands, no teeth, linear skinning).

  F = Figure(); rgb, a = F.draw(cam, state)      # state: one clip frame
"""
import os, sys, json, math, glob
import numpy as np
from numba import njit
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import skin_contact as K  # noqa: E402
from rigfk import pose, REST, RG, BD  # noqa: E402
import figure as FG  # noqa: E402
import face as FC  # noqa: E402
import sdf as S  # noqa: E402

IREST = {n: np.linalg.inv(REST[n]) for n in REST}
SKIN, HAIR = (0.80, 0.53, 0.40), (0.10, 0.075, 0.06)
COL = {'sweater_body': (0.50, 0.09, 0.17), 'sleeves': (0.50, 0.09, 0.17), 'trousers': (0.10, 0.13, 0.24), 'shoes': (0.20, 0.20, 0.22)}


# ------------------------------------------------------------------ drawing
@njit(cache=True, fastmath=True)
def raster(px, py, pz, col, tri, W, H, zb, im):
    """Gouraud triangles, nearest (largest pz) wins."""
    for t in range(tri.shape[0]):
        a, b, c = tri[t]
        x0, x1, x2, y0, y1, y2 = px[a], px[b], px[c], py[a], py[b], py[c]
        ar = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
        if ar == 0.0 or not (ar == ar):
            continue
        lx, hx = int(math.ceil(min(x0, x1, x2) - 0.5)), int(math.floor(max(x0, x1, x2) - 0.5))
        ly, hy = int(math.ceil(min(y0, y1, y2) - 0.5)), int(math.floor(max(y0, y1, y2) - 0.5))
        lx, ly, hx, hy = max(lx, 0), max(ly, 0), min(hx, W - 1), min(hy, H - 1)
        ia = 1.0 / ar
        for y in range(ly, hy + 1):
            for x in range(lx, hx + 1):
                qx, qy = x + 0.5, y + 0.5
                w1 = ((qx - x0) * (y2 - y0) - (x2 - x0) * (qy - y0)) * ia
                w2 = ((x1 - x0) * (qy - y0) - (qx - x0) * (y1 - y0)) * ia
                w0 = 1.0 - w1 - w2
                if w0 < -1e-6 or w1 < -1e-6 or w2 < -1e-6:
                    continue
                z = w0 * pz[a] + w1 * pz[b] + w2 * pz[c]
                if z > zb[y, x]:
                    zb[y, x] = z
                    for k in range(3):
                        im[y, x, k] = w0 * col[a, k] + w1 * col[b, k] + w2 * col[c, k]


def tris(q):
    return np.vstack([q[:, [0, 1, 2]], q[:, [0, 2, 3]]]).astype(np.int64)


class Camera:
    """A Blender camera as the clips give it: target, distance, azimuth,
    elevation, lens on a 36 mm square frame. The frame's unit square lands on
    (x0, y0, size) in pixels of a W x H picture."""
    def __init__(self, tg, dist, az, el, lens, x0, y0, size, W, H):
        a, e = math.radians(az), math.radians(el)
        self.d = np.array([math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)])
        self.r = np.array([math.cos(a), math.sin(a), 0.0])
        u = np.cross(self.d, self.r)
        self.u = u if u[2] > 0 else -u
        self.C = np.array(tg, float) + self.d * dist
        self.f, self.x0, self.y0, self.size, self.W, self.H = lens / 36.0, x0, y0, size, W, H

    def project(self, V):
        q = V - self.C
        z = -(q @ self.d)
        return (self.x0 + self.size * (0.5 + self.f * (q @ self.r) / z),
                self.y0 + self.size * (0.5 - self.f * (q @ self.u) / z), -z)

    def buffers(self):
        return np.full((self.H, self.W), -1e9), np.zeros((self.H, self.W, 3))


def shade(N, col, cam):
    """Clay: a soft key from the upper left of the view, a cool fill, a rim."""
    key = np.array([-0.55, 0.0, 0.0]) * 0 + (-0.55 * cam.r + 0.62 * cam.u + 0.56 * cam.d)
    key /= np.linalg.norm(key)
    k = np.clip(0.5 * (N @ key) + 0.5, 0, 1) ** 1.6
    f = np.clip(N @ cam.d, 0, 1)
    rim = (1 - f) ** 3 * np.clip(N @ cam.u + 0.3, 0, 1)
    c = np.asarray(col, float)
    return np.clip(c * (0.22 + 0.95 * k + 0.12 * f)[:, None] + 0.10 * rim[:, None] * np.array([0.8, 0.85, 1.0]), 0, 1)


# -------------------------------------------------------------------- him
def _latest(pat):
    fs = glob.glob(os.path.join(K.CACHE, pat))
    if not fs:
        raise FileNotFoundError(pat)
    return max(fs, key=os.path.getmtime)


def _load(path, smaller=1):
    z = np.load(path)
    return z['v'].astype(np.float32), tris(z['q']), z['n'].astype(np.float32)


def hand_file(kind):
    """The hand's mesh on disk; a hand that isn't there yet is meshed here."""
    if kind in ('fist', 'open'):
        best = None
        pre = 'hands_open_0.0024_a_' if kind == 'open' else 'hands_0.0024_a_'
        for f in sorted(glob.glob(os.path.join(K.CACHE, pre + '*.npz'))):
            e = float(np.abs(K._hand_fn(kind)(np.load(f)['v'][::400])).mean())
            if best is None or e < best[0]:
                best = (e, f)
        return best[1]
    import hashlib
    old, BD.HAND_POSE = BD.HAND_POSE, kind
    try:
        tag = hashlib.sha1(repr(BD.key() + BD.hand_key()).encode()).hexdigest()[:8]
        f = os.path.join(K.CACHE, f'hands_{kind}_0.0024_cpu_{tag}.npz')
        if not os.path.exists(f):
            lo, hi = BD.hand_box()
            v, q, n = S.mesh(BD.hands, lo, hi, 0.0024)
            np.savez(f, v=v, q=q, n=n)
        return f
    finally:
        BD.HAND_POSE = old


class Figure:
    def __init__(self):
        self.parts = {}                                      # name: v, tri, n, weights
        for nm, f in (('sweater_body', 'sweater_body_0.006_a_c661a2ca.npz'), ('sleeves', K.SLEEVES + '.npz'),
                      ('trousers', 'trousers_0.006_0386ff89.npz'), ('shoes', 'shoes_0.006_a_0386ff89.npz')):
            v, t, n = _load(os.path.join(K.CACHE, f))
            self.parts[nm] = (v, t, n, K._weights(RG.WEIGHTS[nm], v), COL[nm])
        v, t, n = _load(_latest('skin_0.006_a_*.npz'))
        self.parts['skin'] = (v, t, n, K._weights(RG.weights_skin, v), SKIN)
        for nm, pat, c in (('hair', 'hair_0.006_a_*.npz', HAIR), ('brows', 'brows_0.003_*.npz', HAIR),
                           ('moustache', 'moustache_0.003_*.npz', HAIR), ('goatee', 'goatee_0.004_*.npz', HAIR)):
            v, t, n = _load(_latest(pat))
            self.parts[nm] = (v, t, n, {'head': np.ones(len(v))}, c)
        # the mouth: an open grin without its teeth is a black hole
        self.mouth = {}
        for nm, fn, box, h, c in (('teeth', FG.teeth_real, FG.TEETH_REAL_BOX, 0.004, (0.90, 0.87, 0.80)), ('tongue', FG.tongue, FG.TONGUE_BOX, 0.008, (0.62, 0.22, 0.22))):
            f = os.path.join(K.CACHE, f'{nm}_{h}_cpu.npz')
            if not os.path.exists(f):
                v, q, n = S.mesh(fn, *box, h)
                np.savez(f, v=v, q=q, n=n)
            v, t, n = _load(f)
            self.parts[nm] = (v, t, n, {'head': np.ones(len(v))}, c)
            self.mouth[nm] = FC.fields(v, nm, FG.teeth_attrs(v, n) if nm == 'teeth' else None)
        self.hand = {}
        # expressions and lids, on the points they move
        self.fields, self.lid = {}, {}
        for nm in ('skin', 'brows', 'moustache', 'goatee'):
            v = self.parts[nm][0]
            self.fields[nm] = FC.fields(v)
        self.fields.update(self.mouth)
        u, ang, c = RG.blink_rotation(self.parts['skin'][0])
        side = np.where(self.parts['skin'][0][:, 0] >= 0, 1.0, -1.0)
        sl, sr = FC.squint_angles(ang, side)
        m = np.abs(ang) > 1e-5
        self.lid = (m, u[m], ang[m], c[m], sl[m], sr[m])
        # an eyeball: directions on a sphere
        th, ph = np.meshgrid(np.linspace(0, math.pi, 90), np.linspace(0, 2 * math.pi, 180, endpoint=False), indexing='ij')
        self.eye = np.stack([np.sin(th) * np.cos(ph), np.sin(th) * np.sin(ph), np.cos(th)], -1).reshape(-1, 3)
        i = np.arange(89 * 180); j = (i // 180) * 180 + (i + 1) % 180
        self.eye_t = np.vstack([np.stack([i, j, j + 180], 1), np.stack([i, j + 180, i + 180], 1)]).astype(np.int64)

    def hand_part(self, k, s):
        if (k, s) not in self.hand:                          # loaded when a frame first asks for it
            v, t, n = _load(hand_file(k))
            m = (v[:, 0] >= 0) if s == 'L' else (v[:, 0] < 0)
            idx = np.full(len(v), -1); idx[m] = np.arange(m.sum())
            tt = idx[t]; tt = tt[(tt >= 0).all(1)]
            self.hand[k, s] = (v[m], tt, n[m], K._weights(RG.weights_hand, v[m]), SKIN)
        return self.hand[k, s]

    def rest_face(self, nm, st):
        v, _, n, _, _ = self.parts[nm]
        if nm not in self.fields:
            return v, n
        face = FC.derived(st.get('face', {}))
        out = v.astype(float).copy()
        for k, f in self.fields[nm].items():
            w = float(face.get(k, 0.0))
            if abs(w) > 1e-4:
                out += w * f
        if nm == 'skin':
            m, u, ang, c, sl, sr = self.lid
            a = ang * float(st.get('blink', 0.0)) + sl * face.get('squint_L', 0.0) + sr * face.get('squint_R', 0.0)
            q = out[m] - c
            ca, sa = np.cos(a)[:, None], np.sin(a)[:, None]
            out[m] = q * ca + np.cross(u, q) * sa + u * (np.einsum('ij,ij->i', u, q) * (1 - ca[:, 0]))[:, None] + c
        return out, n

    def surfaces(self, st):
        """Every part posed: (points, triangles, normals, colours)."""
        P = pose({b: tuple(v) for b, v in st['rot'].items()}, {b: tuple(v) for b, v in st.get('loc', {}).items()})
        M = {b: P[b] @ IREST[b] for b in P}
        out = []

        def add(v, t, n, w, c):
            V, N = np.zeros((len(v), 3)), np.zeros((len(v), 3))
            for b, a in w.items():
                i = np.nonzero(a > 1e-4)[0]
                V[i] += a[i, None] * (v[i] @ M[b][:3, :3].T + M[b][:3, 3])
                N[i] += a[i, None] * (n[i] @ M[b][:3, :3].T)
            N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-6)
            out.append((V, t, N, np.broadcast_to(np.asarray(c, float), V.shape)))
        for nm, (v, t, n, w, c) in self.parts.items():
            vv, nn = self.rest_face(nm, st)
            add(vv, t, nn, w, c)
        for s in 'LR':
            kind = st.get(f'hand_{s}', 'fist')
            add(*self.hand_part(kind, s))
        H = M['head']
        for sd in (1, -1):
            c = np.array(FG.eyeball_center(sd), float)
            look = np.array([0.0, -1.0, 0.0])
            if st.get('gaze_at') is not None:
                g = np.linalg.inv(H) @ np.append(np.array(st['gaze_at'], float), 1.0)
                look = g[:3] - c
                look /= np.linalg.norm(look)
            deg = np.degrees(np.arccos(np.clip(self.eye @ look, -1, 1)))
            col = np.where((deg < FG.PUPIL_DEG)[:, None], (0.01, 0.01, 0.01),
                           np.where((deg < FG.IRIS_DEG)[:, None], (0.23, 0.12, 0.07), (0.93, 0.91, 0.89)))
            V = (self.eye * FG.EYE_R + c) @ H[:3, :3].T + H[:3, 3]
            out.append((V, self.eye_t, self.eye @ H[:3, :3].T, col))
        return out

    def draw(self, cam, st, zb=None, surf=None):
        """(rgb 0..1, depth): where depth beats `zb` (the store's) it is him."""
        z, im = cam.buffers()
        for V, t, N, c in (surf or self.surfaces(st)):
            x, y, d = cam.project(V)
            raster(x, y, d, shade(N, c, cam), t, cam.W, cam.H, z, im)
        vis = z > (zb if zb is not None else -1e8)
        return im, z, vis & (z > -1e8)


if __name__ == '__main__':                  # the hands, side by side, from four sides
    from PIL import Image
    out = sys.argv[1]
    rows = []
    for kind in ('fist', 'open', 'point'):
        v, t, n = _load(hand_file(kind))
        c = np.array(BD.hand_wrist(), float) + np.array([0.0, 0.0, -0.28])
        row = []
        for az, el in ((0, 5), (90, 5), (-90, 5), (180, 5), (40, 25), (0, -70)):
            cam = Camera(c, 6.0, az, el, 200.0, 0, 0, 380, 380, 380)
            z, im = cam.buffers()
            x, y, d = cam.project(v.astype(float))
            m = v[t[:, 0], 0] > 0
            raster(x, y, d, shade(n, np.broadcast_to(SKIN, v.shape), cam), t[m], 380, 380, z, im)
            row.append(np.where((z > -1e8)[..., None], im, 0.08))
        rows.append(np.hstack(row))
    Image.fromarray((np.vstack(rows) ** (1 / 1.6) * 255).astype(np.uint8)).save(out, quality=92)
