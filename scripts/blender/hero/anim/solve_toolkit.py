"""Key poses for the Toolkit section: at the line as at a workbench, a forearm
on it, a camera lens held on the page's own tool buttons. Composed, grown up:
small closed-mouth smiles, no gags (the first staging, on his tummy with a
giant eye, was "too playful and kid like").

usage: python solve_toolkit.py [out.json] [names] [--tries 2]"""
import os, sys, json, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import toolkit_rig as T  # noqa: E402
import clips as CL  # noqa: E402
from eye_aim import gaze_point  # noqa: E402

ZS = T.ZS
CAM = [0.0, -17.4, ZS + 1.4]
REST = dict(CL.REST_FACE)
F_FOCUS = dict(close=1.0, smile_L=0.45, smile_R=0.20, cheek_L=0.2, squint_L=0.30, squint_R=0.25, brow_up_L=0.10, brow_up_R=0.40, brow_joy_L=0.6, brow_joy_R=0.65, brow_in=-0.35)
F_GOOD = dict(close=1.0, smile_L=0.80, smile_R=0.60, cheek_L=0.35, cheek_R=0.3, squint_L=0.05, squint_R=0.05, brow_up_L=0.65, brow_up_R=0.70, brow_joy_L=0.95, brow_joy_R=0.9, brow_in=-0.3)
F_WARM = dict(close=1.0, smile_L=1.0, smile_R=0.85, cheek_L=0.6, cheek_R=0.55, squint_L=0.25, squint_R=0.20, brow_up_L=0.35, brow_up_R=0.45, brow_joy_L=0.7, brow_joy_R=0.7, brow_in=-0.2)
UP = 1.43 - T.LINE_H                                                                # his hips, over the line
ARM = dict(L=((0.40, 0.03, 0.15), (0.92, 0.22, 0.17)))                              # his left forearm along the line: wrist, elbow
STAND = dict(hand_R='lens', hand_L='fist', rest=ARM, pelvis=(0.08, 0.74, UP), torso=(0, 18), chest_az=-12, shoulders=-0.04, like='over there')
OVER = ((-0.34, -0.36, -0.99), (0, -1.0, -0.28), 4)                                  # on "React"
KEYS = [
    dict(STAND, name='reading', f=0, head=(-8, -20, 4), lens=OVER, eyes=(-2, -20), blink=0.08, face=F_FOCUS),
    dict(STAND, name='the eight', f=24, head=(-18, -18, 5), lens=((-1.02, -0.36, -0.98), (-0.05, -1.0, -0.25), 12), chest_az=-18, torso=(-4, 17), eyes=(-4, -18), blink=0.04, face=F_GOOD),
    dict(STAND, name='to you', f=40, head=(-1, 0, -4), lens=OVER, eyes='cam', blink=0.0, face=F_WARM),
    dict(STAND, name='out of your way', f=60, head=(-3, -3, 4), lens=((-1.26, -0.24, 1.16), (0.15, -1.0, 0.05), -155), chest_az=-6, torso=(0, 9), pelvis=(0.06, 0.70, UP), eyes=(-1, -11), blink=0.02, face=F_WARM),      # solved from 'to you' with the forearm up (ua_x 25, ua_z -15, fa_x 120); 'ready' is this with his eyes on you
    dict(STAND, name='over there', f=90, head=(-38, -8, 4), lens=OVER, chest_az=-16, torso=(0, 16), eyes=(-12, -9), blink=0.0, face=F_GOOD),
]
DONE = {}


def state(k, v):
    rot, loc = T.unpack(v)
    rot = {b: tuple(float(c) for c in e) for b, e in rot.items()}
    loc = {b: tuple(float(c) for c in e) for b, e in loc.items()}
    g = CAM if isinstance(k['eyes'], str) else gaze_point(rot, loc, *k['eyes'])
    return dict(name=k['name'], f=k['f'], rot=rot, loc=loc, gaze_at=[float(c) for c in g], blink=k['blink'], face=k['face'], hand_R=k['hand_R'], hand_L=k['hand_L'],
                lens=None if 'wand' in k else [[float(c) for c in q] if not np.isscalar(q) else float(q) for q in T.lens_at(T.pose(rot, loc), k) or ()] or None, v=[float(c) for c in v])


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    tries = int(sys.argv[sys.argv.index('--tries') + 1]) if '--tries' in sys.argv else 2
    args = [a for a in args if a != str(tries)]
    out = args[0] if args else os.path.join(HERE, 'toolkit_keys.json')
    names = args[1].split(',') if len(args) > 1 else None
    DONE.update({k['name']: k for k in json.load(open(out))['keys']} if names and os.path.exists(out) else {})
    res = []
    for k in KEYS:
        if names and k['name'] not in names:
            if k['name'] in DONE:
                res.append(DONE[k['name']])
            continue
        t = time.time()
        x0 = np.array(DONE[k['like']]['v']) if k.get('like') in DONE else T.standing(k['chest_az'], k['pelvis'])
        q = T.solve(k, x0, n=50, tries=tries)
        print(f"{k['name']:13s} cost {q.cost:.2f} {time.time() - t:.0f}s {T.report(q.x, k)}", flush=True)
        res.append(state(k, q.x)); DONE[k['name']] = res[-1]
    json.dump(dict(fps=24, keys=res), open(out, 'w'))


if __name__ == '__main__':
    main()
