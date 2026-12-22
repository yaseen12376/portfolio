"""Import a downloaded .glb (data only, nothing in it runs) and report what
is inside: every object with its vertex count, world bounds, materials and
UV layers, and every image. Then render an overview from the front and the
side with Workbench so the haircuts can be told apart.

blender --background --factory-startup --python inspect_glb.py -- <file.glb> <outdir>
"""
import json
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Vector

src, out = sys.argv[sys.argv.index('--') + 1:][:2]
os.makedirs(out, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
dg = bpy.context.evaluated_depsgraph_get()

objs, lo_all, hi_all = [], np.full(3, 1e9), np.full(3, -1e9)
for ob in bpy.data.objects:
    d = {'name': ob.name, 'type': ob.type, 'parent': ob.parent.name if ob.parent else None}
    if ob.type == 'MESH':
        me = ob.data
        co = np.empty(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get('co', co)
        M = np.array(ob.matrix_world)
        w = co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
        lo, hi = w.min(0), w.max(0)
        lo_all, hi_all = np.minimum(lo_all, lo), np.maximum(hi_all, hi)
        d.update(verts=len(me.vertices), faces=len(me.polygons), lo=lo.round(3).tolist(), hi=hi.round(3).tolist(),
                 mats=[m.name if m else None for m in me.materials], uvs=[u.name for u in me.uv_layers])
    objs.append(d)
imgs = [{'name': i.name, 'size': list(i.size), 'file': i.filepath} for i in bpy.data.images]
mats = {}
for m in bpy.data.materials:
    if m.node_tree:
        mats[m.name] = {'blend': getattr(m, 'blend_method', None),
                        'nodes': sorted({n.bl_idname for n in m.node_tree.nodes}),
                        'images': sorted({n.image.name for n in m.node_tree.nodes if getattr(n, 'image', None)})}
info = {'objects': objs, 'images': imgs, 'materials': mats, 'lo': lo_all.tolist(), 'hi': hi_all.tolist()}
json.dump(info, open(os.path.join(out, 'info.json'), 'w'), indent=1)
print('OBJECTS', len(objs), 'MESHES', sum(o['type'] == 'MESH' for o in objs), 'BOUNDS', lo_all.round(2), hi_all.round(2))

# Overview renders (Workbench, object colours random so each mesh stands apart).
sc = bpy.context.scene
sc.render.engine = 'BLENDER_WORKBENCH'
sc.display.shading.color_type = 'RANDOM'
sc.display.shading.light = 'STUDIO'
sc.render.resolution_x, sc.render.resolution_y = 2400, 1000
c = (lo_all + hi_all) / 2
ext = hi_all - lo_all
cam_d = bpy.data.cameras.new('cam')
cam_d.type = 'ORTHO'
cam = bpy.data.objects.new('cam', cam_d)
sc.collection.objects.link(cam)
sc.camera = cam
for name, az in (('front', 0), ('side', 90), ('top', None)):
    if az is None:
        cam.location = Vector(c) + Vector((0, 0, ext.max() * 2))
        cam.rotation_euler = (0, 0, 0)
        cam_d.ortho_scale = max(ext[0], ext[1] * 2.4) * 1.05
    else:
        a = math.radians(az)
        dvec = Vector((math.sin(a), -math.cos(a), 0))
        cam.location = Vector(c) + dvec * ext.max() * 2
        cam.rotation_euler = (Vector(c) - cam.location).to_track_quat('-Z', 'Y').to_euler()
        w = ext[0] if az == 0 else ext[1]
        cam_d.ortho_scale = max(w, ext[2] * 2.4) * 1.05
    cam_d.clip_end = ext.max() * 10
    sc.render.filepath = os.path.join(out, f'overview_{name}.png')
    bpy.ops.render.render(write_still=True)
print('DONE')
