"""Contact lean v2, from research_notes/Natural lean and crossed legs:
one straight line of action (left foot -> left hip -> left shoulder -> elbow on
the card), the pelvis turned toward the card so the hips are narrow on screen,
the right leg crossing in front almost parallel, the card-side shoulder lifted.

usage: python solve_lean2.py out.json [key=value ...]
"""
import sys, os, json, math
import numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation as Rot
from rigfk import pose, joints_posed, deform, REST, J, BD

AZ = -20.0
a = math.radians(AZ)
R = np.array([math.cos(a), math.sin(a), 0.0])      # screen right (toward the card)
F = np.array([-R[1], R[0], 0.0])                   # depth, away from the camera
ZS = BD.Z_SOLE
CARD = 1.85                                        # forearm centre plane (card face 2.04)

P0 = dict(
    torso=18.0,       # pelvis -> neck base, degrees toward the card
    leg_L=20.0,       # standing leg (ankle.L -> hip.L) slant, parallel to the line
    hips_sep=0.45,    # hip.L - hip.R on screen (narrow: pelvis turned to the card)
    hip_dz=-0.08,     # world hip line: card-side hip a little lower
    sh_dz=-0.08,      # world shoulder line: card side only a little lower (lifted)
    shrug=14.0,       # clavicle.L elevation
    elbow_up=0.06,    # elbow above the shoulder
    chest_az=8.0,     # chest faces this azimuth (camera is -20, card side +)
    head_az=-12.0,    # head faces this azimuth
    head_tilt=8.0,    # world head roll toward the card
    cross_dx=0.0,     # right toe past the left toe, toward the card (screen)
    cross_dz=0.42,    # right foot in front of the left (depth)
    heel_up=0.09,     # right heel off the floor
    knee_R=10.0,      # crossing knee bend
    knee_L=4.0,       # standing knee bend
    elbow_R=16.0,     # free arm elbow bend
)

VARS = [('root', 'xyz'), ('root@', 'xyz'), ('hips', 'xyz'), ('spine', 'xyz'), ('chest', 'xyz'),
        ('thigh.L', 'xyz'), ('shin.L', 'x'), ('foot.L', 'xyz'),
        ('thigh.R', 'xyz'), ('shin.R', 'x'), ('foot.R', 'xyz'),
        ('clavicle.L', 'xz'), ('upper_arm.L', 'xyz'), ('forearm.L', 'x'),
        ('clavicle.R', 'xz'), ('upper_arm.R', 'xz'), ('forearm.R', 'x'),
        ('neck', 'xyz'), ('head', 'xyz')]
AX = {'x': 0, 'y': 1, 'z': 2}
NV = sum(len(s) for _, s in VARS)


def unpack(v):
    rot, loc, i = {}, {}, 0
    for b, axes in VARS:
        t = [0.0, 0.0, 0.0]
        for c in axes:
            t[AX[c]] = v[i]; i += 1
        (loc if b.endswith('@') else rot)[b.rstrip('@')] = tuple(t)
    return rot, loc


def pack(rot, loc):
    v = []
    for b, axes in VARS:
        src = loc.get(b[:-1], (0, 0, 0)) if b.endswith('@') else rot.get(b, (0, 0, 0))
        v += [src[AX[c]] for c in axes]
    return np.array(v, float)


TOE_TIP_L = np.array(J['toe']) + np.array([0.0, -0.05, -0.055])
TOE_TIP_R = TOE_TIP_L * np.array([-1, 1, 1])
HEEL_L = np.array(J['ankle']) + np.array([0.0, 0.10, -0.29])
HEEL_R = HEEL_L * np.array([-1, 1, 1])


def axis(P, b, v):
    M = P[b] @ np.linalg.inv(REST[b])
    return M[:3, :3] @ np.asarray(v, float)


def az_dir(deg):
    """Horizontal facing direction for an azimuth (0 = -Y, + toward +X)."""
    t = math.radians(deg)
    return np.array([math.sin(t), -math.cos(t), 0.0])


def segd(p0, p1, q0, q1, n=11):
    best = 9.0
    u = q1 - q0
    for t in np.linspace(0, 1, n):
        x = p0 + (p1 - p0) * t
        s = np.clip((x - q0) @ u / (u @ u), 0, 1)
        best = min(best, np.linalg.norm(x - (q0 + u * s)))
    return best


