"""
Fit a base body to each candidate's skeleton and stand it: weight on his right
leg, hips and shoulders tilted against each other, chest open, arms easy.

Every bone maps its rest frame to the new one with its own length and
thickness, so one step both re-proportions and poses. A sequence from an open
pose to the final one is written too: the clothes are draped over it.

  python body.py A..F      writes build/3d/character/<id>/figure.npz
"""
from __future__ import annotations

import json
import os
import sys

import numpy as np

from models import FAM, SIZE, real

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
D = os.path.join(ROOT, 'build', '3d', 'character')

# Joints (his left; the right mirrors) for the open pose, then what the stance moves.
# thick: per bone, thickness against the base (across, front to back).
FIG = {
    'A': dict(base='S', sole=0.0452,
              j=dict(pelvis=(0, -0.026, 0.284), waist=(0, -0.030, 0.345), chest=(0, -0.028, 0.405), neck=(0, -0.018, 0.526), head=(0, -0.014, 0.612), top=(0, 0, 0.88), clav=(0.020, -0.022, 0.500),
                     shoulder=(0.098, -0.020, 0.485), elbow=(0.156, -0.018, 0.394), wrist=(0.196, -0.034, 0.314), tip=(0.204, -0.040, 0.225),
                     hip=(0.044, -0.026, 0.272), knee=(0.0455, -0.032, 0.168), ankle=(0.0455, -0.020, 0.082), toe=(0.056, -0.097, 0.052)),
              arm=dict(elbow=(0.123, -0.008, 0.387), wrist=(0.127, -0.044, 0.300), tip=(0.120, -0.064, 0.208)),
              thick=dict(pelvis=(0.52, 0.60), waist=(0.66, 0.58), chest=(0.50, 0.54), neck=(0.6, 0.6), head=(0.6, 0.6), clav=(0.56, 0.56), uparm=0.60, loarm=0.60, hand=0.50, thigh=0.50, shin=0.60, foot=0.50), k=0.50),
    'B': dict(base='S', sole=-0.524,
              j=dict(pelvis=(0, -0.012, 0.172), waist=(0, -0.022, 0.285), chest=(0, -0.020, 0.375), neck=(0, -0.012, 0.505), head=(0, -0.012, 0.600), top=(0, 0, 0.88), clav=(0.024, -0.016, 0.470),
                     shoulder=(0.140, 0.000, 0.456), elbow=(0.246, 0.002, 0.272), wrist=(0.318, -0.026, 0.108), tip=(0.332, -0.036, -0.036),
                     hip=(0.062, -0.018, 0.158), knee=(0.067, -0.028, -0.166), ankle=(0.069, -0.004, -0.446), toe=(0.085, -0.119, -0.500)),
              arm=dict(elbow=(0.176, 0.018, 0.254), wrist=(0.188, -0.048, 0.086), tip=(0.177, -0.082, -0.056)),
              thick=dict(pelvis=(0.70, 0.78), waist=(0.84, 0.76), chest=(0.76, 0.76), neck=(0.7, 0.7), head=(0.7, 0.7), clav=(0.76, 0.76), uparm=0.76, loarm=0.76, hand=0.77, thigh=0.70, shin=0.72, foot=0.72), k=0.80),
    'C': dict(base='R', sole=0.0,
              j=dict(hip=(0.092, 0.005, 0.860), knee=(0.097, 0.002, 0.465), ankle=(0.098, 0.040, 0.080), toe=(0.122, -0.092, 0.030)),
              arm=dict(elbow=(0.214, 0.052, 1.080), wrist=(0.232, -0.028, 0.865), tip=(0.222, -0.076, 0.694)),
              thick=dict(waist=(0.93, 0.95)), k=1.0),
}


def between(a, b, t):
    """A figure part of the way from a to b (past b for t > 1)."""
    if isinstance(a, dict):
        return {k: between(a[k], b[k], t) for k in a}
    if isinstance(a, tuple):
        return tuple(between(x, y, t) for x, y in zip(a, b))
    return a if isinstance(a, str) else a + (b - a) * t


