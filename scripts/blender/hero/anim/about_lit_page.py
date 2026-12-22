"""Lit frames of the About clips laid into the page as the browser will: the
whole of him under the headline's word, the word at its angle, and over it
what of him is nearer the viewer, with his shadow on the letters.

usage: python about_lit_page.py <frames dir> <clip> <out dir> [--px 2] [--crop x,y,w,h] [--only 1,5,9] [--part k/n]"""
import os, sys, json
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, maximum_filter
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.dirname(HERE)]
import about_on_page as AP  # noqa: E402
import clips as CL  # noqa: E402


class Plate(AP.Page):
    """The page and the word, without the clay figure."""

    def __init__(self, w=1440, px=2.0, crop=(100, 62, 700, 400)):
        fig, AP.Figure = AP.Figure, lambda: None
        try:
            super().__init__(w, px, crop)
        finally:
            AP.Figure = fig


def over(page, im, box, frame, cam, only=None):
    """A crop of the render (straight alpha) over the page, at its place (and
    only where `only` says)."""
    s = cam.size / frame[0]                                     # page px to one of the frame's
    x, y = cam.x0 + box[0] * s, cam.y0 - (frame[1] - frame[0]) * s + box[1] * s
    a = np.asarray(im.convert('RGBA')).astype(np.float32) / 255
    a[..., :3] *= a[..., 3:]
    H, W = page.shape[:2]
    out = np.empty((H, W, 4), np.float32)
    k = 1 / s
    for c in range(4):
        ch = Image.fromarray(a[..., c], 'F')
        out[..., c] = np.asarray(ch.resize((round(im.width * s * 2), round(im.height * s * 2)), Image.LANCZOS).transform((W, H), Image.AFFINE, (2, 0, -2 * x, 0, 2, -2 * y), Image.BICUBIC)) if s < 0.5 else \
            np.asarray(ch.transform((W, H), Image.AFFINE, (k, 0, -x * k, 0, k, -y * k), Image.BICUBIC))
    out = np.clip(out, 0, 1) * (1.0 if only is None else only[..., None])
    return page * (1 - out[..., 3:]) + out[..., :3]


def compose(pg, d, f, th):
    q = json.load(open(os.path.join(d, 'crop.json')))
    out = over(pg.bg.astype(np.float32), Image.open(os.path.join(d, f'f_{f:04d}.png')), q['box'], q['frame'], pg.cam)
    w = pg.word(th)[..., None]
    out = out * (1 - w) + AP.INK * w
    p = os.path.join(d, f'front_{f:04d}.png')
    if not os.path.exists(p):
        return out
    # The front layer is needed only over a letter; anywhere else the layer
    # under it has the same picture of him, and where the cut goes through him
    # the denoiser leaves a thin cool line along it.
    near = np.clip(gaussian_filter(maximum_filter(w[..., 0], round(3 * pg.px) | 1), 0.5 * pg.px) * 1.6 - 0.3, 0, 1)
    return over(out.astype(np.float32), Image.open(p), q['front'], q['frame'], pg.cam, near.astype(np.float32))


def main():
    opt, args = {}, []
    it = iter(sys.argv[1:])
    for a in it:
        if a.startswith('--'):
            opt[a[2:]] = next(it)
        else:
            args.append(a)
    d, clip, dst = args
    os.makedirs(dst, exist_ok=True)
    pg = Plate(1440, float(opt.get('px', 2)), tuple(float(v) for v in opt.get('crop', '100,62,700,400').split(',')))
    spec = CL.CLIPS[clip]
    todo = [int(v) for v in opt['only'].split(',')] if 'only' in opt else [f for f in range(1, spec['frames'] + 1) if os.path.exists(os.path.join(d, f'f_{f:04d}.png'))]
    k, n = (int(v) for v in opt.get('part', '0/1').split('/'))
    for f in todo[k::n]:
        AP.picture(compose(pg, d, f, spec['fn'](f - 1)['word'])).save(os.path.join(dst, f'{f - 1:04d}.png'))


if __name__ == '__main__':
    main()
