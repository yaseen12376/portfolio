"""The Toolkit's poses for a visitor's pointer: he walks along the line to the
tool pointed at and reaches down for it, further and further over the line and
more and more of a strain. What his arm can't reach he gets with a flick of
the wrist that shoots the handle's tubes out, and a snap upward that shuts them.

Not a film but places to be in: `reach` from easy to the longest stretch (one
way, so it can be run down, up and stopped anywhere), `ready` (the lens up
beside him), `cock` (the wrist back for the flick, at his longest reach), `up` (the snap
that shuts it), `walk` to the left and to the right. toolkit_atlas.py makes the
frames between. The handle is in his fist and in the frames; the tubes and the lens at its end
are the page's (toolkit_wand.py).

usage: python toolkit_reach.py <out.json> <chain> [from]   (a name in CHAINS)"""
import os, sys, json, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import toolkit_rig as T  # noqa: E402
import solve_toolkit as S  # noqa: E402

UP = S.UP
FOCUS = dict(S.F_FOCUS)
# effort, in good humour: never a sneer (brows down over a smirk read as scheming)
TRY = dict(close=1.0, smile_L=0.05, smile_R=0.25, cheek_L=0.6, cheek_R=0.4, squint_L=0.60, squint_R=0.20, brow_up_L=0.05, brow_up_R=0.55, brow_joy_L=0.4, brow_joy_R=0.8, brow_in=-0.1)
STRAIN = dict(close=0.25, smile_L=0.75, smile_R=0.70, cheek_L=0.90, cheek_R=0.80, squint_L=0.80, squint_R=0.55, brow_up_L=0.28, brow_up_R=0.45, brow_joy_L=0.6, brow_joy_R=0.7, brow_in=-0.4)


RELIEF = dict(close=1.0, smile_L=0.45, smile_R=0.55, cheek_L=0.5, cheek_R=0.5, squint_L=0.25, squint_R=0.20, brow_up_L=0.40, brow_up_R=0.50, brow_joy_L=0.6, brow_joy_R=0.7, brow_in=0.0)


