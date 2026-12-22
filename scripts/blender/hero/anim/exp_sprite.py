"""One Experience pose as the page will have it: him alone on clear film, clay
(cpu_view.py), whole, the mug in his hand. The line itself is the page's.

usage: python exp_sprite.py <out.jpg> <keys.json>...   side by side on black, the line drawn"""
import os, sys
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from cpu_view import Figure, Camera  # noqa: E402
import exp_rig as X  # noqa: E402

DIST, LENS = 17.5, 100.0
BOX = (-1.9, 4.60, 3.9, 5.70)                          # units: left, top (over the line), width, height


class Sprite:
    def __init__(self, px=132.0, ss=2, az=0.0):
        self.px, self.ss = px, ss
        self.W, self.H = round(BOX[2] * px * ss), round(BOX[3] * px * ss)
        size = px * ss * DIST / (LENS / 36.0)
        self.cam = Camera((0.0, 0.0, X.ZS), DIST, az, 0.0, LENS, -BOX[0] * px * ss - size / 2, BOX[1] * px * ss - size / 2, size, self.W, self.H)
        self.fig = Figure()
        v, n, t, c = X.MUG.in_rest(X.MUG.mug())
        self.fig.parts['mug'] = (v, t, n, {'hand.R': np.ones(len(v))}, c)

    def draw(self, st, line=False):
        rgb, z, him = self.fig.draw(self.cam, st)
        a = him.astype(float)
        c = np.where(him[..., None], rgb ** (1 / 1.6), 0.0)
        k = self.ss
        f = lambda q: q[:self.H // k * k, :self.W // k * k].reshape(self.H // k, k, self.W // k, k, -1).mean((1, 3))
        a, c = f(a), f(c)
        c = c / np.maximum(a, 1e-6)
        return Image.fromarray((np.clip(np.dstack([c, a]), 0, 1) * 255 + 0.5).astype(np.uint8), 'RGBA')


if __name__ == '__main__':
    import json
    from PIL import ImageDraw
    az = float(os.environ.get('AZ', 0)); sp = Sprite(88.0, az=az); ims = []
    only = os.environ.get('ONLY', '').split(',') if os.environ.get('ONLY') else None
    for f in sys.argv[2:]:
        for k in json.load(open(f))['keys']:
            if only and k['name'] not in only:
                continue
            im = sp.draw(k); bg = Image.new('RGBA', im.size, (9, 9, 11, 255)); d = ImageDraw.Draw(bg); y = BOX[1] * 88
            d.line([0, y, im.width, y], fill=(90, 90, 105, 255), width=2)
            bg.alpha_composite(im); ImageDraw.Draw(bg).text((8, 8), f"{k['name']}", fill=(235, 225, 120)); ims.append(bg.convert('RGB'))
    n = min(len(ims), 5); w, h = ims[0].size; sh = Image.new('RGB', (n * w, -(-len(ims) // n) * h))
    for i, im in enumerate(ims):
        sh.paste(im, (i % n * w, i // n * h))
    sh.save(sys.argv[1], quality=92)
