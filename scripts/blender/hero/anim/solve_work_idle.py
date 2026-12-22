"""The Work idle: short moves ("bouts") that chain in any order.

He leans on the brick building's roof (work_lean.json). Every bout starts and
ends on the same frame, the hub: the lean's 'watch' look, breath out, nothing
moving. So the page can play them in any order with no crossfade, and the
idle never runs as one visible loop (Contact's is a fixed 12 s one).

  floor   96   he watches the shop floor: the eyes hop between shoppers
  settle 108   his weight sinks onto one elbow, the head tilts, and back
  door   120   the eyes go to the entrance, the head follows; someone walks
               in, he follows them over the line and nods: counted
  you    120   the eyes come up to you, then the head; the brows flash (the
               third of a second people greet with), a small smile; back down
  scan   132   the eyes sweep the floor along the shoppers' paths, the head
               a little behind (the heatmap chapter)

How they're made, after Contact's lessons (a head that zig-zags is what reads
as jitter, 2026-12-13; gaze by crossfaded cells was rejected twice):
  - the torso, neck and head are smooth curves, written down, not solved, so
    there is nothing in them to zig-zag;
  - only the arms are solved, frame by frame: the hands stay exactly where the
    lean has them on the roof, the elbows rest there but may give a little;
  - the eyes lead (a jump of 2-3 frames), the head sets off 3 frames later and
    comes round over ~18, the neck and chest behind it; while the head turns
    the eyes stay on their target; a blink covers each large shift;
  - eyes, lids and blinks are baked: each bout has its own, so no eye layers.

usage: python solve_work_idle.py [out.json]   writes the frames, prints checks
"""
import os, sys, json, math
import numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation as Rot
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import skin_contact as K  # noqa: E402
from rigfk import pose, joints_posed, deform, REST, mx, J  # noqa: E402
import figure as FG  # noqa: E402
import clips as CL  # noqa: E402

LEAN = {p['name']: p for p in json.load(open(os.path.join(HERE, 'work_lean.json')))['poses']}
HUB, DOOR, YOU = LEAN['watch'], LEAN['watch_door'], LEAN['you']
R0 = {b: tuple(v) for b, v in HUB['rot'].items()}
L0 = {b: tuple(v) for b, v in HUB['loc'].items()}


# ------------------------------------------------------------------ easing
def ease(u):
    u = min(max(u, 0.0), 1.0)
    return u * u * u * (10 - 15 * u + 6 * u * u)          # minimum jerk


def go(t, a, n, skew=0.82):
    """0 to 1 from frame a over n frames: off a little faster than it lands."""
    u = min(max((t - a) / n, 0.0), 1.0)
    return ease(u ** skew)


def there_back(t, a, n, b, m):
    return go(t, a, n) * (1.0 - go(t, b, m, 1.0))


def breath(t, cycles):
    """[(start, in, out, depth)]: in, out, then the rest before the next."""
    for s, i, o, d in cycles:
        u = t - s
        if 0 <= u < i:
            return d * ease(u / i)
        if i <= u < i + o:
            return d * (1.0 - ease((u - i) / o))
    return 0.0


def blink_at(t, starts):
    b = 0.0
    for s in starts:
        u = t - s
        if 0 <= u < 2:
            b = max(b, ease(u / 2) if u else 0.0)
        elif 2 <= u < 3:
            b = 1.0
        elif 3 <= u < 7:
            b = max(b, 1.0 - ease((u - 3) / 4))
    return b


# -------------------------------------------------------------------- eyes
def head_mat(rot, loc):
    P = pose(rot, loc)
    return P['head'] @ np.linalg.inv(REST['head'])


EYE0 = 0.5 * (np.array(FG.eyeball_center(1), float) + np.array(FG.eyeball_center(-1), float))


def aim(look, az, pitch, dist=6.0):
    """A world point: (az, pitch) degrees out of the head in one of the lean's looks."""
    rot = dict(R0, neck=tuple(look['rot']['neck']), head=tuple(look['rot']['head']))
    M = head_mat(rot, L0)
    a, p = math.radians(az), math.radians(pitch)
    d = np.array([math.sin(a) * math.cos(p), -math.cos(a) * math.cos(p), math.sin(p)])
    return M[:3, :3] @ (EYE0 + dist * d) + M[:3, 3]


FLOOR = aim(HUB, -18, -6)                  # the lean's own look: the middle of the floor
TILLS = aim(HUB, -25, -4)
RACKS = aim(HUB, -17, -1)
RAIL = aim(HUB, -9, -9)
LINE_OUT, LINE, LINE_IN = aim(DOOR, -3, -9), aim(DOOR, -10, -8), aim(DOOR, -18, -6)
CAMERA = np.array(YOU['gaze_at'], float)


