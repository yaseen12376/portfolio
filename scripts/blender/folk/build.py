"""
Builds the cast: python scripts/blender/folk/build.py [--size 2048]

The shapes (cast.py) become light meshes; everything finer than a triangle
goes into one shared pair of pictures, a normal map and a shade map. Both are
worked out from the shapes themselves, not by shooting rays from one mesh to
another, so they come out clean. Leaves build/3d/_shared/folk/folk.npz (the
meshes, for people_build.py and the stills) and the two pictures.
"""
import hashlib
import os
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
OUT = os.path.join(ROOT, 'build', '3d', '_shared', 'folk')
BLENDER = os.environ.get('BLENDER', 'C:/Program Files/Blender Foundation/Blender 5.2/blender.exe')
sys.path.insert(0, HERE)

import cast as A  # noqa: E402
import clothes as K  # noqa: E402
import head as H  # noqa: E402
from forms import V, MIRROR, gradient, length, mesh, step, unit  # noqa: E402

T0 = time.time()
# Room in the picture beside cloth's 1 (every cloth is at 1, so that its weave is one size on everybody).
GROW = {'skin': 1.15, 'hair': .78, 'rubber': .7, 'leather': .9, 'gloss': .8, 'paper': .8, 'glass': 1.0, 'metal': .9}
# What may not unfold is laid out as a globe is, round this middle.
BALL = {'hair': (0, .010, 1.200), 'curls': (0, .010, 1.200), 'shell': (0, .010, 1.190), 'hand': tuple(K.J['wr.L'] + V(0, 0, -.045))}
CLOTH = ('knit', 'fine', 'twill', 'weave', 'fleece')


def say(*a):
    print('%4.0f s' % (time.time() - T0), *a, flush=True)


def _source(piece):
    files = ['forms.py'] + (['hair.py', 'head.py'] if piece.startswith('hair_') else ['clothes.py', 'head.py'] if piece.startswith(('body_', 'vest_')) else ['worn.py', 'head.py'] if piece in ('hat', 'cap', 'mask', 'glasses') else ['tools.py', 'clothes.py'])
    return b''.join(open(os.path.join(HERE, f), 'rb').read() for f in files)


def shape(key):
    """A part as many small triangles (kept until its source changes)."""
    p = A.PARTS[key]
    tag = hashlib.sha1(_source(p['piece']) + repr((np.round(p['lo'], 6).tolist(), np.round(p['hi'], 6).tolist(), p['h'])).encode()).hexdigest()[:16]
    f = os.path.join(OUT, 'dense', key.replace('/', '.') + '.npz')
    if os.path.exists(f):
        z = np.load(f)
        if str(z['tag']) == tag:
            return z['v'], z['q']
    v, q = mesh(p['low'] or p['f'], p['lo'], p['hi'], p['h'])
    np.savez(f, v=v, q=q, tag=tag)
    return v, q


def settle(f, v, n=3):
    """Points moved onto the surface."""
    v = v.astype(float)
    for _ in range(n):
        v = v - gradient(f, v) * np.clip(f(v), -.004, .004)[:, None]
    return v


def smooth_normals(v, q):
    m = np.cross(v[q[:, 1]] - v[q[:, 0]], v[q[:, 2]] - v[q[:, 0]])
    return unit(np.stack([np.bincount(q.ravel(), np.repeat(m[:, i], 3), len(v)) for i in range(3)], 1))


def no_scraps(L, near, gone, least=14):
    """A few faces cut off on their own join the panel beside them."""
    L = L.copy()
    for _ in range(3):
        mark, done = np.full(len(L), -1), True
        for i in range(len(L)):
            if mark[i] >= 0 or gone[i]:
                continue
            group, beside = [i], []
            mark[i] = i
            for f in group:
                for g in near[f]:
                    if gone[g]:
                        continue
                    if L[g] != L[i]:
                        beside.append(L[g])
                    elif mark[g] < 0:
                        mark[g] = i
                        group.append(g)
            if len(group) < least and beside:
                L[group] = np.bincount(beside).argmax()
                done = False
            elif len(group) < 5:
                gone[group] = True          # a crumb on its own
        if done:
            break
    return L


