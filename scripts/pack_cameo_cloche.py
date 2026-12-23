"""His moments in a case study, for the page: public/case-cameo/<part>.bin (the frames' WebPs one after another) and
manifest.json: for each view how big his picture is and where in the jar's box, or by the arrow, it goes; for each
moment how many frames it has, where its stretches begin and where he blinks; for 'lift' where the glass is in each frame
(three.js: a world matrix for the jar's glass, by what it does to the glass at rest); for each frame which part, where
in it, where in his picture. `reach`: how far his pictures ever reach (left, top, right, bottom), in parts of the jar's box, or
of his own picture's by the arrow; 'lift' `moves`: the frames the glass is off its base in; `clear`: those it is clear of the piece in.

The parts, by when they are wanted: `stands` (waiting beside the jar), `present`, `lift` (and holding the glass), `next`; and on
the 404 page `match` (build_cloche_match.py): it goes on from `present` at `at.from`. Its view, `lost`, is the jar's with more room on
the left (`from`: how many px; where a frame and his eyes are stays in the jar view's px) and a `reach` of its own: the case studies don't move for it.

While the glass is on its base the light on it is the page's own (nothing of it is in these pictures); from the frame it
first moves in, to the one it is back in, it is in his pictures (anim/cloche_lay.py).

usage: python scripts/pack_cameo_cloche.py                  (the lit renders in _source-frames/blender: build_cloche.py's, build_cloche_more.py's)
       python scripts/pack_cameo_cloche.py --clay <dir>     (anim/cloche_clay.py's)
       [--out <dir>] [--q 82] [--jobs 4] [--only lift,...]  (the parts to pack again, the rest as they are)
Clay frames are marked so: the page then shows them only from the dev server, never on the built site."""
import sys, json, os
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); ANIM = os.path.join(ROOT, 'scripts', 'blender', 'hero', 'anim')
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), ANIM]
arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
clay, quality, out = '--clay' in sys.argv, int(arg('--q', 82)), arg('--out', os.path.join(ROOT, 'public', 'case-cameo'))
SRC = arg('--clay', None) or os.path.join(ROOT, '_source-frames', 'blender')
PART = dict(stands='stands', present='present', lift='lift', holds='lift', waits='next', next='next', match='match')
FEATHER = 8                                             # px over which a blink's patch runs into the frame it is on
D, M, O = (json.load(open(os.path.join(ANIM, f'cloche_{n}.json'))) for n in ('scene', 'more', 'match'))
CLIPS = [('cloche', 'jar', D), ('arrow', 'arrow', D), ('cloche_more', 'jar', M), ('arrow_more', 'arrow', M), ('match', 'lost', O)]
WHERE = {f['name']: (f'{c}_hero', i, v, f) for c, v, J in CLIPS for i, f in enumerate(J['views'][v]['frames'], 1)}
VIEW = {v: {k: q for k, q in J['views'][v].items() if k != 'frames'} for J in (D, O) for v in J['views']}
act = lambda n: n.split('_')[0]
still = lambda g: abs(np.array(g['R']) - np.eye(3)).max() < 1e-4 and abs(np.array(g['c']) - [*D['jar'], D['floor'] + 0.13 * D['jk']]).max() < 1e-3
_light = {}


def light():
    """The light on the glass, by frame name, for the moments and the waits alike."""
    if 'l' not in _light:
        import cloche_lay as L
        v = D['views']['jar']; _light['l'] = L.Light(dict(D, views=dict(jar=dict(v, frames=v['frames'] + M['views']['jar']['frames']))))
    return _light['l']


def near(name):
    """A clay frame, or the nearest there is to it (anim/cloche_clay.py `every`)."""
    p = f'{SRC}/{name}.png'
    if os.path.exists(p):
        return p
    b = name[-1] == 'b'; a, i = name.rstrip('b').split('_'); n = [q[:-4] for q in os.listdir(SRC) if q.startswith(a + '_') and (q[-5] == 'b') == b]; r = [(abs(int(q.rstrip('b').split('_')[1]) - int(i)), q) for q in n]
    return f'{SRC}/{min(r)[1]}.png' if r and (not b or min(r)[0] < 9) else near(name[:-1]) if b else None


