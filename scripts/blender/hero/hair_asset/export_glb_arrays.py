"""Import a downloaded .glb (or .blend) and write its meshes as plain arrays
(.npz, no pickles) for processing outside Blender: world-space vertices,
triangles, each triangle corner's UV, and which object each triangle came
from. Modifiers are applied (evaluated mesh).

A .blend is never opened as the main file: its objects are appended with
bpy.data.libraries.load, which runs none of its scripts, and Blender is
started with --disable-autoexec so drivers can't run Python either.

blender --background --factory-startup --disable-autoexec --python export_glb_arrays.py -- <file.glb|file.blend> <out.npz>
"""
import sys

import bpy
import numpy as np

src, dst = sys.argv[sys.argv.index('--') + 1:][:2]
bpy.ops.wm.read_factory_settings(use_empty=True)
if src.lower().endswith('.blend'):
    with bpy.data.libraries.load(src, link=False) as (data_from, data_to):
        data_to.objects = list(data_from.objects)
    for ob in data_to.objects:
        if ob is not None:
            bpy.context.scene.collection.objects.link(ob)
            # Solidify only gives game cards thickness to render with; it
            # would double every card into a closed shell.
            for md in ob.modifiers:
                if md.type == 'SOLIDIFY':
                    md.show_viewport = md.show_render = False
                print('MOD', ob.name, md.type, getattr(md, 'node_group', None))
else:
    bpy.ops.import_scene.gltf(filepath=src)
dg = bpy.context.evaluated_depsgraph_get()

Vs, Ts, UVs, Os, names = [], [], [], [], []
off = 0
for ob in bpy.data.objects:
    if ob.type != 'MESH':
        continue
    me = ob.evaluated_get(dg).to_mesh()
    me.calc_loop_triangles()
    nv, nt = len(me.vertices), len(me.loop_triangles)
    co = np.empty(nv * 3, np.float32)
    me.vertices.foreach_get('co', co)
    M = np.array(ob.matrix_world, np.float64)
    w = co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
    tv = np.empty(nt * 3, np.int64)
    me.loop_triangles.foreach_get('vertices', tv)
    tl = np.empty(nt * 3, np.int64)
    me.loop_triangles.foreach_get('loops', tl)
    uv = np.zeros((len(me.loops), 2), np.float32)
    if me.uv_layers:
        me.uv_layers[0].data.foreach_get('uv', uv.ravel())
    Vs.append(w.astype(np.float32))
    Ts.append(tv.reshape(-1, 3) + off)
    UVs.append(uv[tl].reshape(-1, 3, 2))
    Os.append(np.full(nt, len(names), np.int32))
    names.append(ob.name)
    off += nv
np.savez_compressed(dst, V=np.concatenate(Vs), T=np.concatenate(Ts), TUV=np.concatenate(UVs),
                    O=np.concatenate(Os), names=np.array(names))
print('EXPORTED', len(names), 'meshes', off, 'verts', sum(len(t) for t in Ts), 'tris')