def shrunk(f, base, at, k):
    """The realistic figure made smaller about the top of the neck, the head left as it is: a bigger head for the body."""
    at = np.array(at)
    g = lambda d: {n: tuple(at + (np.array(p) - at) * k) for n, p in d.items()}
    j = g({**base, **f['j']}); th = {n: k for n in ('pelvis', 'waist', 'chest', 'clav', 'uparm', 'loarm', 'hand', 'thigh', 'shin', 'foot')}
    th.update(neck=0.93, waist=(0.93 * k, 0.95 * k), hand=1.04 * k)
    return dict(base='R', sole=at[2] * (1 - k), j=j, arm=g(f['arm']), thick=th, k=k)


# Under the trousers the film figures stand on the realistic body's legs: the film body's calves are drawn too strongly to hang cloth on.
LEGS = {'A': dict(pelvis=(0.47, 0.56), waist=(0.62, 0.58), chest=(0.5, 0.5), thigh=0.45, shin=0.46, foot=0.50),
        'B': dict(pelvis=(0.63, 0.72), waist=(0.74, 0.72), chest=(0.7, 0.7), thigh=0.64, shin=0.64, foot=0.72)}
for _c, _t in LEGS.items():
    FIG[_c + 'legs'] = dict(FIG[_c], base='R', thick=dict(FIG[_c]['thick'], **_t))
for _c, _t in (('D', 0.54), ('F', 1.33)):
    for _x in ('', 'legs'):
        FIG[_c + _x] = between(FIG['A' + _x], FIG['B' + _x], _t)
FIG['F']['thick'] = {n: tuple(np.array(x) * 0.93) if isinstance(x, tuple) else x * (0.93 if n in ('uparm', 'loarm', 'hand') else 1) for n, x in FIG['F']['thick'].items()}
SEG = dict(pelvis=('pelvis', 'waist'), waist=('waist', 'chest'), chest=('chest', 'neck'), neck=('neck', 'head'), head=('head', 'top'), clav=('clav', 'shoulder'), uparm=('shoulder', 'elbow'),
           loarm=('elbow', 'wrist'), hand=('wrist', 'tip'), thigh=('hip', 'knee'), shin=('knee', 'ankle'), foot=('ankle', 'toe'))


def unit(v):
    return v / np.linalg.norm(v)


def turn(a, b):
    """The smallest rotation taking direction a to b."""
    a, b = unit(a), unit(b)
    c = np.cross(a, b); d = a @ b
    K = np.array([[0, -c[2], c[1]], [c[2], 0, -c[0]], [-c[1], c[0], 0]])
    return np.eye(3) + K + K @ K / (1 + d)


def both(j):
    """{joint: (left, right)} with the middle joints shared."""
    out = {}
    for n, p in j.items():
        p = np.array(p, float)
        out[n] = (p, p) if abs(p[0]) < 1e-9 else (p, p * [-1, 1, 1])
    return out


def stance(cid, t):
    """Joint positions with the pose mixed in by t (0 open, 1 final). His left is index 0."""
    f = FIG[cid]; k = f['k']
    rest = rig(f['base'])[1]
    j = {**{n: tuple(p) for n, p in rest.items()}, **f['j']}
    J = {n: [a.copy(), b.copy()] for n, (a, b) in both(j).items()}
    arm = both(f['arm'])
    s = t * t * (3 - 2 * t)
    for n in ('elbow', 'wrist', 'tip'):
        for i in (0, 1):
            J[n][i] = (1 - s) * J[n][i] + s * arm[n][i]
    d = lambda *x: s * k * np.array(x)
    # Hips slide over the right leg and drop a little on the left; the ribs lean back over them and the shoulders tilt the other way.
    for i in (0, 1):
        sg = 1 if i == 0 else -1
        J['pelvis'][i] += d(-0.013, -0.004, 0.0); J['waist'][i] += d(-0.008, -0.009, 0.001); J['chest'][i] += d(-0.001, 0.002, 0.001)
        J['hip'][i] += d(-0.013, -0.004, -0.005 * sg)
        for n, w in (('clav', 0.35), ('shoulder', 1.0), ('elbow', 1.0), ('wrist', 1.0), ('tip', 1.0)):
            J[n][i] += d(-0.001, 0.004 * w, 0.005 * sg * w)
    # Right leg straight under him; the left a short step forward, its knee soft, both feet turned out only a little.
    J['knee'][1] += d(-0.008, 0.002, 0.002); J['ankle'][1] += d(-0.002, 0, 0); J['toe'][1] += d(-0.003, 0, 0)
    J['knee'][0] += d(0.004, -0.036, -0.003); J['ankle'][0] += d(0.010, -0.034, 0.0); J['toe'][0] += d(0.022, -0.031, 0.0)
    # The arms differ a little, as they do.
    J['elbow'][0] += d(0.006, 0.008, 0); J['wrist'][0] += d(0.004, -0.016, 0.006); J['tip'][0] += d(-0.004, -0.030, 0.010)
    J['elbow'][1] += d(0.002, 0.004, 0); J['wrist'][1] += d(0.002, 0.004, 0); J['tip'][1] += d(0.004, 0.006, 0)
    return J


