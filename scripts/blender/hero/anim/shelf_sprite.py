"""One pose beside the jars as the page will have it: him alone on clear film,
clay (cpu_view.py), by the jars' own camera.

usage: python shelf_sprite.py <out.jpg> <keys.json> [name,name]   side by side, the jars drawn as outlines (AZ=30 to look from the side)"""
import os, sys, math
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from cpu_view import Figure, Camera  # noqa: E402
import shelf_rig as X  # noqa: E402

BOX = (-2.8, 4.1, 5.6, 6.2)                             # units: left, top (from the middle of a jar's picture), width, height
DIST = X.FRAME / 2 / math.tan(math.radians(X.FOV / 2)) * X.K
LENS = 18.0 / math.tan(math.radians(X.FOV / 2))


class Sprite:
    def __init__(self, px=110.0, ss=2, az=0.0, el=X.PITCH, box=BOX, fig=None):
        self.px, self.ss, self.box = px, ss, box
        self.W, self.H = round(box[2] * px * ss), round(box[3] * px * ss)
        size = px * ss * X.FRAME * X.K
        self.cam = Camera((0.0, 0.0, X.ZS + X.MID * X.K), DIST, az, el, LENS, -box[0] * px * ss - size / 2, box[1] * px * ss - size / 2, size, self.W, self.H)
        self.fig = fig or Figure()

    def draw(self, st):
        rgb, z, him = self.fig.draw(self.cam, st); a = him.astype(float); c = np.where(him[..., None], rgb ** (1 / 1.6), 0.0); k = self.ss
        f = lambda q: q[:self.H // k * k, :self.W // k * k].reshape(self.H // k, k, self.W // k, k, -1).mean((1, 3))
        a, c = f(a), f(c); c = c / np.maximum(a, 1e-6)
        return Image.fromarray((np.clip(np.dstack([c, a]), 0, 1) * 255 + 0.5).astype(np.uint8), 'RGBA')

    def jars(self, d, st=None):
        """Their outlines: rings round the base, the wall and the dome, and the knob."""
        t = np.linspace(0, 2 * math.pi, 73); m = X.BASE_H
        rings = [(X.BASE, 0), (X.BASE, m), (X.DOME, m), (X.DOME, m + X.WALL)] + [(X.DOME * math.cos(a), m + X.WALL + X.DOME * math.sin(a)) for a in (0.5, 1.0)] + [(X.KNOB[0], X.KNOB[1])]
        for at, k in (st or {}).get('jars') or [(-X.GAP, X.K), (X.GAP, X.K)]:
            for r, h in rings:
                x, y, _ = self.cam.project(np.stack([at + k * r * np.cos(t), k * r * np.sin(t), np.full(73, X.ZS + k * h)], 1)); d.line(list(zip(x / self.ss, y / self.ss)), fill=(150, 120, 80, 255), width=1)


if __name__ == '__main__':
    import json
    from PIL import ImageDraw
    sp = Sprite(64.0, az=float(os.environ.get('AZ', 0)), el=float(os.environ.get('EL', X.PITCH)), box=(-3.6, 4.1, 7.2, 6.2)); ims = []; only = sys.argv[3].split(',') if len(sys.argv) > 3 else None
    for k in json.load(open(sys.argv[2]))['keys']:
        if only and k['name'] not in only:
            continue
        im = sp.draw(k); bg = Image.new('RGBA', im.size, (9, 9, 11, 255)); d = ImageDraw.Draw(bg); sp.jars(d, k); bg.alpha_composite(im); d.text((8, 8), k['name'], fill=(235, 225, 120)); ims.append(bg.convert('RGB'))
    n = min(len(ims), 4); w, h = ims[0].size; sh = Image.new('RGB', (n * w, -(-len(ims) // n) * h))
    for i, im in enumerate(ims):
        sh.paste(im, (i % n * w, i // n * h))
    sh.save(sys.argv[1], quality=92)
