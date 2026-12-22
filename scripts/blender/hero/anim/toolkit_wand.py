"""'wand': his hand closed round the lens's handle, as you hold a torch you
point: the handle lies across the palm from the heel of the hand to the
index finger's knuckle and out past it, three fingers wrapped round it, the
index reaching along it, the thumb laid over the other side.

Importing this adds the shape to body.py's table and its frame to the solver.
(Move both there before Blender has to mesh it: body.py must not change while
a render that may restart is reading it.)"""
import os, sys, math, json
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import about_grips as G  # noqa: E402
import about_act_rig as B  # noqa: E402

RAD = 0.060                                            # the handle's radius, his units
BUTT, NOSE = 0.30, 0.36                                # how far it runs past the middle of the fist: heel side, index side
OBLIQUE = float(os.environ.get('WAND_OBLIQUE', 45.0))  # degrees from straight across the palm toward the fingertips
SPLAY = (4.0, 0.5, -1.5, -4.0)


class Rod:
    """A round handle in the hand's frame: a point c on its axis, its way a (out at the index side)."""
    def __init__(self, obl, c):
        o = math.radians(obl)
        self.a = np.array([0.0, -math.cos(o), -math.sin(o)]); self.c, self.r = np.array(c, float), RAD / G.SC

    def dist(self, q):
        d = np.asarray(q, float) - self.c
        return np.linalg.norm(d - (d @ self.a)[..., None] * self.a, axis=-1) - self.r


#       each finger's joints from and to (degrees): the index reaches along the handle, the others go right round it
CURL = (((10, 60), (15, 60), (15, 50)), ((40, 92), (40, 105), (30, 70)), ((40, 92), (40, 105), (30, 70)), ((40, 92), (25, 105), (25, 70)))


def wrap(s, i, splay, lim):
    """A finger round the handle: all three of its bones against it, none in it or in the palm."""
    def gaps(f):
        pts, r = G.finger(i, f, splay); out = []
        for k in range(3):
            t = np.linspace(0.25 if k == 0 else 0.0, 1, 9)[:, None]
            q = pts[k] * (1 - t) + pts[k + 1] * t; rr = r[k] * (1 - t[:, 0]) + r[k + 1] * t[:, 0]
            out.append((s.dist(q) - rr).min())
            if k:
                palm.append((G.palm_sdf(q) - rr).min())
        return out
    best = (9, None)
    for step, around in ((5.0, None), (1.0, 4.0)):
        mid = best[1]
        rng = [np.arange(a, b + 0.1, step) if around is None else np.arange(max(a, m - around), min(b, m + around) + 0.1, step) for (a, b), m in zip(lim, mid or (0, 0, 0))]
        for a in rng[0]:
            for b in rng[1]:
                for c in rng[2]:
                    palm = []; g = gaps((a, b, c))
                    cost = sum(abs(x) if x > -0.004 else 0.004 + 12 * (-0.004 - x) for x in g) + 6 * sum(max(0.0, -0.012 - x) for x in palm) - 0.00012 * (a + b + c)
                    if cost < best[0]:
                        best = (cost, (float(a), float(b), float(c)), [round(x * G.SC, 3) for x in g])
    if __name__ == '__main__':
        print('finger', i, best[1], 'to the handle', best[2])
    return best[1]


def make():
    z0 = float(os.environ.get('WAND_Z', -0.195))
    lo, hi = -0.32, 0.05                                # laid on the palm, pressed in a touch
    for _ in range(30):
        x = 0.5 * (lo + hi); s = Rod(OBLIQUE, (x, 0.0, z0))
        e = s.c + np.linspace(-0.09, 0.075, 15)[:, None] * s.a
        if G.palm_sdf(e).min() < s.r - 0.006:
            hi = x
        else:
            lo = x
    flex = tuple(wrap(s, i, SPLAY[i], CURL[i]) for i in range(4))
    # the thumb over the far side of the handle, its pad by the middle finger's tip
    base = np.array(G.R['open_thumb'][0][0], float); r = G.R['open_thumb'][1]
    w = np.array([-1.0, 0.0, 0.0]); w = w + 0.25 * np.array([0, 0, 1.0]); w -= (w @ s.a) * s.a; w /= np.linalg.norm(w)
    tip = s.c + 0.060 * s.a + (s.r + 0.90 * r[2]) * w
    a, b = 0.117, 0.092
    d = tip - base; L = min(np.linalg.norm(d), 0.98 * (a + b)); d /= np.linalg.norm(d); tip = base + L * d
    x = (a * a - b * b + L * L) / (2 * L); h = math.sqrt(max(a * a - x * x, 0.0))
    out = np.array([-1.0, -0.5, 0.2]); out -= (out @ d) * d
    mid = base + x * d + h * out / np.linalg.norm(out)
    q4 = lambda v: tuple(round(float(c), 4) for c in v)
    n = np.array([1.0, 0, 0])                           # the back of the hand
    return dict(flex=flex, splay=SPLAY, thumb=((q4(base), q4(mid), q4(tip)), tuple(r))), dict(c=q4(s.c), u=q4(np.cross(s.a, n)), n=q4(n), v=q4(s.a)), s


