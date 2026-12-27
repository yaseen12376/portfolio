"""
Cut each garment from the body in its open pose and drape it: a cloth
simulation follows the body into the final stance, so folds form where the
arms come down, at the elbows, over the hem and on the shoes. Simulated at
human size whatever the candidate's size (cloth does not scale).

  blender -b --factory-startup --python clothes.py -- A..F sweater|trousers|jacket|bomber|coat [--frames 60]
      writes build/3d/character/<id>/<garment>.npz
"""
import math
import os
import sys
import time

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.kdtree import KDTree

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
D = os.path.join(ROOT, 'build', '3d', 'character')
F = np.float32
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from models import FAM, SIZE, WEAR, real, NECK

# Lengths at human size. ease: gap between skin and cloth; hem/cuff/neck: where the garment ends (see cut()).
OUTER = ('jacket', 'bomber', 'coat')
G = {
    'sweater': dict(ease=dict(body=0.017, arm=0.014), straight=0.80, stiff=(15, 0.8, 1.5, 250.0), mass=0.30, sub=1),
    'trousers': dict(ease=dict(body=0.009, leg=0.012), straight=0.85, stiff=None, mass=0.32, sub=2),
    'bomber': dict(ease=dict(body=0.034, arm=0.032), straight=0.95, stiff=(30, 5.0, 8.0, 90.0), mass=0.35, sub=1),
    'coat': dict(ease=dict(body=0.036, arm=0.030), straight=0.95, stiff=(30, 5.0, 8.0, 500.0), mass=0.45, sub=1),
    'jacket': dict(ease=dict(body=0.036, arm=0.030), straight=0.95, stiff=(30, 5.0, 8.0, 500.0), mass=0.45, sub=1),
}


