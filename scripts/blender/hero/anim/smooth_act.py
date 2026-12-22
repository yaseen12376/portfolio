"""Take the jitter out of the solved Contact act without a fresh solve.

Each in-between frame is solved on its own (inbetween_act.py), and where the
collision tests switch on and off from one frame to the next the solution
zig-zags: the pelvis, and with it everything above, wobbles by a few pixels
a frame, and the head (at the end of the longest chain) most of all.

This low-passes the whole saved solution (build/review/contact/act/act_x.npy)
in time, then puts the contacts back: with the trunk, neck and head held on
the smoothed curves, it re-solves only the limbs that touch something that
frame (both legs to their foot targets; the left arm on the card; the right
hand on the résumé) by least squares against the same targets the in-between
solve used, pulled towards their own smoothed curves. The collision tests are
left out (the slow part), so small overlaps can come back; the render's cloth
push covers the shallow ones.

usage: python smooth_act.py [sigma]          (frames; default 1.5)
"""
import os, sys, time
import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.optimize import least_squares

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import act_rig as A
import solve_act as SA
import inbetween_act as IB
import patch_act_frames as PF
from rigfk import pose, joints_posed, deform

PRIOR = 0.3          # pull of a touching limb towards its smoothed curve
ARM_SIGMA = 0.7      # the arms are smoothed less: the throw keeps its snap
LEGS = ('thigh.L', 'shin.L', 'foot.L', 'thigh.R', 'shin.R', 'foot.R')
ARM = {'L': ('clavicle.L', 'upper_arm.L', 'forearm.L', 'hand.L'), 'R': ('clavicle.R', 'upper_arm.R', 'forearm.R', 'hand.R')}


def var_index(bones):
    idx, i = [], 0
    for b, axes in A.VARS:
        for _ in axes:
            if b in bones:
                idx.append(i)
            i += 1
    return np.array(idx, int)


def is_angle():
    return np.array([not b.endswith('@') for b, axes in A.VARS for _ in axes])


def limb_res(z, free, base, tg):
    v = base.copy()
    v[free] = z
    rot, loc = A.unpack(v)
    toes = {f'toe.{s}': (tg['feet'][s]['toe'], 0.0, 0.0) for s in 'LR' if tg['feet'][s]['toe'] > 0.5}
    P = pose(dict(rot, **toes), loc)
    j = joints_posed(P)
    r = []
    for s in 'LR':
        ft = tg['feet'][s]
        H = deform(P, f'foot.{s}', A.HEEL[s])[0]
        B = A.ball_world(P, s)
        r += list(ft['w']['H'] * (H - ft['tg']['H'])) + list(ft['w']['B'] * (B - ft['tg']['B']))
        if ft['flat']:
            r += [3.0 * A.axis(P, f'foot.{s}', (1.0, 0, 0))[2]]
    if tg['card']:
        r += list(15 * (j['elbow.L'] - SA.ARM0[0])) + list(15 * (j['wrist.L'] - SA.ARM0[1]))
    if tg['grip'] is not None:
        r += list(10 * (A.grip(j, 'R') - tg['grip']))
    r += A.collisions(j, {'L': ('card',)} if tg['card'] else {})
    r += A.twist_res(rot)
    sc = A.xscale()[free]
    r += list(PRIOR * (z - base[free]) / sc)
    return np.array(r)


def main(sigma=1.5):
    rows = IB.key_rows(PF.keys_from_json())
    tr = IB.Tracks(rows)
    X = np.load(PF.XS)
    ang = is_angle()
    Xu = X.copy()
    Xu[:, ang] = np.unwrap(X[:, ang], period=360.0, axis=0)
    Xs = gaussian_filter1d(Xu, sigma, axis=0, mode='nearest')
    arms = var_index(ARM['L'] + ARM['R'])
    Xs[:, arms] = gaussian_filter1d(Xu[:, arms], ARM_SIGMA, axis=0, mode='nearest')
    lo, hi = A.bounds()
    legs = var_index(LEGS)
    out, t0 = [], time.time()
    for t in range(len(X)):
        tg = PF.frame(tr, t, X[t])['tg']
        free = [legs]
        if tg['card']:
            free.append(var_index(ARM['L']))
        if tg['grip'] is not None:
            free.append(var_index(ARM['R']))
        free = np.concatenate(free)
        base = Xs[t].copy()
        # the bounds are on the principal branch; the unwrapped curve may sit a turn away
        z0 = np.clip(base[free], lo[free] + 1e-6, hi[free] - 1e-6)
        res = least_squares(limb_res, z0, args=(free, base, tg), method='trf', bounds=(lo[free], hi[free]),
                            x_scale=A.xscale()[free], max_nfev=200, diff_step=1e-3)
        x = base.copy()
        x[free] = res.x
        out.append(x)
        if t % 24 == 0:
            print(f'f{t:3d} cost {res.cost:.4f}  ({time.time() - t0:.0f}s)', flush=True)
    out = np.array(out)
    # angles back onto the branch the saved solution used (unwrap only moved
    # a curve where it crossed +-180)
    out[:, ang] -= 360.0 * np.round((out[:, ang] - X[:, ang]) / 360.0)
    frames = [PF.frame(tr, t, out[t]) for t in range(len(out))]
    return X, out, frames, rows


def report(X, Y):
    def hp(x):
        rot, loc = A.unpack(x)
        return joints_posed(pose(rot, loc))
    J0 = [hp(x) for x in X]
    J1 = [hp(x) for x in Y]
    PX = 200
    for tag, J in (('before', J0), ('after', J1)):
        p = np.array([j['head_top'] for j in J]) * PX
        v = np.diff(p, axis=0); sp = np.linalg.norm(v, axis=1)
        c = (v[:-1] * v[1:]).sum(1) / (sp[:-1] * sp[1:] + 1e-9)
        zig = int(((c < 0) & (sp[:-1] > 1.5) & (sp[1:] > 1.5)).sum())
        acc = np.linalg.norm(np.diff(p, 2, axis=0), axis=1)
        print(f'{tag:7s} head reversals {zig:3d}  head jolt max {acc.max():5.1f}px mean {acc.mean():4.1f}')
    for k in ('ankle.L', 'ankle.R', 'wrist.L', 'wrist.R'):
        d = np.linalg.norm(np.array([j[k] for j in J1]) - np.array([j[k] for j in J0]), axis=1) * PX
        print(f'  {k:8s} moved max {d.max():5.1f}px mean {d.mean():4.1f}')


if __name__ == '__main__':
    sigma = float(sys.argv[1]) if len(sys.argv) > 1 else 1.5
    X, Y, frames, rows = main(sigma)
    report(X, Y)
    if '--write' in sys.argv:
        IB.export(frames, rows, os.path.join(HERE, 'contact_act.json'))
        np.save(PF.XS, Y)
        print('wrote contact_act.json', len(frames), 'frames')
    else:
        np.save(os.path.join(HERE, '_smooth_preview.npy'), Y)
