"""The Contact act, splined: every frame between the blocked keys
(solve_act.py), so the motion is continuous rather than stepped.

Each frame is solved like a key (act_rig), against targets interpolated from
the keys:
  - the body follows a monotone cubic spline (PCHIP) of the keys' angles, so
    a key that is an extreme eases in and out and nothing overshoots it;
    joints further from the hips sample the spline a frame or two later
    (overlapping action: the chest after the hips, the head after the neck,
    the forearm and hand after the upper arm, which also makes the throw's
    whip);
  - each foot's heel and ball follow their own splines, and where a point
    rests on the floor in two keys running it is held exactly (no sliding);
    a foot travelling along the floor gets a lift so it clears it;
  - the forearm stays pinned on the card while the keys on both sides have it
    there, and the right hand stays on the paper while it picks it up.
The toe bends back flat on the floor when the heel is up over the ball (the
shoe's toe break), and never lets the toe sink into it.

Faces blend key to key, blinks are added where the keys ask for one, the eyes
jump to a new target a frame before the head turns, the paper is carried by
the hand and flies from the release.

Writes anim/contact_act.json (clips.py `contact_act`) and prints a report of
the contacts, the joints near their limits and the knee-over-toe alignment.
"""
import sys, os, json, math
import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation as Rot, Slerp
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import solve_act as SA
import act_rig as A
from act_rig import UP, unit, hunit
from rigfk import pose, joints_posed, deform

FLOOR = A.ZS + 0.008
END = SA.KEYS[-1]['f']
NAMES = [f'{b}.{c}' for b, axes in A.VARS for c in axes]
ROT_IDX = [i for i, n in enumerate(NAMES) if not n.startswith('root@')]

# frames each bone samples the body spline behind the hips (overlap)
LAG = {'chest': 1.0, 'neck': 1.0, 'head': 2.0, 'clavicle.L': 0.5, 'clavicle.R': 0.5,
       'upper_arm.L': 1.0, 'upper_arm.R': 1.0, 'forearm.L': 2.0, 'forearm.R': 2.0, 'hand.L': 3.0, 'hand.R': 3.0}
# how firmly each bone keeps to the spline (the contacts move the legs)
WSP = {'root': 0.25, 'root@': 0.6, 'hips': 0.5, 'spine': 0.6, 'chest': 0.6, 'neck': 0.6, 'head': 0.6,
       'thigh.L': 0.05, 'thigh.R': 0.05, 'shin.L': 0.03, 'shin.R': 0.03, 'foot.L': 0.05, 'foot.R': 0.05,
       'clavicle.L': 0.4, 'clavicle.R': 0.4, 'upper_arm.L': 0.25, 'upper_arm.R': 0.25,
       'forearm.L': 0.25, 'forearm.R': 0.25, 'hand.L': 0.3, 'hand.R': 0.3}


def var_vec(table, default):
    return np.array([table.get(b, default) for b, axes in A.VARS for _ in axes], float)


LAGV = var_vec(LAG, 0.0)
WSPV = var_vec(WSP, 0.3)


# ------------------------------------------------------------------ keys
def key_rows(out):
    rows = []
    for o in out:
        k = o['key']
        if k.get('same'):
            continue
        P = o['P']
        feet = {}
        for s in 'LR':
            spec = k.get('feet', {}).get(s)
            H = deform(P, f'foot.{s}', A.HEEL[s])[0]
            B = A.ball_world(P, s)
            toe = A.toe_bend(P, s) if spec and spec[0] == 'ball' else 0.0
            feet[s] = dict(H=H, B=B, toe=toe)
        hands = k.get('hands', {})
        rows.append(dict(f=float(k['f']), x=o['x'].copy(), feet=feet, key=k, j=o['j'],
                         card=bool(k.get('exact')) or hands.get('L', ('',))[0] == 'card',
                         grip=A.grip(o['j'], 'R') if hands.get('R', ('',))[0] == 'grip' else None))
    # one Euler branch: no channel jumps by a turn between keys
    for a, b in zip(rows, rows[1:]):
        for i in ROT_IDX:
            b['x'][i] -= 360.0 * round((b['x'][i] - a['x'][i]) / 360.0)
    return rows


