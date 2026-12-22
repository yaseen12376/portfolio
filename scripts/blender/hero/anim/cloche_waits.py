"""What the case study's three moments (cloche_atlas.py) leave out: how he waits between them, and his blinks.

  stands   beside the jar, hands behind his back: he breathes, his weight goes a little over and back (40 frames, for 10 a second)
  holds    the glass at his side, his hand on its ball
  waits    at the page's end
Each is a round: it begins and ends in the pose the moments begin and end in. A blink is not a frame of its own but his
eyes shut, on a frame there is (name + 'b', of: that frame), a small patch round them: the page lets his lids come down
over his open eyes and go up again (src/character/frames.js). In a wait he can blink at every 4th frame; in the moments,
where his eyes go somewhere else (people blink as they look away), six frames each time.

usage: python cloche_waits.py <keys.json> [--out <cloche_more.json>]      (build_cloche_more.py renders what it writes; OPENBLAS_NUM_THREADS=1)"""
import os, sys, json, math
from concurrent.futures import ProcessPoolExecutor
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import cloche_atlas as A  # noqa: E402
import cloche_export as E  # noqa: E402
import figure as FG  # noqa: E402
SA, C, X = A.SA, A.C, A.C.X
N = 40
SPAN = 6                                                # frames of a blink with his lids on the way (0.22 s at 30 a second)
GAP = (75, 135)                                         # frames from one to the next


def breathing(g):
    """The shelf's idle (shelf_atlas.py), his eyes on you."""
    return {'chest.x': [(0, 0), (16, -2.4), (34, 0.4), (40, 0)], 'spine.x': [(0, 0), (16, -0.9), (34, 0.2), (40, 0)], 'clav_x.L': [(0, 0), (17, 2.4), (35, -0.3), (40, 0)], 'clav_x.R': [(0, 0), (17, 2.4), (35, -0.3), (40, 0)],
            'pz': [(0, 0), (16, 0.014), (34, -0.003), (40, 0)], 'px': [(0, 0), (20, -0.026 * g), (40, 0)], 'hips.z': [(0, 0), (20, 1.1 * g), (40, 0)], 'chest.z': [(0, 0), (21, -0.8 * g), (40, 0)],
            'head.x': [(0, 0), (12, 1.6), (28, -1.0), (40, 0)], 'head.y': [(0, 0), (13, 2.2 * g), (29, -1.2 * g), (40, 0)], 'head.z': [(0, 0), (20, 1.2 * g), (40, 0)]}


def wait(k, g, hold):
    C.STATE['jar'] = False; s, off = SA.act(k, N, breathing(g), hold, None); print('  feet off', round(off[0], 2), 'hands off', round(off[1], 2)); return [k.copy()] + [s[f] for f in range(1, N)]


def look_from(vn):
    """The camera his eyes meet (at the page's end it is level with him)."""
    if vn == 'arrow':
        SA.E.CAM = [0.0, -17.5 * math.cos(math.radians(C.NEXT['el'])), A.ZS + 2.8 + 17.5 * math.sin(math.radians(C.NEXT['el']))]


def made(a):
    """One wait: its states and the box round each."""
    path, vn, n, v = a; C.skin(); look_from(vn); key, g, hold = SETS[n]; k = A.keys(path)[key]; glass = k.glass if n == 'holds' else None
    gl = dict(c=list(map(float, glass['c'])), lean=list(map(float, glass.get('lean', (0, 0)))), spin=float(glass.get('spin', 0.0))) if glass else None; out = []
    for q in wait(k, g, hold):
        st = SA.state(q if vn == 'arrow' else SA.faced((q, {}, None))); out.append((st, gl, E.span(st, gl, v)))
    return n, out


SETS = dict(stands=('beside', -1.0, {}), holds=('rest', -1.0, dict(R='air')), waits=('ease', -1.0, {}))


def lids(st, view, box):
    """The part of the picture his shut eyes change."""
    P = X.pose(st['rot'], st['loc'])['head'] @ np.linalg.inv(X.REST['head']); q = []
    for sd in (1, -1):
        x, y, _ = E.seen((P @ [*FG.eyeball_center(sd), 1.0])[None, :3], view); r = 1.9 * FG.EYE_R; q.append([x[0] - r, y[0] + r, x[0] + r, y[0] - r])
    q = np.array(q); px = view['px']; x0, y0, x1, y1 = (q[:, 0].min() - box[0]) * px, (box[1] - q[:, 1].max()) * px, (q[:, 2].max() - box[0]) * px, (box[1] - q[:, 3].min()) * px
    return [int(x0), int(y0), int(x1 - x0) + 1, int(y1 - y0) + 1]


def moments(F):
    """Where he blinks in a moment: as his eyes set off somewhere, one from the last by GAP."""
    P = [X.pose(f['rot'], f['loc'])['head'] for f in F]; e = np.array([M[:3, 3] for M in P]); d = np.array([f['gaze_at'] for f in F]) - e; d /= np.linalg.norm(d, axis=1)[:, None]
    v = np.r_[0, np.degrees(np.arccos(np.clip((d[1:] * d[:-1]).sum(1), -1, 1)))]; v = np.convolve(v, np.ones(5) / 5, 'same'); out, last = [], -40
    while last + GAP[0] < len(F) - 12:
        a, b = last + GAP[0], min(last + GAP[1], len(F) - 12); f = a + int(v[a:b].argmax()); out.append(f - 2); last = f
    return out, [round(float(v[f + 2]), 1) for f in out]


