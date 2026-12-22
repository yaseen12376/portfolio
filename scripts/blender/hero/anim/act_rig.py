"""Full-body pose solving for the Contact act (anim/solve_act.py): every
bone free within joint limits, the root free to walk, and a key described by
what it must touch (feet planted, on the ball or in the air; a hand on the
paper; the forearm on the card), where it faces and looks, and where its
weight is. Built on the lean solver's numpy copy of the rig (rigfk).

Floor coordinates are the page camera's: r along screen right, f into the
screen (away from the viewer), heights above the floor. A facing `th` is in
degrees from looking at the camera: 0 at the viewer, -90 screen left,
+90 screen right (toward the card), 180 away."""
import math
import numpy as np
from scipy.spatial.transform import Rotation as Rot
import solve_lean2 as SL
from rigfk import pose, joints_posed, deform, REST

R, F, ZS = SL.R, SL.F, SL.ZS
UP = np.array([0.0, 0.0, 1.0])
HEEL = {'L': SL.HEEL_L, 'R': SL.HEEL_R}
TIP = {'L': SL.TOE_TIP_L, 'R': SL.TOE_TIP_R}
FOOT_LEN = float(np.linalg.norm((SL.TOE_TIP_L - SL.HEEL_L)[:2]))
# The ball of the foot, where the shoe bends (rig.BALL_Y, the toe bone's
# root on the sole's underside): on a 'ball' contact it is the ball that is
# on the floor, the toe bent back flat on it, as a real shoe stands.
from rigfk import J as _J
BALL = {'L': np.array(_J['ball'], float), 'R': np.array(_J['ball'], float) * np.array([-1.0, 1.0, 1.0])}
BALL_BACK = float(np.linalg.norm((SL.TOE_TIP_L - BALL['L'])[:2]))     # from the flat foot's tip back to the ball
_HB = BALL['L'] - SL.HEEL_L
REST_PITCH = math.degrees(math.atan2(-_HB[2], np.linalg.norm(_HB[:2])))
HEEL_BACK = 0.10          # the heel's floor point behind the ankle's
ANKLE_H = 0.29            # ankle height over a flat foot

# the page camera (clips.LEAN_VIEWS[0]): target, distance, azimuth, elevation, lens
CAM_T, CAM_D, CAM_AZ, CAM_EL, CAM_LENS = np.array([0.70, -0.36, -1.55]), 17.5, -20.0, 3.0, 100.0
_a, _e = math.radians(CAM_AZ), math.radians(CAM_EL)
CAM = CAM_T + CAM_D * np.array([math.sin(_a) * math.cos(_e), -math.cos(_a) * math.cos(_e), math.sin(_e)])


def W(rf, h=0.0):
    """Floor coordinates (r, f) and a height above the floor -> world."""
    return rf[0] * R + rf[1] * F + np.array([0.0, 0.0, ZS + h])


def u2(th):
    t = math.radians(th)
    return np.array([math.sin(t), -math.cos(t)])


def r2(th):
    """His right, facing th (floor coordinates)."""
    d = u2(th)
    return np.array([d[1], -d[0]])


def U(th):
    d = u2(th)
    return d[0] * R + d[1] * F


def RF(p):
    return np.array([p @ R, p @ F])


def theta(v):
    return math.degrees(math.atan2(v @ R, -(v @ F)))


VARS = [('root', 'xyz'), ('root@', 'xyz'), ('hips', 'xyz'), ('spine', 'xyz'), ('chest', 'xyz'),
        ('neck', 'xyz'), ('head', 'xyz'),
        ('thigh.L', 'xyz'), ('shin.L', 'x'), ('foot.L', 'xyz'),
        ('thigh.R', 'xyz'), ('shin.R', 'x'), ('foot.R', 'xyz'),
        ('clavicle.L', 'xz'), ('upper_arm.L', 'xyz'), ('forearm.L', 'x'), ('hand.L', 'xz'),
        ('clavicle.R', 'xz'), ('upper_arm.R', 'xyz'), ('forearm.R', 'x'), ('hand.R', 'xz')]