ARM = lambda dx, dz=0.0: dict(L=((0.40 + dx, 0.03, 0.15 + dz), (0.92 + dx, 0.22, 0.17 + dz)))
BRACE = lambda x: dict(L=('at', (x, 0.0, 0.11), (0, 0, -1.0)))                # his left hand flat on the line, pushing
BASE = dict(hand_R='wand', hand_L='fist', shoulders=-0.04, f=0, blink=0.06)
# over the line the back of his hand is to the viewer, the thumb inside, as a right hand holds a handle that points down
HOLD = dict(palm=(0.25, 0.95, 0.0), wpalm=2.0, wfist=(5, 10, 25))
R4 = dict(BASE, **HOLD, hands=BRACE(0.62), pelvis=(0.18, 0.66, UP + 0.42), torso=(-22, 53), chest_az=-26, head=(-20, -22, -11), eyes=(-6, -20), shoulders=-0.68, blink=0.0, at={'shoulder.R': ((None, -0.30, 0.30), 6.0)})
CHAINS = dict(
    reach=[
        dict(BASE, **HOLD, name='r0', like='r0', rest=ARM(0), pelvis=(0.10, 0.74, UP), torso=(-3, 14), chest_az=-12, head=(-12, -16, 4), wand=((-0.62, -0.45, 0.26), 0, 0.22), eyes=(-4, -18), face=FOCUS),
        dict(BASE, **HOLD, name='r1', rest=ARM(0), pelvis=(0.10, 0.70, UP + 0.02), torso=(-8, 20), chest_az=-16, head=(-14, -20, 2), wand=((-0.74, -0.50, -0.22), 0, 0.22), eyes=(-4, -20), face=FOCUS, shoulders=-0.14),
        dict(BASE, **HOLD, name='r2', rest=ARM(0.04, 0.02), pelvis=(0.12, 0.62, UP + 0.20), torso=(-14, 34), chest_az=-20, head=(-16, -22, -2), wand=((-0.86, -0.58, -0.56), 0, 0.22), eyes=(-5, -20), face=TRY, shoulders=-0.36, blink=0.04, at={'shoulder.R': ((None, 0.02, 0.50), 6.0)}),
        dict(BASE, **HOLD, name='r3', hands=BRACE(0.62), pelvis=(0.16, 0.52, UP + 0.46), torso=(-18, 50), chest_az=-24, head=(-18, -22, -7), wand=((-0.86, -0.58, -0.82), 0, 0.22), eyes=(-6, -20), face=STRAIN, shoulders=-0.56, blink=0.0, at={'shoulder.R': ((None, -0.30, 0.28), 6.0)}),
        dict(R4, name='r4', wand=((-0.86, -0.56, -0.94), 0, 0.22), face=STRAIN),
        dict(R4, name='cock', wand=((-0.84, -0.60, -0.66), 48, 0.10), face=TRY, torso=(-25, 47), head=(-20, -20, -11), shoulders=-0.60, at={'shoulder.R': ((None, -0.28, 0.40), 4.0)}),
    ],
    ready=[dict(BASE, name='ready', like='ready', palm=(0.8, 0.35, 0.45), wpalm=3.0, rest=ARM(0), pelvis=(0.06, 0.70, UP), torso=(0, 8), chest_az=-6, head=(-2, -2, 3), wfist=(12, 10, 15), wand=((-1.24, -0.33, 0.52), -146, -0.12), eyes='cam', face=S.F_WARM)],
    up=[dict(BASE, **HOLD, name='up', like='r0', rest=ARM(0), pelvis=(0.10, 0.76, UP + 0.02), torso=(0, 8), chest_az=-14, head=(-12, -12, 3), wand=((-0.62, -0.46, 0.57), -4, 0.20), eyes=(-4, -14), face=S.F_GOOD, shoulders=0.10)],
    left=[dict(BASE, **HOLD, name='left', like='left', pelvis=(0.10, 0.80, UP), torso=(-7, 8), chest_az=-38, head=(-42, -8, 2), wand=((-0.86, -0.42, 0.26), 0, 0.22), eyes=(-12, -9), face=S.F_GOOD, reg=1.5)],
    right=[dict(BASE, **HOLD, name='right', like='right', pelvis=(0.10, 0.80, UP), torso=(6, 9), chest_az=30, head=(40, -8, -2), wand=((-0.14, -0.46, 0.26), 0, 0.22), eyes=(12, -9), face=S.F_GOOD, reg=1.5)],
)


def main():
    out, chain = sys.argv[1:3]
    K = {k['name']: k for f in ('toolkit_keys.json', 'toolkit_reach_keys.json') if os.path.exists(os.path.join(HERE, f)) for k in json.load(open(os.path.join(HERE, f)))['keys']}
    x, res, first = None, [], sys.argv[3] if len(sys.argv) > 3 else None
    if first:                                              # on from a pose already solved
        for q in json.load(open(out))['keys']:
            if q['name'] == first:
                break
            res.append(q)
        x = np.array(res[-1]['v'])
    for k in CHAINS[chain][len(res):]:
        t = time.time(); k = dict(k, lens=None)
        if x is None:
            x = np.array(K[k['like']]['v'])
            if 'rest' not in k:                            # walking: his left arm hangs
                for n, i in T.IDX.items():
                    if n.endswith('.L') and not n.startswith(('thigh', 'shin', 'foot', 'hip')):
                        x[i] = T.B.NEUTRAL[i]
        q = T.solve(k, x, n=int(os.environ.get('N', 30))); x = q.x
        print(f"{k['name']:6s} cost {q.cost:.2f} {time.time() - t:.0f}s {T.report(x, k)}", flush=True)
        st = S.state(k, x)
        res.append(st)
        json.dump(dict(keys=res), open(out, 'w'))


if __name__ == '__main__':
    main()
