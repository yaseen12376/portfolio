"""Make the résumé act begin and end on the lean's idle loop, so the page can
cut between the two pre-rendered clips without a pop.

The act's lean key and the idle loop were each solved on their own and
differ (his head by ~0.3, the hanging arm by more). This blends the act's
opening (notice, load) out of the idle loop from frame K on, and its settle
into the idle loop so that the act's last frame IS idle frame K: after the
act the page goes on with the idle from K + 1. On a click the page waits for
an idle frame close to K (most are: the loop only breathes and sways), then
crossfades a frame or two into the act.

The blend is in joint angles, then the limbs that touch something are put
back on their contacts (smooth_act.limb_res: the feet, the card hand).

usage: python splice_act_idle.py [K] [--write]     (K: idle frame, default 149)
"""
import os, sys, json
import numpy as np
from scipy.optimize import least_squares

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import act_rig as A
import inbetween_act as IB
import patch_act_frames as PF
import smooth_act as SM

HEAD = 12      # frames of the act's opening blended out of the idle
TAIL = 22      # frames of its settle blended into the idle


def _slices():
    out, i = [], 0
    for b, axes in A.VARS:
        out.append((b, axes, slice(i, i + len(axes))))
        i += len(axes)
    return out


SLICES = _slices()


def blend(xa, xb, w):
    """w * xa + (1 - w) * xb, bone by bone. A three-axis bone is slerped (its
    two Euler triples can name one rotation on different branches, as the
    lean's upper arm does: a straight blend would swing it round), then put
    back on xa's branch; the one- and two-axis bones and the root's location
    blend straight."""
    from scipy.spatial.transform import Rotation as Rot, Slerp
    out = w * xa + (1 - w) * xb
    for b, axes, sl in SLICES:
        if b.endswith('@') or axes != 'xyz':
            if not b.endswith('@'):
                d = (xb[sl] - xa[sl] + 180.0) % 360.0 - 180.0
                out[sl] = xa[sl] + (1 - w) * d
            continue
        ra, rb = Rot.from_euler('xyz', xa[sl], degrees=True), Rot.from_euler('xyz', xb[sl], degrees=True)
        r = Slerp([0.0, 1.0], Rot.concatenate([rb, ra]))([w])[0]
        e = r.as_euler('xyz', degrees=True)
        alt = np.array([e[0] + 180.0, 180.0 - e[1], e[2] + 180.0])
        cands = [c - 360.0 * np.round((c - xa[sl]) / 360.0) for c in (e, alt)]
        out[sl] = min(cands, key=lambda c: np.abs(c - xa[sl]).sum())
    return out


def smoothstep(u):
    u = min(max(u, 0.0), 1.0)
    return u * u * (3 - 2 * u)


def main(K=149, write=False):
    idle = json.load(open(os.path.join(HERE, 'contact_idle.json'), encoding='utf-8'))['frames']
    NI = len(idle)
    XI = np.array([A.pack({b: tuple(v) for b, v in f['rot'].items()}, {b: tuple(v) for b, v in f['loc'].items()}) for f in idle])
    X = np.load(PF.XS)
    n = len(X)
    ang = SM.is_angle()
    rows = IB.key_rows(PF.keys_from_json())
    tr = IB.Tracks(rows)
    lo, hi = A.bounds()
    legs = SM.var_index(SM.LEGS)
    out = X.copy()

    def near(a, b):
        # b expressed on a's branch, so the blend takes the short way round
        b = b.copy()
        b[ang] = a[ang] + ((b[ang] - a[ang] + 180.0) % 360.0 - 180.0)
        return b

    for t in range(n):
        if t <= HEAD:
            w = smoothstep(t / HEAD)                  # 0: idle, 1: act
            xi = near(X[t], XI[(K + t) % NI])
        elif t >= n - 1 - TAIL:
            w = 1.0 - smoothstep((t - (n - 1 - TAIL)) / TAIL)
            xi = near(X[t], XI[(K - (n - 1 - t)) % NI])
        else:
            continue
        base = blend(X[t], xi, w)
        if w in (0.0, 1.0) and t in (0, n - 1):
            out[t] = base
            continue
        tg = PF.frame(tr, t, X[t])['tg']
        free = [legs]
        if tg['card']:
            free.append(SM.var_index(SM.ARM['L']))
        free = np.concatenate(free)
        z0 = np.clip(base[free], lo[free] + 1e-6, hi[free] - 1e-6)
        res = least_squares(SM.limb_res, z0, args=(free, base, tg), method='trf', bounds=(lo[free], hi[free]),
                            x_scale=A.xscale()[free], max_nfev=200, diff_step=1e-3)
        out[t] = base
        # the contact fix fades out toward the idle end: there the idle's own
        # solve is the pose (its card hand sits a few pixels off the act's)
        out[t][free] = base[free] + min(1.0, 3.0 * w) * (res.x - base[free])
    # the ends are the idle frames themselves (not re-pinned: they are the idle's own solve)
    out[0] = blend(X[0], XI[K % NI], 0.0)
    out[n - 1] = blend(X[n - 1], XI[K % NI], 0.0)
    return X, out, rows, tr, K


def _twisted(Y, t):
    import solve_act as SA
    r, _ = A.unpack(Y[t])
    return SA.with_twist_L(r, 90.0)   # the palm on the card: forearm 45 + hand 45


def report(X, Y, K):
    import json as _j
    from rigfk import pose, joints_posed
    idle = _j.load(open(os.path.join(HERE, 'contact_idle.json'), encoding='utf-8'))['frames']

    def J(x):
        r, l = A.unpack(x)
        j = joints_posed(pose(r, l))
        return np.array([j[k] for k in sorted(j)])

    def Jf(fr):
        j = joints_posed(pose({b: tuple(v) for b, v in fr['rot'].items()}, {b: tuple(v) for b, v in fr['loc'].items()}))
        return np.array([j[k] for k in sorted(j)])

    ib = Jf(idle[K])
    jy0 = Jf(dict(rot=_twisted(Y, 0), loc=A.unpack(Y[0])[1]))
    jy1 = Jf(dict(rot=_twisted(Y, len(Y) - 1), loc=A.unpack(Y[-1])[1]))
    print('act f0 vs idle K: %.1fpx   act end vs idle K: %.1fpx  (with the card hand twist)' % (
        np.linalg.norm(jy0 - ib, axis=1).max() * 200, np.linalg.norm(jy1 - ib, axis=1).max() * 200))
    p = np.array([J(y) for y in Y]) * 200
    sp = np.linalg.norm(np.diff(p, axis=0), axis=2).max(1)
    print('largest per-frame joint step in the blended stretches: head %.1fpx, tail %.1fpx' % (sp[:HEAD + 2].max(), sp[-TAIL - 2:].max()))


if __name__ == '__main__':
    K = int(next((a for a in sys.argv[1:] if a.isdigit()), 149))
    X, Y, rows, tr, K = main(K)
    report(X, Y, K)
    if '--write' in sys.argv:
        frames = [PF.frame(tr, t, Y[t]) for t in range(len(Y))]
        IB.export(frames, rows, os.path.join(HERE, 'contact_act.json'))
        np.save(PF.XS, Y)
        meta = dict(idle_anchor=K, head=HEAD, tail=TAIL)
        json.dump(meta, open(os.path.join(HERE, 'contact_act_splice.json'), 'w'), indent=1)
        print('wrote contact_act.json', len(frames), 'frames; splice', meta)