_rig = {}


def rig(base):
    if base not in _rig:
        d = np.load(os.path.join(D, 'base', f'rig_{base}.npz'))
        _rig[base] = d, {k[2:]: d[k] for k in d.files if k.startswith('j_')}
    return _rig[base]


def pose(cid, t, v=None, W=None, bones=None):
    """The base body at pose t. bones: a list that receives each bone's (matrix, from, to)."""
    f = FIG[cid]
    d, rest = rig(f['base'])
    R0, J = both(rest), stance(cid, t)
    v = d['v'] if v is None else v
    W = d['W'] if W is None else W
    out = np.zeros_like(v)
    for b, name in enumerate(d['names']):
        n, side = (name.split('.') + ['L'])[:2]; i = 0 if side == 'L' else 1
        a, e = SEG[n]
        r0, r1, p0, p1 = R0[a][i], R0[e][i], J[a][i], J[e][i]
        th = f['thick'].get(n, 1.0); tx, ty = th if isinstance(th, tuple) else (th, th)
        ax = unit(r1 - r0)
        sl = np.linalg.norm(p1 - p0) / np.linalg.norm(r1 - r0)
        if n in ('hand', 'foot'):
            sl = tx                               # hands and feet keep their shape
        S = sl * np.outer(ax, ax) + np.diag([tx, ty, tx]) @ (np.eye(3) - np.outer(ax, ax))
        M = turn(r1 - r0, p1 - p0) @ S
        if n == 'head':
            M = np.eye(3) if real(cid) else M
        if (cid == 'C' and n in ('head', 'neck')) or (real(cid) and n == 'head'):
            M, p0 = np.eye(3), r0
        if bones is not None:
            bones.append((M, r0, p0))
        out += W[:, b:b + 1] * ((v - r0) @ M.T + p0)
    return out


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


# Where the fingers part, where the thumb turns and where its web is, from the wrist: (cut, (across, along), (across, along)).
HAND = {'S': (0.137, (0.048, 0.050), (0.057, 0.088)), 'R': (0.122, (0.044, 0.038), (0.056, 0.074))}


