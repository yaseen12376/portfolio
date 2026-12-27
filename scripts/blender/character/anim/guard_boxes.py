"""Where his eyes and hands are on every picture, for `render_guard.py --where`: a render that has lost a texture shows it there first,
and deep in his hair a healthy picture can be as black as a small fault.

  python guard_boxes.py <act>_wear <out.json>"""
import json
import os
import sys

import numpy as np

from steady import Way


def main():
    path, out = os.path.abspath(sys.argv[1]), sys.argv[2]; w = Way(path); n = len(w.sc['cam']); hands = [np.load(os.path.join(path, f'hand{s}.npy'), mmap_mode='r') for s in 'LR']; z = np.load(os.path.join(path, 'scene.npz')); r = {}
    from stage import Look, Rig
    lz = Look(Rig()).z; irises = [(lz[f'iris{s}/v'].astype(np.float32), np.load(os.path.join(path, f'iris{s}.mat.npy'))) for s in (1, -1)]
    for f in range(n):
        b = []
        for p in [np.asarray(h[f]) for h in hands] + [v @ M[f][:3, :3].T + M[f][:3, 3] for v, M in irises]:
            q = w.seen(p.astype(np.float32), f); lo, hi = np.floor(q[:, :2].min(0)) - 3, np.ceil(q[:, :2].max(0)) + 3; b.append([int(lo[0]), int(lo[1]), int(hi[0] - lo[0]), int(hi[1] - lo[1])])
        r[f'f_{f + 1:04d}'] = b
    json.dump(r, open(out, 'w')); print('BOXES', os.path.basename(path), n, r['f_0001'])


main()