AX = {'x': 0, 'y': 1, 'z': 2}
LIM = {
    'root': ((-30, 30), (-30, 30), (-200, 200)), 'root@': ((-6, 6), (-6, 6), (-2, 1)),
    'hips': ((-30, 45), (-50, 50), (-20, 20)),
    'spine': ((-20, 30), (-30, 30), (-20, 20)), 'chest': ((-20, 30), (-30, 30), (-20, 20)),
    'neck': ((-35, 35),) * 3, 'head': ((-35, 35),) * 3,
    'thigh.L': ((-50, 125), (-45, 45), (-40, 40)), 'thigh.R': ((-50, 125), (-45, 45), (-40, 40)),
    'shin.L': ((-150, 0),), 'shin.R': ((-150, 0),),
    'foot.L': ((-60, 60), (-35, 35), (-40, 40)), 'foot.R': ((-60, 60), (-35, 35), (-40, 40)),
    'clavicle.L': ((-10, 25), (-20, 20)), 'clavicle.R': ((-10, 25), (-20, 20)),
    'upper_arm.L': ((-180, 180),) * 3, 'upper_arm.R': ((-180, 180),) * 3,
    'forearm.L': ((0, 140),), 'forearm.R': ((0, 140),),
    'hand.L': ((-60, 60), (-40, 40)), 'hand.R': ((-60, 60), (-40, 40)),
}


def unpack(v):
    rot, loc, i = {}, {}, 0
    for b, axes in VARS:
        t = [0.0, 0.0, 0.0]
        for c in axes:
            t[AX[c]] = float(v[i]); i += 1
        (loc if b.endswith('@') else rot)[b.rstrip('@')] = tuple(t)
    return rot, loc


def pack(rot, loc):
    v = []
    for b, axes in VARS:
        src = loc.get(b[:-1], (0, 0, 0)) if b.endswith('@') else rot.get(b, (0, 0, 0))
        v += [src[AX[c]] for c in axes]
    return np.array(v, float)


def bounds():
    lo, hi = [], []
    for b, axes in VARS:
        for i, _ in enumerate(axes):
            l, h = LIM[b][i]
            lo.append(l); hi.append(h)
    return np.array(lo, float), np.array(hi, float)


def xscale():
    return np.array([0.3 if b.endswith('@') else 10.0 for b, axes in VARS for _ in axes])


def canonical(rot):
    """Each bone's XYZ Euler in its principal branch (|y| <= 90)."""
    out = {}
    for b, e in rot.items():
        out[b] = tuple(float(x) for x in Rot.from_euler('xyz', e, degrees=True).as_euler('xyz', degrees=True))
    return out


def axis(P, b, v):
    M = P[b] @ np.linalg.inv(REST[b])
    return M[:3, :3] @ np.asarray(v, float)


def hunit(v):
    v = np.array(v, float); v[2] = 0.0
    return v / (np.linalg.norm(v) + 1e-9)


def unit(v):
    v = np.asarray(v, float)
    return v / (np.linalg.norm(v) + 1e-9)


def head_c(j):
    return j['neck0'] + 0.55 * (j['head_top'] - j['neck0'])


def grip(j, s):
    """Where the curled fingers close: most of the way down the hand."""
    return j[f'wrist.{s}'] + 0.65 * (j[f'hand_end.{s}'] - j[f'wrist.{s}'])


def com(j):
    """Centre of mass, his proportions: the big head a fifth of him."""
    parts = [(head_c(j), 0.22), (0.5 * (j['pelvis'] + j['neck0']), 0.40)]
    for s in 'LR':
        parts += [(0.5 * (j[f'shoulder.{s}'] + j[f'elbow.{s}']), 0.025),
                  (0.5 * (j[f'elbow.{s}'] + j[f'hand_end.{s}']), 0.02),
                  (0.5 * (j[f'hip.{s}'] + j[f'knee.{s}']), 0.10),
                  (0.5 * (j[f'knee.{s}'] + j[f'ankle.{s}']), 0.05)]
    m = sum(w for _, w in parts)
    return sum(p * w for p, w in parts) / m


def feet_world(P):
    return {s: (deform(P, f'foot.{s}', HEEL[s])[0], deform(P, f'foot.{s}', TIP[s])[0]) for s in 'LR'}


def segd(p0, p1, q0, q1, n=9):
    best = 9.0
    u = q1 - q0
    for t in np.linspace(0, 1, n):
        x = p0 + (p1 - p0) * t
        s = np.clip((x - q0) @ u / (u @ u), 0, 1)
        best = min(best, np.linalg.norm(x - (q0 + u * s)))
    return best


REGW = {'root': 0.0, 'hips': 0.03, 'spine': 0.04, 'chest': 0.04, 'neck': 0.05, 'head': 0.04,
        'thigh.L': 0.01, 'thigh.R': 0.01, 'shin.L': 0.005, 'shin.R': 0.005, 'foot.L': 0.02, 'foot.R': 0.02,
        'clavicle.L': 0.03, 'clavicle.R': 0.03, 'upper_arm.L': 0.004, 'upper_arm.R': 0.004,
        'forearm.L': 0.003, 'forearm.R': 0.003, 'hand.L': 0.03, 'hand.R': 0.03}


