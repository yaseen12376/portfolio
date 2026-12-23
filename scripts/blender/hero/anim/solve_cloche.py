"""'Lift the glass' in the case study, as the user asked (2026-12-22): he takes the glass by the ball on its top, as a waiter
takes a cloche, lifts it straight up off its base, carries it across in front of him and stands it on the floor at his
other side, his hand on it, the other showing you the piece.

His arms are short beside his head: over his head he can hold something 4.2 up. So the jar is the shelf's SMALL one here
(JK of his units to its metre: its ball is at his shoulder), which on the page is the jar's camera FAR times further back.

x to screen right, -y toward you, the floor at ZS; he stands at x = 0, the jar's middle at AT. The glass, wherever it is:
the middle of its rim (c, over the floor), how it leans (degrees its top goes to screen right, and away from you), how far
round it has turned (spin, degrees, seen from above).

  beside   at ease beside it, hands behind his back
  near     his hands come to it: one over the ball, one by its side (a hand is laid on along the way out of what it touches)
  grip     the ball in his fingers, his other palm on the glass's side
  load     his knees give a little: he takes its weight
  up       up off its base, over what stands on it; its top comes toward him, his weight goes back
  over     across in front of him, held near
  down     down at his other side
  rest     his other hand on the ball now, the near one open toward the piece; he looks at you
  look     the same, looking at the piece himself
  stand    the same, easy, his near hand behind his back (while you look at the piece)
'Presents the piece', as a case study opens (from beside, and back to it):
  peer     he leans in to look at it, as in a museum, hands behind his back
  offer    he opens his near palm toward it, and looks at you
'But this one is', on the page for an address that isn't there (from offer, over an empty jar; back to beside):
  way      his other palm open toward the words on his other side (the closest match), his eyes on it
  here     the same, looking at you
'Shows you to the next one', by the arrow at the end of the page (no jar; seen level):
  ease     hands behind his back
  aside    a step out of the way with a slight bow, his open hand going out toward the arrow, his eyes on it
  after    upright again, his hand still toward it, looking at you: after you

usage: python solve_cloche.py <out.json> [name,name]                       (OPENBLAS_NUM_THREADS=1)
       python solve_cloche.py --draw <keys.json> <page without the glass.png> <out.jpg>"""
import os, sys, json, math, time
import numpy as np
from scipy.spatial.transform import Rotation as Rot
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import shelf_rig as X  # noqa: E402
import solve_shelf as SS  # noqa: E402
import cloche_knob as CK  # noqa: E402  (the hand on the ball)
from shelf_rig import B, W, SK, ZS, pose, joints_posed, deform, unpack  # noqa: E402
from eye_aim import gaze_point  # noqa: E402

JK = X.SMALL; FAR = 1.3255                              # his units to a metre of the jar; the page's camera, that much further back
AT = np.array([1.60, 0.15])
R_, WALL_, TALL, BALL, BASE_R, BASE_H = X.DOME * JK, X.WALL * JK, (X.KNOB[1] - X.BASE_H) * JK, X.KNOB[0] * JK, X.BASE * JK, X.BASE_H * JK
BOX = (867, 285, 505)                                   # the jar's canvas on the page (1440 x 900), moved 60 right and 82 down (his hair clear of the menu bar)
SPAN = X.FRAME * FAR * JK; DIST = SPAN / 2 / math.tan(math.radians(X.FOV / 2)); _p = math.radians(X.PITCH)
CAM = [float(AT[0]), float(AT[1] - DIST * math.cos(_p)), float(ZS + X.MID * JK + DIST * math.sin(_p))]
SS.CAM = CAM
plant = SS.plant
STATE = dict(c=np.zeros(3), R=np.eye(3), jar=True, margin=0.0)


def turn(lean=(0.0, 0.0), spin=0.0):
    a, b = (math.radians(q) for q in lean)
    return (Rot.from_rotvec([-b, a, 0.0]) * Rot.from_euler('z', spin, degrees=True)).as_matrix()