def ground_groups(rows, s, pt):
    """Runs of keys where the point rests on the floor at one spot: snapped
    to one position (so it holds still), and the run's id per key (-1 off)."""
    ids, gid = [-1] * len(rows), 0
    i = 0
    while i < len(rows):
        p = rows[i]['feet'][s][pt]
        if p[2] > FLOOR + 0.02:
            i += 1
            continue
        run = [i]
        while run[-1] + 1 < len(rows):
            q = rows[run[-1] + 1]['feet'][s][pt]
            if q[2] > FLOOR + 0.02 or np.linalg.norm((q - p)[:2]) > 0.05:
                break
            run.append(run[-1] + 1)
        mean = np.mean([rows[r]['feet'][s][pt] for r in run], axis=0)
        for r in run:
            rows[r]['feet'][s][pt] = mean.copy()
            ids[r] = gid
        gid += 1
        i = run[-1] + 1
    return ids


class Tracks:
    def __init__(self, rows):
        self.rows = rows
        self.f = np.array([r['f'] for r in rows])
        X = np.array([r['x'] for r in rows])
        self.body = PchipInterpolator(self.f, X, axis=0)
        self.pt, self.gid = {}, {}
        for s in 'LR':
            for pt in 'HB':
                self.gid[s, pt] = ground_groups(rows, s, pt)
                self.pt[s, pt] = PchipInterpolator(self.f, np.array([r['feet'][s][pt] for r in rows]), axis=0)
            self.pt[s, 'toe'] = PchipInterpolator(self.f, np.array([r['feet'][s]['toe'] for r in rows]))

    def seg(self, t):
        i = int(np.searchsorted(self.f, t, side='right') - 1)
        i = min(max(i, 0), len(self.f) - 2)
        s = (t - self.f[i]) / (self.f[i + 1] - self.f[i])
        return i, float(np.clip(s, 0.0, 1.0))

    def xs(self, t):
        """The body spline, each channel sampled its lag behind."""
        tt = np.clip(t - LAGV, 0.0, END)
        out = np.empty(len(LAGV))
        for lag in np.unique(LAGV):
            m = LAGV == lag
            out[m] = self.body(float(np.clip(t - lag, 0.0, END)))[m]
        return out

    def foot(self, t, s):
        i, u = self.seg(t)
        tg, w = {}, {}
        for pt in 'HB':
            g0, g1 = self.gid[s, pt][i], self.gid[s, pt][i + 1]
            p = self.pt[s, pt](t).copy()
            if g0 >= 0 and g0 == g1:                     # resting on the floor: held still
                p = self.rows[i]['feet'][s][pt].copy()
                w[pt] = 25.0
            else:
                a, b = self.rows[i]['feet'][s][pt], self.rows[i + 1]['feet'][s][pt]
                d = np.linalg.norm((b - a)[:2])
                if d > 0.06:                             # travelling: lift clear of the floor
                    p[2] += min(0.07, 0.35 * d) * math.sin(math.pi * u)
                p[2] = max(p[2], FLOOR)
                w[pt] = 8.0
            tg[pt] = p
        flat = all(self.rows[n]['feet'][s][pt][2] < FLOOR + 0.03 for n in (i, i + 1) for pt in 'HB')
        return tg, w, float(self.pt[s, 'toe'](t)), flat

    def hands(self, t):
        i, u = self.seg(t)
        a, b = self.rows[i], self.rows[i + 1]
        card = a['card'] and b['card']
        grip = None
        if a['grip'] is not None and b['grip'] is not None:
            gs = [r for r in self.rows if r['grip'] is not None]
            gf = np.array([r['f'] for r in gs])
            grip = PchipInterpolator(gf, np.array([r['grip'] for r in gs]), axis=0)(t)
        return card, grip


