"""Key poses for the Experience section: on the line of the role he is in, a mug
in his right hand, his left on the line. At ease and grown up: no swinging legs.

usage: python solve_exp.py <out.json> <name>[,name] [--tries 2] [--from keys.json:name]"""
import os, sys, json, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import exp_rig as X  # noqa: E402
import solve_toolkit as S  # noqa: E402  (its faces)
from eye_aim import gaze_point  # noqa: E402

CAM = [0.0, -17.4, X.ZS + 0.6]
EASE = dict(close=1.0, smile_L=0.60, smile_R=0.45, cheek_L=0.3, cheek_R=0.25, squint_L=0.12, squint_R=0.10, brow_up_L=0.20, brow_up_R=0.30, brow_joy_L=0.6, brow_joy_R=0.6, brow_in=-0.25)
BASE = dict(hand_R='mug', hand_L='drape', f=0, blink=0.04, face=EASE)
U = lambda *a: tuple(a)
HOLD_ON = dict(close=1.0, smile_L=0.35, smile_R=0.15, cheek_L=0.3, cheek_R=0.2, squint_L=0.0, squint_R=0.0, brow_up_L=0.75, brow_up_R=0.85, brow_joy_L=0.6, brow_joy_R=0.6, brow_in=-0.1)
SEAT = dict(az=-36, pelvis=(0.0, 0.10, 0.22), hips_az=-36, shins=0.40, feet=0.2, hands=dict(L=('line', 0.86, 1)))
SIP = dict(close=1.0, smile_L=0.10, smile_R=0.10, cheek_L=0.25, cheek_R=0.25, squint_L=0.2, squint_R=0.2, brow_up_L=0.35, brow_up_R=0.40, brow_joy_L=0.8, brow_joy_R=0.8, brow_in=-0.1)
CROSS = {
    # his near ankle over the far one
    'over': dict(L=('hang', U(-0.40, -1.0, 0.0), U(-0.25, 0.45, -1.0), U(-0.40, -0.7, -0.55)), R=('hang', U(-0.70, -0.80, 0.10), U(0.75, -0.35, -0.80), U(0.20, -0.9, -0.1))),
    # one knee over the other
    'knee': dict(L=('hang', U(-0.50, -1.0, -0.05), U(-0.05, 0.15, -1.0), U(-0.45, -0.8, -0.35)), R=('hang', U(0.0, -0.95, 0.35), U(0.35, -0.35, -0.85), U(0.15, -0.9, -0.2))),
    # the far foot simply a little in front of the other
    'apart': dict(L=('hang', U(-0.15, -1.0, 0.0), U(0.10, 0.10, -1.0), U(-0.20, -0.9, -0.3)), R=('hang', U(-0.85, -0.75, 0.05), U(-0.20, -0.20, -1.0), U(-0.55, -0.8, -0.15))),
}
SEAT['legs'] = CROSS[os.environ.get('LEGS', 'knee')]
KEYS = {k['name']: k for k in [
    # to the viewer, turned to the roles on his right; ankles crossed
    dict(BASE, name='front', az=-22, pelvis=(0.0, 0.10, 0.28), hips_az=-22, chest_az=-20, torso=(2, 4), head=(-16, -8, 3), shoulders=-0.02, com_y=-0.02, shins=0.22, feet=0.20,
         legs=dict(L=('hang', U(-0.25, -1.0, 0.05), U(-0.30, 0.0, -1.0), U(-0.45, -0.8, -0.35)), R=('hang', U(-0.45, -1.0, 0.05), U(0.10, -0.12, -1.0), U(-0.30, -0.8, -0.35))),
         hands=dict(L=('line', 0.92, 1)), mug=((-0.52, -0.62, 0.95), (0.9, 0.2, 0.0)), eyes=(-6, -8)),
    # along the line, his near leg hanging, the far one up on it, the mug on that knee
    dict(BASE, name='side', az=-72, pelvis=(0.0, 0.02, 0.28), hips_az=-72, chest_az=-58, torso=(8, 2), head=(-40, -10, 4), shoulders=0.02, shins=0.30, feet=0.24,
         legs=dict(L=('hang', U(-0.75, -0.65, -0.05), U(-0.10, 0.0, -1.0), U(-0.75, -0.55, -0.35)), R=('on', U(-0.85, 0.15, 0.50), -0.95, -88, 0.02)),
         hands=dict(L=('line', 0.72, 1)), mug=((-1.02, -0.30, 1.12), (0.3, -0.9, 0.0)), eyes=(-8, -10)),
    # three quarters, one ankle over the other knee
    dict(BASE, name='cross', az=-34, pelvis=(0.0, 0.10, 0.28), hips_az=-34, chest_az=-26, torso=(4, 3), head=(-20, -8, 3), shoulders=-0.02, shins=0.22, feet=0.2,
         legs=dict(L=('hang', U(-0.45, -1.0, 0.05), U(-0.05, 0.0, -1.0), U(-0.45, -0.8, -0.3)), R=('hang', U(-0.75, -0.75, 0.22), U(0.75, -0.35, -0.42), U(0.2, -0.9, 0.1))),
         hands=dict(L=('line', 0.88, 1)), mug=((-0.62, -0.55, 1.0), (0.9, 0.1, 0.0)), eyes=(-6, -8)),
    # --- the section's own: from 'cross', the seat, the legs and the left hand the same in all of them
    dict(BASE, name='rest', **SEAT, torso=(5, 3), chest_az=-28, head=(-30, -12, 4), mug=((-0.46, -0.74, 0.98), (1.0, -0.06, 0.0)), eyes=(-8, -8)),
    dict(BASE, name='you', **SEAT, torso=(3, 3), chest_az=-22, head=(-4, 0, 4), mug=((-0.46, -0.74, 0.98), (1.0, -0.06, 0.0)), eyes='cam', face=S.F_WARM),
    dict(BASE, name='cheers', **SEAT, torso=(1, 4), chest_az=-18, head=(-5, 1, 7), mug=((-0.74, -0.84, 1.42), (1.0, -0.12, 0.0)), eyes='cam', face=S.F_WARM, shoulders=0.05, blink=0.0),
    # the line has dropped under him, or thrown him up: the mug stays where it was
    dict(BASE, name='down', **SEAT, torso=(10, 8), chest_az=-30, head=(-32, -2, 10), mug=((-0.58, -0.80, 1.44), (1.0, -0.06, 0.0)), eyes=(-8, -3), face=HOLD_ON, shoulders=0.16, blink=0.0),
    dict(BASE, name='up', **SEAT, torso=(0, 0), chest_az=-26, head=(-26, -26, 0), mug=((-0.50, -0.78, 0.70), (1.0, -0.06, 0.0)), eyes=(-6, -16), face=HOLD_ON, shoulders=-0.10, blink=0.0),
    # a sip: the mug on its way up, clear of his chin; its rim at his lip; tipped, his head back a little
    dict(BASE, name='near', **SEAT, torso=(4, 2), chest_az=-24, head=(-16, -7, 3), mug=((-0.30, -1.16, 1.50), (1.0, 0.10, 0.0)), eyes=(-2, -18), face=SIP, shoulders=0.02, blink=0.25),
    dict(BASE, name='mouth', **SEAT, torso=(3, 1), chest_az=-22, head=(-12, -5, 2), mug=((-0.12, -1.10, 1.80), (1.0, 0.25, 0.0)), lips=14, eyes=(-1, -14), face=SIP, shoulders=0.04, blink=0.35),
    dict(BASE, name='drink', **SEAT, torso=(2, -2), chest_az=-22, head=(-10, 7, 2), mug=((-0.12, -1.10, 1.90), (1.0, 0.25, 0.0)), lips=44, eyes=(0, -8), face=SIP, shoulders=0.06, blink=0.85),
]}


