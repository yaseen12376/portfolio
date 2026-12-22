"""The About act, "He sets 'system' straight": its key poses.

The word "system," has slipped in the headline "I build the whole system, not
just the model.": it hangs from its "s", its right end down. He has been
looking it over, head tilted as far as the word. "One moment": a finger up to
you. He steps to its loose end, gets both hands under it, and heaves. It sticks
halfway; he strains; it slips; he goes again and it pops up past straight and
drops home. He sets it straight and lets go as you let go of a house of
cards. It holds. Delighted, he rubs his hands together and leans on it.

Measured in his units (about_act_rig.py): x from the "m"'s right edge, heights
over his floor.

usage: python solve_about_act.py [out.json] [names]     -> about_act_keys.json
"""
import os, sys, json, math, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import about_act_rig as B  # noqa: E402
import clips as CL  # noqa: E402
from eye_aim import gaze_point  # noqa: E402

ZS, TILT = B.ZS, 9.0
CAM = [1.0, -17.4, B.BASE_Z + 0.6]                     # the viewer
H = lambda h: ZS + h
REST = dict(CL.REST_FACE)
F_HMM = dict(REST, brow_up_R=0.75, brow_in=0.35, smile_L=0.45, smile_R=-0.2, squint_L=0.35, squint_R=0.1)
F_IDEA = dict(close=0.30, smile_L=1.05, smile_R=0.75, cheek_L=0.8, cheek_R=0.65, squint_L=0.35, squint_R=0.25, brow_joy_L=0.8, brow_joy_R=1.1,
              brow_up_L=0.5, brow_up_R=0.95, jaw=0.2)
F_SET = dict(close=1.0, smile_L=0.55, smile_R=0.35, cheek_L=0.6, cheek_R=0.5, squint_L=0.5, squint_R=0.5, brow_in=0.7)
F_STRAIN = dict(close=0.0, jaw=0.0, smile_L=-0.35, smile_R=-0.55, cheek_L=1.15, cheek_R=1.1, squint_L=1.0, squint_R=1.0, brow_in=1.8, lid=0.2)
F_HUP = dict(close=0.0, jaw=1.0, smile_L=0.55, smile_R=0.45, cheek_L=0.5, cheek_R=0.45, brow_up_L=1.0, brow_up_R=1.0, brow_joy_L=0.9, brow_joy_R=0.9)
F_HOLD = dict(close=0.45, jaw=0.60, smile_L=-0.10, smile_R=-0.20, brow_up_L=1.0, brow_up_R=0.9, brow_joy_L=0.5, brow_joy_R=0.5)
F_JOY = dict(CL.BIG_GRIN, brow_joy_L=1.0, brow_joy_R=0.95, brow_up_L=0.7, brow_up_R=0.65, squint_L=0.5, squint_R=0.45, smile_L=1.05, smile_R=0.95, jaw=0.6)
F_PROUD = dict(close=0.35, smile_L=1.0, smile_R=0.9, cheek_L=0.85, cheek_R=0.75, squint_L=0.45, squint_R=0.40, brow_joy_L=0.9, brow_joy_R=0.8,
               brow_up_L=0.3, brow_up_R=0.45, jaw=0.15)