def main():
    out = sys.argv[sys.argv.index('--out') + 1] if '--out' in sys.argv else os.path.join(HERE, 'cloche_more.json'); D = json.load(open(os.path.join(HERE, 'cloche_scene.json'))); views, blinks = {}, {}; R = E.R; view = lambda vn: {k: q for k, q in D['views'][vn].items() if k != 'frames'}
    with ProcessPoolExecutor(3) as ex:
        made_ = dict(ex.map(made, [(sys.argv[1], 'arrow' if n == 'waits' else 'jar', n, view('arrow' if n == 'waits' else 'jar')) for n in SETS]))
    for vn, sets in (('jar', ('stands', 'holds')), ('arrow', ('waits',))):
        v = D['views'][vn]; box, px, (W, H) = v['box'], v['px'], v['frame']; F = []
        for n in sets:
            for i, (st, gl, s) in enumerate(made_[n]):
                x0, y0, x1, y1 = max(0, int((s[0] - box[0]) * px)), max(0, int((box[1] - s[1]) * px)), min(W, int((s[2] - box[0]) * px) + 1), min(H, int((box[1] - s[3]) * px) + 1)
                f = dict(name=f'{n}_{i:03d}', rot={a: R(b) for a, b in st['rot'].items()}, loc={a: R(b) for a, b in st['loc'].items()}, gaze_at=R(st['gaze_at']), face={a: round(float(b), 4) for a, b in st['face'].items()}, blink=round(float(st['blink']), 4), hand_R=st['hand_R'], hand_L=st['hand_L'], box=[x0, y0, x1 - x0, y1 - y0])
                if gl:
                    C.put(**gl); f['glass'] = dict(c=R(C.STATE['c'], 6), R=[R(r, 7) for r in C.STATE['R']])
                F.append(f)
        twins = [f for i, f in enumerate(F) if int(f['name'][-3:]) % 4 == 0]
        for act in ('lift', 'present') if vn == 'jar' else ('next',):
            G = [f for f in v['frames'] if f['name'].startswith(act + '_')]; at, how = moments(G); blinks[act] = at; print(act, 'blinks at', at, 'his eyes then going', how, 'degrees a frame'); twins += [G[f + i] for f in at for i in range(1, SPAN + 1)]
        F += [dict(f, name=f['name'] + 'b', of=f['name'], blink=1.0, box=lids(f, v, box)) for f in twins]
        views[vn] = dict({k: v[k] for k in v if k != 'frames'}, frames=F); a = np.array([f['box'][2] * f['box'][3] for f in F]); w = np.array(['of' in f for f in F]); print(vn, (~w).sum(), 'frames of', int(a[~w].mean() / 1e3), 'thousand px,', w.sum(), 'blinks of', int(a[w].mean() / 1e3), F[-1]['box'])
        # does it join the moments, and does it go round?
        S = {f['name']: E.seen(np.vstack([A.W.hand_pts(X.pose(f['rot'], f['loc']), s) for s in 'LR'] + [(X.pose(f['rot'], f['loc'])['head'] @ np.linalg.inv(X.REST['head']) @ np.array([[0, -1, 0, 1], [0, 0, 1.2, 1.0]]).T).T[:, :3]]), v)[:2] for f in F if 'of' not in f}
        J = {f['name']: f for f in v['frames']}; ref = dict(stands='lift_000', holds='lift_184', waits='next_000')
        for n in sets:
            q = np.array([S[f'{n}_{i:03d}'] for i in range(N)]) * v['page']; r = J[ref[n]]; P = X.pose(r['rot'], r['loc']); b = np.array(E.seen(np.vstack([A.W.hand_pts(P, s) for s in 'LR'] + [(P['head'] @ np.linalg.inv(X.REST['head']) @ np.array([[0, -1, 0, 1], [0, 0, 1.2, 1.0]]).T).T[:, :3]]), v)[:2]) * v['page']; hyp = lambda z: np.hypot(z[..., 0, :], z[..., 1, :])
            print(' ', n, 'from', ref[n], round(float(hyp(q[0] - b).max()), 2), 'px; most between two frames', round(float(hyp(np.diff(np.r_[q, q[:1]], axis=0)).max()), 2), 'px; in all', round(float(np.ptp(q, axis=0).max()), 1), 'px; the hand on the ball', round(float(hyp(q - q[0])[:, 3:6].max()), 2))
    json.dump(dict(floor=D['floor'], jk=D['jk'], jar=D['jar'], hand=D['hand'], blinks=blinks, span=SPAN, views=views), open(out, 'w'), separators=(',', ':'), default=float); print(os.path.getsize(out) // 1024, 'kB')


if __name__ == '__main__':
    main()
