"""Frames of him drawn beside the About headline, where the page will put him
(cpu_view.py, clay), with the word hanging as the frame says. The page without
the word is a plate (build/review/about/act/plate.mjs); the word is drawn from
about_word.png, 200 px to the em, its pen at (100, 300).

usage: python about_on_page.py <keys.json> <out.jpg> [names or i,j,k] [--w 1440] [--px 2] [--cols 4] [--crop x,y,w,h]
"""
import os, sys, json, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from cpu_view import Figure, Camera  # noqa: E402
import about_act_rig as B  # noqa: E402
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..'))
D = os.path.join(ROOT, 'build', 'review', 'about', 'act')
CAM_X, DIST, EL, LENS = 1.0, 17.5, 2.0, 100.0
INK = np.array([237, 237, 238]) / 255


class Page:
    def __init__(self, w=1440, px=2.0, crop=None):
        q = json.load(open(os.path.join(D, 'plate.json')))[str(w)]
        self.em, self.x, self.base, self.px = q['em'], q['x'], q['base'], px
        if crop is None:
            crop = (self.x - 2.5 * self.em, self.base - 3.3 * self.em, 9.2 * self.em, 5.9 * self.em)
        im = Image.open(os.path.join(D, f'plate_{w}.png')).convert('RGB')
        x, y, cw, ch = crop
        self.crop, self.W, self.H = crop, round(cw * px), round(ch * px)
        self.bg = np.asarray(im.crop([round(v * 2) for v in (x, y, x + cw, y + ch)]).resize((self.W, self.H), Image.LANCZOS)).astype(float) / 255
        self.mask = Image.open(os.path.join(HERE, 'about_word.png')).convert('L')
        size = self.em * B.SIZE * DIST / (LENS / 36.0) * px
        mx = (self.x + (B.M_EDGE + CAM_X * B.SIZE) * self.em - x) * px
        my = (self.base - y) * px
        self.cam = Camera((CAM_X, 0.0, B.BASE_Z), DIST, 0.0, EL, LENS, mx - size / 2, my - size / 2, size, self.W, self.H)
        self.fig = Figure()

    def word(self, th):
        """The word's coverage, th degrees clockwise about its nail."""
        a, k, p = math.radians(th), 200.0, self.px
        s = self.em * p / k                                      # picture px per mask px
        ox, oy = (self.x - self.crop[0]) * p, (self.base - self.crop[1]) * p
        cx, cy = 100 + B.PIVOT[0] * k, 300 - B.PIVOT[1] * k       # the nail in the mask
        px, py = ox + B.PIVOT[0] * k * s, oy - B.PIVOT[1] * k * s  # and in the picture
        c, n = math.cos(a) / s, math.sin(a) / s
        ss = 3                                                   # drawn three times as large, then brought down
        m = self.mask.transform((self.W * ss, self.H * ss), Image.AFFINE,
                                (c / ss, n / ss, cx - c * px - n * py, -n / ss, c / ss, cy + n * px - c * py), Image.BICUBIC)
        return np.asarray(m.resize((self.W, self.H), Image.BOX)).astype(float) / 255

    def draw(self, st):
        rgb, z, him = self.fig.draw(self.cam, st)
        rgb = rgb ** (1 / 1.6)
        c = self.cam
        yy = np.mgrid[0:self.H, 0:self.W][0]
        d = -z
        e = 0.5 - (yy + 0.5 - c.y0) / c.size
        y = c.C[1] - c.d[1] * d + c.u[1] * (e * d / c.f)          # how near the viewer each of his pixels is
        w = self.word(st.get('word', 0.0))[..., None]
        out = self.bg.copy()
        back, front = (him & (y >= 0))[..., None], (him & (y < 0))[..., None]
        out = np.where(back, rgb, out)
        out = out * (1 - w) + INK * w
        return np.where(front, rgb, out)


def picture(a):
    return Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))


def main():
    opt, args = {}, []
    it = iter(sys.argv[1:])
    for a in it:
        if a.startswith('--'):
            opt[a[2:]] = next(it)
        else:
            args.append(a)
    src, out = args[:2]
    keys = json.load(open(src))
    keys = keys.get('keys') or keys['frames']
    if len(args) > 2:
        want = args[2].split(',')
        keys = [keys[int(q)] for q in want] if want[0].isdigit() else [k for k in keys if k['name'] in want]
    crop = tuple(float(q) for q in opt['crop'].split(',')) if 'crop' in opt else None
    pg = Page(int(opt.get('w', 1440)), float(opt.get('px', 1.5)), crop)
    cols = int(opt.get('cols', 4))
    rows = -(-len(keys) // cols)
    W = Image.new('RGB', (cols * (pg.W + 8), rows * (pg.H + 26)), (40, 40, 48))
    dr = ImageDraw.Draw(W); ft = ImageFont.truetype('arial.ttf', 17)
    for i, k in enumerate(keys):
        x, y = (i % cols) * (pg.W + 8), (i // cols) * (pg.H + 26)
        W.paste(picture(pg.draw(k)), (x, y + 24)); dr.text((x + 6, y + 2), f"{k.get('f', i)}  {k.get('name', '')}", fill='white', font=ft)
    W.save(out, quality=92); print(out, W.size)


if __name__ == '__main__':
    main()
