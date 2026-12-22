"""Frames of the Toolkit poses drawn over the real page (cpu_view.py, clay),
the lens with them: a ring in his right hand whose glass enlarges whatever is
behind it, the page's own buttons or his own eye.

usage: python toolkit_on_page.py <keys.json> <out.jpg> [names] [--plate png --x 1207 --line 378 --unit 95 --dpr 2] [--crop x,y,w,h] [--cols 3] [--bare 1]
--x, --line: where his head's middle and the line are, page px; --unit: px to one of his units."""
import os, sys, json, math
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import map_coordinates, gaussian_filter
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from cpu_view import Figure, Camera, raster, shade  # noqa: E402
import toolkit_rig as T  # noqa: E402
DIST, LENS = 17.5, 100.0
ZOOM_PAGE, ZOOM_HIM = 1.5, 2.0


def ring():
    """The lens's barrel: a ring with a lip, its axis along +y (away from the viewer)."""
    prof = [(T.GLASS_R, -0.05), (T.GLASS_R + 0.02, -0.065), (T.LENS_R - 0.02, -0.065), (T.LENS_R, -0.045), (T.LENS_R, 0.05), (T.LENS_R - 0.03, 0.07),
            (T.LENS_R - 0.03, 0.20), (T.GLASS_R, 0.20), (T.GLASS_R, -0.05)]
    n, V, N, F = 96, [], [], []
    for (a, b), (c, d) in zip(prof[:-1], prof[1:]):
        t = np.linspace(0, 2 * math.pi, n, endpoint=False)
        base = sum(len(x) for x in V)
        nr, ny = (d - b), -(c - a)
        for r, y in ((a, b), (c, d)):
            V.append(np.stack([r * np.sin(t), np.full(n, y), r * np.cos(t)], 1))
            q = np.stack([nr * np.sin(t), np.full(n, ny), nr * np.cos(t)], 1)
            N.append(q / max(math.hypot(nr, ny), 1e-9))
        i = np.arange(n); k = (i + 1) % n
        F += [np.stack([base + i, base + k, base + n + k], 1), np.stack([base + i, base + n + k, base + n + i], 1)]
    return np.vstack(V), np.vstack(N), np.vstack(F).astype(np.int64)


RING = ring()


def lens_frame(lens):
    C, nrm, _ = lens
    n = T.A.unit(np.asarray(nrm, float))                                     # toward the viewer
    up = np.array([0, 0, 1.0]); up = T.A.unit(up - (up @ n) * n)
    return np.array([C[0], C[1], T.ZS + C[2]]), np.stack([np.cross(-n, up), -n, up], 1)


