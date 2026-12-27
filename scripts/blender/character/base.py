"""
Read the Blender Studio base meshes as data: append their objects from the
.blend (never opening it, scripts disabled) and write one .npz per asset with
the evaluated level's vertices, quads and UVs.

  blender --background --factory-startup --disable-autoexec --python base.py -- <blend> <out dir> [name ...]
"""
import os
import sys

import bpy
import numpy as np

src, out, *names = sys.argv[sys.argv.index('--') + 1:]
os.makedirs(out, exist_ok=True)
with bpy.data.libraries.load(src, link=False) as (s, d):
    if not names:
        print('OBJECTS', len(s.objects), sorted(s.objects))
        print('COLLECTIONS', sorted(s.collections))
    d.objects = [n for n in s.objects if not names or n in names]
for ob in d.objects:
    if ob is None or ob.type != 'MESH':
        continue
    bpy.context.scene.collection.objects.link(ob)
bpy.context.view_layer.update()
for ob in d.objects:
    if ob is None or ob.type != 'MESH':
        continue
    me = ob.data
    v = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get('co', v)
    v = v.reshape(-1, 3)
    M = np.array(ob.matrix_world, np.float32)
    v = v @ M[:3, :3].T + M[:3, 3]
    ls = np.empty(len(me.polygons), np.int32)
    lt = np.empty(len(me.polygons), np.int32)
    me.polygons.foreach_get('loop_start', ls)
    me.polygons.foreach_get('loop_total', lt)
    li = np.empty(len(me.loops), np.int32)
    me.loops.foreach_get('vertex_index', li)
    fs = np.zeros(len(me.polygons), np.int32)
    at = me.attributes.get('.sculpt_face_set')
    if at:
        at.data.foreach_get('value', fs)
    uv = np.zeros((len(me.loops), 2), np.float32)
    if me.uv_layers.active:
        me.uv_layers.active.data.foreach_get('uv', uv.ravel())
    print(f'MESH {ob.name!r} parent={ob.parent.name if ob.parent else None!r} v={len(v)} f={len(ls)} quads={int((lt == 4).sum())} '
          f'mods={[(m.type, getattr(m, "total_levels", "")) for m in ob.modifiers]} uv={len(me.uv_layers)} '
          f'sets={len(set(fs.tolist()))} vg={len(ob.vertex_groups)} lo={v.min(0).round(3).tolist()} hi={v.max(0).round(3).tolist()}')
    np.savez(os.path.join(out, ob.name.replace(' ', '_').replace('/', '_') + '.npz'), v=v, ls=ls, lt=lt, li=li, uv=uv, fs=fs)
