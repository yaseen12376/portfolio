"""The 404 page's own part of what he shows there, for Blender: cloche_match.json. He begins as in 'present' (frame for frame, already
rendered) and goes on to the closest match: only the frames from there on, as cloche_export.py writes them. The view, 'lost', is the
jar's with WIDER px more on the left: his other hand reaches out of that one.
He blinks as in the moments (cloche_waits.py), counted on from his blink in 'present': the shut eyes are the last frames here.

usage: python cloche_match.py <match.pkl> [--out <dir>]            (cloche_atlas.py's)"""
import os, sys, json, math, pickle
from concurrent.futures import ProcessPoolExecutor
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import cloche_export as E  # noqa: E402
import cloche_waits as CW  # noqa: E402
R, WIDER = E.R, 30


def main():
    out = sys.argv[sys.argv.index('--out') + 1] if '--out' in sys.argv else HERE; J = int(os.environ.get('JOBS', 5)); S = json.load(open(os.path.join(HERE, 'cloche_scene.json'))); v = S['views']['jar']
    M = pickle.load(open(sys.argv[1], 'rb')); assert M['act'] == 'match'; pose = lambda st: ({k: R(q) for k, q in st['rot'].items()}, {k: R(q) for k, q in st['loc'].items()}, R(st['gaze_at']), {k: round(float(q), 4) for k, q in st['face'].items()}, round(float(st['blink']), 4), st['hand_R'], st['hand_L'])
    P = [(f['rot'], f['loc'], f['gaze_at'], f['face'], f['blink'], f['hand_R'], f['hand_L']) for f in v['frames'] if f['name'].startswith('present_')]; Q = [pose(st) for st, _ in M['frames']]; at = next(i for i, q in enumerate(Q) if q != P[i])
    with ProcessPoolExecutor(J) as ex:
        L = [(st, None, v) for st, _ in M['frames'][at:]]; s = np.zeros((len(L), 4))
        for j, r in enumerate(ex.map(E.one, [L[j::J] for j in range(J)])):
            s[j::J] = r
    (l, t, w, h), px, (W, H) = v['box'], v['px'], v['frame']; l, w, W, F = l - WIDER / px, w + WIDER / px, W + WIDER, []; v = dict(v, box=[l, t, w, h], frame=[W, H], wider=WIDER)
    print('from', at, len(L), 'frames; reach in px of the view (left, top, right, bottom)', [round(float(q)) for q in ((s[:, 0].min() - l) * px, (t - s[:, 1].max()) * px, (s[:, 2].max() - l) * px, (t - s[:, 3].min()) * px)], 'of', W, H)
    for i, ((rot, loc, gaze, face, blink, hr, hl), q) in enumerate(zip(Q[at:], s)):
        x0, y0, x1, y1 = max(0, int((q[0] - l) * px)), max(0, int((t - q[1]) * px)), min(W, int((q[2] - l) * px) + 1), min(H, int((t - q[3]) * px) + 1)
        F.append(dict(name=f'match_{i:03d}', rot=rot, loc=loc, gaze_at=gaze, face=face, blink=blink, hand_R=hr, hand_L=hl, box=[x0, y0, x1 - x0, y1 - y0]))
    whole = [f for f in S['views']['jar']['frames'] if f['name'].startswith('present_')][:at] + F; b, how = CW.moments(whole); print('blinks at', b, 'of what he does; his eyes then going', how, 'degrees a frame'); b = [i - at for i in b if i >= at]
    F += [dict(f, name=f['name'] + 'b', of=f['name'], blink=1.0, box=CW.lids(f, v, v['box'])) for i in b for f in F[i + 1:i + 1 + CW.SPAN]]
    json.dump(dict(floor=S['floor'], jk=S['jk'], jar=S['jar'], blinks=b, at=dict({'from': at}, **{k: n['start'] - at for k, n in M['notes'].items() if n['start'] >= at}), views=dict(lost=dict(v, frames=F))), open(os.path.join(out, 'cloche_match.json'), 'w'), separators=(',', ':'), default=float)
    a = np.array([f['box'][2] * f['box'][3] for f in F if 'of' not in f]); print(os.path.getsize(os.path.join(out, 'cloche_match.json')) // 1024, 'kB; traced of the picture', f'{a.mean() / W / H:.0%}', {k: n['start'] - at for k, n in M['notes'].items()})


if __name__ == '__main__':
    main()