def put(c, lean=(0.0, 0.0), spin=0.0):
    STATE['c'] = np.array(c, float) + [0, 0, ZS]; STATE['R'] = turn(lean, spin)


ON = dict(c=(AT[0], AT[1], BASE_H))                     # the glass on its base
box = lambda a, b: np.hypot(np.maximum(a, 0), np.maximum(b, 0)) + np.minimum(np.maximum(a, b), 0)


def glass_sdf(q):
    """Points in the glass's own frame (from the middle of its rim, his units) to it: a solid; the ball a little small, for his fingers lie on it."""
    r, h = np.hypot(q[:, 0], q[:, 1]), q[:, 2]
    return np.minimum(np.where(h < WALL_, np.maximum(r - R_, -h), np.hypot(r, h - WALL_) - R_), np.linalg.norm(q - [0, 0, TALL], axis=1) - BALL + 0.025)


def gap(P, th=0.0, comma=True):
    P = np.atleast_2d(np.asarray(P, float))
    if not STATE['jar']:
        return np.full(len(P), 9.0)
    b = P - [AT[0], AT[1], ZS]; base = box(np.hypot(b[:, 0], b[:, 1]) - BASE_R, np.abs(b[:, 2] - 0.5 * BASE_H) - 0.5 * BASE_H)
    return np.minimum(base, glass_sdf((P - STATE['c']) @ STATE['R'])) - STATE['margin']


X.jar_gap = gap
B.word_gap = gap


def knob(up=0.0):
    return STATE['c'] + STATE['R'] @ np.array([0, 0, TALL + up])


def side(az, h):
    """On the glass h metres over its rim, az degrees round from the side that faced him when it stood on its base (toward you): where, and the way out."""
    a = math.radians(az); n = np.array([-math.cos(a), -math.sin(a), 0.0]); z = h * JK; c = np.array([0, 0, min(z, WALL_)])
    if z > WALL_:
        e = math.asin(min(1.0, (z - WALL_) / R_)); n = n * math.cos(e) + np.array([0, 0, math.sin(e)])
    return STATE['c'] + STATE['R'] @ (c + R_ * n), STATE['R'] @ n


# ------------------------------------------------------------------ the solver, with a hand on the ball
_skin = X.skin
def skin():
    sk = _skin()
    if ('knob', 'L') not in sk.hand:
        v, n = W.hand_mesh('knob')
        for s in 'LR':
            sk.hand['knob', s] = SK.Part(v, n, W.RG.weights_hand, s, 300)
        sk.arm['knob'] = SK.Grid(SK._hand_fn('knob'), *sk._box([v]), 0.008)
    return sk


BALL_IN = {s: B._rest(CK.FRAME['c'], s, True) for s in 'LR'}      # the ball's middle in either hand, at rest
_res = B.residuals
def residuals(v, k, ref):
    r = [_res(v, k, ref)]; P = pose(*unpack(v))
    for s, (at, palm, fing, w) in k.get('ball', {}).items():
        q, f = SK.hand_dirs(P, s); r.append(w * (deform(P, f'hand.{s}', BALL_IN[s])[0] - at)); r.append(k.get('wpalm_ball', 2.2) * (q - B.A.unit(np.array(palm, float)))); r.append(1.2 * (f - B.A.unit(np.array(fing, float))))
    return np.concatenate([np.ravel(np.asarray(a, float)) for a in r])


X.skin = B.skin = skin
B.residuals = residuals

