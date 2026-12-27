"""Hair in Blender: loads hair.npz (see curls.py) as hair curves, gives each part its strand shader,
tints the scalp and beard on the skin, and lays the tear line along the lower lids. Called by look.py."""
import os
import sys

import bpy
import numpy as np

from models import WEAR
from toon import T as TOONS

F = np.float32

# melanin root, tip, redness, roughness, radial roughness, random colour
HAIR = {
    'curls': (0.925, 0.835, 0.17, 0.26, 0.36, 0.20), 'fly': (0.91, 0.84, 0.17, 0.32, 0.42, 0.16), 'shorts': (0.94, 0.88, 0.22, 0.38, 0.45, 0.14),
    'brows': (0.95, 0.90, 0.28, 0.38, 0.45, 0.10), 'lashes': (1.0, 1.0, 0.30, 0.30, 0.40, 0.0), 'beard': (0.94, 0.88, 0.34, 0.40, 0.45, 0.18),
    'fuzz': (0.42, 0.34, 0.45, 0.50, 0.60, 0.10),
}


def strands_mat(L, name, m, roots=False):
    n = L.Nodes('hair_' + name)
    info = n.node('HairInfo')
    mel = n.node('MapRange', {'Value': info.outputs['Intercept'], 'To Min': m[0], 'To Max': m[1]}).outputs[0]
    if roots:      # nearly black where they leave the scalp: at a parting a strong light shone through them as a pale comb
        mel = n.math('MAXIMUM', mel, n.node('MapRange', {'Value': info.outputs['Intercept'], 'From Min': 0.03, 'From Max': 0.22, 'To Min': 0.995, 'To Max': m[0]}).outputs[0])
    h = n.node('BsdfHairPrincipled', model='CHIANG', parametrization='MELANIN')
    h.inputs['Melanin Redness'].default_value = m[2]
    h.inputs['Roughness'].default_value = m[3]
    h.inputs['Radial Roughness'].default_value = m[4]
    h.inputs['Coat'].default_value = 0.0
    h.inputs['IOR'].default_value = 1.55
    h.inputs['Random Color'].default_value = m[5]
    h.inputs['Random Roughness'].default_value = 0.12
    h.inputs['Random'].default_value = 0.0
    n.put(info.outputs['Random'], h.inputs['Random'])
    n.put(mel, h.inputs['Melanin'])
    return n.surface(h.outputs[0])


def curves(L, name, pts, radius, mat):
    cu = bpy.data.hair_curves.new(name)
    C, S, _ = pts.shape
    cu.add_curves([S] * C)
    cu.position_data.foreach_set('vector', np.ascontiguousarray(pts, F).ravel())
    r = cu.attributes.get('radius') or cu.attributes.new('radius', 'FLOAT', 'POINT')
    r.data.foreach_set('value', np.ascontiguousarray(radius, F).ravel())
    cu.materials.append(mat)
    return L.link(bpy.data.objects.new(name, cu))


def tube(p, r, seg=10):
    t = np.gradient(p, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True)
    a = np.cross(t, [0, 1.0, 0]); a /= np.linalg.norm(a, axis=1, keepdims=True); b = np.cross(t, a)
    th = np.linspace(0, 2 * np.pi, seg, endpoint=False)
    v = p[:, None] + (a[:, None] * np.cos(th)[None, :, None] + b[:, None] * np.sin(th)[None, :, None]) * r[:, None, None]
    n = len(p)
    q = [[i * seg + j, i * seg + (j + 1) % seg, (i + 1) * seg + (j + 1) % seg, (i + 1) * seg + j] for i in range(n - 1) for j in range(seg)]
    return v.reshape(-1, 3), np.array(q)


def build(L, cid, skin, mk, k, o):
    src = o.get('hairfrom', cid)
    h = np.load(os.path.join(L.D, src, 'hair.npz' if src == cid else f'hair_on_{cid}.npz'))
    only = o.get('only')
    for name, m in HAIR.items():
        if name + '_p' not in h.files or (only and name not in only.split('+')):
            continue
        if cid in TOONS and name == 'curls':      # darker ends: against a strong back light pale ones glow
            m = (0.935, 0.895, m[2], 0.34, 0.48, m[5])
        r = h[name + '_r'] * (0.55 if name == 'fuzz' else 1.0)
        if cid in TOONS and WEAR[cid]['neck'] == 'crew' and name == 'fuzz':      # (over a crew neck the back of the neck is drawn in, and these would stay behind in the air)
            p0 = h[name + '_p'][:, 0]; r = r * ~((p0[:, 2] < mk['marks']['nape'][2] + 0.004 * k) & (p0[:, 1] > -0.06 * k))[:, None]
        curves(L, name, h[name + '_p'], r, strands_mat(L, name, m, cid in TOONS and name == 'curls'))
        print('HAIR', name, h[name + '_p'].shape)
    # Scalp and beard tint: from the dense skin to the nearest vertices of the mesh.
    from mathutils.kdtree import KDTree
    dv = np.load(os.path.join(L.D, cid, 'skin_dense.npz'))['v']
    kd = KDTree(len(dv))
    for i, p in enumerate(dv.tolist()):
        kd.insert(p, i)
    kd.balance()
    me = skin.data
    v = np.empty(len(me.vertices) * 3, F); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3)
    i = np.fromiter((kd.find(p)[1] for p in v.tolist()), np.int64, len(v))
    # (subdivision pulls the surface in a little; the nearest point is still the right zone)
    L.set_attrs(me, {'scalp': h['scalp'][i], 'beard': h['shade'][i] * {'A': 0.55, 'B': 0.75, 'C': 0.65, 'D': 0.45, 'E': 0.68, 'F': 0.62, 'G': 0.45, 'H': 0.70, 'I': 0.72, 'J': 0.52, 'K': 0.80, 'L': 0.45, 'M': 0.68, 'N': 0.60, **{c: t['tint'] for c, t in TOONS.items()}}[cid]})
    # The tear line: a thin bead of water where the lower lid meets the eye.
    tear = L.eye_mats(k)[4]
    R, e = mk['R'], np.array(mk['eye'])
    A = np.arange(0, 360, 3.0)
    for sd, nm in ((1, 'rimL'), (-1, 'rimR')):
        P = h[nm]; c = e * [sd, 1, 1]
        s = (A >= 192) & (A <= 348)
        q = P[s] - c
        q = q / np.linalg.norm(q, axis=1, keepdims=True)
        q[:, 2] += 0.012
        p = c + q / np.linalg.norm(q, axis=1, keepdims=True) * R * 1.004
        u = np.linspace(0, 1, len(p))
        tv, tq = tube(p, 0.0075 * R * np.sin(np.pi * u) ** 0.4 + 1e-6)
        L.mesh('tear' + nm, tv, tq, tear)
