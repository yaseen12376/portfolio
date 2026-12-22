"""The solved Work act (inbetween_work_act.py) with its eyes, lids, face and
hands, written for clips.py; then every frame checked.

The eyes lead: a jump of 2-3 frames, the head behind them; a blink covers each
large shift. They rest on points in the world, so they stay on them while the
head turns, and never turn further in the head than eyes do (SI.REACH).

usage: python export_work_act.py [work_act_x.npz] [work_act.json]
"""
import os, sys, json, math
import inbetween_work_act as IB
import numpy as np
from eye_aim import gaze_point
W, SA, SI, CL, A, K, CC = IB.W, IB.SA, IB.SI, IB.CL, IB.A, IB.K, IB.CC
ease = SI.ease
T = IB.LAST + 1

F_YOU2 = dict(SA.F_YOU, brow_up_L=0.6, brow_up_R=0.55, jaw=0.35, close=0.1)
F_OUT = dict(SA.F_SOFT, close=0.5)
# frame it starts, frames it takes, the face. It changes just before or after a
# fast turn of the head, never in the middle of one (it would not be seen).
FACES = [(0, 1, SA.REST), (11, 7, SA.F_NOTICE), (27, 8, SA.F_WATCH), (46, 9, SA.F_SOFT), (100, 5, SA.F_COUNTED), (112, 8, SA.F_JOY), (152, 8, SA.F_YOU),
         (174, 12, F_YOU2), (197, 12, F_OUT), (220, 9, SA.F_SMIRK), (238, 15, SA.REST)]
BEAT = dict(cheek_L=0.14, cheek_R=0.14, brow_up_L=0.35, brow_up_R=0.30, jaw=0.30, smile_L=0.08, smile_R=0.08)      # each landing lights his face up a little
BLINKS = (8, 26, 45, 69, 111, 151, 187, 218, 240)
WIDE = [(0, 0.0), (10, 0.0), (15, 0.55), (26, 0.4), (32, 0.85), (43, 0.7), (52, 0.35), (98, 0.35), (102, 1.0), (111, 0.9), (118, 0.5), (149, 0.5), (155, 1.0), (185, 1.0),
        (193, 0.35), (220, 0.35), (239, 0.2), (252, 0.0), (IB.LAST, 0.0)]

MIX = {56: 'ease', 57: 'ease', 65: 'reach1', 66: 'reach2', 207: 'reach2', 208: 'reach1', 217: 'ease', 218: 'ease'}       # hands between two shapes


def lids(rot, loc, gaze):
    M = SI.head_mat(rot, loc)
    v = M[:3, :3].T @ (gaze - M[:3, 3]) - SI.EYE0
    far = np.linalg.norm(v); v = v / far
    az, p = math.degrees(math.atan2(v[0], -v[1])), math.degrees(math.asin(v[2]))
    a, q = min(max(az, -SI.REACH[0]), SI.REACH[0]), min(max(p, -SI.REACH[1]), SI.REACH[2])
    ar, pr = math.radians(a), math.radians(q)
    d = np.array([math.sin(ar) * math.cos(pr), -math.cos(ar) * math.cos(pr), math.sin(pr)])
    return min(0.34, max(0.10, 0.14 - 0.011 * q)), a, q, M[:3, :3] @ (SI.EYE0 + far * d) + M[:3, 3]


def face_at(t):
    f = dict(FACES[0][2])
    for a, n, g in FACES[1:]:
        if t >= a:
            f = SI.mixf(f, g, ease((t - a + 1) / n))
    b = IB.beat(t, 0.5)
    return {k: v + b * BEAT.get(k, 0.0) for k, v in f.items()}


def build(X):
    ks = {k['name']: k for k in json.load(open(os.path.join(IB.HERE, 'work_act_keys.json')))['keys']}
    F = IB.plan()[2]
    g = lambda n: np.array(ks[n]['gaze_at'], float)
    walk = gaze_point(ks['notice']['rot'], ks['notice']['loc'], -17, -8)     # the shopper, a few steps in
    EYES = [(8, g('notice'), 3), (16, np.array(walk), 9), (26, SI.CAMERA, 3), (45, g('lift'), 3), (64, g('out side'), 12), (86, g('in side'), 16), (113, g('dance'), 4),
            (151, SI.CAMERA, 3), (187, g('out side'), 3), (197, g('lift'), 12), (218, SI.CAMERA, 3), (240, SI.FLOOR, 3)]
    wide = np.interp(np.arange(T), *zip(*WIDE))
    out, ang = [], []
    for t in range(T):
        rot, loc = W.unpack(X[t])
        P = W.pose(rot, loc)
        down = 1.0 - min(1.0, sum(math.sin(math.pi * np.clip((t - a) / (b - a), 0, 1)) for a, b in (IB.RF[:2], IB.RF[2:])))
        toe = W.A.toe_bend(P, 'R') * down
        if toe > 0.05:
            rot['toe.R'] = (float(toe), 0.0, 0.0)
        lid, az, p, gaze = lids(rot, loc, SI.eye_track(t, EYES))
        ang.append((az, p))
        lid = max(lid * (1 - wide[t]), SI.blink_at(t, BLINKS))
        out.append(dict(rot={b: [round(float(c), 4) for c in e] for b, e in rot.items()}, loc={b: [round(float(c), 5) for c in e] for b, e in loc.items()},
                        gaze_at=[round(float(c), 4) for c in gaze], blink=round(float(lid), 4), face={k: round(float(v), 4) for k, v in face_at(t).items()},
                        hand_R=MIX.get(t, F[t]['hand']), hand_L='fist'))
    return out, np.array(ang), F