def deg_toward(v, u):
    return math.degrees(math.atan2(v @ u, v[2]))


# Extra residual terms on the posed rig, added by act_rig (body against body:
# the real shapes may not pass through each other).
EXTRA = []


def residuals(v, p):
    rot, loc = unpack(v)
    P = pose(rot, loc)
    j = joints_posed(P)
    r = []
    # A. Standing left foot flat, a little back, toes at the camera and out.
    hl, tl = deform(P, 'foot.L', HEEL_L)[0], deform(P, 'foot.L', TOE_TIP_L)[0]
    r += [10 * (hl[2] - ZS), 10 * (tl[2] - ZS), 10 * axis(P, 'foot.L', (1, 0, 0))[2]]
    r += [4 * (j['ankle.L'] @ F - 0.12)]
    fl = j['toe.L'] - j['ankle.L']; fl[2] = 0; fl /= np.linalg.norm(fl)
    r += [3 * (fl @ R - 0.2)]
    # B. Line of action: left ankle -> neck base, toward the card; pelvis on it.
    ax_ = j['neck0'] - j['ankle.L']
    r += [3 * (deg_toward(j['neck0'] - j['pelvis'], R) - p['torso']) / 10, 1 * (ax_ @ F - 0.0)]
    r += [3 * (deg_toward(j['hip.L'] - j['ankle.L'], R) - p['leg_L']) / 10]
    # C. Pelvis turned to the card: hips narrow on screen, left hip back.
    hv = j['hip.L'] - j['hip.R']
    r += [4 * (hv @ R - p['hips_sep']), 1 * (hv[2] - p['hip_dz'])]
    # D. Chest: shoulder line level in the world, facing chest_az.
    sv = j['shoulder.L'] - j['shoulder.R']
    r += [4 * (sv[2] - p['sh_dz'])]
    cf = axis(P, 'chest', (0, -1.0, 0)); cf[2] = 0; cf /= np.linalg.norm(cf)
    r += [3 * (cf @ az_dir(p['chest_az'] + 90) - 0.0)]
    # E. Left arm: forearm in the card plane, upright, elbow a bit above the shoulder.
    e, w = j['elbow.L'], j['wrist.L']
    r += [8 * (e @ R - CARD), 8 * (w @ R - CARD)]
    fa = (w - e) / np.linalg.norm(w - e)
    r += [5 * (fa[2] - math.cos(math.radians(6))), 3 * (fa @ F)]
    r += [4 * (e[2] - (j['shoulder.L'][2] + p['elbow_up'])), 2 * (e @ F - 0.12)]
    r += [2 * (rot['clavicle.L'][0] - p['shrug']) / 10]
    # F. Head: faces head_az, chin a little down, rolled toward the card.
    hd = axis(P, 'head', (0, -1.0, 0)); hd /= np.linalg.norm(hd)
    want = az_dir(p['head_az']) * math.cos(math.radians(4)); want[2] = -math.sin(math.radians(4))
    r += [3 * x for x in (hd - want)]
    hu = axis(P, 'head', (0, 0, 1.0))
    r += [3 * (hu @ R - math.sin(math.radians(p['head_tilt'])))]
    # G. Free right arm hangs, elbow soft, clear of the body.
    wr, hp = j['wrist.R'], j['hip.R']
    r += [2 * ((wr - hp) @ R + 0.30), 1 * ((wr - hp) @ F + 0.06)]
    r += [2 * ((j['elbow.R'] - j['shoulder.R']) @ R + 0.12)]
    r += [2 * (rot['forearm.R'][0] - p['elbow_R']) / 10]
    # H. Crossing right leg: in front, toe down just past the left toe, heel up a little.
    tr, hr = deform(P, 'foot.R', TOE_TIP_R)[0], deform(P, 'foot.R', HEEL_R)[0]
    up = p.get('toe_up', 0.0)
    r += [10 * (tr[2] - (ZS + up)), 6 * (hr[2] - (ZS + p['heel_up'] + up))]
    r += [5 * (tr @ R - (tl @ R + p['cross_dx'])), 5 * ((tr - tl) @ F + p['cross_dz'])]
    fr = j['toe.R'] - j['ankle.R']; fr[2] = 0; fr /= np.linalg.norm(fr)
    r += [2 * (fr @ R - 0.05), 3 * axis(P, 'foot.R', (1, 0, 0))[2]]
    r += [2 * (-rot['shin.R'][0] - p['knee_R']) / 10, 2 * (-rot['shin.L'][0] - p['knee_L']) / 10]
    # I. Legs never pass through each other.
    need = 0.40
    pairs = [(('hip.R', 'knee.R'), ('hip.L', 'knee.L'), 0.42), (('knee.R', 'ankle.R'), ('knee.L', 'ankle.L'), 0.38),
             (('knee.R', 'ankle.R'), ('hip.L', 'knee.L'), 0.40), (('hip.R', 'knee.R'), ('knee.L', 'ankle.L'), 0.40)]
    for (a0, a1), (b0, b1), nd in pairs:
        r += [10 * max(0.0, nd - segd(j[a0], j[a1], j[b0], j[b1]))]
    # Regularisation.
    reg = []
    wts = {'root': 0.02, 'hips': 0.03, 'spine': 0.04, 'chest': 0.04, 'neck': 0.05, 'head': 0.04,
           'thigh.L': 0.02, 'thigh.R': 0.015, 'shin.L': 0.03, 'shin.R': 0.01, 'foot.L': 0.03, 'foot.R': 0.02,
           'clavicle.L': 0.02, 'upper_arm.L': 0.004, 'forearm.L': 0.003,
           'clavicle.R': 0.05, 'upper_arm.R': 0.03, 'forearm.R': 0.02}
    for b, tt in rot.items():
        reg += [wts.get(b, 0.02) * x / 10.0 for x in tt]
    # spread twist: hips may turn, spine/chest counter-turn a little each
    reg += [0.15 * rot['spine'][1] / 10, 0.15 * rot['chest'][1] / 10, 0.2 * rot['root'][2] / 10]
    # side bends spread and moderate (no S made of two big opposite kinks)
    reg += [0.6 * max(0.0, abs(rot[b][2]) - 12.0) / 10 for b in ('spine', 'chest', 'hips')]
    reg += [0.4 * max(0.0, abs(rot[b][0]) - 12.0) / 10 for b in ('spine', 'chest')]
    reg += [0.15 * rot['foot.L'][1] / 10, 0.12 * rot['foot.R'][1] / 10, 0.1 * rot['thigh.L'][1] / 10, 0.1 * rot['thigh.R'][1] / 10]
    reg += [0.5 * x for x in loc.get('root', (0, 0, 0))]
    for k in ('shin.L', 'shin.R'):
        reg += [3 * max(0.0, rot[k][0]) / 10]
    for fn in EXTRA:
        r += list(fn(P))
    return np.array(r + reg)