def with_toes(rot, loc, P, k):
    """The pose with each 'ball' foot's toe bent flat on the floor (as it will
    be drawn), so the toe's sole is where it will really be."""
    tb = {s: toe_bend(P, s) for s in 'LR' if k.get('feet', {}).get(s, ('',))[0] == 'ball'}
    if not tb:
        return P
    rot = dict(rot)
    rot.update({f'toe.{s}': (b, 0.0, 0.0) for s, b in tb.items()})
    return pose(rot, loc)


def residuals(v, k, ctx):
    rot, loc = unpack(v)
    P = with_toes(rot, loc, pose(rot, loc), k)
    j = joints_posed(P)
    fw = feet_world(P)
    r = []
    # --- feet
    for s in 'LR':
        hp, tp = fw[s]
        spec = k['feet'][s]
        kind = spec[0]
        side = axis(P, f'foot.{s}', (1.0, 0, 0))
        fd = tp - hp
        fdh = hunit(fd)
        if kind == 'pin':                         # ('pin', heel world, tip world[, weight])
            wp = spec[3] if len(spec) > 3 else 20.0
            r += list(wp * (hp - spec[1])) + list(wp * (tp - spec[2]))
        elif kind == 'plant':                     # ('plant', ankle rf, th)
            a, th = np.array(spec[1], float), spec[2]
            r += list(10 * (hp - W(a - HEEL_BACK * u2(th), 0.008)))
            r += [10 * (tp[2] - (ZS + 0.005)), 4 * side[2]]
            r += list(5 * (fdh - U(th))[:2])
        elif kind == 'heel':                      # ('heel', ankle rf, th, toe-up degrees)
            a, th, pitch = np.array(spec[1], float), spec[2], spec[3]
            r += list(10 * (hp - W(a - HEEL_BACK * u2(th), 0.008)))
            r += [6 * (fd[2] - FOOT_LEN * math.sin(math.radians(pitch))), 3 * side[2]]
            r += list(5 * (fdh - U(th))[:2])
        elif kind == 'ball':                      # ('ball', flat foot's toe-tip rf, th, heel height)
            t2, th, hh = np.array(spec[1], float), spec[2], spec[3]
            bp = deform(P, f'foot.{s}', BALL[s])[0]
            r += list(10 * (bp - W(t2 - BALL_BACK * u2(th), 0.008)))
            r += [6 * (hp[2] - (ZS + 0.008 + hh)), 3 * side[2]]
            r += list(4 * (hunit(bp - hp) - U(th))[:2])
        elif kind == 'air':                       # ('air', ankle rf, th, ankle height, toe-up degrees)
            a, th, h, pitch = np.array(spec[1], float), spec[2], spec[3], spec[4]
            r += list(6 * (j[f'ankle.{s}'] - W(a, h)))
            r += [3 * (fd[2] - FOOT_LEN * math.sin(math.radians(pitch)))]
            r += list(2 * (fdh - U(th))[:2])
    # --- pelvis and torso
    pv = k.get('pelvis', {})
    if 'rf' in pv:
        r += list(pv.get('w', 3.0) * (RF(j['pelvis']) - np.array(pv['rf'])))
    if 'h' in pv:
        r += [pv.get('wh', 3.0) * (j['pelvis'][2] - (ZS + pv['h']))]
    if 'th' in pv:
        r += list(3.0 * (hunit(axis(P, 'hips', (0, -1.0, 0))) - U(pv['th']))[:2])
    if 'chest' in k:
        r += list(3.0 * (hunit(axis(P, 'chest', (0, -1.0, 0))) - U(k['chest']))[:2])
    if 'torso' in k:                              # (forward bend, facing th, side bend to his right)
        fb, th, sd = k['torso']
        rr = r2(th)
        D = unit(UP + math.tan(math.radians(fb)) * U(th) + math.tan(math.radians(sd)) * (rr[0] * R + rr[1] * F))
        r += list(k.get('wtorso', 4.0) * (unit(j['neck0'] - j['pelvis']) - D))
    if 'lean' in k:                               # lean keys: torso slant toward the card (deg), as the lean solver
        ax_ = j['neck0'] - j['pelvis']
        r += [3 * (SL.deg_toward(ax_, R) - k['lean']) / 10]
    # --- head: looks at a point (the eyes do the rest)
    if 'look' in k:
        lk = k['look']
        tgt = CAM if isinstance(lk, str) and lk == 'cam' else (grip(j, 'R') if isinstance(lk, str) else np.asarray(lk, float))
        hd = unit(axis(P, 'head', (0, -1.0, 0)))
        want = unit(tgt - head_c(j))
        # the head takes the whole turn but only part of the tilt down or up:
        # the eyes carry the rest (people look down at the floor mostly with their eyes)
        pitch = math.asin(max(-1.0, min(1.0, want[2]))) * k.get('pitchk', 0.55)
        pitch -= math.radians(k.get('nod', 0.0))        # chin tucked (the effort of the throw)
        want = math.cos(pitch) * hunit(want) + math.sin(pitch) * UP
        r += list(k.get('wlook', 3.0) * (hd - want))
        hu = axis(P, 'head', (0, 0, 1.0))
        hr = unit(np.cross(hd, UP))
        r += [1.0 * (hu @ hr - math.sin(math.radians(k.get('roll', 0.0))))]
    # --- hands
    for s, spec in k.get('hands', {}).items():
        kind = spec[0]
        if kind == 'grip':
            r += list((spec[2] if len(spec) > 2 else 8.0) * (grip(j, s) - np.asarray(spec[1], float)))
        elif kind == 'wrist':
            r += list((spec[2] if len(spec) > 2 else 6.0) * (j[f'wrist.{s}'] - np.asarray(spec[1], float)))
        elif kind == 'rel':                       # (forward, out, down) from the shoulder, chest's frame
            fwd, out, down = spec[1]
            cf = hunit(axis(P, 'chest', (0, -1.0, 0)))
            cr = np.array([cf[1], -cf[0], 0.0])
            sg = 1.0 if s == 'R' else -1.0
            tgt = j[f'shoulder.{s}'] + fwd * cf + sg * out * cr - down * UP
            r += list((spec[2] if len(spec) > 2 else 2.0) * (j[f'wrist.{s}'] - tgt))
        elif kind == 'onknee':                    # the palm rests on top of a knee (the squat): on the thigh's upper side
            kn = j[f'knee.{spec[1]}']
            t = unit(j[f'hip.{spec[1]}'] - kn)
            n = unit(UP - (UP @ t) * t)
            tgt = kn + 0.10 * t + 0.36 * n
            r += list(4.0 * (j[f'wrist.{s}'] + 0.5 * (j[f'hand_end.{s}'] - j[f'wrist.{s}']) - tgt))
        elif kind == 'card':                      # elbow and wrist where they rest on the card
            r += list(15 * (j['elbow.L'] - ctx['arm0'][0])) + list(15 * (j['wrist.L'] - ctx['arm0'][1]))
        elif kind == 'palm':                      # only the wrist stays on the card (peeling off)
            r += list(15 * (j['wrist.L'] - ctx['arm0'][1]))
    for s, tgt in k.get('elbow', {}).items():
        r += list(1.5 * (j[f'elbow.{s}'] - np.asarray(tgt, float)))
    for s, bend in k.get('bend', {}).items():   # elbow bend (degrees)
        r += [1.0 * (rot[f'forearm.{s}'][0] - bend) / 10]
    if 'knees_out' in k:                          # a deep squat opens the knees past the hips (the belly between the thighs)
        gap = np.linalg.norm((j['knee.L'] - j['knee.R'])[:2]) - np.linalg.norm((j['hip.L'] - j['hip.R'])[:2])
        r += [4.0 * max(0.0, k['knees_out'] - gap)]
    # --- weight: centre of mass over a point between the feet (0 = right foot, 1 = left)
    if 'w' in k:
        mid = {s: RF(0.5 * (fw[s][0] + fw[s][1])) for s in 'LR'}
        sup = k['w'] * mid['L'] + (1 - k['w']) * mid['R']
        r += list(k.get('wcom', 3.0) * (RF(com(j)) - sup))
    r += collisions(j, k.get('hands', {}))
    r += body_clear(P, card=any(sp[0] in ('card', 'palm') for t, sp in k.get('hands', {}).items() if t == 'L'))
    # --- regularisation
    return _reg(r, v, rot, k, ctx)