# ----------------------------------------------------------------- solve
def frame_res(v, tg, ctx):
    rot, loc = A.unpack(v)
    toes = {f'toe.{s}': (tg['feet'][s]['toe'], 0.0, 0.0) for s in 'LR' if tg['feet'][s]['toe'] > 0.5}
    P = pose(dict(rot, **toes), loc)
    j = joints_posed(P)
    r = []
    for s in 'LR':
        ft = tg['feet'][s]
        H = deform(P, f'foot.{s}', A.HEEL[s])[0]
        B = A.ball_world(P, s)
        r += list(ft['w']['H'] * (H - ft['tg']['H'])) + list(ft['w']['B'] * (B - ft['tg']['B']))
        if ft['flat']:
            r += [3.0 * A.axis(P, f'foot.{s}', (1.0, 0, 0))[2]]
    if tg['card']:
        r += list(15 * (j['elbow.L'] - SA.ARM0[0])) + list(15 * (j['wrist.L'] - SA.ARM0[1]))
    if tg['grip'] is not None:
        r += list(10 * (A.grip(j, 'R') - tg['grip']))
    hands = {'L': ('card',)} if tg['card'] else {}
    r += A.collisions(j, hands)
    r += A.body_clear(P, card=tg['card'], w=20.0)
    r += A.twist_res(rot)
    # no joint locked straight: a hanging arm keeps its elbow a little bent,
    # a standing leg its knee (locked joints read as stiff, not relaxed)
    for s in 'LR':
        if not (s == 'L' and tg['card']):
            r += [0.5 * max(0.0, 10.0 - rot[f'forearm.{s}'][0]) / 10]
        r += [0.4 * max(0.0, rot[f'shin.{s}'][0] + 4.0) / 10]
    sc = A.xscale()
    r += list(WSPV * (v - tg['xs']) / sc)
    r += list(0.05 * (v - ctx['prev']) / sc)
    return np.array(r)


def _worst(x, card):
    rot, loc = A.unpack(x)
    v = A.violations(pose(rot, loc), card=card)
    return max(c for n, i, c in v if n != 'shoe>shoe')


def solve_frames(tr, verbose=True):
    lo, hi = A.bounds()
    out = []
    x = tr.rows[0]['x'].copy()
    for t in range(END + 1):
        feet = {}
        for s in 'LR':
            tgp, w, toe, flat = tr.foot(t, s)
            feet[s] = dict(tg=tgp, w=w, toe=toe, flat=flat)
        card, grip = tr.hands(t)
        tg = dict(feet=feet, card=card, grip=grip, xs=tr.xs(t))
        x0 = 0.5 * (x + tg['xs']) if t else tg['xs']
        # the spline's own Euler branch, so a channel near +-180 doesn't flip

        # capped: the collision hinges (float fields, finite differences)
        # can keep a solve creeping for thousands of steps near a contact
        def run(x0, prev=x, nfev=400):
            return least_squares(frame_res, np.clip(x0, lo + 1e-6, hi - 1e-6), args=(tg, dict(prev=prev)), method='trf',
                                 bounds=(lo, hi), x_scale=A.xscale(), max_nfev=nfev, diff_step=1e-3,
                                 ftol=1e-6, xtol=1e-6, gtol=1e-6)

        import time as _t
        t0 = _t.time()
        res = run(x0)
        if verbose and _t.time() - t0 > 20:
            print(f'  f{t:3d} slow: {_t.time() - t0:.0f}s nfev {res.nfev} cost {res.cost:.4f}', flush=True)
        # a frame that ends with a part in another (a local valley) is tried
        # again from the previous frame and from the spline alone (shoe on
        # shoe is left to the soft contact in Blender, folds.add_contact)
        if t and _worst(res.x, card) > 0.05:
            for alt in (tg['xs'],):
                r2 = run(alt, nfev=60)
                if (_worst(r2.x, card), r2.cost) < (_worst(res.x, card), res.cost):
                    res = r2
            if verbose:
                print(f'  f{t:3d} retried: worst {_worst(res.x, card):.3f}', flush=True)
        x = res.x
        rot, loc = A.unpack(x)
        P = pose(rot, loc)
        out.append(dict(t=t, x=x.copy(), rot=rot, loc=loc, P=P, j=joints_posed(P), tg=tg, cost=res.cost))
        if verbose and t % 12 == 0:
            import time as _t
            print(f'f{t:3d} cost {res.cost:.4f}  {_t.strftime("%H:%M:%S")}', flush=True)
    return out