# --------------------------------------------------------------------- poses
BASE, WARM, KEEN, SEEN, BACK, EASY, LONG = SS.BASE, SS.WARM, SS.KEEN, SS.SEEN, SS.BACK, SS.EASY, SS.LONG
KEEN = dict(KEEN, smile_L=0.70, smile_R=0.60, cheek_L=0.45, cheek_R=0.45, squint_L=0.10, squint_R=0.10, brow_up_L=0.80, brow_up_R=0.80, brow_joy_L=0.95, brow_joy_R=0.95, brow_in=-0.40)      # (what he is about pleases him)
SEEN = dict(SEEN, smile_L=0.90, smile_R=0.80, cheek_L=0.60, cheek_R=0.55, brow_joy_L=1.0, brow_joy_R=0.95, brow_in=-0.40)
IN = dict(L=plant(0.36, -0.50, 26), R=plant(-0.38, -0.36, -4))
AWAY = dict(L=plant(0.30, -0.48, 6), R=plant(-0.44, -0.10, -34))      # his other foot back, out of the glass's way
FROM = [{'twist.L': a, 'twist.R': b} for a in (60.0, -60.0) for b in (60.0, -60.0)]
OVER = ((0.35, -0.20, -0.92), (0.90, -0.25, -0.35))      # his palm down on the ball, his fingers over its far side
FLAT = 0.80                                             # how high on the glass's side his other palm lies (metres)
knees = lambda l, r: dict(LONG, **{'shin.L.x': (l, 2.0), 'shin.R.x': (r, 2.0)})
GRIP = dict(BASE, name='grip', glass=ON, feet=IN, pelvis=(0.12, -0.04, 1.45), hips_az=26, chest_az=36, torso=(9, 4), shoulders=-0.05, w=0.66, **{'from': FROM}, head=(34, -8, -4), eyes=(6, -8), face=KEEN, behind={}, bias=knees(-14.0, -16.0),
            hand_L='knob', hand_R='rub', ball=dict(L=(0.0, *OVER, 40.0)), palm=dict(R=(20.0, FLAT, (0.35, 0.10, 0.90), 10.0)))
