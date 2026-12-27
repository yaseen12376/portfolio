"""Does he pass through the building he leans on?   python in_store.py <act.npz> [--step 6]

Every point of his sweater, jeans and hands, against the block under the roof: how deep it is inside, in px of the page. (Behind the building he may be hidden; in it he may not be.)"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import preview as V
from acts import work_set as G
from clay_work import load
from stage import *

rig = Rig(); look, face = Look(rig), V.X.Face(); d = load(sys.argv[1], '--bones' in sys.argv); g = G.Set(rig.floor); f = np.arange(0, len(d['R']), int(V.arg('--step', 6)))
o, u, w = g.roof(0, 0), g.roof(1, 0) - g.roof(0, 0), g.roof(0, 1) - g.roof(0, 0); y = G.ROOF['top']; dn = g.pt(np.array([G.ROOF['x'][0], 0.0, G.ROOF['z'][0]])) - o; M = np.stack([u, w, dn], 1); L = np.linalg.norm(M, axis=0); worst = {}
for i in range(0, len(f), 12):
    pts, _ = V.points(rig, look, face, d, f[i:i + 12])
    for n, v in pts.items():
        if n.startswith(('sweater', 'cuff', 'crew', 'trousers', 'hem', 'hand', 'skin', 'hair')):
            c = np.linalg.solve(M, (v.reshape(-1, 3).astype(float) - o).T).T; deep = np.minimum.reduce([c[:, 0] * L[0], (1 - c[:, 0]) * L[0], c[:, 1] * L[1], (1 - c[:, 1]) * L[1], c[:, 2] * L[2]]).reshape(v.shape[:2]).max(1) * G.SIZE
            for k, x in enumerate(deep):
                if x > worst.get(n, (0, 0))[0]:
                    worst[n] = (x, f[i + k])
print('IN THE BUILDING', {n: '%.1f px at %.2f s' % (x, k / 30) for n, (x, k) in sorted(worst.items(), key=lambda q: -q[1][0]) if x > 0.5} or 'nowhere')