def label(key, v, q):
    """What nobody sees goes; each face that stays gets its panel, each point its bones, and how loose and how tinted it is."""
    p = A.PARTS[key]
    f = p['low'] or p['f']
    v = settle(f, v)
    n = smooth_normals(v, q) if p['bake'] else gradient(f, v, 1.2e-3)
    c = v[q].mean(1)
    m = unit(np.cross(v[q[:, 1]] - v[q[:, 0]], v[q[:, 2]] - v[q[:, 0]]))
    gone = np.zeros(len(q), bool)
    for g in A.solids(key):
        gone |= (g(v)[q] < -p['deep']).all(1) & (g(c) < -p['deep'])
    if p['inner']:
        gone |= p['inner'](c, m)
    L, grain = A.panel(p['shape'], c, m)
    edges = {}
    for i, t in enumerate(q):
        for a, b in ((0, 1), (1, 2), (2, 0)):
            edges.setdefault((min(t[a], t[b]), max(t[a], t[b])), []).append(i)
    near = [[] for _ in q]
    for e in edges.values():
        if len(e) == 2:
            near[e[0]].append(e[1])
            near[e[1]].append(e[0])
    for _ in range(4):        # neighbours vote, so a panel's edge runs clean
        L = np.array([np.bincount(L[[i] + near[i]]).argmax() for i in range(len(q))])
    L = no_scraps(L, near, gone)
    W = A.weights(p['bones'], v)
    names = list(W)
    M = np.column_stack([W[b] for b in names]).astype(float)
    if len(names) > 1:
        E = np.array(list(edges))
        for _ in range(3):
            s = np.zeros_like(M)
            np.add.at(s, E[:, 0], M[E[:, 1]])
            np.add.at(s, E[:, 1], M[E[:, 0]])
            M = .5 * M + .5 * s / np.maximum(np.bincount(E.ravel(), minlength=len(v)), 1)[:, None]
        np.put_along_axis(M, np.argsort(-M, 1)[:, 4:], 0, 1)
        M[M < .01] = 0
    M /= np.maximum(M.sum(1), 1e-9)[:, None]
    which = np.full(len(q), p['hand'])
    if p['under']:
        g, code = p['under']
        deep = (g(v)[q] < -.0035).all(1) & (g(c) < -.0035)
        if code is None:
            gone |= deep
        else:
            which[deep] = code
    region = np.full(len(q), A.REGIONS.index(p['region']))
    if p['patch']:
        region[p['patch'][0](c)] = A.REGIONS.index(p['patch'][1])
    keep = ~gone
    return dict(v=v, n=n, which=which[keep], q=q[keep], panel=L[keep], grain=grain[keep], region=region[keep], bones=names, weights=M, loose=np.zeros(len(v)) if p['loose'] is None else np.clip(p['loose'](v), 0, 1),
                tint=np.zeros(len(v)) if p['tint'] is None else np.clip(p['tint'](v), 0, 1))


def _labelled(a):
    return a[0], label(*a)


# ---------------------------------------------------------------- the two pictures

def _raster(uv, size):
    """Which triangle each texel is in, and where in it."""
    import numba

    @numba.njit(cache=False)
    def run(uv, size, tri, ba, bb):
        for i in range(len(uv)):
            x0, y0 = uv[i, 0, 0] * size - .5, uv[i, 0, 1] * size - .5
            x1, y1 = uv[i, 1, 0] * size - .5, uv[i, 1, 1] * size - .5
            x2, y2 = uv[i, 2, 0] * size - .5, uv[i, 2, 1] * size - .5
            det = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
            if abs(det) < 1e-9:
                continue
            for y in range(max(0, int(min(y0, y1, y2)) - 1), min(size - 1, int(max(y0, y1, y2)) + 2) + 1):
                for x in range(max(0, int(min(x0, x1, x2)) - 1), min(size - 1, int(max(x0, x1, x2)) + 2) + 1):
                    a = ((x - x0) * (y2 - y0) - (x2 - x0) * (y - y0)) / det
                    b = ((x1 - x0) * (y - y0) - (x - x0) * (y1 - y0)) / det
                    over = max(-a, -b, a + b - 1)
                    # Just outside counts too (a texel's width), where nothing else is: no gap at a seam.
                    if over <= 0 or (over * abs(det) ** .5 < .8 and tri[y, x] < 0):
                        tri[y, x], ba[y, x], bb[y, x] = i, a, b
    tri, ba, bb = np.full((size, size), -1, np.int32), np.zeros((size, size), np.float32), np.zeros((size, size), np.float32)
    run(uv.astype(np.float64), size, tri, ba, bb)
    return tri, ba, bb


