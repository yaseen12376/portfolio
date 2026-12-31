"""The Work store's hall: the same one, seen from where he and his model are seen (acts/work_set.py), and what the two of them do to its floor.

  blender -b --factory-startup --python work_room.py -- <store_counts_wear> <out dir> [--p 100] [--samples 96] [--only back,with,mid]

  back.png    the glowing wall and the floor, with what the columns do to it
  with.png    the same, with him and the store standing there unseen: their shadow, their reflection, their lamps' light
  mid.png     the columns alone, on nothing: they go further than the wall with the pointer
  WORK=constructsafe | finmind before it: the hall with that model (acts/work_set.py), its `with` alone into a folder of its own, back.png copied there
  python work_room.py <out dir>      (after that, without Blender) floor.png: the one over the other, as a picture with see-through parts

The pictures' place: AREA of a 1440 x 900 page, wide enough for any window; --p: pixels to a hundred of its own (one --wl)."""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
AREA = (-560, -130, 2000, 1070)      # left, top, right, bottom
LAID = (150, 430, 1750, 1000)        # what of it floor.png is (src/styles/work-layers.css has it there)


def lay(out):
    """What the two do to the floor: `with` = back (1 - a) + a colour. More of a than it needs, but smooth: a file keeps it as it is, bit by bit, and the marble's veins
    and the brass cost far less in the colour."""
    import cv2
    import numpy as np
    lin = lambda v: np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4); A, B = (cv2.GaussianBlur(cv2.imread(os.path.join(out, n + '.png')).astype(np.float32) / 255, (0, 0), 1.2) for n in ('back', 'with'))      # (the page lays pictures over each other in their code values, not in light)
    a = np.clip(1 - (B / np.maximum(A, 1 / 255)).min(2), 0, 1); add = np.maximum(B - A * (1 - a[..., None]), 0); a = np.maximum(a, add.max(2)); a = np.where(a < 0.012, 0, a); a = np.maximum(a, cv2.GaussianBlur(cv2.dilate(a, np.ones((13, 13))), (0, 0), 7)); add = np.maximum(B - A * (1 - a[..., None]), 0); im = np.dstack([add / np.maximum(a, 1e-3)[..., None], a]); p = A.shape[1] / (AREA[2] - AREA[0]); x0, y0, x1, y1 = (round((v - AREA[i % 2]) * p) for i, v in enumerate(LAID)); im = im[y0:y1, x0:x1]; ease = lambda n, k: (lambda t: t * t * (3 - 2 * t))(np.clip(np.minimum(np.arange(n) + 1, n - np.arange(n)) / k, 0, 1)); im[..., 3] *= ease(im.shape[0], 60 * p)[:, None] * ease(im.shape[1], 200 * p)[None]; cv2.imwrite(os.path.join(out, 'floor.png'), (np.clip(im, 0, 1) * 255 + 0.5).astype(np.uint8)); print('FLOOR', im.shape, 'covers %.0f %%' % (100 * (a > 0).mean()))


