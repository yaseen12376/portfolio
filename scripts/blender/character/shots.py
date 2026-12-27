"""Clay contact sheet of .npz meshes, for working on shapes without materials.
  blender -b --factory-startup --python shots.py -- <out.png> <cell px> <view,view> [--zoom cx,cz,half] [--sub n] <npz[+npz..]> ...
Each argument is one column (parts joined with +), each view one row. --zoom is relative to the column's bounding box:
centre in x (0-1), centre in z (0-1), half height in fractions of the box height."""
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Vector

a = sys.argv[sys.argv.index('--') + 1:]
zoom, sub = None, 1
if '--zoom' in a:
    i = a.index('--zoom'); zoom = tuple(float(x) for x in a[i + 1].split(',')); del a[i:i + 2]
if '--sub' in a:
    i = a.index('--sub'); sub = int(a[i + 1]); del a[i:i + 2]
out, size, views, *cols = a
size = int(size)
V = {'front': (0, 0), 'q': (-35, 4), 'ql': (35, 4), 'side': (-90, 0), 'back': (180, 0), 'low': (0, -20), 'top': (0, 35), 'q60': (-60, 0)}
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'BLENDER_WORKBENCH'
sh = sc.display.shading
sh.light, sh.color_type, sh.single_color = 'STUDIO', 'OBJECT', (0.62, 0.60, 0.58)
sh.show_cavity, sh.cavity_type = True, 'BOTH'
sc.display.render_aa = '8'
sc.world = bpy.data.worlds.new('w'); sc.world.color = (0.10, 0.10, 0.12)
sc.view_settings.view_transform = 'Standard'
views = views.split(',')


def load(path):
    d = np.load(path)
    me = bpy.data.meshes.new('m')
    v, li, ls, lt = d['v'], d['li'], d['ls'], d['lt']
    me.vertices.add(len(v)); me.vertices.foreach_set('co', v.astype(np.float32).ravel())
    me.loops.add(len(li)); me.loops.foreach_set('vertex_index', li.astype(np.int32))
    me.polygons.add(len(ls)); me.polygons.foreach_set('loop_start', ls.astype(np.int32))
    me.update(calc_edges=True)
    me.polygons.foreach_set('use_smooth', np.ones(len(ls), bool))
    ob = bpy.data.objects.new(os.path.basename(path), me)
    ob.color = (0.85, 0.85, 0.85, 1) if ('eye' in path or 'sclera' in path) else ((0.12, 0.08, 0.06, 1) if 'iris' in path else (0.62, 0.55, 0.50, 1))
    if sub and len(v) < 40000:
        ob.modifiers.new('s', 'SUBSURF').render_levels = sub
    return ob, v


CELLS = {}
for r, vw in enumerate(views):
    az, el = (math.radians(x) for x in V[vw])
    for c, col in enumerate(cols):
        piv = bpy.data.objects.new('p', None); sc.collection.objects.link(piv)
        obs = [load(p) for p in col.split('+')]
        main = max((v for _, v in obs), key=len)
        lo, hi = main.min(0), main.max(0)
        ctr, H = (lo + hi) / 2, float(hi[2] - lo[2])
        half = 0.54
        if zoom:
            ctr = np.array([lo[0] + zoom[0] * (hi[0] - lo[0]), ctr[1], lo[2] + zoom[1] * H]); half = zoom[2]
        k = 0.5 / (half * H)
        # Turn the model, not the camera, so every cell shares one light.
        from mathutils import Matrix
        M = Matrix.Translation((c, 0, -r)) @ Matrix.Scale(k, 4) @ Matrix.Rotation(-el, 4, 'X') @ Matrix.Rotation(-az, 4, 'Z') @ Matrix.Translation(-Vector([float(x) for x in ctr]))
        CELLS[r, c] = [ob for ob, _ in obs]
        for ob, _ in obs:
            sc.collection.objects.link(ob); ob.matrix_world = M
cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.type = 'ORTHO'
nc, nr = len(cols), len(views)
sc.render.resolution_x = sc.render.resolution_y = size
cam.data.ortho_scale = 1.0
cam.rotation_euler = (math.pi / 2, 0, 0)
cam.data.clip_end = 100
# One picture per cell (a zoomed column would spill into its neighbours), tiled by tile.py.
cells = os.path.abspath(out) + '.cells'
os.makedirs(cells, exist_ok=True)
for f in os.listdir(cells):
    os.remove(os.path.join(cells, f))
for (r, c), group in CELLS.items():
    for k2, g in CELLS.items():
        for ob in g:
            ob.hide_render = k2 != (r, c)
    cam.location = (c, -20, -r)
    sc.render.filepath = os.path.join(cells, f'{r:02d}_{c:02d}.png')
    bpy.ops.render.render(write_still=True)
