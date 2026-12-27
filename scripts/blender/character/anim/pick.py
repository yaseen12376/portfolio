"""A few pictures out of one or several acts, as an act of their own, for finished test pictures without dressing all of it.

  python pick.py <out.npz> <act.npz>:0,40,90 [<act.npz>:3 ...]      then wear.py, scene_extra.py and the render as for any act (their clothes come along)"""
import os
import sys

import numpy as np

out, acts, cloth = sys.argv[1], [], []
for a in sys.argv[2:]:
    p, f = a.rsplit(':', 1); f = [int(x) for x in f.split(',')]; d, c = dict(np.load(p)), dict(np.load(p[:-4] + '_cloth.npz')); F = len(d['R']); per = {k: v[f] for k, v in d.items() if np.ndim(v) and len(v) == F}; one = {k: v for k, v in d.items() if k not in per}; acts.append((per, one)); cloth.append({k: (v[f] if len(v) == F else v) for k, v in c.items()})
keys = set.intersection(*[set(p) for p, _ in acts]); np.savez(out, **{k: np.concatenate([p[k] for p, _ in acts]) for k in keys}, **dict(acts[0][1], still=1)); np.savez(out[:-4] + '_cloth.npz', **{k: np.concatenate([c[k] for c in cloth]) if cloth[0][k].ndim == 3 else cloth[0][k] for k in cloth[0]}); print('PICKED', out, sum(len(p['R']) for p, _ in acts), 'pictures')
