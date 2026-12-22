"""His walk round the collection's jars (shelf_atlas.py), in the jars' own space.

He rests in the gaps between the jars (y = 0) and goes from one gap to the next
BEHIND the jar between them (y = LANE), so that the piece being looked at is
never covered, and comes out of it toward the viewer.

He walks tall: his steps are as long as his short legs reach without bending
them (S), his weight goes over the foot he stands on and his hip drops on the
other side, his chest turns against his hips, his arms swing late against his
legs, and his head stays level and where he's going. He sets off from his eyes
and head down: they go first, then his weight, then his hands let go of each
other and the free foot steps. He comes to a stop the other way: feet first,
then his body over them and a little past, then his hands behind him.

Every frame knows how far along the floor he is (`x`, his units from where the
set began), and the page puts each frame at its own x: a foot on the floor
stays on its pixel. Sets, to screen right (the ones to the left are these
mirrored):
  go    from facing the jar on his right, to the lane: ends as his left foot lands
  walk  two steps along the lane, round and round: begins as his left foot lands
  stop  begins as his left foot lands; out of the lane, to facing the jar on his right"""
import os, sys, math
import numpy as np
from scipy.interpolate import CubicSpline
from scipy.optimize import least_squares, fsolve
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import shelf_rig as X  # noqa: E402
from shelf_rig import B, A, IDX as I, ZS, pose, joints_posed, REST, unpack  # noqa: E402
from rigfk import BONES, eul  # noqa: E402

STEP, S, FINE = 14, 0.96, 24                             # beats and units to a step; frames to a step (a screen's 60 a second: 0.4 s, as quick as legs of his length are)
LANE, CURVE = 1.05, 1.505                                # how far behind the jars' middles he walks; how far along he is by then
BEAT = STEP / FINE                                       # (a frame)
GO, STOP = (28 * BEAT, 52 * BEAT, 76 * BEAT), (24 * BEAT, 48 * BEAT, 72 * BEAT, 96 * BEAT)        # the beats his feet land on; the last: he has come to rest
AHEAD = 0.045                                           # a foot lands this much further on than half a step: his heel is what reaches
WIDE = 0.17                                             # a foot's distance from the line he walks
FLAT = np.array([0.005, 0.005])                          # toe's height, heel over toe, standing
ease = lambda u: (lambda u: u * u * (3 - 2 * u))(min(1.0, max(0.0, u)))
smooth = lambda u: (lambda u: u ** 3 * (10 - 15 * u + 6 * u * u))(min(1.0, max(0.0, u)))
JOIN = {n: np.linalg.inv(REST[p]) @ REST[n] for n, h, t, p in BONES if p}; UP = {n: p for n, h, t, p in BONES}
CENTRE = [i for n, i in I.items() if n.split('.')[0].split('@')[0] in ('root', 'hips', 'spine', 'chest', 'neck', 'head')]
OTHER = np.array([1, -1, 1, -1, -1, 1, -1, 1, -1.0])      # an arm's joints, as the other arm has them
LEG = {s: [i for n, i in I.items() if n.split('.')[0] in ('thigh', 'shin', 'foot') and n.split('.')[1] == s] for s in 'LR'}
NAMES = {s: [n for i in LEG[s] for n, j in I.items() if j == i] for s in 'LR'}
ARMS = {s: [i for n, i in I.items() if n.endswith('.' + s) and i not in LEG[s]] for s in 'LR'}


def again(P, rot, loc, bones):
    """The pose P with only these bones (parents first) put anew."""
    P = dict(P)
    for n in bones:
        L = eul(*rot.get(n, (0, 0, 0))); L[:3, 3] = loc.get(n, (0, 0, 0)); P[n] = P[UP[n]] @ JOIN[n] @ L
    return P


def mirrored(v):
    """The pose seen in a mirror, but for his arms, which keep their own."""
    w = v.copy(); names = {i: n for n, i in I.items()}
    for i in CENTRE:
        n, c = names[i].rsplit('.', 1)
        if '@' in n:                                    # the root's shift, in its own axes
            continue
        w[i] = v[i] * (1.0 if c == 'x' else -1.0)
    for a, b in ('LR', 'RL'):
        for i in LEG[a]:
            n = names[i]; c = n.rsplit('.', 1)[1]; w[I[n.replace(f'.{a}.', f'.{b}.')]] = v[i] * (1.0 if c == 'x' else -1.0)
    return put_pelvis(w, joints_posed(pose(*unpack(v)))['pelvis'] * [-1, 1, 1])


