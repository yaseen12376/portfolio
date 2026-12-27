"""Clothes, hands and shoes in Blender: takes the draped garments (clothes.py), adds what a cloth simulation cannot
give (ribbed collar, cuffs and hem, seams, wool fibres, buttons, pockets, soles, fingernails) and their materials.
Called by look.py. Sizes are at human size times `s` (the candidate's size, see clothes.py)."""
import math
import os

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from models import LIKE, SIZE, TOON, WEAR, real, NECK

F = np.float32
MAROON = (0.160, 0.0110, 0.023)
# colours (linear), knit tile at human size, how many ribs (collar, cuff, hem)
LOOK = {
    'A': dict(knit=(0.165, 0.0110, 0.023), tile=0.86, ribs=(60, 34, 104), trouser=(0.034, 0.035, 0.044), leather='espresso'),
    'B': dict(knit=MAROON, tile=0.62, ribs=(66, 38, 120), trouser=(0.040, 0.041, 0.047), leather='cognac', coat=(0.085, 0.083, 0.088)),
    'C': dict(knit=(0.145, 0.0105, 0.021), tile=0.46, ribs=(74, 42, 132), trouser=(0.034, 0.034, 0.039), leather='espresso'),
    'D': dict(knit=(0.165, 0.0110, 0.023), tile=0.70, ribs=(84, 36, 112), trouser=(0.027, 0.041, 0.074), leather='white'),
    'E': dict(knit=(0.150, 0.0105, 0.022), tile=0.50, ribs=(92, 42, 128), trouser=(0.020, 0.028, 0.050), leather='white', coat=(0.030, 0.036, 0.030)),
    'F': dict(knit=(0.155, 0.0110, 0.022), tile=0.56, ribs=(70, 40, 126), trouser=(0.026, 0.027, 0.032), leather='black', coat=(0.330, 0.190, 0.095)),
}
LOOK.update({_c: dict(LOOK[_l]) for _c, _l in LIKE.items()})
LOOK['U'].update(ribs=(76, 34, 104), trouser=LOOK['D']['trouser'], leather='white')
for _c, _l in LOOK.items():
    _l.update(shoe=WEAR[_c]['shoe'], **{k: v for k, v in WEAR[_c].items() if k != 'shoe'})


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def ss(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


# -------------------------------------------------------------- materials
def tex(L, n, name, m, uv, scale, raw):
    im = bpy.data.images.load(os.path.join(L.ASSETS, name, f'{name}_{m}_4k.jpg'), check_existing=True)
    if raw:
        im.colorspace_settings.name = 'Non-Color'
    mp = n.node('Mapping', {'Vector': uv, 'Scale': (scale,) * 3})
    t = n.node('TexImage', {'Vector': mp.outputs[0]})
    t.image = im
    return t.outputs[0]


def fabric(L, name, src, color, tile, mean, vary=0.8, nrm=1.0, rough=0.9, sheen=0.5, tint=None, bump=0.0006, seam=True, back=None):
    """A woven or knitted cloth from its scan: the scan's light and dark over our colour, its normals, a soft sheen."""
    n = L.Nodes(name)
    uv = n.node('UVMap').outputs[0]
    d = n.node('RGBToBW', {'Color': tex(L, n, src, 'Diffuse', uv, 1 / tile, False)}).outputs[0]
    f = n.math('MULTIPLY_ADD', n.math('SUBTRACT', n.math('DIVIDE', d, mean), 1.0), vary, 1.0)
    big = n.noise(n.node('TexCoord').outputs['Object'], 9 / tile, 3, 0.6)
    f = n.math('MULTIPLY', f, n.math('MULTIPLY_ADD', big, 0.30, 0.85))
    c = n.node('VectorMath', {0: color, 'Scale': f}, operation='SCALE').outputs[0]
    h = tex(L, n, src, 'Displacement', uv, 1 / tile, True)
    nm = n.node('NormalMap', {'Color': tex(L, n, src, 'nor_gl', uv, 1 / tile, True), 'Strength': nrm}).outputs[0]
    if seam:
        s = n.math('ABSOLUTE', n.math('SUBTRACT', n.attr('arm'), 0.5))
        g = n.ramp(s, 0.050, 0.0)
        h = n.math('SUBTRACT', h, n.math('MULTIPLY', g, 1.6))
        c = n.mix(n.math('MULTIPLY', g, 0.45), c, tuple(x * 0.35 for x in color))
    bp = n.node('Bump', {'Height': h, 'Strength': 0.6, 'Distance': bump, 'Normal': nm})
    b = n.node('BsdfPrincipled', {'Base Color': c, 'Roughness': rough, 'Specular IOR Level': 0.18, 'Sheen Weight': sheen, 'Sheen Roughness': 0.45,
                                  'Sheen Tint': (*[min(1, 0.35 + 2.2 * x) for x in (tint or color)], 1), 'Normal': bp.outputs[0]})
    return n.surface(b.outputs[0])


def trouser_cloth(L, kind, color, tile, turn, s):
    """Trousers: wool with a pressed crease, or denim with its twill, fades and yellow stitching. Seams run down both sides.
    turn: the cloth coordinate once round a leg (0 at the front)."""
    n = L.Nodes('trousers')
    uv = n.node('UVMap').outputs[0]
    sp = n.node('SeparateXYZ', {0: uv}); a = n.math('FRACT', n.math('ADD', n.math('DIVIDE', sp.outputs[0], turn), 1.0))
    off = lambda c: n.math('MULTIPLY', n.math('ABSOLUTE', n.math('SUBTRACT', a, c)), turn)                 # metres round the leg from a line
    seam = n.math('MINIMUM', off(0.25), off(0.75)); hem = n.attr('hem')
    line = lambda d, at, w: n.ramp(n.math('ABSOLUTE', n.math('SUBTRACT', d, at)), w, 0.0)
    d = n.node('RGBToBW', {'Color': tex(L, n, 'poly_wool_herringbone', 'Diffuse', uv, 1 / tile, False)}).outputs[0]
    co = n.node('TexCoord').outputs['Object']
    big = n.noise(co, 7 / s, 3, 0.6)
    g_seam = line(seam, 0.0, 0.0022 * s)
    if kind == 'denim':
        f = n.math('MULTIPLY_ADD', n.math('SUBTRACT', big, 0.5), 0.55, 1.0)
        c = n.node('VectorMath', {0: color, 'Scale': f}, operation='SCALE').outputs[0]
        # The weave: a steep diagonal, dark warp over pale weft, with uneven yarns.
        tw = n.math('SINE', n.math('MULTIPLY', n.math('ADD', n.math('MULTIPLY', sp.outputs[0], 1.0), n.math('MULTIPLY', sp.outputs[1], 0.62)), 6.283 / (0.0030 * s)))
        yarn = n.noise(n.node('VectorMath', {0: uv, 1: (1100 / s, 45 / s, 0.0)}, operation='MULTIPLY').outputs[0], 1.0, 2, 0.6)
        pale = tuple(min(1, 0.42 * x ** 0.55 + 0.03) for x in color)
        c = n.mix(n.math('MULTIPLY', n.ramp(tw, 0.1, 1.0), 0.26), c, pale)
        c = n.mix(n.ramp(yarn, 0.52, 0.80, 0, 0.30), c, pale)
        c = n.mix(n.math('MULTIPLY', n.attr('fade'), n.math('MULTIPLY_ADD', big, 0.5, 0.30)), c, pale)
        # Seams and the hem are worn pale at their edges, with two rows of stitching beside them.
        c = n.mix(n.math('MULTIPLY', n.math('MAXIMUM', line(seam, 0.0030 * s, 0.0030 * s), line(hem, 0.002 * s, 0.004 * s)), 0.35), c, pale)
        st = n.math('MAXIMUM', line(seam, 0.0052 * s, 0.0008 * s), line(hem, 0.0150 * s, 0.0009 * s))
        dash = n.ramp(n.math('SINE', n.math('MULTIPLY', n.math('ADD', sp.outputs[0], sp.outputs[1]), 6.283 / (0.0042 * s))), -0.55, -0.25)
        c = n.mix(n.math('MULTIPLY', st, n.math('MULTIPLY', dash, 0.85)), c, (0.42, 0.20, 0.055))
        h = n.math('SUBTRACT', n.math('ADD', n.math('MULTIPLY', tw, 0.35), n.math('MULTIPLY', yarn, 0.5)), n.math('ADD', n.math('MULTIPLY', g_seam, 2.2), n.math('MULTIPLY', line(hem, 0.0165 * s, 0.0016 * s), 1.4)))
        nm = None; rough, sheen, dist = 0.88, 0.12, 0.0006 * s
    else:
        f = n.math('MULTIPLY', n.math('MULTIPLY_ADD', n.math('SUBTRACT', n.math('DIVIDE', d, 0.18), 1.0), 0.95, 1.0), n.math('MULTIPLY_ADD', big, 0.30, 0.85))
        c = n.node('VectorMath', {0: color, 'Scale': f}, operation='SCALE').outputs[0]
        c = n.mix(n.math('MULTIPLY', g_seam, 0.55), c, tuple(x * 0.30 for x in color))
        crease = n.math('MULTIPLY', n.ramp(n.math('MINIMUM', off(0.0), n.math('MINIMUM', off(1.0), off(0.5))), 0.0090 * s, 0.0), n.attr('press'))
        c = n.mix(n.math('MULTIPLY', crease, 0.10), c, tuple(min(1, x * 1.8) for x in color))
        h = n.math('SUBTRACT', n.math('ADD', tex(L, n, 'poly_wool_herringbone', 'Displacement', uv, 1 / tile, True), n.math('MULTIPLY', crease, 1.8)), n.math('MULTIPLY', g_seam, 1.6))
        nm = n.node('NormalMap', {'Color': tex(L, n, 'poly_wool_herringbone', 'nor_gl', uv, 1 / tile, True), 'Strength': 0.8}).outputs[0]; rough, sheen, dist = 0.86, 0.28, 0.0008 * s
    bi = {'Height': h, 'Strength': 0.7, 'Distance': dist}
    if nm is not None:
        bi['Normal'] = nm
    b = n.node('BsdfPrincipled', {'Base Color': c, 'Roughness': rough, 'Specular IOR Level': 0.16, 'Sheen Weight': sheen, 'Sheen Roughness': 0.45,
                                  'Sheen Tint': (*[min(1, 0.35 + 2.2 * x) for x in color], 1), 'Normal': n.node('Bump', bi).outputs[0]})
    return n.surface(b.outputs[0])


def leather(L, color, rough, s):
    n = L.Nodes('leather')
    co = n.node('TexCoord').outputs['Object']
    uv = n.node('UVMap').outputs[0]
    t = 0.16 * s
    d = n.node('RGBToBW', {'Color': tex(L, n, 'brown_leather', 'Diffuse', uv, 1 / t, False)}).outputs[0]
    c = n.node('VectorMath', {0: color, 'Scale': n.math('MULTIPLY_ADD', n.math('SUBTRACT', n.math('DIVIDE', d, 0.20), 1.0), 0.35, 1.0)}, operation='SCALE').outputs[0]
    # burnished: darker at the toe and low on the sides
    c = n.mix(n.math('MULTIPLY', n.attr('burn'), 0.60), c, tuple(x * 0.30 for x in color))
    nm = n.node('NormalMap', {'Color': tex(L, n, 'brown_leather', 'nor_gl', uv, 1 / t, True), 'Strength': 0.35}).outputs[0]
    wob = n.noise(co, 26 / s, 3, 0.5)
    b = n.node('BsdfPrincipled', {'Base Color': c, 'Roughness': n.math('MULTIPLY_ADD', wob, 0.18, rough - 0.08), 'Coat Weight': 0.35, 'Coat Roughness': 0.18,
                                  'Normal': n.node('Bump', {'Height': wob, 'Strength': 0.25, 'Distance': 0.002 * s, 'Normal': nm}).outputs[0]})
    return n.surface(b.outputs[0])


def plain(L, name, color, rough, coat=0.0, spec=0.5):
    n = L.Nodes(name)
    return n.surface(n.node('BsdfPrincipled', {'Base Color': color, 'Roughness': rough, 'Coat Weight': coat, 'Coat Roughness': 0.12, 'Specular IOR Level': spec}).outputs[0])


def fibre_mat(L, name, color):
    n = L.Nodes(name)
    h = n.node('BsdfHairPrincipled', {'Color': color, 'Roughness': 0.55, 'Radial Roughness': 0.7, 'IOR': 1.45}, model='CHIANG', parametrization='COLOR')
    return n.surface(h.outputs[0])


# ----------------------------------------------------------------- meshes
def set_uv(ob, uv):
    """Per corner, in metres."""
    l = ob.data.uv_layers.new(name='UVMap')
    l.uv.foreach_set('vector', np.asarray(uv, F).ravel())


def tube_uv(P, Q, a, b, tile, front=(0, -1.0, 0)):
    """Per-corner cloth coordinates round an axis: across in u (a whole number of tiles, so it closes), along in v."""
    ax = unit(np.asarray(b, float) - a); f = np.asarray(front, float); f = unit(f - ax * (f @ ax)); g = np.cross(ax, f)
    p = P - a; t = p @ ax; th = np.arctan2(p @ g, p @ f)
    r = np.median(np.hypot(p @ g, p @ f)); turns = max(1, round(2 * np.pi * r / tile))
    T = th[Q]; T = np.where(T - T[:, :1] > np.pi, T - 2 * np.pi, np.where(T - T[:, :1] < -np.pi, T + 2 * np.pi, T))
    return np.stack([T / (2 * np.pi) * turns * tile, -t[Q]], -1)


def loops_of(d):
    return [d[f'loop{i}'] for i in range(int(d['nloops']))]


def resample(P, n, closed=True):
    Q = np.vstack([P, P[:1]]) if closed else P
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))])
    u = np.linspace(0, s[-1], n, endpoint=not closed)
    return np.stack([np.interp(u, s, Q[:, c]) for c in range(3)], 1)