def ss(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def neighbours(n, li, ls, lt):
    nx = np.concatenate([li[1:], li[:1]]); nx[ls + lt - 1] = li[ls]
    a, b = np.concatenate([li, nx]), np.concatenate([nx, li])
    deg = np.bincount(a, minlength=n).astype(float)
    return a, b, np.maximum(deg, 1)


def smooth(v, nb, it, lam=0.5, keep=None):
    a, b, deg = nb
    for _ in range(it):
        m = np.stack([np.bincount(a, v[b, c], len(v)) for c in range(3)], 1) / deg[:, None]
        w = lam if keep is None else lam * (1 - keep)[:, None]
        v = v + (m - v) * w
    return v


def smooth3(X, nb, it):
    """smooth() for any number of columns."""
    a, b, deg = nb
    for _ in range(it):
        X = 0.5 * X + 0.5 * np.stack([np.bincount(a, X[b, c], len(X)) for c in range(X.shape[1])], 1) / deg[:, None]
    return X


def normals(v, li, ls, lt):
    a, b, c, d = (v[li[ls + i]] for i in (0, 1, 2, 3))
    n = np.cross(c - a, d - b)
    out = np.zeros_like(v)
    for i in range(4):
        np.add.at(out, li[ls + i], n)
    return unit(out)


def knn(P, Q, k=4):
    kd = KDTree(len(P))
    for i, p in enumerate(P.tolist()):
        kd.insert(p, i)
    kd.balance()
    I, W = np.zeros((len(Q), k), int), np.zeros((len(Q), k))
    for i, q in enumerate(Q.tolist()):
        for j, (_, ix, ds) in enumerate(kd.find_n(q, k)):
            I[i, j], W[i, j] = ix, 1 / max(ds, 1e-6)
    return I, W / W.sum(1, keepdims=True)


def envelope(v, sel, a, b, amount, taper=None, bins=28, sect=24):
    """Straighten a tube of cloth about the axis a->b: hollows along each side are bridged, as cloth hangs."""
    ax = unit(b - a); L = np.linalg.norm(b - a)
    p = v[sel] - a; t = p @ ax; r = p - np.outer(t, ax)
    u = unit(np.cross(ax, [0, 1.0, 0.0])); w = np.cross(ax, u)
    th = np.arctan2(r @ w, r @ u); d = np.linalg.norm(r, axis=1)
    ti = np.clip(t / L, -0.2, 1.2)
    bi = np.clip(((ti + 0.2) / 1.4 * bins).astype(int), 0, bins - 1); si = ((th + np.pi) / (2 * np.pi) * sect).astype(int) % sect
    R = np.zeros((sect, bins)); C = np.zeros((sect, bins))
    np.add.at(R, (si, bi), d); np.add.at(C, (si, bi), 1)
    R = np.where(C > 0, R / np.maximum(C, 1), np.nan)
    E = np.zeros_like(R)
    x = np.arange(bins)
    for s in range(sect):
        ok = ~np.isnan(R[s])
        if ok.sum() < 2:
            E[s] = 0; continue
        y = np.interp(x, x[ok], R[s][ok])
        for i in range(bins):         # upper envelope: the highest chord over each point
            lo, hi = y[:i + 1], y[i:]
            j, k = np.meshgrid(np.arange(i + 1), np.arange(i, bins), indexing='ij')
            f = np.where(k > j, (i - j) / np.maximum(k - j, 1), 0)
            E[s, i] = (y[j] * (1 - f) + y[k] * f).max()
    fb = (ti + 0.2) / 1.4 * bins - 0.5; b0 = np.clip(np.floor(fb).astype(int), 0, bins - 2); ff = np.clip(fb - b0, 0, 1)
    fs = (th + np.pi) / (2 * np.pi) * sect - 0.5; s0 = np.floor(fs).astype(int); gs = fs - s0
    e = sum(E[(s0 + i) % sect, b0 + j] * (gs if i else 1 - gs) * (ff if j else 1 - ff) for i in (0, 1) for j in (0, 1))
    nd = np.maximum(d, d + amount * (e - d))
    if taper is not None:
        nd = taper(ti, nd)
    v[sel] = v[sel] + r * (nd / np.maximum(d, 1e-6) - 1)[:, None]
    return v


# How a trouser leg is cut: half its width across and front to back, from the crotch (0) over the knee (0.5) to the hem (1).
CUT = {
    'slim': dict(across=[(0, 0.080), (0.22, 0.0755), (0.5, 0.0665), (0.75, 0.0605), (1, 0.0560)], deep=[(0, 0.096), (0.22, 0.087), (0.5, 0.073), (0.75, 0.0680), (1, 0.0650)]),
    'straight': dict(across=[(0, 0.083), (0.22, 0.079), (0.5, 0.0710), (0.75, 0.0655), (1, 0.0620)], deep=[(0, 0.098), (0.22, 0.090), (0.5, 0.078), (0.75, 0.0735), (1, 0.0715)]),
}


def folds(cid, P, V, li, ls, lt, Jn, J0, zc, nb):
    """The folds a tailor would expect, laid by hand: the break where the front meets the shoe, crescents behind a bent
    knee, lines drawn from the crotch, and a slow unevenness all over. P: the garment as cut (gives each point's place
    on the leg), V: the same points in the stance. Heights are from the hem, angles from the front, plus outward."""
    rng = np.random.default_rng(11)
    left = P[:, 0] > 0
    hem = np.where(left, *[P[m, 2].min() for m in (left, ~left)])
    kn, an = J0['knee'][0][2], J0['ankle'][0][2]
    cx = np.interp(P[:, 2], [an, kn, J0['hip'][0][2]], [J0[n][0][0] for n in ('ankle', 'knee', 'hip')]) * np.where(left, 1, -1)
    cy = np.interp(P[:, 2], [an, kn, J0['hip'][0][2]], [J0[n][0][1] for n in ('ankle', 'knee', 'hip')])
    sg = np.where(left, 1.0, -1.0)
    a = np.degrees(np.arctan2((P[:, 0] - cx) * sg, -(P[:, 1] - cy)))            # 0 front, 90 outside, -90 inside, 180 behind
    leg = kn - hem.min()                                                       # knee to hem
    h = (P[:, 2] - hem) / leg * 0.44                                           # as if every shin were 0.44 long
    on = ss(zc + 0.02, zc - 0.05, P[:, 2])
    back = np.minimum(np.abs(a - 180), np.abs(a + 180)) * np.sign(a)           # degrees from the middle of the back, + outside
    disp = np.zeros(len(P))

    def fold(x, w, amp, along):
        """A ridge with a hollow under it: round above, tighter below. x: distance above the ridge's line."""
        y = np.where(x > 0, x / (1.25 * w), x / (0.75 * w))
        return amp * along * (np.exp(-y ** 2) - 0.72 * np.exp(-((x + 1.55 * w) / (0.70 * w)) ** 2))
    for i, m in ((0, left), (1, ~left)):
        bend = 1.0 if i == 0 else 0.55                                          # his left knee is the soft one
        up = np.abs(a)
        D_ = np.zeros(len(P))
        # The break: across the front just above the shoe, climbing round to the back and dying there.
        D_ += fold(h - (0.070 + 0.030 * (up / 90) ** 1.3 + 0.006 * np.sin(np.radians(a * 2 + 40 * i))), 0.0135, 0.0088, ss(135, 60, up))
        # a second one crossing above it from the outside in front to the inside behind, and a third, slighter
        D_ += fold(h - (0.118 + 0.00030 * a * (1 if i == 0 else -1) + 0.012 * (up / 90) ** 1.5), 0.0125, 0.0052, ss(120, 45, np.abs(a - (18 if i == 0 else -22))))
        D_ += fold(h - (0.163 - 0.00034 * a * (1 if i == 0 else -1)), 0.0130, 0.0030, ss(95, 25, np.abs(a - (-35 if i == 0 else 30))))
        # Behind the knee: crescents, open upward.
        for dh, am, wd, sh in ((0.036, 0.0036, 62, 12), (0.004, 0.0062, 78, -4), (-0.036, 0.0046, 66, 10), (-0.074, 0.0026, 50, -10)):
            D_ += bend * fold(h - (0.44 + dh + 0.030 * (np.abs(back - sh) / 80) ** 2), 0.0130, am, ss(wd + 25, wd * 0.35, np.abs(back - sh)))
        # A long soft pull from the outside of the hip to the inside of the knee, in front.
        s_ = np.clip((h - 0.46) / 0.36, 0, 1)
        D_ += 0.0030 * np.exp(-((a - (-50 + 95 * s_)) / 17) ** 2) * ss(0.0, 0.25, s_) * ss(1.0, 0.65, s_)
        D_ -= 0.0026 * np.exp(-((a - (-80 + 95 * s_)) / 17) ** 2) * ss(0.0, 0.25, s_) * ss(1.0, 0.65, s_)
        disp = np.where(m, D_, disp)
    # From the crotch: short lines that fan out over the front of the thighs.
    X, Z = np.abs(P[:, 0]), P[:, 2] - (zc + 0.012)
    front = ss(0.0, -0.03, P[:, 1] - cy)
    for i, m in ((0, left), (1, ~left)):
        for ang, ln, am in ((28 + 4 * i, 0.105, 0.0040), (4 - 5 * i, 0.095, 0.0046), (-26 + 6 * i, 0.080, 0.0034)):
            c_, s_ = np.cos(np.radians(ang)), np.sin(np.radians(ang))
            u, w = X * c_ + Z * s_, Z * c_ - X * s_ + 0.05 * (X / 0.1) ** 2
            disp += np.where(m, am * front * ss(0.004, 0.030, u) * ss(ln, ln * 0.45, u) * (np.exp(-(w / 0.0085) ** 2) - 0.6 * np.exp(-((w + 0.0145) / 0.0085) ** 2)), 0)
    # Nothing hangs perfectly even.
    wob = sum(rng.normal(0, 1) * np.sin(P @ (rng.normal(0, 1, 3) * [26, 26, 9]) + rng.uniform(0, 6.28)) for _ in range(9)) / 3
    disp += 0.0016 * wob * ss(zc + 0.05, zc - 0.04, P[:, 2]) * ss(0.0, 0.03, h)
    r = V + normals(V, li, ls, lt) * disp[:, None]
    # In front the hem rides forward over the instep; behind, the leg drops straight to the heel.
    low = ss(0.10, 0.0, h)
    r[:, 1] -= 0.013 * low * ss(90, 20, np.abs(a)); r[:, 2] += 0.004 * low * np.sin(np.radians(2 * a + 30))
    return smooth(r, nb, 1, 0.4)


def main():
    a = sys.argv[sys.argv.index('--') + 1:]
    cid, kind = a[0], a[1]
    frames = int(a[a.index('--frames') + 1]) if '--frames' in a else 44
    g, k = G[kind], SIZE[cid]
    t0 = time.time()
    d = np.load(os.path.join(D, cid, 'figure.npz' if kind != 'trousers' or real(cid) else 'legs.npz'))
    li, ls, lt, W, names = d['li'], d['ls'], d['lt'], d['W'], [str(x) for x in d['names']]
    nb = neighbours(len(W), li, ls, lt)
    J = {n[2:]: d[n] / k for n in d.files if n.startswith('O_')}        # open-pose joints, (left, right)
    keep = W[:, [i for i, n in enumerate(names) if n.split('.')[0] in ('hand', 'foot')]].sum(1)
    seq = np.stack([smooth(s.astype(float) / k, nb, 14, 0.5, np.clip(keep * 1.5, 0, 1)) for s in d['seq']])   # the body without its muscles
    v0 = seq[0]
    grp = lambda *b: W[:, [i for i, n in enumerate(names) if n.split('.')[0] in b]].sum(1)
    arm, leg = grp('uparm', 'loarm', 'hand'), grp('thigh', 'shin', 'foot')
    head = grp('neck', 'head')
    quad = lt == 4
    fl = ls[quad]
    q = li[fl[:, None] + np.arange(4)]
    tri = [li[s:s + n] for s, n in zip(ls[~quad], lt[~quad])]

    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    bm = bmesh.new()
    la, lh, ll, lk = (bm.verts.layers.float.new(n) for n in ('arm', 'head', 'leg', 'skirt'))
    vs = [bm.verts.new(p) for p in v0.tolist()]
    for x, v in enumerate(vs):
        v[la], v[lh], v[ll] = float(arm[x]), float(head[x]), float(leg[x])
    for f in list(q.tolist()) + [list(t) for t in tri]:
        try:
            bm.faces.new([vs[i] for i in f])
        except ValueError:
            pass

    def cut(co, no, test):
        fs = [f for f in bm.faces if test(f)]
        es = {e for f in fs for e in f.edges}; vv = {v for f in fs for v in f.verts}
        bmesh.ops.bisect_plane(bm, geom=list(vv) + list(es) + fs, plane_co=Vector(co), plane_no=Vector(no), clear_outer=True, dist=1e-5)

    mean = lambda f, l: sum(v[l] for v in f.verts) / len(f.verts)
    hipz = J['hip'][0][2]
    top = J['shoulder'][0][2]
    tl = top - hipz
    if kind != 'trousers':
        hem = hipz + {'sweater': 0.16, 'jacket': -0.13, 'bomber': 0.10, 'coat': -0.13}[kind] * tl
        crew = kind == 'sweater' and WEAR[cid]['neck'] == 'crew'
        neck = J['neck'][0]
        nd = unit(J['head'][0] - neck)
        for i in (0, 1):
            e, w = J['elbow'][i], J['wrist'][i]
            sg = 1 if i == 0 else -1
            cut(e + (w - e) * {'sweater': 0.80, 'jacket': 0.93, 'bomber': 0.76, 'coat': 0.95}[kind], unit(w - e), lambda f: mean(f, la) > 0.5 and sg * f.calc_center_median().x > 0)
        nc = neck + nd * (((0.040 if FAM[cid] == 'R' else 0.026) if crew else 0.034) if kind == 'sweater' else NECK[kind])
        cut(nc, unit(nd + np.array([0, -0.32, 0])) if crew else nd, lambda f: math.hypot(f.calc_center_median().x, f.calc_center_median().y - nc[1]) < 0.115 and f.calc_center_median().z > neck[2] - 0.05)
        cut((0, 0, hem), (0, 0, -1), lambda f: mean(f, la) < 0.5)
        # anything the planes left behind (hands, head, legs)
        keepf = set()
        seed = min(bm.faces, key=lambda f: (f.calc_center_median() - Vector((0, -0.1, (hem + top) / 2))).length)
        st = [seed]
        while st:
            f = st.pop()
            if f in keepf:
                continue
            keepf.add(f)
            st += [x for e in f.edges for x in e.link_faces if x not in keepf]
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if f not in keepf], context='FACES')
        if kind == 'coat':
            # The skirt: the hem carried on down, row by row, a little wider each time, to just above the knee.
            kz = J['knee'][0][2] + 0.055; rows = max(4, round((hem - kz) / 0.045)); st_ = (hem - kz) / rows
            es = [e for e in bm.edges if len(e.link_faces) == 1 and all(abs(v.co.z - hem) < 2e-3 for v in e.verts)]
            for _ in range(rows):
                g_ = bmesh.ops.extrude_edge_only(bm, edges=es)['geom']
                nv = [x for x in g_ if isinstance(x, bmesh.types.BMVert)]; es = [x for x in g_ if isinstance(x, bmesh.types.BMEdge)]
                for v in nv:
                    rr = math.hypot(v.co.x, v.co.y - neck[1]); f_ = 1 + 0.075 * st_ / max(rr, 0.05)
                    v.co = Vector((v.co.x * f_, neck[1] + (v.co.y - neck[1]) * f_, v.co.z - st_)); v[la] = 0.0; v[lk] = 1.0
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        if kind in OUTER:
            # Open down the front.
            bmesh.ops.bisect_plane(bm, geom=list(bm.verts) + list(bm.edges) + list(bm.faces), plane_co=(0, 0, 0), plane_no=(1, 0, 0), dist=1e-5)
            es = [e for e in bm.edges if all(abs(v.co.x) < 1e-4 for v in e.verts) and all(v.co.y < neck[1] for v in e.verts)]
            bmesh.ops.split_edges(bm, edges=es)
    else:
        waist = hipz + 0.26 * tl
        cut((0, 0, waist), (0, 0, 1), lambda f: True)
        for i in (0, 1):
            kn, an = J['knee'][i], J['ankle'][i]; sg = 1 if i == 0 else -1
            cut(an + (an - kn) * -0.02, unit(an - kn), lambda f: sg * f.calc_center_median().x > 0 and f.calc_center_median().z < kn[2])
        seed = min(bm.faces, key=lambda f: (f.calc_center_median() - Vector((0, -0.12, hipz + 0.04))).length)
        keepf, st = set(), [seed]
        while st:
            f = st.pop()
            if f in keepf:
                continue
            keepf.add(f); st += [x for e in f.edges for x in e.link_faces if x not in keepf]
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if f not in keepf], context='FACES')
    loose = [v for v in bm.verts if not v.link_faces]
    bmesh.ops.delete(bm, geom=loose, context='VERTS')
    me = bpy.data.meshes.new('g0'); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new('g0', me); sc.collection.objects.link(ob)
    m = ob.modifiers.new('s', 'SUBSURF'); m.levels = m.render_levels = g['sub']; m.boundary_smooth = 'PRESERVE_CORNERS'
    dg = bpy.context.evaluated_depsgraph_get()
    em = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    n = len(em.vertices)
    P = np.empty(n * 3, F); em.vertices.foreach_get('co', P); P = P.reshape(-1, 3).astype(float)
    ql = np.empty(len(em.loops), np.int32); em.loops.foreach_get('vertex_index', ql)
    qs = np.arange(len(em.polygons)) * 4; qt = np.full(len(em.polygons), 4)
    assert len(ql) == 4 * len(qs), 'garment should be all quads'
    need = {'sweater': 4, 'trousers': 3}.get(kind, 3)
    print('BODY cut', kind, n, 'points', '%.0fs' % (time.time() - t0))
    # What each cloth point belongs to, from the body under it.
    I, w = knn(v0, P)
    pick = lambda x: (x[I] * w).sum(1)
    ga, gl, gh = pick(arm), pick(leg), pick(head)
    GW = (W[I] * w[..., None]).sum(1)
    if kind == 'coat':      # beside the hands, but not theirs
        sk = np.empty(n, F); em.attributes['skirt'].data.foreach_get('value', sk); sk = sk > 0.01; ga = np.where(sk, 0.0, ga)
        for i, nm in enumerate(names):
            if nm.split('.')[0] in ('uparm', 'loarm', 'hand'):
                GW[:, names.index('pelvis')] += np.where(sk, GW[:, i], 0); GW[:, i] = np.where(sk, 0, GW[:, i])
    ed = np.sort(np.stack([ql, np.roll(ql.reshape(-1, 4), -1, 1).ravel()], 1), 1)
    ue, cnt = np.unique(ed, axis=0, return_counts=True)
    be = ue[cnt == 1]
    # Neighbours for smoothing: a point on an open edge looks only along that edge, or the hems would creep up.
    a_, b_, _ = neighbours(n, ql, qs, qt)
    isb = np.zeros(n, bool); isb[be.ravel()] = True
    ka, kb = np.concatenate([a_[~isb[a_]], be[:, 0], be[:, 1]]), np.concatenate([b_[~isb[a_]], be[:, 1], be[:, 0]])
    gnb = ka, kb, np.maximum(np.bincount(ka, minlength=n).astype(float), 1)
    N = normals(P, ql, qs, qt)
    base = P.copy()
    # Ease, then hang straight.
    es = g['ease']
    ease = es['body'] * (1 - ga) * (1 - gl) + es.get('arm', 0) * ga + es.get('leg', 0) * gl
    P = P + N * ease[:, None]
    if kind != 'trousers':
        nk, pv = J['neck'][0], J['pelvis'][0]
        bod = ga < 0.5
        lo = (P[:, 2] < J['shoulder'][0][2] - 0.06)
        tors = bod & lo
        P = envelope(P, tors, np.array([0, nk[1], P[tors, 2].max()]), np.array([0, pv[1], min(P[:, 2].min(), hem)]), g['straight'] * (0.7 if cid == 'A' else 1))
        for i in (0, 1):
            sg = 1 if i == 0 else -1
            s = (ga > 0.6) & (P[:, 0] * sg > 0)
            P = envelope(P, s, J['shoulder'][i], J['wrist'][i], 0.6)
    else:
        # Cut, not shrink-wrapped: below the crotch each leg takes the pattern's own outline round a straight line from hip to ankle.
        cu = CUT[WEAR[cid]['cut']]; prof = lambda n, t: np.interp(t, *np.array(cu[n]).T)
        zc = P[np.abs(P[:, 0]) < 0.004, 2].min()
        # From waist to thigh one easy line down the outside, whatever the hip bone does under it.
        z = P[:, 2]; bz = np.linspace(zc - 0.02, z.max(), 24); W0 = np.array([np.abs(P[np.abs(z - b) < 0.012, 0]).max() for b in bz])
        u_ = (bz - bz[0]) / (bz[-1] - bz[0]); w0 = J['hip'][0][0] + prof('across', 0.0) + 0.002
        want = w0 + (min(W0[-1], w0 * 0.97) - w0) * u_ ** 1.6
        P[:, 0] *= 1 + (np.interp(z, bz, want / W0) - 1) * ss(zc - 0.04, zc + 0.03, z)
        for i in (0, 1):
            sg = 1 if i == 0 else -1
            s = (P[:, 0] * sg > 0) & (P[:, 2] < zc + 0.06)
            h, kn, an = J['hip'][i], J['knee'][i], J['ankle'][i]
            z, zs = P[s, 2], [an[2], kn[2], h[2]]
            cx, cy = np.interp(z, zs, [an[0], kn[0], h[0]]), np.interp(z, zs, [an[1] - 0.004, kn[1], h[1] + 0.006])
            t = (zc - z) / (zc - P[:, 2].min())
            t = np.where(z > kn[2], 0.5 * (zc - z) / (zc - kn[2]), 0.5 + 0.5 * (kn[2] - z) / (kn[2] - P[:, 2].min()))
            a_ = np.arctan2(P[s, 0] - cx, P[s, 1] - cy)
            e = np.abs(np.sin(a_) / prof('across', t)) ** 2.15 + np.abs(np.cos(a_) / prof('deep', t)) ** 2.15
            rr = e ** (-1 / 2.15); w_ = ss(zc + 0.05, zc - 0.10, z)
            r0 = np.hypot(P[s, 0] - cx, P[s, 1] - cy); r1 = r0 + (rr - r0) * w_
            P[s, 0], P[s, 1] = cx + np.sin(a_) * r1, cy + np.cos(a_) * r1
        # The hem is cut on a slant: over the heel behind, resting on the instep in front.
        zl = P[:, 2].min(); kz = J['knee'][0][2]
        ay = np.where(P[:, 0] > 0, J['ankle'][0][1], J['ankle'][1][1])
        P[:, 2] += ss(kz * 0.5 + zl * 0.5, zl, P[:, 2]) * np.interp(P[:, 1] - ay, [-0.06, -0.01, 0.06], [-0.001, -0.024, -0.054])
    P = smooth(P, gnb, 6, 0.5, keep=None)
    if kind in OUTER:
        if kind != 'bomber':
            P[:, 2] -= 0.09 * tl * ss(hipz + 0.25 * tl, hem, P[:, 2])
        # Worn open: the front edges turned back round the chest, wider toward the hem.
        yc = J['chest'][0][1] + 0.01
        sg = np.where(P[:, 0] >= 0, 1.0, -1.0)
        ed0 = np.zeros(n, bool); ed0[be.ravel()] = True
        # a point on the cut belongs to the side its faces are on
        fx = base[ql.reshape(-1, 4)].mean(1)[:, 0]
        side = np.zeros(n); np.add.at(side, ql, np.repeat(np.sign(fx), 4)); sg = np.where(np.abs(base[:, 0]) < 0.004, np.sign(side), np.sign(base[:, 0])); sg = np.where(sg == 0, 1.0, sg)
        P[:, 0] = sg * np.maximum(sg * P[:, 0], 0.7 * np.abs(base[:, 0]))      # (between the legs the two fronts had been eased past each other)
        ph = np.degrees(np.arctan2(np.abs(P[:, 0]), -(P[:, 1] - yc))); rr = np.hypot(P[:, 0], P[:, 1] - yc)
        u = (P[:, 2].max() - P[:, 2]) / (P[:, 2].max() - P[:, 2].min())
        p0 = np.interp(u, [0, 0.12, 0.45, 1.0], [6, 17, 21, 27])
        ph2 = np.where((ph < 90) & (ga < 0.5), p0 + ph * (1 - p0 / 90), ph)
        bodyside = ga < 0.5
        P[:, 0] = np.where(bodyside, sg * np.sin(np.radians(ph2)) * rr, P[:, 0]); P[:, 1] = np.where(bodyside, yc - np.cos(np.radians(ph2)) * rr, P[:, 1])
        if kind == 'coat':      # a heavy skirt hangs in a few broad flutes, deeper toward the hem
            t_ = ss(hem + 0.10, P[:, 2].min(), P[:, 2]) * (ga < 0.5); ph3 = np.arctan2(P[:, 0], -(P[:, 1] - yc)); rr3 = np.hypot(P[:, 0], P[:, 1] - yc)
            w3 = 0.016 * t_ * (np.sin(7 * ph3 + 0.6) * 0.6 + np.sin(11 * ph3 + 2.0) * 0.4 + 0.25 * np.sin(4 * ph3)) * ss(0.30, 0.55, np.abs(ph3))
            P[:, 0] *= 1 + w3 / rr3; P[:, 1] = yc + (P[:, 1] - yc) * (1 + w3 / rr3)
        P = smooth(P, gnb, 2, 0.5, keep=ed0.astype(float))
    # The cloth's own copy of the pose, for the points that are held: it moves with the bones under it.
    if kind != 'trousers':
        for i, nm in enumerate(names):
            if nm.split('.')[0] in ('thigh', 'shin', 'foot'):       # hangs from the hips; it doesn't follow each leg
                GW[:, names.index('pelvis')] += GW[:, i]; GW[:, i] = 0
    else:
        for i, nm in enumerate(names):
            if nm.startswith('foot'):                               # the hem stays with the shin when the foot turns
                GW[:, names.index('shin.' + nm[-1])] += GW[:, i]; GW[:, i] = 0
    GW = smooth3(GW, gnb, 12)
    GS = np.stack([np.einsum('nb,bnj->nj', GW, np.einsum('bij,nj->bni', At, P) + bt[:, None]) for At, bt in zip(d['A'], d['b'] / k)])
    # Loops of the garment's edges, in order.
    nxt = {}
    for x, y in be.tolist():
        nxt.setdefault(x, []).append(y); nxt.setdefault(y, []).append(x)
    seen, loops = set(), []
    for s0 in nxt:
        if s0 in seen:
            continue
        lp, cur, prev = [s0], nxt[s0][0], s0
        seen.add(s0)
        while cur != s0 and cur not in seen:
            seen.add(cur); lp.append(cur)
            o = [y for y in nxt[cur] if y != prev]
            if not o:
                break
            prev, cur = cur, o[0]
        loops.append(np.array(lp))
    loops = [l for l in loops if len(l) > 12]
    assert len(loops) == need, f'{kind}: {len(loops)} edges, expected {need}'
    # smooth the held rings: round, level bands
    pin = np.zeros(n)
    held = []
    for l in loops:
        c = P[l].mean(0)
        if kind == 'sweater':
            pin[l] = 1; held.append(l)
        elif kind == 'trousers' and c[2] > hipz:
            pin[l] = 1; held.append(l)
    if kind in OUTER:
        nk = J['neck'][0]
        dn = np.linalg.norm((P - nk) * [1, 1, 1.2], axis=1)
        edge = np.zeros(n, bool); edge[be.ravel()] = True
        pin = np.where(edge & (P[:, 2] > top - 0.02) & (ga < 0.3), 1.0, 0.0)
        pin = np.maximum(pin, 0.35 * ss(0.17, 0.08, dn))
        pin = np.maximum(pin, np.where(ga > 0.5, 0.10, 0.45))
    for t in range(len(GS)):
        for l in held:
            r = GS[t][l]
            for _ in range(12):
                r = 0.5 * r + 0.25 * (np.roll(r, 1, 0) + np.roll(r, -1, 0))
            c = r.mean(0); GS[t][l] = c + (r - c) * 1.03
    if kind == 'trousers':
        r = folds(cid, P, GS[-1], ql, qs, qt, {n: d['J_' + n] / k for n in ('hip', 'knee', 'ankle')}, J, zc, gnb)
        out = {f'loop{i}': l for i, l in enumerate(loops)}
        np.savez(os.path.join(D, cid, kind + '.npz'), v=(r * k).astype(F), rest=(P * k).astype(F), held=(GS[-1] * k).astype(F), li=ql, ls=qs, lt=qt, arm=ga.astype(F), leg=gl.astype(F), W=GW.astype(F), nloops=len(loops), **out)
        print('BODY folded', cid, n, 'points', '%.0fs' % (time.time() - t0)); return
    pin = np.maximum(pin, 0.004)

    # ---- simulate
    def animated(name, V, faces):
        mm = bpy.data.meshes.new(name); mm.from_pydata(V[0].tolist(), [], faces)
        o = bpy.data.objects.new(name, mm); sc.collection.objects.link(o)
        o.shape_key_add(name='b')
        K = len(V)
        for i in range(1, K):
            sk = o.shape_key_add(name=f'k{i}')
            sk.data.foreach_set('co', V[i].astype(F).ravel())
            step = move / (K - 1)
            for fr, val in ((1 + settle + (i - 1) * step, 0.0), (1 + settle + i * step, 1.0), (1 + settle + (i + 1) * step, 0.0 if i < K - 1 else 1.0)):
                sk.value = val; sk.keyframe_insert('value', frame=fr)
        for fc in (o.data.shape_keys.animation_data.action.layers[0].strips[0].channelbags[0].fcurves):
            for kp in fc.keyframe_points:
                kp.interpolation = 'LINEAR'
        return o
    settle, move = 4, int(frames * 0.5)
    # The body under it; the jacket goes over the sweater, the sweater over the trousers' waist.
    cs = seq
    if kind in OUTER:
        cs = np.stack([s + normals4(s, li, ls, lt) * (0.022 * (1 - keep) * (1 - leg * 0.6))[:, None] for s in seq])
    elif kind == 'sweater':
        cs = np.stack([s + normals4(s, li, ls, lt) * (0.006 * grp('pelvis', 'waist'))[:, None] for s in seq])
    col = animated('body', cs, [li[s:s + c].tolist() for s, c in zip(ls, lt)])
    col.modifiers.new('c', 'COLLISION')
    col.collision.thickness_outer = 0.004; col.collision.thickness_inner = 0.02; col.collision.cloth_friction = 12
    ob2 = animated('cloth', GS, ql.reshape(-1, 4).tolist())
    vg = ob2.vertex_groups.new(name='pin')
    for val in np.unique(np.round(pin, 3)):
        vg.add(np.nonzero(np.round(pin, 3) == val)[0].tolist(), float(val), 'REPLACE')
    c = ob2.modifiers.new('cloth', 'CLOTH')
    s = c.settings
    s.quality = 5; s.mass = g['mass']; s.air_damping = 1.5
    ten, com, she, ben = g['stiff']
    s.tension_stiffness, s.compression_stiffness = ten, com; s.shear_stiffness = she; s.bending_stiffness = ben
    s.tension_damping = s.compression_damping = 12; s.shear_damping = 8; s.bending_damping = 5.0
    s.vertex_group_mass = 'pin'; s.pin_stiffness = 1.0
    cc = c.collision_settings
    cc.collision_quality = 2; cc.distance_min = 0.006; cc.use_self_collision = True; cc.self_distance_min = 0.006; cc.self_friction = 6
    c.point_cache.frame_start, c.point_cache.frame_end = 1, frames
    sc.frame_start, sc.frame_end = 1, frames
    if kind in OUTER:
        sc.gravity = (0, 0, -4.0)
    for fr in range(1, frames + 1 if '--held' not in a else 2):
        sc.frame_set(fr)
    dg = bpy.context.evaluated_depsgraph_get()
    r = np.empty(n * 3, F); ob2.evaluated_get(dg).data.vertices.foreach_get('co', r); r = r.reshape(-1, 3)
    # Broad folds only, then clear of the body again.
    r = smooth(r.astype(float), gnb, 5, 0.5, keep=np.clip(pin * 2, 0, 1))
    r = clear(r, cs[-1], normals4(cs[-1], li, ls, lt), 0.007)
    out = {f'loop{i}': l for i, l in enumerate(loops)}
    if '--held' in a:
        r = clear(GS[-1].copy(), cs[-1], normals4(cs[-1], li, ls, lt), 0.007)
    np.savez(os.path.join(D, cid, kind + '.npz'), v=(r * k).astype(F), rest=(P * k).astype(F), held=(GS[-1] * k).astype(F), li=ql, ls=qs, lt=qt, arm=ga.astype(F), leg=gl.astype(F), W=GW.astype(F), pin=pin.astype(F), nloops=len(loops), **out)
    print('BODY draped', cid, kind, n, 'points', [len(l) for l in loops], '%.0fs' % (time.time() - t0), 'box', (r.min(0) * k).round(3), (r.max(0) * k).round(3))


def clear(p, bv, bn, gap):
    """Points kept at least `gap` outside a body."""
    kd = KDTree(len(bv))
    for i, x in enumerate(bv.tolist()):
        kd.insert(x, i)
    kd.balance()
    for _ in range(3):
        for i, x in enumerate(p.tolist()):
            hit = kd.find_n(x, 3)
            j = [h[1] for h in hit]
            n = unit(bn[j].mean(0)); d = float((np.array(x) - bv[j].mean(0)) @ n)
            if -0.06 < d < gap:
                p[i] += n * (gap - d)
    return p


def normals4(v, li, ls, lt):
    m = lt >= 4
    return normals(v, li, ls[m], lt[m])


if __name__ == '__main__':
    main()