# ------------------------------------------------------------------- toes
def toes(fr, s):
    """The toe's bend: the keys' spline, then enough more that no part of the
    toe's sole is below the floor (it bends back about the ball)."""
    t0 = fr['tg']['feet'][s]['toe']
    sole = [(b, q) for b, q, r, k in A.SAMPLES if k == 'sole' and b == f'toe.{s}']
    for bend in np.arange(max(0.0, t0), 61.0, 1.0):
        rot = dict(fr['rot'])
        rot[f'toe.{s}'] = (float(bend), 0.0, 0.0)
        P = pose(rot, fr['loc'])
        if min(A._posed(P, b, q)[2] for b, q in sole) >= A.ZS - 0.003:
            return float(bend)
    return 60.0


# ---------------------------------------------------- face, eyes, paper
def channel_track(rows, name, default):
    f = np.array([r['f'] for r in rows])
    y = np.array([float(r['key'].get('face', {}).get(name, default)) for r in rows])
    return PchipInterpolator(f, y)


def faces(rows):
    names = sorted({n for r in rows for n in r['key'].get('face', {})} | {'lid'})
    tr = {n: channel_track(rows, n, 0.12 if n == 'lid' else 0.0) for n in names}
    blinks = [r['f'] for r in rows if r['key'].get('blink')]
    shape = {-1: 0.5, 0: 1.0, 1: 1.0, 2: 0.6, 3: 0.25}          # close fast, open slower

    def at(t):
        fc = {n: round(float(tr[n](t)), 4) for n in names}
        b = max([shape.get(int(t - bf), 0.0) for bf in blinks] + [0.0])
        lid = fc.pop('lid')
        return fc, round(lid + (1.0 - lid) * b, 4)
    return at


def hand_state(rows, t):
    st = rows[0]['key'].get('hand_R', 'fist')
    for r in rows:
        early = 4 if (r['key'].get('hand_R') == 'open' and r['key'].get('hands', {}).get('R', ('',))[0] == 'grip') else 0
        if r['f'] - early <= t:
            st = r['key'].get('hand_R', 'fist')
    return st


def paper_at(t, fr, keys_all, release):
    """The sheet (centre, long axis, short axis) at frame t, from the hand."""
    prev = max((k for k in keys_all if k['f'] <= t), key=lambda k: k['f'])
    nxt = min((k for k in keys_all if k['f'] > t), key=lambda k: k['f'], default=prev)
    p0, p1 = prev.get('paper'), nxt.get('paper')
    j = fr['j']
    if p0 is None:
        return None
    if p0 == 'floor' and not (prev['name'] == 'grab'):
        return SA.paper_state(prev, j, fr['rot'])
    if isinstance(p0, tuple) and p0[0] == 'fly':
        s0 = p0[1]
        s1 = p1[1] if isinstance(p1, tuple) and p1[0] == 'fly' else s0
        u = (t - prev['f']) / max(1, nxt['f'] - prev['f']) if nxt is not prev else 0.0
        return SA.paper_state(dict(paper=('fly', s0 + (s1 - s0) * u)), j, fr['rot'], release)
    # held: the orientation blends from the key before's to the next's, carried by the hand
    how0 = 'lift' if p0 == 'floor' else p0[1]
    how1 = how0
    if isinstance(p1, tuple) and p1[0] == 'held':
        how1 = p1[1]
    a = SA.paper_state(dict(paper=('held', how0)), j, fr['rot'])
    b = SA.paper_state(dict(paper=('held', how1)), j, fr['rot'])
    u = (t - prev['f']) / max(1, nxt['f'] - prev['f'])
    u = u * u * (3 - 2 * u)
    Ra = Rot.from_matrix(np.stack([a[1], a[2], np.cross(a[1], a[2])], 1))
    Rb = Rot.from_matrix(np.stack([b[1], b[2], np.cross(b[1], b[2])], 1))
    M = Slerp([0, 1], Rot.concatenate([Ra, Rb]))([u]).as_matrix()[0]
    x, y = M[:, 0], M[:, 1]
    c = A.grip(j, 'R') + 0.5 * SA.PAPER_SIZE[0] * x
    return c, x, y