class Page:
    def __init__(self, plate, x, line, unit, dpr, crop, px, fig=None):
        im = Image.open(plate).convert('RGB') if plate else None
        cx, cy, cw, ch = crop
        self.W, self.H, self.px, self.crop = round(cw * px), round(ch * px), px, crop
        self.dpr = dpr
        self.bg = np.full((self.H, self.W, 3), 0.035)
        if im:
            self.plate(im)
        size = unit * DIST / (LENS / 36.0) * px
        self.cam = Camera((0.0, 0.0, T.ZS), DIST, 0.0, 0.0, LENS, (x - cx) * px - size / 2, (line - cy) * px - size / 2, size, self.W, self.H)
        self.fig = fig or Figure()
        self.unit = unit * px

    def plate(self, im):
        im = Image.open(im).convert('RGB') if isinstance(im, str) else im
        cx, cy, cw, ch = self.crop
        self.bg = np.asarray(im.crop([round(v * self.dpr) for v in (cx, cy, cx + cw, cy + ch)]).resize((self.W, self.H), Image.LANCZOS)).astype(float) / 255

    def draw(self, st, live=False):
        """live: the plate already shows the page enlarged where the glass is."""
        cam, lens = self.cam, st.get('lens')
        rgb, z, him = self.fig.draw(cam, st)
        line = cam.project(np.array([[0.0, 0.0, T.ZS]]))[1][0]                # behind the rail and under the line: not seen
        him = him & ~((np.mgrid[0:self.H, 0:self.W][0] + 0.5 > line) & (cam.C[1] - z > 0.0))
        z = np.where(him, z, -1e9)
        out = np.where(him[..., None], rgb ** (1 / 1.6), self.bg)
        if not lens:
            return out
        C, M = lens_frame(lens)
        V, N, F = RING
        zr, imr = cam.buffers()
        x, y, d = cam.project(V @ M.T + C)
        nn = N @ M.T
        raster(x, y, d, shade(np.where((nn @ cam.d > 0)[:, None], nn, nn), np.broadcast_to((0.085, 0.085, 0.10), V.shape), cam), F, self.W, self.H, zr, imr)
        c2 = [float(q[0]) for q in cam.project(C[None])]
        yy, xx = np.mgrid[0:self.H, 0:self.W] + 0.5
        # the glass: its disk, seen a little from the side
        rx = T.GLASS_R * self.unit * DIST / -c2[2] * np.array([np.linalg.norm([M[:, 0] @ cam.r, M[:, 0] @ cam.u]), np.linalg.norm([M[:, 2] @ cam.r, M[:, 2] @ cam.u])])
        q = np.hypot((xx - c2[0]) / rx[0], (yy - c2[1]) / rx[1])
        front = him & (z > c2[2] + 0.02)                                     # fingers on the viewer's side of the glass
        zoom = ZOOM_HIM if (him & (q < 0.5) & ~front).sum() > 0.4 * (q < 0.5).sum() else ZOOM_PAGE
        behind = out
        if front.any():                                                     # the page and he as they are without those fingers
            g = np.where(front[..., None], self.bg, out); behind = g
        k = zoom * (1 - 0.16 * np.clip(q, 0, 1) ** 4)                        # flatter toward the rim, as glass does
        sx, sy = c2[0] + (xx - c2[0]) / k - 0.5, c2[1] + (yy - c2[1]) / k - 0.5
        if live and zoom == ZOOM_PAGE:
            sx, sy = xx - 0.5, yy - 0.5
        big = np.stack([map_coordinates(behind[..., i], [sy, sx], order=1, mode='nearest') for i in range(3)], -1)
        tint = np.array([0.80, 0.78, 1.0])
        big = big * (1.0 - 0.18 * np.clip(q, 0, 1)[..., None] ** 3) + 0.045 * tint * (0.4 + np.clip(q, 0, 1)[..., None] ** 2)
        gl = np.exp(-(((xx - c2[0]) / rx[0] + 0.45) ** 2 / 0.05 + ((yy - c2[1]) / rx[1] + 0.55) ** 2 / 0.02))
        big += 0.30 * gl[..., None] * tint
        a = np.clip((1.0 - q) * rx[0] + 0.5, 0, 1)[..., None]
        out = np.where(front[..., None], out, out * (1 - a) + np.clip(big, 0, 1) * a)
        rv = (zr > -1e8) & (~him | (zr > z))
        return np.where(rv[..., None], imr ** (1 / 1.6), out)


def picture(a):
    return Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))


def main():
    o = dict(plate='', x=1220.0, line=378.0, unit=88.0, dpr=2.0, crop='928,60,400,460', cols=3, px=2.0)
    args, it = [], iter(sys.argv[1:])
    for a in it:
        if a.startswith('--'):
            o[a[2:]] = next(it)
        else:
            args.append(a)
    keys = json.load(open(args[0]))['keys']
    if len(args) > 2:
        keys = [k for n in args[2].split(',') for k in keys if k['name'] == n]
    p = Page(o['plate'], float(o['x']), float(o['line']), float(o['unit']), float(o['dpr']), [float(v) for v in o['crop'].split(',')], float(o['px']))
    ims = [picture(p.draw(k)) for k in keys]
    c = min(int(o['cols']), len(ims)); W, H = ims[0].size
    sheet = Image.new('RGB', (c * W, -(-len(ims) // c) * H))
    for i, (im, k) in enumerate(zip(ims, keys)):
        ImageDraw.Draw(im).text((12, 10), k['name'], fill=(235, 225, 120))
        sheet.paste(im, (i % c * W, i // c * H))
    sheet.save(args[1], quality=93)


if __name__ == '__main__':
    main()
