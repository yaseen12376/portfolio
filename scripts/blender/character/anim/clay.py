"""Quick grey-light pictures of the plain meshes in a file from stage.save():
  blender -b --factory-startup --python clay.py -- <file.npz> <out dir> [--res 540x810] [--every 1]
cams: [{name, loc, at, lens}] or {name, loc: per frame, ...}; writes <out>/<cam>_0001.png ..."""
import json
import os
import sys
import time

import bpy
import numpy as np
from mathutils import Vector

a = sys.argv[sys.argv.index('--') + 1:]
arg = lambda k, d: a[a.index(k) + 1] if k in a else d
z = np.load(a[0]); out = os.path.abspath(a[1]); os.makedirs(out, exist_ok=True); w, h = (int(x) for x in arg('--res', '540x810').split('x')); every = int(arg('--every', 1))
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; F = np.float32; obs = {}
for k in z.files:
    if not k.endswith('|v'):
        continue
    n = k[:-2]; V, q, c = z[k], z[n + '|q'], z[n + '|c']; me = bpy.data.meshes.new(n); tri = q[:, 2] == q[:, 3]
    li = np.concatenate([q[~tri].ravel(), q[tri][:, :3].ravel()]); lt = np.concatenate([np.full((~tri).sum(), 4), np.full(tri.sum(), 3)])
    me.vertices.add(V.shape[1]); me.vertices.foreach_set('co', V[0].ravel()); me.loops.add(len(li)); me.loops.foreach_set('vertex_index', li.astype(np.int32)); me.polygons.add(len(lt)); me.polygons.foreach_set('loop_start', (np.cumsum(lt) - lt).astype(np.int32)); me.update(calc_edges=True)
    me.polygons.foreach_set('use_smooth', np.ones(len(lt), bool)); at = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT'); at.data.foreach_set('color', np.c_[c, np.ones(len(c))].astype(F).ravel())
    ob = bpy.data.objects.new(n, me); sc.collection.objects.link(ob); obs[n] = (ob, V)
    if int(z[n + '|s']):
        m = ob.modifiers.new('s', 'SUBSURF'); m.levels = m.render_levels = int(z[n + '|s'])
fl = float(z['floor']); g = 0.25; me = bpy.data.meshes.new('floor'); N = 24
me.from_pydata([((i - N / 2) * g, (j - N / 2) * g, fl) for j in range(N + 1) for i in range(N + 1)], [], [(j * (N + 1) + i, j * (N + 1) + i + 1, (j + 1) * (N + 1) + i + 1, (j + 1) * (N + 1) + i) for j in range(N) for i in range(N)])
at = me.color_attributes.new('Col', 'FLOAT_COLOR', 'CORNER'); cc = []
for j in range(N):
    for i in range(N):
        cc += [(*((0.36, 0.35, 0.40) if (i + j) % 2 else (0.33, 0.32, 0.37)), 1)] * 4
at.data.foreach_set('color', np.array(cc, F).ravel()); sc.collection.objects.link(bpy.data.objects.new('floor', me))
sc.render.engine = 'BLENDER_WORKBENCH'; sh = sc.display.shading; sh.light = 'STUDIO'; sh.color_type = 'VERTEX'; sh.show_cavity = True; sh.cavity_type = 'BOTH'; sh.show_shadows = True; sh.shadow_intensity = 0.35; sc.display.render_aa = '8'; sh.show_backface_culling = False
sc.display.light_direction = (0.35, 0.45, 0.82); wd = bpy.data.worlds.new('w'); sc.world = wd; wd.color = (0.30, 0.29, 0.34); sh.background_type = 'WORLD'
sc.render.resolution_x, sc.render.resolution_y = w, h; sc.view_settings.view_transform = 'Standard'; sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.compression = 10
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.sensor_fit = 'VERTICAL'; cam.data.sensor_height = 24; cam.data.clip_start = 0.01
n = max(len(V) for _, V in obs.values()); t0 = time.time()
for f in range(0, n, every):
    for ob, V in obs.values():
        ob.data.vertices.foreach_set('co', V[min(f, len(V) - 1)].ravel()); ob.data.update()
    for c in json.loads(str(z['cams'])):
        p = lambda k: Vector(c[k][min(f, len(c[k]) - 1)] if isinstance(c[k][0], list) else c[k])
        cam.data.lens = c.get('lens', 85); cam.location = p('loc'); cam.rotation_euler = (p('at') - p('loc')).to_track_quat('-Z', 'Y').to_euler(); sc.render.filepath = os.path.join(out, f"{c['name']}_{f + 1:04d}.png"); bpy.ops.render.render(write_still=True)
print('CLAY', n, 'frames', '%.1fs' % (time.time() - t0))