def put_pelvis(v, at):
    """His pelvis at a point of the world."""
    w = v.copy(); d = REST['root'][:3, :3].T @ (np.asarray(at, float) - joints_posed(pose(*unpack(w)))['pelvis'])
    for c, e in zip('xyz', d):
        if f'root@.{c}' in I:
            w[I[f'root@.{c}']] += e
    return w


def foot_of(v, s):
    """Where a foot is: its toe, its azimuth, its heel's height over the toe."""
    heel, toe = A.feet_world(pose(*unpack(v)))[s]; d = toe - heel
    return np.array([*toe, math.degrees(math.atan2(d[0], -d[1])), heel[2] - toe[2]])


def _ankle():
    P = pose(*unpack(B.NEUTRAL)); j = joints_posed(P); heel, toe = A.feet_world(P)['L']; d = A.hunit(toe - heel); side = np.array([-d[1], d[0], 0]); q = j['ankle.L'] - toe
    return float(q @ d), float(q @ side), float(q[2]), float(heel[2] - toe[2]), float(np.linalg.norm(j['hip.L'] - j['knee.L']) + np.linalg.norm(j['knee.L'] - j['ankle.L']))


ANKLE = _ankle(); SOFT = 15.0                            # a knee is never straighter than this: locked, it would snap


def reach(hip, g):
    """How far his hip has to come down for this leg to reach its foot's place with a soft knee (0 or less)."""
    a = math.asin(min(0.95, max(-0.95, (g[4] - ANKLE[3]) / A.FOOT_LEN))); t = math.radians(g[3]); d = np.array([math.sin(t), -math.cos(t)]); along, up = ANKLE[0] * math.cos(a) + ANKLE[2] * math.sin(a), -ANKLE[0] * math.sin(a) + ANKLE[2] * math.cos(a)
    at = np.array([*(g[:2] + along * d), g[2] + up]); far = np.linalg.norm(hip[:2] - at[:2]); return min(0.0, at[2] + math.sqrt(max(0.0, (ANKLE[4] * math.cos(math.radians(SOFT / 2))) ** 2 - far ** 2)) - hip[2])


def legs(v, feet, near=0.012, n=30):
    """His legs solved to where his feet are, his pelvis where it is. Returns the pose and how far off they are (cm)."""
    v = v.copy(); off = []
    for s in 'LR':
        ix = LEG[s]; P0 = pose(*unpack(v)); bones = [f'thigh.{s}', f'shin.{s}', f'foot.{s}']; g = feet[s]; x0 = v[ix].copy(); a = math.radians(g[3]); d = np.array([math.sin(a), -math.cos(a)]); side = np.array([0.0 if n.endswith('.x') else 1.0 for n in NAMES[s]])      # bent only as far aside as it takes, whatever it did before

        def res(q):
            w = v.copy(); w[ix] = q; P = again(P0, *unpack(w), bones); heel, toe = A.feet_world(P)[s]; h = toe - heel
            kn = A.hunit(A.axis(P, f'thigh.{s}', (0, -1.0, 0)))
            return np.concatenate([40.0 * (toe - g[:3]), [40.0 * (heel[2] - toe[2] - g[4])], 8.0 * (A.hunit(h)[:2] - d), [6.0 * A.axis(P, f'foot.{s}', (1.0, 0, 0))[2]],
                                   0.8 * (kn[:2] - d), near * (q - x0) * side])
        lo, hi = B.LO[ix], B.HI[ix]; x0[side > 0] = 0.0
        q = least_squares(res, np.clip(x0, lo + 1e-3, hi - 1e-3), bounds=(lo, hi), diff_step=1e-4, x_scale=20.0, max_nfev=n); v[ix] = q.x
        off.append(float(np.linalg.norm(res(q.x)[:4]) / 40 * 100))
    return v, off


