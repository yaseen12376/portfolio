"""'mug': his hand on a mug's handle, as the user asked (2026-12-19): the D's
upright in his closed fingers, all four through the loop, the thumb down on
top of it, the mug itself standing clear of his knuckles on the palm's side.

The D is made from the fingers out: as tall inside as four fingers, as deep as
one is thick, and the mug to match. Fitted like the Toolkit's handle
(toolkit_wand.py): every finger closed until it touches, none in the mug.

Importing this adds the shape to body.py's table and its frame to the solver
(the frame's middle is the mug's own, its way up the index side). body.py
itself must not change while a render that may restart is reading it.

usage: python exp_mug.py [--fit] [preview.jpg]"""
import os, sys, math, json
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import toolkit_wand as WD  # noqa: E402
G, B = WD.G, WD.B

# in the hand's frame (palm toward -x, fingers -z, index side -y; units of 1 / SC)
BAR = 0.023                                            # the handle's thickness (radius)
TOP, BOT = -0.162, 0.150                               # the middles of its upper and lower arms
BEND = 0.055                                           # how round its corners are
ROOM = 0.082                                           # between the upright and the mug: a finger's thickness and a little
RAD, LOW, HIGH = 0.185, 0.255, 0.265                   # the mug, his units: its radius, how far it runs under and over the handle's middle
SPLAY = (3.0, 1.0, -1.0, -3.0)
CURL = (((35, 90), (50, 105), (10, 70)),) * 4


class Handle:
    """The D and the mug's wall in the hand's frame: the upright's middle at (x, 0, z)."""
    def __init__(self, x, z):
        self.x, self.z = x, z
        self.wall = x - BAR - ROOM
        self.axis = self.wall - RAD / G.SC              # the mug's own middle line
        t = np.linspace(0, 0.5 * math.pi, 9)
        arm = np.linspace(self.wall - 0.02, x - BEND, 8)
        up = [(a, TOP) for a in arm] + [(x - BEND + BEND * math.sin(q), TOP + BEND - BEND * math.cos(q)) for q in t[1:]]
        dn = [(a, BOT) for a in arm] + [(x - BEND + BEND * math.sin(q), BOT - BEND + BEND * math.cos(q)) for q in t[1:]]
        bar = [(x, y) for y in np.linspace(TOP + BEND, BOT - BEND, 10)[1:-1]]
        self.path = np.array([(a, y, z) for a, y in up + bar + dn[::-1]])

    def dist(self, q):
        """Points' distance to the handle's surface."""
        q = np.atleast_2d(np.asarray(q, float)); a, b = self.path[:-1], self.path[1:]; u = b - a
        t = np.clip(np.einsum('nkj,kj->nk', q[:, None] - a, u) / np.einsum('kj,kj->k', u, u), 0, 1)
        return np.linalg.norm(q[:, None] - a - t[..., None] * u, axis=2).min(1) - BAR

    def body(self, q):
        """Points' distance to the mug itself."""
        q = np.atleast_2d(np.asarray(q, float))
        return np.hypot(q[:, 0] - self.axis, q[:, 2] - self.z) - RAD / G.SC


def bones(i, f, n=9):
    pts, r = G.finger(i, f, SPLAY[i]); out = []
    for k in range(3):
        t = np.linspace(0.25 if k == 0 else 0.0, 1, n)[:, None]
        out.append((pts[k] * (1 - t) + pts[k + 1] * t, r[k] * (1 - t[:, 0]) + r[k + 1] * t[:, 0]))
    return out


def wrap(h, i):
    def cost(f):
        c = -0.00010 * sum(f)
        for k, (q, r) in enumerate(bones(i, f, 7)):
            g = (h.dist(q) - r).min()
            c += (1.0, 1.0, 0.5)[k] * abs(g) if g > -0.004 else 0.004 + 14 * (-0.004 - g)
            c += 14 * max(0.0, 0.001 - (h.body(q) - r).min())
            if k:
                c += 6 * max(0.0, -0.014 - (G.palm_sdf(q) - r).min())
        return c
    best = (9, None)
    for step, around in ((8.0, None), (2.0, 6.0), (0.5, 1.5)):
        mid = best[1]
        rng = [np.arange(a, b + 0.1, step) if around is None else np.arange(max(a, m - around), min(b, m + around) + 0.1, step) for (a, b), m in zip(CURL[i], mid or (0, 0, 0))]
        for a in rng[0]:
            for b in rng[1]:
                for c in rng[2]:
                    v = cost((a, b, c))
                    if v < best[0]:
                        best = (v, (float(a), float(b), float(c)))
    g = [(round(float((h.dist(q) - r).min()) * G.SC, 3), round(float((h.body(q) - r).min()) * G.SC, 3)) for q, r in bones(i, best[1])]
    print('finger', i, best[1], '(to the handle, to the mug)', g, flush=True)
    return best


