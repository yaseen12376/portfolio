"""What is etched in the Hero's sheets of glass: him, as a detector's layers have him. Lines only, white on black, 1 x 2.

  python etch.py <act.npz> <frame>      writes build/3d/character/P/anim/etch/depth.png and points.png

depth: his shape in steps of equal distance, like the lines on a map; his head drawn plainly (rings across a face look like a mask).  points: the seventeen points a pose model finds, joined, and the corners of his box."""
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import preview as V
import quick as Q
from stage import *

W, H, SS = 1024, 2048, 2
EYES = {'eye.L': (0.052, -0.150, 0.748), 'eye.R': (-0.052, -0.150, 0.748), 'nose': (0.0, -0.205, 0.702), 'ear.L': (0.140, -0.02, 0.728), 'ear.R': (-0.140, -0.02, 0.728)}


def lines(z, on, k=1.0, step=0.0165, least=0):
    """From how far each point of a picture is: lines of equal distance, where one part passes before another, and his outline. k: pixels for a hair's breadth."""
    w = on.astype(np.float32); g = lambda a, s: cv2.GaussianBlur(a, (0, 0), s); zs = np.where(on, g(z * w, 2.5 * k) / np.maximum(g(w, 2.5 * k), 1e-4), z.max()).astype(np.float32); edge = cv2.morphologyEx(on.astype(np.uint8), cv2.MORPH_GRADIENT, np.ones((3, 3), np.uint8)).astype(np.float32)
    u = zs / step; gx, gy = cv2.Sobel(zs, cv2.CV_32F, 1, 0) / 8, cv2.Sobel(zs, cv2.CV_32F, 0, 1) / 8; s = np.hypot(gx, gy) / step; d_ = np.abs(u - np.round(u)) / np.maximum(s, 1e-5); crowd = np.clip(1 - s * 4.5 * k, 0, 1); line = np.clip(0.95 * k + 1.0 - d_, 0, 1) * on * crowd
    if least:      # no small loops: one on his chin looks like an open mouth
        n, lab, st, _ = cv2.connectedComponentsWithStats((line > 0.12).astype(np.uint8), connectivity=8); line = line * ~((np.maximum(st[:, 2], st[:, 3]) < least) & (np.arange(n) > 0))[lab]
    return line, np.clip(s * 7 * k - 5.0, 0, 1) * on, np.clip(g(edge, 1.1 * k) * 1.3 * k, 0, 1), edge


def trace(m, wide, soft):
    """One even line round a shape (a mask), its corners rounded by `soft`."""
    g = cv2.GaussianBlur(m.astype(np.float32), (0, 0), soft); s = np.hypot(cv2.Sobel(g, cv2.CV_32F, 1, 0), cv2.Sobel(g, cv2.CV_32F, 0, 1)) / 8; return np.clip(wide / 2 + 0.5 - np.abs(g - 0.5) / np.maximum(s, 1e-6), 0, 1) * (s > 1e-4)


def comb(m, k):
    """A few sweeping lines through his hair, up from the brow and over to one side."""
    ys, xs = np.nonzero(m); x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max(); o = np.zeros(m.shape, np.float32); u = np.linspace(0, 1, 40)
    for i in range(9):
        a = i / 8; px = x0 + (x1 - x0) * (0.06 + 0.80 * a + 0.13 * u + 0.05 * np.sin(np.pi * u)); py = y0 + (y1 - y0) * (0.60 - 0.10 * np.sin(np.pi * a) - 0.60 * np.sin(u * np.pi / 2) * (0.72 + 0.28 * np.sin(np.pi * min(1, a + 0.1)))); cv2.polylines(o, [np.round(np.stack([px, py], 1) * 8).astype(np.int32)], False, 1.0, max(1, round(1.6 * k)), cv2.LINE_AA, 3)
    return o * cv2.erode(m.astype(np.uint8), np.ones((int(9 * k),) * 2, np.uint8))