# ------------------------------------------------- body against body
# Sample points on each limb (rest space, on its bone) with the limb's
# radius there, tested against the other parts' own surfaces (body.py's
# signed distance fields, taken back into their rest pose through their
# nearest bone): the real shapes, not stick figures.
import body as _BD
import sdf as _S
from rigfk import J as _JJ, REST as _REST, BONES as _BONES

_BH = {n: (np.array(h, float), np.array(t, float)) for n, h, t, p in _BONES}


def _mxv(p, s):
    return np.array([p[0] * (1.0 if s == 'L' else -1.0), p[1], p[2]], float)


def _samples():
    out = []                                         # (bone, rest point, radius, kind)
    for s in 'LR':
        sh, el, wr, he = (_mxv(_JJ[k], s) for k in ('shoulder', 'elbow', 'wrist', 'hand_end'))
        hp, kn, an = (_mxv(_JJ[k], s) for k in ('hip', 'knee', 'ankle'))
        # the chunky knit sleeve's own thickness (measured off the mesh: about
        # 0.24 round the upper arm and elbow, 0.26 at the forearm's bell, 0.17
        # at the cuff) and the hand's (a loose fist about 0.13 round, sitting a
        # little in from its bone, the fingertips past the bone's end)
        # each as a ring of small spheres round the sleeve, not one fat one:
        # the sleeve's inner side touches the torso at rest by design, and
        # that allowance must not carry over to its front or back (the arm
        # across the chest)
        for a_, b_, bone, rows in ((sh, el, 'upper_arm', ((0.45, 0.225), (0.7, 0.235), (0.95, 0.24))),
                                   (el, wr, 'forearm', ((0.2, 0.245), (0.45, 0.245), (0.7, 0.19), (0.95, 0.165)))):
            ax = (b_ - a_) / np.linalg.norm(b_ - a_)
            e1 = np.cross(ax, (0.0, 1.0, 0.0))
            e1 /= np.linalg.norm(e1)
            e2 = np.cross(ax, e1)
            for t, r in rows:
                c = a_ + t * (b_ - a_)
                for ang in np.radians(np.arange(0, 360, 60)):
                    out.append((f'{bone}.{s}', c + (r - 0.07) * (np.cos(ang) * e1 + np.sin(ang) * e2), 0.07, 'arm'))
        for t, dx, r in ((0.2, -0.02, 0.13), (0.55, -0.05, 0.16), (0.9, -0.05, 0.16), (1.2, -0.08, 0.12), (1.42, -0.13, 0.08)):
            out.append((f'hand.{s}', wr + t * (he - wr) + _mxv((dx, 0.0, 0.0), s), r, 'hand'))
        for t in (0.45, 0.7, 0.95):
            out.append((f'thigh.{s}', hp + t * (kn - hp), 0.20, 'thigh'))
        for t in (0.3, 0.65, 0.95):
            out.append((f'shin.{s}', kn + t * (an - kn), 0.19, 'shin'))
        # the shoe's outline: heel back and sides, the ball's sides, the toe, the toe box's top
        import rig as _RG
        for y, dx, z, bone in ((0.19, 0.0, 0.03, 'foot'), (0.17, 0.0, 0.12, 'foot'), (0.15, 0.13, 0.04, 'foot'),
                               (0.15, -0.13, 0.04, 'foot'), (0.05, 0.20, 0.08, 'foot'), (0.05, -0.20, 0.08, 'foot'),
                               (-0.15, 0.24, 0.08, 'foot'), (-0.15, -0.24, 0.08, 'foot'), (-0.15, 0.0, 0.22, 'foot'),
                               (-0.27, 0.0, 0.19, 'foot'), (-0.37, 0.23, 0.05, 'toe'), (-0.37, -0.23, 0.05, 'toe'),
                               (-0.47, 0.18, 0.06, 'toe'), (-0.47, -0.18, 0.06, 'toe'), (-0.58, 0.0, 0.07, 'toe'),
                               (-0.45, 0.0, 0.16, 'toe'), (-0.55, 0.0, 0.12, 'toe')):
            q = np.array(_RG.shoe_point(y, _BD.Z_SOLE + z), float)
            q[0] += dx
            out.append((f'{bone}.{s}', _mxv(q, s), 0.0, 'shoe'))
        for q, ys in _SHOE_RINGS:
            out.append(((f'toe.{s}' if ys < _RG.BALL_Y else f'foot.{s}'), _mxv(q, s), 0.0, 'shoe'))
        for q, ys in _SOLE_RIM:
            out.append(((f'toe.{s}' if ys < _RG.BALL_Y else f'foot.{s}'), _mxv(q, s), 0.0, 'sole'))
    return out