REACH = (26.0, 12.0, 26.0)                 # degrees in the head: aside, down, up


def eye_track(t, keys):
    """[(frame, target, frames to get there)]: a jump (2-3), or a longer glide
    after something that moves. Between keys they rest on the target."""
    out = np.array(FLOOR)
    for a, tg, n in keys:
        if t >= a:
            u = min(1.0, (t - a + 1) / n)
            out = out + (np.asarray(tg) - out) * (ease(u) if n > 4 else (u if u < 1 else 1.0))
        else:
            break
    return out


# ------------------------------------------------------------------- bouts
def mixf(a, b, w):
    return {k: (1 - w) * a.get(k, 0.0) + w * b.get(k, 0.0) for k in set(a) | set(b)}


REST_F = CL.REST_FACE
SMILE_F = dict(CL.SMALL_SMILE)


def b_floor(t):
    return dict(breath=breath(t, [(0, 50, 42, 1.0)]),
                head=(0.0, -1.6 * there_back(t, 15, 16, 70, 20), 0.0),
                eyes=[(11, TILLS, 2), (37, RACKS, 3), (66, FLOOR, 2)], blinks=(65,))


SET = dict(fwd=3.0, side=6.0, yaw=-3.0, head=(2.0, 3.0, 4.0))


def b_settle(t):
    # he breathes in, lets it go and his weight drops onto one elbow: the
    # chest rolls over it, the head lolls the same way a beat later
    s = there_back(t, 24, 26, 66, 36)
    h = there_back(t, 29, 28, 69, 36)
    return dict(breath=breath(t, [(0, 26, 30, 1.2), (62, 24, 22, 0.5)]), fwd=SET['fwd'] * s, side=SET['side'] * s, yaw=SET['yaw'] * s,
                head=(SET['head'][0] * h, SET['head'][1] * h, SET['head'][2] * h),
                eyes=[(24, RAIL, 2), (52, RACKS, 3), (84, FLOOR, 2)], blinks=(23, 92))


def b_door(t):
    w = there_back(t, 12, 19, 94, 22)
    nod = 2.6 * there_back(t, 72, 6, 79, 10)
    f = there_back(t, 14, 14, 90, 20)
    return dict(breath=breath(t, [(0, 46, 42, 0.9)]), door=w, fwd=1.4 * there_back(t, 20, 28, 88, 30),
                head=(nod, 0.0, 1.6 * there_back(t, 18, 20, 92, 22)),
                face=mixf(REST_F, dict(REST_F, brow_up_L=0.35, brow_up_R=0.25, squint_L=0.28, squint_R=0.2), f),
                eyes=[(9, LINE_OUT, 3), (34, LINE, 18), (53, LINE_IN, 18), (92, FLOOR, 3)], blinks=(11, 92))


def b_you(t):
    w = there_back(t, 12, 19, 88, 24)
    flash = there_back(t, 24, 5, 33, 9)                     # the greeting: brows up and down
    sm = there_back(t, 27, 12, 86, 22)
    face = mixf(REST_F, SMILE_F, sm)
    face['brow_up_L'] = face.get('brow_up_L', 0.0) + 0.55 * flash
    face['brow_up_R'] = face.get('brow_up_R', 0.0) + 0.50 * flash
    return dict(breath=breath(t, [(0, 48, 46, 1.0)]), you=w,
                head=(0.0, 0.0, 2.6 * there_back(t, 40, 20, 86, 24)),
                face=face, eyes=[(9, CAMERA, 3), (86, FLOOR, 3)], blinks=(10, 62, 86))


def b_scan(t):
    # left along the back wall, then across to the door side and home
    a = there_back(t, 12, 26, 46, 34)
    c = there_back(t, 50, 34, 96, 28)
    return dict(breath=breath(t, [(0, 50, 44, 1.0)]), door=0.55 * a - 0.45 * c, fwd=0.8 * there_back(t, 10, 40, 92, 36),
                head=(-1.2 * a + 1.4 * c, 0.0, 1.2 * a - 1.2 * c),
                face=mixf(REST_F, dict(REST_F, brow_up_L=0.22, brow_up_R=0.12, squint_R=0.12), there_back(t, 12, 16, 98, 24)),
                eyes=[(8, TILLS, 2), (22, RACKS, 16), (46, FLOOR, 2), (56, RAIL, 22), (98, FLOOR, 3)], blinks=(45, 98))


