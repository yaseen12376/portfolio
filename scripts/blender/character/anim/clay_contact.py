"""Contact in clay, in its room: he leans, you tap the sheet, he brings it, and it flies to you and opens.

  python clay_contact.py <A: dir of the acts> <room: room_all.png, resume.png> <out dir> [--part 1/4] [--frames a,b,..] [--bones]

Writes f_0001.png ... at 1440 x 900, 30 a second. Until the page itself has this layout, the room is a picture of the drawn idea."""
import os
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy.ndimage import zoom

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import quick as Q
from acts.moves import S5, slerp, ss, unit
from clear import facing
from stage import *

V = Q.V
W, H = 1440, 900
HIM = (806, 974, 228, 838)          # where he leans on the page: left, right, top, the floor under his toes
CARD = (978, 352, 1330, 838)
OPEN, FLY = (374, 452, 772), 0.84   # where the page ends up: middle, height; and how long it flies
BEFORE, AFTER = 66, 60              # frames of him leaning, before the tap and at the end


class Cam:
    def __init__(self, d):
        self.loc = d['cam'][0].astype(float); at = d['cam_at'][0].astype(float); self.k = float(d['cam_lens']) / 24 * 900; self.z = unit(at - self.loc); self.x = unit(np.cross(self.z, [0, 0, 1.0])); self.y = np.cross(self.x, self.z); self.s, self.o = 1.0, np.zeros(2)

    def see(self, p):
        q = p - self.loc; dz = q @ self.z; return np.stack([self.o[0] + self.s * self.k * (q @ self.x) / dz, self.o[1] - self.s * self.k * (q @ self.y) / dz, 1 / dz], -1)

    def back(self, px, dz):
        """The point seen at px, dz away."""
        return self.loc + dz * (self.z + self.x * (px[0] - self.o[0]) / self.s / self.k - self.y * (px[1] - self.o[1]) / self.s / self.k)


def rast(P, C, T, box, k=2):
    x0, y0, x1, y1 = box; P = P.copy(); P[:, 0] = (P[:, 0] - x0) * k; P[:, 1] = (P[:, 1] - y0) * k; return Q.draw(P, np.zeros((1, 3)), C.astype(np.float32), T.astype(np.int64), (x1 - x0) * k, (y1 - y0) * k, 16)


def light(c, N, to):
    e = np.maximum((N * to).sum(1), 0); key, rim = unit(-0.75 * c.x + 0.65 * c.y - 0.85 * c.z), unit(0.9 * c.x + 0.35 * c.y + 0.7 * c.z); return 0.30 + 0.62 * np.maximum(N @ key, 0) + 0.18 * np.maximum(N[:, 2], 0) + 0.55 * np.maximum(N @ rim, 0) * (1 - e) ** 2


def him(c, look, pts, k, box):
    P, C, T, n0 = [], [], [], 0
    for n, v in pts.items():
        p = v[k].astype(float); q = look.parts[n]['q']; N = facing(p, q); to = unit(c.loc - p); N = N * np.sign((N * to).sum(1, keepdims=True) + 1e-9) if n.startswith(('brow', 'hem')) else N; C.append(np.clip((np.asarray(look.parts[n]['col']) * 1.15 + 0.02) * light(c, N, to)[:, None], 0, 1) ** (1 / 2.2)); P.append(c.see(p)); T.append(np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]]) + n0); n0 += len(p)
    return rast(np.concatenate(P), np.concatenate(C), np.concatenate(T), box)


