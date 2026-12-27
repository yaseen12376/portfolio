"""One multires asset at a given level, baked to a plain mesh .npz (the sculpted detail lives in the levels).
  blender -b --factory-startup --disable-autoexec --python export_level.py -- <blend> <object> <level> <out.npz>"""
import sys
import bpy, numpy as np
src, name, level, out = sys.argv[sys.argv.index('--') + 1:]
with bpy.data.libraries.load(src, link=False) as (s, d):
    d.objects = [name]
ob = d.objects[0]
bpy.context.scene.collection.objects.link(ob)
for m in ob.modifiers:
    if m.type == 'MULTIRES':
        m.levels = m.render_levels = int(level)
dg = bpy.context.evaluated_depsgraph_get()
me = ob.evaluated_get(dg).to_mesh()
n, f, l = len(me.vertices), len(me.polygons), len(me.loops)
v = np.empty(n * 3, np.float32); me.vertices.foreach_get('co', v)
M = np.array(ob.matrix_world, np.float32)
v = v.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
ls, lt, li = np.empty(f, np.int32), np.empty(f, np.int32), np.empty(l, np.int32)
me.polygons.foreach_get('loop_start', ls); me.polygons.foreach_get('loop_total', lt); me.loops.foreach_get('vertex_index', li)
uv = np.empty(l * 2, np.float32); me.uv_layers.active.data.foreach_get('uv', uv)
fs = np.zeros(f, np.int32)
if '.sculpt_face_set' in me.attributes:
    me.attributes['.sculpt_face_set'].data.foreach_get('value', fs)
np.savez(out, v=v, ls=ls, lt=lt, li=li, uv=uv.reshape(-1, 2), fs=fs)
print('LEVEL', level, n, f, v.min(0), v.max(0))