def texels(a):
    """The normal (in the page's tangent frame) and the shade of some texels of one part."""
    key, P, N, T, B = a
    p = A.PARTS[key]
    f = p['f']
    x = P.astype(float)
    for _ in range(8):         # (the middle of a large triangle can lie 2 cm under the shape it stands for)
        x = x - N * np.clip(f(x), -.010, .010)[:, None] * .9
    n = gradient(f, x, 7e-4)
    if p['stuff'] == 'hair' and p['piece'].startswith('hair_'):
        s = A._hair(p['piece'][5:])[2]
        q = x - H.C
        u, side, own = s.across(q)
        wave = np.cos(u * 2 * np.pi / .0125 + own * 2.1) + .6 * np.cos(u * 2 * np.pi / .0088 + own * 1.3)          # (under four texels across they would step)
        n = unit(n - side * (.10 * wave)[:, None])           # the strands in a lock
    shade = np.zeros(len(x))
    for h, w in ((.0016, .22), (.0045, .30), (.011, .26), (.026, .18)):
        shade += w * np.clip(1 - f(x + n * h) / h, 0, 1)
    for g in A.solids(key):
        here = g(x)
        for h, w in ((.004, .20), (.014, .26), (.030, .20)):
            there = g(x + n * h)
            shade += w * np.clip(1 - there / h, 0, 1) * np.clip((.8 - (there - here) / h) / .6, 0, 1)        # (what lies under it takes no light from it)
    # Onto the frame three.js works out on the page from the texture's directions.
    M = np.stack([T, B, N], -1)
    t = np.linalg.solve(M + 1e-9 * np.eye(3), n[..., None])[..., 0]
    t[:, 2] = np.maximum(t[:, 2], .12)
    return unit(t).astype(np.float32), np.clip(1 - (.45 if p['stuff'] == 'skin' else .78) * shade, .16, 1).astype(np.float32)


def frame(P, N, uv, tri):
    """Tangent and bitangent at each texel, exactly as three.js getTangentFrame() does (uv with v downward, as in the glTF)."""
    e1, e2 = P[tri, 1] - P[tri, 0], P[tri, 2] - P[tri, 0]
    g = np.stack([uv[..., 0], 1 - uv[..., 1]], -1)
    d1, d2 = g[tri, 1] - g[tri, 0], g[tri, 2] - g[tri, 0]
    a, b = np.cross(e2, N), np.cross(N, e1)
    T = a * d1[:, :1] + b * d2[:, :1]
    B = a * d1[:, 1:] + b * d2[:, 1:]
    k = 1 / np.sqrt(np.maximum(np.maximum((T * T).sum(1), (B * B).sum(1)), 1e-30))[:, None]
    return T * k, B * k


def spread(img, have, n=10):
    """Colours carried out past the edges, so that no seam shows when the picture is made smaller."""
    from scipy.ndimage import distance_transform_edt
    d, (iy, ix) = distance_transform_edt(~have, return_indices=True)
    out = img[iy, ix]
    out[d > n * 4] = img[have].mean(0) if img.ndim == 2 else np.array([0, 0, 1.0])
    return out


