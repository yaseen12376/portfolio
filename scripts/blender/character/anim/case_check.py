"""Does he pass through the glass or the jar's base?   python case_check.py <act.npz> [--every 3]      (his body and legs against the glass, all of him but the hands against the base; px of the page)"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import quick as Q
from acts import case_set as G
from stage import *

d = dict(np.load(sys.argv[1])); c_ = sys.argv[1][:-4] + '_cloth.npz'; d['cloth'] = dict(np.load(c_)) if os.path.exists(c_) and '--bones' not in sys.argv else None; rig = Rig(); look = Look(rig); face = Q.V.X.Face(); fr = np.arange(0, len(d['R']), int(Q.V.arg('--every', 3))); n = len(d['R'])
g = G.Glass(d['glass_c'], d['glass_lean'], np.zeros(n), rig.floor) if 'glass_c' in d else G.Glass(np.repeat([G.ON], n, 0), np.zeros((n, 2)), np.zeros(n), rig.floor); worst = {}
for a in range(0, len(fr), 40):
    f = fr[a:a + 40]; pts, _ = Q.V.points(rig, look, face, d, f)
    for name, v in pts.items():
        kind = 'hands' if name.startswith('hand') else 'body'
        for k, i in enumerate(f):
            q = v[k][::2].astype(float); worst.setdefault((kind, 'glass'), []).append((g.gap(i, q).min() * G.SIZE, i, name)); worst.setdefault((kind, 'base'), []).append((G.base_gap(q, rig.floor).min() * G.SIZE, i, name))
for k, w in worst.items():
    by = {}
    for v, i, name in w:
        by[i] = min(by.get(i, (9e9,)), (v, name))
    bad = [(i, *by[i]) for i in sorted(by) if by[i][0] < -0.5]; m = min(by, key=lambda i: by[i][0]); print('%s and the %s: nearest %.1f px (%s, %.2f s)%s' % (*k, *by[m], m / 30, '' if not bad else '; inside in %d of %d looked at: ' % (len(bad), len(by)) + ', '.join('%.2f s %s %.0f' % (i / 30, nm[:9], v) for i, v, nm in bad[::max(1, len(bad) // 10)])))
