"""Key poses for the Work section's collection: he goes round the jars as one
goes round a museum, hands behind his back, and has something of his own to do
at each: he reads the claims file with a fingertip on the glass, leans on the
courier's jar as one waits for a parcel, cups his hands to see into Mars...
The shelf's three small jars come up to his shoulder: those he bends over.

usage: python solve_shelf.py <out.json> [name,name]   (OPENBLAS_NUM_THREADS=1)"""
import os, sys, json, math, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import shelf_rig as X  # noqa: E402
import solve_toolkit as S  # noqa: E402  (its faces)
from shelf_rig import B, ZS  # noqa: E402
from eye_aim import gaze_point  # noqa: E402

p = math.radians(X.PITCH); D = X.FRAME / 2 / math.tan(math.radians(X.FOV / 2)) * X.K
CAM = [0.0, -D * math.cos(p), ZS + X.MID * X.K + D * math.sin(p)]
EASE = dict(close=1.0, smile_L=0.60, smile_R=0.45, cheek_L=0.3, cheek_R=0.25, squint_L=0.12, squint_R=0.10, brow_up_L=0.20, brow_up_R=0.30, brow_joy_L=0.6, brow_joy_R=0.6, brow_in=-0.25)
KEEN = dict(close=1.0, smile_L=0.50, smile_R=0.40, cheek_L=0.3, cheek_R=0.3, squint_L=0.25, squint_R=0.25, brow_up_L=0.45, brow_up_R=0.55, brow_joy_L=0.6, brow_joy_R=0.6, brow_in=0.05)
SEEN = dict(close=1.0, smile_L=0.75, smile_R=0.60, cheek_L=0.45, cheek_R=0.4, squint_L=0.1, squint_R=0.1, brow_up_L=0.95, brow_up_R=0.85, brow_joy_L=0.8, brow_joy_R=0.75, brow_in=-0.2)      # caught
WEIGH = dict(close=1.0, smile_L=0.45, smile_R=0.10, cheek_L=0.25, cheek_R=0.1, squint_L=0.30, squint_R=0.10, brow_up_L=0.10, brow_up_R=0.75, brow_joy_L=0.3, brow_joy_R=0.6, brow_in=0.15)      # is it?
plant = lambda x, y, az, h=0.0, w=20.0: ('plant', (x, y), az, h, w)
BEHIND = dict(L=(0.03, 0.62, 0.16, -0.18), R=(0.03, 0.76, 0.06, -0.15)); BACK = dict(L=dict(L=(-0.02, 0.54, 0.16, -0.10)), R=dict(R=(0.02, 0.54, 0.16, -0.10)))      # both hands; one alone
BIG, PITCH, PITCH3, PITCH4 = X.K, 2 * X.GAP, 383 / 425 * X.FRAME * X.K, 306 / 425 * X.FRAME * X.K      # how far apart the jars are: in a row, the third row's last two, the last row's
WARM = S.F_WARM; WAIST = dict(L=('waist', (0.64, -0.06, -2.16)), R=('waist', (-0.64, -0.06, -2.16)))
BASE = dict(word=0.0, f=0, blink=0.04, face=EASE, hand_L='open', hand_R='fist', behind=BEHIND, reg=1.0)


def at_jar(side, dist, k=BIG, pitch=PITCH):
    """The jars beside him: the one he is at on screen left (-1) or right (+1), and the one behind him."""
    return [(side * dist, k)] + ([(-side * (pitch - dist), BIG if pitch != PITCH4 else X.SMALL)] if pitch else [])