def portrait(ids, name, dark, k):
    """His head: the outline of his hair, his glasses, eyes, brows, beard and smile. ids: which part each point of the picture shows; dark: how much beard."""
    of = lambda *n: np.isin(ids, [i + 1 for i, x in enumerate(name) if x.startswith(n)]); fill = lambda m, s: np.clip((cv2.GaussianBlur(m.astype(np.float32), (0, 0), s) - 0.5) * 4 * k + 0.5, 0, 1); glasses, hair, brow, iris, pupil, mouth, teeth = of('glasses'), of('hair'), of('brow'), of('iris', 'pupil'), of('pupil'), of('teeth', 'gum', 'tongue'), of('teeth'); white = of('sclera') | iris; skin = of('skin') | glasses
    n, lab, st, _ = cv2.connectedComponentsWithStats(hair.astype(np.uint8)); hair = lab == 1 + st[1:, 4].argmax()
    b = cv2.GaussianBlur(np.where(of('skin'), dark, 0).astype(np.float32), (0, 0), 7 * k) / np.maximum(cv2.GaussianBlur(of('skin').astype(np.float32), (0, 0), 7 * k), 1e-3); beard = (b > 0.5) & of('skin'); n, lab, st, _ = cv2.connectedComponentsWithStats(beard.astype(np.uint8)); beard = np.isin(lab, [i for i in range(1, n) if st[i, 4] > 3000 * k * k])
    face = np.isin(ids, [i + 1 for i, x in enumerate(name) if x.startswith(('skin', 'nape'))]); clear = fill(brow, 3 * k); w = lambda m, wide, soft: trace(m, wide * k, soft * k)      # his skin takes the light; hair, brows and beard stay dark, as they are
    tint = np.maximum.reduce([0.26 * fill(face & ~beard, 2.5 * k) * (1 - clear), 0.62 * fill(white, 1.5 * k) * (1 - fill(iris, 1.5 * k)), 0.62 * fill(teeth, 1.5 * k)])
    strands = 0.30 * comb(hair, k)
    return np.maximum.reduce([tint, strands, 0.80 * w(hair, 3.4, 5), 0.45 * w(beard, 2.2, 8), 0.55 * w(brow, 2.0, 4), 1.0 * w(glasses, 3.0, 1.4), 0.85 * w(iris, 2.6, 1.5), 0.75 * fill(pupil, 1.5 * k), 0.70 * w(white, 2.2, 2.0), 0.80 * w(mouth, 2.6, 2.0)])