FLOOR = dict(c=(-1.02, -0.92, 0.0), spin=-68.0)          # the glass stood down at his other side
K_ = [
    dict(BASE, name='beside', glass=ON, feet=dict(L=plant(-0.24, -0.46, 16), R=plant(-0.88, -0.36, -12)), pelvis=(-0.62, 0.04, 1.455), hips_az=6, chest_az=4, torso=(2, 0), shoulders=-0.04, w=0.26, head=(-2, 6, -4), eyes='cam', face=WARM, bias=EASY('L', -20.0)),
    dict(GRIP, name='near', pelvis=(0.06, -0.02, 1.455), torso=(7, 3), hand_L='open', off=dict(L=0.26, R=0.22)),
    GRIP,
    dict(GRIP, name='load', pelvis=(0.10, -0.03, 1.37), torso=(8, 7), bias=knees(-34.0, -32.0), head=(34, -10, -4)),
    dict(GRIP, name='up', glass=dict(c=(1.66, -0.40, BASE_H + 0.95), lean=(-14.0, -6.0), spin=-6.0), feet=dict(L=plant(0.36, -0.50, 26, 0.04), R=plant(-0.38, -0.36, -4)), pelvis=(-0.06, 0.06, 1.49), hips_az=20, chest_az=28, torso=(2, 0), shoulders=-0.16, w=0.36,
         head=(28, 2, -5), eyes=(4, 0), face=SEEN, palm=dict(R=(20.0, FLAT, (0.45, 0.10, 0.88), 10.0)), ball=dict(L=(0.0, (0.50, -0.25, -0.82), (0.80, -0.45, 0.35), 40.0)), wpalm_ball=5.0, bias=knees(-10.0, -14.0)),
    dict(GRIP, name='over', glass=dict(c=(0.08, -1.48, 0.68), lean=(-4.0, 9.0), spin=-34.0), feet=dict(L=plant(0.36, -0.50, 26), R=AWAY['R']), pelvis=(0.0, 0.10, 1.45), hips_az=-4, chest_az=-6, torso=(-1, 0), shoulders=-0.10, w=0.62,
         head=(4, -4, -2), eyes=(0, -8), face=SEEN, palm=dict(R=(20.0, FLAT, (0.75, -0.10, 0.60), 10.0)), ball=dict(L=(0.0, (0.0, 0.25, -0.95), (-0.55, -0.80, -0.20), 40.0))),
    dict(GRIP, name='down', glass=FLOOR, feet=AWAY, pelvis=(-0.14, 0.04, 1.39), hips_az=-22, chest_az=-36, torso=(-8, 8), shoulders=0.06, w=0.40, bias=knees(-28.0, -28.0),
         head=(-28, -8, 4), eyes=(-4, -10), palm=dict(R=(20.0, FLAT, (0.20, -0.75, 0.60), 10.0)), ball=dict(L=(0.0, (-0.25, 0.10, -0.96), (-0.85, -0.45, -0.25), 40.0))),
    dict(BASE, name='rest', glass=FLOOR, feet=AWAY, pelvis=(-0.02, 0.06, 1.455), hips_az=-4, chest_az=4, torso=(0, 1), shoulders=0.02, w=0.66, **{'from': FROM}, head=(0, 5, -4), eyes='cam', face=WARM, behind={}, bias=EASY('R', -20.0),
         hand_L='open', hand_R='knob', hands=dict(L=('at', (0.92, -0.74, ZS + 2.30), (0.10, -0.40, 0.91), (0.90, -0.38, -0.05), 10.0)), ball=dict(R=(0.0, (-0.10, -0.20, -0.97), (-0.45, -0.85, -0.25), 40.0))),
    dict(BASE, name='look', glass=FLOOR, feet=AWAY, pelvis=(0.0, 0.06, 1.455), hips_az=0, chest_az=12, torso=(2, 1), shoulders=0.0, w=0.60, **{'from': FROM}, head=(30, -4, -6), eyes=(6, -10), face=SEEN, behind={}, bias=EASY('R', -20.0),
         hand_L='open', hand_R='knob', hands=dict(L=('at', (1.00, -0.72, ZS + 2.26), (0.10, -0.40, 0.91), (0.92, -0.32, -0.10), 10.0)), ball=dict(R=(0.0, (-0.10, -0.20, -0.97), (-0.45, -0.85, -0.25), 40.0))),
    dict(BASE, name='stand', glass=FLOOR, feet=AWAY, pelvis=(-0.02, 0.06, 1.455), hips_az=-4, chest_az=-2, torso=(-1, 0), shoulders=0.02, w=0.66, **{'from': FROM}, head=(2, 5, -3), eyes='cam', face=WARM, behind=BACK['L'], bias=EASY('R', -20.0),
         hand_L='open', hand_R='knob', ball=dict(R=(0.0, (-0.10, -0.20, -0.97), (-0.45, -0.85, -0.25), 40.0))),
    dict(BASE, name='peer', glass=ON, feet=dict(L=plant(-0.24, -0.46, 16), R=plant(-0.88, -0.36, -12)), pelvis=(-0.50, 0.0, 1.44), hips_az=20, chest_az=30, torso=(11, 9), shoulders=0.03, w=0.76, head=(40, -13, -7), eyes=(5, -12), face=SEEN, bias=EASY('R', -20.0)),
    dict(BASE, name='offer', glass=ON, feet=dict(L=plant(-0.24, -0.46, 16), R=plant(-0.88, -0.36, -12)), pelvis=(-0.62, 0.04, 1.455), hips_az=12, chest_az=18, torso=(2, 0), shoulders=-0.02, w=0.48, **{'from': FROM}, head=(0, 5, -5), eyes='cam', face=WARM, behind=BACK['R'], bias=EASY('L', -20.0),
         hand_L='open', hands=dict(L=('at', (0.34, -0.76, ZS + 2.30), (0.10, -0.40, 0.91), (0.90, -0.38, -0.05), 10.0))),
    dict(BASE, name='way', glass=ON, feet=dict(L=plant(-0.24, -0.46, 16), R=plant(-0.88, -0.36, -12)), pelvis=(-0.44, 0.04, 1.45), hips_az=-8, chest_az=-20, torso=(-4, 2), shoulders=0.05, w=0.66, **{'from': FROM}, head=(-25, -10, 5), eyes=(-10, -9), face=WARM, behind=BACK['L'], bias=EASY('R', -22.0),
         hand_R='open', hands=dict(R=('at', (-1.50, -0.78, ZS + 2.16), (-0.08, -0.42, 0.90), (-0.92, -0.36, -0.10), 10.0))),
    dict(BASE, name='here', glass=ON, feet=dict(L=plant(-0.24, -0.46, 16), R=plant(-0.88, -0.36, -12)), pelvis=(-0.44, 0.04, 1.455), hips_az=-6, chest_az=-14, torso=(-2, 0), shoulders=0.03, w=0.66, **{'from': FROM}, head=(0, 5, 5), eyes='cam', face=WARM, behind=BACK['L'], bias=EASY('R', -22.0),
         hand_R='open', hands=dict(R=('at', (-1.46, -0.80, ZS + 2.24), (-0.10, -0.40, 0.91), (-0.91, -0.38, -0.04), 10.0))),
    dict(BASE, name='ease', glass=None, feet=dict(L=plant(0.32, -0.44, 16), R=plant(-0.32, -0.36, -12)), pelvis=(-0.06, 0.04, 1.455), hips_az=6, chest_az=4, torso=(1, 0), shoulders=-0.03, w=0.30, head=(-4, 1, -3), eyes='cam', face=WARM, bias=EASY('L', -20.0)),
    dict(BASE, name='aside', glass=None, feet=dict(L=plant(0.10, -0.46, 24), R=plant(-0.66, -0.24, -18)), pelvis=(-0.42, 0.10, 1.43), hips_az=16, chest_az=24, torso=(-1, 13), shoulders=0.05, w=0.26, **{'from': FROM}, head=(34, -9, -7), eyes=(8, -6), face=WARM, behind=BACK['R'], bias=EASY('L', -22.0),
         hand_L='open', hands=dict(L=('at', (0.86, -0.72, ZS + 2.02), (0.05, -0.42, 0.90), (0.95, -0.28, -0.12), 10.0))),
    dict(BASE, name='after', glass=None, feet=dict(L=plant(0.10, -0.46, 24), R=plant(-0.66, -0.24, -18)), pelvis=(-0.42, 0.08, 1.455), hips_az=12, chest_az=16, torso=(0, 1), shoulders=0.02, w=0.30, **{'from': FROM}, head=(-1, 1, -6), eyes='cam', face=WARM, behind=BACK['R'], bias=EASY('L', -20.0),
         hand_L='open', hands=dict(L=('at', (0.78, -0.76, ZS + 2.22), (0.08, -0.42, 0.90), (0.94, -0.33, -0.02), 10.0))),
]
KEYS = {k['name']: k for k in K_}


