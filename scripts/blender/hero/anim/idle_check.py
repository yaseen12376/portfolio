"""Skin checks on the Work idle: how far hands and sleeves sink into the roof,
each other and the torso, against the approved lean's own numbers.
usage: python idle_check.py [bout,bout...] [step]"""
import json, os, sys
import numpy as np
import clip_check as CC, work_arms as WA
from rigfk import pose
HERE = os.path.dirname(os.path.abspath(__file__))
D = json.load(open(os.path.join(HERE, 'work_idle.json')))
names = sys.argv[1].split(',') if len(sys.argv) > 1 else list(D['bouts'])
step = int(sys.argv[2]) if len(sys.argv) > 2 else 6
sv = WA.Solver()
part = {k: p for k, p in sv.A.full.items()}


def look(f):
    P = pose({b: tuple(v) for b, v in f['rot'].items()}, {b: tuple(v) for b, v in f['loc'].items()})
    X = {k: p.at(P) for k, p in part.items()}
    r = {k + ' in roof': max(0, -WA.roof_gap(v).min()) for k, v in X.items()}
    for a, s in (('hand.L', 'R'), ('hand.R', 'L')):
        dh, ds = sv.A.gap(X[a][::9], P, s)
        r[a + ' in other arm'] = max(0, -min(dh.min(), ds.min()))
    for s in 'LR':
        q = CC.to_rest(X[f'sleeve.{s}'][::5], P, ['hips', 'spine', 'chest'])
        r[f'sleeve.{s} in torso'] = CC.depth(CC.torso_sdf(q), CC.torso_sdf(part[f'sleeve.{s}'].v[::5])).max()
    return r


hub = look(D['frames'][0])
for nm in names:
    a, n = D['bouts'][nm]
    w = {}
    for t in range(0, n, step):
        for k, v in look(D['frames'][a + t]).items():
            if v > w.get(k, (-1, 0))[0]:
                w[k] = (float(v), t)
    print(nm, '|', ', '.join(f'{k} {v * 100:.1f} (lean {hub[k] * 100:.1f}) @{t}' for k, (v, t) in w.items() if v > 0.004))
