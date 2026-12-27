"""What the near sheet of glass shows while it passes between him and us: his outline and his glasses drawn in light, and his clothes in lines of equal
distance, like the drawing etched in the sheet behind him. (No lines across his face or hair: there he only takes the glass's colour.)

  python through.py <act.npz> <frames dir with him/> <out dir> [--jobs 4]      only the frames where the sheet covers him are written"""
import os
import sys
from multiprocessing import Pool

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
NEAR = dict(at=-69, r=1.34, w=0.74, h=1.80, face=-52)      # as in hero_set.PANES
WORN = ('sweater', 'trousers', 'hem', 'cuff', 'crew', 'tee', 'upper', 'sole', 'lace')      # what the rings are drawn on
MINT = np.array([136, 255, 225], np.float32) / 255


def sheet(cam, at, lens, floor, W, H):
    """The sheet's outline in the picture, or None when it is behind the lens."""
    un = lambda v: v / np.linalg.norm(v); a, f = np.radians(NEAR['at']), np.radians(NEAR['face']); c = np.array([np.sin(a), -np.cos(a), 0]) * NEAR['r'] + [0, 0, floor - 0.05]; s = np.array([np.cos(f), np.sin(f), 0]) * NEAR['w'] / 2; q = np.array([c - s, c + s, c + s + [0, 0, NEAR['h']], c - s + [0, 0, NEAR['h']]])
    fw = un(at - cam); x = un(np.cross(fw, [0, 0, 1.0])); y = np.cross(x, fw); d = q - cam; z = d @ fw; k = lens / 24 * H; return None if z.min() < 0.05 else np.stack([W / 2 + k * (d @ x) / z, H / 2 - k * (d @ y) / z], 1)


def init(act):
    global Z, RIG, LOOK, FACE, V, Q, ET
    import etch as ET
    import preview as V
    import quick as Q
    from stage import Look, Rig
    Z = dict(np.load(act)); Z['cloth'] = dict(np.load(act[:-4] + '_cloth.npz')); RIG = Rig(); LOOK = Look(RIG); FACE = V.X.Face()


def one(a):
    f, src, out = a; him = cv2.imread(src, cv2.IMREAD_UNCHANGED).astype(np.float32) / 255; H, W = him.shape[:2]; cam, at = np.array(Z['cam'][f - 1]), np.array(Z['cam_at'][f - 1]); q = sheet(cam, at, float(Z['cam_lens']), float(Z['floor']), W, H)
    if q is None:
        return None
    m = np.zeros((H, W), np.uint8); cv2.fillConvexPoly(m, np.round(np.clip(q, -9000, 9000) * 16).astype(np.int32), 255, cv2.LINE_AA, 4); m = cv2.GaussianBlur(m, (0, 0), H / 1080 * 5).astype(np.float32) / 255
    if (m * him[..., 3]).max() < 0.02:
        return None
    pts, _ = V.points(RIG, LOOK, FACE, Z, np.array([f - 1])); un = lambda v: v / np.linalg.norm(v); fw = un(at - cam); x = un(np.cross(fw, [0, 0, 1.0])); y = np.cross(x, fw); s = 2; k = float(Z['cam_lens']) / 24 * H * s; P, T, C_, n0 = [], [], [], 0
    for n, v in pts.items():
        g = LOOK.parts[n]['q']; d = v[0].astype(float) - cam; z = d @ fw; P.append(np.stack([W * s / 2 + k * (d @ x) / z, H * s / 2 - k * (d @ y) / z, 1 / z], 1)); T.append((np.concatenate([g[:, [0, 1, 2]], g[:, [0, 2, 3]]]) if g.shape[1] == 4 else g) + n0); n0 += len(v[0]); C_.append(np.tile(np.array([n.startswith(WORN), n.startswith('glasses'), n.startswith('hand')], np.float32), (len(v[0]), 1)))
    P = np.concatenate(P); part, zb = Q.draw(P, np.zeros((1, 3)), np.concatenate(C_), np.concatenate(T).astype(np.int64), W * s, H * s, 4); on = zb > 0; z = np.where(on, 1 / np.maximum(zb, 1e-6), 9.0).astype(np.float32); line, jump, _, _ = ET.lines(z, on, 1.5 * H / 1080 * s / 2 + 0.5, 0.0150, H * s * 0.075)
    al = him[..., 3]; big = cv2.resize(al, (W * s, H * s), interpolation=cv2.INTER_CUBIC); u = H * s / 1080; n_, lab, st, _ = cv2.connectedComponentsWithStats((big < 0.5).astype(np.uint8)); gaps = np.isin(lab, [i for i in range(1, n_) if st[i, 4] < (14 * u) ** 2]); big = np.where(cv2.dilate(gaps.astype(np.uint8), np.ones((7, 7), np.uint8)) > 0, 1, big).astype(np.float32); soft = lambda m: cv2.GaussianBlur(m.astype(np.float32), (0, 0), 1.2 * u); worn, hand = soft(part[..., 0] > 0.5), part[..., 2] > 0.5
    ink = cv2.resize(np.clip(np.maximum.reduce([0.62 * line * worn, 0.7 * jump * np.clip(worn + soft(cv2.dilate(hand.astype(np.uint8), np.ones((5, 5), np.uint8))), 0, 1), ET.trace(big, 2.6 * u, 1.6 * u), 0.85 * ET.trace(part[..., 1] > 0.5, 1.7 * u, 1.0 * u)]), 0, 1), (W, H), interpolation=cv2.INTER_AREA); glow = cv2.GaussianBlur(ink, (0, 0), H / 1080 * 5); rgb = him[..., :3]; lum = (rgb @ np.array([0.11, 0.59, 0.30], np.float32))[..., None]; bgr = MINT[::-1]
    body = np.clip(lum, 0, 1) ** 0.85 * np.array([0.74, 0.78, 0.40]) + np.array([0.100, 0.070, 0.025]); seen = body * (1 - ink[..., None]) + bgr * ink[..., None] + bgr * glow[..., None] * 0.30; a2 = np.clip(np.maximum(al * 0.90, np.maximum(ink, glow * 0.35)), 0, 1)
    o = np.empty_like(him); mm = m[..., None]; A = al * (1 - m) + a2 * m; C = rgb * (al * (1 - m))[..., None] + seen * (a2 * m)[..., None]; o[..., :3] = C / np.maximum(A, 1e-4)[..., None]; o[..., 3] = A; cv2.imwrite(os.path.join(out, os.path.basename(src)), (np.clip(o, 0, 1) * 255 + 0.5).astype(np.uint8)); return f


if __name__ == '__main__':
    act, src, out = sys.argv[1:4]; J = int(sys.argv[sys.argv.index('--jobs') + 1]) if '--jobs' in sys.argv else 4; os.makedirs(out, exist_ok=True); fs = sorted(x for x in os.listdir(src) if x.endswith('.png'))
    with Pool(J, init, (act,)) as p:
        r = [x for x in p.imap(one, [(int(x[2:6]), os.path.join(src, x), out) for x in fs]) if x]
    print('THROUGH THE GLASS', len(r), 'frames', (min(r), max(r)) if r else '')
