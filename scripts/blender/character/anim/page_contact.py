"""Contact in clay, for the page: him, and the sheet he carries, on nothing. lay_contact.py puts the floor under them.

  python page_contact.py <A: dir of the acts> <out dir> --box                         first, once: view.json (acts/contact_set.py) and flight.json
  python page_contact.py <A> <out dir> [--px 1.25] [--part 1/6] [--frames act:1,20] [--bones]

leans/him/f_0001.png ..., act/him/... : what is seen; act/sheet/...: white where the sheet is; paper/him/f_0001.png: the sheet alone, as it lies.
flight.json: the sheet in the picture before it leaves his fingers, for the page to throw on (src/sections/contact-sheet.js)."""
import json
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import clay_contact as C
from acts import contact_set as G
from acts.moves import unit
from stage import *

V = C.V
arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
PRINT = os.path.join(os.path.dirname(G.FILE), 'print.png')      # scripts/qa/contact-print.mjs


def load(A):
    r = {}
    for n in G.NAMES:
        d = r[n] = dict(np.load(f'{A}/contact_{n}.npz')); f = f'{A}/contact_{n}_cloth.npz'; d['cloth'] = dict(np.load(f)) if os.path.exists(f) and '--bones' not in sys.argv else None
    return r


def first(rig, look, face, D):
    """The camera, as the page has it: he leans where contact_set.HIM says."""
    c = C.Cam(D['act']); pts, _ = V.points(rig, look, face, D['leans'], np.array([0])); q = np.concatenate([c.see(v[0]) for v in pts.values()]); lo, hi = q.min(0), q.max(0); k = (G.HIM[3] - G.HIM[2]) / (hi[1] - lo[1]); c.s = k; c.o = np.array([(G.HIM[0] + G.HIM[1]) / 2 - k * (lo[0] + hi[0]) / 2, G.HIM[3] - k * hi[1]]); return c


def flight(c, v, r):
    """The sheet as it leaves: its middle on the page and how far away, how fast (em a second), its turn (columns: along its width, up its length, its face; in the
    camera's right, up, towards you), and what is bent about it."""
    q = v[r].astype(float); m = q.mean(0); g = q.reshape(21, 15, 3); R = np.stack([unit(g[:, -1].mean(0) - g[:, 0].mean(0)), unit(g[-1].mean(0) - g[0].mean(0)), np.zeros(3)], 1); R[:, 1] = unit(R[:, 1] - R[:, 0] * (R[:, 0] @ R[:, 1])); R[:, 2] = np.cross(R[:, 0], R[:, 1]); loc = (q - m) @ R; flat = np.stack([np.tile(np.linspace(-0.1, 0.1, 15), 21), np.repeat(np.linspace(-0.1415, 0.1415, 21), 15), np.zeros(315)], 1)
    a, b = c.see(m), c.see(v[r - 2].astype(float).mean(0)); back = np.stack([c.x, c.y, -c.z]); err = np.abs(m + (flat + (loc - flat)) @ R.T - q).max(); assert err < 1e-6
    return dict(frame=r, grid=[15, 21], size=[0.2, 0.283], at=G.em(*a[:2]), away=1 / a[2], speed=[float(x) / 2 * 30 / G.EM for x in a[:2] - b[:2]], turn=np.round(back @ R, 6).tolist(), bent=np.round(loc - flat, 5).ravel().tolist())


def box(rig, look, face, D, c, v, r):
    lo, hi = np.full(2, 1e9), np.full(2, -1e9)
    for n, d in D.items():
        for a in range(0, len(d['R']), 160):
            f = np.arange(a, min(a + 160, len(d['R'])), 4); pts, _ = V.points(rig, look, face, d, f)
            for k in range(len(f)):
                q = np.concatenate([c.see(x[k, ::4])[:, :2] for x in pts.values()] + ([c.see(v[f[k]].astype(float))[:, :2]] if n == 'act' and f[k] <= r else [])); lo, hi = np.minimum(lo, q.min(0)), np.maximum(hi, q.max(0))
    b = [int(np.floor(lo[0] - 16)), int(np.floor(lo[1] - 16)), int(np.ceil(hi[0] + 16)), int(np.ceil(max(hi[1] + 6, G.CARD[3] + 4)))]; os.makedirs(os.path.dirname(G.FILE), exist_ok=True)
    json.dump(dict(loc=c.loc.tolist(), at=(c.loc + c.z).tolist(), f=c.s * c.k, axis=c.o.tolist(), box=b, floor=float(rig.floor)), open(G.FILE, 'w')); json.dump(flight(c, v, r), open(os.path.join(os.path.dirname(G.FILE), 'flight.json'), 'w')); print('BOX', b, 'f %.1f' % (c.s * c.k), 'axis', c.o.round(1), 'the sheet leaves after frame', r, 'at', flight(c, v, r)['at'], 'speed', flight(c, v, r)['speed'])


def main(A, out):
    rig = Rig(); look = Look(rig); face = V.X.Face(); D = load(A); c = first(rig, look, face, D); s = np.load(f'{A}/contact_act_sheet.npz'); v, r = s['v'], int(s['held'][1])
    if '--box' in sys.argv:
        return box(rig, look, face, D, c, v, r)
    b = G.load()['box']; px = float(arg('--px', 1.25)); size = round((b[2] - b[0]) * px), round((b[3] - b[1]) * px); page = C.Sheet(s, PRINT); todo = [(n, i) for n in G.NAMES for i in range(len(D[n]['R']) - (n == 'leans'))]
    if '--frames' in sys.argv:
        n, l = arg('--frames', '').split(':'); todo = [(n, int(x) - 1) for x in l.split(',')]
    if '--part' in sys.argv:
        i, m = map(int, arg('--part', '').split('/')); todo = todo[(i - 1) * len(todo) // m:i * len(todo) // m]
    # (drawn at twice the page's px, made smaller after)
    small = lambda im, a: Image.fromarray((np.clip(np.dstack([im, a]), 0, 1) * 255 + 0.5).astype(np.uint8), 'RGBA').resize(size, Image.LANCZOS)

    def put(im, n, k, i):
        p = f'{out}/{n}/{k}'; os.makedirs(p, exist_ok=True); im.save(f'{p}/f_{i + 1:04d}.png', compress_level=1)
    if ('act', 0) in todo:
        im, z = page.draw(c, v[0], b); put(small(im, (z > 0) * 1.0), 'paper', 'him', 0)
    for n in G.NAMES:
        fs = [i for m, i in todo if m == n]
        for a in range(0, len(fs), 20):
            idx = np.array(fs[a:a + 20]); pts, _ = V.points(rig, look, face, D[n], idx)
            for k, i in enumerate(idx):
                im, z = C.him(c, look, pts, k, b); al = (z > 0) * 1.0
                if n == 'act' and i <= r:
                    si, sz = page.draw(c, v[i], b); top = (sz > 1e-9) & (sz > z); im = np.where(top[..., None], si, im); al = np.maximum(al, top); put(small(np.ones_like(im), top * 1.0), n, 'sheet', i)
                put(small(im, al), n, 'him', i)
    print('DONE', len(todo), 'pictures', size)


if __name__ == '__main__':
    main(*sys.argv[1:3])
