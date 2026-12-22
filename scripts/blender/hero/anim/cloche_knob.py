"""'knob': his hand on the ball on top of a glass dome, as a waiter takes a cloche (photographs of cloche service, 2026-12-22):
the palm over the top of it, the four fingers and the thumb down round its sides, their tips under its middle, the wrist easy.
Not a fist: a small ball held by the fingers, a little room between it and the palm.

The ball's middle is the frame's middle; v is the way out of the palm (the glass's way down, when his palm is right over it).
Fitted like the Toolkit's handle (toolkit_wand.py). Importing this adds the shape to body.py's table and its frame to the solver.

usage: python cloche_knob.py [--fit] [preview.jpg]"""
import os, sys, math, json
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import toolkit_wand as WD  # noqa: E402
G, B = WD.G, WD.B
JK = 3.30 * 272 / 425                                   # his units to a metre of the shelf's small jar (shelf_rig.SMALL)
RAD = 0.054 * JK                                        # the ball, his units
DOME_UNDER = 0.072 * JK                                 # from its middle down to the top of the glass under it
SPLAY = (9.0, 3.0, -4.0, -11.0)
#       each finger's joints from and to: open at the knuckles, closing at the tips
CURL = (((10, 75), (15, 90), (5, 60)),) * 4


class Ball:
    def __init__(self, c):
        self.c, self.r = np.array(c, float), RAD / G.SC

    def dist(self, q):
        return np.linalg.norm(np.asarray(q, float) - self.c, axis=-1) - self.r


def bones(i, f, n=9):
    pts, r = G.finger(i, f, SPLAY[i]); out = []
    for k in range(3):
        t = np.linspace(0.25 if k == 0 else 0.0, 1, n)[:, None]
        out.append((pts[k] * (1 - t) + pts[k + 1] * t, r[k] * (1 - t[:, 0]) + r[k + 1] * t[:, 0]))
    return out


def wrap(s, i):
    """The last two bones against the ball, the tip past its middle but off the glass under it; the first bone clear."""
    def cost(f):
        c = 0.0
        for k, (q, r) in enumerate(bones(i, f, 7)):
            g = (s.dist(q) - r).min(); w = (0.05, 0.7, 1.0)[k]
            c += w * abs(g) if g > -0.003 else 0.003 + 14 * (-0.003 - g)
            if k:
                c += 6 * max(0.0, -0.010 - (G.palm_sdf(q) - r).min())
            c += 10 * max(0.0, ((s.c[0] - q[:, 0]) + r).max() - (DOME_UNDER - 0.012) / G.SC)       # (the glass, under the ball)
        tip = bones(i, f, 3)[2][0][-1]; c += 0.10 * max(0.0, tip[0] - (s.c[0] - 0.012))             # past its middle
        return c + 0.00004 * abs(f[0] - 35) + 0.00006 * abs(f[2] - 0.6 * f[1])
    best = (9, None)
    for step, around in ((6.0, None), (2.0, 6.0), (0.5, 1.5)):
        mid = best[1]
        rng = [np.arange(a, b + 0.1, step) if around is None else np.arange(max(a, m - around), min(b, m + around) + 0.1, step) for (a, b), m in zip(CURL[i], mid or (0, 0, 0))]
        for a in rng[0]:
            for b in rng[1]:
                for c in rng[2]:
                    v = cost((a, b, c))
                    if v < best[0]:
                        best = (v, (float(a), float(b), float(c)))
    return best


def thumb(s):
    """Down the ball's near side, opposite the middle finger, its pad on it."""
    base = np.array(G.R['open_thumb'][0][0], float); r = G.R['open_thumb'][1]; a, b = 0.117, 0.092; best = None
    for az in np.radians(np.arange(-100, 60, 8.0)):       # round the ball from the wrist's side (+z) to the index side (-y)
        for el in np.radians(np.arange(-35, 20, 6.0)):    # over or under its middle (- is under)
            n = np.array([math.sin(el), math.cos(el) * math.sin(az), math.cos(el) * math.cos(az)]); tip = s.c + (s.r + 0.92 * r[2]) * n
            d = tip - base; L = np.linalg.norm(d)
            if L > 0.985 * (a + b) or L < abs(a - b) + 0.01:
                continue
            d /= L; x = (a * a - b * b + L * L) / (2 * L); h = math.sqrt(max(a * a - x * x, 0.0))
            e1 = np.cross(d, [0, 1.0, 0]); e1 /= np.linalg.norm(e1); e2 = np.cross(d, e1)
            for t in np.radians(np.arange(0, 360, 12.0)):
                mid = base + x * d + h * (math.cos(t) * e1 + math.sin(t) * e2)
                q = np.vstack([base + (mid - base) * u for u in np.linspace(0.35, 1, 6)] + [mid + (tip - mid) * u for u in np.linspace(0, 1, 6)])
                rr = np.concatenate([np.linspace(r[0], r[1], 6), np.linspace(r[1], r[2], 6)]); g = s.dist(q) - rr
                fi = min((np.linalg.norm(q[:, None] - p[None], axis=2) - rr[:, None] - pr[None]).min() for fs in s.fingers.values() for p, pr in fs)
                c = 10 * np.maximum(0.0, -g - 0.004).sum() + 8 * max(0.0, -0.002 - fi) + 0.03 * abs(el + 0.2) + 0.12 * max(0.0, mid[1] + 0.13) + 0.25 * max(0.0, mid[0] + 0.02) + 0.02 * abs(az + 0.5) + 10 * max(0.0, (s.c[0] - q[:, 0] + rr).max() - (DOME_UNDER - 0.012) / G.SC)
                if best is None or c < best[0]:
                    best = (c, mid, tip, (round(math.degrees(az)), round(math.degrees(el)), round(float(g[-1]), 4), round(float(fi), 4)))
    print('thumb', round(best[0], 4), best[3], flush=True); return base, best[1], best[2], r


