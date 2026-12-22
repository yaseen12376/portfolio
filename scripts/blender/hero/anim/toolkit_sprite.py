"""One Toolkit pose as the page will have it: him alone on clear film, clay
(cpu_view.py), cut off where the line hides him; and where his fingers hold
the lens's handle, and which way it points, for the page to hang the lens by."""
import os, sys, math
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from cpu_view import Figure, Camera  # noqa: E402
import toolkit_rig as T  # noqa: E402
from rigfk import pose, REST  # noqa: E402

DIST, LENS = 17.5, 100.0
BOX = (-2.45, 3.55, 4.65, 5.65)                        # units: left, top (over the line), width, height


def hold_of(rot, loc):
    """The handle's nose in the world, where the tubes come out, and the way it points."""
    P = pose(rot, loc); at, d = T.wand_of(P, T.joints_posed(P))
    return at + T.WAND.NOSE * d, d


class Sprite:
    def __init__(self, px=132.0, ss=2):
        self.px, self.ss = px, ss
        self.W, self.H = round(BOX[2] * px * ss), round(BOX[3] * px * ss)
        size = px * ss * DIST / (LENS / 36.0)
        self.cam = Camera((0.0, 0.0, T.ZS), DIST, 0.0, 0.0, LENS, -BOX[0] * px * ss - size / 2, BOX[1] * px * ss - size / 2, size, self.W, self.H)
        self.fig = Figure(); self.fig.parts.pop('shoes')   # his feet are never seen
        v, n, t, c = T.WAND.in_rest(T.WAND.handle())
        self.fig.parts['wand'] = (v, t, n, {'hand.R': np.ones(len(v))}, c)

    def unit(self, X):
        """World points on the page: units right of his place, units below the line."""
        x, y, _ = self.cam.project(np.atleast_2d(X))
        s = self.px * self.ss
        return np.stack([x / s + BOX[0], y / s - BOX[1]], 1)

    def draw(self, st):
        rgb, z, him = self.fig.draw(self.cam, st)
        line = BOX[1] * self.px * self.ss
        him = him & ~((np.mgrid[0:self.H, 0:self.W][0] + 0.5 > line) & (self.cam.C[1] - z > 0.0))
        a = him.astype(float)
        c = np.where(him[..., None], rgb ** (1 / 1.6), 0.0)
        k = self.ss
        f = lambda q: q[:self.H // k * k, :self.W // k * k].reshape(self.H // k, k, self.W // k, k, -1).mean((1, 3))
        a, c = f(a), f(c)
        c = c / np.maximum(a, 1e-6)
        return Image.fromarray((np.clip(np.dstack([c, a]), 0, 1) * 255 + 0.5).astype(np.uint8), 'RGBA')

    def anchor(self, st):
        at, d = hold_of({b: tuple(v) for b, v in st['rot'].items()}, {b: tuple(v) for b, v in st['loc'].items()})
        p = self.unit(np.array([at, at + 0.5 * d]))
        v = p[1] - p[0]
        w = []
        if 'w0' in st:                                   # the glass tips with his hand: its width as seen too
            M = (pose(st['rot'], st['loc'])['hand.R'] @ np.linalg.inv(T.REST['hand.R']))[:3, :3] @ np.array(st['w0']); c = at + T.WAND.LENS[1] * d
            q = self.unit(np.array([c - 0.5 * M, c + 0.5 * M])); w = [round(float(x), 4) for x in q[1] - q[0]]
        return [round(float(p[0][0]), 4), round(float(p[0][1]), 4), round(math.degrees(math.atan2(v[0], v[1])), 2), round(float(2 * np.hypot(*v)), 4), *w]   # the nose: x, y down; the way it points, degrees from straight down (+ to the right); a unit along it, as seen


def lens_on(im, an, px, ext=0.0):
    """For judging: the tubes and the lens drawn flat from the handle's nose."""
    from PIL import ImageDraw
    S = 3; big = Image.new('RGBA', (im.width * S, im.height * S)); d = ImageDraw.Draw(big); u = px * S
    a = math.radians(an[2]); D = np.array([math.sin(a), math.cos(a)]); N = np.array([D[1], -D[0]])
    o = np.array([(an[0] - BOX[0]) * u, (an[1] + BOX[1]) * u]); hw, hh = T.WAND.LENS; L = (0.10 + ext) * an[3]
    d.line([tuple(o - 0.05 * u * D), tuple(o + L * u * D)], fill=(150, 152, 162, 255), width=round(0.08 * u))
    if len(an) > 4:
        U, e, V = np.linalg.svd(np.array([an[4:6], D * min(1.0, an[3])]).T); G = U @ np.diag(np.maximum(e, 0.1)) @ V; N, D = G[:, 0], G[:, 1]
        c = o + L * u * np.array([math.sin(a), math.cos(a)]) + hh * u * D
    else:
        c = o + (L + hh) * u * D
    t = np.linspace(0, 2 * math.pi, 120)
    for k, col in ((1.0, (70, 70, 80, 255)), (None, (14, 14, 18, 255))):
        w, h = (hw, hh) if k else (hw - 0.085, hh - 0.085); e = 2 / 4.5
        q = [tuple(c + u * (w * np.sign(math.cos(x)) * abs(math.cos(x)) ** e * N + h * np.sign(math.sin(x)) * abs(math.sin(x)) ** e * D)) for x in t]
        d.polygon(q, fill=col)
    out = big.resize(im.size, Image.LANCZOS); out.alpha_composite(im)
    return out


if __name__ == '__main__':                             # python toolkit_sprite.py <out.jpg> <keys.json>... : side by side on black, the line drawn
    import json
    from PIL import ImageDraw
    sp = Sprite(88.0); ims = []
    for f in sys.argv[2:]:
        for k in json.load(open(f))['keys']:
            an = sp.anchor(k); im = lens_on(sp.draw(k), an, 88.0)
            bg = Image.new('RGBA', im.size, (9, 9, 11, 255)); dr = ImageDraw.Draw(bg); y = BOX[1] * 88
            dr.line([0, y, im.width, y], fill=(60, 60, 70, 255))
            for r in range(8):
                dr.line([0, y + 87 + 48.4 * r, 40, y + 87 + 48.4 * r], fill=(120, 100, 220, 255))
            bg.alpha_composite(im); ImageDraw.Draw(bg).text((8, 8), f"{k['name']} {an}", fill=(235, 225, 120)); ims.append(bg.convert('RGB'))
    n = min(len(ims), 5); w, h = ims[0].size; sh = Image.new('RGB', (n * w, -(-len(ims) // n) * h))
    for i, im in enumerate(ims):
        sh.paste(im, (i % n * w, i // n * h))
    sh.save(sys.argv[1], quality=92)
