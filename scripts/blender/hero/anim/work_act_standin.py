"""Clay stand-ins for the Work act's lit render: the same frames, crop and
shadows, from the act's own data (work_act.json) on the CPU, to wire the page
up before the render is done (scripts/encode_cameo_act.py takes either).

usage: python work_act_standin.py <out dir> [--only i,j,k] [--procs 3]
"""
import os, sys, json
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from cpu_view import Camera  # noqa: E402  (puts the hero folder on the path)
import clips as CL  # noqa: E402
from act_on_page import Page  # noqa: E402

K = 1.5                                     # the render is 1728x1920, the crop's units 1152x1280


class Crop(Page):
    """The held page's camera on the render's crop instead of the page."""
    def __init__(self, k):
        (fw, fh), (x, y, w, h) = CL.WORK_ACT_CROP['of'], CL.WORK_ACT_CROP['box']
        self.px, self.W, self.H = k, round(w * k), round(h * k)
        self.bg = None
        tg, dist, az, el, lens = CL.WORK_CAM
        self.cam = Camera(tg, dist, az, el, lens, -x * k, (fh - 1024 - y) * k, 1024 * k, self.W, self.H)
        from work_store import Store
        from cpu_view import Figure
        self.store, self.fig = Store(), Figure()
        self.zb = self.depth(self.cam)
        yy, xx = np.mgrid[0:self.H, 0:self.W]
        d, c = -self.zb, self.cam
        a, e = (xx + 0.5 - c.x0) / c.size - 0.5, 0.5 - (yy + 0.5 - c.y0) / c.size
        self.pt = c.C + (-c.d * d[..., None] + c.r * (a * d / c.f)[..., None] + c.u * (e * d / c.f)[..., None])

    def frame(self, st):
        """Him as straight RGBA, his shadow black."""
        import cv2
        surf = self.fig.surfaces(st)
        im, z, vis = self.fig.draw(self.cam, st, self.zb, surf)
        m = np.where(vis, np.clip(cv2.GaussianBlur(vis.astype(float), (0, 0), 0.7) * 1.25, 0, 1), 0)
        sh = 0.42 * self.shadow(surf)
        al = m + (1 - m) * sh
        rgb = im ** (1 / 1.55) * (m / np.maximum(al, 1e-6))[..., None]
        return np.dstack([np.clip(rgb, 0, 1), al])


_C = None


def _init(k):
    global _C
    import cv2
    cv2.setNumThreads(1)
    _C = Crop(k)


def _one(job):
    t, st, out = job
    Image.fromarray((_C.frame(st) * 255 + 0.5).astype(np.uint8), 'RGBA').save(os.path.join(out, f'f_{t + 1:04d}.png'), compress_level=3)
    return t


def main():
    arg = lambda k, d=None: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    fr = json.load(open(os.path.join(HERE, 'work_act.json')))['frames']
    (fw, fh), box = CL.WORK_ACT_CROP['of'], CL.WORK_ACT_CROP['box']
    json.dump(dict(frame=[round(fw * K), round(fh * K)], box=[round(v * K) for v in box]), open(os.path.join(out, 'crop.json'), 'w'))
    only = [int(x) for x in arg('--only').split(',')] if arg('--only') else range(len(fr))
    from multiprocessing import Pool
    with Pool(int(arg('--procs', 3)), initializer=_init, initargs=(K,)) as pool:
        print('done', len(list(pool.imap_unordered(_one, [(t, fr[t], out) for t in only]))))


if __name__ == '__main__':
    main()