# -------------------------------------------------------------- the way he goes
def _way():
    """The curve from a gap to the lane: how long, and its first heading, so that it is CURVE along and LANE back."""
    u = np.linspace(0, 1, 401); e = u * u * (3 - 2 * u)

    def run(q):
        a = np.radians(q[1] + (90.0 - q[1]) * e); f = lambda g: np.concatenate([[0], np.cumsum(0.5 * (g[1:] + g[:-1]) * np.diff(u))]) * q[0]
        return f(np.sin(a)), f(-np.cos(a)), np.degrees(a)
    q = fsolve(lambda q: np.array([run(q)[0][-1] - CURVE, run(q)[1][-1] - LANE]), [2.6, 150.0]); return (q[0], u * q[0], *run(q))


LEN, _a, _x, _y, _h = _way()


def going(a):
    """Place and heading at a along the way out (on past its end: along the lane)."""
    if a >= LEN:
        return np.array([CURVE + a - LEN, LANE]), 90.0
    return np.array([np.interp(a, _a, _x), np.interp(a, _a, _y)]) + min(a, 0.0) * np.array([math.sin(math.radians(_h[0])), -math.cos(math.radians(_h[0]))]), float(np.interp(a, _a, _h))


def coming(a):
    """The same on the way in: a = 0 in the lane, LEN in the gap."""
    (x, y), h = going(LEN - a); return np.array([CURVE - x, y]), 180.0 - h


open_ = lambda h: 90.0 + 0.58 * (h - 90.0) if h > 90 else h      # going away from you he turns less than his way does: he steps aside as he goes, and you don't see his back


def spot(way, a, s):
    """A footprint beside the line: his left foot on its left."""
    p, h = way(a + AHEAD); t = math.radians(h); o = WIDE if s == 'L' else -WIDE
    d = np.array([math.sin(t), -math.cos(t)]); left = np.array([-d[1], d[0]])
    t = math.radians(open_(h)); d = np.array([math.sin(t), -math.cos(t)]); return np.array([*(p + o * left + 0.5 * A.FOOT_LEN * d), FLAT[0], open_(h) + (5.0 if s == 'R' else -5.0) * -1.0, FLAT[1]])


def foot_track(prints, T):
    """One foot at the beats T. prints: [(when it lands, where, when its toe leaves[, (how far it turns on its ball, from, to)])], the first with when < 0 if it stands there already."""
    out = np.zeros((len(T), 5))
    for i, f in enumerate(T):
        k = max(j for j, q in enumerate(prints) if q[0] <= f + 1e-9 or j == 0); c, at, off = prints[k][:3]; spin = prints[k][3] if len(prints[k]) > 3 else (0.0, 0.0, 1.0); at = at + [0, 0, 0, spin[0] * smooth((f - spin[1]) / (spin[2] - spin[1])), 0]; nxt = prints[k + 1] if k + 1 < len(prints) else None
        slow = c > -50 or off >= 8                      # (when he sets off there may be no time for all of the heel's rise)
        if not nxt or f <= off:
            g = at.copy(); d = np.array([math.sin(math.radians(at[3])), -math.cos(math.radians(at[3]))])
            if c >= 0 and f - c < 4:                    # down from the heel: the heel stays, the toe comes to the floor
                a = STRIKE * (1 - ease((f - c) / 4.0)); g[:2] -= d * A.FOOT_LEN * (1 - math.cos(a)); g[2] += A.FOOT_LEN * math.sin(a); g[4] -= A.FOOT_LEN * math.sin(a)
            if nxt:                                     # up from the toe: the toe stays, the heel rises
                g[4] += RISE * ease((f - (off - 8 if c > -50 else max(off - 8, 0))) / (9.5 if slow else off + 1.5))
        else:
            a, b = at.copy(), nxt[1].copy(); b[3] = a[3] + (b[3] - a[3] + 180) % 360 - 180; u = (f - off) / (nxt[0] - off)
            e = math.sin(STRIKE) * A.FOOT_LEN; d = np.array([math.sin(math.radians(b[3])), -math.cos(math.radians(b[3]))]); end = b[:2] - d * A.FOOT_LEN * (1 - math.cos(STRIKE))
            w = 0.5 * ease(u) + 0.5 * ease(u ** 0.8); g = a + (b - a) * w
            g[:2] = a[:2] + (end - a[:2]) * w; g[2] = FLAT[0] + LIFT * math.sin(math.pi * u) ** 1.2 + e * ease((u - 0.55) / 0.45)
            g[4] = FLAT[1] + RISE * ease((8 / 9.5 if slow else off / (off + 1.5)) + u * 0.9) * (1 - ease((u - 0.05) / 0.70)) - e * ease((u - 0.55) / 0.45)
        out[i] = g
    return out