FIT = os.path.join(HERE, 'toolkit_wand.json')          # fitting takes a minute: kept
if __name__ == '__main__' and '--fit' in sys.argv:
    sys.argv.remove('--fit')
    TABLE, FRAME, ROD = make()
    json.dump(dict(table=TABLE, frame=FRAME), open(FIT, 'w'))
tup = lambda q: tuple(tup(x) for x in q) if isinstance(q, (list, tuple)) else q
_f = json.load(open(FIT))
TABLE, FRAME = {k: tup(v) for k, v in _f['table'].items()}, _f['frame']
ROD = Rod(OBLIQUE, FRAME['c'])
G.BD.HANDS_MORE['wand'] = TABLE
B.FRAMES['wand'] = FRAME


def handle(n=28):
    """The handle's surface along +v from the middle of the fist: (points, normals, triangles, colours), axis +z."""
    prof = [(0.0, -BUTT - 0.03), (0.050, -BUTT - 0.03), (0.066, -BUTT), (0.066, -BUTT + 0.05), (RAD, -BUTT + 0.06), (RAD, NOSE - 0.13), (0.070, NOSE - 0.12), (0.070, NOSE - 0.02), (0.058, NOSE), (0.0, NOSE)]
    V, N, F, C = [], [], [], []; t = np.linspace(0, 2 * math.pi, n, endpoint=False)
    for (a, p), (b, q) in zip(prof[:-1], prof[1:]):
        k = sum(len(x) for x in V); nr, nz = (q - p), -(b - a); L = math.hypot(nr, nz) or 1
        dark = p >= -BUTT + 0.05 and q <= NOSE - 0.12
        for r, z in ((a, p), (b, q)):
            V.append(np.stack([r * np.cos(t), r * np.sin(t), np.full(n, z)], 1)); N.append(np.stack([nr / L * np.cos(t), nr / L * np.sin(t), np.full(n, nz / L)], 1))
            C.append(np.broadcast_to((0.030, 0.030, 0.036) if dark else (0.42, 0.42, 0.46), (n, 3)))
        i = np.arange(n); j = (i + 1) % n
        F += [np.stack([k + i, k + j, k + n + j], 1), np.stack([k + i, k + n + j, k + n + i], 1)]
    return np.vstack(V), np.vstack(N), np.vstack(F).astype(np.int64), np.vstack(C)


# The lens at its end, the page's own (src/sections/toolkit-cameo.js): a wide
# reading glass, so that a whole tool is in it. Half sizes outside, and how
# far its middle is from the middle of his fist with the tubes pushed in.
LENS = (1.56, 0.65)
REACH0 = NOSE + 0.10 + LENS[1]


def in_rest(part):
    """The handle in his right hand, in the rest pose: carried by hand.R like skin."""
    v, n, f, c = part
    ax, o, a = np.array(FRAME['u'], float), np.array(FRAME['n'], float), np.array(FRAME['v'], float)
    M = np.stack([ax, o, a], 1)
    q = v / G.SC @ M.T + np.array(FRAME['c'], float)
    return B._rest(q, 'R', True), B._rest(n @ M.T, 'R'), f, c


if __name__ == '__main__':                              # python toolkit_wand.py [--fit] [preview.jpg]: the hand and the handle from six sides
    print(TABLE); print(FRAME)
    if len(sys.argv) > 1:
        from cpu_view import raster, shade, tris, Camera, SKIN
        from PIL import Image
        BD = G.BD; BD.HAND_POSE = 'wand'
        v, q, n = G.S.mesh(lambda p: BD._hands_relaxed(np.asarray(p, np.float32)), (-0.34, -0.30, -0.52), (0.14, 0.22, 0.10), 0.005); BD.HAND_POSE = 'fist'
        hv, hn, hf, hc = handle(); k = G.SC
        a = ROD.a; e1 = np.array([1.0, 0, 0]); e2 = np.cross(a, e1); M = np.stack([e1, e2, a], 1)
        hv = hv / k @ M.T + ROD.c; hn = hn @ M.T
        row = []
        for az, el in ((90, 0), (-90, 0), (0, 0), (180, 0), (-50, 15), (130, 20)):
            cam = Camera(np.array([-0.06, -0.03, -0.2]), 6.0, az, el, 330.0, 0, 0, 400, 400, 400); z, im = cam.buffers()
            x, y, d = cam.project(v.astype(float)); raster(x, y, d, shade(n.astype(float), np.broadcast_to(SKIN, v.shape), cam), tris(q), 400, 400, z, im)
            x, y, d = cam.project(hv); raster(x, y, d, shade(hn, hc, cam), hf, 400, 400, z, im)
            row.append(np.where((z > -1e8)[..., None], im, 0.08))
        Image.fromarray((np.hstack(row) ** (1 / 1.6) * 255).astype(np.uint8)).save(sys.argv[1], quality=92)