def _check(st):
    return W.skin_check(st)


def check(fr, F, X, pool):
    P = [W.pose({b: tuple(v) for b, v in f['rot'].items()}, {b: tuple(v) for b, v in f['loc'].items()}) for f in fr]
    J = [W.joints_posed(p) for p in P]
    tip = np.array([W.hip(p) for p in P])                                  # the little person's hips
    e = {q: np.array([np.abs(W.hand_pts(P[t], q) - F[t]['hold'][q][0]).max() if F[t]['hold'][q][1] > 40 else 0 for t in range(T)]) * 100 for q in 'LR'}
    on = np.array([f['hip'][1] > 20 for f in F])
    et = np.array([np.linalg.norm(tip[t] - F[t]['hip'][0]) for t in range(T)]) * 100 * on
    print('planted hands off by (cm): L %.2f at %d, R %.2f at %d | walking hand off its path %.2f at %d' % (e['L'].max(), e['L'].argmax(), e['R'].max(), e['R'].argmax(), et.max(), et.argmax()))
    fw = [A.feet_world(p) for p in P]
    stood = [t for t in range(T) if t <= IB.LF[0] or t >= IB.LF[3]]
    print('left foot slides %.2f cm while stood; right foot off its path %.2f' % (max(np.abs(fw[t]['L'][1] - W.FEET['L'][1]).max() for t in stood) * 100, max(np.abs(fw[t]['R'][1] - F[t]['footR'][0]).max() for t in range(T)) * 100))
    # jitter: the part of the path faster than ~5 Hz, as it shows on the page
    from scipy.ndimage import gaussian_filter1d
    M = [p['head'] @ np.linalg.inv(W.REST['head']) for p in P]
    pts = dict(nose=[m[:3, :3] @ np.array([0, -0.75, -0.2]) + m[:3, 3] for m in M], neck=[j['neck0'] for j in J], shR=[j['shoulder.R'] for j in J], elR=[j['elbow.R'] for j in J],
               wrR=[j['wrist.R'] for j in J], tip=tip, elL=[j['elbow.L'] for j in J], pelvis=[j['pelvis'] for j in J])
    for n, v in pts.items():
        v = np.array(v); d1 = np.diff(v, axis=0); d2 = np.diff(d1, axis=0); d3 = np.diff(d2, axis=0)
        s = np.linalg.norm(d1, axis=1); a = np.linalg.norm(d2, axis=1); q = np.linalg.norm(d3, axis=1)
        zig = ((d2[1:] * d2[:-1]).sum(1) < 0) & (np.minimum(a[1:], a[:-1]) > 0.004)
        print(f'  {n:6s} peak speed {s.max() * 100:5.1f} cm/f at {s.argmax():3d} | accel {a.max() * 100:4.1f} at {a.argmax():3d} | jerk {q.max() * 100:4.1f} at {q.argmax():3d} | zig-zags {int(zig.sum())} {list(np.where(zig)[0])[:8]}')
    r = pool.map(_check, fr, 4)
    worst = {}
    for t, d in enumerate(r):
        for k, v in d.items():
            worst.setdefault(k, []).append((v, t))
    for k, v in sorted(worst.items(), key=lambda q: -max(q[1])[0]):
        m = max(v); print(f'  {k:16s} {m[0]:4.1f} cm at {m[1]:3d} | over 2 cm in frames {[t for x, t in v if x > 2.0][:3]}..{[t for x, t in v if x > 2.0][-1:]} n={sum(x > 2.0 for x, _ in v)}')
    c = counters(fr)
    print('counts', c)
    json.dump(dict(notice=10, naive=[t for t, k in c if k == 'naive'], real_in=[t for t, k in c if k == 'real in'], real_out=[t for t, k in c if k == 'real out'],
                   look=154, home=220), open(os.path.join(IB.HERE, 'work_act_events.json'), 'w'))


def counters(fr, band=0.12):
    """Both counters run over the finished clip, on the walking hand's middle
    (metres from the line): the naive one counts every change of side, the real
    one only a full crossing of the 12 cm band (as the retail scene does)."""
    z = np.array(CL.work_pt((SA.LINE_X, 0, 0)))[0]
    x = [(W.hip(W.pose({b: tuple(v) for b, v in f['rot'].items()}, {b: tuple(v) for b, v in f['loc'].items()}))[0] - z) / 0.6 for f in fr]
    out, side, last = [], 1, 1
    for t in range(IB.DOWN, IB.AWAY + 1):
        s = 1 if x[t] > 0 else -1
        if s != last:
            out.append((t, 'naive')); last = s
        if side * x[t] < -band:
            side = -side; out.append((t, 'real ' + ('in' if side < 0 else 'out')))
    return out


def main():
    from multiprocessing import Pool
    src = sys.argv[1] if len(sys.argv) > 1 else os.path.join(IB.HERE, 'work_act_x.npz')
    out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(IB.HERE, 'work_act.json')
    X = np.load(src)['x']
    fr, ang, F = build(X)
    json.dump(dict(fps=24, frames=fr), open(out, 'w'))
    print('wrote', out, len(fr), 'frames', f'{len(fr) / 24:.1f} s | eyes az {ang[:, 0].min():+.0f}..{ang[:, 0].max():+.0f} pitch {ang[:, 1].min():+.0f}..{ang[:, 1].max():+.0f}')
    with Pool(6, initializer=IB._init) as pool:
        check(fr, F, X, pool)


if __name__ == '__main__':
    main()
