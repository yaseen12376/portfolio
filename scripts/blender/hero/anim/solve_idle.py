"""The Contact lean idle: 288 frames (12 s at 24 fps), a seamless loop.

Layers (research_notes/Natural lean and crossed legs/lean_motion.md):
  breath   3 breaths of 96 frames, inhale 56 / exhale 40, amplitude 1.0/0.8/1.1,
           a wave up the body (pelvis 0, spine +2, chest +4, shoulders +5, head +7)
  settle   once per loop he sinks a little further into the arm (48 in, hold 30,
           60 out), the card shoulder riding up, the hips swaying after it
  tap      one foot event: two small taps of the crossing toe (frames 200-212)
  hand     the free hand drifts with the breath, 7 frames late
Every frame is solved with the lean solver, so the feet stay planted and the
forearm stays on the card while the layers move the body. The curves are
then low-passed as a loop (FFT, so the seam stays seamless) and checked.

usage: python solve_idle.py out.json
"""
import sys, os, json, math
HERE = os.path.dirname(os.path.abspath(__file__))
import numpy as np
import solve_lean2 as SL
from rigfk import pose, joints_posed, deform

N = 288
FEET0 = None
ARM0 = None
P_BASE = dict(SL.P0, leg_L=22.0, torso=18.0, hips_sep=0.36, cross_dx=0.09)


def bump(t, a, rise, hold, fall):
    """0 -> 1 -> 0, zero velocity at every corner (smoothstep edges)."""
    t = t % N
    if t < a or t > a + rise + hold + fall:
        return 0.0
    u = t - a
    if u < rise:
        return SL_smooth(u / rise)
    if u < rise + hold:
        return 1.0
    return 1.0 - SL_smooth((u - rise - hold) / fall)