def _rim(zs, n, inset):
    import rig as _RG
    out = []
    p0 = np.array(_RG.shoe_point(0.2, 0.0), float)
    ax = np.array(_RG.shoe_point(-0.6, 0.0), float) - p0
    ax[2] = 0.0
    ax /= np.linalg.norm(ax)
    for z in zs:
        c = np.array(_RG.shoe_point(-0.2, _BD.Z_SOLE + z), float)
        for a in np.radians(np.arange(0, 360, 360 / n)):
            d = np.array([np.cos(a), np.sin(a), 0.0])
            rr = 0.0
            for rr in np.arange(0.02, 0.8, 0.004):
                if _BD.shoes((c + rr * d)[None].astype(np.float32))[0] > 0:
                    break
            if rr < 0.03:
                continue
            q = c + (rr - inset) * d
            out.append((q, 0.2 - (q - p0) @ ax))
    return out


def _sole_rim():
    """Points round the left shoe's sole, found from the shoe's own field: at
    the sole and up its rounded edge (the lowest part when the foot rolls or
    the heel strikes), each a hair inside the surface. (point, shoe-frame y)"""
    import rig as _RG
    out = []
    p0 = np.array(_RG.shoe_point(0.2, 0.0), float)
    ax = np.array(_RG.shoe_point(-0.6, 0.0), float) - p0
    ax[2] = 0.0
    ax /= np.linalg.norm(ax)
    for z in (0.006, 0.035):
        c = np.array(_RG.shoe_point(-0.2, _BD.Z_SOLE + z), float)
        for a in np.radians(np.arange(0, 360, 360 / 16)):
            d = np.array([np.cos(a), np.sin(a), 0.0])
            for rr in np.arange(0.05, 0.8, 0.004):
                if _BD.shoes((c + rr * d)[None].astype(np.float32))[0] > 0:
                    break
            q = c + (rr - 0.008) * d
            out.append((q, 0.2 - (q - p0) @ ax))
    return out


