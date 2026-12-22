"""The shelf's light, mixed afterwards (as toolkit_mix.py does it, through the hero's own curve): each lamp was
rendered alone (build_shelf.py --clip shelf_groups --exr 1). Shown where he stands, between two of the jars.

usage: python shelf_mix.py <dir of exr> <out.jpg> "name:key_low=1.15,fill=1,ev=0" ...
       ... --save <name>      (that one becomes shelf_lights.json, which build_shelf.py reads)
       ... --near             only him, larger"""
import os, sys, json
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import toolkit_mix as T  # noqa: E402
import numpy as np
from PIL import Image, ImageDraw, ImageFont
D = json.load(open(os.path.join(HERE, 'shelf_scene.json'))); PX, BOX = D['px'], D['box']
GROUPS = ('key', 'key_low', 'key_far', 'fill', 'fill_left', 'rim', 'rim_left', 'page', 'spot', 'world')      # build_shelf.py's, in its order
BESIDE = [('claims-workbench', 'athletevision'), ('claims-workbench', 'athletevision'), ('athletevision', 'neernaadi')]      # the jars by each pose
UNITS, GAP = 1.92 * D['unit'], 3.429                    # a jar's picture; from his middle to a jar's
INK = np.array([9, 9, 11], np.float32)


def plate(pair):
    """Two jars as the page has them, his place between them in the middle: (picture, its left and top in units)."""
    s = round(UNITS * PX); x0 = -GAP - UNITS / 2; w = round(2 * GAP * PX) + s; top = BOX[1] + 0.1; im = np.broadcast_to(INK, (round((top + UNITS / 2) * PX), w, 3)).copy()
    for q, x in zip(pair, (-GAP, GAP)):
        a = np.asarray(Image.open(os.path.join(HERE, '..', '..', '..', '..', 'public', 'pieces', q, 'poster-1080.webp')).convert('RGB').resize((s, s), Image.LANCZOS)).astype(np.float32)
        i, j = round((top - UNITS / 2) * PX), round((x - UNITS / 2 - x0) * PX); b = im[i:i + s, j:j + s]; np.maximum(b, a[:b.shape[0], :b.shape[1]], out=b)
    return im, x0, top


def main():
    a = sys.argv[1:]; save = a.pop(a.index('--save') + 1) if '--save' in a else None; near = '--near' in a; a = [x for x in a if x not in ('--save', '--near')]
    src, out, specs = a[0], a[1], a[2:]; raw, poses = {}, len([f for f in os.listdir(src) if f.endswith('.exr')]) // len(GROUPS)
    for p in range(poses):
        for k, g in enumerate(GROUPS):
            raw[p, g] = T.cv2.imread(f'{src}/f_{p * len(GROUPS) + k + 1:04d}.exr', -1)[..., [2, 1, 0, 3]].astype(np.float32)
    ft = ImageFont.truetype('arial.ttf', 22); rows = []; plates = [plate(BESIDE[p]) for p in range(poses)]
    for spec in specs:
        nm, v = spec.split(':'); v = {q.split('=')[0]: float(q.split('=')[1]) for q in v.split(',')}; ev = v.pop('ev', 0.0); row = []
        if nm == save:
            json.dump({g: round(k * 2.0 ** ev, 4) for g, k in v.items()}, open(os.path.join(HERE, 'shelf_lights.json'), 'w'))
        for p in range(poses):
            al = raw[p, GROUPS[0]][..., 3:]; rgb = sum(raw[p, g][..., :3] * k for g, k in v.items()) * 2.0 ** ev; st = np.clip(T.agx(np.where(al > 1e-4, rgb / np.maximum(al, 1e-4), 0)), 0, 1) * 255
            im, x0, top = plates[p]; im = im.copy(); i, j = round((top - BOX[1]) * PX), round((BOX[0] - x0) * PX); h, w = al.shape[:2]; b = im[i:i + h, j:j + w]; b[:] = st * al + b * (1 - al)
            row.append((b if near else im[:, 180:-180]).clip(0, 255).astype(np.uint8))
        im = Image.fromarray(np.hstack(row)); ImageDraw.Draw(im).text((8, 6), spec, fill='yellow', font=ft); rows.append(im)
    c = 2 if len(rows) > 1 and near else 1; w, h = rows[0].size; sheet = Image.new('RGB', (c * w, -(-len(rows) // c) * h))
    for i, r in enumerate(rows):
        sheet.paste(r, ((i % c) * w, (i // c) * h))
    sheet.thumbnail((2500, 2800), Image.LANCZOS); sheet.save(out, quality=92); print(out, sheet.size, poses, 'poses')


if __name__ == '__main__':
    main()