def main():
    import bpy
    from mathutils import Matrix, Vector
    import about_him as AH
    import about_room as AR
    import case_room as CR
    import render_act as RA
    from acts import work_set as G
    from render_act import A, L, arg
    act = RA.Act(os.path.abspath(A[0])); out = os.path.abspath(A[1]); os.makedirs(out, exist_ok=True); fl = float(act.sc['floor']); sc = bpy.context.scene; r = sc.render; p = float(arg('--p', 100)) / 100; W, H = (round((AREA[2 + i] - AREA[i]) * p) for i in (0, 1)); L.cycles(dict(samples=int(arg('--samples', 96)), res=f'{W}x{H}')); r.image_settings.file_format = 'PNG'; r.image_settings.color_mode = 'RGB'; r.film_transparent = False
    bpy.data.objects['sweep'].hide_render = True; mine = [o for o in bpy.data.objects if o.type in ('MESH', 'CURVES') and o.name != 'sweep']; AH.lids(); room, keep = CR.hall(fl)
    far = [o for o in room.set if AR.kind(o) in ('fin', 'line') and math.hypot(o.location.x, o.location.y) > 4.4]; rest = [o for o in room.set if AR.kind(o) in ('pave', 'wall')]      # (the columns next to him would stand before the store)
    gone = [o for o in room.set if AR.kind(o) in ('fin', 'line') and o not in far]      # nor in the floor: it is polished, and would show columns nobody sees (nor may their lamps shine on)
    for o in gone + [o for o in bpy.data.objects if o.type == 'LIGHT' and AR.kind(o) == 'wash' and math.hypot(o.location.x, o.location.y) < 4.0]:
        o.hide_render = True
    for o in room.set:
        o.visible_camera = o in rest
        if AR.kind(o) == 'shaft':
            o.hide_render = True
    for o in room.front:
        o.hide_render = True
    room.light(left=0.0, him=0.55); act.at(1); on = bpy.data.collections.new('on him'); [on.objects.link(o) for o in mine]
    for o, _ in act.lamps:
        if o.type == 'LIGHT':
            o.light_linking.receiver_collection = on
    # the store, as it was baked
    with bpy.data.libraries.load(os.path.join(G.ROOT, 'build', '3d', G.SITE, 'set.blend')) as (a, b):
        b.objects = [n for n in a.objects]
    col = bpy.data.collections.new('store'); sc.collection.children.link(col); M = Matrix.Translation(Vector(G.HAND) + Vector((0, 0, fl))) @ Matrix.Rotation(G.YAW, 4, 'Z') @ Matrix.Scale(G.K, 4) @ Matrix.Translation(-Vector((G.MID[0], -G.MID[2], G.MID[1]))) @ Matrix.Diagonal((-1 if G.MIRROR else 1, 1, 1, 1)); lamps = []
    for o in b.objects:
        if o is not None:
            col.objects.link(o)
    bpy.context.view_layer.update()
    for o in b.objects:
        if o is None or o.parent is not None:
            continue
        o.matrix_world = M @ o.matrix_world
        if o.type == 'LIGHT':
            o.data.energy *= G.K ** 2; o.data.shadow_soft_size *= G.K; o.visible_camera = o.visible_glossy = False; lamps.append(o)
            if o.data.type == 'AREA':
                o.data.size *= G.K
            if o.name.startswith(('base', 'front', 'over')):      # (these light the store alone)
                o.light_linking.receiver_collection = col
        elif o.type == 'MESH':
            mine.append(o)
    cam = act.cam; cam.location = (0, -G.FAR, fl + G.HIGH); cam.rotation_euler = (math.pi / 2, 0, 0); cd = cam.data; cd.sensor_fit = 'VERTICAL'; cd.sensor_height = 24; h = AREA[3] - AREA[1]; cd.lens = 24 * G.F / h; cd.shift_x = ((AREA[0] + AREA[2]) / 2 - G.AT[0]) / h; cd.shift_y = -((AREA[1] + AREA[3]) / 2 - G.SKY) / h; cd.dof.use_dof = True; cd.dof.focus_distance = G.FAR; cd.dof.aperture_fstop = 9; sc.camera = cam
    for o in mine:
        o.visible_camera = False
    for q in arg('--only', 'back,with,mid').split(','):
        r.film_transparent = q == 'mid'; r.image_settings.color_mode = 'RGBA' if q == 'mid' else 'RGB'
        for o in mine + lamps:
            o.hide_render = q != 'with'
        for o in far:
            o.visible_camera = q == 'mid'
        for o in rest:
            o.visible_camera = q != 'mid'
        r.filepath = os.path.join(out, q + '.png'); bpy.ops.render.render(write_still=True); print('ROOM', q, W, H, flush=True)


if __name__ == '__main__':
    os.environ.setdefault('HALL', 'walnut')      # (hall.py)
    if 'bpy' in sys.modules or '--' in sys.argv:
        main()
    else:
        lay(sys.argv[1])