def blender(mode, src, dst):
    env = {k: v for k, v in os.environ.items() if not k.startswith('PYTHON')}
    r = subprocess.run([BLENDER, '-b', '--factory-startup', '--python', os.path.join(HERE, 'blender_steps.py'), '--', mode, src, dst], capture_output=True, text=True, env=env)
    if r.returncode or 'Traceback' in r.stdout + r.stderr:
        raise SystemExit((r.stdout + r.stderr)[-3000:])
    print('\n'.join(x for x in r.stdout.splitlines() if x.startswith(('UNFOLDED', 'Warning', 'FLAT'))))


def eyes():
    """Both eyes and the lights in them, as they are: [v, n, q, region, stuff, tint]."""
    v, q, reg, lum = H.eye_mesh(22)
    out_v, out_n, out_q, out_r, out_s, out_t = [], [], [], [], [], []
    R = A.REGIONS.index
    at = 0
    o = H.EC - H.EN * H.EYE_IN
    for s in (1, -1):
        w = v * V(s, 1, 1)
        e = (v - o) @ np.stack([H.ES, H.EN, H.EU], 1)
        n = unit(e / H.EYE_R ** 2) @ np.stack([H.ES, H.EN, H.EU]) * V(s, 1, 1)
        out_v.append(w + H.C), out_n.append(n), out_q.append((q if s > 0 else q[:, ::-1]) + at)
        out_r += [R(r) for r in reg]
        out_s += [A.STUFF.index('gloss')] * len(q)
        out_t += [l / 2 for l in lum]
        at += len(w)
        for (cx, cz), rx, rz in H.glints():
            a = np.linspace(0, 2 * np.pi, 13)[:-1]
            x, z = np.r_[cx * s, cx * s + rx * np.cos(a)], np.r_[cz, cz + rz * np.sin(a)]
            xx = x * s
            y = H.EYE_R[1] * np.sqrt(np.maximum(0, 1 - (xx / H.EYE_R[0]) ** 2 - (z / H.EYE_R[2]) ** 2)) + .0012
            w = (o + xx[:, None] * H.ES + y[:, None] * H.EN + z[:, None] * H.EU) * V(s, 1, 1) + H.C
            t = np.array([[0, j + 1, (j + 1) % 12 + 1] for j in range(12)])
            m = np.cross(w[t[0, 1]] - w[0], w[t[0, 2]] - w[0]) @ (H.EN * V(s, 1, 1))
            out_v.append(w), out_n.append(np.tile(H.EN * V(s, 1, 1), (len(w), 1))), out_q.append((t if m > 0 else t[:, ::-1]) + at)
            out_r += [R('white')] * 12
            out_s += [A.STUFF.index('glow')] * 12
            out_t += [1.0] * 12
            at += len(w)
    return np.concatenate(out_v), np.concatenate(out_n), np.concatenate(out_q), np.array(out_r), np.array(out_s), np.array(out_t)


