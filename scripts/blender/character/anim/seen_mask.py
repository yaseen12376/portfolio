"""The Hero's hidden detector view (src/sections/hero-detector.js): which of the last step's picture is him. The plinth is in that picture too (they turn together), so his shoes are told
from it here, once: by colour from the plinth round them, his own shadow on it included.

  python seen_mask.py [--look <jpg>]      build/assets/character/hero/him/f_0240.webp -> .../hero/seen_end.webp (its alpha: him)"""
import os
import sys

import cv2
import numpy as np
from PIL import Image

D = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), *['..'] * 4, 'build', 'assets', 'character', 'hero'))
LENS, BOX = 50 / 24, dict(top=((-0.20, 0.17), (-0.285, 0.262), (0.0, 1.295)), end=((-0.262, 0.222), (-0.15, 0.17), (0.0, 1.285)))      # him with a little room, in the room's units: hero-detector.js has the same


def see(cam, p, W, H):
    e, a = np.array(cam[:3]), np.array(cam[3:]); f = (a - e) / np.linalg.norm(a - e); r = np.array([f[1], -f[0], 0]) / np.hypot(f[0], f[1]); u = np.cross(r, f); q = np.asarray(p, float) - e; z = q @ f; return np.stack([W / 2 + LENS * H * (q @ r) / z, H / 2 - LENS * H * (q @ u) / z], -1)


def main():
    a = np.asarray(Image.open(f'{D}/him/f_0240.webp').convert('RGBA')).copy(); H, W = a.shape[:2]; rgb = cv2.cvtColor((a[..., :3] * (a[..., 3:] / 255.0)).astype(np.uint8), cv2.COLOR_RGB2BGR)
    y0 = int(0.80 * H); m = np.where(a[..., 3] > 127, cv2.GC_FGD, cv2.GC_BGD).astype(np.uint8); hsv = cv2.cvtColor(rgb, cv2.COLOR_BGR2HSV).astype(int); L = rgb.max(2).astype(int)      # above the plinth all of it is him
    foot = np.zeros((H, W), bool); foot[y0:, int(0.40 * W):int(0.56 * W)] = True; low = np.zeros((H, W), bool); low[y0:] = True; m[low] = cv2.GC_BGD; m[foot & (a[..., 3] > 127)] = cv2.GC_PR_BGD
    jeans = foot & (np.abs(hsv[..., 0] - 105) < 10) & (hsv[..., 1] > 70) & (L > 40); shoe = foot & (L > 128) & (hsv[..., 1] < 95); m[jeans | shoe] = cv2.GC_PR_FGD; m[cv2.erode((jeans | shoe).astype(np.uint8), np.ones((5, 5))) > 0] = cv2.GC_FGD
    r = (slice(int(0.70 * H), H), slice(int(0.38 * W), int(0.58 * W))); s = m[r].copy(); cv2.grabCut(rgb[r].copy(), s, None, np.zeros((1, 65)), np.zeros((1, 65)), 6, cv2.GC_INIT_WITH_MASK); m[r] = s; on = ((m == 1) | (m == 3)).astype(np.uint8)
    n, l, st, _ = cv2.connectedComponentsWithStats(on); on = (l == 1 + st[1:, 4].argmax()).astype(np.uint8); on = cv2.morphologyEx(on, cv2.MORPH_CLOSE, np.ones((5, 5))); on = cv2.morphologyEx(on, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))
    on[:y0] = 1; soft = cv2.GaussianBlur(on.astype(np.float32), (0, 0), 1.0); soft[:y0 - 4] = 1; Image.fromarray(np.dstack([np.zeros((H, W, 3), np.uint8), (soft * 255).astype(np.uint8)]), 'RGBA').save(f'{D}/seen_end.webp', lossless=True, exact=False, method=6); print(os.path.getsize(f'{D}/seen_end.webp') // 1024, 'KB')
    if '--look' in sys.argv:
        import json; cam = json.load(open(f'{D}/hero.json'))['cam']; o = []
        for k, i in (('top', 60), ('end', 239)):
            b = np.asarray(Image.open(f'{D}/him/f_{i + 1:04d}.webp').convert('RGBA')).astype(float) / 255; al = b[..., 3] * (soft if k == 'end' else 1); c = b[..., :3] * b[..., 3:] * (1 - 0.45 * al[..., None]) + np.array([.02, .78, .59]) * 0.45 * al[..., None] + 0.12 * (1 - b[..., 3:]); c = (np.clip(c, 0, 1) * 255).astype(np.uint8).copy()
            x, y, z = BOX[k]; P = np.array([[p, q, r_] for r_ in z for q in y for p in x]); s = see(cam[i], P, W, H)
            for g, h in [(0, 1), (2, 3), (4, 5), (6, 7), (0, 2), (1, 3), (4, 6), (5, 7), (0, 4), (1, 5), (2, 6), (3, 7)]:
                cv2.line(c, tuple(int(v) for v in s[g]), tuple(int(v) for v in s[h]), (136, 255, 225), 2, cv2.LINE_AA)
            o.append(c)
        cv2.imwrite(sys.argv[sys.argv.index('--look') + 1], cv2.resize(np.hstack(o)[..., ::-1], None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA)); cv2.imwrite(sys.argv[sys.argv.index('--look') + 1].replace('.jpg', '_feet.jpg'), o[1][int(.78 * H):, int(.38 * W):int(.6 * W)][..., ::-1])


if __name__ == '__main__':
    main()
