"""The case study in clay, for the page: all of him (it lies under the live jar), and what of him is nearer than the jar (it lies over it).

  python clay_case.py <A: dir of the acts> <out dir> [--px 1.25] [--bones] [--only lift,lost,...] [--part 1/4] [--box]

Three views (acts/case_set.py): beside the jar, beside the empty one (he walks round it, so it is wider), and by the arrow at the page's end. Each is
cut to where he moves in any of its pieces. Writes him/<name>_0001.png, over/<name>_0001.png, and with --box only case_box.json (first, once)."""
import json
import os
import sys
import time

import numpy as np
from PIL import Image
from scipy.ndimage import maximum_filter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import quick as Q
from acts import case_set as G
from case_sheet import on_page
from clear import facing
from stage import *

V = Q.V
arg = V.arg
VIEWS, VIEW, DOME, KNOB, FOOT = G.VIEWS, G.VIEW, G.DOME, G.KNOB, G.FOOT
EDGE = 3      # px: how far past the jar's outline what lies over it still goes


def load(A, n):
    d = dict(np.load(f'{A}/case_{n}.npz')); c = f'{A}/case_{n}_cloth.npz'; d['cloth'] = dict(np.load(c)) if os.path.exists(c) and not {'--bones', '--box'} & set(sys.argv) else None; return d


def glass(d, fl):
    return G.Glass(d['glass_c'], d['glass_lean'], 0 * d['glass_c'][:, 0], fl) if 'glass_c' in d else None


def bounds(rig, look, face, d):
    lo, hi = np.full(2, 1e9), np.full(2, -1e9)
    for a in range(0, len(d['R']), 160):
        f = np.arange(a, min(a + 160, len(d['R'])), 8); pts, _ = V.points(rig, look, face, d, f)
        for k, i in enumerate(f):
            q = np.concatenate([on_page(v[k, ::6], d['cam'][i].astype(float), d['cam_at'][i].astype(float), float(d['cam_lens'])) for v in pts.values()]); lo, hi = np.minimum(lo, q.min(0)), np.maximum(hi, q.max(0))
    return np.r_[lo - 14, hi + 14]


class Shot:
    """The page's camera on a view, cut to its box."""

    def __init__(self, d, box, px, ss=2):
        self.loc, self.at, self.k = d['cam'][0].astype(float), d['cam_at'][0].astype(float), float(d['cam_lens']) / 24 * 900; self.z = unit(self.at - self.loc); self.x = unit(np.cross(self.z, [0, 0, 1.0])); self.y = np.cross(self.x, self.z); self.box, self.s, self.ss = box, px * ss, ss; self.W, self.H = (round((box[2 + i] - box[i]) * px) for i in (0, 1))

    def see(self, p):
        q = p - self.loc; dz = q @ self.z; return np.stack([(720 + self.k * (q @ self.x) / dz - self.box[0]) * self.s, (450 - self.k * (q @ self.y) / dz - self.box[1]) * self.s, 1 / dz], 1)

    def draw(self, look, pts, k, g, f, fl, jar=True):
        W, H, x, y, z = self.W * self.ss, self.H * self.ss, self.x, self.y, self.z; key, rim = unit(-0.75 * x + 0.65 * y - 0.85 * z), unit(0.9 * x + 0.35 * y + 0.7 * z); P, C, T, n0 = [], [], [], 0
        for n, v in pts.items():
            p = v[k].astype(float); q = look.parts[n]['q']; N = facing(p, q); to = unit(self.loc - p); N = N * np.sign((N * to).sum(1, keepdims=True) + 1e-9) if n.startswith(('brow', 'hem')) else N; e_ = np.maximum((N * to).sum(1), 0)
            s = 0.30 + 0.62 * np.maximum(N @ key, 0) + 0.18 * np.maximum(N[:, 2], 0) + 0.55 * np.maximum(N @ rim, 0) * (1 - e_) ** 2; C.append(np.clip((np.asarray(look.parts[n]['col']) * 1.15 + 0.02) * s[:, None], 0, 1) ** (1 / 2.2)); P.append(self.see(p)); T.append(np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]]) + n0); n0 += len(p)
        im, zb = Q.draw(np.concatenate(P), np.zeros((1, 3)), np.concatenate(C).astype(np.float32), np.concatenate(T).astype(np.int64), W, H, 16); on = zb > 0; pic = lambda a: Image.fromarray((np.clip(np.dstack([im, a * 1.0]), 0, 1) * 255).astype(np.uint8), 'RGBA').resize((self.W, self.H), Image.LANCZOS)
        if not jar:
            return pic(on), None
        c, M = (np.array(G.ON) + [0, 0, fl], np.eye(3)) if g is None else (g.c[f], g.M[f]); P, T, n0 = [], [], 0
        for (v, t), A, o in ((DOME, M, c), (KNOB, M, c), (FOOT, np.eye(3), np.array([0, 0, fl]))):
            P.append(self.see(v @ A.T + o)); T.append(t + n0); n0 += len(v)
        P = np.concatenate(P); _, zj = Q.draw(P, np.zeros((1, 3)), np.zeros((len(P), 3), np.float32), np.concatenate(T).astype(np.int64), W, H, 16); m = EDGE * self.ss; over = on & (zb >= zj) & maximum_filter(zj > 0, 2 * m + 1)
        # (Nothing of him behind the jar: it lies under it all the same. Then all that is near it is the same picture twice, which only its soft edge would show.)
        return pic(on), pic(over) if (on & (zj > 0)).any() else None


def main():
    A, out = sys.argv[1:3]; px = float(arg('--px', 1.25)); rig = Rig(); look = Look(rig); face = V.X.Face(); names = arg('--only', ','.join(VIEW)).split(','); f = os.path.join(out, 'case_box.json'); [os.makedirs(os.path.join(out, k), exist_ok=True) for k in ('him', 'over')]
    if '--box' in sys.argv:
        B = {}
        for v, l in VIEWS.items():
            b = np.array([bounds(rig, look, face, load(A, n)) for n in l]); B[v] = np.r_[np.floor(b[:, :2].min(0)), np.ceil(b[:, 2:].max(0))].tolist()
        json.dump(dict(px=px, box=B), open(f, 'w')); print('BOX', B); return
    info = json.load(open(f)); k_, n_ = map(int, arg('--part', '1/1').split('/'))
    for n in names:
        t0 = time.time(); d = load(A, n); g = glass(d, rig.floor); shot = Shot(d, info['box'][VIEW[n]], info['px']); fr = np.arange(len(d['R'])); fr = np.array_split(fr[fr >= int(arg('--from', 0))], n_)[k_ - 1]; seen = 0
        for a in range(0, len(fr), 30):
            q = fr[a:a + 30]; pts, _ = V.points(rig, look, face, d, q)
            for k, i in enumerate(q):
                all_, near = shot.draw(look, pts, k, g, i, rig.floor, VIEW[n] != 'arrow'); all_.save(f'{out}/him/{n}_{i + 1:04d}.png', compress_level=1); p = f'{out}/over/{n}_{i + 1:04d}.png'
                if near is not None and np.asarray(near)[..., 3].max() > 6:
                    near.save(p, compress_level=1); seen += 1
                elif os.path.exists(p):
                    os.remove(p)
        print(f'CLAY {n} {len(fr)} pictures, {seen} with something before the jar, {time.time() - t0:.0f} s', flush=True)


if __name__ == '__main__':
    main()