def main():
    d = dict(np.load(sys.argv[1])); f = int(sys.argv[2]) - 1; c = sys.argv[1][:-4] + '_cloth.npz'; d['cloth'] = dict(np.load(c)) if os.path.exists(c) else None; rig = Rig(); look = Look(rig); pts, p = V.points(rig, look, V.X.Face(), d, np.array([f])); p = p[0]
    cam, at = np.array(d['cam'][f]), np.array(d['cam_at'][f]); fw = unit(at - cam); x = unit(np.cross(fw, [0, 0, 1.0])); top = max(v[0][:, 2].max() for v in pts.values()); fl = rig.floor; mid = p[0] * [1, 1, 0]; k = H * SS / 1.42      # (1.42 units high)
    put = lambda q: np.stack([W * SS / 2 + k * ((q - mid) @ x), H * SS - k * (q[:, 2] - fl + 0.02), 1 / (3.0 + (q - mid) @ (fw * [1, 1, 0]))], 1); P, C, T_, n0 = [], [], [], 0; name = list(pts); skin = np.asarray(look.parts['skin']['col']); lum = skin.mean(1); full = np.quantile(lum, 0.97)
    for n, v in pts.items():
        q = look.parts[n]['q']; t = np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]]) if q.shape[1] == 4 else q; P.append(put(v[0].astype(float))); T_.append(t + n0); n0 += len(v[0]); C.append(np.stack([np.full(len(v[0]), (name.index(n) + 1) / 255), np.clip((full - lum) / (0.55 * full), 0, 1) if n == 'skin' else np.zeros(len(v[0])), np.isin(n, ('skin', 'hair', 'nape', 'teethU', 'teethD', 'tongue', 'gumU', 'gumD')) * np.ones(len(v[0]))], 1).astype(np.float32))
    P = np.concatenate(P); im, zb = Q.draw(P, np.zeros((1, 3)), np.concatenate(C), np.concatenate(T_).astype(np.int64), W * SS, H * SS, 16); on = zb > 0; solid = cv2.morphologyEx(on.astype(np.uint8), cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (45, 45))) > 0; z = np.where(on, 1 / np.maximum(zb, 1e-6), 3.4).astype(np.float32)
    line, jump, rim, edge = lines(z, on, SS); ids = np.round(im[..., 0] * 255).astype(int); body = np.isin(ids, [i + 1 for i, x in enumerate(name) if x.startswith(('sweater', 'trousers', 'hem', 'cuff', 'crew', 'tee', 'hand', 'upper', 'sole', 'lace'))]); on_ = np.where(np.arange(H * SS)[:, None] < put(p[IX['head']][None])[0, 1], solid, on); rim = trace(on_, 3.4 * SS, 1.6 * SS); chin = on_ & ~body; head = portrait(np.where(on_, ids, 0), name, im[..., 1], SS); hd = d['R'][f, IX['head']]; a_ = np.radians(np.linspace(12, 168, 24)); nose = put(p[IX['head']] + (np.stack([0.023 * np.cos(a_), 0 * a_ - 0.205, 0.697 - 0.015 * np.sin(a_)], 1) - rig.J[IX['head']]) @ hd.T); nl = np.zeros(on.shape, np.float32); cv2.polylines(nl, [np.round(nose[:, :2] * 8).astype(np.int32)], False, 0.75, 5, cv2.LINE_AA, 3); low = cv2.GaussianBlur(body.astype(np.float32), (0, 0), 2.0)
    out = os.path.join(D, 'P', 'anim', 'etch'); os.makedirs(out, exist_ok=True); save = lambda n, a: cv2.imwrite(os.path.join(out, n + '.png'), cv2.resize((np.clip(a, 0, 1) * 255).astype(np.uint8), (W, H), interpolation=cv2.INTER_AREA))
    save('depth', np.maximum.reduce([0.62 * line * low, 0.8 * jump * low, rim, head, nl, 0.75 * trace(chin, 2.8 * SS, 2.0 * SS)]))
    a = (0.30 * rim).astype(np.float32); hd = d['R'][f, IX['head']]; J = rig.J; q = {n: p[IX['head']] + hd @ (np.array(v) - J[IX['head']]) for n, v in EYES.items()}; q.update({n + s: p[IX[b + s]] for s in ('.L', '.R') for n, b in (('sh', 'uparm'), ('el', 'loarm'), ('wr', 'hand'), ('hp', 'thigh'), ('kn', 'shin'), ('an', 'foot'))}); Z = {n: put(v[None])[0, :2] for n, v in q.items()}; I = lambda v: tuple(int(round(e * 8)) for e in v)
    for i, j in (('nose', 'eye.L'), ('nose', 'eye.R'), ('eye.L', 'ear.L'), ('eye.R', 'ear.R'), ('sh.L', 'sh.R'), ('hp.L', 'hp.R'), *[(m + s, n + s) for s in ('.L', '.R') for m, n in (('sh', 'el'), ('el', 'wr'), ('sh', 'hp'), ('hp', 'kn'), ('kn', 'an'))]):
        cv2.line(a, I(Z[i]), I(Z[j]), 0.75, 7, cv2.LINE_AA, 3)
    for v in Z.values():
        cv2.circle(a, I(v), 20 * 8, 0.0, -1, cv2.LINE_AA, 3); cv2.circle(a, I(v), 15 * 8, 1.0, -1, cv2.LINE_AA, 3)
    ys, xs = np.nonzero(on); m = 46; x0, x1, y0, y1 = xs.min() - m, xs.max() + m, ys.min() - m, min(ys.max() + m, H * SS - 12); c_ = 150
    for cx, sx in ((x0, 1), (x1, -1)):
        for cy, sy in ((y0, 1), (y1, -1)):
            cv2.line(a, (cx, cy), (cx + sx * c_, cy), 1.0, 11, cv2.LINE_AA); cv2.line(a, (cx, cy), (cx, cy + sy * c_), 1.0, 11, cv2.LINE_AA)
    save('points', a); print('ETCHED', out)


if __name__ == '__main__':
    main()