BOUTS = [('floor', 96, b_floor), ('settle', 108, b_settle), ('door', 120, b_door), ('you', 120, b_you), ('scan', 132, b_scan)]


# -------------------------------------------------------------------- body
def body(st):
    """The torso and head for a state: the hub plus its curves."""
    rot = dict(R0)
    add = lambda b, x=0.0, y=0.0, z=0.0: rot.__setitem__(b, (rot[b][0] + x, rot[b][1] + y, rot[b][2] + z))
    br, fwd, side, yaw = st['breath'], st.get('fwd', 0.0), st.get('side', 0.0), st.get('yaw', 0.0)
    d, y = st.get('door', 0.0), st.get('you', 0.0)
    ld, ly = st.get('door_lag', d), st.get('you_lag', y)      # the neck and chest come behind
    add('spine', -0.7 * br + 0.45 * fwd, 0.3 * yaw, 0.45 * side)
    add('chest', -1.9 * br + 0.55 * fwd, 0.7 * yaw + 1.4 * ly - 1.4 * ld, 0.55 * side)
    for b, k, kl in (('neck', 0.0, 1.0), ('head', 1.0, 0.0)):
        wd, wy = k * d + kl * ld, k * y + kl * ly
        add(b, *[wd * (DOOR['rot'][b][i] - HUB['rot'][b][i]) + wy * (YOU['rot'][b][i] - HUB['rot'][b][i]) for i in range(3)])
    hx, hy, hz = st.get('head', (0.0, 0.0, 0.0))
    # the head keeps level as the chest rises and tips
    add('neck', 0.6 * br + 0.35 * hx - 0.35 * fwd, 0.35 * hy - 0.3 * yaw, 0.35 * hz - 0.4 * side)
    add('head', 0.9 * br + 0.65 * hx - 0.40 * fwd, 0.65 * hy - 0.3 * yaw, 0.65 * hz - 0.3 * side)
    return rot


# -------------------------------------------------------------------- arms
def arm_vars(rot):
    """skin_contact's arm variables back out of a pose's rotations."""
    x = []
    for s in 'LR':
        F = Rot.from_euler('xyz', rot[f'forearm.{s}'], degrees=True).as_matrix()
        fx = math.degrees(math.atan2(F[2, 1], F[1, 1]))
        half = math.degrees(math.atan2(F[0, 2], F[0, 0]))
        H = Rot.from_euler('y', -half, degrees=True) * Rot.from_euler('xyz', rot[f'hand.{s}'], degrees=True)
        hx, _, hz = H.as_euler('xyz', degrees=True)
        x += [rot[f'clavicle.{s}'][0], rot[f'clavicle.{s}'][2], *rot[f'upper_arm.{s}'], fx, 2 * half, hx, hz]
    return np.array(x, float)


def hand_pts(P, s):
    w = np.array(mx(J['wrist'], 1.0 if s == 'L' else -1.0), float)
    e = np.array(mx(J['hand_end'], 1.0 if s == 'L' else -1.0), float)
    return np.vstack([deform(P, f'hand.{s}', q)[0] for q in (w, e, w + np.array([0.0, 0.2, -0.1]))])


X0 = arm_vars(R0)
P0 = pose(K.arm_unpack(X0, R0), L0)
H0 = {s: hand_pts(P0, s) for s in 'LR'}
E0 = {s: joints_posed(P0)[f'elbow.{s}'] for s in 'LR'}


def solve_arms(rot, x, shrug):
    want = X0 + np.array([shrug, 0, 0, 0, 0, 0, 0, 0, 0] * 2)

    def res(v):
        P = pose(K.arm_unpack(v, rot), L0)
        j = joints_posed(P)
        r = []
        for s in 'LR':
            r.append((60.0 * (hand_pts(P, s) - H0[s])).ravel())
            e = j[f'elbow.{s}'] - E0[s]
            r.append(np.array([7.0, 7.0, 22.0]) * e)          # it rests: it can slide a hair, not lift
        d = v - want
        r.append(0.012 * d)
        return np.concatenate(r)
    q = least_squares(res, x, method='lm', x_scale=np.full(18, 10.0), xtol=1e-12, ftol=1e-12, gtol=1e-12, max_nfev=4000)
    return q.x