def thumb(h):
    """Down on top of the D, its pad on the upper arm."""
    base = np.array(G.R['open_thumb'][0][0], float); r = G.R['open_thumb'][1]
    a, b = 0.117, 0.092
    best = None
    for x in np.linspace(h.wall + 0.030, h.x + 0.01, 9):
        for dz in (-0.02, -0.01, 0.0, 0.01, 0.02):
            tip = np.array([x, TOP - math.sqrt(max((BAR + 0.92 * r[2]) ** 2 - dz * dz, 0)), h.z + dz])
            d = tip - base; L = np.linalg.norm(d)
            if L > 0.985 * (a + b) or L < abs(a - b) + 0.01:
                continue
            d /= L; s = (a * a - b * b + L * L) / (2 * L); hh = math.sqrt(max(a * a - s * s, 0.0))
            e1 = np.cross(d, [0, 1.0, 0]); e1 /= np.linalg.norm(e1); e2 = np.cross(d, e1)
            for t in np.radians(np.arange(0, 360, 10.0)):
                mid = base + s * d + hh * (math.cos(t) * e1 + math.sin(t) * e2)
                q = np.vstack([base + (mid - base) * u for u in np.linspace(0.35, 1, 6)] + [mid + (tip - mid) * u for u in np.linspace(0, 1, 6)])
                rr = np.concatenate([np.linspace(r[0], r[1], 6), np.linspace(r[1], r[2], 6)])
                g, w = h.dist(q) - rr, h.body(q) - rr
                fi = min((np.linalg.norm(q[:, None] - p[None], axis=2) - rr[:, None] - pr[None]).min() for p, pr in h.fingers[0])      # off the index finger
                # its knuckle up and outward, the last bone laid along the arm
                last = (tip - mid) / np.linalg.norm(tip - mid)
                c = 10 * np.maximum(0.0, -g - 0.004).sum() + 10 * np.maximum(0.0, -w).sum() + 8 * max(0.0, -0.006 - fi) + 0.05 * (1 + last @ np.array([1.0, 0, 0])) + 0.25 * max(0.0, mid[1] + 0.15) + 0.4 * max(0, -0.195 - mid[1]) + 0.2 * abs(x - h.x + 0.05)
                if best is None or c < best[0]:
                    best = (c, mid, tip, (round(float(x), 3), dz, round(float(g[-1]), 4), round(float(fi), 4)))
    print('thumb', round(best[0], 4), best[3], flush=True)
    return base, best[1], best[2], r


def make():
    best = None
    for z in ([float(os.environ['MUG_Z'])] if 'MUG_Z' in os.environ else [-0.205]):
        lo, hi = -0.30, 0.05                            # the upright laid where the fingers meet the palm, pressed in a touch
        for _ in range(30):
            x = 0.5 * (lo + hi)
            e = np.stack([np.full(15, x), np.linspace(-0.08, 0.07, 15), np.full(15, z)], 1)
            if G.palm_sdf(e).min() < BAR - 0.005:
                hi = x
            else:
                lo = x
        h = Handle(x, z); f = [wrap(h, i) for i in range(4)]
        c = sum(q[0] for q in f); print('z', z, 'x', round(x, 4), 'cost', round(c, 4), flush=True)
        if best is None or c < best[0]:
            best = (c, h, tuple(q[1] for q in f))
    _, h, flex = best
    h.fingers = {i: bones(i, flex[i]) for i in range(4)}
    base, mid, tip, r = thumb(h)
    q4 = lambda v: tuple(round(float(c), 4) for c in v)
    n, v = np.array([1.0, 0, 0]), np.array([0, -1.0, 0])      # the back of the hand; the mug's way up
    return dict(flex=flex, splay=SPLAY, thumb=((q4(base), q4(mid), q4(tip)), tuple(r))), dict(c=q4((h.axis, 0, h.z)), u=q4(np.cross(v, n)), n=q4(n), v=q4(v)), (h.x, h.z)


FIT = os.path.join(HERE, 'exp_mug.json')
if __name__ == '__main__' and '--fit' in sys.argv:
    sys.argv.remove('--fit')
    TABLE, FRAME, AT = make()
    json.dump(dict(table=TABLE, frame=FRAME, at=AT), open(FIT, 'w'))
_f = json.load(open(FIT))
TABLE, FRAME, D = {k: WD.tup(v) for k, v in _f['table'].items()}, _f['frame'], Handle(*_f['at'])
G.BD.HANDS_MORE['mug'] = TABLE
B.FRAMES['mug'] = FRAME
WARM, COFFEE = (0.80, 0.77, 0.72), (0.055, 0.028, 0.014)