LIM = {  # joint limits (deg; root@ in units), per bone and axis
    'root': ((-10, 10), (-25, 25), (-30, 30)), 'root@': ((-0.3, 0.3),) * 3,
    'hips': ((-12, 12), (-10, 45), (-15, 15)),
    'spine': ((-15, 15), (-20, 20), (-15, 15)), 'chest': ((-15, 15), (-20, 20), (-15, 15)),
    'thigh.L': ((-30, 40), (-40, 40), (-35, 35)), 'thigh.R': ((-30, 40), (-40, 40), (-35, 35)),
    'shin.L': ((-40, 0),), 'shin.R': ((-40, 0),),
    'foot.L': ((-40, 40), (-30, 30), (-40, 40)), 'foot.R': ((-40, 40), (-30, 30), (-40, 40)),
    'clavicle.L': ((0, 22), (-15, 15)), 'upper_arm.L': ((-180, 180),) * 3, 'forearm.L': ((40, 130),),
    'clavicle.R': ((-5, 15), (-20, 20)), 'upper_arm.R': ((-30, 30), (-30, 30)), 'forearm.R': ((0, 40),),
    'neck': ((-25, 25),) * 3, 'head': ((-25, 25),) * 3,
}


def bounds():
    lo, hi = [], []
    for b, axes in VARS:
        for i, c in enumerate(axes):
            l, h = LIM[b][i]
            lo.append(l); hi.append(h)
    return np.array(lo, float), np.array(hi, float)