_SOLE_RIM = _sole_rim()
_SHOE_RINGS = _rim((0.08, 0.14, 0.20), 12, 0.012)
SAMPLES = _samples()



SB = np.array([b for b, q, r, k in SAMPLES])
SQ = np.array([q for b, q, r, k in SAMPLES])
SR = np.array([r for b, q, r, k in SAMPLES])
SK = np.array([k for b, q, r, k in SAMPLES])
SS = np.array([b[-1] for b in SB])


def _mats(P, bones):
    return {b: P[b] @ np.linalg.inv(_REST[b]) for b in bones}


def _posed(P, bone, q):
    M = P[bone] @ np.linalg.inv(_REST[bone])
    return M[:3, :3] @ q + M[:3, 3]


def posed_samples(P):
    X = np.empty_like(SQ)
    for b in np.unique(SB):
        m = SB == b
        M = P[b] @ np.linalg.inv(_REST[b])
        X[m] = SQ[m] @ M[:3, :3].T + M[:3, 3]
    return X


def rest_of(P, X, bones):
    """Posed points back into rest space, each through the nearest of the bones."""
    best = np.full(len(X), np.inf)
    out = X.copy()
    for b in bones:
        M = P[b] @ np.linalg.inv(_REST[b])
        h, t = M[:3, :3] @ _BH[b][0] + M[:3, 3], M[:3, :3] @ _BH[b][1] + M[:3, 3]
        u = t - h
        sg = np.clip((X - h) @ u / (u @ u), 0.0, 1.0)
        d = np.linalg.norm(X - (h + sg[:, None] * u), axis=1)
        m = d < best
        Mi = np.linalg.inv(M)
        out[m] = X[m] @ Mi[:3, :3].T + Mi[:3, 3]
        best = np.minimum(best, d)
    return out


def torso_sdf(Q):
    return _BD.sweater_torso(np.atleast_2d(Q).astype(np.float32)).astype(float)


def leg_sdf(Q, s):
    m = np.atleast_2d(Q).astype(float).copy()
    if s == 'R':
        m[:, 0] = -m[:, 0]
    d = _S.round_cone(m.astype(np.float32), (_BD.LEG_X, -0.04, _BD.Z_CROTCH + 0.06),
                      (_BD.LEG_X + 0.005, -0.05, _BD.Z_ANKLE + 0.05), _BD.LEG_R[0], _BD.LEG_R[1]).astype(float)
    return np.maximum(d, (_BD.Z_ANKLE - 0.01) - m[:, 2])


def seat_sdf(Q):
    """The trousers' seat and hips (rig.weights_trousers' hips field)."""
    return _BD._supercyl(np.atleast_2d(Q).astype(np.float32), (0.0, -0.04), _BD.HIPS[0], _BD.HIPS[1],
                         _BD.Z_CROTCH + 0.06, _BD.Z_HEM + 0.30, n=2.2, r=0.12).astype(float)


def shoe_sdf(Q, s):
    m = np.atleast_2d(Q).astype(float).copy()
    if s == 'R':
        m[:, 0] = -m[:, 0]
    d = _BD.shoes(m.astype(np.float32)).astype(float)
    return np.where(m[:, 0] < 0.05, 1.0, d)