def state(k, v):
    rot, loc = X.unpack(v)
    rot = {b: tuple(float(c) for c in e) for b, e in rot.items()}
    loc = {b: tuple(float(c) for c in e) for b, e in loc.items()}
    g = CAM if isinstance(k['eyes'], str) else gaze_point(rot, loc, *k['eyes'])
    return dict(name=k['name'], f=k['f'], rot=rot, loc=loc, gaze_at=[float(c) for c in g], blink=k['blink'], face=k['face'], hand_R=k['hand_R'], hand_L=k['hand_L'], v=[float(c) for c in v])


if __name__ == '__main__':
    a = sys.argv[1:]
    opt = lambda n, d: a[a.index(n) + 1] if n in a else d
    tries, start = int(opt('--tries', 1)), opt('--from', None)
    done = {k['name']: k for k in json.load(open(a[0]))['keys']} if os.path.exists(a[0]) else {}
    for nm in a[1].split(','):
        k = KEYS[nm]; t = time.time()
        if start:
            f, q = start.rsplit(':', 1); x0 = np.array({z['name']: z for z in json.load(open(f))['keys']}[q]['v'])
        else:
            x0 = X.sitting(k['az'])
        k = dict(k, lock='--lock' in a)
        q = X.solve(k, x0, n=int(os.environ.get('N', 40)), tries=tries)
        print(f"{nm:8s} cost {q.cost:.2f} {time.time() - t:.0f}s {X.report(q.x, k)}", flush=True)
        done[nm] = state(k, q.x)
        json.dump(dict(keys=list(done.values())), open(a[0], 'w'))
