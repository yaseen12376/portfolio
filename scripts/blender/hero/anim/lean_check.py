"""Does anything of him pass through the store's building, or his hands through
each other, in the Work lean (anim/work_lean.json)?

The real hand and sleeve meshes, skinned as Blender does (clip_check.py),
against the building's box under the roof (clips.py WORK_ROOF3) and the hands
against each other (nearest points, in each other's rest pose).

usage: python lean_check.py [work_lean.json]
"""
import os, sys, json
import numpy as np
from scipy.spatial import cKDTree
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
ARG = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, 'work_lean.json')
sys.argv = sys.argv[:1]
import clip_check as CC  # noqa: E402
from rigfk import pose  # noqa: E402
import clips as CL  # noqa: E402
import skin_contact as K  # noqa: E402

X0, X1 = (CL.work_pt((x, 0, 0))[0] for x in CL.WORK_ROOF3['x'])
BACK, FRONT = (CL.work_pt((0, 0, z))[1] for z in CL.WORK_ROOF3['z'])
TOP = CL.WORK_ROOF_Z


def box_depth(p):
    """Inside the building: how far to its nearest open face (top, front, sides, back)."""
    d = np.min(np.stack([TOP - p[:, 2], p[:, 1] - FRONT, BACK - p[:, 1], p[:, 0] - X0, X1 - p[:, 0]]), 0)
    return np.maximum(d, 0.0)


def main():
    parts = CC.load()
    poses = json.load(open(ARG))['poses']
    if poses[0].get('hand_R') == 'open':            # the right hand wears the open mesh
        f, o = (K.hand_mesh(k)[0][::25] for k in ('fist', 'open'))
        v = np.vstack([f[f[:, 0] >= 0], o[o[:, 0] < 0]])
        parts['hands'] = dict(v=v, w=K._weights(K.RG.weights_hand, v))
    for p in poses:
        P = pose({b: tuple(v) for b, v in p['rot'].items()}, {b: tuple(v) for b, v in p['loc'].items()})
        print(p['name'])
        for nm in ('hands', 'sleeves', 'sweater_body', 'trousers', 'shoes'):
            X, rest = CC.skin(parts[nm], P), parts[nm]['v']
            for s in 'LR':
                m = CC.side_mask(rest, s)
                d = box_depth(X[m])
                over = X[m][(X[m][:, 1] > FRONT) & (X[m][:, 1] < BACK)]
                lo = over[:, 2].min() - TOP if len(over) else np.nan
                print(f'  {nm}.{s}: in the building {d.max()*100:5.1f} cm ({(d > 0.006).mean()*100:4.1f}% of it), lowest over the roof {lo*100:+5.1f} cm; '
                      f'x {X[m][:,0].min():+.2f}..{X[m][:,0].max():+.2f}  y {X[m][:,1].min():+.2f}..{X[m][:,1].max():+.2f} z-roof {X[m][:,2].min()-TOP:+.2f}..{X[m][:,2].max()-TOP:+.2f}')
        H, hr = CC.skin(parts['hands'], P), parts['hands']['v']
        for s, o in (('L', 'R'), ('R', 'L')):
            q = CC.to_rest(H[CC.side_mask(hr, o)], P, [f'hand.{s}'])
            # inside the other hand: nearest surface point's outward side, by the hand's own centre line
            me = hr[CC.side_mask(hr, s)]
            t = cKDTree(me)
            d, i = t.query(q, k=12)
            c = me[i].mean(1)
            # local normal from the neighbourhood, pointed away from the hand's axis
            nb = me[i] - c[:, None]
            _, _, vt = np.linalg.svd(nb, full_matrices=False)
            n = vt[:, 2]
            h, tt = CC.BONE[f'hand.{s}']
            u = (tt - h) / np.linalg.norm(tt - h)
            ax = h + np.clip((c - h) @ u, 0, None)[:, None] * u
            n *= np.sign(np.einsum('ij,ij->i', n, c - ax))[:, None]
            sd = np.einsum('ij,ij->i', q - c, n)
            ins = (sd < -0.006) & (d[:, 0] < 0.08)
            print(f'  hand.{o} inside hand.{s}: {ins.mean()*100:4.1f}% of its points, up to {(-sd[ins]).max()*100 if ins.any() else 0:.1f} cm')


if __name__ == '__main__':
    main()
