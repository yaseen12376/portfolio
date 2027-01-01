"""Folded arms: his lower hand, tucked away behind the forearm in front.

  python tuck.py <act.npz> [--thumb]      after the act is written and before cloth.py; the act as it was is kept as <act>.before_tuck.npz, and is what this works from

His lower hand used to lie on his other sleeve, at the elbow, where there is no room for it: the wool cut across his fingers. Now it goes in behind the front
forearm, its edge to the front and its fingers curled, as a tucked hand does. Only his right arm and hand are changed, and only as far as his arms are folded:
by how near his wrist is to where it lies then, so that it comes and goes with the movement that is there. --thumb lays his upper hand's thumb along its fingers."""
import os
import shutil
import sys

import numpy as np
from scipy.ndimage import gaussian_filter1d

sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.join(os.path.dirname(os.path.abspath(__file__)), 'acts')]
from act import *
from pose import POSE

LAY = np.array([0.050, -0.096, -0.004])      # (from the chest joint, as the chest is turned: where the wrist of his lower hand lies when his arms are folded)
AT, FINGERS, PALM, POLE = np.array([0.030, -0.100, -0.015]), (0.97, 0.12, 0.0), (0.0, 0.25, 0.97), (-0.62, -0.25, -0.75)
FRONT = np.array([-0.035, -0.128, 0.013]), np.array([0.098, -0.094, -0.029])      # (and where the forearm in front of it is then: its wrist and its elbow. Where that lies a little elsewhere, he tucks his hand in there)
CURL = 0.75 * handvec(POSE['fist']) + 0.25 * handvec(POSE['rest']); NEAR, FAR = 0.030, 0.130


def tucked(rig, d):
    """How far tucked each picture is (0..1), and the act with it."""
    d = dict(d); R, root = d['R'].astype(float).copy(), d['root']; p = rig.fk(R, root); ch, co = R[:, IX['chest']], p[:, IX['chest']]; h, lo, up = (IX[b + '.R'] for b in ('hand', 'loarm', 'uparm')); v = lambda x: np.einsum('fij,j->fi', ch, np.asarray(x, float))
    far = np.linalg.norm(np.einsum('fji,fj->fi', ch, p[:, h] - co) - LAY, axis=1); w = 1 - ss(NEAR, FAR, far); w = gaussian_filter1d(w, 1.5); w[w < 1e-3] = 0; w[w > 1 - 1e-3] = 1
    for r in np.split(np.arange(len(w)), np.nonzero(np.diff(w > 0))[0] + 1):      # (a hand that only comes by there is not tucked in)
        w[r] *= w[r].max() > 0.5
    on = w > 0; k = w[on][:, None]
    see = lambda j: np.einsum('fji,fj->fi', ch, p[:, IX[j]] - co); by = np.clip(0.5 * (see('hand.L') - FRONT[0] + see('loarm.L') - FRONT[1]), -0.012, 0.012); by = by * (1 - ss(0.020, 0.070, np.linalg.norm(see('hand.L') - FRONT[0], axis=1)))[:, None]; lay = co + np.einsum('fij,fj->fi', ch, AT + by)
    at = (1 - k) * p[on, h] + k * lay[on]; H = slerp(R[on, h], handturn(rig, 1, v(FINGERS), v(PALM))[on], w[on]); a, m, e = p[on, up], p[on, lo], p[on, h]; x = unit(e - a); own = unit((m - a) - x * ((m - a) * x).sum(1, keepdims=True)); pole = unit((1 - k) * own + k * unit(v(POLE))[on])
    Ro, po = R[on].copy(), p[on].copy(); rig.limb(Ro, po, 'R', 'arm', at, pole, H)
    for b in (up, lo, h):      # (the way limb() turns an arm about itself may not be how it came: where it hardly is tucked, it stays as it came)
        R[on, b] = slerp(R[on, b], Ro[:, b], ss(0.0, 0.35, w[on]))
    d['R'] = R.astype(d['R'].dtype); f = d['fingersR'].astype(float).copy(); f[on] = (1 - k) * f[on] + k * CURL; d['fingersR'] = f.astype(d['fingersR'].dtype)
    if 'joints' in d:
        d['joints'] = rig.fk(R, root).astype(d['joints'].dtype)
    return w, d


if __name__ == '__main__':
    path = os.path.abspath(sys.argv[1]); was = path[:-4] + '.before_tuck.npz'
    if not os.path.exists(was):
        shutil.copyfile(path, was)
    rig = Rig(); d0 = dict(np.load(was)); w, d = tucked(rig, d0); i = np.nonzero(w > 0)[0]; runs = np.split(i, np.nonzero(np.diff(i) > 1)[0] + 1); p0, p = rig.fk(d0['R'].astype(float), d0['root']), rig.fk(d['R'].astype(float), d['root'])
    if '--thumb' in sys.argv:
        f = d['fingersL'].astype(float); f[:, 16:20] += w[:, None] * (np.array([12, 20, 10, 20.0]) - handvec(POSE['hold'])[16:20]); d['fingersL'] = f.astype(d['fingersL'].dtype)
    step = lambda q: np.linalg.norm(np.diff(q[:, IX['hand.R']], axis=0), axis=1).max() * 1000; turns = lambda R: np.degrees(np.arccos(np.clip((np.einsum('fij,fij->f', R[1:, IX['hand.R']], R[:-1, IX['hand.R']]) - 1) / 2, -1, 1))).max()
    np.savez(path, **d); print(os.path.basename(path), len(w), 'pictures, tucked in', ', '.join(f'{r[0]}-{r[-1]} (wholly {int((w[r] == 1).sum())})' for r in runs if len(r)), '| his wrist goes %.1f mm, at most %.1f mm a picture (it was %.1f), his hand turns %.1f degrees a picture (it was %.1f)' % (np.linalg.norm(p - p0, axis=2)[:, IX['hand.R']].max() * 1000, step(p), step(p0), turns(d['R'].astype(float)), turns(d0['R'].astype(float))))