STRIKE, RISE, LIFT, OFF = math.radians(17.0), 0.32, 0.045, 3      # the toe up as the heel lands; the heel up as the toe leaves; how high a foot passes; frames its toe stays after the other has landed


# ------------------------------------------------------------------- his body
AIM = [I[f'{b}.{c}'] for b in ('neck', 'head') for c in 'xyz']
_soft = lambda d, m: m * math.tanh(d / m)


def aim(v, az, pitch, roll=0.0, most=46.0):
    """His neck and head, so that he faces az, pitch, whatever his trunk does (as far as a neck goes: `most`)."""
    v = v.copy(); w = v.copy(); w[AIM] = 0.0; M0 = (pose(*unpack(w))['chest'] @ np.linalg.inv(REST['chest']))[:3, :3]; f = M0 @ [0, -1.0, 0]; own = math.degrees(math.atan2(f[0], -f[1]))
    want = X.az_dir(own + _soft((az - own + 180) % 360 - 180, most), pitch); side = A.unit(np.cross(want, [0, 0, 1.0])); up = np.cross(side, want); a = math.radians(roll); up = math.cos(a) * up + math.sin(a) * side

    def res(q):
        w = v.copy(); w[AIM] = q; M = (pose(*unpack(w))['head'] @ np.linalg.inv(REST['head']))[:3, :3]; return np.concatenate([8 * (M @ [0, -1.0, 0] - want), 5 * (M @ [0, 0, 1.0] - up), 0.012 * q * [1.5, 1.5, 1.5, 1, 1, 1]])
    lo, hi = B.LO[AIM], B.HI[AIM]; v[AIM] = least_squares(res, np.zeros(6), bounds=(lo, hi), diff_step=1e-3, x_scale=10.0).x; return v


def walking(base, heading, p, e=1.0):
    """The pose his body has at phase p (0 as his left foot lands, pi as his right does), heading that way; e: how much of it is walking."""
    v = base.copy(); v[I['root.z']] = heading; s, c = math.sin(p), math.cos(p); late = lambda d, k=1: math.cos(k * p - d)
    for n, a in (('hips.y', 6.5 * c), ('spine.y', -4.0 * late(0.15)), ('chest.y', -10.0 * late(0.25) - 5.0 * e), ('hips.z', 3.2 * math.sin(p - 0.1)), ('spine.z', -1.6 * math.sin(p - 0.2)), ('chest.z', -2.8 * math.sin(p - 0.3)),
                 ('hips.x', 4.0 + 0.8 * late(0.4, 2)), ('spine.x', -0.5 + 0.8 * late(1.0, 2)), ('chest.x', -4.5 + 1.0 * late(1.5, 2))):
        v[I[n]] += e * a
    return v


def swinging(p):
    """His arms as he walks: each against its own leg and later than it, the forearm later than the upper arm, the hand later still. {side: its nine joints}"""
    out = {}
    for s, o, q in (('L', 1.0, p + math.pi), ('R', -1.0, p)):      # q: 0 as this arm is at its furthest forward
        c = lambda d: math.cos(q - d)
        out[s] = np.array([-1.0 + 1.0 * c(0.2), -o * 5.0 * c(0.2), 1.0 + 22.0 * c(0.30), 0.0, 0.0, 17.0 + 9.0 * c(0.75), 0.0, 1.0 + 7.0 * c(1.2), 0.0])
    return out


