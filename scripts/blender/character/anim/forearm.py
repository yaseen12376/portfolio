"""Which of him is his right forearm and hand: the Hero draws them as a picture of their own, over the rest of him (hero_set.py --part, pack_arm.py).

  python forearm.py <act.npz>      writes <act>_wear/forearm.npz: for each thing he wears, per point, how far down the forearm it is (0 the elbow, 1 the wrist, -9 elsewhere)"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from stage import *


def along(rig, look):
    e, w = rig.J[IX['loarm.R']], rig.J[IX['hand.R']]; d = w - e; out = {n: np.full(len(p['v']), -9.0) for n, p in look.parts.items()}; sw = np.load(D + '/P/sweater.npz'); v = look.parts['sweater']['v']; t = (v - e) @ d / (d @ d); m = (sw['arm'] > 0.6) & (sw['rest'][:, 0] < 0); out['sweater'][m] = np.maximum(t[m], -5)
    for n in ('cuff1', 'handR'):
        out[n][:] = np.maximum((look.parts[n]['v'] - e) @ d / (d @ d), 0.7)
    return out


if __name__ == '__main__':
    path = sys.argv[1]; w = path[:-4] + '_wear'; i = json.load(open(w + '/wear.json')); rig = Rig(); T = along(rig, Look(rig)); surf = np.concatenate([T[n] for n in i['surf']]); o = {n: T[n].astype(np.float32) for n in ('sweater', 'cuff1', 'handR')}
    for n in ('fuzz', 'fibres'):      # a hair is where it grows
        t = np.load(f'{w}/{n}.t.npy'); u = np.load(f'{w}/{n}.u.npy'); x = surf[t]; o[n] = np.where(x.min(1) < -5, -9, (x * u).sum(1)).astype(np.float32)
    o = {k: v for k, v in o.items() if v.max() > -5}
    print({k: '%d of %d, %.2f to %.2f' % ((v > -5).sum(), len(v), v[v > -5].min(), v.max()) for k, v in o.items()}); np.savez(w + '/forearm.npz', **o)