def head_sdf(Q):
    import figure as _FG
    q = np.atleast_2d(Q).astype(np.float32)
    return _FG._masses(q, _S.mirror_x(q)).astype(float)


TORSO_B = ('hips', 'spine', 'chest')


def clearances(P, card=False):
    """(name, sample index, clearance) for every test: negative = inside by
    that much. A pressed fabric may give a little (thighs on the belly in a
    squat, legs against each other)."""
    X = posed_samples(P)
    out = []
    armi = np.nonzero(np.isin(SK, ('arm', 'hand')) & ~((SS == 'L') & card))[0]
    if len(armi):
        d = torso_sdf(rest_of(P, X[armi], TORSO_B)) - SR[armi]
        out += [('arm>torso', i, v) for i, v in zip(armi, d)]
        for leg in 'LR':
            d = leg_sdf(rest_of(P, X[armi], (f'thigh.{leg}', f'shin.{leg}')), leg) - SR[armi]
            out += [(f'arm>leg{leg}', i, v) for i, v in zip(armi, d)]
    hd = np.nonzero(SK == 'hand')[0]
    d = head_sdf(rest_of(P, X[hd], ('head',))) - SR[hd]
    out += [('hand>head', i, v) for i, v in zip(hd, d)]
    th = np.nonzero(SK == 'thigh')[0]
    d = torso_sdf(rest_of(P, X[th], TORSO_B)) - (SR[th] - 0.05)
    out += [('thigh>torso', i, v) for i, v in zip(th, d)]
    for s in 'LR':
        o = 'R' if s == 'L' else 'L'
        lg = np.nonzero(np.isin(SK, ('thigh', 'shin')) & (SS == s))[0]
        d = leg_sdf(rest_of(P, X[lg], (f'thigh.{o}', f'shin.{o}')), o) - (SR[lg] - 0.03)
        out += [('leg>leg', i, v) for i, v in zip(lg, d)]
        sh = np.nonzero((SK == 'shoe') & (SS == s))[0]
        d = shoe_sdf(rest_of(P, X[sh], (f'foot.{o}', f'toe.{o}')), o) - 0.01
        out += [('shoe>shoe', i, v) for i, v in zip(sh, d)]
        d = leg_sdf(rest_of(P, X[sh], (f'thigh.{o}', f'shin.{o}')), o) - 0.01
        out += [('shoe>leg', i, v) for i, v in zip(sh, d)]
        d = leg_sdf(rest_of(P, X[sh], (f'thigh.{s}',)), s) - 0.01
        out += [('shoe>thigh', i, v) for i, v in zip(sh, d)]
        d = seat_sdf(rest_of(P, X[sh], ('hips',))) - 0.01
        out += [('shoe>seat', i, v) for i, v in zip(sh, d)]
    so = np.nonzero(SK == 'sole')[0]
    out += [('floor', i, v) for i, v in zip(so, X[so, 2] - (ZS - 0.002))]
    return out


from rigfk import pose as _pose
# what the modelled rest pose already does (the sleeve touching the side
# under the arm): a test counts only what goes deeper than that
_REST_C = {(n, i): c for n, i, c in clearances(_pose({}), False)}
CLEAR_TOL = 0.01


def violations(P, card=False):
    return [(n, i, max(0.0, (min(0.0, _REST_C.get((n, i), 0.0)) - CLEAR_TOL) - c)) for n, i, c in clearances(P, card)]


def body_clear(P, card=False, w=8.0):
    """Hinge residuals: each sample at least its radius outside the parts it
    must not enter (the floor counts double)."""
    return [(2 * w if n == 'floor' else w) * v for n, i, v in violations(P, card)]



def collisions(j, hands=None):
    """Hinge residuals keeping limbs apart (zero when clear)."""
    hands = hands or {}
    r = []
    legs = [(('hip.R', 'knee.R'), ('hip.L', 'knee.L'), 0.40), (('knee.R', 'ankle.R'), ('knee.L', 'ankle.L'), 0.36),
            (('knee.R', 'ankle.R'), ('hip.L', 'knee.L'), 0.36), (('hip.R', 'knee.R'), ('knee.L', 'ankle.L'), 0.36)]
    for (a0, a1), (b0, b1), nd in legs:
        r += [10 * max(0.0, nd - segd(j[a0], j[a1], j[b0], j[b1]))]
    for s in 'LR':
        if s == 'L' and any(sp[0] in ('card', 'palm') for t, sp in hands.items() if t == 'L'):
            continue
        d1 = segd(j[f'elbow.{s}'], j[f'hand_end.{s}'], j['pelvis'], j['neck0'])
        r += [8 * max(0.0, 0.55 - d1)]
        for leg in 'LR':                          # hands clear of the thighs (the squat)
            d2 = segd(j[f'wrist.{s}'], j[f'hand_end.{s}'], j[f'hip.{leg}'], j[f'knee.{leg}'])
            r += [6 * max(0.0, 0.30 - d2)]
    return r


