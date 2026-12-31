"""The case study's room: the same hall, seen from where the jar's camera stands, so he and the jar stand on its floor and not before a picture of it.

  blender -b --factory-startup --python case_room.py -- <out dir> [--p 505] [--samples 96] [--only back,mid] [--tune key=value,...]

  back   the glowing wall, the far fins and the floor, with a pool of light under him and one under the jar
  mid    the near fins alone, on nothing: they go further than the wall when the page scrolls

The picture's place: BOX, in boxes of the jar (the page's --cr-p) from the middle of the jar's own box; --p: pixels to one."""
import math
import os
import sys
import time

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import about_room as AR
import hero_set as H
from acts import case_set as G
from render_act import A, L, arg

BOX = (-3.1, -1.30, 1.9, 1.10)      # left, top, right, bottom
HIM = -0.56                         # where he stands (acts/case.py)
TUNE = dict(him=0.42, jar=0.30, wall=1.0, raise_=0.10, turn=0.0)


def hall(floor, turn=0.0):
    """The hall with its beams over him and over the jar. Its floor comes up to his feet; the sheets' beam goes to the jar."""
    room = H.Room(floor, turn); keep = AR.arrange(room)
    pave = next(o for o in room.set if AR.kind(o) == 'pave'); hole = L.mesh('pave.mid', [(-.02, -.02, -.1001), (.02, -.02, -.1001), (.02, .02, -.1001), (-.02, .02, -.1001)], [[0, 1, 2, 3]], pave.data.materials[0]); hole.parent = pave.parent; hole.location = pave.location; room.set.append(hole)      # (its floor is a ring: here its middle is seen)
    for name, x in (('left', 0.0), ('him', HIM)):
        ld = room.beams[name][0]; lamp = next(o for o in bpy.data.objects if o.data == ld); go = Vector((x - (AR.SHEETS - AR.G.MID) * AR.G.EM if name == 'left' else x - 0.10, -0.35 if name == 'left' else 0.0, 0)); at = lamp.location.copy()
        for o in bpy.data.objects:
            if o == lamp or (AR.kind(o) == 'shaft' and (o.location - at).length < 1e-3):
                o.location += go
    return room, keep


def main():
    out = os.path.abspath(A[0]); os.makedirs(out, exist_ok=True); sc = bpy.context.scene; [bpy.data.objects.remove(o) for o in list(bpy.data.objects)]; p = float(arg('--p', 505)); W, Hh = (round((BOX[2 + i] - BOX[i]) * p) for i in (0, 1)); L.cycles(dict(samples=int(arg('--samples', 96)), res=f'{W}x{Hh}')); r = sc.render; r.image_settings.file_format = 'PNG'
    t = dict(TUNE); t.update({k: float(v) for k, v in (x.split('=') for x in arg('--tune', '').split(',') if x)})
    room, keep = hall(0.0, t['turn'])
    # The page's camera looks down at the jar, and columns lean in what it sees. This one stands where that one does, but looks straight ahead through a shifted lens, as for a
    # picture of a building: the columns stand upright, and the floor under him and the jar is seen as that one sees it.
    c, at = (x[0] for x in G.camera(1, 0.0)); a = math.radians(G.PITCH); cd = bpy.data.cameras.new('eye'); cam = L.link(bpy.data.objects.new('eye', cd)); sc.camera = cam; cam.location = c; cam.rotation_euler = (math.pi / 2, 0, 0); f = G.SIZE * G.DIST * p / G.P
    cd.sensor_fit = 'VERTICAL'; cd.sensor_height = 24; cd.lens = 24 * f * math.cos(a) / Hh; cd.shift_x = (BOX[0] + BOX[2]) / 2 * p / Hh; cd.shift_y = -((BOX[1] + BOX[3]) / 2 * p + f * math.sin(a)) / Hh; cd.dof.use_dof = True; cd.dof.focus_distance = G.DIST * math.cos(a); cd.dof.aperture_fstop = 0.55
    far = lambda o: math.hypot(o.location.x, o.location.y) > 4.4
    for q in arg('--only', 'back,mid').split(','):
        t0 = time.time(); room.light(left=t['jar'], him=t['him']); r.film_transparent = q == 'mid'; r.image_settings.color_mode = 'RGBA' if q == 'mid' else 'RGB'
        for o in room.set:
            k = AR.kind(o); near = k in ('fin', 'line') and not far(o)
            if k in keep:
                o.hide_render = q == 'mid' and k == 'shaft'; o.visible_camera = near if q == 'mid' else not near
        r.filepath = os.path.join(out, q + '.png'); bpy.ops.render.render(write_still=True); print(f'ROOM {q} {W}x{Hh} {time.time() - t0:.1f}s', flush=True)


if __name__ == '__main__':
    os.environ.setdefault('HALL', 'walnut')      # (hall.py)
    main()
