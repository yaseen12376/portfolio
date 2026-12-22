"""The right arm, re-solved for a hand that pinches the résumé (paper_pinch.py)
instead of closing round it.

Two things, each over a short window, everything else left as solved:
  the grab   the pinch (thumb pad on the index finger's side) comes down to
             the sheet's edge, which its curl lifts off the floor, and no
             lower: the act's grip point aimed at the floor, which put the
             fingers through it. (The sheet itself is laid where the pinch
             comes down: paper_sim.FLOOR_SHIFT.)
  the hold   the wrist alone (the rest of the arm stays as signed off) turns
             the pinch toward him while he reads it and toward you while he
             shows it: a sheet hanging from a pinch faces the way the pinch
             does (index side to thumb pad), like a sign held up by its top
             edge. (--face: the whole arm, the pinch held in place: 30-45
             degrees through the show beats, too much.)

Least squares on the right arm alone (clavicle, upper arm, forearm, hand),
pulled toward the solved pose, then low-passed across the window.

usage: python pinch_arm.py [--write] [--face]   (--write: contact_act.json, act_x.npy)
"""
import os, sys
import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.optimize import least_squares

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import act_rig as A  # noqa: E402
import inbetween_act as IB  # noqa: E402
import patch_act_frames as PF  # noqa: E402
import smooth_act as SM  # noqa: E402
import paper_pinch as PP  # noqa: E402
import paper_sim as PS  # noqa: E402
from rigfk import pose, joints_posed  # noqa: E402

GRAB_WIN = (40, 62)          # where the grab is re-aimed
HOLD_WIN = (56, 80)          # where the wrist turns the sheet
READ, SHOW = (58, 66), (66, 79)
PRIOR = 0.3


def pinch(x, fr):
    rot, loc = A.unpack(x)
    P = pose(rot, loc)
    return PS.pinch_world(P, fr), joints_posed(P)


def ramp(t, a, b, edge=3.0):
    """1 inside [a, b], easing to 0 over `edge` frames outside."""
    if t < a - edge or t > b + edge:
        return 0.0
    u = min(1.0, (t - (a - edge)) / edge, ((b + edge) - t) / edge)
    return u * u * (3 - 2 * u)