CHIN = (-0.10, -0.86, -1.22)
WAIST = (0.62, -0.16, -2.36)
BOTH = dict(hand_R='grip', hand_L='cup', start=True, drift=0.3)
WATCH = dict(R=('plant', (0.98, -0.30), -46, 0.0), L=('plant', (1.96, -0.46), 8, 0.0))       # where he stands and looks
GRIP = dict(R=('plant', (0.36, 0.20), -64, 0.0), L=('plant', (1.38, -0.44), -42, 0.0))        # at the word's loose end
HOLD = dict(L=('hold', 2.51), R=('hold', 2.13))                                              # on the "m": its last leg, and across the two before
heels = lambda f, r, l: dict(R=(*f['R'][:3], r), L=(*f['L'][:3], l))
# palms together in front of his chest, the fingers up and toward you, turned so the back of his left hand shows
RUB = ((1.12, -1.20, H(2.80)), (-0.145, -0.40, 0.90), (0.94, -0.34, 0.0))
# arms held out, the palms up: (his right arm; the left its mirror)
PALMS = np.array([15.0, 28.0, 29.0, -16.0, 14.0, 72.0, 34.0, 54.0, -28.0])       # (rubfind) the palms meeting
REACH = np.array([12.0, 10.0, 80.0, 0.0, 15.0, 35.0, 85.0, -20.0, -10.0])
MIRROR = np.array([1, -1, 1, -1, -1, 1, -1, 1, -1.0])
KEYS = [
    dict(name='size it up', f=0, word=TILT, hand_R='fist', hand_L='fist', feet=WATCH, w=0.80, pelvis=(1.66, 0.02, 1.43, 3.0),
         hips_az=-20, chest_az=-28, torso=(1, 2), shoulders=0.10, head=(-36, 0, -14), hands=dict(R=('chin', CHIN), L=('waist', WAIST)),
         eyes=(-20, -10), blink=0.12, face=F_HMM),
    dict(name='one moment', f=22, word=TILT, hand_R='point', hand_L='fist', feet=WATCH, w=0.70, pelvis=(1.60, 0.0, 1.43, 3.0),
         hips_az=-16, chest_az=-6, torso=(-2, 4), shoulders=0.08, head=(5, 1, 9),
         arm_L='size it up', hands=dict(R=('at', (0.62, -0.72, H(3.02)), (-0.25, -0.9, 0.0), (0.05, -0.1, 1.0)), L=('waist', WAIST)),
         eyes='cam', blink=0.02, face=F_IDEA),
    dict(BOTH, like='heave', name='get under it', f=52, word=TILT, feet=GRIP, w=0.55, pelvis=(1.04, 0.02, 1.08, 5.0),
         hips_az=-62, chest_az=-74, torso=(-9, 4), head=(-46, -6, -6), hands=HOLD, eyes=(-14, -12), blink=0.12, face=F_SET),
    dict(BOTH, like='heave', name='heave', f=68, word=4.0, feet=heels(GRIP, 0.0, 0.05), w=0.50, pelvis=(0.96, 0.02, 1.16, 5.0),
         hips_az=-60, chest_az=-72, torso=(5, 3), head=(-32, 12, -14), hands=HOLD, eyes=(-4, 0), blink=0.95, face=F_STRAIN),
    dict(BOTH, like='hup!', name='hup!', f=96, word=-3.5, feet=dict(R=(*GRIP['R'][:3], 0.20), L=('air', (1.34, 0.42, H(0.80)), -40, -48)),
         w=0.0, wcom=2.5, pelvis=(0.74, 0.08, 1.64, 5.0), hips_az=-58, chest_az=-68, torso=(0, 0), head=(-34, 9, -8), hands=HOLD, eyes=(-18, -6), blink=0.0, face=F_HUP),
    dict(BOTH, like='heave', name='set it down', f=110, word=0.0, feet=GRIP, w=0.45, pelvis=(0.94, 0.04, 1.38, 4.0),
         hips_az=-58, chest_az=-70, torso=(-3, 3), head=(-44, -6, 4), hands=HOLD, eyes=(-16, -10), blink=0.0, face=F_HOLD),
    dict(hand_R='open', hand_L='open', name='stay...', f=122, word=0.0, feet=dict(R=('plant', (0.92, -0.10), -50, 0.0), L=('plant', (1.96, -0.46), -14, 0.0)), w=0.66,
         pelvis=(1.66, 0.04, 1.30, 4.0), hips_az=-34, chest_az=-34, torso=(4, 6), head=(-36, -5, 5),
         hands=dict(R=('at', (0.62, -0.20, H(2.50)), (-0.95, -0.3, 0.1), (-0.15, -0.1, 1.0)), L=('at', (0.98, -0.95, H(2.28)), (-0.95, 0.1, 0.1), (-0.15, -0.1, 1.0))),
         eyes=(-20, -6), blink=0.0, face=F_HOLD),
    dict(hand_R='rub', hand_L='rub', name='rub', start='rub', f=144, word=0.0, feet=WATCH, w=0.50, wcom=2.0, pelvis=(1.52, 0.0, 1.43, 8.0),
         hips_az=-16, chest_az=-20, torso=(0, 2), shoulders=0.0, head=(1, -1, 7), palms=RUB, eyes='cam', blink=0.0, face=F_JOY),
    dict(name='lean on it', f=186, word=0.0, hand_R='drape', hand_L='fist',
         feet=dict(L=('plant', (1.80, -0.26), 4, 0.0), R=('plant', (2.10, -0.70), 14, 0.26)), w=0.9, wcom=2.0, pelvis=(1.56, 0.06, 1.42, 6.0),
         hips_az=-6, chest_az=-4, torso=(-8, 0), shoulders=0.14, head=(8, 2, 9), hands=dict(R=('hold', 2.40), L=('waist', WAIST)), arm_L='size it up',
         eyes='cam', blink=0.10, face=F_PROUD),
]
DONE = {}