class Sheet:
    """The printed page on its bent shape: drawn as places on the page, the print is looked up after."""

    def __init__(self, s, pic, n=5):
        self.n = n; h, w = 21, 15; self.h, self.w = (h - 1) * n + 1, (w - 1) * n + 1; i = np.arange(self.h * self.w).reshape(self.h, self.w); self.q = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4); self.t = np.concatenate([self.q[:, [0, 1, 2]], self.q[:, [0, 2, 3]]]); u, v = np.meshgrid(np.linspace(0, 1, self.w), np.linspace(0, 1, self.h)); self.u, self.v = u.ravel(), v.ravel(); im = Image.open(pic).convert('RGB'); im = im.crop((105, 18, 894, 1135)) if im.size == (1000, 1414) else im; self.pic = {k: np.asarray(im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)).astype(np.float32) / 255 for k in (1.0, 0.5, 0.25, 0.14)}

    def fine(self, v):
        g = v.reshape(21, 15, 3).astype(float); return np.stack([zoom(g[..., j], (self.h / 21, self.w / 15), order=3, mode='nearest', grid_mode=False) for j in range(3)], -1).reshape(-1, 3)

    def draw(self, c, v, box, glow=1.0):
        p = self.fine(v); P = c.see(p); N = facing(p, self.q); to = unit(c.loc - p); front = (N * to).sum(1); L = np.clip(light(c, N * np.sign(front + 1e-9)[:, None], to) * 0.80 + 0.20, 0, 1.05) * glow; im, zb = rast(P, np.stack([self.u, self.v, np.clip(L, 0, 1.3) / 1.3], 1), self.t, box)
        size = np.linalg.norm(P[-self.w] - P[0]) / 1122; k = next((k for k in (0.14, 0.25, 0.5, 1.0) if k >= size * 1.6), 1.0); t = self.pic[k]; col = cv2.remap(t, (im[..., 0] * (t.shape[1] - 1)).astype(np.float32), ((1 - im[..., 1]) * (t.shape[0] - 1)).astype(np.float32), cv2.INTER_LINEAR); back = rast(P, np.repeat((front > 0).astype(float)[:, None], 3, 1), self.t, box)[0][..., :1]
        col = np.where(back > 0.5, col, 0.93); lit = im[..., 2:3] * 1.3; return np.clip((np.clip(col, 0, 1) ** 2.2 * lit) ** (1 / 2.2), 0, 1), zb


def flight(c, s, v, r, fps=30):
    """The sheet from the frame it leaves his fingers (r): its points, a frame each, until it lies open before you."""
    q = v[r].astype(float); m = q.mean(0); g = q.reshape(21, 15, 3); R0 = np.stack([unit(g[:, -1].mean(0) - g[:, 0].mean(0)), unit(g[-1].mean(0) - g[0].mean(0)), np.zeros(3)], 1); R0[:, 1] = unit(R0[:, 1] - R0[:, 0] * (R0[:, 0] @ R0[:, 1])); R0[:, 2] = np.cross(R0[:, 0], R0[:, 1]); loc = (q - m) @ R0
    R1 = np.stack([c.x, c.y, -c.z], 1); n = round(FLY * fps); u = np.arange(1, n + 40) / n; e = np.clip(u, 0, 1); flat = np.stack([np.tile(np.linspace(-0.1, 0.1, 15), 21), np.repeat(np.linspace(-0.1415, 0.1415, 21), 15), np.zeros(315)], 1); a = c.see(m); a_ = c.see(v[r - 2].astype(float).mean(0)); v0 = (a[:2] - a_[:2]) / 2 * n * 0.55; dz0, dz1 = 1 / a[2], c.s * c.k * 0.283 / OPEN[2]
    h = lambda p0, p1, w0: p0 * (2 * e**3 - 3 * e**2 + 1)[:, None] + w0 * (e**3 - 2 * e**2 + e)[:, None] + p1 * (3 * e**2 - 2 * e**3)[:, None]; px = h(a[:2], np.array(OPEN[:2], float), v0); dz = np.exp(np.log(dz0) + (np.log(dz1) - np.log(dz0)) * S5(0.02, 1.0, e)); w = 1 - (1 - e) ** 2.2; R = slerp(np.repeat(R0[None], len(u), 0), np.repeat(R1[None], len(u), 0), w); bend = np.exp(-e * 5)[:, None, None] * (1 - e)[:, None, None]
    return np.stack([c.back(px[i], dz[i]) for i in range(len(u))])[:, None] + np.einsum('fij,fpj->fpi', R, flat[None] + (loc - flat)[None] * bend)


def arrow(im, x, y, press):
    k = 1.0 - 0.14 * press; p = [(0, 0), (0, 21), (5, 16.5), (8.6, 24.5), (12, 23), (8.6, 15.4), (15, 15)]; m = Image.new('RGBA', (W * 2, H * 2)); d = ImageDraw.Draw(m); q = [((x + a * k) * 2, (y + b * k) * 2) for a, b in p]; d.polygon(q, fill=(250, 250, 255, 255)); d.line(q + q[:2], fill=(20, 16, 34, 255), width=3, joint='curve'); im.alpha_composite(m.resize((W, H), Image.LANCZOS))


