"""
Triangulate the original character's face landmarks into 3D.

    python scripts/blender/hero/solve_landmarks.py [--model] [--front-el DEG]

The landmarks picked in each reference view (ref_views.json) are pictures of
one symmetric head seen from three directions. This solves for the 3D points
(left/right pairs mirrored across x = 0) together with each view's orbit
angles, roll, scale and offset, by least squares with orthographic cameras.
Four things are not fixed by the pictures and are pinned instead: the eyes
sit at EYE (scale, height, depth) and the front view's camera height is
FRONT_EL (the head's pitch).

Prints the 3D points in head units (what figure.py is laid out from), each
view's pose and the residuals. With --model it also prints where figure.py's
own landmarks are, for comparison.
"""

from __future__ import annotations

import json
import os
import sys

import numpy as np
from scipy.optimize import least_squares

HERE = os.path.dirname(os.path.abspath(__file__))

EYE = (0.33, -0.70, 0.03)  # front of the left eye (x, y, z); the right one is mirrored
FRONT_EL = float(sys.argv[sys.argv.index('--front-el') + 1]) if '--front-el' in sys.argv else -6.0
# Orthographic views leave depth and turn angle trading off against each other
# (a 20-degree turn with a stretched head can look like a profile), so each
# view's angles are held near what the frame plainly shows: (az, el) and the
# allowed spread in degrees.
PRIORS = {'front': ((0.0, FRONT_EL), 4.0), 'q12': ((-12.0, -6.0), 6.0), 'q34': ((-30.0, -5.0), 8.0),
          'q60': ((-58.0, -7.0), 4.0), 'profile': ((-88.0, -8.0), 3.0)}

PAIRS = ['mouth_corner', 'ear', 'ear_top', 'ear_bot']
MIDS = ['nose_tip', 'mouth', 'chin']


def unpack_shape(x):
    pts = {'eye_l': np.array(EYE), 'eye_r': np.array(EYE) * (-1, 1, 1)}
    i = 0
    for n in PAIRS:
        p = x[i:i + 3]
        i += 3
        pts[n + '_l'] = p
        pts[n + '_r'] = p * (-1, 1, 1)
    for n in MIDS:
        pts[n] = np.array([0.0, x[i], x[i + 1]])
        i += 2
    return pts, i


def basis(az, el):
    az, el = np.radians(az), np.radians(el)
    d = np.array([np.sin(az) * np.cos(el), -np.cos(az) * np.cos(el), np.sin(el)])
    f = -d
    r = np.cross(f, (0.0, 0.0, 1.0))
    r /= np.linalg.norm(r)
    u = np.cross(r, f)
    return r, u


def project(p, pose):
    az, el, roll, s, tx, ty = pose
    r, u = basis(az, el)
    a = np.array([p @ r, -(p @ u)])
    c, sn = np.cos(np.radians(roll)), np.sin(np.radians(roll))
    return s * np.array([c * a[0] - sn * a[1], sn * a[0] + c * a[1]]) + (tx, ty)


def solve(views):
    order = list(views)
    shape0 = []
    guess = {'mouth_corner': (0.30, -0.62, -0.50), 'ear': (0.80, 0.10, -0.22), 'ear_top': (0.80, 0.05, 0.02),
             'ear_bot': (0.76, 0.15, -0.48)}
    for n in PAIRS:
        shape0 += list(guess[n])
    shape0 += [-1.12, -0.30, -0.95, -0.58, -0.90, -0.88]  # nose tip, mouth, chin (y, z)
    pose0 = {k: [a, e, -8, 600, 0, 0] for k, ((a, e), _) in PRIORS.items()}
    x0 = list(shape0)
    for k in order:
        p = list(pose0.get(k, [0, 0, 0, 600, 0, 0]))
        pts, _ = unpack_shape(np.array(shape0))
        lm = views[k]['landmarks']
        # Start the offset where the eye lands.
        key = 'eye_r' if 'eye_r' in lm else next(iter(lm))
        pr = project(pts[key], p)
        p[4], p[5] = lm[key][0] - pr[0], lm[key][1] - pr[1]
        if k == 'front':
            p = p[:1] + p[2:]
        x0 += p

    def poses(x, i):
        out = {}
        for k in order:
            if k == 'front':
                az, roll, s, tx, ty = x[i:i + 5]
                out[k] = (az, FRONT_EL, roll, s, tx, ty)
                i += 5
            else:
                out[k] = tuple(x[i:i + 6])
                i += 6
        return out

    def resid(x):
        pts, i = unpack_shape(x)
        ps = poses(x, i)
        res = []
        for k in order:
            for n, uv in views[k]['landmarks'].items():
                res.extend(project(pts[n], ps[k]) - uv)
        for k in order:
            (az, el), sd = PRIORS.get(k, ((ps[k][0], ps[k][1]), 1e9))
            # Prior residuals in pixel-equivalents: one spread ~ the robust scale.
            res.extend([12.0 * (ps[k][0] - az) / sd, 12.0 * (ps[k][1] - el) / sd])
        return np.array(res)

    sol = least_squares(resid, np.array(x0, float), loss='soft_l1', f_scale=12.0, max_nfev=20000)
    pts, i = unpack_shape(sol.x)
    n = sum(len(views[k]['landmarks']) for k in order)
    return pts, poses(sol.x, i), resid(sol.x)[:2 * n], order


def main():
    views = json.load(open(os.path.join(HERE, 'ref_views.json')))['views']
    pts, ps, res, order = solve(views)
    print('3D landmarks (head units; x>0 is the figure\'s left, -y is forward):')
    for n in ['eye_l', 'nose_tip', 'mouth', 'mouth_corner_l', 'chin', 'ear_l', 'ear_top_l', 'ear_bot_l']:
        x, y, z = pts[n]
        print(f'  {n:15s} x {x:6.3f}  y {y:6.3f}  z {z:6.3f}')
    print('views:')
    i = 0
    for k in order:
        az, el, roll, s, tx, ty = ps[k]
        n = len(views[k]['landmarks'])
        r = res[i:i + 2 * n].reshape(-1, 2)
        i += 2 * n
        err = ', '.join(f'{name} {np.hypot(*e):.0f}' for name, e in zip(views[k]['landmarks'], r))
        print(f'  {k:8s} az {az:6.1f} el {el:6.1f} roll {roll:6.1f} scale {s:6.1f} px/unit  rms {np.sqrt((r ** 2).sum(1).mean()):.1f}px  [{err}]')
    if '--model' in sys.argv:
        sys.dont_write_bytecode = True
        sys.path.insert(0, HERE)
        import figure as FG
        lm = FG.landmarks()
        print('figure.py now:')
        for n in ['eye_l', 'nose_tip', 'mouth', 'mouth_corner_l', 'chin', 'ear_l', 'ear_top_l', 'ear_bot_l']:
            if n in lm:
                x, y, z = lm[n]
                print(f'  {n:15s} x {x:6.3f}  y {y:6.3f}  z {z:6.3f}')


if __name__ == '__main__':
    main()
