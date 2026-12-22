"""The Work act, "Counted by his own system": its key poses.

He leans on the brick building over his own store. Someone walks in and the
counter ticks. He looks at you (watch this), leans over the entrance, and two
of his fingers stroll in past the counting line like a tiny person: counted,
one giant visitor. The little person dances on the line (a naive counter
races, the real one stays at 1), he looks up at you, delighted: it works. It
strolls out again backwards, and he is back at the idle's hub, so any bout can
follow.

2026-12-16: the user asked for joyful play in his face and body and chose
"delighted" (warm, open, small movements) with the walking fingers, over the
first version's wagging finger and lowered, frowning head. So the head stays
up, the eyes do the looking down, and the brows use brow_joy (face.py).

Where his hand plays (checked on the page): the line lies behind the doorway's
header from this camera, so feet under about 1.2 m are hidden; they walk at
1.66 m over the floor, over the line's near half (further out his arm is
straight and the hand cannot hang). The shop front's beam (x 3.2 to 3.45, top
at 1.74 m) is in the way outside the line, so the little person uses it: it
lands on the beam, hops down and walks in, and hops back up to leave. The elbow goes out to his right
so the arm stays clear of the entrance's own camera (a dome at x 3.06,
z -0.10, which turns to look at him).
His right foot takes a side step nobody sees (behind the store); the left leg
trails out behind him.

usage: python solve_work_act.py [out.json] [names]     -> work_act_keys.json
"""
import os, sys, json
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import work_act_rig as W  # noqa: E402
import solve_work_idle as SI  # noqa: E402
import clips as CL  # noqa: E402
from eye_aim import gaze_point  # noqa: E402

LINE_X, AT_Z, AT_H = 2.85, -0.15, 1.66                 # store metres: the line, where along it, how high


def at(dx, h=AT_H, z=AT_Z):
    """The fingertip dx metres outside (+) or inside (-) the line."""
    return np.array(CL.work_pt((LINE_X + dx, h, z)))


BEAM = 0.11                                            # the shop front's beam over AT_H
ROOF_L = (-0.40, -0.85)                                # where the left hand props him
LEAN_FEET = dict(L=('air', (0.30, 0.68, -3.62), 1.5), R=('step', (-0.55, -0.05), 0.12))
REST = dict(CL.REST_FACE)
F_NOTICE = dict(REST, brow_up_L=0.65, brow_up_R=0.60, brow_joy_L=0.6, brow_joy_R=0.5, smile_L=0.8, smile_R=0.5, cheek_L=0.45, cheek_R=0.3)
# watch this: one brow up, the smile to that side
F_WATCH = dict(close=0.55, smile_L=1.15, smile_R=0.60, cheek_L=0.9, cheek_R=0.6, squint_L=0.55, squint_R=0.25, brow_joy_L=0.45, brow_joy_R=1.1,
               brow_up_L=0.1, brow_up_R=0.9, jaw=0.12)
F_SOFT = dict(close=0.35, smile_L=0.95, smile_R=0.85, cheek_L=0.8, cheek_R=0.75, squint_L=0.60, squint_R=0.55, brow_joy_L=1.15, brow_joy_R=1.05,
              brow_up_L=0.25, brow_up_R=0.25, jaw=0.15)
F_JOY = dict(CL.BIG_GRIN, brow_joy_L=0.9, brow_joy_R=0.8, brow_up_L=0.3, brow_up_R=0.3, squint_L=0.7, squint_R=0.65, smile_L=1.05, smile_R=0.95, jaw=0.5)
F_COUNTED = dict(F_JOY, brow_up_L=1.05, brow_up_R=0.95, brow_joy_L=1.1, brow_joy_R=1.0, squint_L=0.25, squint_R=0.2, jaw=0.75, smile_L=0.9, smile_R=0.8)
F_YOU = dict(F_JOY, brow_up_L=0.9, brow_up_R=0.85, brow_joy_L=1.0, brow_joy_R=0.95, squint_L=0.45, squint_R=0.40, jaw=0.6)      # eyes open: half shut and looking up at you reads sly
F_SMIRK = dict(REST, smile_L=1.05, smile_R=0.75, cheek_L=0.8, cheek_R=0.6, squint_L=0.45, squint_R=0.35, brow_joy_L=0.6, brow_joy_R=0.6, brow_up_R=0.35)

LEG = W.LEG


# Its legs tip toward the viewer: the page looks down 36 degrees, so they show
# at full length this way, and his arm reaches (straight down it does not).
HANG = np.array([0.0, -0.60, -0.80])


def hips(dx, h=AT_H, z=AT_Z):
    """The little person's hips when its feet are dx metres outside the line."""
    return at(dx, h, z) - 0.96 * LEG * HANG


def play(dx, **kw):
    """The hand hanging as a walking person: palm behind it, facing in."""
    return dict(LEAN, hip=hips(dx, **kw), fing=HANG, palm=(1.0, 0.0, 0.0), wpalm=1.5, wfing=2.0)


PELVIS = (-1.06, 0.34, -2.76)                          # his hips come round the building's corner with the step
LEAN = dict(hand_R='w00', rest_L=ROOF_L, fingers_L=-25.0, feet=LEAN_FEET, reg=0.5,
            at={'pelvis': (PELVIS, 2.0)}, bias={'fa_x.R': (48, 0.4), 'chest.x': (2.0, 0.8), 'spine.x': (4.0, 0.5)})