def gaze_at(t, rows, fr, ps):
    """Eyes lead: they take the next key's target a frame into the move."""
    i = max(n for n, r in enumerate(rows) if r['f'] <= t)
    g0 = rows[i]['key'].get('gaze')
    g = g0
    if i + 1 < len(rows) and t >= rows[i]['f'] + 1:
        g = rows[i + 1]['key'].get('gaze')
    if isinstance(g, str) and g == 'paper':
        return None if ps is None else ps[0]
    return g


# ----------------------------------------------------------------- report
def report(frames, rows):
    lo, hi = A.bounds()
    print('\nframe  slide(H,B L/R)   near-limit joints                      knee-vs-foot L/R')
    for n, fr in enumerate(frames):
        x = fr['x']
        near = [NAMES[i] for i in range(len(x)) if min(x[i] - lo[i], hi[i] - x[i]) < 1.0 and not NAMES[i].startswith('root')]
        sl = []
        for s in 'LR':
            ft = fr['tg']['feet'][s]
            for pt in 'HB':
                p = deform(fr['P'], f'foot.{s}', A.HEEL[s])[0] if pt == 'H' else A.ball_world(fr['P'], s)
                sl.append(np.linalg.norm(p - ft['tg'][pt]) if ft['w'][pt] > 20 else 0.0)
        kv = []
        for s in 'LR':
            j = fr['j']
            leg = j[f'knee.{s}'] - 0.5 * (j[f'hip.{s}'] + j[f'ankle.{s}'])
            fd = hunit(A.ball_world(fr['P'], s) - deform(fr['P'], f'foot.{s}', A.HEEL[s])[0])
            kd = hunit(leg)
            kv.append(math.degrees(math.acos(np.clip(kd @ fd, -1, 1))) if np.linalg.norm(leg[:2]) > 0.05 else 0.0)
        if near or max(sl) > 0.004 or max(kv) > 35 or n % 12 == 0:
            print(f'{n:4d}  ' + ' '.join(f'{v:.3f}' for v in sl) + f'   {", ".join(near)[:44]:44s} {kv[0]:5.0f} {kv[1]:5.0f}')


def export(frames, rows, path):
    keys_all = SA.KEYS
    face_at = faces(rows)
    rel = next(k for k in keys_all if isinstance(k.get('paper'), tuple) and k['paper'][0] == 'fly')
    release = A.grip(frames[int(rel['f'])]['j'], 'R')
    tw = PchipInterpolator([r['f'] for r in rows], [r['key'].get('tw', 0) for r in rows])
    out = []
    for fr in frames:
        t = fr['t']
        rot = SA.with_twist_L(fr['rot'], float(tw(t)))
        for s in 'LR':
            rot[f'toe.{s}'] = (toes(fr, s), 0.0, 0.0)
        ps = paper_at(t, fr, keys_all, release)
        fc, lid = face_at(t)
        gz = gaze_at(t, rows, fr, ps)
        out.append(dict(frame=t, rot={b: [round(float(a), 3) for a in v] for b, v in rot.items()},
                        loc={b: [round(float(a), 5) for a in v] for b, v in fr['loc'].items()},
                        hand_R=hand_state(rows, t), face=dict(fc, lid=lid),
                        head_c=[round(float(a), 4) for a in A.head_c(fr['j'])],
                        gaze_at=None if gz is None else [round(float(a), 4) for a in gz],
                        paper=None if ps is None else dict(c=[round(float(a), 4) for a in ps[0]],
                                                           x=[round(float(a), 4) for a in ps[1]],
                                                           y=[round(float(a), 4) for a in ps[2]],
                                                           size=list(SA.PAPER_SIZE))))
    json.dump(dict(fps=24, frames=out, note='Contact act, every frame (anim/inbetween_act.py)'), open(path, 'w'), indent=0)
    return out


if __name__ == '__main__':
    keys = SA.solve_keys(verbose=False)
    rows = key_rows(keys)
    tr = Tracks(rows)
    frames = solve_frames(tr)
    report(frames, rows)
    export(frames, rows, os.path.join(HERE, 'contact_act.json'))
    np.save(os.path.join(HERE, '..', '..', '..', '..', 'build', 'review', 'contact', 'act', 'act_x.npy'),
            np.array([f['x'] for f in frames]))
    print('wrote contact_act.json', len(frames), 'frames')