def solve(p, x0):
    lo, hi = bounds()
    x0 = np.clip(x0, lo + 1e-6, hi - 1e-6)
    return least_squares(residuals, x0, args=(p,), method='trf', bounds=(lo, hi), max_nfev=6000, x_scale=10.0, diff_step=1e-3)


def report(rot, loc):
    P = pose(rot, loc); j = joints_posed(P)
    ax_ = j['neck0'] - j['ankle.L']
    out = {
        'line ankle.L->neck': deg_toward(ax_, R),
        'standing leg slant': deg_toward(j['hip.L'] - j['ankle.L'], R),
        'crossing leg slant': deg_toward(j['hip.R'] - j['ankle.R'], R),
        'torso slant (pelvis->neck)': deg_toward(j['neck0'] - j['pelvis'], R),
        'hips screen sep': (j['hip.L'] - j['hip.R']) @ R,
        'hip line dz': (j['hip.L'] - j['hip.R'])[2],
        'shoulder line dz': (j['shoulder.L'] - j['shoulder.R'])[2],
        'elbow above shoulder': j['elbow.L'][2] - j['shoulder.L'][2],
        'knee gap screen': (j['knee.R'] - j['knee.L']) @ R,
        'knee depth (R in front)': (j['knee.L'] - j['knee.R']) @ F,
        'ankle gap screen': (j['ankle.R'] - j['ankle.L']) @ R,
        'ankle.L screen': j['ankle.L'] @ R,
        'shoulder.L screen': j['shoulder.L'] @ R,
        'pelvis az (hip line)': math.degrees(math.atan2((j['hip.L'] - j['hip.R'])[1], (j['hip.L'] - j['hip.R'])[0])),
        'chest az (shoulder line)': math.degrees(math.atan2((j['shoulder.L'] - j['shoulder.R'])[1], (j['shoulder.L'] - j['shoulder.R'])[0])),
        'thigh dist': segd(j['hip.R'], j['knee.R'], j['hip.L'], j['knee.L']),
        'shin dist': segd(j['knee.R'], j['ankle.R'], j['knee.L'], j['ankle.L']),
    }
    for k, val in out.items():
        print(f'  {k:28s} {val:+.3f}')


def with_twist(rot, tw=90.0):
    """Palm on the card: twist the forearm tw/2 about its own axis, the hand tw/2."""
    b = rot['forearm.L'][0]
    m = Rot.from_euler('x', b, degrees=True) * Rot.from_euler('y', tw / 2, degrees=True)
    rot = dict(rot)
    rot['forearm.L'] = tuple(float(x) for x in m.as_euler('xyz', degrees=True))
    rot['hand.L'] = (0.0, tw / 2, 0.0)
    return rot


if __name__ == '__main__':
    out = sys.argv[1]
    p = dict(P0)
    for kv in sys.argv[2:]:
        k, val = kv.split('='); p[k] = float(val)
    start = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'lean_start.json')))
    rot0 = {k: tuple(v) for k, v in start['rot'].items()}
    rot0['hips'] = (rot0['hips'][0], 25.0, rot0['hips'][2])
    rot0['forearm.L'] = (86.0, 0, 0)
    x0 = pack(rot0, {k: tuple(v) for k, v in start['loc'].items()})
    res = solve(p, x0)
    rot, loc = unpack(res.x)
    print('cost', round(res.cost, 4), 'params', {k: p[k] for k in p if p[k] != P0[k]})
    report(rot, loc)
    rot_t = with_twist(rot)
    json.dump(dict(az=AZ, rot={k: [round(x, 2) for x in v] for k, v in rot_t.items()},
                   loc={k: [round(x, 4) for x in v] for k, v in loc.items()},
                   card=CARD, R=list(R), F=list(F), params=p), open(out, 'w'), indent=1)
    for k, v in rot_t.items():
        print(f'    {k!r}: ({v[0]:.1f}, {v[1]:.1f}, {v[2]:.1f}),')
    print('    loc root', tuple(round(x, 4) for x in loc['root']))