def main(write=False, face=False):
    X = np.load(PF.XS)
    free = SM.var_index(SM.ARM['R'])
    lo, hi = A.bounds()
    sc = A.xscale()[free]
    fr = PP.frame(PS.THETA)
    sheet, zf = PS.floor_sheet(shift=False)
    i_edge = PS.NX - 1
    edge = sheet[PS.IDX(i_edge, PS.NY // 2)]
    o50 = pinch(X[PS.GRAB], fr)[0][0]
    shift = np.array([o50[0] - edge[0], o50[1] - edge[1], 0.0])
    print(f'sheet laid {np.round(shift[:2], 3)} over, so its edge lies under the pinch; '
          f'pinch at the grab {o50[2] - edge[2]:+.3f} from the edge height')
    # the pinch's path: as solved, but never below the sheet's edge round the grab
    T = np.arange(len(X))
    orig = np.array([pinch(X[t], fr)[0][0] for t in T])
    tz = orig[:, 2].copy()
    g0, g1 = GRAB_WIN
    win = (T >= g0) & (T <= g1)
    tz[win] = np.maximum(tz[win], edge[2] + 0.004)
    tz[win] = gaussian_filter1d(tz, 1.5)[win]
    tz[win] = np.maximum(tz[win], np.where((T[win] >= PS.GRAB - 1) & (T[win] <= PS.LIFT), edge[2], -99))
    target = orig.copy()
    target[:, 2] = tz
    Y = X.copy()
    for t in range(g0, (HOLD_WIN[1] + 4) if face else g1 + 1):
        wr = ramp(t, *READ) if face else 0.0
        ws = ramp(t, *SHOW) if face else 0.0
        wg = 1.0 if g0 <= t <= g1 else 0.0
        if not (wr or ws or wg):
            continue
        base = Y[t].copy()
        tg = target[t]

        def res(z):
            v = base.copy()
            v[free] = z
            (o, n, s, e), j = pinch(v, fr)
            r = list(12 * (o - tg))
            r.append(10 * max(0.0, (zf + 0.03) - j['hand_end.R'][2]))
            for w, look in ((wr, A.head_c(j)), (ws, A.CAM)):
                if w:
                    d = look - o
                    d[2] = 0.0
                    d /= np.linalg.norm(d)
                    r += [6 * w * (e @ d), 6 * w * e[2]]
            r += A.collisions(j, {})
            r += list(PRIOR * (z - X[t][free]) / sc)
            return np.array(r)

        z0 = np.clip(base[free], lo[free] + 1e-6, hi[free] - 1e-6)
        sol = least_squares(res, z0, bounds=(lo[free], hi[free]), x_scale=sc, max_nfev=300)
        Y[t][free] = sol.x
    # low-pass the arm across the re-solved stretch, easing back to the solve at its ends
    a, b = g0 - 2, (HOLD_WIN[1] + 6) if face else g1 + 2
    sm = gaussian_filter1d(Y[:, free], 1.2, axis=0)
    for t in range(a, b + 1):
        k = min(1.0, (t - a) / 4, (b - t) / 4)
        Y[t][free] = (1 - k) * Y[t][free] + k * sm[t]
    if not face:
        Y = wrist_turn(X, Y, fr)
    report(X, Y, fr, target, edge, zf)
    if write:
        rows = IB.key_rows(PF.keys_from_json())
        tr = IB.Tracks(rows)
        frames = [PF.frame(tr, t, Y[t]) for t in range(len(Y))]
        IB.export(frames, rows, os.path.join(HERE, 'contact_act.json'))
        np.save(PF.XS, Y)
        np.save(os.path.join(HERE, 'paper_floor_shift.npy'), shift)
        print('wrote contact_act.json and act_x.npy; floor shift', np.round(shift, 3))
    return Y


def wrist_turn(X, Y, fr):
    """The read and show beats: hand.R alone, turned so the pinch faces the
    reader, then low-passed across the beats."""
    hand = SM.var_index(('hand.R',))
    lo, hi = A.bounds()
    sc = A.xscale()[hand]
    Y = Y.copy()
    a, b = READ[0] - 4, SHOW[1] + 4
    for t in range(a, b + 1):
        wr, ws = ramp(t, READ[0], READ[1] - 1), ramp(t, SHOW[0], SHOW[1] - 4)
        w = max(wr, ws)
        if not w:
            continue
        base = Y[t].copy()

        def res(z):
            v = base.copy()
            v[hand] = z
            (o, n, s, e), j = pinch(v, fr)
            d = (A.head_c(j) if wr >= ws else A.CAM) - o
            d[2] = 0.0
            d /= np.linalg.norm(d)
            return np.array([4 * w * (1 - abs(n @ d)), 2 * w * max(0.0, s[2] - 0.3)] + list(PRIOR * (z - X[t][hand]) / sc))

        z0 = np.clip(base[hand], lo[hand] + 1e-6, hi[hand] - 1e-6)
        Y[t][hand] = least_squares(res, z0, bounds=(lo[hand], hi[hand]), x_scale=sc, max_nfev=200).x
    sm = gaussian_filter1d(Y[:, hand], 1.5, axis=0)
    for t in range(a - 2, b + 3):
        k = min(1.0, (t - (a - 2)) / 4, ((b + 2) - t) / 4)
        Y[t][hand] = (1 - k) * Y[t][hand] + k * sm[t]
    return Y


def report(X, Y, fr, target, edge, zf):
    print('frame  pinch off target   pinch z-edge   edge level   faces(look)   arm change (deg, max)')
    free = SM.var_index(SM.ARM['R'])
    for t in (44, 47, 50, 52, 53, 55, 58, 61, 63, 66, 69, 72, 75, 77, 80):
        (o, n, s, e), j = pinch(Y[t], fr)
        d = A.CAM - o if t >= SHOW[0] else A.head_c(j) - o
        d[2] = 0; d /= np.linalg.norm(d)
        print(f'{t:4d}   {np.linalg.norm(o - target[t]):.3f}            {o[2] - edge[2]:+.3f}         '
              f'{abs(e[2]):.2f}         {abs(n @ d):.2f}          {np.abs(Y[t][free] - X[t][free]).max():5.1f}')


if __name__ == '__main__':
    main('--write' in sys.argv, '--face' in sys.argv)