# How he stands: three quarters to you, his weight on the near leg (straight), the far foot a little ahead of it and that knee easy, his back
# long and his chest open. What he does at a jar he does with the arm on the far side of him, so that he stays open to you.
TO_L, TO_R = dict(L=plant(0.22, -0.50, -14), R=plant(-0.66, -0.20, -52)), dict(R=plant(-0.22, -0.50, 14), L=plant(0.66, -0.20, 52))
LONG = {'chest.x': (-5.0, 2.0), 'spine.x': (-2.0, 1.0)}; EASY = lambda s, x=-24.0: dict(LONG, **{f'shin.{s}.x': (x, 2.0), f'shin.{dict(L="R", R="L")[s]}.x': (-12.0, 3.0)})
LOOK_L = dict(BASE, feet=TO_L, pelvis=(0.06, 0.03, 1.455), hips_az=-34, chest_az=-40, torso=(-8, 3), shoulders=0.03, w=0.74, head=(-46, -6, 5), eyes=(-6, -12), face=KEEN, bias=EASY('R'))
LOOK_R = dict(BASE, feet=TO_R, pelvis=(-0.06, 0.03, 1.455), hips_az=34, chest_az=40, torso=(8, 3), shoulders=-0.03, w=0.26, head=(46, -6, -5), eyes=(6, -12), face=KEEN, bias=EASY('L'))
IN_L, IN_R = dict(L=plant(0.30, -0.42, -18, 0.05), R=plant(-0.62, -0.26, -46)), dict(R=plant(-0.30, -0.42, 18, 0.05), L=plant(0.62, -0.26, 46))      # gone up to it: his weight on the far foot, the near heel just up
AT_L = dict(LOOK_L, feet=IN_L, pelvis=(-0.10, 0.04, 1.445), torso=(-14, 5), w=0.30, bias=EASY('L', -20.0)); AT_R = dict(LOOK_R, feet=IN_R, pelvis=(0.10, 0.04, 1.445), torso=(14, 5), w=0.70, bias=EASY('R', -20.0))
K_ = [
    # at ease, his weight on his left foot; looking in, to either side
    dict(BASE, name='stand', feet=dict(R=plant(-0.46, -0.46, -26), L=plant(0.30, -0.38, 10)), pelvis=(0.08, 0.04, 1.455), hips_az=-8, chest_az=0, torso=(-2, 0), shoulders=0.04, w=0.74, head=(0, 6, 4), eyes='cam', face=WARM, bias=EASY('R', -20.0)),
    dict(LOOK_L, name='left'), dict(LOOK_R, name='right'),
    # the claims file: he reads it line by line, a fingertip on the glass, the other hand at his back
    dict(AT_L, name='claims-workbench', jars=at_jar(-1, 3.10), torso=(-13, 4), behind=BACK['L'], hand_R='point', touch=dict(R=('point', 14, 0.62, (0.30, -0.35, -0.90), (-0.95, -0.10, 0.10), 8.0)), head=(-46, -7, 8), eyes=(-5, -10)),
    # the fitness test: his own back, long and straight, his hands on his waist
    dict(BASE, name='athletevision', jars=at_jar(1, 3.43), feet=dict(R=plant(-0.50, -0.40, -6), L=plant(0.50, -0.24, 44)), pelvis=(0.0, 0.05, 1.45), hips_az=20, chest_az=16, torso=(0, -5), shoulders=0.0, w=0.5, head=(36, 3, -4), eyes=(8, -12), face=WEIGH, behind={}, hand_L='fist', hands=WAIST, bias={'chest.x': (-7.0, 2.0)}),
    # the flood reports: is it raining out here too?
    dict(BASE, name='neernaadi', **{'from': [{'twist.R': t, 'ua_z.R': z} for t in (110.0, -110.0) for z in (0.0, 40.0, -40.0)]}, jars=at_jar(1, 3.43), feet=dict(R=plant(-0.26, -0.50, 12), L=plant(0.46, -0.26, 44)), pelvis=(-0.04, 0.04, 1.465, 8.0), hips_az=24, chest_az=20, torso=(-1, -3), shoulders=-0.04, w=0.5, head=(30, 18, -7), eyes=(4, 10), face=SEEN, behind=BACK['L'], hand_R='open', hands=dict(R=('at', (0.10, -1.36, ZS + 2.34), (0.0, -0.10, 1.0), (0.35, -0.94, 0.10), 8.0)), bias={'shin.R.x': (-6.0, 3.0), 'shin.L.x': (-18.0, 3.0)}),
    # Mars: a hand on the glass and his nose nearly to it, the other on his far hip, his back leg long
    dict(AT_L, name='mission-builder-3d', jars=at_jar(-1, 2.85), feet=dict(R=plant(-0.74, -0.26, -54), L=plant(0.26, -0.36, -36, 0.13)), pelvis=(-0.22, 0.10, 1.42), hips_az=-42, chest_az=-46, torso=(-19, 6), w=0.10, head=(-50, -5, 3), eyes=(0, -10), behind={}, hand_L='rub', hand_R='fist', hands=dict(R=WAIST['R']), headgap=0.14, bias={'chest.x': (-4.0, 2.0), 'shin.L.x': (-20.0, 2.0), 'neck.x': (6.0, 1.5)},
         touch=dict(L=('rub', 46, 0.60, (-0.65, 0.75, 0.0), (-0.45, -0.05, 0.90), 8.0))),
    # the courier: leaning on it, straight from his heel to his shoulder, ankles crossed, till the parcel comes
    dict(BASE, name='courier', jars=at_jar(-1, 2.85), feet=dict(L=plant(0.44, -0.36, 10), R=plant(0.68, -0.76, 18, 0.26)), pelvis=(0.12, 0.06, 1.43, 8.0), hips_az=-6, chest_az=-14, torso=(-16, 0), shoulders=-0.06, w=1.0, wcom=0.0, head=(-30, -4, 4), eyes=(-8, -12), face=EASE, behind={}, hand_L='fist', hand_R='rub',
         hands=dict(L=WAIST['L']), touch=dict(R=('rub', 4, 0.84, (-0.85, 0.0, -0.50), (-0.45, -0.35, 0.82), 14.0)), wknee=0.2, bias=LONG),
    # the attendance door: present
    dict(BASE, name='attendance', jars=at_jar(1, 3.43), feet=dict(R=plant(-0.30, -0.48, 10), L=plant(0.40, -0.24, 40)), pelvis=(0.02, 0.04, 1.47, 8.0), hips_az=22, chest_az=24, torso=(0, -3), shoulders=0.16, w=0.5, head=(36, 5, -5), eyes=(4, -6), face=WARM, behind=BACK['R'], hand_L='open', hand_R='fist', hands=dict(L=('at', (1.08, -0.06, ZS + 3.86), (0.70, -0.70, 0.0), (0.04, 0.0, 1.0), 8.0)), bias=LONG),
    # the tracker: a knuckle on the glass, and it rings
    dict(AT_L, name='indoor-tracking', jars=at_jar(-1, 3.40), torso=(-15, 4), behind=BACK['L'], hand_R='knock', head=(-48, -2, 4), eyes=(-8, -6), touch=dict(R=('knock', 12, 0.68, (-0.10, -0.30, -0.95), (-0.95, -0.25, 0.10), 10.0))),
    # the security camera: not me
    dict(BASE, name='observex', jars=at_jar(1, 3.43, pitch=PITCH), feet=dict(L=plant(0.46, -0.16, 42), R=plant(-0.40, -0.42, 4, 0.04)), pelvis=(-0.06, 0.12, 1.45, 5.0), hips_az=24, chest_az=22, torso=(-9, -5), shoulders=0.0, w=0.40, bias={'shin.L.x': (-8.0, 2.0), 'shin.R.x': (-16.0, 2.0)}, head=(40, 2, 7), eyes=(4, -8), face=SEEN, behind={}, hand_L='open', hand_R='open',
         hands=dict(R=('at', (-0.26, -1.16, ZS + 2.50), (0.62, -0.78, 0.10), (-0.22, -0.10, 0.95), 8.0), L=('at', (0.98, -0.60, ZS + 2.50), (0.80, -0.58, 0.10), (0.26, 0.05, 0.95), 8.0))),
    # the cleaning shop, a small one: a hand on its top, he polishes the glass
    dict(AT_R, name='kps-cleano', jars=at_jar(1, 2.31, X.SMALL, PITCH3), feet=dict(R=plant(-0.14, -0.48, 22, 0.04), L=plant(0.66, -0.24, 48)), pelvis=(0.20, 0.06, 1.445, 6.0), torso=(10, 8), head=(42, -8, -8), eyes=(2, -12), behind={}, hand_L='rub', hand_R='rub', face=KEEN,
         touch=dict(R=('rub', 48, 0.74, (0.55, 0.65, -0.50), (0.55, -0.25, 0.80), 8.0), L=('rub', -20, 0.96, (0.30, -0.05, -0.95), (0.92, -0.25, 0.25), 8.0))),
    # the deepfake, a small one: is his own jaw his?
    dict(AT_L, name='adraf', jars=at_jar(-1, 2.20, X.SMALL, PITCH4), torso=(-10, 4), head=(-36, -4, -9), eyes=(-10, -14), behind={}, hand_L='fist', hand_R='rub', face=WEIGH,
         hands=dict(L=('chin', (0.10, -0.86, -1.22))), touch=dict(R=('rub', -6, 0.95, (-0.30, 0.0, -0.95), (-0.92, -0.15, 0.25), 8.0))),
    # the air drawing, a small one: his own fingertip draws on the glass
    dict(AT_L, name='airdraw', jars=at_jar(-1, 2.553, X.SMALL, None), torso=(-16, 8), head=(-44, -9, 8), eyes=(-6, -12), behind=BACK['L'], hand_R='point', touch=dict(R=('point', 34, 0.72, (0.45, -0.20, -0.85), (-0.80, 0.10, -0.40), 8.0))),
]
KEYS = {k['name']: k for k in K_}