def main(A, room, out):
    os.makedirs(out, exist_ok=True); rig = Rig(); look = Look(rig); face = V.X.Face(); D_ = {}
    for n in ('leans', 'act'):
        d = dict(np.load(f'{A}/contact_{n}.npz')); f = f'{A}/contact_{n}_cloth.npz'; d['cloth'] = dict(np.load(f)) if os.path.exists(f) and '--bones' not in sys.argv else None; D_[n] = d
    a, l = D_['act'], D_['leans']; sh = np.load(f'{A}/contact_act_sheet.npz'); sv = sh['v']; r = int(sh['held'][1]); nl, na = len(l['R']), len(a['R']); c = Cam(a); pts, _ = V.points(rig, look, face, l, np.array([0])); q = np.concatenate([c.see(v[0]) for v in pts.values()]); lo, hi = q.min(0), q.max(0); k = (HIM[3] - HIM[2]) / (hi[1] - lo[1]); c.s = k; c.o = np.array([(HIM[0] + HIM[1]) / 2 - k * (lo[0] + hi[0]) / 2, HIM[3] - k * hi[1]])
    page = Sheet(sh, room + '/resume.png'); fly = flight(c, page, sv, r); seq = [('leans', (nl - 1 - BEFORE + i) % (nl - 1)) for i in range(BEFORE)] + [('act', i) for i in range(na)] + [('leans', 1 + i) for i in range(AFTER)]; N = len(seq); want = np.arange(N); g = lambda n: next((sys.argv[i + 1] for i, x in enumerate(sys.argv) if x == n), None)
    if g('--part'):
        i, m = map(int, g('--part').split('/')); want = np.array_split(want, m)[i - 1]
    if g('--frames'):
        want = np.array([int(x) for x in g('--frames').split(',')])
    bg = Image.open(room + '/room_all.png').convert('RGBA'); x0, y0, x1, y1 = CARD; mask = Image.new('L', (W, H), 0); ImageDraw.Draw(mask).rounded_rectangle(CARD, 22, fill=255); box = (380, 150, 1130, 900); font = None; lie = c.see(sv[0].astype(float)); mid = lie[:, :2].mean(0); print('N', N, 'tap at', BEFORE, 'leaves his hand at', BEFORE + r, '; the sheet on the floor: x %.0f..%.0f y %.0f..%.0f' % (lie[:, 0].min(), lie[:, 0].max(), lie[:, 1].min(), lie[:, 1].max()))
    try:
        from PIL import ImageFont; font = ImageFont.truetype('segoeui.ttf', 14); bold = ImageFont.truetype('segoeuib.ttf', 14)
    except OSError:
        pass
    for name in ('leans', 'act'):
        fs = [i for i in want if seq[i][0] == name]
        for b in range(0, len(fs), 24):
            some = fs[b:b + 24]; idx = np.array([seq[i][1] for i in some]); d = D_[name]; pts, p = V.points(rig, look, face, d, idx)
            for j, i in enumerate(some):
                f = i - BEFORE; im, zb = him(c, look, pts, j, box); al = (zb > 0).astype(float); s3 = sv[np.clip(f, 0, r)]; over = None
                if f <= r:
                    hov = float(ss(-20, -12, np.array(float(f))) * (1 - ss(2, 14, np.array(float(f))))); si, sz = page.draw(c, s3, box, 1 + 0.10 * hov); on = sz > 1e-9; top = on & (sz > zb); im = np.where(top[..., None], si, im); al = np.maximum(al, on * 1.0)
                else:
                    over = page.draw(c, fly[f - r - 1 if f - r - 1 < len(fly) else -1], (0, 0, W, H), 1.0 + 0.18 * float(ss(r + 5, r + 22, np.array(float(f)))))
                g_ = Image.fromarray((np.clip(np.dstack([im, al]), 0, 1) * 255).astype(np.uint8), 'RGBA').resize((box[2] - box[0], box[3] - box[1]), Image.LANCZOS); L = Image.new('RGBA', (W, H)); L.paste(g_, box[:2]); o = bg.copy()
                sd = Image.new('L', (W, H), 0); dr = ImageDraw.Draw(sd)      # his shadow and his picture in the floor
                for s in 'LR':
                    for bone in ('foot.', 'toe.'):
                        w = p[j, IX[bone + s]] if p.ndim == 3 else d['joints'][idx[j], IX[bone + s]]; z = w[2] - rig.floor; e = c.see(np.r_[w[:2], rig.floor]); dr.ellipse((e[0] - 40, e[1] - 11, e[0] + 40, e[1] + 11), fill=int(150 * np.exp(-max(z - 0.04, 0) * 9)))
                if f < r:
                    e = c.see(np.c_[s3[:, :2], np.full(len(s3), rig.floor)].astype(float)); up = float(s3[:, 2].mean() - rig.floor); dr.ellipse((e[:, 0].min() - 8, e[:, 1].min() - 3, e[:, 0].max() + 8, e[:, 1].max() + 5), fill=int(130 * np.exp(-max(up - 0.03, 0) * 9)))
                o.paste(Image.new('RGBA', (W, H), (4, 2, 14, 255)), (0, 0), sd.filter(ImageFilter.GaussianBlur(9))); m = L.transpose(Image.FLIP_TOP_BOTTOM); fy = HIM[3] - 4; R_ = Image.new('RGBA', (W, H)); R_.paste(m, (0, 2 * fy - H)); ra = np.asarray(R_.filter(ImageFilter.GaussianBlur(3))).copy(); ra[..., 3] = (ra[..., 3] * 0.20 * np.clip(1 - (np.arange(H) - fy) / 62, 0, 1)[:, None] * (np.arange(H) > fy)[:, None]).astype(np.uint8); o.alpha_composite(Image.fromarray(ra)); o.alpha_composite(L)
                behind = Image.blend(o.filter(ImageFilter.GaussianBlur(7)), bg, 0.55); o.paste(behind, (0, 0), Image.fromarray((np.asarray(mask) * (np.asarray(L.filter(ImageFilter.GaussianBlur(7)))[..., 3] > 2)).astype(np.uint8)))
                t = float(1 - ss(0, 10, np.array(float(f))))
                if t > 0 and font:
                    q_ = Image.new('RGBA', (W, H)); dt = ImageDraw.Draw(q_); dt.text((mid[0] - 88, 876), 'Résumé', font=bold, fill=(244, 242, 250, int(255 * t))); dt.text((mid[0] - 35, 876), '· tap it, he’ll bring it', font=font, fill=(203, 198, 216, int(255 * t))); o.alpha_composite(q_)
                if over is not None:
                    a_ = (over[1] > 0) * 1.0; k_ = float(ss(r + 4, r + 24, np.array(float(f)))); veil = Image.new('RGBA', (W, H), (6, 4, 16, 0)); va = np.zeros((H, W, 4), np.uint8); va[..., :3] = (6, 4, 16); va[..., 3] = (150 * k_ * np.clip(1 - (np.arange(W) - 560) / 260, 0, 1))[None]; o.alpha_composite(Image.fromarray(va)); G_ = Image.fromarray((np.clip(np.dstack([over[0], a_]), 0, 1) * 255).astype(np.uint8), 'RGBA').resize((W, H), Image.LANCZOS); o.paste(Image.new('RGBA', (W, H), (4, 2, 14, 255)), (0, 14), G_.split()[3].filter(ImageFilter.GaussianBlur(16)).point(lambda x: int(x * 0.5))); o.alpha_composite(G_)
                w = S5(-60, -14, np.array(float(f))); x, y = 330 + (mid[0] + 6 - 330) * w, 640 + (mid[1] - 2 - 640) * w - 40 * np.sin(np.pi * w)
                if f > 14:
                    w = S5(14, 70, np.array(float(f))); x, y = x + (300 - x) * w, y + (770 - y) * w
                arrow(o, float(x), float(y), float(ss(-5, -1, np.array(float(f))) * (1 - ss(1, 6, np.array(float(f)))))); o.convert('RGB').save(f'{out}/f_{i + 1:04d}.png', compress_level=1)
    print('DONE', len(want))


if __name__ == '__main__':
    main(*sys.argv[1:4])
