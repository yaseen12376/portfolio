"""The case study, from drawn pictures to what the page loads (src/sections/case-him.js).

  python pack_case.py <dir with him/, over/, case_box.json> <A: dir of the acts> [--q 80] [--only lift,...] [--final]      writes build/assets/character/case/

<set>.bin       its pictures, one after another (WebP): <set>_000 all of him, <set>_000o what of him is nearer than the jar
manifest.json   views: where a view's picture lies (box: parts of the jar's box; by the arrow, px of the page from the arrow's middle)
                sets: how many pictures, how far he has moved up to each (way), and of 'lift' where the glass is in each (three.js: a world matrix by what it does to the glass at rest)
                body: how far he reaches to either side where he waits, row by row; floor: where he stands (parts of the jar's box)"""
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from acts import case_set as G
from case_sheet import on_page
from stage import Rig
from rig import IX
import expressions as X

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), *['..'] * 4)); OUT = os.path.join(ROOT, 'build', 'assets', 'character', 'case')
arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
SETS = dict(stands=('jar', 1), present=('jar', 1), lift=('jar', 1), holds=('jar', 1), lost=('lost', 1), waits=('arrow', 1), next=('arrow', 1), aside=('arrow', 1)); LOOPS = 'stands', 'holds', 'waits', 'aside'
BIN = dict(holds='lift', waits='waits', aside='next')      # with what it is fetched
P = G.P


def glass(d, fl):
    g = G.Glass(d['glass_c'], d['glass_lean'], 0 * d['glass_c'][:, 0], fl); q = g.page(fl); R = q[:, :9].reshape(-1, 3, 3); rest = np.array([0, G.BASE_H / G.K, 0]); t = rest + q[:, 9:] - np.einsum('fji,j->fi', R, rest); off = np.abs(q - np.r_[np.eye(3).ravel(), 0, 0, 0]).max(1) > 1e-4; on = np.nonzero(off)[0]
    return np.concatenate([q[:, :9], t], 1), [int(on[0]), int(on[-1])]


def way(d, n):
    """How far he has moved up to each picture (px of what moves most): what the page paces his way back by."""
    p = np.concatenate([d['joints'], d['joints'][:, IX['head']][:, None] + 0.13 * np.swapaxes(d['R'][:, IX['head']], 1, 2)], 1)[:n] * 445; lid = d['face'][:n, X.CI['blinkL']] * 4
    return np.round(np.r_[0, np.cumsum(np.maximum(np.linalg.norm(np.diff(p, axis=0), axis=2).max(1), np.abs(np.diff(lid))))], 1).tolist()


def clear_of(m):
    """The frames (first, last) in which the glass, as the page sees it, is clear of all that stood under it."""
    e = np.radians(G.PITCH); back, up = np.array([0, np.sin(e), np.cos(e)]), np.array([0, np.cos(e), -np.sin(e)]); eye = np.array([0, G.MID, 0]) + back * G.DIST / G.K; t = np.linspace(0, 2 * np.pi, 48, endpoint=False); ring = lambda r, y: np.c_[r * np.cos(t), np.full(48, y), r * np.sin(t)]
    shape = lambda r: np.vstack([ring(r, 0.13), ring(r, 0.72)] + [ring(r * np.cos(a), 0.73 + r * np.sin(a)) for a in np.linspace(0.2, 1.5, 7)]); see = lambda p: (lambda q: np.c_[q[:, 0], q @ up] / -(q @ back)[:, None])(p - eye); piece = see(shape(0.40)); d = np.c_[np.cos(np.arange(0, np.pi, 0.02)), np.sin(np.arange(0, np.pi, 0.02))].T; a = piece @ d; o = shape(0.431)
    ok = [i for i, q in enumerate(m) if (lambda b: bool(((a.min(0) > b.max(0)) | (b.min(0) > a.max(0))).any()))(see(o @ q[:9].reshape(3, 3) + q[9:]) @ d)]; assert ok == list(range(ok[0], ok[-1] + 1)), 'the glass goes back before the piece'; return [ok[0], ok[-1]]