def setup(k):
    """The glass where the pose has it, and the hands' places on it in the world."""
    k = dict(k); STATE['jar'] = k['glass'] is not None; put(**(k['glass'] or ON)); off = k.get('off', {}); unit = B.A.unit; k['touch'], b = {}, {}
    for s, (_, palm, fing, w) in k.get('ball', {}).items():
        b[s] = (knob() - off.get(s, 0.0) * unit(np.array(palm, float)), palm, fing, w)
    for s, (az, h, fing, w) in k.get('palm', {}).items():
        p, n = side(az, h)
        if s in off:                                    # (not on it yet: held off it, along the way out)
            k['hands'] = dict(k.get('hands', {}), **{s: ('at', p + (off[s] + 0.05) * n, tuple(-n), fing, 10.0)})
        else:
            k['touch'][s] = ('rub', p, n, tuple(-n), fing, w)
    k['ball'] = b
    return k


def one(nm):
    k = setup(KEYS[nm]); t = time.time(); q = None
    for more in k.get('from', [{}]):
        v = SS.start(k)
        for n_, x in more.items():
            v[B.IDX[n_]] = x
        r = X.solve(k, v, n=int(os.environ.get('N', 26)), tries=0); q = r if q is None or r.cost < q.cost else q
    rot, loc = unpack(q.x)
    rot = {b: tuple(float(c) for c in e) for b, e in rot.items()}; loc = {b: tuple(float(c) for c in e) for b, e in loc.items()}
    g = CAM if isinstance(k['eyes'], str) else gaze_point(rot, loc, *k['eyes']); P = pose(rot, loc)
    st = dict(name=nm, rot=rot, loc=loc, gaze_at=[float(c) for c in g], blink=k['blink'], face=k['face'], hand_R=k['hand_R'], hand_L=k['hand_L'], glass={a: [float(c) for c in b] if np.ndim(b) else float(b) for a, b in k['glass'].items()} if k['glass'] else None, v=[float(c) for c in q.x])
    b = ' '.join(f"{s} ball off {np.linalg.norm(deform(P, f'hand.{s}', BALL_IN[s])[0] - w[0]) * 100:.1f}" for s, w in k['ball'].items())
    return st, f"{nm:7s} cost {q.cost:.2f} {time.time() - t:.0f}s {b} | {X.report(q.x, k)}"