TWIST_B = ('upper_arm.L', 'upper_arm.R', 'thigh.L', 'thigh.R')


def twist(e):
    """A bone's twist about its own length (degrees), from its XYZ Euler:
    the swing-twist split. With the twist channel held at 0 the X and Z
    channels can still reach the same direction by a second, flipped route
    (x, z) -> (180 - x, z + 180), which turns the limb half round its length:
    the elbow or knee then bends the wrong way."""
    from scipy.spatial.transform import Rotation as _R
    x, y, z, w = _R.from_euler('xyz', e, degrees=True).as_quat()
    if w < 0:
        y, w = -y, -w
    return float(np.degrees(2.0 * np.arctan2(y, w)))


def untwist(v, keep=35.0):
    """A packed pose with each limb's twist (TWIST_B) wound back to at most
    `keep` degrees, its direction unchanged: a starting point that can't
    carry a limb turned half round (the flipped Euler route) into a solve."""
    from scipy.spatial.transform import Rotation as _R
    rot, loc = unpack(v)
    rot = dict(rot)
    for b in TWIST_B:
        tw = twist(rot[b])
        if abs(tw) > keep:
            r = _R.from_euler('xyz', rot[b], degrees=True) * _R.from_euler('y', -(tw - np.sign(tw) * keep), degrees=True)
            e = r.as_euler('xyz', degrees=True)
            if not dict(VARS).get(b, 'xyz').count('y'):
                continue                      # no twist channel: can't be wound back this way
            rot[b] = tuple(float(x) for x in e)
    return pack(rot, loc)


def twist_res(rot, limit=80.0, w=3.0, soft=35.0, ws=0.3):
    """A hard wall at `limit` and a gentle pull back past `soft`: a limb
    hangs and swings without a turn on it unless the act needs one (the
    throw's cocked arm)."""
    out = []
    for b in TWIST_B:
        if b in rot:
            t = abs(twist(rot[b]))
            out += [w * max(0.0, t - limit) / 57.3, ws * max(0.0, t - soft) / 57.3]
    return out


def _reg(r, v, rot, k, ctx):
    r = list(r) + twist_res(rot)
    reg = []
    for b, tt in rot.items():
        w = REGW.get(b, 0.02)
        reg += [w * x / 10.0 for x in tt]
    reg += [0.3 * rot['root'][0] / 10, 0.3 * rot['root'][1] / 10] if k.get('walk', True) else []
    reg += [0.15 * rot['spine'][1] / 10, 0.15 * rot['chest'][1] / 10]
    reg += [0.6 * max(0.0, abs(rot[b][2]) - 12.0) / 10 for b in ('spine', 'chest', 'hips')]
    reg += [0.6 * max(0.0, abs(rot[b][2]) - 10.0) / 10 for b in ('neck', 'head')]   # no cocked head
    reg += [0.1 * rot['foot.L'][1] / 10, 0.1 * rot['foot.R'][1] / 10]
    sc = xscale()
    reg += list(k.get('wprev', 0.03) * (v - ctx['prev']) / sc)
    if k.get('wbase'):
        reg += list(k['wbase'] * (v - ctx['base']) / sc)
    return np.array(r + reg)


def ball_world(P, s):
    return deform(P, f'foot.{s}', BALL[s])[0]


def toe_bend(P, s):
    """How far the toe must bend up (degrees, toe.x) to lie flat on the floor
    while the heel is raised over the ball."""
    hb = ball_world(P, s) - deform(P, f'foot.{s}', HEEL[s])[0]
    pitch = math.degrees(math.atan2(-hb[2], np.linalg.norm(hb[:2])))
    return max(0.0, REST_PITCH - pitch)


def project(p, w=640, h=960, lens=CAM_LENS, shift=(0.0, 0.0)):
    """Pixel position of world points in the page camera (sensor 36 mm on the long side)."""
    p = np.atleast_2d(np.asarray(p, float))
    fw = unit(CAM_T - CAM)
    cr = unit(np.cross(fw, UP))
    cu = np.cross(cr, fw)
    d = p - CAM
    z = d @ fw
    fpx = lens / 36.0 * max(w, h)
    u = w / 2 + fpx * (d @ cr) / z + shift[0] * max(w, h)
    v = h / 2 - fpx * (d @ cu) / z - shift[1] * max(w, h)
    return np.stack([u, v], 1)
