"""The Toolkit's light, mixed afterwards: each lamp was rendered alone
(build_toolkit.py --clip toolkit_groups --exr 1), and light adds up, so any
balance of them is a sum. Put through the hero's own curve, on the page's
background with the line he stands behind.

usage: python toolkit_mix.py <dir of exr> <out.jpg> "name:key_low=1.15,fill=1,ev=0" ...
       ... --save <name>      (that one becomes toolkit_lights.json, which build_toolkit.py reads)
       --for exp              the Experience's instead (exp_scene.json, exp_lights.json, build_experience.py)"""
import os, sys, json
os.environ['OPENCV_IO_ENABLE_OPENEXR'] = '1'
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import map_coordinates
HERE = os.path.dirname(os.path.abspath(__file__)); LIVE = os.path.join(HERE, '..', '..', '..', '..', 'public', 'hero', 'live')
FOR = sys.argv.pop(sys.argv.index('--for') + 1) if '--for' in sys.argv else 'toolkit'
D = json.load(open(os.path.join(HERE, f'{FOR}_scene.json'))); PX, BOX = D['px'], D['box']
GROUPS = ('key', 'key_low', 'key_far', 'fill', 'fill_left', 'rim', 'rim_left', 'page', 'world')      # build_toolkit.py's, in its order
J = json.load(open(LIVE + '/agx_punchy.json')); n = J['size']
LUT = np.fromfile(LIVE + '/agx_punchy.bin', '<f2').reshape(n, n, n, 4)[..., :3].astype(np.float32)
LO, HI = -12.47393, 12.5260688117
INK = np.array([10, 10, 12], np.float32)


def agx(x):
    u = np.clip((np.log2(np.maximum(x, 2.0 ** LO)) - LO) / (HI - LO), 0, 1) * (n - 1); c = np.stack([u[..., 2], u[..., 1], u[..., 0]]).reshape(3, -1)
    return np.stack([map_coordinates(LUT[..., k], c, order=1) for k in range(3)], 1).reshape(x.shape)


def main():
    a = sys.argv[1:]; save = a.pop(a.index('--save') + 1) if '--save' in a else None; a = [x for x in a if x not in ('--save', '--for')]
    src, out, specs = a[0], a[1], a[2:]; raw, poses = {}, len([f for f in os.listdir(src) if f.endswith('.exr')]) // len(GROUPS)
    for p in range(poses):
        for k, g in enumerate(GROUPS):
            raw[p, g] = cv2.imread(f'{src}/f_{p * len(GROUPS) + k + 1:04d}.exr', -1)[..., [2, 1, 0, 3]].astype(np.float32)
    ft = ImageFont.truetype('arial.ttf', 20); rows = []
    for spec in specs:
        nm, v = spec.split(':'); v = {q.split('=')[0]: float(q.split('=')[1]) for q in v.split(',')}; ev = v.pop('ev', 0.0); row = []
        if nm == save:
            json.dump({g: round(k * 2.0 ** ev, 4) for g, k in v.items()}, open(os.path.join(HERE, f'{FOR}_lights.json'), 'w'))
        for p in range(poses):
            al = raw[p, GROUPS[0]][..., 3:]; rgb = sum(raw[p, g][..., :3] * k for g, k in v.items()) * 2.0 ** ev
            st = np.clip(agx(np.where(al > 1e-4, rgb / np.maximum(al, 1e-4), 0)), 0, 1) * 255
            bg = np.broadcast_to(INK, st.shape).copy(); y = round(BOX[1] * PX * al.shape[1] / D['frame'][0]); bg[y:y + 2] = 44
            row.append((st * al + bg * (1 - al)).clip(0, 255).astype(np.uint8))
        im = Image.fromarray(np.hstack(row)); ImageDraw.Draw(im).text((8, 6), spec, fill='yellow', font=ft); rows.append(im)
    c = 2 if len(rows) > 1 else 1; w, h = rows[0].size; sheet = Image.new('RGB', (c * w, -(-len(rows) // c) * h))
    for i, r in enumerate(rows):
        sheet.paste(r, ((i % c) * w, (i // c) * h))
    sheet.thumbnail((2600, 2600)); sheet.save(out, quality=93); print(out, sheet.size, poses, 'poses')


if __name__ == '__main__':
    main()