# ------------------------------------------------------------------- drawing
def lathe():
    """The glass as a surface: (points, normals, triangles), its own frame."""
    t = np.linspace(0, 0.5 * math.pi, 16)
    prof = [(R_, 0.0, 1.0, 0.0), (R_, 0.5 * WALL_, 1.0, 0.0)] + [(R_ * math.cos(a), WALL_ + R_ * math.sin(a), math.cos(a), math.sin(a)) for a in t[:-1]] + [(0.03, WALL_ + R_, 0.0, 1.0)]
    ball = [(max(1e-4, BALL * math.sin(a)), TALL - BALL * math.cos(a), math.sin(a), -math.cos(a)) for a in np.linspace(0.0, math.pi, 18)]
    V, N, F = [], [], []; m = 72; a = np.linspace(0, 2 * math.pi, m, endpoint=False); o = 0
    for pr in (prof, ball):
        for r, z, nr, nz in pr:
            V.append(np.stack([r * np.cos(a), r * np.sin(a), np.full(m, z)], 1)); N.append(np.stack([nr * np.cos(a), nr * np.sin(a), np.full(m, nz)], 1))
        i, j = np.meshgrid(np.arange(len(pr) - 1), np.arange(m), indexing='ij'); q = lambda x, y: o + x * m + y % m
        F += [np.stack([q(i, j), q(i, j + 1), q(i + 1, j + 1)], -1).reshape(-1, 3), np.stack([q(i, j), q(i + 1, j + 1), q(i + 1, j)], -1).reshape(-1, 3)]; o += len(pr) * m
    return np.vstack(V), np.vstack(N), np.vstack(F).astype(np.int64)


def camera(ss, W_, H_, x0=0, y0=0):
    from cpu_view import Camera
    x, y, size = BOX; lens = 18.0 / math.tan(math.radians(X.FOV / 2))
    return Camera((AT[0], AT[1], ZS + X.MID * JK), DIST, 0.0, X.PITCH, lens, (x - x0) * ss, (y - y0) * ss, size * ss, W_ * ss, H_ * ss)


NEXT = dict(x=1100, floor=515, px=38.0, el=3.0)          # by the arrow at the page's end (1440 wide): the middle of him, the line he stands on, px to his unit, how far from above


def next_camera(k, W_, H_, x0=0, y0=0):
    """The camera on him there; k: pixels drawn to a pixel of the page."""
    from cpu_view import Camera
    n = NEXT; size = 17.5 * 36.0 / 100.0 * n['px']
    return Camera((0.0, 0.0, ZS + 2.8), 17.5, 0.0, n['el'], 100.0, (n['x'] - x0 - size / 2) * k, (n['floor'] - y0 - 2.8 * n['px'] - size / 2) * k, size * k, W_, H_)


