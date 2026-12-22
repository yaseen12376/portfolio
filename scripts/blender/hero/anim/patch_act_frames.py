"""Re-solve a stretch of the Contact act's frames in place, keeping the rest.

The full in-between solve (inbetween_act.py) takes the best part of an hour
with every collision test on. When only a few frames need fixing (a hand in a
knee during the pick-up), this re-solves frames a..b from the saved solution
(build/review/contact/act/act_x.npy, written with contact_act.json), eases
the last few back onto the saved ones, and re-exports contact_act.json.
The keys are rebuilt from anim/contact_act_keys.json, not re-solved.

usage: python patch_act_frames.py a b [blend]
"""
import os, sys, json, time
import numpy as np
from scipy.optimize import least_squares

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import act_rig as A
import solve_act as SA
import inbetween_act as IB
from rigfk import pose, joints_posed

XS = os.path.join(HERE, '..', '..', '..', '..', 'build', 'review', 'contact', 'act', 'act_x.npy')


def keys_from_json():
    kj = json.load(open(os.path.join(HERE, 'contact_act_keys.json'), encoding='utf-8'))['keys']
    assert [k['name'] for k in kj] == [k['name'] for k in SA.KEYS], 'keys file is out of step with solve_act.KEYS'
    out = []
    for k, j in zip(SA.KEYS, kj):
        k.setdefault('look', None)
        if k['look'] is None:
            k.pop('look')
        rot = {b: tuple(v) for b, v in j['rot'].items()}
        loc = {b: tuple(v) for b, v in j['loc'].items()}
        x = A.pack(rot, loc)
        rot, loc = A.unpack(x)
        P = pose(rot, loc)
        out.append(dict(key=k, x=x, rot=rot, loc=loc, j=joints_posed(P), P=P))
    return out


def frame(tr, t, x):
    feet = {}
    for s in 'LR':
        tgp, w, toe, flat = tr.foot(t, s)
        feet[s] = dict(tg=tgp, w=w, toe=toe, flat=flat)
    card, grip = tr.hands(t)
    tg = dict(feet=feet, card=card, grip=grip, xs=tr.xs(t))
    rot, loc = A.unpack(x)
    P = pose(rot, loc)
    return dict(t=t, x=x.copy(), rot=rot, loc=loc, P=P, j=joints_posed(P), tg=tg, cost=0.0)


def main(a, b, blend=4, nfev=80):
    rows = IB.key_rows(keys_from_json())
    tr = IB.Tracks(rows)
    X = np.load(XS)
    lo, hi = A.bounds()
    frames = [frame(tr, t, X[t]) for t in range(len(X))]
    x = X[a - 1].copy()
    for t in range(a, b + 1):
        tg = frames[t]['tg']
        t0 = time.time()

        def run(x0, prev=x, n=nfev):
            return least_squares(IB.frame_res, np.clip(x0, lo + 1e-6, hi - 1e-6), args=(tg, dict(prev=prev)), method='trf',
                                 bounds=(lo, hi), x_scale=A.xscale(), max_nfev=n, diff_step=1e-3, ftol=1e-6, xtol=1e-6, gtol=1e-6)

        res = run(0.5 * (x + tg['xs']))
        w0 = IB._worst(res.x, tg['card'])
        if w0 > 0.05:
            r2 = run(tg['xs'], n=60)
            if (IB._worst(r2.x, tg['card']), r2.cost) < (w0, res.cost):
                res = r2
        x = res.x
        # ease back onto the saved frames over the last `blend` frames
        k = t - (b - blend)
        if k > 0:
            u = k / float(blend + 1)
            x = (1 - u) * x + u * X[t]
        frames[t] = frame(tr, t, x)
        print(f'f{t:3d} {time.time() - t0:4.0f}s worst {IB._worst(x, tg["card"]):.3f} (was {IB._worst(X[t], tg["card"]):.3f})', flush=True)
    IB.export(frames, rows, os.path.join(HERE, 'contact_act.json'))
    np.save(XS, np.array([f['x'] for f in frames]))
    print('wrote contact_act.json', len(frames), 'frames')


if __name__ == '__main__':
    main(int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]) if len(sys.argv) > 3 else 4)
