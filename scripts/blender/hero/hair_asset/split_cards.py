"""Split an exported hair collection (export_glb_arrays.py) into one record
per haircut: the hair cards (connected triangle islands) and the head they
were modelled on.

Vertices are welded by position first: glTF splits them wherever normals or
UVs differ, which broke cards into single quads and cut small islands out of
the heads.

python -I split_cards.py <raw.npz> <out.npz>
"""
import sys

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

src, dst = sys.argv[1:3]
d = np.load(src, allow_pickle=False)
V0, T0, TUV, O, names = d['V'], d['T'], d['TUV'], d['O'], [str(x) for x in d['names']]

key = np.round(V0.astype(np.float64) / 2e-5).astype(np.int64)
_, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
V = V0[first]
T = inv.ravel()[T0]
nv = len(V)
print('welded', len(V0), '->', nv)

e = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]])
g = coo_matrix((np.ones(len(e), np.int8), (e[:, 0], e[:, 1])), shape=(nv, nv))
nc, lab = connected_components(g, directed=False)
tc = lab[T[:, 0]]
ntri = np.bincount(tc, minlength=nc)
obj_of = np.zeros(nc, np.int64)
obj_of[tc] = O
named = any(n.startswith('hair') for n in names)
if named:
    head = np.array(['body' in names[o] for o in obj_of]) & (ntri > 0)
    hair = np.array([names[o].startswith('hair') for o in obj_of]) & (ntri > 0)
else:
    head = ntri > 2000
    hair = (ntri > 0) & ~head
print('islands', nc, 'head', head.sum(), 'hair', hair.sum(),
      'hair island tris q10/50/90/99', np.quantile(ntri[hair], [0.1, 0.5, 0.9, 0.99]).astype(int))

if not head.any():
    # A haircut on its own (GreedyEngine's wolf cut): one slot, no head.
    m = hair[tc]
    vi, ti = np.unique(T[m], return_inverse=True)
    out = {'headv0': np.zeros((0, 3), np.float32), 'headt0': np.zeros((0, 3), np.int32),
           'hairv0': V[vi], 'hairt0': ti.reshape(-1, 3).astype(np.int32),
           'isl0': np.unique(tc[m], return_inverse=True)[1].astype(np.int32),
           'hairuv0': TUV[m].astype(np.float32),
           'slots_xy': V[vi][:, :2].mean(0)[None], 'tops': np.array([V[vi][:, 2].max()])}
    print(f'no head: one slot, hair tris {m.sum()} islands {out["isl0"].max() + 1}')
    np.savez_compressed(dst, **out)
    sys.exit()

# heads: merge islands whose centroids are within 0.15 in xy
hl = np.nonzero(head)[0]
cent = np.array([V[T[tc == l]].reshape(-1, 3).mean(0) for l in hl])
size = ntri[hl]
slot_of, slots = {}, []
for i in np.argsort(-size):
    for s, c in enumerate(slots):
        if np.hypot(*(cent[i, :2] - c[:2])) < 0.15:
            slot_of[hl[i]] = s
            break
    else:
        slot_of[hl[i]] = len(slots)
        slots.append(cent[i])

out, heads_xy, tops = {}, [], []
for s in range(len(slots)):
    isl = [l for l in hl if slot_of[l] == s]
    mt = np.isin(tc, isl)
    top = V[T[mt]][:, :, 2].max()
    mt &= V[T][:, :, 2].min(1) > top - 0.35
    vi, ti = np.unique(T[mt], return_inverse=True)
    out[f'headv{s}'] = V[vi]
    out[f'headt{s}'] = ti.reshape(-1, 3).astype(np.int32)
    hp = V[vi]
    heads_xy.append(hp[hp[:, 2] > top - 0.05][:, :2].mean(0))
    tops.append(top)
heads_xy = np.array(heads_xy)

hi = np.nonzero(hair)[0]
hc = np.array([V[T[tc == i]].reshape(-1, 3).mean(0) for i in hi])
hs = np.argmin(((hc[:, None, :2] - heads_xy[None]) ** 2).sum(-1), 1)
island_slot = np.full(nc, -1)
island_slot[hi] = hs
for s in range(len(slots)):
    m = island_slot[tc] == s
    vi, ti = np.unique(T[m], return_inverse=True)
    out[f'hairv{s}'] = V[vi]
    out[f'hairt{s}'] = ti.reshape(-1, 3).astype(np.int32)
    out[f'isl{s}'] = np.unique(tc[m], return_inverse=True)[1].astype(np.int32)
    out[f'hairuv{s}'] = TUV[m].astype(np.float32)        # each triangle corner's UV
    if m.sum():
        print(f'slot {s}: head xy {heads_xy[s].round(2)} top {tops[s]:.3f} hair tris {m.sum()} islands {out[f"isl{s}"].max() + 1}')
out['slots_xy'] = heads_xy
out['tops'] = np.array(tops)
np.savez_compressed(dst, **out)
