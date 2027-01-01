"""
The two things Blender does best, for build.py: fewer triangles, and laying
the surfaces out flat.

  blender -b --factory-startup --python blender_steps.py -- lighten in.npz out.npz
  blender -b --factory-startup --python blender_steps.py -- unfold  in.npz out.npz
"""
import sys

import bmesh
import bpy
import numpy as np


INVERT = True


def new_mesh(name, v, q):
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(v))
    me.vertices.foreach_set('co', np.asarray(v, np.float32).ravel())
    me.loops.add(q.size)
    me.loops.foreach_set('vertex_index', q.astype(np.int32).ravel())
    me.polygons.add(len(q))
    me.polygons.foreach_set('loop_start', np.arange(0, q.size, 3, dtype=np.int32))
    me.update(calc_edges=True)
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    return o


def arrays(me):
    v = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get('co', v)
    q = np.empty(len(me.loops), np.int32)
    me.loops.foreach_get('vertex_index', q)
    return v.reshape(-1, 3), q.reshape(-1, 3)


def activate(o):
    for x in bpy.context.selected_objects:
        x.select_set(False)
    o.select_set(True)
    bpy.context.view_layer.objects.active = o


def lighten(src, dst):
    Z, out = np.load(src), {}
    for k in [k[:-2] for k in Z.files if k.endswith('/v')]:
        v, q, want = Z[k + '/v'], Z[k + '/q'], int(Z[k + '/tris'])
        o = new_mesh('m', v, q)
        m = o.modifiers.new('d', 'DECIMATE')
        m.ratio = min(1.0, want / len(q))
        m.use_collapse_triangulate = True
        if k + '/fine' in Z.files:          # keep more of them where it matters
            g = o.vertex_groups.new(name='fine')
            w = Z[k + '/fine']
            for x in np.unique(np.round(w, 1)):
                g.add(np.nonzero(np.round(w, 1) == x)[0].tolist(), float(x), 'REPLACE')
            m.vertex_group, m.vertex_group_factor, m.invert_vertex_group = 'fine', float(Z[k + '/pull']) if k + '/pull' in Z.files else 1.0, INVERT
        me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        # Slivers would spoil both the shading and the unfolding.
        b = bmesh.new()
        b.from_mesh(me)
        size = np.sqrt(sum(f.calc_area() for f in b.faces) / max(len(b.faces), 1))
        bmesh.ops.remove_doubles(b, verts=b.verts, dist=size * .06)
        bmesh.ops.dissolve_degenerate(b, edges=b.edges, dist=size * .05)
        bmesh.ops.triangulate(b, faces=[f for f in b.faces if len(f.verts) > 3])
        bmesh.ops.beautify_fill(b, faces=b.faces, edges=[e for e in b.edges if len(e.link_faces) == 2 and e.calc_face_angle(1) < .35])
        bmesh.ops.delete(b, geom=[f for f in b.faces if f.calc_area() < (size * .04) ** 2], context='FACES')
        b.to_mesh(me)
        b.free()
        out[k + '/v'], out[k + '/q'] = arrays(me)
        bpy.data.objects.remove(o)
        bpy.data.meshes.remove(me)
    np.savez(dst, **out)