def whole(name):
    """A frame, its whole picture: colour times cover, and cover."""
    clip, i, v, f = WHERE[name]; W, H = VIEW[v]['frame']; C, A = np.zeros((H, W, 3), np.float32), np.zeros((H, W), np.float32); x, y, w, h = f['box']
    if clay:
        a = np.asarray(Image.open(near(name)).convert('RGBA'), np.float32) / 255; return a[..., :3] * a[..., 3:], a[..., 3]
    import cloche_lay as L
    p = f'{SRC}/{clip}/f_{i:04d}.png'; g = f.get('glass')
    if g is None:
        c, a = L.picture(p)
    else:                                               # (on its base: the glass is all the page's, and so is its light)
        c, a = L.picture(p, p.replace('f_', 'm_'), light(), name, f['box'], 0.0 if still(g) else 1.0)
        if still(g):
            c = np.minimum(c, a[..., None])
    rim = lambda k: np.pad(np.zeros((h - 2 * k, w - 2 * k), bool), k, constant_values=True); a8 = a * 255; no = (a8 < 3) | (rim(8) & (a8 < 16)) | (rim(2) & (a8 < 64)); c, a = np.where(no[..., None], 0, c), np.where(no, 0, a)      # (the denoiser leaves faint specks)
    if 'of' in f:                                       # his shut eyes: well inside his face
        C, A = whole(f['of']); e = lambda k: np.minimum(1, (np.minimum(np.arange(k), np.arange(k)[::-1]) + 0.5) / FEATHER); m = np.outer(e(h), e(w)); m = (m * m * (3 - 2 * m))[..., None]; s = slice(y, y + h), slice(x, x + w)
        k = m * (A[s] > 0.98)[..., None]; C[s] = C[s] * (1 - k) + c * k; return C, A
    C[y:y + h, x:x + w], A[y:y + h, x:x + w] = c, a; return C, A


def eight(name):
    c, a = whole(name); c = np.where(a[..., None] > 1e-4, c / np.maximum(a, 1e-4)[..., None], 0); return (np.clip(np.dstack([c, a]), 0, 1) * 255 + 0.5).astype(np.uint8)


def one(name):
    clip, i, v, f = WHERE[name]; a = eight(name); px = a.shape[1] / VIEW[v]['box'][2]; r = {}
    if 'of' in f:
        from eye_lids import openings
        b = eight(f['of']); m = (np.abs(a.astype(int) - b) > 3).any(2); k = VIEW[v].get('wider', 0); r = dict(on=f['of'], eyes=[[x0 - k, y0, x1 - k, *q] for x0, y0, x1, *q in openings(b.astype(np.float32), a.astype(np.float32), px)])
    else:
        m = a[..., 3] > 0
    y, x = np.nonzero(m.any(1))[0], np.nonzero(m.any(0))[0]; b = (int(x[0]), int(y[0]), int(x[-1]) + 1, int(y[-1]) + 1) if len(x) else (0, 0, 1, 1)
    p = f'{out}/_{name}.webp'; Image.fromarray(a).crop(b).save(p, quality=quality, alpha_quality=100, method=4, exact=False); data = open(p, 'rb').read(); os.remove(p); return name, dict(r, at=[b[0] - VIEW[v].get('wider', 0), b[1]], size=[b[2] - b[0], b[3] - b[1]]), data


def glass_at(f):
    """What a frame does to the glass at rest, as the page's world has it (metres, y up; column by column)."""
    S = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float); g = f['glass']; rest = np.array([0, 0, 0.13]); R = np.array(g['R']); c = (np.array(g['c']) - [*D['jar'], D['floor']]) / D['jk']; T = np.eye(4); T[:3, :3] = S @ R @ S.T; T[:3, 3] = S @ (c - R @ rest); return [round(float(q), 6) for q in T[:3].T.ravel()]


def clear_of(L):
    """The frames (first, last) in which the glass, as the page sees it, is clear of all that stood under it."""
    V = VIEW['jar']; e = np.radians(V['pitch']); back, up = np.array([0, np.sin(e), np.cos(e)]), np.array([0, np.cos(e), -np.sin(e)]); eye = np.array([0, 0.5, 0]) + back * V['dist'] / D['jk']; t = np.linspace(0, 2 * np.pi, 48, endpoint=False)
    ring = lambda r, y: np.c_[r * np.cos(t), np.full(48, y), r * np.sin(t)]
    glass = np.vstack([ring(0.42, 0.13), ring(0.42, 0.6)] + [ring(0.42 * np.cos(a), 0.6 + 0.42 * np.sin(a)) for a in np.linspace(0.2, 1.5, 7)]); inner = np.vstack([ring(0.40, 0.13), ring(0.40, 0.6)] + [ring(0.40 * np.cos(a), 0.6 + 0.40 * np.sin(a)) for a in np.linspace(0.2, 1.5, 7)])
    see = lambda p: (lambda q: np.c_[q[:, 0], q @ up] / -(q @ back)[:, None])(p - eye); piece = see(inner); d = np.c_[np.cos(np.arange(0, np.pi, 0.02)), np.sin(np.arange(0, np.pi, 0.02))].T; a = piece @ d

    def apart(f):
        m = np.array(glass_at(f)).reshape(4, 3); b = see(glass @ m[:3] + m[3]) @ d; return bool(((a.min(0) > b.max(0)) | (b.min(0) > a.max(0))).any())
    on = [i for i, f in enumerate(L) if apart(f)]; assert on == list(range(on[0], on[-1] + 1)); return [on[0], on[-1]]