def main():
    src, A = sys.argv[1:3]; q = int(arg('--q', 80)); os.makedirs(OUT, exist_ok=True); info = json.load(open(f'{src}/case_box.json')); px, B = info['px'], info['box']; fl = Rig().floor; f = f'{OUT}/manifest.json'; old = json.load(open(f)) if os.path.exists(f) else dict(frames={}, bins={}, sets={}); have = [n for n in SETS if os.path.exists(f'{src}/him/{n}_0001.png')]; only = [n for n in arg('--only', ','.join(have)).split(',') if n in have]
    big = lambda a, b: [min(a[0], b[0]), min(a[1], b[1]), max(a[2], b[2]), max(a[3], b[3])]; box = dict(jar=B['jar'], lost=big(B['lost'], B['jar']), arrow=B['arrow']); at0 = lambda v: [round(B[v][0] * px), round(B[v][1] * px)]

    def one(n, i, k):
        p = f'{src}/{k}/{n}_{i + 1:04d}.png'
        if not os.path.exists(p):
            return None
        im = Image.open(p).convert('RGBA'); a = np.asarray(im)[..., 3] > 2
        if not a.any():
            return None
        y, x = np.nonzero(a.any(1))[0], np.nonzero(a.any(0))[0]; b = (int(x[0]), int(y[0]), int(x[-1]) + 1, int(y[-1]) + 1); o = BytesIO(); im.crop(b).save(o, 'WEBP', quality=q, alpha_quality=92, method=4); v = at0(SETS[n][0]); return dict(at=[v[0] + b[0], v[1] + b[1]]), o.getvalue()
    F = {k: v for k, v in old['frames'].items() if v['in'] not in {BIN.get(n, n) for n in only}}; bins = {k: v for k, v in old['bins'].items() if k not in {BIN.get(n, n) for n in only}}; sets = old['sets']
    for part in dict.fromkeys(BIN.get(n, n) for n in only):
        at = 0
        with open(f'{OUT}/{part}.bin', 'wb') as fh:
            for n in [n for n in have if BIN.get(n, n) == part]:
                v, ev = SETS[n]; d = np.load(f'{A}/case_{n}.npz'); N = len(d['R']) - (n in LOOPS); fr = list(range(0, N, ev)); sets[n] = dict(n=len(fr), view=v, every=ev, way=way(d, N)[::ev])      # (a loop's last picture is its first)
                with ThreadPoolExecutor(6) as e:
                    for i, r, o in zip(range(len(fr)), e.map(lambda i: one(n, i, 'him'), fr), e.map(lambda i: one(n, i, 'over'), fr)):
                        assert r, (n, fr[i], 'missing')
                        for name, x in ((f'{n}_{i:03d}', r), (f'{n}_{i:03d}o', o)):
                            if x:
                                F[name] = dict(x[0], file=[at, len(x[1])], **{'in': part}); at += len(x[1]); fh.write(x[1])
                if n == 'lift':
                    m, moves = glass(d, fl); k = [round(float(x) * 30) for x in d['marks']]; sets[n].update(at=dict(down=k[1], shown=k[2], take=k[3]), moves=moves, clear=clear_of(m), glass=np.round(m, 6).tolist())
        bins[part] = at; print(part, round(at / 1e6, 1), 'MB', flush=True)
    d = np.load(f'{A}/case_lift.npz'); jar = lambda q: [round(0.5 + (q[0] - 720) / P, 5), round(0.5 + (q[1] - 450) / P, 5)]; cam = lambda d: (d['cam'][0].astype(float), d['cam_at'][0].astype(float), float(d['cam_lens'])); r0 = d['root'][0]; foot = on_page(np.array([[r0[0], r0[1], fl]]), *cam(d))[0]
    a = np.asarray(Image.open(f'{src}/him/{"stands" if "stands" in have else "lift"}_0001.png').convert('RGBA'))[..., 3] > 128; rows = [(i, np.nonzero(a[i])[0]) for i in range(0, a.shape[0], 8)]; body = [[jar((0, B['jar'][1] + i / px))[1], jar((B['jar'][0] + x[0] / px, 0))[0], jar((B['jar'][0] + x[-1] / px, 0))[0]] for i, x in rows if len(x)]
    n = np.load(f'{A}/case_next.npz'); arrow = on_page((G.ARROW + [0, 0, fl])[None], *cam(n))[0]; views = {}
    for v, b in box.items():
        w, h = b[2] - b[0], b[3] - b[1]; views[v] = dict(px=[round(w * px), round(h * px)], **{'from': [round(b[0] * px), round(b[1] * px)]}, box=[round(b[0] - arrow[0], 2), round(b[1] - arrow[1], 2), w, h] if v == 'arrow' else [*jar(b[:2]), round(w / P, 5), round(h / P, 5)])
        if info.get('down'):      # (that much of it is floor under him: lay_case.py)
            views[v]['down'] = info['down']
        if v != 'arrow':
            views[v].update(reach=round((b[0] + 14 - 720) / P, 5), stands=jar(foot)[0])
    json.dump(dict(clay='--final' not in sys.argv, views=views, sets=sets, bins=bins, frames=F, body=body, floor=jar(foot)[1], foot=[[round(float(r0[0] / G.K), 4), y, round(float(-r0[1] / G.K), 4)] for y in (0, 1.7)]), open(f, 'w'), separators=(',', ':')); L = sets.get('lift', {}); print('MANIFEST', len(F), 'pictures,', {k: v for k, v in views.items()}, 'floor', jar(foot)[1], 'hair', body[0], 'lift', {k: L.get(k) for k in ('n', 'at', 'moves', 'clear')})


if __name__ == '__main__':
    main()