def main():
    size = int(sys.argv[sys.argv.index('--size') + 1]) if '--size' in sys.argv else 2048
    os.makedirs(os.path.join(OUT, 'dense'), exist_ok=True)
    tmp = lambda n: os.path.join(OUT, n)
    keys = list(A.PARTS)
    own = [k for k in keys if not A.PARTS[k]['same']]
    with ProcessPoolExecutor(6) as pool:
        big = sorted(own, key=lambda k: -A.PARTS[k]['tris'])
        d = {}
        for k, (v, q) in zip(big, pool.map(shape, big)):
            if not len(q):
                raise SystemExit(f'{k} is empty')
            if A.PARTS[k]['fine']:
                d[k + '/fine'] = np.clip(A.PARTS[k]['fine'](v), 0, 1).astype(np.float32)
            d[k + '/v'], d[k + '/q'], d[k + '/tris'] = v, q, A.PARTS[k]['tris']
        np.savez(tmp('dense.npz'), **d)
        say('shaped', len(own), 'parts,', sum(len(d[k + '/q']) for k in own), 'triangles')
        blender('lighten', tmp('dense.npz'), tmp('light.npz'))
        Z = np.load(tmp('light.npz'))
        say('lightened to', sum(len(Z[k + '/q']) for k in own))
        G = dict(pool.map(_labelled, [(k, Z[k + '/v'], Z[k + '/q']) for k in big]))
        say('labelled; kept', sum(len(G[k]['q']) for k in own), {k: len(G[k]['q']) for k in own if len(G[k]['q']) > 1.15 * A.PARTS[k]['tris']})
        # All that is baked, laid out together.
        baked = [k for k in own if A.PARTS[k]['bake']]
        base, n, face0, f0 = {}, 0, {}, 0
        for k in baked:
            base[k], face0[k] = n, f0
            n += len(G[k]['v'])
            f0 += len(G[k]['q'])
        cut = np.concatenate([G[k]['panel'] + 32 * i for i, k in enumerate(baked)])
        np.savez(tmp('flat_in.npz'), v=np.concatenate([G[k]['v'] for k in baked]), q=np.concatenate([G[k]['q'] + base[k] for k in baked]), panel=cut, grain=np.concatenate([G[k]['grain'] for k in baked]),
                 grow=np.concatenate([np.full(len(G[k]['q']), GROW.get(A.PARTS[k]['stuff'], 1.0)) for k in baked]), ball=np.array([BALL.get(A.PARTS[k]['shape'], (0, 0, 0)) for k in baked], float))
        print('parts', dict(enumerate(baked)))
        blender('unfold', tmp('flat_in.npz'), tmp('flat.npz'))
        uv = np.load(tmp('flat.npz'))['uv'].astype(float)
        uv = .004 + uv * .985          # (the last corner stays empty: what has no picture of its own points there)
        P = np.concatenate([G[k]['v'][G[k]['q']] for k in baked])
        N = np.concatenate([G[k]['n'][G[k]['q']] for k in baked])
        a3 = length(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]))
        a2 = np.abs((uv[:, 1, 0] - uv[:, 0, 0]) * (uv[:, 2, 1] - uv[:, 0, 1]) - (uv[:, 1, 1] - uv[:, 0, 1]) * (uv[:, 2, 0] - uv[:, 0, 0]))
        cloth = np.concatenate([np.full(len(G[k]['q']), A.PARTS[k]['stuff'] in CLOTH) for k in baked])
        metres = float(np.sqrt(a3[cloth].sum() / a2[cloth].sum()))
        ratio = np.sqrt(a2 / np.maximum(a3, 1e-12)) * metres
        say('laid out: %.0f %% of the picture, %.2f mm a texel, cloth stretched %.2f to %.2f' % (100 * a2.sum() / 2, 1000 * metres / size, *np.percentile(ratio[cloth], [3, 97])))
        tri, ba, bb = _raster(uv, size)
        have = tri >= 0
        yy, xx = np.nonzero(have)
        t, a, b = tri[have], ba[have][:, None], bb[have][:, None]
        a, b = np.clip(a, -.5, 1.5), np.clip(b, -.5, 1.5)
        X = P[t, 0] * (1 - a - b) + P[t, 1] * a + P[t, 2] * b
        M = unit(N[t, 0] * (1 - a - b) + N[t, 1] * a + N[t, 2] * b)
        T, B = frame(P, M, uv, t)
        jobs, where = [], []
        for k in baked:
            i = np.nonzero((t >= face0[k]) & (t < face0[k] + len(G[k]['q'])))[0]
            for j in range(0, len(i), 60000):
                s = i[j:j + 60000]
                jobs.append((k, X[s], M[s], T[s], B[s]))
                where.append(s)
        nor, sh = np.zeros((len(t), 3), np.float32), np.zeros(len(t), np.float32)
        for s, (m, g) in zip(where, pool.map(texels, jobs)):
            nor[s], sh[s] = m, g
        say('pictures worked out', len(t), 'texels')
    from PIL import Image
    full = np.zeros((size, size, 3), np.float32)
    full[yy, xx] = nor
    grey = np.ones((size, size), np.float32)
    grey[yy, xx] = sh
    full, grey = spread(full, have), spread(grey, have)
    c = size - max(8, size // 128)         # the plain corner
    full[c:, c:], grey[c:, c:] = (0, 0, 1), 1.0
    Image.fromarray((np.clip(full * .5 + .5, 0, 1) * 255 + .5).astype(np.uint8)[::-1]).save(tmp('normal.png'))
    Image.fromarray((np.clip(grey, 0, 1) * 255 + .5).astype(np.uint8)[::-1]).save(tmp('shade.png'))
    # The pieces: parts joined, twins mirrored.
    plain = np.full(2, 1 - .25 * max(8, size // 128) / size)
    out, bones = {}, ['hips', 'spine', 'chest', 'neck', 'head'] + [f'{b}.{s}' for s in 'LR' for b in ('upperarm', 'forearm', 'hand', 'thigh', 'shin', 'foot')]
    for piece in dict.fromkeys(A.PARTS[k]['piece'] for k in keys):
        V_, N_, Q_, U_, C_, W_ = [], [], [], [], [], []
        at = 0

        def put(v, n, q, u, code, w):
            nonlocal at
            V_.append(v), N_.append(n), Q_.append(q + at), U_.append(u), C_.append(code), W_.append(w)
            at += len(v)
        for k in [k for k in keys if A.PARTS[k]['piece'] == piece]:
            p, k0 = A.PARTS[k], A.PARTS[k]['same'] or k
            g = G[k0]
            q = g['q']
            u = uv[face0[k0]:face0[k0] + len(q)] if p['bake'] else np.tile(plain, (len(q), 3, 1))
            stuff = np.full(len(q), A.STUFF.index(p['stuff']))
            stuff[g['region'] != A.REGIONS.index(p['region'])] = A.STUFF.index('gloss')
            for right in ((False, True) if p['twin'] else (False,)):
                w = np.zeros((len(g['v']), len(bones)), np.float32)
                for i, b in enumerate(g['bones']):
                    w[:, bones.index(b[:-1] + 'R' if right and b.endswith('.L') else b)] = g['weights'][:, i]
                f = (MIRROR if right else V(1, 1, 1))
                # r: region and stuff; g: how loosely it hangs; b: tint; a: which hand this is and whether open or closed, or that a vest covers it
                code = np.stack([np.broadcast_to((g['region'] * 16 + stuff)[:, None], q.shape) / 255, g['loose'][q], g['tint'][q], np.broadcast_to((g['which'] + 2 * right * (p['hand'] > 0))[:, None] * 50 / 255, q.shape)], -1)
                o = [0, 2, 1] if right else [0, 1, 2]
                put(g['v'] * f, g['n'] * f, q[:, o], u[:, o], code[:, o], w)
        if piece.startswith('body_'):
            v, n, q, r, s, tint = eyes()
            w = np.zeros((len(v), len(bones)), np.float32)
            w[:, bones.index('head')] = 1
            put(v, n, q, np.tile(plain, (len(q), 3, 1)), np.stack([np.repeat((r * 16 + s)[:, None], 3, 1) / 255, np.zeros(q.shape), np.repeat(tint[:, None], 3, 1), np.zeros(q.shape)], -1), w)
        v, q = np.concatenate(V_), np.concatenate(Q_)
        used = np.unique(q)
        back = np.zeros(len(v), int)
        back[used] = np.arange(len(used))
        for n_, x in (('v', v[used]), ('n', np.concatenate(N_)[used]), ('q', back[q]), ('uv', np.concatenate(U_)), ('code', np.concatenate(C_)), ('w', np.concatenate(W_)[used])):
            out[f'{piece}/{n_}'] = x.astype(np.int32 if n_ == 'q' else np.float32)
    np.savez(tmp('folk.npz'), bones=np.array(bones), metres=metres, on=np.array([f'{k}={v}' for k, v in A.ON.items()]), gripped=np.array(A.GRIPPED), hair=np.array(list(A.HAIR)), **out)
    say('pieces', {k[:-2]: len(x) for k, x in out.items() if k.endswith('/q')})


if __name__ == '__main__':
    main()