if __name__ == '__main__':
    os.makedirs(out, exist_ok=True); path = lambda n: f'{SRC}/{n}.png' if clay else f'{SRC}/{WHERE[n][0]}/f_{WHERE[n][1]:04d}.png'
    only = arg('--only', ','.join(sorted(set(PART.values())))).split(','); names = [n for n in WHERE if PART[act(n)] in only]; short = [n for n in names if not (near(n) if clay else os.path.exists(path(n)))]
    if short:
        raise SystemExit(f'{len(short)} of {len(names)} frames not there yet ({short[0]} first)')
    old = json.load(open(f'{out}/manifest.json')) if os.path.exists(f'{out}/manifest.json') else dict(frames={}, bins={}); F = {n: r for n, r in old['frames'].items() if r['in'] not in only}; B = {k: v for k, v in old['bins'].items() if k not in only}
    for part in only:
        q = sorted((n for n in names if PART[act(n)] == part), key=lambda n: (PART[act(n)] != act(n), n)); k = 0
        with ProcessPoolExecutor(int(arg('--jobs', 4))) as ex, open(f'{out}/{part}.bin', 'wb') as fh:
            for n, r, data in ex.map(one, q, chunksize=4):
                F[n] = dict(r, file=[k, len(data)], **{'in': part}); k += len(data); fh.write(data)
        B[part] = k; print(part, len(q), 'frames', round(k / 1e6, 1), 'MB', flush=True)
    sets = {}
    for n in WHERE:
        if n[-1] != 'b':
            sets.setdefault(act(n), dict(n=0, view=WHERE[n][2]))['n'] += 1
    for a, s in sets.items():
        s['at'] = {k: v['start'] for k, v in D['notes'].get(a, {}).items()}; s['blinks'] = M['blinks'].get(a, [])
    sets['match'].update(at=O['at'], blinks=O['blinks'])
    L = [f for f in D['views']['jar']['frames'] if f['name'].startswith('lift_')]; on = [i for i, f in enumerate(L) if not still(f['glass'])]; sets['lift']['glass'] = [glass_at(f) for f in L]; sets['lift'].update(moves=[on[0], on[-1]], clear=clear_of(L))
    reach = lambda v, acts=None: [f(q) for f, q in zip((min, min, max, max), zip(*[(x, y, x + w, y + h) for J in (D, M, O) for f in J['views'].get(v, dict(frames=[]))['frames'] if not acts or act(f['name']) in acts for x, y, w, h in [f['box']]]))]
    views = {}
    for v, q in VIEW.items():                           # his picture's box: in parts of the jar's box, or (by the arrow) in px of a 1440 page from where he stands
        s = q['page']; views[v] = dict(box=[q['box'][0] * s, -q['box'][1] * s, q['box'][2] * s, q['box'][3] * s], px=[round(q['box'][2] * s), round(q['box'][3] * s)] if clay else q['frame'], unit=s)
        if v != 'arrow':
            views[v].update(box=[0.5 + views[v]['box'][0] / 505.465, 0.5 + views[v]['box'][1] / 505.465, views[v]['box'][2] / 505.465, views[v]['box'][3] / 505.465], unit=s / 505.465)
        b, (W, H), q = views[v]['box'], q['frame'], reach(v); views[v]['reach'] = [round(k, 5) for k in ((b[0] + q[0] / W * b[2], b[1] + q[1] / H * b[3], b[0] + q[2] / W * b[2], b[1] + q[3] / H * b[3]) if v != 'arrow' else (q[0] / W, q[1] / H, q[2] / W, q[3] / H))]
        if 'wider' in VIEW[v]:                          # (he comes to it from the jar's other moments)
            views[v].update(reach=[f(a, b) for f, a, b in zip((min, min, max, max), views[v]['reach'], views['jar']['reach'])]); views[v]['from'] = [VIEW[v]['wider'], 0]
    json.dump(dict(clay=clay, span=M['span'], views=views, sets=sets, bins=B, frames=F), open(f'{out}/manifest.json', 'w'), separators=(',', ':'))
    print(len(F), 'frames,', round(sum(B.values()) / 1e6, 1), 'MB; the glass moves from', on[0], 'to', on[-1], 'and is clear of the piece from', *sets['lift']['clear'], '; manifest', os.path.getsize(f'{out}/manifest.json') // 1024, 'kB')