def picture(fig, st, bg, ss=2, x0=0, y0=0, cam=None):
    """Him and the glass over the page (bg: its picture, w x h from x0, y0): the glass see-through, bright at its edges, in front of him or behind him."""
    from cpu_view import raster
    h, w = bg.shape[:2]; cam = cam or camera(ss, w, h, x0, y0); rgb, z, him = fig.draw(cam, st); H_, W_ = z.shape
    im = np.repeat(np.repeat(bg, ss, 0), ss, 1).astype(float); a = np.where(him[..., None], np.clip(rgb, 0, 1) ** (1 / 1.6), 0.0)
    im = im[:H_, :W_]; full = np.zeros((H_, W_, 3)); full[:im.shape[0], :im.shape[1]] = im; im = full
    if st['glass'] is None:
        im = np.where(him[..., None], a, im); return im[:h * ss, :w * ss].reshape(h, ss, w, ss, 3).mean((1, 3))
    put(**st['glass']); v, n, f = lathe(); v = v @ STATE['R'].T + STATE['c']; n = n @ STATE['R'].T; eye = np.array(CAM); d = eye - v; d /= np.linalg.norm(d, axis=1)[:, None]; nv = (n * d).sum(1)
    lit = np.clip(n @ B.A.unit(np.array([-0.55, -0.55, 0.65])), 0, 1) ** 40 * 0.9 + np.clip(n @ B.A.unit(np.array([0.80, -0.45, 0.30])), 0, 1) ** 60 * 0.7; edge = 0.05 + 0.80 * (1 - np.abs(nv)) ** 3.2
    x, y, dep = cam.project(v); col = np.stack([edge, lit, nv], 1); lay = []
    fn = nv[f].mean(1)
    for part in (f[fn < 0], f[fn >= 0]):
        zb = np.full((H_, W_), -1e9); cb = np.zeros((H_, W_, 3)); raster(x, y, dep, col, part, W_, H_, zb, cb); lay.append((zb, cb))
    tint = np.array([0.62, 0.74, 0.95])
    def over(im, zb, cb, m, k):
        al = np.clip(cb[..., 0] * k, 0, 1) * m; im = im * (1 - al[..., None]) + tint * al[..., None]; return np.clip(im + (cb[..., 1] * k * m)[..., None], 0, 1)
    on = lambda zb: zb > -1e8
    for zb, cb in lay:
        im = over(im, zb, cb, on(zb) & (~him | (zb < z)), 0.55 if zb is lay[0][0] else 0.9)
    im = np.where(him[..., None], a, im)
    for zb, cb in lay:
        im = over(im, zb, cb, on(zb) & him & (zb >= z), 0.55 if zb is lay[0][0] else 0.9)
    return im[:h * ss, :w * ss].reshape(h, ss, w, ss, 3).mean((1, 3))


def draw_one(a):
    from PIL import Image, ImageDraw, ImageFont
    from cpu_view import Figure
    st, page, crop = a; x0, y0, x1, y1 = crop; bg = np.asarray(Image.open(page).convert('RGB').crop(crop), float) / 255
    im = Image.fromarray((picture(Figure(), st, bg, 2, x0, y0) * 255 + 0.5).astype(np.uint8)); ImageDraw.Draw(im).text((10, 6), st['name'], fill=(255, 230, 120), font=ImageFont.load_default(size=26)); return im


if __name__ == '__main__':
    from concurrent.futures import ProcessPoolExecutor
    J = int(os.environ.get('JOBS', 5))
    if sys.argv[1] == '--draw':
        from PIL import Image
        ks = json.load(open(sys.argv[2]))['keys']; crop = (700, 60, 1300, 730)
        with ProcessPoolExecutor(J) as ex:
            ims = list(ex.map(draw_one, [(k, sys.argv[3], crop) for k in ks]))
        w, h = ims[0].size; n = min(len(ims), int(os.environ.get('COLS', 5))); sh = Image.new('RGB', (n * w, -(-len(ims) // n) * h))
        for i, im in enumerate(ims):
            sh.paste(im, (i % n * w, i // n * h))
        sh.save(sys.argv[4], quality=90); print(sh.size); sys.exit()
    out = sys.argv[1]; names = sys.argv[2].split(',') if len(sys.argv) > 2 else list(KEYS)
    done = {k['name']: k for k in json.load(open(out))['keys']} if os.path.exists(out) else {}
    skin()                                              # (its hand's mesh made once, before the others want it)
    with ProcessPoolExecutor(J) as ex:
        for st, rep in ex.map(one, names):
            done[st['name']] = st; print(rep, flush=True)
    json.dump(dict(keys=[done[n] for n in KEYS if n in done]), open(out, 'w'))