def lids(rot, gaze):
    """The upper lids ride with the eyes (clips._lid): lower looking down."""
    M = head_mat(rot, L0)
    v = M[:3, :3].T @ (gaze - M[:3, 3]) - EYE0
    v /= np.linalg.norm(v)
    az, pitch = math.degrees(math.atan2(v[0], -v[1])), math.degrees(math.asin(v[2]))
    # eyes turn so far and no further (the head is on its way): past this the
    # page saw only their whites
    a, p = min(max(az, -REACH[0]), REACH[0]), min(max(pitch, -REACH[1]), REACH[2])
    if (a, p) != (az, pitch):
        far = np.linalg.norm(M[:3, :3].T @ (gaze - M[:3, 3]) - EYE0)
        ar, pr = math.radians(a), math.radians(p)
        d = np.array([math.sin(ar) * math.cos(pr), -math.cos(ar) * math.cos(pr), math.sin(pr)])
        gaze = M[:3, :3] @ (EYE0 + far * d) + M[:3, 3]
    return min(0.34, max(0.10, 0.14 - 0.011 * p)), a, p, gaze


def build(name, n, fn):
    frames, x, ang, arms = [], X0.copy(), [], []
    for t in range(n):
        st = fn(t)
        lag = fn(max(0, t - 3))
        st['door_lag'], st['you_lag'] = lag.get('door', 0.0), lag.get('you', 0.0)
        rot = body(st)
        x = solve_arms(rot, x, 0.8 * st['breath'])
        arms.append(x.copy())
        rot = K.arm_unpack(x, rot)
        gaze = eye_track(t, st['eyes'])
        lid, az, pitch, gaze = lids(rot, gaze)
        ang.append((az, pitch))
        frames.append(dict(rot={b: [round(float(c), 4) for c in e] for b, e in rot.items()},
                           loc={b: [round(float(c), 5) for c in e] for b, e in L0.items()},
                           gaze_at=[round(float(c), 4) for c in gaze], blink=round(max(lid, blink_at(t, st['blinks'])), 4),
                           face={k: round(float(v), 4) for k, v in st.get('face', REST_F).items()}, hand_R='open'))
    return frames, np.array(ang), np.array(arms)


def check(name, frames, ang, arms):
    """Hands still, no zig-zag, the ends on the hub, eyes within reach."""
    n = len(frames)
    P = [pose({b: tuple(v) for b, v in f['rot'].items()}, L0) for f in frames]
    hand = max(np.abs(hand_pts(p, s) - H0[s]).max() for p in P for s in 'LR')
    elb = max(np.linalg.norm(joints_posed(p)[f'elbow.{s}'] - E0[s]) for p in P for s in 'LR')
    lift = max((joints_posed(p)[f'elbow.{s}'] - E0[s])[2] for p in P for s in 'LR')
    H = np.array([(p['head'] @ np.linalg.inv(REST['head'])) for p in P])
    nose = np.array([m[:3, :3] @ np.array([0, -0.75, -0.2]) + m[:3, 3] for m in H])
    sh = np.array([[joints_posed(p)[f'shoulder.{s}'] for s in 'LR'] for p in P]).reshape(n, -1)
    ring = lambda a: np.vstack([a, a[:1]])                     # the next bout starts on the hub
    v = np.diff(ring(nose), axis=0); acc = np.diff(np.vstack([np.zeros((1, 3)), v, np.zeros((1, 3))]), axis=0)
    rev = 0
    for k in range(3):
        big = v[np.abs(v[:, k]) > 2e-4, k]
        rev += int((np.sign(big[1:]) != np.sign(big[:-1])).sum())
    aa = np.abs(np.diff(ring(arms), 2, axis=0)).max()
    d = np.linalg.norm(nose - nose[0], axis=1).max()
    print(f'{name:7s} {n:3d} f | hands move {hand * 100:.2f} cm, elbows slide {elb * 100:.1f} cm (lift {lift * 100:+.2f}) | '
          f'head travels {d * 100:4.1f} cm, peak accel {np.linalg.norm(acc, axis=1).max() * 100:.2f} cm/f^2, reversals {rev} | '
          f'arms peak accel {aa:.2f} deg/f^2 | seam {np.abs(v[-1]).max() * 100:.3f} cm | shoulders {np.ptp(sh, axis=0).max() * 100:.1f} cm | '
          f'eyes az {ang[:, 0].min():+.0f}..{ang[:, 0].max():+.0f} pitch {ang[:, 1].min():+.0f}..{ang[:, 1].max():+.0f}')


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, 'work_idle.json')
    frames, bouts = [], {}
    for name, n, fn in BOUTS:
        f, ang, arms = build(name, n, fn)
        check(name, f, ang, arms)
        bouts[name] = [len(frames), n]
        frames += f
    json.dump(dict(fps=24, bouts=bouts, frames=frames), open(out, 'w'))
    print('wrote', out, len(frames), 'frames', f'{len(frames) / 24:.1f} s', bouts)


if __name__ == '__main__':
    main()