def state(k, v):
    rot, loc = X.unpack(v)
    rot = {b: tuple(float(c) for c in e) for b, e in rot.items()}; loc = {b: tuple(float(c) for c in e) for b, e in loc.items()}
    g = CAM if isinstance(k['eyes'], str) else gaze_point(rot, loc, *k['eyes'])
    return dict(name=k['name'], f=k['f'], rot=rot, loc=loc, gaze_at=[float(c) for c in g], blink=k['blink'], face=k['face'], hand_R=k['hand_R'], hand_L=k['hand_L'], jars=X.JARS, v=[float(c) for c in v])


def start(k):
    v = B.NEUTRAL.copy(); v[B.IDX['root.z']] = k['hips_az']
    for s in 'LR':
        v[B.IDX[f'shin.{s}.x']], v[B.IDX[f'thigh.{s}.x']] = -14.0, 8.0
        if s in k.get('behind', {}):                    # the arms drawn back, the elbows bent and out
            o = 1.0 if s == 'L' else -1.0
            v[B.IDX[f'ua_x.{s}']], v[B.IDX[f'ua_y.{s}']], v[B.IDX[f'ua_z.{s}']], v[B.IDX[f'fa_x.{s}']] = -38.0, -40.0 * o, 0.0, 62.0
        else:
            v[B.IDX[f'ua_x.{s}']], v[B.IDX[f'fa_x.{s}']] = 45.0, 80.0
    j = B.joints_posed(B.pose(*B.unpack(v))); want = np.array([k['pelvis'][0], k['pelvis'][1], ZS + k['pelvis'][2]])
    for c, d in zip('xyz', B.REST['root'][:3, :3].T @ (want - j['pelvis'])):
        v[B.IDX[f'root@.{c}']] += d
    return v


