"""Frames of him drawn over the held Work stage, where the page will put him
(cpu_view.py): the store's own depth hides what is behind it, and his shadow
falls on it from the store's key light. For sign-off before any render.

usage: python act_on_page.py <frames.json> <out.jpg|dir> [i,j,k | a-b] [--px 1.5] [--cols 3] [--crop x,y,w,h]
"""
import os, sys, json, math
import numpy as np
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from cpu_view import Figure, Camera, raster, shade  # noqa: E402
import clips as CL  # noqa: E402
from work_store import Store, DOME  # noqa: E402
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..'))
HELD = os.path.join(ROOT, 'build', 'review', 'work', 'held_line')     # the Entrance chapter, him hidden (held_line.mjs)
KEY = np.array([-0.45, -0.35, 0.82]) / np.linalg.norm([-0.45, -0.35, 0.82])     # where the store's light comes from


class Page:
    def __init__(self, crop=(560, 0, 880, 830), px=1.5):
        self.px, self.crop = px, crop
        im = Image.open(os.path.join(HELD, 'held_page.png')).convert('RGB')
        k = im.size[0] / 1440
        x, y, w, h = crop
        self.W, self.H = round(w * px), round(h * px)
        im = im.crop([round(q * k) for q in (x, y, x + w, y + h)]).resize((self.W, self.H), Image.LANCZOS)
        self.bg = np.asarray(im).astype(float) / 255
        b = json.load(open(os.path.join(HELD, 'held.json')))['box']
        self.box = b
        tg, dist, az, el, lens = CL.WORK_CAM
        self.cam = Camera(tg, dist, az, el, lens, (b['x'] - x) * px, (b['y'] - y) * px, b['width'] * px, self.W, self.H)
        self.store = Store()
        self.zb = self.depth(self.cam)
        self.fig = Figure()
        # what each store pixel is, for the shadow
        yy, xx = np.mgrid[0:self.H, 0:self.W]
        d = -self.zb
        c = self.cam
        a = (xx + 0.5 - c.x0) / c.size - 0.5
        e = 0.5 - (yy + 0.5 - c.y0) / c.size
        self.pt = c.C + (-c.d * d[..., None] + c.r * (a * d / c.f)[..., None] + c.u * (e * d / c.f)[..., None])

    def depth(self, cam):
        z, im = cam.buffers()
        # not the entrance's dome camera: it hangs 30 cm nearer than his knuckles
        # and showed as an eye stuck on his hand; his hand covers it instead
        v = self.store.v
        c = (v.reshape(-1, 3, 3).mean(1) - DOME[0])
        v = v.reshape(-1, 3, 3)[~((np.abs(c[:, :2]) < 0.075).all(1) & (c[:, 2] > -0.06))].reshape(-1, 3)
        x, y, d = cam.project(v)
        raster(x, y, d, np.zeros((len(v), 3)), np.arange(len(v)).reshape(-1, 3), cam.W, cam.H, z, im)
        return z

    def at(self, p):
        """World point -> picture pixels."""
        x, y, _ = self.cam.project(np.atleast_2d(np.asarray(p, float)))
        return np.stack([x, y], 1)

    def shadow(self, surf):
        """How much of the key light he takes from each store pixel (0..1)."""
        a = np.cross(KEY, [0, 0, 1.0]); a /= np.linalg.norm(a); b = np.cross(KEY, a)
        n, s, o = 700, 110.0, np.array([-0.6, -1.2, -3.0])
        zb, im = np.full((n, n), -1e9), np.zeros((n, n, 3))
        for V, t, N, c in surf:
            q = V - o
            raster(q @ a * s + n / 2, q @ b * s + n / 2, q @ KEY, np.zeros((len(V), 3)), t, n, n, zb, im)
        q = self.pt - o
        u, v, h = (q @ a * s + n / 2).astype(int), (q @ b * s + n / 2).astype(int), q @ KEY
        ok = (self.zb > -1e8) & (u >= 0) & (u < n) & (v >= 0) & (v < n)
        sh = np.zeros(self.zb.shape)
        sh[ok] = (zb[v[ok], u[ok]] > h[ok] + 0.02).astype(float)
        import cv2
        return cv2.GaussianBlur(sh, (0, 0), 2.2 * self.px)

    def curtain(self, z, glow=1.0):
        """The counting line raised to a curtain of light (store metres: x 2.85,
        z -0.82..0.62, to 2 m up), hidden by whatever is nearer than it."""
        c, k = self.cam, CL.WORK_K
        yy, xx = np.mgrid[0:self.H, 0:self.W]
        a, e = (xx + 0.5 - c.x0) / c.size - 0.5, 0.5 - (yy + 0.5 - c.y0) / c.size
        ray = -c.d + c.r * (a / c.f)[..., None] + c.u * (e / c.f)[..., None]
        t = (CL.work_pt((2.85, 0, 0))[0] - c.C[0]) / ray[..., 0]
        p = c.C + ray * t[..., None]
        h, s = (p[..., 2] - CL.WORK_O[2]) / k, -(p[..., 1] - CL.WORK_O[1]) / k
        on = (h > 0) & (h < 2.0) & (s > -0.82) & (s < 0.62) & (-t > np.maximum(z, self.zb) + 0.01)
        edge = np.clip(1 - np.minimum(np.abs(s + 0.82), np.abs(s - 0.62)) / 0.05, 0, 1)
        return np.where(on, (0.16 + 0.30 * np.clip(1 - h / 2.0, 0, 1) ** 1.5 + 0.45 * edge) * glow, 0.0)[..., None]

    def draw(self, st, aa=2):
        surf = self.fig.surfaces(st)
        im, z, vis = self.fig.draw(self.cam, st, self.zb, surf)
        bg = self.bg * (1 - 0.42 * self.shadow(surf)[..., None])
        # soft edges: coverage by a small blur of the mask inside his own outline
        import cv2
        m = cv2.GaussianBlur(vis.astype(float), (0, 0), 0.7)
        m = np.where(vis, np.clip(m * 1.25, 0, 1), 0)[..., None]
        o = bg * (1 - m) + (im ** (1 / 1.55)) * m
        if st.get('curtain'):
            q = self.curtain(np.where(vis, z, -1e9), st['curtain'])
            o = o * (1 - 0.6 * q) + q * np.array([0.02, 0.84, 0.63])
        return o


