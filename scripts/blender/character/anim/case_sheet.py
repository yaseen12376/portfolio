"""Clay of the case study's pieces beside a drawn jar, without the graphics card.   python case_sheet.py <act.npz> <out.jpg> [--frames 0,20,.. | --every 15] [--cols 6] [--h 420] [--box l,t,r,b] [--film out.mp4]"""
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import quick as Q
from acts import case_set as G
from stage import *

arg = Q.V.arg
W, H = 1440, 900


def on_page(p, loc, at, lens, mid=(720, 450)):
    z = unit(at - loc); x = unit(np.cross(z, [0, 0, 1.0])); y = np.cross(x, z); k = lens / 24 * H; d = np.asarray(p, float) - loc; return np.stack([mid[0] + k * (d @ x) / (d @ z), mid[1] - k * (d @ y) / (d @ z)], -1)


def jar(im, glass, f, loc, at, lens, fl, ss=2):
    """The base and the glass as lines and a sheen. glass: G.Glass or None (it stands on the base)."""
    from scipy.spatial import ConvexHull
    lay = Image.new('RGBA', (im.width, im.height)); d = ImageDraw.Draw(lay); a = np.linspace(0, 2 * np.pi, 73)[:-1]; c, M = (np.array(G.ON) + [0, 0, fl], np.eye(3)) if glass is None else (glass.c[f], glass.M[f]); pr = lambda p: on_page(p, loc, at, lens)
    ring = lambda r, z: np.stack([r * np.cos(a), r * np.sin(a), 0 * a + z], 1); hull = lambda p: [tuple(q) for q in p[ConvexHull(p).vertices]]
    base = np.concatenate([ring(G.BASE, 0), ring(G.BASE, G.BASE_H)]) + [0, 0, fl]; d.polygon(hull(pr(base)), fill=(96, 62, 40, 255)); d.polygon([tuple(q) for q in pr(ring(G.BASE * 0.86, G.BASE_H) + [0, 0, fl])], fill=(58, 40, 30, 255), outline=(235, 200, 130, 255))
    v = [ring(G.RIM, z) for z in np.linspace(0, G.WALL, 6)] + [ring(G.RIM * np.cos(e), G.WALL + G.RIM * np.sin(e)) for e in np.linspace(0.1, 1.5, 9)]; v = np.concatenate(v) @ M.T + c; d.polygon(hull(pr(v)), fill=(150, 190, 235, 42), outline=(190, 215, 250, 255)); d.line([tuple(q) for q in pr(np.vstack([ring(G.RIM, 0), ring(G.RIM, 0)[:1]]) @ M.T + c)], fill=(190, 215, 250, 200), width=2)
    b = pr((c + M[:, 2] * G.TALL)[None])[0]; r = G.BALL * G.SIZE * 1.03; d.ellipse((b[0] - r, b[1] - r, b[0] + r, b[1] + r), fill=(170, 205, 245, 120), outline=(215, 232, 255, 255)); return Image.alpha_composite(im, lay)


def main():
    path, out = sys.argv[1:3]; d = dict(np.load(path)); c_ = path[:-4] + '_cloth.npz'; d['cloth'] = dict(np.load(c_)) if os.path.exists(c_) and '--bones' not in sys.argv else None; rig = Rig(); look = Look(rig); face = Q.V.X.Face(); film = arg('--film', '')
    fr = np.array([int(x) for x in arg('--frames', '').split(',')]) if '--frames' in sys.argv else np.arange(0, len(d['R']), int(arg('--every', 1 if film else 15))); l, t, r, b = (int(x) for x in arg('--box', '300,0,900,640').split(',')); h = int(arg('--h', 420)); w = round(h * (r - l) / (b - t)); w += w % 2; gl = G.Glass(d['glass_c'], d['glass_lean'], 0 * d['glass_c'][:, 0], rig.floor) if 'glass_c' in d else None; ims = []
    pipe = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{w}x{h}', '-r', str(30 / int(arg('--every', 1))), '-i', '-', '-pix_fmt', 'yuv420p', '-crf', '18', film], stdin=subprocess.PIPE) if film else None
    for a in range(0, len(fr), 40):
        g = fr[a:a + 40]; pts, p = Q.V.points(rig, look, face, d, g)
        for k, f in enumerate(g):
            cam = d['cam'][f].astype(float), d['cam_at'][f].astype(float), float(d['cam_lens']); him = Q.picture(look, pts, k, dict(loc=cam[0], at=cam[1], lens=cam[2], cut=1), W, H); im = Image.new('RGBA', (W, H), (26, 22, 40, 255)); near = gl is not None and f / 30 > 0 and np.abs(gl.c[f] - np.array(G.ON) - [0, 0, rig.floor]).max() > 1e-4
            if '--arrow' in sys.argv:      # (the page's end: the card's edge and its round arrow, no jar)
                d_ = ImageDraw.Draw(im); q = on_page(np.array([[-1.6, 0.16, rig.floor + 0.98], [-0.20, 0.16, rig.floor + 0.50], G.ARROW + [0, 0, rig.floor]]), *cam); d_.rounded_rectangle((*q[0], *q[1]), 24, fill=(34, 30, 50, 255), outline=(80, 74, 104, 255)); x_, y_ = q[2]; d_.ellipse((x_ - 26, y_ - 26, x_ + 26, y_ + 26), fill=(70, 62, 96, 255)); d_.text((x_ - 4, y_ - 6), '>', fill=(255, 255, 255)); im = Image.alpha_composite(im, him)
            im = im if '--arrow' in sys.argv else Image.alpha_composite(im, him) if near or gl is None else im
            if '--arrow' not in sys.argv:
                back = gl is None and d['root'][f, 1] > 0.12; im = Image.alpha_composite(im, him) if back else im; im = jar(im, gl, f, *cam, rig.floor); im = im if back or (near and gl is not None) else Image.alpha_composite(im, him)
            im = im.convert('RGB').crop((l, t, r, b)).resize((w, h), Image.LANCZOS)
            if pipe:
                pipe.stdin.write(im.tobytes()); continue
            ImageDraw.Draw(im).text((8, 6), f'{f / 30:.2f} s', fill=(255, 230, 120)); ims.append(im)
    if pipe:
        pipe.stdin.close(); pipe.wait(); return
    n = int(arg('--cols', 6)); s = Image.new('RGB', (n * (w + 4), -(-len(ims) // n) * (h + 4)), (90, 90, 100)); [s.paste(im, ((i % n) * (w + 4), (i // n) * (h + 4))) for i, im in enumerate(ims)]; s.save(out, quality=88); print('SHEET', s.size)


if __name__ == '__main__':
    main()