def easy_hands(v, w, li, ls, lt, J, s, base):
    """Hands at rest: each finger curls a little, more toward the little finger, and the thumb lies in.
    w: how much each point belongs to the (left, right) hand. Returns the points and both palms' directions."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    v = v.copy(); palms, ends = [], []
    nx = np.concatenate([li[1:], li[:1]]); nx[ls + lt - 1] = li[ls]
    cut, (tx, ty), (wx, wy) = HAND[base]
    v0 = v.copy()
    for i in (0, 1):
        h = np.nonzero(w[i] > 0.5)[0]
        wr, a = J['wrist'][i], unit(J['tip'][i] - J['wrist'][i])
        p = (v[h] - wr) / s
        _, _, Vt = np.linalg.svd(p - p.mean(0), full_matrices=False)
        l = unit(Vt[1] - a * (Vt[1] @ a)); n = np.cross(a, l)
        u = p @ a
        if abs((p @ l).min()) > (p @ l).max():
            l = -l                                       # across, toward the thumb
        if np.median((p @ n)[u > 0.85 * u.max()]) < np.median((p @ n)[(u > 0.5 * u.max()) & (u < 0.62 * u.max())]):
            n = -n                                       # toward the palm
        palms.append(n)
        x, z = p @ l, p @ n
        # the thumb, turned in toward the hand about its base
        r = np.hypot(x - tx, u - ty)
        ln = x - wx - 0.42 * (u - wy)
        th = np.where(u > wy, ln > 0, (x > tx - 0.004) & (u > ty - 0.03))
        gw = np.where(u > wy, 1.0, smooth(-0.008, 0.016, x - wx)) * smooth(0.0, 0.040, r) * th
        g = np.radians(17) * gw
        dx, du = x - tx, u - ty
        x, u = np.where(th, tx + dx * np.cos(g) - du * np.sin(g), x), np.where(th, ty + dx * np.sin(g) + du * np.cos(g), u)
        z = z + 0.010 * gw * smooth(0.01, 0.07, r)
        # the fingers: pieces of the mesh past the cut
        far = np.zeros(len(v), bool); far[h[(u > cut) & ~th]] = True
        m = far[li] & far[nx]
        nc, lab = connected_components(coo_matrix((np.ones(m.sum()), (li[m], nx[m])), shape=(len(v),) * 2), directed=False)
        lb = lab[h]; fs = [c for c in np.unique(lb[far[h]]) if (lb == c).sum() > 12]
        fs = sorted(fs, key=lambda c: -x[lb == c].mean())
        for f, c in enumerate(fs):
            q = lb == c; L = u[q].max() - cut; t = (u[q] - cut) / L
            gm = np.radians([20, 30, 38, 44][min(f, 3)])
            grid = np.linspace(0, 1.0, 200); G = gm * grid ** 0.9
            U = np.concatenate([[0], np.cumsum((np.cos(G[1:]) + np.cos(G[:-1])) / 2)]) / 199 * L
            Z = np.concatenate([[0], np.cumsum((np.sin(G[1:]) + np.sin(G[:-1])) / 2)]) / 199 * L
            z0 = np.median(z[q][t < 0.25]); hh = z[q] - z0; gg = np.interp(t, grid, G)
            u[q] = cut + np.interp(t, grid, U) - hh * np.sin(gg); z[q] = z0 + np.interp(t, grid, Z) + hh * np.cos(gg)
            e = np.nonzero(q & (np.where(q, (u - cut) * np.cos(gm) + (z - z0) * np.sin(gm), -9) > -9))[0]
            ends.append((i, f + 1, h[e], a * np.cos(gm) + n * np.sin(gm), n * np.cos(gm) - a * np.sin(gm)))
        e = np.nonzero(th & (r > 0.45 * r[th].max()))[0]; far_ = e[np.argmax(r[e])]
        P = np.stack([x, u, z], 1); d = unit(P[far_] - P[e].mean(0)); d = a * d[1] + l * d[0] + n * d[2]
        up = -n * 0.80 + l * 0.45; up = unit(up - d * (up @ d)); ends.append((i, 0, h[e], d, -up))
        if len(fs) != 4:
            print('hand', i, 'parts into', len(fs), 'fingers')
        v[h] = wr + (a * u[:, None] + l * x[:, None] + n * z[:, None]) * s
    # Even out the movement where the parts meet.
    dv = v - v0; deg = np.bincount(np.concatenate([li, nx]), minlength=len(v)).astype(float)
    for _ in range(3 if len(v) < 50000 else 24):
        m = np.stack([np.bincount(np.concatenate([li, nx]), np.concatenate([dv[nx, c], dv[li, c]]), len(v)) for c in range(3)], 1) / np.maximum(deg, 1)[:, None]
        dv = 0.5 * dv + 0.5 * m
    v = v0 + dv
    # Each finger's end: hand, finger (0 thumb), its points, the way it points and its underside.
    own = np.full(len(v), -1); fingers = []
    for i, f, idx, d, under in ends:
        own[idx] = len(fingers); fingers.append([i, f, *d, *under])
    return v, np.array(palms), own, np.array(fingers)


def main():
    FIG['E'] = shrunk(FIG['C'], {n: tuple(p) for n, p in rig('R')[1].items()}, rig('R')[1]['head'], SIZE['E'])
    for cid in [x for c in (sys.argv[1:] or 'ABCDEF') for x in ([c] if real(c) else [c, c + 'legs'])]:
        f = FIG[cid]; d, _ = rig(f['base'])
        seq = np.stack([pose(cid, t) for t in np.linspace(0, 1, 9)]).astype(np.float32)
        # Each bone's motion from the open pose, for whatever is worn over it: x' = A x + b.
        ts = np.linspace(0, 1, 9); bs = []
        for t in ts:
            l = []; pose(cid, t, bones=l); bs.append(l)
        A = np.array([[M @ np.linalg.inv(o[0]) for (M, _, _), o in zip(l, bs[0])] for l in bs])
        b = np.array([[p - a @ o[2] for (_, _, p), a, o in zip(l, aa, bs[0])] for l, aa in zip(bs, A)])
        J = stance(cid, 1.0)
        nmz = [str(x) for x in d['names']]; hw = lambda W: [W[:, nmz.index('hand.L')], W[:, nmz.index('hand.R')]]
        ev, palms, own, fingers = easy_hands(seq[-1].astype(float), hw(d['W']), d['li'], d['ls'], d['lt'], J, f['thick'].get('hand', 1.0), f['base'])
        dz = f['sole'] - seq[-1][:, 2].min()
        out = dict(v=ev.astype(np.float32), palm=palms, finger=own, fingers=fingers, seq=seq, li=d['li'], ls=d['ls'], lt=d['lt'], uv=d['uv'], W=d['W'], names=d['names'], sole=f['sole'], A=A, b=b, **{f'J_{n}': np.array(p) for n, p in J.items()},
                   **{f'O_{n}': np.array(p) for n, p in stance(cid, 0.0).items()})
        if real(cid):      # the full-detail body follows the same bones
            from scipy.spatial import cKDTree
            b0 = np.load(os.path.join(D, 'base', 'body_real_l2.npz'))['v'].astype(float) - [-2.264319, 0, 0]
            full = np.load(os.path.join(D, cid, 'body.npz'))['v'].astype(float)
            q, i = cKDTree(d['v']).query(b0, k=4)
            w = 1 / np.maximum(q, 1e-5); w /= w.sum(1, keepdims=True)
            FW = (d['W'][i] * w[..., None]).sum(1)
            # The face is all head: the neck's share reached up to the eyes and moved the lids off the eyeballs and the skin off its stubble.
            m_ = json.load(open(os.path.join(D, cid, 'eyes.json')))['marks']; u_, n_ = m_['under'], m_['nape']
            line = np.interp(full[:, 1], [u_[1], n_[1]], [u_[2] - 0.004, n_[2] + 0.006]); fc = smooth(-0.014, 0.004, full[:, 2] - line)[:, None]
            hd = np.zeros_like(FW); hd[:, [str(x) for x in d['names']].index('head')] = 1; FW = FW * (1 - fc) + hd * fc
            fb = np.load(os.path.join(D, cid, 'body.npz'))
            out['full'] = easy_hands(pose(cid, 1.0, full, FW), hw(FW), fb['li'], fb['ls'], fb['lt'], J, f['thick'].get('hand', 1.0), f['base'])[0].astype(np.float32)
            nm = [str(x) for x in d['names']]
            out['fullarm'] = FW[:, [j for j, x in enumerate(nm) if x.split('.')[0] in ('loarm', 'hand')]].sum(1).astype(np.float32)
        os.makedirs(os.path.join(D, cid[0]), exist_ok=True)
        np.savez(os.path.join(D, cid[0], 'legs.npz' if 'legs' in cid else 'figure.npz'), **out)
        v = seq[-1]
        print(cid, 'soles off by %.4f' % dz, 'box', v.min(0).round(3), v.max(0).round(3))


if __name__ == '__main__':
    main()