def one(nm):
    k = dict(KEYS[nm]); t = time.time(); X.JARS = k.get('jars', [(-X.GAP, X.K), (X.GAP, X.K)]); jar = X.JARS[0]; T = {}
    for o, (kind, az, h, palm, fing, w) in k.get('touch', {}).items():
        if az == 'knob':
            p, n = np.array([jar[0], 0, ZS + jar[1] * (X.KNOB[1] + X.KNOB[0])]), np.array([0, 0, 1.0])
        else:
            p, n = X.glass(jar, az, h)
        T[o] = (kind, p, n, palm, fing, w)
    k['touch'] = T
    best = None
    for more in k.get('from', [{}]):                    # (a forearm can be turned either way round)
        v = start(k)
        for n, x in more.items():
            v[B.IDX[n]] = x
        q = X.solve(k, v, n=int(os.environ.get('N', 30)), tries=int(os.environ.get('TRIES', 0))); best = q if best is None or q.cost < best.cost else best
    q = best
    return state(k, q.x), f"{nm:11s} cost {q.cost:.2f} {time.time() - t:.0f}s {X.report(q.x, k)}"


if __name__ == '__main__':
    from concurrent.futures import ProcessPoolExecutor
    out = sys.argv[1]; names = sys.argv[2].split(',') if len(sys.argv) > 2 else list(KEYS)
    done = {k['name']: k for k in json.load(open(out))['keys']} if os.path.exists(out) else {}
    with ProcessPoolExecutor(int(os.environ.get('JOBS', 4))) as ex:
        for st, rep in ex.map(one, names):
            done[st['name']] = st; print(rep, flush=True)
    json.dump(dict(keys=[done[n] for n in KEYS if n in done]), open(out, 'w'))
