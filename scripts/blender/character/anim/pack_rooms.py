"""The room's own pictures for Contact and Experience, from stage_room.py's: the light on him and the pieces right before the lens.

  python pack_rooms.py <dir of stage_room.py's pictures> <pack dir, e.g. build/assets/character/stage/contact>

Writes beam.webp (one colour, as thick as the light is strong; at its full range, the page says how strong), watch.webp and pane.webp (cut out), and stage.json: where each lies in the hall's picture, as parts of its
width and height (left, top, wide, high)."""
import json
import os
import sys

import cv2
import numpy as np
from PIL import Image

TINT = np.array([0.72, 0.62, 1.0])      # the beam's colour on the page, red green blue
EDGE = np.array([0.88, 0.82, 1.0])      # the colour of the glass's edge


def cut(a, room=6, least=2 / 255):
    """The box round what is there, evened to whole eights."""
    y, x = np.nonzero(a > least); h, w = a.shape; x0, y0, x1, y1 = max(x.min() - room, 0) // 8 * 8, max(y.min() - room, 0) // 8 * 8, min(-(-(x.max() + room) // 8) * 8, w), min(-(-(y.max() + room) // 8) * 8, h); return x0, y0, x1, y1


def edge(p):
    """The glass's lit edge, in the hall's light and not in its own green; it lets through what is behind it."""
    l = p[..., :3].max(2, keepdims=True); return np.dstack([np.clip(l * EDGE * 1.25, 0, 1), p[..., 3] * 0.62])


def main(src, out):
    os.makedirs(out, exist_ok=True); rd = lambda n: cv2.imread(f'{src}/{n}.png', -1)[..., [2, 1, 0, 3] if n in ('watch', 'pane') else [2, 1, 0]].astype(np.float32) / 255; info = {}
    # ---- the light: what the beam adds, in one colour, without grain; a little noise against bands
    b = np.clip(rd('beam') - rd('none'), 0, 1).max(2); b = cv2.GaussianBlur(b, (0, 0), 3.0); k = b.max(); b = np.clip(b / k - 0.004, 0, 1); h, w = b.shape; x0, y0, x1, y1 = cut(b, 24, 1 / 255); c = cv2.resize(b[y0:y1, x0:x1], None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA); g = np.random.default_rng(4).random(c.shape) - 0.5; c = np.clip(c * 255 + 1.4 * g * (c > 0.004), 0, 255).round().astype(np.uint8); Image.fromarray(np.dstack([np.full((*c.shape, 3), (TINT * 255).round(), np.uint8), c]), 'RGBA').save(f'{out}/beam.webp', quality=70, alpha_quality=100, method=6); info['beam'] = [x0 / w, y0 / h, (x1 - x0) / w, (y1 - y0) / h]
    # ---- the near pieces
    for n in ('watch', 'pane'):
        p = rd(n); m = np.dstack([p[..., :3] * p[..., 3:], p[..., 3]]); m = cv2.GaussianBlur(m, (0, 0), 5.0) if n == 'pane' else m; p = np.dstack([m[..., :3] / np.maximum(m[..., 3:], 1e-4), m[..., 3]]); p = edge(p) if n == 'pane' else p; a = p[..., 3];      # (out of focus as they are: what is fine in them is grain)
        x0, y0, x1, y1 = cut(a, 6, 4 / 255); q = p[y0:y1, x0:x1]; Image.fromarray((np.clip(q, 0, 1) * 255 + 0.5).astype(np.uint8), 'RGBA').save(f'{out}/{n}.webp', quality=86, alpha_quality=90, method=6); info[n] = [x0 / w, y0 / h, (x1 - x0) / w, (y1 - y0) / h]
    info = {n: [round(float(x), 5) for x in v] for n, v in info.items()}; json.dump(info, open(f'{out}/stage.json', 'w')); print('STAGE', info, {n: os.path.getsize(f'{out}/{n}.webp') // 1024 for n in info}, 'KB; beam at its brightest %.2f' % k)


if __name__ == '__main__':
    main(*sys.argv[1:3])