def unfold(src, dst):
    """Cut along the panels' edges, flatten each, turn it so its cloth runs up, pack."""
    Z = np.load(src)
    v, q, cut, grain, grow = Z['v'], Z['q'], Z['panel'], Z['grain'], Z['grow']
    o = new_mesh('all', v, q)
    me = o.data
    me.uv_layers.new(name='UVMap')
    e = np.empty(len(me.edges) * 2, np.int32)
    me.edges.foreach_get('vertices', e)
    e = np.sort(e.reshape(-1, 2), 1)
    n = len(v)
    key = e[:, 0].astype(np.int64) * n + e[:, 1]
    at = {int(k): i for i, k in enumerate(key)}
    first, seam = np.full(len(e), -1), np.zeros(len(e), bool)
    for a, b in ((0, 1), (1, 2), (2, 0)):
        s = np.sort(q[:, [a, b]], 1)
        for f, k in enumerate(s[:, 0].astype(np.int64) * n + s[:, 1]):
            i = at[int(k)]
            if first[i] < 0:
                first[i] = f
            elif cut[first[i]] != cut[f]:
                seam[i] = True
    me.edges.foreach_set('use_seam', seam)
    me.update()
    # Islands: faces joined across edges that are no seam.
    root = np.arange(len(q))

    def find(i):
        while root[i] != i:
            root[i] = root[root[i]]
            i = root[i]
        return i
    where = {}
    for a, b in ((0, 1), (1, 2), (2, 0)):
        s = np.sort(q[:, [a, b]], 1)
        for f, k in enumerate(s[:, 0].astype(np.int64) * n + s[:, 1]):
            k = int(k)
            if k in where:
                if not seam[at[k]]:
                    root[find(f)] = find(where[k])
            else:
                where[k] = f
    isle = np.unique([find(i) for i in range(len(q))], return_inverse=True)[1]
    k = isle.max() + 1
    P = v[q].astype(float)
    e1, e2 = P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]
    real = np.sqrt((np.cross(e1, e2) ** 2).sum(1))
    span = np.array([np.linalg.norm(P[isle == i].reshape(-1, 3).max(0) - P[isle == i].reshape(-1, 3).min(0)) for i in range(k)])
    uv, todo = np.zeros((len(q), 3, 2)), np.arange(k)
    activate(o)
    for way, fill in (('MINIMUM_STRETCH', True), ('ANGLE_BASED', True), ('CONFORMAL', False)):
        me.polygons.foreach_set('select', np.isin(isle, todo))
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.uv.select_all(action='SELECT')
        bpy.ops.uv.unwrap(method=way, margin=0.002, fill_holes=fill, **({'iterations': 24} if way == 'MINIMUM_STRETCH' else {}))
        bpy.ops.object.mode_set(mode='OBJECT')
        got = np.empty(len(me.loops) * 2, np.float32)
        me.uv_layers.active.data.foreach_get('uv', got)
        got = got.reshape(-1, 3, 2).astype(float)
        bad = []
        for i in todo:
            f = isle == i
            w = got[f]
            a = (w[:, 1, 0] - w[:, 0, 0]) * (w[:, 2, 1] - w[:, 0, 1]) - (w[:, 1, 1] - w[:, 0, 1]) * (w[:, 2, 0] - w[:, 0, 0])
            flat = np.abs(a).sum()
            if not np.isfinite(w).all() or flat < 1e-14:
                bad.append(i)
                continue
            w = w * np.sqrt(real[f].sum() / flat)
            uv[f] = w
            # (Turned over, or stretched out of shape: try another way.)
            turned = min(real[f][a > 0].sum(), real[f][a < 0].sum()) / real[f].sum()
            if turned > .10 or np.ptp(w.reshape(-1, 2), 0).max() > 2.4 * span[i]:
                bad.append(i)
        todo = np.array(bad, int)
        print('UNFOLDED', way, 'leaves', [(int(i), int((isle == i).sum()), int(cut[np.argmax(isle == i)]) // 32) for i in todo])
        if not len(todo):
            break
    for i in todo:        # as a globe is mapped, or round the upright axis, as a label goes round a tin
        f = isle == i
        ball = Z['ball'][cut[np.argmax(f)] // 32]
        if ball.any():
            x = P[f] - ball
            x /= np.linalg.norm(x, axis=-1, keepdims=True)
            c = x.mean((0, 1)) / np.linalg.norm(x.mean((0, 1)))
            right = np.cross((0, 0, 1) if abs(c[2]) < .95 else (0, 1, 0), c)
            right /= np.linalg.norm(right)
            t = np.arccos(np.clip(x @ c, -1, 1)) / np.maximum(np.sqrt(np.maximum(1 - (x @ c) ** 2, 1e-9)), 1e-6)
            w = np.stack([t * (x @ right), t * (x @ np.cross(c, right))], -1)
            a = np.abs((w[:, 1, 0] - w[:, 0, 0]) * (w[:, 2, 1] - w[:, 0, 1]) - (w[:, 1, 1] - w[:, 0, 1]) * (w[:, 2, 0] - w[:, 0, 0]))
            uv[f] = w * np.sqrt(real[f].sum() / a.sum())
            continue
        mid = P[f].mean((0, 1))
        x = P[f] - (0, .01, 0)
        m = np.arctan2(mid[0], -(mid[1] - .01))
        a = np.arctan2(x[..., 0], -x[..., 1]) - m
        a = np.arctan2(np.sin(a), np.cos(a))
        uv[f] = np.stack([a * np.hypot(x[..., 0], x[..., 1]).mean(), x[..., 2]], -1)
    # The grain on the flat: the gradient of (position . grain) in the texture's plane.
    d1, d2 = uv[:, 1] - uv[:, 0], uv[:, 2] - uv[:, 0]
    det = d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0]
    g1, g2 = (e1 * grain).sum(1), (e2 * grain).sum(1)
    area = np.abs(det)
    gu, gv = (g1 * d2[:, 1] - g2 * d1[:, 1]) * np.sign(det), (-g1 * d2[:, 0] + g2 * d1[:, 0]) * np.sign(det)
    su, sv = np.bincount(isle, gu, k), np.bincount(isle, gv, k)
    turn = np.pi / 2 - np.arctan2(sv, su)
    c, s = np.cos(turn)[isle][:, None], np.sin(turn)[isle][:, None]
    mid = np.stack([np.bincount(isle, uv[:, :, i].mean(1) * area, k) / np.maximum(np.bincount(isle, area, k), 1e-12) for i in (0, 1)], 1)[isle][:, None]
    r = uv - mid
    uv = mid + np.stack([r[:, :, 0] * c - r[:, :, 1] * s, r[:, :, 0] * s + r[:, :, 1] * c], -1) * grow[:, None, None]
    me.uv_layers.active.data.foreach_set('uv', uv.astype(np.float32).ravel())
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.uv.select_all(action='SELECT')
    bpy.ops.uv.pack_islands(rotate=False, scale=True, margin_method='ADD', margin=0.0022, shape_method='CONCAVE')
    bpy.ops.object.mode_set(mode='OBJECT')
    uv = np.empty(len(me.loops) * 2, np.float32)
    me.uv_layers.active.data.foreach_get('uv', uv)
    uv = uv.reshape(-1, 3, 2)
    print('UNFOLDED islands', k, 'span', uv.min((0, 1)), uv.max((0, 1)))
    np.savez(dst, uv=uv, isle=isle)


a = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
{'lighten': lighten, 'unfold': unfold}[a[0]](a[1], a[2])