def trip(base, hub):
    """The three sets to screen right: {set: [(pose, x along, how far back, phase, how much he walks: his body, his arms)]}, every foot on its spot."""
    sets = {}; up = lambda p: 1.428 - 0.026 * math.cos(2 * p - 0.45)
    H = {s: foot_of(hub, s) for s in 'LR'}; pel0 = joints_posed(pose(*unpack(hub)))['pelvis'] - [0, 0, ZS]
    yaw0 = hub[I['root.z']]; f0 = pose(*unpack(hub))['head'][:3, :3] @ np.linalg.inv(REST['head'][:3, :3]); g = f0 @ [0, -1.0, 0]; az0, up0 = math.degrees(math.atan2(g[0], -g[1])), math.degrees(math.asin(g[2])); AZ, LEVEL = 68.0, -3.0      # where his head is turned as he walks: ahead, a little to you
    hd = hub[AIM].copy()

    def frames(n, root, prints, body, before=None, after=None):
        T = [i * STEP / FINE for i in range(round(n * FINE / STEP) + 1)]; tr = {s: foot_track(prints[s], T) for s in 'LR'}; out = []; prev = None; worst = 0.0; Q = []; low = []
        for i, f in enumerate(T):
            at, v, head, e, ea = body(f); x = root(f)[0]; v = put_pelvis(v, [at[0] - x, at[1], at[2] + ZS]); g = {s: tr[s][i] - [x, 0, -ZS, 0, 0] for s in 'LR'}
            j = joints_posed(pose(*unpack(v))); Q.append((f, v, head, e, ea, x, at[1], g)); low.append(min(reach(j[f'hip.{s}'], g[s]) for s in 'LR'))
        ease_in = np.array(low) if before is None and after is None else np.concatenate([[low[0]] * 12 if before is None else before[-13:-1], low, [low[-1]] * 12 if after is None else after[1:13]])
        if before is None and after is None:            # (round and round)
            ease_in = np.concatenate([ease_in[-13:-1], ease_in, ease_in[1:13]])
        near = np.array([ease_in[max(0, i - 3):i + 4].min() for i in range(len(ease_in))]); w = np.exp(-0.5 * (np.arange(-9, 10) / 3.0) ** 2); w /= w.sum(); near = np.convolve(np.pad(near, 9, 'edge'), w, 'valid')[12:12 + len(T)]
        for i, (f, v, head, e, ea, x, y, g) in enumerate(Q):
            j = joints_posed(pose(*unpack(v))); v = put_pelvis(v, j['pelvis'] + [0, 0, near[i]])
            u = v.copy(); u[AIM] = 0.0; u = aim(u, *head); v[AIM] = hd + (u[AIM] - hd) * ease(e / 0.35) if e < 0.35 else u[AIM]
            for s in 'LR':
                if prev is not None:
                    v[LEG[s]] = prev[LEG[s]]
                else:
                    v[I[f'thigh.{s}.x']], v[I[f'shin.{s}.x']] = 8.0, -14.0
            v, off = legs(v, g); prev = v; worst = max(worst, *off); out.append((v, x, y, math.pi * f / STEP, e, ea))
        return out, worst, np.array(low)
    sway = lambda p, h, e=1.0: 0.042 * e * math.sin(p - 0.15) * np.array([math.cos(math.radians(h)), math.sin(math.radians(h))])      # over the foot he stands on (left of his way: +)
    nod = lambda p: (LEVEL + 0.9 * math.cos(2 * p - 1.2), 1.6 * math.sin(p - 0.3))

    # along the lane
    flat = lambda a, s: spot(lambda a: (np.array([a, LANE]), 90.0), a, s)
    L = [(-28, flat(-1.5 * S, 'L'), -28 + STEP + OFF), (0, flat(0.5 * S, 'L'), STEP + OFF), (28, flat(2.5 * S, 'L'), 99)]; R = [(-14, flat(-0.5 * S, 'R'), OFF), (14, flat(1.5 * S, 'R'), 2 * STEP + OFF), (42, flat(3.5 * S, 'R'), 99)]
    root = lambda f: np.array([S * f / STEP, LANE])

    def body(f):
        p = math.pi * f / STEP; w = sway(p, 90.0); r = root(f); return (r[0] + 0.012 * math.sin(2 * p), r[1] + w[1], up(p)), walking(base, 90.0, p), (AZ, *nod(p)), 1.0, (1.0, 1.0)
    sets['walk'], e1, low = frames(2 * STEP, root, dict(L=L, R=R), body)

    # out of the gap: he looks, his weight goes over his right foot, his left one steps round
    n = GO[-1]; arc = CubicSpline([0, 6, *GO], [0, 0.0, LEN - 2 * S, LEN - S, LEN], bc_type=((1, 0.0), (1, S / STEP)))
    L = [(-99, H['L'] - [0, 0, ZS, 0, 0], 7.5), (GO[0], spot(going, LEN - 1.5 * S, 'L'), GO[1] + 1.8), (GO[2], spot(going, LEN + 0.5 * S, 'L'), 99)]
    R = [(-99, H['R'] - [0, 0, ZS, 0, 0], GO[0] + 0.6, (66.0, 5.5, 17.0)), (GO[1], spot(going, LEN - 0.5 * S, 'R'), GO[2] + OFF), (99, spot(going, LEN + 1.5 * S, 'R'), 199)]
    root = lambda f: going(float(arc(f)))[0]
    over = 0.5 * (H['R'][:2] - np.array([0, 0.22])) + 0.5 * pel0[:2] - pel0[:2]      # (toward the foot he stands on)

    def body(f):
        r, h = going(float(arc(f)) + 0.10 * ease(f / 12)); r = root(f); p = math.pi * (f - GO[0]) / STEP if f > GO[0] else -math.pi * (GO[0] - f) / GO[0]; e = smooth((f - 3.0) / 13.0)
        yaw = yaw0 + (open_(h) - yaw0) * smooth((f - 2.5) / 23.0); w = sway(p, h, e) + (1 - e) * 0.55 * over * ease(f / 7.0); z = pel0[2] + (up(p) - pel0[2]) * e - 0.022 * math.sin(math.pi * min(1.0, f / 11.0)) ** 2
        v = hub + (walking(base, yaw, p) - hub) * e; v[I['root.z']] = yaw; n0, n1 = nod(p); t = smooth(f / 13.0)
        return ((1 - e) * (pel0[0] + r[0]) + e * r[0] + w[0], (1 - e) * (pel0[1] + r[1]) + e * r[1] + w[1], z), v, (az0 + (AZ - az0) * t, up0 + (n0 - up0) * t, n1 * t), max(e, smooth(f / 8.0)), (smooth((f - 3.5) / 17.0), smooth((f - 5.0) / 17.0))
    sets['go'], e2, _ = frames(n, root, dict(L=L, R=R), body, after=low)

    # into the next: feet first, his body over them and a little past, his hands behind him
    n = STOP[-1]; arc = CubicSpline([0, 14, 28, 42], [0, S, 2 * S - 0.12, LEN], bc_type=((1, S / STEP), (1, 0.0)))
    end = np.array([CURVE, 0.0]); fin = {s: H[s] - [0, 0, ZS, 0, 0] + [end[0], 0, 0, 0, 0] for s in 'LR'}
    L = [(0, spot(coming, 0.5 * S, 'L'), 14 + 2.2), (28, fin['L'], 199)]; R = [(-14, spot(coming, -0.5 * S, 'R'), OFF), (14, spot(coming, 1.5 * S - 0.06, 'R'), 28 + 2), (42, fin['R'], 199)]
    root = lambda f: coming(float(arc(min(f, 42))))[0]; past = lambda f: math.exp(-((f - 43.0) / 6.0) ** 2) * ease((n - f) / 8.0)

    def body(f):
        r, h = coming(float(arc(min(f, 42)))); p = math.pi * f / STEP; e = 1 - smooth((f - 22) / 24.0); w = sway(p, h, e); z = pel0[2] + (up(p) - pel0[2]) * e - 0.016 * past(f + 4)
        v = hub + (walking(base, h, p) - hub) * e; v[I['root.z']] = yaw0 + (h - yaw0) * (1 - smooth((f - 18) / 26.0)); q = past(f)
        for m, a in (('hips.x', 2.6), ('chest.x', 1.6)):
            v[I[m]] += a * q
        d = np.array([math.sin(math.radians(yaw0)), -math.cos(math.radians(yaw0))]) * 0.035 * q; n0, n1 = nod(p); t = smooth((f - 12) / 26.0)
        return ((1 - e) * (pel0[0] + r[0]) + e * r[0] + w[0] + d[0], (1 - e) * (pel0[1] + r[1]) + e * r[1] + w[1] + d[1], z), v, (AZ + (az0 - AZ) * t, n0 + (up0 - n0) * t - 1.5 * past(f - 3), n1 * (1 - t)), 1 - smooth((f - 34) / 18.0), (1 - smooth((f - 29) / 24.0), 1 - smooth((f - 26.5) / 24.0))
    sets['stop'], e3, _ = frames(n, root, dict(L=L, R=R), body, before=low)
    print(f'the walk: {LEN:.2f} from gap to lane, first {_h[0]:.0f} deg; feet off at most {e1:.1f} {e2:.1f} {e3:.1f} cm', flush=True)
    return sets