def picture(a):
    return Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))


_PG = None


def _worker(crop, px):
    global _PG
    import cv2
    cv2.setNumThreads(1)
    _PG = Page(crop, px)


def _one(job):
    path, st = job
    picture(_PG.draw(st)).save(path)
    return path


def film(frames, folder, crop=(560, 0, 880, 830), px=1.5, n=5):
    """Every frame to a folder of pictures, over several processes."""
    from multiprocessing import Pool
    os.makedirs(folder, exist_ok=True)
    with Pool(n, initializer=_worker, initargs=(crop, px)) as pool:
        return pool.map(_one, [(os.path.join(folder, f'p_{i:04d}.png'), f) for i, f in enumerate(frames)], 4)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    opt = {sys.argv[i][2:]: sys.argv[i + 1] for i in range(len(sys.argv) - 1) if sys.argv[i].startswith('--')}
    args = [a for a in args if a not in opt.values()]
    d = json.load(open(args[0]))
    fr = d.get('frames') or d.get('keys') or d['poses']
    pick = range(len(fr))
    if len(args) > 2:
        pick = []
        for q in args[2].split(','):
            a, _, b = q.partition('-')
            pick += list(range(int(a), int(b or a) + 1))
    crop = tuple(float(x) for x in opt['crop'].split(',')) if 'crop' in opt else (560, 0, 880, 830)
    pg = Page(crop, float(opt.get('px', 1.0)))
    ims = []
    for i in pick:
        im = picture(pg.draw(fr[i]))
        ImageDraw.Draw(im).text((8, 6), str(fr[i].get('name', i)), fill=(255, 230, 120))
        ims.append(im)
        if not args[1].endswith('.jpg'):
            os.makedirs(args[1], exist_ok=True)
            im.save(os.path.join(args[1], f'p_{i:04d}.png'))
    if args[1].endswith('.jpg'):
        n = min(int(opt.get('cols', 3)), len(ims))
        w, h = ims[0].size
        sh = Image.new('RGB', (w * n, h * math.ceil(len(ims) / n)), (12, 12, 14))
        for k, im in enumerate(ims):
            sh.paste(im, (w * (k % n), h * (k // n)))
        sh.save(args[1], quality=90)


if __name__ == '__main__':
    main()