def SL_smooth(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


def breath(t):
    t = t % N
    k, u = divmod(t, 96.0)
    amp = (1.0, 0.8, 1.1)[int(k)]
    if u < 56:
        return amp * 0.5 * (1 - math.cos(math.pi * u / 56))
    return amp * 0.5 * (1 + math.cos(math.pi * (u - 56) / 40))


def tap(t):
    """Two taps of the crossing toe: up 4 frames, down 2, twice (frames 200-212)."""
    t = t % N
    out = 0.0
    for s in (200.0, 206.0):
        u = t - s
        if 0 <= u < 4:
            out = max(out, SL_smooth(u / 4))
        elif 4 <= u < 6:
            out = max(out, 1 - SL_smooth((u - 4) / 2))
    return out


def layers(t):
    s = bump(t, 40, 48, 30, 60)          # sink into the arm
    sw = bump(t, 44, 48, 30, 60)         # hips follow 4 frames later
    return dict(
        torso=P_BASE['torso'] + 1.5 * s,
        leg_L=P_BASE['leg_L'] + 0.8 * s,
        hip_dz=P_BASE['hip_dz'] - 0.03 * sw,
        shrug=P_BASE['shrug'] + 2.0 * s + 1.0 * breath(t - 5),
        tap=0.035 * tap(t),
        # pins: bone axis offsets from the base solution (degrees)
        pins={('spine', 0): -0.5 * breath(t - 2), ('chest', 0): -1.3 * breath(t - 4),
              ('clavicle.R', 0): 0.8 * breath(t - 5),
              ('neck', 0): 0.4 * breath(t - 6), ('head', 0): 0.3 * breath(t - 7),
              ('forearm.R', 0): 1.0 * breath(t - 7) + 0.6 * math.sin(2 * math.pi * (t - 20) / N)},
    )


IDX = {}
NOT_RLEG = None
_i = 0
for b, axes in SL.VARS:
    for c in axes:
        IDX[(b.rstrip('@') + ('@' if b.endswith('@') else ''), SL.AX[c])] = _i
        _i += 1


NOT_RLEG = np.array([i for (b, ax), i in sorted(IDX.items(), key=lambda kv: kv[1])
                     if b not in ('thigh.R', 'shin.R', 'foot.R')])


def residuals_t(v, p, x_base, lay):
    r = SL.residuals(v, p)
    rot, loc = SL.unpack(v)
    P = pose(rot, loc)
    extra = []
    # feet planted in the world where the base pose put them (the tap lifts the right one)
    hl, tl = deform(P, 'foot.L', SL.HEEL_L)[0], deform(P, 'foot.L', SL.TOE_TIP_L)[0]
    hr, trr = deform(P, 'foot.R', SL.HEEL_R)[0], deform(P, 'foot.R', SL.TOE_TIP_R)[0]
    up = np.array([0, 0, lay['tap']])
    for q, q0 in ((hl, FEET0[0]), (tl, FEET0[1]), (hr, FEET0[2] + up), (trr, FEET0[3] + up)):
        extra += list(20 * (q - q0))
    # the forearm stays where it rests on the card
    jj = joints_posed(P)
    extra += list(15 * (jj['elbow.L'] - ARM0[0])) + list(15 * (jj['wrist.L'] - ARM0[1]))
    # during the tap everything but the right leg holds the no-tap solution
    if lay.get('hold') is not None:
        extra += list(3.0 * (v[NOT_RLEG] - lay['hold'][NOT_RLEG]))
    for (b, ax), off in lay['pins'].items():
        i = IDX[(b, ax)]
        extra.append(3.0 * (v[i] - (x_base[i] + off)) / 10)
    # stay near the base solution: no drift along free directions
    extra += list(0.02 * (v - x_base) / 10)
    return np.concatenate([r, extra])


def main(out):
    import json as _j
    from scipy.optimize import least_squares
    start = _j.load(open(os.path.join(HERE, 'lean_start.json')))
    rot0 = {k: tuple(v) for k, v in start['rot'].items()}
    rot0['hips'] = (rot0['hips'][0], 25.0, rot0['hips'][2]); rot0['forearm.L'] = (86.0, 0, 0)
    x0 = SL.pack(rot0, {k: tuple(v) for k, v in start['loc'].items()})
    base = SL.solve(P_BASE, x0).x
    rb, lb = SL.unpack(base); Pb = pose(rb, lb)
    global FEET0, ARM0
    jb = joints_posed(Pb); ARM0 = [jb['elbow.L'], jb['wrist.L']]
    FEET0 = [deform(Pb, 'foot.L', SL.HEEL_L)[0], deform(Pb, 'foot.L', SL.TOE_TIP_L)[0],
             deform(Pb, 'foot.R', SL.HEEL_R)[0], deform(Pb, 'foot.R', SL.TOE_TIP_R)[0]]
    lo, hi = SL.bounds()
    X = np.zeros((N, len(base)))
    x = base.copy()
    for t in range(N):
        lay = layers(t)
        p = dict(P_BASE, torso=lay['torso'], leg_L=lay['leg_L'], hip_dz=lay['hip_dz'], shrug=lay['shrug'])
        kw = dict(method='trf', bounds=(lo, hi), x_scale=10.0, ftol=1e-12, xtol=1e-12, gtol=1e-12, max_nfev=400)
        tp = lay['tap']
        lay['tap'] = 0.0
        res = least_squares(residuals_t, np.clip(x, lo + 1e-6, hi - 1e-6), args=(p, base, lay), **kw)
        x = res.x
        if tp > 0:                          # the tap: only the right leg moves
            lay['tap'] = tp; lay['hold'] = x.copy(); p['toe_up'] = tp
            res = least_squares(residuals_t, np.clip(x, lo + 1e-6, hi - 1e-6), args=(p, base, lay), **kw)
            X[t] = res.x
        else:
            X[t] = x
        if t % 24 == 0:
            print(f'frame {t:3d} cost {res.cost:.4f}', flush=True)
    # loop low-pass: keep harmonics below 48 (periods >= 6 frames: the taps survive)
    Fq = np.fft.rfft(X, axis=0)
    Fq[48:] = 0
    Xs = np.fft.irfft(Fq, n=N, axis=0)
    # checks
    def contacts(xv):
        rot, loc = SL.unpack(xv); P = pose(rot, loc); j = joints_posed(P)
        return np.concatenate([j['elbow.L'], j['wrist.L'], j['ankle.L'], deform(P, 'foot.L', SL.TOE_TIP_L)[0],
                               deform(P, 'foot.R', SL.TOE_TIP_R)[0]])
    c0 = contacts(base)
    drift = np.array([np.abs(contacts(Xs[t]) - c0).reshape(5, 3).max(1) for t in range(N)])
    print('max contact drift (elbow, wrist, ankle.L, toe.L, toe.R):', np.round(drift.max(0), 4))
    acc = np.abs(np.diff(np.vstack([Xs, Xs[:2]]), 2, axis=0)).max(0)
    worst = np.argsort(acc)[-5:]
    A = np.abs(np.diff(np.vstack([Xs, Xs[:2]]), 2, axis=0))
    for i in worst:
        print('   ', [k for k, v in IDX.items() if v == i][0], 'peak acc at frames', list(np.argsort(A[:, i])[-4:]))
    np.save('idle_raw.npy', X)
    names = [k for k, _ in sorted(IDX.items(), key=lambda kv: kv[1])]
    print('largest per-frame acceleration (deg/frame^2):', [(names[i], round(float(acc[i]), 3)) for i in worst])
    rng = Xs.max(0) - Xs.min(0)
    print('largest ranges (deg):', [(names[i], round(float(rng[i]), 2)) for i in np.argsort(rng)[-8:]])
    frames = []
    for t in range(N):
        rot, loc = SL.unpack(Xs[t])
        rot = SL.with_twist(rot)
        frames.append(dict(rot={k: [round(float(a), 3) for a in v] for k, v in rot.items()},
                           loc={k: [round(float(a), 5) for a in v] for k, v in loc.items()}))
    json.dump(dict(fps=24, frames=frames, note='Contact lean idle, solved per frame (scratchpad lean/solve_idle.py)'),
              open(out, 'w'))
    print('wrote', out, len(frames))


if __name__ == '__main__':
    main(sys.argv[1])