def by_angle(P, n, c=None, ax=None, start=(0, 1.0, 0)):
    """A ring's points at n even angles about its centre (start direction = angle 0)."""
    c = P.mean(0) if c is None else c
    if ax is None:
        ax = unit(np.linalg.svd(P - P.mean(0))[2][2]); ax = ax * np.sign(ax[2] + 1e-9)
    f = np.asarray(start, float); f = unit(f - ax * (f @ ax)); g = np.cross(ax, f)
    th = np.arctan2((P - c) @ g, (P - c) @ f); o = np.argsort(th)
    T = np.concatenate([th[o] - 2 * np.pi, th[o], th[o] + 2 * np.pi]); Q = np.concatenate([P[o]] * 3)
    u = np.linspace(-np.pi, np.pi, n, endpoint=False)
    return np.stack([np.interp(u, T, Q[:, k]) for k in range(3)], 1), u, ax


def loft(rows, closed=True):
    """(R, N, 3) rows of points as a quad mesh, with (along, across) indices."""
    R, N, _ = rows.shape
    i, j = np.meshgrid(np.arange(R - 1), np.arange(N if closed else N - 1), indexing='ij')
    a = i * N + j; b = i * N + (j + 1) % N
    return rows.reshape(-1, 3), np.stack([a, b, b + N, a + N], -1).reshape(-1, 4)


