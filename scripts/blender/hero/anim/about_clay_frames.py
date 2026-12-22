"""Clay stand-ins for the lit About frames, in their exact layout (f_####.png,
front_####.png, crop.json: build_hero.py with clips.py's ABOUT_SET), so the
encoder and the page can be built and timed before the long render is in.

usage: python about_clay_frames.py <about_act|about_idle> <part> <of>
writes _source-frames/blender/<clip>_hero_clay/"""
import os, sys, json
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.dirname(HERE)]
import clips as CL  # noqa: E402
from cpu_view import Figure, Camera  # noqa: E402
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..'))


def main():
    clip, part, of = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    F = CL.ABOUT_ACT if clip == 'about_act' else CL.ABOUT_IDLE
    c, (fw, fh), (x, y, w, h), (fx, fy, gw, gh) = CL.ABOUT_CAM, CL.ABOUT_FRAME['res'], CL.ABOUT_CROP['box'], CL.ABOUT_FRONT['box']
    d = os.path.join(ROOT, '_source-frames', 'blender', f'{clip}_hero_clay')
    os.makedirs(d, exist_ok=True)
    json.dump(dict(frame=[fw, fh], box=[x, y, w, h], front=[fx, fy, gw, gh]), open(os.path.join(d, 'crop.json'), 'w'))
    X0, Y0 = min(x, fx), min(y, fy)                        # both boxes in one picture
    W, H = max(x + w, fx + gw) - X0, max(y + h, fy + gh) - Y0
    cam = Camera(c['target'], c['dist'], c['az'], c['el'], c['lens'], -X0, fh - fw - Y0, fw, W, H)
    fig = Figure()
    yy = np.mgrid[0:H, 0:W][0]
    for i in range(part, len(F), of):
        rgb, z, him = fig.draw(cam, F[i])
        e = 0.5 - (yy + 0.5 - cam.y0) / cam.size
        near = him & (cam.C[1] + cam.d[1] * z - cam.u[1] * (e * z / cam.f) < 0)
        a = np.dstack([np.clip(rgb, 0, 1) ** (1 / 1.6) * 255, him * 255]).astype(np.uint8)
        a[~him] = 0
        b = a.copy()
        b[~near] = 0
        Image.fromarray(a[y - Y0:y - Y0 + h, x - X0:x - X0 + w], 'RGBA').save(os.path.join(d, f'f_{i + 1:04d}.png'))
        Image.fromarray(b[fy - Y0:fy - Y0 + gh, fx - X0:fx - X0 + gw], 'RGBA').save(os.path.join(d, f'front_{i + 1:04d}.png'))


if __name__ == '__main__':
    main()