# name, frame, what must hold, eyes in the head (az, pitch), lids, face
KEYS = [
    dict(name='lift', f=61, hand_R='fist', tip=(-0.62, -0.66, W.TOP + 0.42), dir=(-0.55, -0.55, -0.35), wdir=0.5,
         rest_L=(-0.20, -0.80), fingers_L=-35.0, feet=dict(L=('pin',), R=('step', (-0.25, 0.0), 0.06)), reg=0.7,
         head=(-10, -4, -5), eyes=(-12, -12), blink=0.18, face=F_SOFT),
    dict(LEAN, name='over the wall', f=71, hip=at(0.10, 2.95, -0.55), fing=(0.0, -0.72, -0.68), palm=(0.8, 0.5, -0.2), wpalm=0.7, wfing=1.2,
         head=(-6, -3, -6), eyes=(-8, -12), blink=0.2, face=F_SOFT),
    dict(play(0.0), name='dance', f=121, head=(-5, -3, 3), eyes=(-12, -12), blink=0.14, face=F_JOY),
    dict(play(0.45, h=AT_H + BEAM), name='out side', f=82, head=(0, -2, -6), eyes=(-8, -12), blink=0.14, face=F_SOFT),
    dict(play(-0.24), name='in side', f=106, head=(-8, -1, 6), eyes=(-13, -12), blink=0.0, face=F_COUNTED),
    dict(play(0.0), name='look, it works', f=162, head=(16, 8, 8), eyes='cam', blink=0.0, face=F_YOU, rise=0.04),
]


def state(name, f, rot, loc, eyes, blink, face, hand_R, hand_L='fist', **kw):
    rot = {b: tuple(float(c) for c in e) for b, e in rot.items()}
    loc = {b: tuple(float(c) for c in e) for b, e in loc.items()}
    g = [float(c) for c in SI.CAMERA] if isinstance(eyes, str) else gaze_point(rot, loc, *eyes)
    return dict(name=name, f=f, rot=rot, loc=loc, gaze_at=g, blink=blink, face=face, hand_R=hand_R, hand_L=hand_L, **kw)


def hub_state(name, f, eyes, face, blink=0.15, **st):
    """A pose of the idle's own kind: hands where they lie on the roof."""
    s = dict(breath=0.0); s.update(st)
    rot = SI.body(s)
    rot = SI.K.arm_unpack(SI.solve_arms(rot, SI.X0.copy(), 0.8 * s['breath']), rot)
    return state(name, f, rot, W.L0, eyes, blink, face, 'open')


def finish(k, x):
    rot, loc = W.unpack(x)
    P = W.pose(rot, loc)                                         # a raised heel: the toes stay flat on the floor
    rot.update({f'toe.{s}': (W.A.toe_bend(P, s), 0.0, 0.0) for s in 'LR' if k['feet'][s][0] in ('step', 'ball')})
    print(f"{k['name']:15s} {W.report(x, k)}", flush=True)
    return state(k['name'], k['f'], rot, loc, k['eyes'], k['blink'], k['face'], k['hand_R'])


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, 'work_act_keys.json')
    keys = [hub_state('hub', 0, (-18, -6), REST, 0.20),
            hub_state('ready', 29, (-10, -9), F_NOTICE, 0.08, breath=0.2, door=1.0, fwd=4.5, side=3.5, head=(0.0, 0.0, 3.0)),
            hub_state('notice', 14, (-10, -9), F_NOTICE, 0.08, breath=1.2, door=1.0, fwd=2.0, head=(-2.0, 0.0, 2.0)),
            hub_state('watch this', 34, 'cam', F_WATCH, 0.08, you=1.0, breath=1.3, fwd=1.5, side=-2.0, head=(-1.0, 4.0, -7.0))]
    x, base, planted, came, way = W.HUB, None, None, None, []
    # the arm comes in over the top: each solve starts from the one before
    for k in KEYS:
        if k['name'] == 'over the wall':                       # from the roof, up and over, led by the fingertip
            led = {a: b for a, b in k.items() if a not in ('hip', 'fing', 'palm')}
            for q in (np.array([-0.95, -0.9, W.TOP + 0.35]), at(0.10, 2.75, -0.45)):
                x = W.solve(dict(led, tip=q, dir=(0.0, -0.75, -0.55), wdir=1.0), x, n=60).x
        # over the line he is one pose: the others grow out of it, so only the
        # arm and the head move between them
        if k.get('rise') and base is not None:                   # his shoulders come up with it
            j = W.joints_posed(W.pose(*W.unpack(base)))
            k = dict(k, at=dict(k['at'], **{f'shoulder.{s}': (j[f'shoulder.{s}'] + np.array([0.0, 0.0, k['rise']]), 5.0) for s in 'LR'}))
        if base is None:
            q = W.solve(k, x, n=80)
        else:                                                    # a solve can stop against the doorway: several ways in, the best kept
            k2 = dict(k, reg=2.0, hold_L=planted)
            q = min((W.solve(k2, y, ref=base, n=60) for y in (base, x, came)), key=lambda a: a.cost)
        x = q.x
        if k['name'] == 'dance':
            base = x.copy()
            planted = W.hand_pts(W.pose(*W.unpack(x)), 'L')
        if k['name'] == 'over the wall':
            came = x.copy()
        way.append((k, x))
        if planted is None:
            continue
        # the left hand plants once: the two poses on the way take its place too
        todo = [(a, W.solve(dict(a, hold_L=planted), y, n=80).x) for a, y in way[:-1]] + [(k, x)]
        way = []
        for k, x in todo:
            keys.append(finish(k, x))
    keys.append(hub_state('home, smirk', 230, 'cam', F_SMIRK, 0.16, you=0.75, breath=0.4, head=(0.0, 0.0, 3.0)))
    for k in keys:
        print(f"{k['name']:15s} skin through (cm):", W.skin_check(k) or 'nothing', flush=True)
    json.dump(dict(fps=24, keys=keys), open(out, 'w'))
    print('wrote', out, [k['name'] for k in keys])


if __name__ == '__main__':
    main()