def ribbed(L, name, S, E, prof, ribs, amp, mat, tile, wave=0.0, seed=0, closed=True):
    """A ribbed band between two rings (N,3), or two open lines: prof = [(t from S to E, how far out)]. The ribs are real."""
    N = len(S)
    prof = np.array(prof, float)
    # densify the profile along its length
    seg = np.linalg.norm(np.diff(prof * [np.linalg.norm(E - S, axis=1).mean(), 1], axis=0), axis=1)
    s = np.concatenate([[0], np.cumsum(seg)]); m = max(24, int(s[-1] / (0.0022 * L._s)))
    u = np.linspace(0, s[-1], m); t, o = np.interp(u, s, prof[:, 0]), np.interp(u, s, prof[:, 1])
    for _ in range(3):
        t[1:-1] = 0.5 * t[1:-1] + 0.25 * (t[:-2] + t[2:]); o[1:-1] = 0.5 * o[1:-1] + 0.25 * (o[:-2] + o[2:])
    ax = unit((E - S).mean(0))
    tan = unit(np.roll(S, -1, 0) - np.roll(S, 1, 0)) if closed else unit(np.gradient(S, axis=0)); out = unit(np.cross(tan, ax))
    if ((S - S.mean(0)) * out).sum() < 0:
        out = -out
    th = np.arange(N) / N * 2 * np.pi
    rng = np.random.default_rng(seed); ph = rng.uniform(0, 6.28, 6)
    w = wave * (np.sin(2 * th + ph[0]) * 0.5 + np.sin(3 * th + ph[1]) * 0.35 + np.sin(5 * th + ph[2]) * 0.2)
    rb = np.cos(ribs * th); rb = np.sign(rb) * np.abs(rb) ** 0.7
    # ribs push along the band's own surface normal
    dt, do = np.gradient(t * np.linalg.norm(E - S, axis=1).mean()), np.gradient(o); ln = np.hypot(dt, do) + 1e-9
    na, no = -do / ln, dt / ln
    sg = 1.0
    rows = S[None] + (E - S)[None] * (t[:, None, None] + (w[None, :, None] * 1.2 * np.clip(t, 0, 1)[:, None, None] / max(np.linalg.norm(E - S, axis=1).mean(), 1e-6))) \
        + out[None] * (o[:, None, None] + w[None, :, None]) + (out[None] * no[:, None, None] + ax * na[:, None, None]) * (amp * rb[None, :, None] * sg)
    v, q = loft(rows, closed)
    ob = L.mesh(name, v, q, mat, {'arm': np.zeros(len(v))})
    # cloth coordinates: across and along, closing on a whole tile
    turns = max(1, round(np.linalg.norm(np.diff(S, axis=0), axis=1).sum() / tile))
    jj = (q % N).astype(float); jj[:, 1:3] = np.where(jj[:, 1:3] < jj[:, :1], jj[:, 1:3] + N, jj[:, 1:3])
    set_uv(ob, np.stack([jj / N * turns * tile, u[q // N]], -1).reshape(-1, 2))
    return ob


def fibres(L, obs, n, length, r, mat, rng):
    """Short loose wool standing off the cloth; it softens the outline and catches the rim light."""
    V, N = zip(*[L.evaluated(o) for o in obs])
    V, N = np.concatenate(V).astype(float), unit(np.concatenate(N).astype(float))
    i = rng.integers(0, len(V), n)
    p = V[i] + rng.normal(0, 0.0016 * L._s, (n, 3)); nn = N[i]
    d = unit(nn * rng.uniform(0.2, 1.0, (n, 1)) + rng.normal(0, 0.55, (n, 3)))
    b = unit(np.cross(d, rng.normal(0, 1, (n, 3)))); c = np.cross(d, b)
    ln = length * rng.uniform(0.35, 1.0, (n, 1, 1)) * L._s
    u = np.linspace(0, 1, 7)[None, :, None]
    a = rng.uniform(0.8, 3.6, (n, 1, 1))
    P = p[:, None] + ln * (d[:, None] * u * 0.75 + b[:, None] * 0.35 * np.sin(a * u) + c[:, None] * 0.35 * (1 - np.cos(a * u)))
    import groom
    R = np.repeat((r * L._s * (1 - 0.6 * np.linspace(0, 1, 7)))[None], n, 0) * rng.uniform(0.7, 1.3, (n, 1))
    groom.curves(L, 'fibres', P.astype(F), R.astype(F), mat)


def bvh(V, Q):
    return BVHTree.FromPolygons(V.tolist(), Q.tolist())


# ------------------------------------------------------------------ parts
def delete_faces(ob, keep):
    """The object's mesh again with only these faces. (Rebuilt from arrays: BMesh hangs on quads that repeat a corner.)"""
    me = ob.data; keep = np.asarray(keep, bool)
    nl, nv = len(me.loops), len(me.vertices)
    vi = np.empty(nl, np.int32); me.loops.foreach_get('vertex_index', vi)
    lt = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get('loop_total', lt)
    pl = np.repeat(np.arange(len(lt)), lt); ls = np.concatenate([[0], np.cumsum(lt)[:-1]])
    nx = np.arange(nl) + 1; nx[ls + lt - 1] = ls
    ok = keep[pl] & (vi != vi[nx])
    used, inv = np.unique(vi[ok], return_inverse=True)
    n_ = np.bincount(pl[ok], minlength=len(lt)); n_ = n_[n_ > 0]
    co = np.empty(nv * 3, F); me.vertices.foreach_get('co', co)
    new = bpy.data.meshes.new(me.name)
    new.vertices.add(len(used)); new.vertices.foreach_set('co', co.reshape(-1, 3)[used].ravel())
    new.loops.add(len(inv)); new.loops.foreach_set('vertex_index', inv.astype(np.int32))
    new.polygons.add(len(n_)); new.polygons.foreach_set('loop_start', np.concatenate([[0], np.cumsum(n_)[:-1]]).astype(np.int32))
    new.update(calc_edges=True); new.polygons.foreach_set('use_smooth', np.ones(len(n_), bool))
    for at in me.attributes:
        if at.domain == 'POINT' and at.data_type in ('FLOAT', 'FLOAT_VECTOR') and at.name != 'position':
            d_, key = (1, 'value') if at.data_type == 'FLOAT' else (3, 'vector')
            x = np.empty(nv * d_, F); at.data.foreach_get(key, x)
            new.attributes.new(at.name, at.data_type, 'POINT').data.foreach_set(key, x.reshape(nv, d_)[used].ravel())
    for m in me.materials:
        new.materials.append(m)
    ob.data = new


def nails(L, tree, v, q, wrist, tip_dir, back, s, mat, film, tint=None):
    """Five nail plates laid on the fingertips; with tint (points, amounts) the nails are there and only get their colour."""
    # Fingertips: the points farthest along the hand from the wrist, one per finger (farthest over the mesh's edges).
    import heapq
    e = np.unique(np.sort(np.concatenate([q[:, [0, 1]], q[:, [1, 2]], q[:, [2, 3]], q[:, [3, 0]]]), 1), axis=0)
    nb = [[] for _ in v]
    for a, b in e.tolist():
        w = float(np.linalg.norm(v[a] - v[b])); nb[a].append((b, w)); nb[b].append((a, w))
    st = int(np.argmin(np.linalg.norm(v - wrist, axis=1))); D = np.full(len(v), 1e9); D[st] = 0; h = [(0.0, st)]
    while h:
        d, a = heapq.heappop(h)
        if d > D[a]:
            continue
        for b, w in nb[a]:
            if d + w < D[b]:
                D[b] = d + w; heapq.heappush(h, (d + w, b))
    D[D > 1e8] = 0
    along = (v - wrist) @ tip_dir
    tips = []
    for i in np.argsort(-D):
        if along[i] < 0.045 * s:
            continue
        if all(np.linalg.norm(v[i] - v[t]) > (0.016 if not film else 0.017) * s * (1.2 if film else 1) for t in tips):
            if all(D[b] <= D[i] + 1e-9 for b, _ in nb[i]):
                tips.append(int(i))
        if len(tips) == 5:
            break
    if len(tips) < 5:
        print('BODY nails: found', len(tips), 'fingertips')
    thumb = min(tips, key=lambda i: D[i]) if tips else None
    for t in tips:
        # this finger's end only: near over the skin, not through the air to the next finger
        far = 0.030 * s * (1.25 if film else 1); G = {t: 0.0}; h = [(0.0, t)]
        while h:
            d, a = heapq.heappop(h)
            for b, w in (nb[a] if d <= G[a] else ()):
                if d + w < min(far, G.get(b, 1e9)):
                    G[b] = d + w; heapq.heappush(h, (d + w, b))
        near = v[list(G)]
        ax = unit(v[t] - near.mean(0))
        up = back - ax * (back @ ax)
        up = unit(up)
        if t == thumb:
            sd = np.cross(ax, up); o = np.sign((v[t] - v[[x for x in tips if x != t]].mean(0)) @ sd) or 1
            up = unit(up * 0.45 + sd * o * 0.9)
        sd = np.cross(ax, up)
        w = np.percentile(np.abs((near - near.mean(0)) @ sd), 92)
        ln = w * (1.55 if film else 1.75); W = w * 0.74
        if tint is not None:
            p = tint[0] - v[t]; y, x, z = p @ ax, p @ sd, p @ up
            W = w * 0.80; y0, y1 = -0.0135 * s * (w / (0.0085 * s)), -0.0012 * s
            m = ss(y0 - 0.0005 * s, y0 + 0.0008 * s, y - 0.10 * x * x / W) * ss(y1 + 0.001 * s, y1 - 0.001 * s, y) * ss(W * 1.05, W * 0.90, np.abs(x)) * (z > 0.0006 * s) * (np.linalg.norm(p, axis=1) < 0.024 * s)
            tint[1][:] = np.maximum(tint[1], m); continue


def plates(L, a, f, fig, hand, s, mat):
    """A and B: a nail laid on each finger's end. a, f: the hand's smooth surface; the pose step knows the fingers."""
    from mathutils.kdtree import KDTree
    cage, own = fig['v'].astype(float), fig['finger']
    kd = KDTree(len(cage))
    for i, p in enumerate(cage.tolist()):
        kd.insert(p, i)
    kd.balance()
    near = own[np.fromiter((kd.find(p)[1] for p in a.tolist()), np.int64, len(a))]
    for k_, (h, fg, *r) in enumerate(fig['fingers']):
        if int(h) != hand:
            continue
        ax, up = np.array(r[:3]), -np.array(r[3:]); m = near == k_
        y = a @ ax; ye = y[m].max(); e = m & (y > ye - 0.020 * s)
        # the end's own direction, from the skin itself, and its middle
        p = a[e]; ax = unit(unit(p[y[e] > ye - 0.006 * s].mean(0) - p[y[e] < ye - 0.014 * s].mean(0)) + ax); up = unit(up - ax * (up @ ax)); sd = np.cross(ax, up)
        y = a @ ax; ye = y[m].max(); e = m & (y > ye - 0.018 * s) & (y < ye - 0.006 * s)
        xm = (a[e] @ sd).min() / 2 + (a[e] @ sd).max() / 2; w = ((a[e] @ sd).max() - (a[e] @ sd).min()) / 2
        c = sd * xm + up * (a[e] @ up).mean() + ax * ye
        tree = bvh(a, f[(near[f] == k_).all(1)])
        W, ln = w * 0.66, w * 1.45
        nu, nv = 19, 17; P = np.zeros((nv, nu, 3)); ok = True
        for i in range(nv):
            for j in range(nu):
                t, x = i / (nv - 1), j / (nu - 1) * 2 - 1
                half = W * (1 - 0.30 * max(0, (0.25 - t) / 0.25) ** 2) * (1 - 0.16 * max(0, (t - 0.80) / 0.20) ** 2)
                # cuticle and tip both curve
                along = -w * 0.34 - ln * (1 - t) + (W * 0.30 * x * x * (1 - t) - W * 0.26 * x * x * t)
                p0 = c + ax * along + sd * half * x + up * 0.03 * s
                hit = tree.ray_cast(Vector(p0), Vector(-up), 0.05 * s)
                if hit[0] is None:
                    ok = False; break
                P[i, j] = np.array(hit[0]) + up * s * (0.0007 * (1 - x ** 4) * ss(0, 0.15, t) * ss(1.06, 0.9, t) - 0.00025)
            if not ok:
                break
        if not ok:
            print('BODY nail', int(fg), 'missed'); continue
        vv, qq = loft(P, closed=False)
        L.mesh('nail', vv, qq, mat, {'tipness': np.repeat(np.linspace(0, 1, nv), nu)}, sub=1)


def nail_mat(L):
    n = L.Nodes('nail')
    t = n.attr('tipness')
    c = n.mix(n.ramp(t, 0.86, 0.95, 0, 0.75), (0.60, 0.275, 0.200), (0.70, 0.46, 0.37))
    c = n.mix(n.ramp(t, 0.18, 0.02, 0, 0.35), c, (0.67, 0.40, 0.32))
    return n.surface(n.node('BsdfPrincipled', {'Base Color': c, 'Roughness': 0.33, 'Subsurface Weight': 0.5, 'Subsurface Radius': (1, 0.4, 0.25), 'Subsurface Scale': 0.002, 'Coat Weight': 0.25, 'Coat Roughness': 0.2}).outputs[0])


SHOE = {      # leather colour, roughness, sole edge, laces
    'espresso': ((0.060, 0.026, 0.013), 0.36, (0.016, 0.011, 0.009), (0.02, 0.012, 0.009)),
    'black': ((0.012, 0.011, 0.011), 0.33, (0.010, 0.009, 0.009), (0.01, 0.01, 0.01)),
    'cognac': ((0.190, 0.072, 0.024), 0.42, (0.020, 0.014, 0.011), (0.050, 0.030, 0.018)),
    'white': ((0.700, 0.685, 0.655), 0.48, (0.66, 0.645, 0.61), (0.78, 0.77, 0.74)),
}


def shoe_leather(L, color, rough, s, light):
    n = L.Nodes('shoe')
    co = n.node('TexCoord').outputs['Object']
    uv = n.node('UVMap').outputs[0]
    t = 0.16 * s
    d = n.node('RGBToBW', {'Color': tex(L, n, 'brown_leather', 'Diffuse', uv, 1 / t, False)}).outputs[0]
    c = n.node('VectorMath', {0: color, 'Scale': n.math('MULTIPLY_ADD', n.math('SUBTRACT', n.math('DIVIDE', d, 0.20), 1.0), 0.06 if light else 0.30, 1.0)}, operation='SCALE').outputs[0]
    # burnished at the toe, the creases and low on the sides; the elastic or heel tab in its own colour
    c = n.mix(n.math('MULTIPLY', n.attr('burn'), 0.10 if light else 0.55), c, tuple(x * 0.32 for x in color))
    c = n.mix(n.attr('tint'), c, (0.115, 0.012, 0.018) if light else tuple(x * 0.22 for x in color))
    c = n.mix(n.math('MULTIPLY', n.attr('groove'), 0.45), c, tuple(x * 0.30 for x in color))
    nm = n.node('NormalMap', {'Color': tex(L, n, 'brown_leather', 'nor_gl', uv, 1 / t, True), 'Strength': 0.30}).outputs[0]
    rib = n.math('MULTIPLY', n.attr('tint'), n.math('SINE', n.math('MULTIPLY', n.node('SeparateXYZ', {0: uv}).outputs[0], 6.283 / (0.0024 * s)))) if not light else 0.0
    h = n.math('SUBTRACT', n.math('MULTIPLY', rib, 0.5), n.math('MULTIPLY', n.attr('groove'), 1.0))
    wob = n.noise(co, 26 / s, 3, 0.5)
    b1 = n.node('Bump', {'Height': wob, 'Strength': 0.22, 'Distance': 0.002 * s, 'Normal': nm}).outputs[0]
    b2 = n.node('Bump', {'Height': h, 'Strength': 0.8, 'Distance': 0.0007 * s, 'Normal': b1}).outputs[0]
    r = n.math('ADD', n.math('MULTIPLY_ADD', wob, 0.16, rough - 0.08), n.math('MULTIPLY', n.attr('tint'), 0.35))
    b = n.node('BsdfPrincipled', {'Base Color': c, 'Roughness': r, 'Coat Weight': n.math('MULTIPLY', n.math('SUBTRACT', 1.0, n.attr('tint')), 0.12 if light else 0.32), 'Coat Roughness': 0.20, 'Normal': b2})
    return n.surface(b.outputs[0])


def cup_mat(L, color, s):
    """A sneaker's rubber wall: a fine line of stitching near the top and a scuffed satin face."""
    n = L.Nodes('cup')
    h = n.attr('h')
    g = n.math('MULTIPLY', n.ramp(n.math('ABSOLUTE', n.math('SUBTRACT', h, 0.70)), 0.045, 0.0), 1.0)
    c = n.mix(n.math('MULTIPLY', g, 0.28), color, tuple(x * 0.45 for x in color))
    c = n.mix(n.ramp(h, 0.16, 0.0, 0, 0.45), c, tuple(x * 0.42 for x in color))
    b = n.node('BsdfPrincipled', {'Base Color': c, 'Roughness': 0.55, 'Subsurface Weight': 0.15, 'Subsurface Radius': (1, 0.9, 0.8), 'Subsurface Scale': 0.003 * s,
                                  'Normal': n.node('Bump', {'Height': n.math('MULTIPLY', g, -1.0), 'Strength': 0.7, 'Distance': 0.0008 * s}).outputs[0]})
    return n.surface(b.outputs[0])


def shoes(L, leg, s, look, keep):
    """Both shoes (shoes.py). keep: receives each upper's surface. Returns the ground's height."""
    import shoes as SH
    kind = look['shoe']; col, rough, edge, lace = SHOE[look['leather']]
    light = kind == 'sneaker'
    mats = dict(upper=shoe_leather(L, col, rough, s, light), edge=plain(L, 'edge', edge, 0.42, 0.25), cup=cup_mat(L, edge, s), lace=plain(L, 'lace', lace, 0.85, 0.0, 0.2))
    fl = float(leg['sole'])
    for sd, J, sg in (('L', 0, 1), ('R', 1, -1)):
        for p in SH.make(kind, leg['J_ankle'][J], leg['J_toe'][J], fl, s, sg):
            v, q = p['v'], p['q']
            # faces outward
            fc = v[q].mean(1); nr = np.cross(v[q[:, 1]] - v[q[:, 0]], v[q[:, 3]] - v[q[:, 0]])
            if (nr * (fc - v.mean(0))).sum() < 0:
                q = q[:, ::-1]; p['uv'] = None if p['uv'] is None else np.asarray(p['uv']).reshape(-1, 4, 2)[:, ::-1].reshape(-1, 2)
            ob = L.mesh(p['name'] + sd, v, q, mats[p['mat']], p['attrs'], sub=p['sub'])
            if p['uv'] is not None:
                set_uv(ob, p['uv'])
            if p['name'] == 'upper':
                keep.append((v, q[3 * 112:]))                    # (its outside only, not the lining)
    return fl - SH.SOLE * s


def build(L, cid, skin, mk, k, o):
    s = SIZE[cid]; L._s = s
    look = LOOK[cid]
    rng = np.random.default_rng(3)
    dd = os.path.join(L.D, cid)
    fig = np.load(os.path.join(dd, 'figure.npz')); leg = fig if real(cid) else np.load(os.path.join(dd, 'legs.npz'))
    tile = look['tile'] * s
    knit = fabric(L, 'knit', 'knitted_fleece', look['knit'], tile, 0.073, vary=0.75, nrm=1.0, rough=0.92, sheen=0.35, bump=0.0016 * s)

    # ---- sweater
    d = np.load(os.path.join(dd, 'sweater.npz'))
    v, q, rest = d['v'].astype(float), d['li'].reshape(-1, 4), d['rest'].astype(float)
    ob = L.mesh('sweater', v, q, knit, {'arm': d['arm']}, sub=2)
    fa = d['arm'][q].mean(1); fx = rest[q].mean(1)[:, 0]
    uv = tube_uv(rest, q, fig['O_neck'][0] * [0, 1, 1], fig['O_pelvis'][0] * [0, 1, 1], tile)
    for i, sg in ((0, 1), (1, -1)):
        m = (fa > 0.5) & (fx * sg > 0)
        uv[m] = tube_uv(rest, q[m], fig['O_shoulder'][i], fig['O_wrist'][i], tile, front=(sg, 0, 0))
    set_uv(ob, uv.reshape(-1, 2))
    held = d['held'].astype(float); loops = loops_of(d); obs = [ob]
    zc = [held[l].mean(0) for l in loops]
    neck_l = loops[int(np.argmax([c[2] for c in zc]))]
    cuffs = sorted([l for l, c in zip(loops, zc) if abs(c[0]) > 0.10 * s], key=lambda l: -held[l][:, 0].mean())
    hem_l = min([l for l, c in zip(loops, zc) if abs(c[0]) < 0.10 * s and l is not neck_l], key=lambda l: held[l][:, 2].mean())
    rc, rw, rh = look['ribs']
    # hem
    S, _, _ = by_angle(held[hem_l], rh * 8)
    c = S.mean(0); S = c + (S - c) * ({None: 1.01, 'jacket': 0.925}.get(look['outer'], 0.955)) + [0, 0, 0.010 * s]
    E = c + (S - c) * 0.985 - [0, 0, 0.066 * s]
    hem_low, hem_E = E[:, 2].min(), E
    obs.append(ribbed(L, 'hem', S, E, [(0, -0.004 * s), (0.12, 0.001 * s), (0.5, 0.003 * s), (0.92, 0.002 * s), (1.0, -0.001 * s), (0.97, -0.006 * s), (0.6, -0.007 * s)], rh, 0.0011 * s, knit, tile * 0.8, 0.0008 * s, 1))
    # cuffs
    fv = fig['v'].astype(float) if not real(cid) else fig['full'][fig['fullarm'] > 0.5].astype(float)
    for i, l in enumerate(cuffs[:2]):
        el, wr = fig['J_elbow'][i], fig['J_wrist'][i]
        ax = unit(wr - el)
        S, _, _ = by_angle(held[l], rw * 8, ax=ax)
        c = S.mean(0); S = c + (S - c) * 0.97 - ax * 0.008 * s
        near = fv[(np.abs((fv - wr) @ ax + 0.016 * s) < 0.009 * s) & (np.linalg.norm(fv - wr, axis=1) < 0.06 * s)]
        cw = near.mean(0); pr = (near - cw) - np.outer((near - cw) @ ax, ax)
        g = np.cross(ax, unit(np.cross([0, 1.0, 0], ax)))
        f0 = unit(np.array([0, 1.0, 0]) - ax * ax[1]); g0 = np.cross(ax, f0)
        u = np.linspace(-np.pi, np.pi, rw * 8, endpoint=False)
        # round the wrist's own outline, whichever way it is turned
        sup = np.max(np.stack([pr @ f0, pr @ g0], 1) @ np.stack([np.cos(u), np.sin(u)]), 0)
        for _ in range(60):
            sup = 0.5 * sup + 0.25 * (np.roll(sup, 1) + np.roll(sup, -1))
        E = cw + ax * 0.026 * s + (f0 * np.cos(u)[:, None] + g0 * np.sin(u)[:, None]) * (sup + 0.0050 * s)[:, None]
        obs.append(ribbed(L, f'cuff{i}', S, E, [(0, -0.004 * s), (0.10, 0.0), (0.4, 0.0015 * s), (0.93, 0.002 * s), (1.0, -0.0005 * s), (0.98, -0.004 * s), (0.7, -0.004 * s)], rw, 0.0010 * s, knit, tile * 0.8, 0.0005 * s, 2 + i))
    # collar: a base band, and the folded-over part that hides most of it
    M = {n: np.array(p) for n, p in mk['marks'].items()}
    hv = np.load(os.path.join(dd, 'body.npz'))['v'].astype(float) if not real(cid) else fig['full'].astype(float)
    un = M['under']
    if real(cid):
        zn, tilt = un[2] - 0.016, 0.36
    else:
        zn, tilt = un[2] + (0.009 if cid in 'OT' else 0.004 if cid in 'GHKQS' else 0.018) * k, 0.30      # (lower where a short face would sink into it)
    sl = hv[(np.abs(hv[:, 2] - zn) < 0.006 * k) & (hv[:, 1] > un[1] + 0.035 * k) & (np.abs(hv[:, 0]) < 0.12 * k)]
    if cid in TOON:      # (the neck itself, not a wide jaw that comes down as far)
        sl = sl[(sl[:, 1] > -0.035) & (np.abs(sl[:, 0]) < 0.062 * k)]
    rx = np.abs(sl[:, 0]).max(); yb = sl[:, 1].max(); ry = rx * 1.04
    if real(cid):      # (the slice there runs into the shoulders: the neck proper, a little higher)
        hi = hv[(np.abs(hv[:, 2] - 1.470) < 0.003) & (np.abs(hv[:, 0]) < 0.10)]
        rx = np.abs(hi[(hi[:, 1] > -0.04)][:, 0]).max(); yb = hi[:, 1].max() + 0.004; ry = rx * 1.08
    cy = yb - ry
    N = rc * 10
    S, u, _ = by_angle(held[neck_l], N, ax=np.array([0, 0, 1.0]))
    crew = look['neck'] == 'crew'
    if crew:
        # A ribbed crew neck lying round the base of the neck, with the edge of a white T-shirt inside it.
        nax = unit(np.linalg.svd(S - S.mean(0))[2][2]); nax = nax * np.sign(nax[2])
        for _ in range(30):
            S = 0.5 * S + 0.25 * (np.roll(S, 1, 0) + np.roll(S, -1, 0))
        # the neck itself, a little above: its middle and its radius all the way round
        up_ = np.array([0, 0.0, 1.0]) if real(cid) else unit(fig['J_head'][0] - fig['J_neck'][0]); lv = (hv - S.mean(0)) @ nax
        nk_ = hv[(np.abs(lv - 0.060 * k) < 0.006 * k) & (np.abs(hv[:, 0]) < 0.10 * k) & (hv[:, 1] < S[:, 1].max() + 0.03 * k)]
        cr_c = np.array([0, (nk_[:, 1].min() + nk_[:, 1].max()) / 2, 0.0]); cr_c[2] = S.mean(0)[2]
        if cid in TOON:      # (a long chin hangs down into that slice: the middle of the shirt's own opening, then)
            cr_c[:2] = 0.0, (S[:, 1].min() + S[:, 1].max()) / 2
        rad = S - cr_c; rad = rad - np.outer(rad @ nax, nax); rl = np.linalg.norm(rad, axis=1, keepdims=True); out_ = rad / rl
        pn = nk_ - cr_c; pn = pn - np.outer(pn @ nax, nax); nr_ = np.max(pn @ out_.T, 0)[:, None]                # (as far as the neck reaches in each direction)
        for _ in range(40):
            nr_ = 0.5 * nr_ + 0.25 * (np.roll(nr_, 1, 0) + np.roll(nr_, -1, 0))
        nr_ = rl - 0.012 * s if cid in TOON else np.minimum(nr_ + 0.006 * s, rl - 0.012 * s)      # (one width all the way round on a thin neck)
        S = S + out_ * 0.004 * s
        E = S + out_ * (nr_ + 0.007 * s - rl - 0.004 * s) + nax * (0.0120 * s + 0.42 * (rl - nr_))
        wd = float(np.linalg.norm(E - S, axis=1).mean()); q_ = 0.0055 * s
        obs.append(ribbed(L, 'crew', S - nax * 0.002 * s, E, [(-0.05, -0.002 * s), (0.02, 0.0030 * s), (0.25, q_), (0.80, q_), (1.0, 0.0028 * s), (1.0 + 0.0008 * s / wd, -0.0010 * s), (0.85, -0.0030 * s), (0.3, -0.0030 * s)], rc, 0.0010 * s, knit, tile * 0.8, 0.0006 * s, 6))
        jersey = plain(L, 'jersey', (0.72, 0.70, 0.665), 0.92, 0.0, 0.2)
        T0 = E - out_ * 0.0050 * s
        rows_ = np.stack([T0 - nax * 0.022 * s + out_ * 0.003 * s, T0 - nax * 0.004 * s, T0 + nax * 0.0040 * s - out_ * 0.0008 * s, T0 + nax * 0.0058 * s - out_ * 0.0022 * s, T0 + nax * 0.0046 * s - out_ * 0.0042 * s, T0 - nax * 0.004 * s - out_ * 0.0040 * s, T0 - nax * 0.022 * s - out_ * 0.0010 * s])
        vv, qq = loft(rows_); L.mesh('tee', vv, qq, jersey, sub=1)
        if cid in TOON:      # the base of the neck, seen down inside the shirt beside a thin neck
            rn = np.linalg.norm((T0 - cr_c) - np.outer((T0 - cr_c) @ nax, nax), axis=1)[:, None]
            dip = [T0 - nax * (0.013 + 0.014 * a_ ** 0.6) * s - out_ * (0.002 * s + a_ * 0.75 * rn) for a_ in np.linspace(0, 1, 9)]
            vv, qq = loft(np.stack(dip)); L.mesh('nape', vv, qq, plain(L, 'neckbase', (0.50, 0.270, 0.180), 0.55, 0.0, 0.3), sub=1)
    else:
        gap = 0.007 * s
        E = np.stack([-(rx + gap) * np.sin(u), cy + (ry + gap) * np.cos(u), np.zeros(N)], 1)
        E[:, 2] = zn + (0.030 if real(cid) else 0.004 * k) + (E[:, 1] - cy) * tilt
        fh = min(0.105, max(0.055, 0.80 * float(np.linalg.norm(E - S, axis=1).mean()) / s)) * s                                                             # how far the fold comes down
        ce = E.mean(0); F0 = ce + (E - ce) * [1.05, 1.05, 1] + (S - S.mean(0)) * [0.05, 0.05, 0] - [0, 0, fh]
        h = fh
        obs.append(ribbed(L, 'collar0', S - [0, 0, 0.004 * s], E, [(0, 0.001 * s), (0.10, 0.004 * s), (0.5, 0.004 * s), (0.75, 0.002 * s)], rc, 0.0012 * s, knit, tile * 0.8, 0.0, 5))
        a = 0.0052 * s
        obs.append(ribbed(L, 'collar1', F0, E, [(0.20, 0.009 * s), (0.05, 0.010 * s), (0.0, 0.0135 * s), (0.05, 0.0175 * s), (0.25, 0.0195 * s), (0.75, 0.0195 * s), (0.93, 0.0170 * s), (1.0 + 0.4 * a / h, 0.0120 * s),
                                                (1.0 + 0.9 * a / h, 0.0070 * s), (1.0 + 0.4 * a / h, 0.0020 * s), (0.92, -0.0010 * s), (0.6, 0.0)], rc, 0.0016 * s, knit, tile * 0.8, 0.0018 * s, 6))
    fib = fibre_mat(L, 'wool', tuple(min(1, x * 1.7 + 0.004) for x in look['knit']))
    fibres(L, obs, 110000, 0.0085, 0.0000115 if real(cid) else 0.000014, fib, rng)

    # ---- trousers
    d = np.load(os.path.join(dd, 'trousers.npz'))
    q, rest, held, sim = d['li'].reshape(-1, 4), d['rest'].astype(float), d['held'].astype(float), d['v'].astype(float)
    v = sim.copy()
    # tucked under the sweater's band
    cb = hem_E.mean(0); th = np.arctan2(v[:, 0] - cb[0], v[:, 1] - cb[1]); te = np.arctan2(hem_E[:, 0] - cb[0], hem_E[:, 1] - cb[1]); o_ = np.argsort(te)
    lim = np.interp(th, te[o_], np.linalg.norm((hem_E - cb)[:, :2], axis=1)[o_], period=2 * np.pi) - 0.007 * s
    lim = lim + 0.75 * np.maximum(hem_low - v[:, 2], 0) + 3.0 * np.maximum(hem_low - 0.05 * s - v[:, 2], 0)
    rr = np.linalg.norm((v - cb)[:, :2], axis=1); be_ = 1 / (0.010 * s)
    f_ = np.minimum(1, -np.log(np.exp(-np.minimum(rr * be_, 500)) + np.exp(-np.minimum(lim * be_, 500)) + 1e-300) / be_ / np.maximum(rr, 1e-6))      # (a soft minimum: no corner where it lets go)
    f_ = np.where(v[:, 2] < hem_low - 0.16 * s, 1, np.where(v[:, 2] > hem_low, np.minimum(1, lim / np.maximum(rr, 1e-6)), f_))
    v[:, :2] = cb[:2] + (v[:, :2] - cb[:2]) * f_[:, None]
    # and over the shoes, not through them
    bt = []
    floor = shoes(L, leg, s, look, bt)
    low_ = np.nonzero(v[:, 2] < leg['J_ankle'][0][2] + 0.09 * s)[0]
    e_ = np.concatenate([q[:, [0, 1]], q[:, [1, 2]], q[:, [2, 3]], q[:, [3, 0]]]); e_ = np.concatenate([e_, e_[:, ::-1]]); dg_ = np.maximum(np.bincount(e_[:, 0], minlength=len(v)), 1)
    trees = [bvh(vb, qb) for vb, qb in bt]
    for _ in range(5):      # whole patches move, not single points, or the cloth would tear open there
        push = np.zeros_like(v)
        for i in low_:
            tr = trees[0 if rest[i, 0] > 0 else 1]
            co, nn, _, ds = tr.find_nearest(Vector(v[i]))
            sd_ = (Vector(v[i]) - co).dot(nn)
            if sd_ < 0.005 * s and ds < 0.03 * s:
                push[i] = np.array(nn) * (0.005 * s - sd_)
        sm_ = push.copy()
        for _ in range(4):
            sm_ = 0.5 * sm_ + 0.5 * np.stack([np.bincount(e_[:, 0], sm_[e_[:, 1], c], len(v)) for c in range(3)], 1) / dg_[:, None]
        big_ = np.linalg.norm(sm_, axis=1) > np.linalg.norm(push, axis=1)
        v += np.where(big_[:, None], sm_, 0.5 * (push + sm_))
    # Hips: one easy line from the band down to the thigh, with no shelf under the sweater.
    z0, z1 = hem_low, hem_low - 0.20 * s; cx_ = cb[0]; lv = np.linspace(z0, z1, 24); hw_ = 0.5 * (lv[0] - lv[1])
    for sg in (1, -1):
        W_ = np.array([((v[np.abs(v[:, 2] - l) < hw_ * 1.6][:, 0] - cx_) * sg).max() for l in lv])
        for _ in range(6):
            W_[1:-1] = 0.5 * W_[1:-1] + 0.25 * (W_[:-2] + W_[2:])
        ln = np.interp(lv, [z1, z0], [W_[-1], W_[0]]); f_ = np.where(W_ > ln, (ln + 0.30 * (W_ - ln)) / W_, 1.0)
        m = ((v[:, 0] - cx_) * sg > 0) & (v[:, 2] < z0) & (v[:, 2] > z1)
        v[m, 0] = cx_ + (v[m, 0] - cx_) * (1 + (np.interp(v[m, 2], lv[::-1], f_[::-1]) - 1) * ss(0.25, 0.8, (v[m, 0] - cx_) * sg / W_.max()))
    # Where a fold got sharper than cloth can bend, it relaxes; the broad folds stay.
    ue_, cn_ = np.unique(np.sort(e_, 1), axis=0, return_counts=True); rim = np.zeros(len(v), bool); rim[ue_[cn_ == 2].ravel()] = True      # (each edge is listed both ways)
    ek = e_[~rim[e_[:, 0]] | rim[e_[:, 1]]]; dk = np.maximum(np.bincount(ek[:, 0], minlength=len(v)), 1)
    for _ in range(60):
        nb_ = np.stack([np.bincount(ek[:, 0], v[ek[:, 1], c], len(v)) for c in range(3)], 1) / dk[:, None]; lap = nb_ - v
        el = np.bincount(ek[:, 0], np.linalg.norm(v[ek[:, 1]] - v[ek[:, 0]], axis=1), len(v)) / dk
        w_ = 0.5 * ss(0.07, 0.25, np.linalg.norm(lap, axis=1) / np.maximum(el, 1e-9)) * (v[:, 2] < hem_low - 0.02 * s)
        w_ = np.maximum(w_, 0.5 * np.bincount(ek[:, 0], w_[ek[:, 1]], len(v)) / dk)
        v += lap * w_[:, None]
    tt = 0.30 * s
    fx = rest[q].mean(1)[:, 0]; uv = np.zeros((len(q), 4, 2)); turn = tt
    for i, sg in ((0, 1), (1, -1)):
        m = fx * sg >= 0
        uv[m] = tube_uv(rest, q[m], leg['O_hip'][i], leg['O_ankle'][i], tt)
    # Distances the cloth is drawn by: from the hem, and where denim fades or a crease is pressed.
    hl = [l for l in loops_of(d) if rest[l].mean(0)[2] < leg['O_knee'][0][2]]
    side = np.where(rest[:, 0] > 0, 0, 1); hem = np.zeros(len(v)); kn, hp = leg['O_knee'][0][2], leg['O_hip'][0][2]
    for l in hl:
        c_ = rest[l].mean(0); sd_ = 0 if c_[0] > 0 else 1; an_ = np.arctan2(rest[l][:, 0] - c_[0], rest[l][:, 1] - c_[1]); o_ = np.argsort(an_); m = side == sd_
        hem[m] = rest[m, 2] - np.interp(np.arctan2(rest[m, 0] - c_[0], rest[m, 1] - c_[1]), an_[o_], rest[l][o_, 2], period=2 * np.pi)
    ctr = np.where(side == 0, leg['O_hip'][0][0], leg['O_hip'][1][0]); yy = rest[:, 1] - np.interp(rest[:, 2], [leg['O_ankle'][0][2], kn, hp], [leg['O_ankle'][0][1], leg['O_knee'][0][1], leg['O_hip'][0][1]])
    frontness = ss(0.02 * s, -0.05 * s, yy)
    fade = frontness * np.exp(-((rest[:, 0] - ctr) / (0.055 * s)) ** 2) * (0.85 * np.exp(-((rest[:, 2] - (kn + 0.62 * (hp - kn))) / (0.30 * (hp - kn))) ** 2) + 0.7 * np.exp(-((rest[:, 2] - kn) / (0.16 * (hp - kn))) ** 2)) + 0.25 * ss(0.03 * s, 0.0, hem)
    cloth = trouser_cloth(L, look['cloth'], look['trouser'], tt, turn, s)
    kq = v[q][:, :, 2].max(1) < hem_low + 0.030 * s                         # (nothing above the sweater's band, where it could show through)
    q, uv = q[kq], uv[kq]
    legs_v = v
    ob = L.mesh('trousers', v, q, cloth, {'hem': hem, 'fade': fade, 'press': ss(hp - 0.02 * s, hp - 0.16 * s, rest[:, 2])}, sub=2)
    set_uv(ob, uv.reshape(-1, 2))
    sol = ob.modifiers.new('thick', 'SOLIDIFY'); sol.thickness = 0.0032 * s; sol.offset = -1

    # ---- skin: keep what shows
    at = skin.data
    if real(cid):
        full = fig['full'].astype(F)
        at.vertices.foreach_set('co', full.ravel())
        co = full
    else:
        co = np.empty(len(at.vertices) * 3, F); at.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    fc = np.empty(len(at.polygons) * 3, F); at.polygons.foreach_get('center', fc); fc = fc.reshape(-1, 3)
    head = (fc[:, 2] > S[:, 2].min() + (0.02 if real(cid) else 0.05 * k)) | ((fc[:, 1] < un[1] + 0.03 * k) & (fc[:, 2] > un[2] - 0.02 * k))
    if not real(cid):      # down into the collar, never ending in sight
        zc_ = E[:, 2].mean() + (fc[:, 1] - cy) * tilt
        ins = (fc[:, 0] / rx) ** 2 + ((fc[:, 1] - cy) / ry) ** 2 < 1.10
        head = (fc[:, 2] > zc_ - 0.004 * k) | (ins & (fc[:, 2] > zc_ - (0.020 if cid in TOON else 0.055) * k))
    if crew:            # the whole neck shows, down to the T-shirt
        # drawn in below, so the base of the neck goes down inside the shirt
        a0 = unit(np.array([0, 1.0, 0]) - nax * nax[1]); b0 = np.cross(nax, a0); an_s = np.arctan2(out_ @ b0, out_ @ a0); o2 = np.argsort(an_s)

        def about(p):
            d_ = (p - cr_c) @ nax; pr = (p - cr_c) - np.outer(d_, nax)
            return d_, pr, np.linalg.norm(pr, axis=1), np.interp(np.arctan2(pr @ b0, pr @ a0), an_s[o2], nr_[o2, 0], period=2 * np.pi)
        cv = co.astype(float); d_, pr, rr_, li_ = about(cv)
        m = (d_ < 0.075 * k) & (d_ > -0.10 * k) & (np.abs(cv[:, 0]) < 0.17 * k)
        lm = li_ - 0.0015 * s + 0.6 * np.maximum(d_ - 0.045 * k, 0); f_ = np.where(m, np.minimum(1, lm / np.maximum(rr_, 1e-6)), 1.0)
        du = float((un - cr_c) @ nax)      # never as far up as the chin and the hairs on it
        near_ = ss(du - 0.020 * k, du - 0.045 * k, d_)
        f_ = 1 - (1 - f_) * near_
        if cid in TOON:      # a long face's chin comes down as low as the collar: its neck leans forward from the nape instead, into the shirt
            fb = np.minimum(1, (li_ - 0.0015 * s) / np.maximum(rr_, 1e-6)); wb = ss(-0.055 * k, -0.025 * k, cv[:, 1]) * ss(0.115 * k, 0.022 * k, d_)
            f_ = np.minimum(f_, np.where((d_ > -0.10 * k) & (np.abs(cv[:, 0]) < 0.17 * k), 1 - (1 - fb) * wb, 1.0))
        print('BODY neck drawn in below', round(du / k, 3))
        co2 = (cv + pr * (f_ - 1)[:, None]).astype(F); at.vertices.foreach_set('co', co2.ravel()); at.update()
        d_, pr, rr_, li_ = about(fc.astype(float))
        reach = 1.6 + (0.9 * np.clip(pr @ a0 / np.maximum(rr_, 1e-6), 0, 1) if cid in TOON else 0.0)      # (the nape stands well behind the middle of the opening)
        head = (d_ > -0.03 * k) & ((d_ > 0.03 * k) | (rr_ < li_ * reach))
    head &= np.abs(fc[:, 0]) < 0.16 * k * (1 if not real(cid) else 0.8)
    if real(cid):
        aw = fig['fullarm']; vi = np.empty(len(at.loops), np.int32); at.loops.foreach_get('vertex_index', vi)
        lt_ = np.empty(len(at.polygons), np.int32); at.polygons.foreach_get('loop_total', lt_); ls_ = np.concatenate([[0], np.cumsum(lt_)[:-1]])
        fa_ = np.add.reduceat(aw[vi], ls_) / lt_
        hand = np.zeros(len(fc), bool)
        for i, sg in ((0, 1), (1, -1)):
            ax = fig['J_wrist'][i] - fig['J_elbow'][i]
            hand |= (fa_ > 0.7) & (fc[:, 0] * sg > 0) & ((fc - fig['J_elbow'][i]) @ ax / (ax @ ax) > 0.80)
        delete_faces(skin, head | hand)
    else:
        delete_faces(skin, head)
    # hands
    skin_v = np.empty(len(skin.data.vertices) * 3, F); skin.data.vertices.foreach_get('co', skin_v); skin_v = skin_v.reshape(-1, 3).astype(float); skin_n = np.zeros(len(skin_v))
    smat = skin.data.materials[0]; nm = nail_mat(L)
    V, Q = fig['v'].astype(float), L.load_faces(fig)
    W, names = fig['W'], [str(x) for x in fig['names']]
    for i, sd in ((0, 'L'), (1, 'R')):
        el, wr, tp = fig['J_elbow'][i], fig['J_wrist'][i], fig['J_tip'][i]
        ax = unit(wr - el); w = W[:, names.index('hand.' + sd)] + W[:, names.index('loarm.' + sd)]
        kf = (w[Q] > 0.5).all(1) & (((V[Q].mean(1) - el) @ ax) > 0.75 * np.linalg.norm(wr - el))
        idx, inv = np.unique(Q[kf], return_inverse=True); q = inv.reshape(-1, 4); hv = V[idx]
        tris = q[:, 2] == q[:, 3]
        if not real(cid):
            dist = np.linalg.norm(hv - wr, axis=1) / s
            n0 = np.zeros(len(hv))
            zeros = {a: n0 for a in ('lid', 'under', 'beard', 'scalp', 'earset')}
            hob = L.mesh('hand' + sd, hv, q, smat, dict(zeros, rest=hv * (0.62 / s), lips=np.full(len(hv), 9.0), flush=0.35 + 0.55 * ss(0.09, 0.17, dist), oil=n0 + 0.1), sub=3)
            dv, _ = L.evaluated(hob)
            dg = bpy.context.evaluated_depsgraph_get(); me = hob.evaluated_get(dg).data
        # the back of the hand faces out and forward from the body
        back = -fig['palm'][i]
        me2 = bpy.data.meshes.new_from_object((hob if not real(cid) else skin).evaluated_get(bpy.context.evaluated_depsgraph_get()))
        a = np.empty(len(me2.vertices) * 3, F); me2.vertices.foreach_get('co', a); a = a.reshape(-1, 3).astype(float)
        f = np.empty(len(me2.loops), np.int32); me2.loops.foreach_get('vertex_index', f)
        f = f.reshape(-1, 4) if len(f) == 4 * len(me2.polygons) else None
        if f is None:
            continue
        if real(cid):
            f = f[np.linalg.norm(a[f].mean(1) - wr, axis=1) < 0.28]
        tree = BVHTree.FromPolygons(a.tolist(), f.tolist())
        if real(cid):
            nails(L, tree, hv, q, wr, unit(tp - wr), back, s, nm, False, (skin_v, skin_n))
            continue
        plates(L, a, f, fig, i, s, nm)
    if real(cid):
        L.set_attrs(skin.data, {'nail': skin_n})

    # ---- jacket
    if look['outer'] and o.get('jacket', '1') == '1':
        outer(L, dd, fig, s, look, rng, legs_v)
    top = max(np.load(os.path.join(dd, 'hair.npz'))['curls_p'][..., 2].max(), M['top'][2])
    L._figure = dict(floor=floor, top=float(top))


def hang(v, held, arm, legs, hipz, s):
    """The coat's skirt, hung from the hips: it follows the outline that goes round both legs, a finger's width off them,
    and falls into a few broad flutes. (The simulated skirt gets caught between the thighs.)"""
    c = legs[np.abs(legs[:, 2] - hipz) < 0.03 * s]; c = np.array([(c[:, 0].min() + c[:, 0].max()) / 2, (c[:, 1].min() + c[:, 1].max()) / 2])
    th = np.radians(np.arange(0, 360, 5)); U = np.stack([np.sin(th), -np.cos(th)]); ph = np.arctan2(held[:, 0] - c[0], -(held[:, 1] - c[1])); z = held[:, 2]
    lv = np.linspace(min(hipz + 0.08 * s, legs[:, 2].max() - 0.02 * s), z.min(), 26); R = []
    for l in lv:      # everything above a height, so it only gets wider on the way down
        p = legs[(legs[:, 2] > l - 0.012 * s) & (legs[:, 2] < hipz + 0.17 * s)][:, :2] - c; h = (p @ U).max(0)
        cs = np.cos(th[None, :] - th[:, None]); R.append(np.min(np.where(cs > 0.15, h[None, :] / np.maximum(cs, 0.15), 9), 1))
    R = np.stack(R)
    for _ in range(3):
        R = 0.5 * R + 0.25 * (np.roll(R, 1, 1) + np.roll(R, -1, 1))
    gi = np.clip((lv[0] - z) / (lv[0] - lv[-1]) * 25, 0, 24.999); i0 = gi.astype(int); fi = gi - i0
    gj = np.degrees(ph) % 360 / 5; j0 = gj.astype(int) % 72; fj = gj - np.floor(gj); at = lambda i, j: R[i, j % 72]
    r = (at(i0, j0) * (1 - fj) + at(i0, j0 + 1) * fj) * (1 - fi) + (at(i0 + 1, j0) * (1 - fj) + at(i0 + 1, j0 + 1) * fj) * fi
    down = ss(hipz + 0.06 * s, z.min(), z)
    r = r + 0.014 * s + 0.006 * s * down + 0.0085 * s * down * (np.sin(7 * ph + 0.6) * 0.6 + np.sin(11 * ph + 2.0) * 0.35) * ss(0.45, 0.80, np.abs(ph))
    w = ss(hipz + 0.09 * s, hipz - 0.03 * s, z) * (arm < 0.5)
    q = np.stack([c[0] + np.sin(ph) * r, c[1] - np.cos(ph) * r, z], 1)
    return v * (1 - w[:, None]) + q * w[:, None]


def outer(L, dd, fig, s, look, rng, legs=None):
    """What he wears open over the sweater: a wool work jacket, a ribbed bomber or a long coat."""
    kind = look['outer']
    d = np.load(os.path.join(dd, kind + '.npz'))
    q, rest, held, sim, arm = d['li'].reshape(-1, 4), d['rest'].astype(float), d['held'].astype(float), d['v'].astype(float), d['arm']
    w = 0.75 * (1 - arm) + 0.40 * arm
    for i, sg in ((0, 1), (1, -1)):      # the sleeve's end keeps its cut
        e, wr = fig['J_elbow'][i], fig['J_wrist'][i]; t = (held - e) @ (wr - e) / ((wr - e) @ (wr - e))
        w = np.where((arm > 0.5) & (rest[:, 0] * sg > 0), w + (0.96 - w) * ss(0.45, 0.85, t), w)
    w = w[:, None]
    v = sim * (1 - w) + held * w
    if kind == 'coat':
        v = hang(v, held, arm, legs, float(fig['J_hip'][0][2]), s)
    if kind == 'bomber':      # room for the sweater's collar inside the neck
        lp = max(loops_of(d), key=len); c0 = fig['O_neck'][0] + unit(fig['O_head'][0] - fig['O_neck'][0]) * NECK[kind] * s
        lp = lp[np.hypot(rest[lp][:, 0], rest[lp][:, 1] - c0[1]) < 0.15 * s]; lp = lp[rest[lp][:, 2] > c0[2] - 0.06 * s]
        dn = np.min(np.linalg.norm(v[:, None] - v[lp][None], axis=2), 1); o_ = unit((v - v[lp].mean(0)) * [1, 1, 0]) + [0, 0, 0.45]
        v = v + o_ * (0.009 * s * ss(0.075 * s, 0.0, dn) * (arm < 0.5))[:, None]
    tl = 0.42 * s
    if kind == 'bomber':      # a tight, slightly shiny twill
        tl = 0.16 * s; mat = fabric(L, 'coat', 'poly_wool_herringbone', look['coat'], tl, 0.18, vary=0.35, nrm=0.45, rough=0.52, sheen=0.25, bump=0.0004 * s)
    else:
        mat = fabric(L, 'coat', 'caban', look['coat'], tl, 0.40, vary=1.1 if kind == 'jacket' else 0.75, nrm=1.3 if kind == 'jacket' else 0.9, rough=0.95, sheen=0.45, bump=(0.0012 if kind == 'jacket' else 0.0008) * s)
    ob = L.mesh('jacket', v, q, mat, {'arm': arm}, sub=2)
    fa = arm[q].mean(1); fx = rest[q].mean(1)[:, 0]
    uv = tube_uv(rest, q, fig['O_neck'][0] * [0, 1, 1], fig['O_pelvis'][0] * [0, 1, 1], tl)
    for i, sg in ((0, 1), (1, -1)):
        m = (fa > 0.5) & (fx * sg > 0)
        uv[m] = tube_uv(rest, q[m], fig['O_shoulder'][i], fig['O_wrist'][i], tl, front=(sg, 0, 0))
    set_uv(ob, uv.reshape(-1, 2))
    sm = ob.modifiers.new('thick', 'SOLIDIFY'); sm.thickness = 0.0065 * s; sm.offset = 1
    bv = ob.modifiers.new('round', 'BEVEL'); bv.width = 0.0022 * s; bv.segments = 3; bv.limit_method = 'ANGLE'; bv.angle_limit = 1.0
    loops = loops_of(d); big = max(loops, key=len)
    # The neckline: the part of the long edge that lies on the neck's cut.
    nk, nd = fig['O_neck'][0], unit(fig['O_head'][0] - fig['O_neck'][0])
    nc = nk + nd * NECK[kind] * s
    on = ((rest[big] - nc) @ nd > -0.020 * s) & (np.hypot(rest[big][:, 0], rest[big][:, 1] - nc[1]) < 0.15 * s)
    st = int(np.nonzero(~on)[0][0]); big = np.roll(big, -st); on = np.roll(on, -st)
    r = np.nonzero(on)[0]; line = v[big[r[0]:r[-1] + 1]]
    if line[0, 0] > line[-1, 0]:
        line = line[::-1]
    line = line[4:-4]
    P = resample(line, 150, closed=False)
    for _ in range(40):
        P[1:-1] = 0.5 * P[1:-1] + 0.25 * (P[:-2] + P[2:])
    tan = unit(np.gradient(P, axis=0))
    for _ in range(30):
        tan[1:-1] = 0.5 * tan[1:-1] + 0.25 * (tan[:-2] + tan[2:])
        tan[0], tan[-1] = tan[1], tan[-2]
    tan = unit(tan); up = np.array([0, 0.10, 1.0]); up = unit(up - tan * (tan @ up)[:, None])
    out = unit(np.cross(tan, up)); ctr = P.mean(0)
    if ((P - ctr) * out).sum() < 0:
        out = -out
    u = np.linspace(-1, 1, 150)
    fall = 1 + 0.55 * np.abs(u) ** 5
    parts = [ob]
    if kind == 'bomber':
        rib = fabric(L, 'rib', 'knitted_fleece', tuple(x * 0.75 for x in look['coat']), 0.30 * s, 0.073, vary=0.6, nrm=0.9, rough=0.9, sheen=0.35, bump=0.0010 * s, seam=False)
        Pn = resample(P, 420, closed=False); tn = unit(np.gradient(Pn, axis=0)); on_ = unit(np.cross(tn, np.array([0, 0.10, 1.0]))); on_ = on_ * (-1 if ((Pn - ctr) * on_).sum() < 0 else 1)
        un_ = np.linspace(-1, 1, 420); drop = (1 - 0.75 * ss(0.80, 1.0, np.abs(un_)))[:, None]
        parts.append(ribbed(L, 'stand', Pn - [0, 0, 0.013 * s] + on_ * 0.0075 * s, Pn + (np.array([0, 0.002, 0.040]) * s) * drop - on_ * 0.004 * s, [(0, 0.001 * s), (0.15, 0.0045 * s), (0.6, 0.0050 * s), (0.95, 0.0035 * s), (1.02, 0.0), (0.95, -0.0035 * s), (0.4, -0.0030 * s)], 52, 0.0009 * s, rib, 0.25 * s, 0.0, 9, closed=False))
        # The hem's band, drawn in a little.
        i_ = np.nonzero(~on)[0]; rest_l = big[i_]; zz = rest[rest_l][:, 2]; m = zz < zz.min() + 0.012 * s; hl = v[rest_l[m]]
        if hl[0, 0] > hl[-1, 0]:
            hl = hl[::-1]
        Hn = resample(hl, 960, closed=False)
        for _ in range(60):
            Hn[1:-1] = 0.5 * Hn[1:-1] + 0.25 * (Hn[:-2] + Hn[2:])
        hc = Hn.mean(0); En = hc + (Hn - hc) * [0.95, 0.94, 1] - [0, 0, 0.058 * s]
        parts.append(ribbed(L, 'band', Hn + [0, 0, 0.008 * s], En, [(0, -0.002 * s), (0.10, 0.003 * s), (0.5, 0.0055 * s), (0.93, 0.0035 * s), (1.0, 0.0), (0.96, -0.004 * s), (0.5, -0.003 * s)], 120, 0.0011 * s, rib, 0.25 * s, 0.0006 * s, 10, closed=False))
        for i, l in enumerate(sorted([l for l in loops if l is not max(loops, key=len)], key=lambda l: -v[l][:, 0].mean())[:2]):
            ax = unit(fig['J_wrist'][i] - fig['J_elbow'][i]); R_, _, _ = by_angle(v[l], 44 * 8, ax=ax)
            for _ in range(20):
                R_ = 0.5 * R_ + 0.25 * (np.roll(R_, 1, 0) + np.roll(R_, -1, 0))
            c = R_.mean(0); wc = fig['J_elbow'][i] + (fig['J_wrist'][i] - fig['J_elbow'][i]) * 0.955
            E_ = wc + (R_ - c) * 0.72; E_ = E_ - np.outer((E_ - wc) @ ax, ax)
            parts.append(ribbed(L, f'bcuff{i}', R_ - ax * 0.006 * s, E_, [(0, -0.002 * s), (0.12, 0.002 * s), (0.5, 0.0045 * s), (0.93, 0.003 * s), (1.0, 0.0), (0.96, -0.004 * s), (0.5, -0.003 * s)], 44, 0.0010 * s, rib, 0.25 * s, 0.0005 * s, 11 + i))
        zipper(L, big, on, rest, v, s, Hn, En, P)
        co = None
    else:
        prof = [(-0.003, -0.010, 0), (-0.002, 0.008, 0), (0.000, 0.022, 0), (0.0035, 0.032, 0), (0.010, 0.0365, 0), (0.018, 0.034, 0), (0.0255, 0.024, 0.15), (0.032, 0.008, 0.5), (0.038, -0.010, 0.9), (0.042, -0.026, 1.0)]
        big_ = 1.30 if kind == 'coat' else 1.0; prof = [(a * big_, b * (1 if b > 0.02 else big_), c) for a, b, c in prof]
        rows = np.stack([P + out * (a * s) + up * (np.where(np.array(c) > 0, b - (fall - 1) * 0.045 * c, b) * s)[:, None] for a, b, c in prof])
        rows = np.stack([np.stack([np.interp(np.linspace(0, len(prof) - 1, 40), np.arange(len(prof)), rows[:, j, c]) for c in range(3)], 1) for j in range(150)], 1)
        for _ in range(4):
            rows[1:-1] = 0.5 * rows[1:-1] + 0.25 * (rows[:-2] + rows[2:])
        vv, qq = loft(rows, closed=False)
        co = L.mesh('coatcollar', vv, qq, mat, {'arm': np.zeros(len(vv))})
        ii, jj = qq // 150, qq % 150
        set_uv(co, np.stack([jj * 0.0032 * s, ii * 0.0022 * s], -1).reshape(-1, 2))
        m = co.modifiers.new('thick', 'SOLIDIFY'); m.thickness = 0.0050 * s; m.offset = 0
        m = co.modifiers.new('round', 'BEVEL'); m.width = 0.0018 * s; m.segments = 3; m.limit_method = 'ANGLE'; m.angle_limit = 1.0
    # Pockets and buttons laid on the coat's surface.
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    a = np.empty(len(me.vertices) * 3, F); me.vertices.foreach_get('co', a); a = a.reshape(-1, 3)
    aa = np.empty(len(me.vertices), F); me.attributes['arm'].data.foreach_get('value', aa)      # (the sleeves are in the way there)
    tree = BVHTree.FromPolygons(a.tolist(), [list(p.vertices) for p in me.polygons if aa[p.vertices[0]] < 0.5])
    yc = float(fig['J_chest'][0][1]); hipz = float(fig['J_hip'][0][2]); shz = float(fig['J_shoulder'][0][2]); tlh = shz - hipz

    def onto(ph, z, lift):
        d_ = Vector((math.sin(ph), -math.cos(ph), 0)); o_ = Vector((0, yc, z)) + d_ * 0.5 * s
        h = tree.ray_cast(o_, -d_)
        return None if h[0] is None else np.array(h[0] + h[1] * (lift if h[1].dot(d_) > 0 else -lift))
    for sg in (1, -1):
        for zc, hw, hh, pc in {'jacket': ((hipz + 0.10 * tlh, 0.052, 0.062, 50), (hipz + 0.66 * tlh, 0.040, 0.044, 40)), 'coat': ((hipz + 0.03 * tlh, 0.050, 0.019, 52),), 'bomber': ()}[kind]:
            nx, ny = 34, 34
            G = np.full((ny, nx, 3), np.nan)
            for i in range(ny):
                for j in range(nx):
                    y, x = i / (ny - 1) * 2 - 1, j / (nx - 1) * 2 - 1
                    # rounded lower corners
                    xx = x * (1 - 0.13 * max(0, (-y - 0.70) / 0.30) ** 2)
                    edge = min(1 - abs(x), 1 - abs(y))
                    p = onto(sg * (math.radians(pc) + xx * hw / 0.165), zc + y * hh * s, (0.0040 * min(1, edge / 0.07) ** 0.5 + 0.0002) * s)
                    if p is not None:
                        G[i, j] = p
            if np.isnan(G).any():
                print('BODY pocket off the coat', sg, round(zc, 3)); continue
            for _ in range(2):
                G[1:-1, 1:-1] = 0.5 * G[1:-1, 1:-1] + 0.125 * (G[:-2, 1:-1] + G[2:, 1:-1] + G[1:-1, :-2] + G[1:-1, 2:])
            vv, qq = loft(G, closed=False)
            po = L.mesh('pocket', vv, qq, mat, {'arm': np.zeros(len(vv))}, sub=1)
            ii, jj = qq // nx, qq % nx
            set_uv(po, np.stack([jj * 2 * hw * s / nx, ii * 2 * hh * s / ny], -1).reshape(-1, 2))
    # buttons down his right front edge
    horn = plain(L, 'horn', (0.030, 0.017, 0.011), 0.28, 0.4)
    fr = v[loops_of(d)[int(np.argmax([len(x) for x in loops]))]]
    ed = fr[(fr[:, 0] < 0) & (fr[:, 1] < yc)]
    for z in {'jacket': np.linspace(hipz + 0.28 * tlh, hipz + 0.80 * tlh, 3), 'coat': np.linspace(hipz - 0.02 * tlh, hipz + 0.66 * tlh, 3), 'bomber': []}[kind]:
        nr = ed[np.argsort(np.abs(ed[:, 2] - z))[:4]].mean(0)
        ph = math.atan2(nr[0], -(nr[1] - yc)) - 0.018 / 0.16
        p = onto(ph, z, 0.0016 * s)
        if p is None:
            continue
        n = np.array([math.sin(ph), -math.cos(ph), 0.0])
        s_b = s * (1.35 if kind == 'coat' else 1.0)
        pr = np.array([(0.0, 0.0012), (0.0055, 0.0012), (0.0075, 0.0024), (0.0092, 0.0024), (0.0104, 0.0012), (0.0104, -0.0004), (0.0085, -0.0014)]) * s_b
        a1 = np.cross(n, [0, 0, 1.0]); a1 = unit(a1); a2 = np.cross(n, a1)
        th = np.linspace(0, 2 * np.pi, 40, endpoint=False)
        rows = np.stack([p + n * dz + (a1 * np.cos(th)[:, None] + a2 * np.sin(th)[:, None]) * r_ for r_, dz in pr])
        vv, qq = loft(rows); L.mesh('button', vv, qq, horn)
    fib = fibre_mat(L, 'coatwool', tuple(min(1, x * 2.0 + 0.01) for x in look['coat']))
    if co is not None:
        fibres(L, [ob, co], 90000, 0.0060, 0.000013, fib, rng)


def zipper(L, big, on, rest, v, s, Hn, En, P):
    """A metal zip down both front edges: a cloth tape and small teeth."""
    tape = plain(L, 'tape', (0.012, 0.013, 0.012), 0.9, 0.0, 0.2); metal = L.Nodes('zip'); metal = metal.surface(metal.node('BsdfPrincipled', {'Base Color': (0.075, 0.070, 0.062), 'Metallic': 1.0, 'Roughness': 0.50}).outputs[0])
    i_ = np.nonzero(~on)[0]; zz = rest[big[i_]][:, 2]; m = zz > zz.min() + 0.010 * s; e = v[big[i_[m]]]
    yc = v[:, 1].mean()
    for sg in (1, -1):
        l = e[e[:, 0] * sg > 0]
        if len(l) < 8:
            print('BODY no front edge for the zip', sg); continue
        l = l[np.argsort(-l[:, 2])]; l = np.vstack([l, (En[-1] if En[-1][0] * sg > 0 else En[0])[None]])
        p = resample(l, 260, closed=False)
        for _ in range(12):
            p[1:-1] = 0.5 * p[1:-1] + 0.25 * (p[:-2] + p[2:])
        t = unit(np.gradient(p, axis=0)); inn = unit(np.stack([-np.full(len(p), float(sg)), np.full(len(p), -0.35), np.zeros(len(p))], 1)); inn = unit(inn - t * (inn * t).sum(1)[:, None]); n = np.cross(t, inn); n = n * np.sign((n * [0, -1, 0]).sum(1))[:, None]
        p = p + n * 0.002 * s
        rows = np.stack([p - inn * 0.006 * s, p + inn * 0.0045 * s, p + inn * 0.0055 * s - n * 0.001 * s, p - inn * 0.006 * s - n * 0.0012 * s])
        vv, qq = loft(rows, closed=False); L.mesh('tape', vv, qq, tape)
        q_ = resample(p, int(np.linalg.norm(np.diff(p, axis=0), axis=1).sum() / (0.0042 * s)), closed=False); idx = np.linspace(0, len(p) - 1, len(q_)).astype(int)
        A, B, N_ = t[idx] * 0.0012 * s, inn[idx] * 0.0024 * s, n[idx] * 0.0014 * s; o_ = q_ + inn[idx] * 0.0052 * s + n[idx] * 0.0003 * s
        cor = np.stack([o_ + a * A + b * B + c * N_ for a in (-1, 1) for b in (-1, 1) for c in (-1, 1)], 1)
        fq = np.array([[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]])
        L.mesh('teeth', cor.reshape(-1, 3), (np.arange(len(o_))[:, None, None] * 8 + fq[None]).reshape(-1, 4), metal, smooth=False)