def lathe(prof, cols, n=44):
    V, N, F, C = [], [], [], []; t = np.linspace(0, 2 * math.pi, n, endpoint=False)
    for (a, p), (b, q), c in zip(prof[:-1], prof[1:], cols):
        k = sum(len(x) for x in V); nr, nz = (q - p), -(b - a); L = math.hypot(nr, nz) or 1
        for r, z in ((a, p), (b, q)):
            V.append(np.stack([r * np.cos(t), r * np.sin(t), np.full(n, z)], 1)); N.append(np.stack([nr / L * np.cos(t), nr / L * np.sin(t), np.full(n, nz / L)], 1))
            C.append(np.broadcast_to(c, (n, 3)))
        i = np.arange(n); j = (i + 1) % n
        F += [np.stack([k + i, k + j, k + n + j], 1), np.stack([k + i, k + n + j, k + n + i], 1)]
    return np.vstack(V), np.vstack(N), np.vstack(F).astype(np.int64), np.vstack(C)


def mug():
    """The mug round +z from its own middle, its handle toward +y: (points, normals, triangles, colours), his units."""
    R = RAD
    prof = [(0.0, -LOW), (R - 0.035, -LOW), (R - 0.008, -LOW + 0.010), (R, -LOW + 0.04), (R, HIGH - 0.012), (R - 0.010, HIGH), (R - 0.022, HIGH), (R - 0.028, HIGH - 0.05), (0.0, HIGH - 0.05)]
    v, n, f, c = lathe(prof, [WARM] * 7 + [COFFEE])
    p = D.path; ctr = np.stack([np.zeros(len(p)), (p[:, 0] - D.axis) * G.SC, -p[:, 1] * G.SC], 1)
    tan = np.gradient(ctr, axis=0); tan /= np.linalg.norm(tan, axis=1, keepdims=True)
    e1 = np.broadcast_to([1.0, 0, 0], tan.shape); e2 = np.cross(tan, e1)
    k, m = 12, len(ctr); a = np.linspace(0, 2 * math.pi, k, endpoint=False)
    nn = np.cos(a)[None, :, None] * e1[:, None] + np.sin(a)[None, :, None] * e2[:, None]
    vv = ctr[:, None] + BAR * G.SC * nn
    i, j = np.meshgrid(np.arange(m - 1), np.arange(k), indexing='ij'); o = len(v); q = lambda a, b: o + a * k + b % k
    ff = np.concatenate([np.stack([q(i, j), q(i, j + 1), q(i + 1, j + 1)], -1).reshape(-1, 3), np.stack([q(i, j), q(i + 1, j + 1), q(i + 1, j)], -1).reshape(-1, 3)])
    return np.vstack([v, vv.reshape(-1, 3)]), np.vstack([n, nn.reshape(-1, 3)]), np.vstack([f, ff]).astype(np.int64), np.vstack([c, np.broadcast_to(WARM, (m * k, 3))])


def in_rest(part, s='R'):
    """The mug in his hand, in the rest pose: carried by the hand like skin."""
    v, n, f, c = part
    M = np.stack([np.array(FRAME[k], float) for k in 'unv'], 1)
    q = v / G.SC @ M.T + np.array(FRAME['c'], float)
    return B._rest(q, s, True), B._rest(n @ M.T, s), f, c


if __name__ == '__main__':
    print(TABLE); print(FRAME)
    if len(sys.argv) > 1:
        from cpu_view import raster, shade, tris, Camera, SKIN
        from PIL import Image
        BD = G.BD; BD.HAND_POSE = 'mug'
        v, q, n = G.S.mesh(lambda p: BD._hands_relaxed(np.asarray(p, np.float32)), (-0.44, -0.34, -0.52), (0.14, 0.22, 0.10), 0.005); BD.HAND_POSE = 'fist'
        hv, hn, hf, hc = mug(); M = np.stack([np.array(FRAME[k], float) for k in 'unv'], 1)
        hv = hv / G.SC @ M.T + np.array(FRAME['c']); hn = hn @ M.T
        row = []
        # the index side up, as he holds it: from the fingers' side (the viewer's), the mug's, the back of the hand, the wrist, and from above
        for az, el in ((0, 0), (-90, 0), (90, 0), (180, 0), (-35, 25), (0, 70)):
            R = np.array([[-1.0, 0, 0], [0, 0, 1.0], [0, -1.0, 0]])      # hand frame to a room with the index side up, the fingers toward the viewer
            cam = Camera(R @ np.array([-0.17, 0.0, -0.2]), 6.0, az, el, 230.0, 0, 0, 400, 400, 400); z, im = cam.buffers()
            x, y, d = cam.project(v.astype(float) @ R.T); raster(x, y, d, shade(n.astype(float) @ R.T, np.broadcast_to(SKIN, v.shape), cam), tris(q), 400, 400, z, im)
            x, y, d = cam.project(hv @ R.T); raster(x, y, d, shade(hn @ R.T, hc, cam), hf, 400, 400, z, im)
            row.append(np.where((z > -1e8)[..., None], im, 0.08))
        Image.fromarray((np.vstack([np.hstack(row[:3]), np.hstack(row[3:])]) ** (1 / 1.6) * 255).astype(np.uint8)).save(sys.argv[1], quality=92)