def make():
    best = None
    for z in np.arange(-0.27, -0.13, 0.02):
        for off in (0.012, 0.03, 0.05):                   # how far off the palm the ball sits
            lo, hi = -0.40, 0.05
            for _ in range(30):
                x = 0.5 * (lo + hi)
                if G.palm_sdf(np.array([[x, 0.0, z]]))[0] - RAD / G.SC < off:
                    hi = x
                else:
                    lo = x
            s = Ball((x, 0.0, z)); f = [wrap(s, i) for i in range(4)]; c = sum(q[0] for q in f)
            print(f'z {z:.2f} off {off} x {x:.3f} cost {c:.4f}', [q[1] for q in f], flush=True)
            if best is None or c < best[0]:
                best = (c, s, tuple(q[1] for q in f))
    _, s, flex = best; s.fingers = {i: bones(i, flex[i]) for i in range(4)}; base, mid, tip, r = thumb(s)
    q4 = lambda v: tuple(round(float(c), 4) for c in v); n, v = np.array([0.0, 0, -1.0]), np.array([-1.0, 0, 0])      # the fingers' way; out of the palm
    return dict(flex=flex, splay=SPLAY, thumb=((q4(base), q4(mid), q4(tip)), tuple(r))), dict(c=q4(s.c), u=q4(np.cross(v, n)), n=q4(n), v=q4(v))


FIT = os.path.join(HERE, 'cloche_knob.json')
if __name__ == '__main__' and '--fit' in sys.argv:
    sys.argv.remove('--fit'); TABLE, FRAME = make(); json.dump(dict(table=TABLE, frame=FRAME), open(FIT, 'w'))
_f = json.load(open(FIT))
TABLE, FRAME = {k: WD.tup(v) for k, v in _f['table'].items()}, _f['frame']
G.BD.HANDS_MORE['knob'] = TABLE
G.BD.HAND_MIX.update({f'open_knob{i}': ('open', 'knob', i / 4) for i in (1, 2, 3)})
B.FRAMES['knob'] = FRAME


if __name__ == '__main__':
    print(TABLE); print(FRAME)
    if len(sys.argv) > 1:
        from cpu_view import raster, shade, tris, Camera, SKIN
        from PIL import Image
        BD = G.BD; BD.HAND_POSE = 'knob'
        v, q, n = G.S.mesh(lambda p: BD._hands_relaxed(np.asarray(p, np.float32)), (-0.44, -0.34, -0.52), (0.14, 0.22, 0.10), 0.005); BD.HAND_POSE = 'fist'
        t, p = np.meshgrid(np.linspace(0, math.pi, 24), np.linspace(0, 2 * math.pi, 49)); s = np.stack([np.sin(t) * np.cos(p), np.sin(t) * np.sin(p), np.cos(t)], -1).reshape(-1, 3)
        i, j = np.meshgrid(np.arange(48), np.arange(23), indexing='ij'); k = lambda a, b: a * 24 + b; hf = np.concatenate([np.stack([k(i, j), k(i + 1, j), k(i + 1, j + 1)], -1).reshape(-1, 3), np.stack([k(i, j), k(i + 1, j + 1), k(i, j + 1)], -1).reshape(-1, 3)])
        hv = np.array(FRAME['c']) + RAD / G.SC * s; hc = np.broadcast_to((0.45, 0.62, 0.95), hv.shape); row = []
        R = np.array([[0, -1.0, 0], [0, 0, 1.0], [1.0, 0, 0]])      # the palm down, the fingers toward the viewer
        for az, el in ((0, 5), (90, 5), (-90, 5), (180, 5), (40, 40), (0, -60)):
            cam = Camera(R @ np.array([-0.12, 0.0, -0.2]), 6.0, az, el, 230.0, 0, 0, 400, 400, 400); z, im = cam.buffers()
            x, y, d = cam.project(v.astype(float) @ R.T); raster(x, y, d, shade(n.astype(float) @ R.T, np.broadcast_to(SKIN, v.shape), cam), tris(q), 400, 400, z, im)
            x, y, d = cam.project(hv @ R.T); raster(x, y, d, shade(s @ R.T, hc, cam), hf, 400, 400, z, im)
            row.append(np.where((z > -1e8)[..., None], im, 0.08))
        Image.fromarray((np.clip(np.vstack([np.hstack(row[:3]), np.hstack(row[3:])]), 0, 1) ** (1 / 1.6) * 255).astype(np.uint8)).save(sys.argv[1], quality=92)