def state(k, v):
    rot, loc = B.unpack(v)
    P = B.pose(rot, loc)
    rot.update({f'toe.{s}': (B.A.toe_bend(P, s), 0.0, 0.0) for s in 'LR' if k['feet'][s][0] == 'plant' and k['feet'][s][3] > 0.02})
    rot = {b: tuple(float(c) for c in e) for b, e in rot.items()}
    loc = {b: tuple(float(c) for c in e) for b, e in loc.items()}
    g = CAM if isinstance(k['eyes'], str) else gaze_point(rot, loc, *k['eyes'])
    return dict(name=k['name'], f=k['f'], word=k['word'], rot=rot, loc=loc, gaze_at=[float(c) for c in g], blink=k['blink'], face=k['face'], hand_R=k['hand_R'], hand_L=k['hand_L'])

def start(k):
    """Standing at the key's spot, turned as its hips are, the knees a little bent."""
    if k.get('like') in DONE:                          # grown out of a pose that already holds
        return np.array(DONE[k['like']]['v'])
    v = B.NEUTRAL.copy()
    if k.get('arm_L') in DONE:                         # the same hand on the same hip
        v[B.NB:B.NB + 9] = np.array(DONE[k['arm_L']]['v'])[B.NB:B.NB + 9]
    v[B.IDX['root.z']] = k.get('hips_az', 0.0)
    if k.get('start'):
        a = PALMS if k['start'] == 'rub' else REACH
        v[B.NB:] = np.concatenate([a * MIRROR, a])
    if k.get('arms') in DONE:
        v[B.NB:] = np.array(DONE[k['arms']]['v'])[B.NB:]
    for s in 'LR':
        v[B.IDX[f'shin.{s}.x']], v[B.IDX[f'thigh.{s}.x']] = -25.0, 12.0
        if not k.get('start') and k.get('arms') not in DONE and (s == 'R' or k.get('arm_L') not in DONE):
            v[B.IDX[f'fa_x.{s}']] = 60.0
    rot, loc = B.unpack(v)
    j = B.joints_posed(B.pose(rot, loc))
    want = np.array([k['pelvis'][0], k['pelvis'][1], ZS + (k['pelvis'][2] or 1.42)])
    R = B.REST['root'][:3, :3]
    for c, d in zip('xyz', R.T @ (want - j['pelvis'])):
        v[B.IDX[f'root@.{c}']] += d
    return v


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    out = args[0] if args else os.path.join(HERE, 'about_act_keys.json')
    names = args[1].split(',') if len(args) > 1 else None
    old = {k['name']: k for k in json.load(open(out))['keys']} if names and os.path.exists(out) else {}
    res = []
    DONE.update(old)
    for k in KEYS:
        if names and k['name'] not in names:
            if k['name'] in old:
                res.append(old[k['name']])
            continue
        t = time.time()
        q = B.solve(k, start(k), n=70, tries=3)
        print(f"{k['name']:13s} cost {q.cost:.2f} {time.time() - t:.0f}s {B.report(q.x, k)}", flush=True)
        res.append(dict(state(k, q.x), v=[float(c) for c in q.x]))
        DONE[k['name']] = res[-1]
    json.dump(dict(fps=24, keys=res), open(out, 'w'))
    print('wrote', out)


if __name__ == '__main__':
    main()
