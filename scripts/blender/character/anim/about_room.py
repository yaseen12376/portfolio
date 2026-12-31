"""About's room: the Hero's hall seen from where About's camera stands, in pictures that lie behind each other on the page.

  blender -b --factory-startup --python about_room.py -- <out dir> [--res 2592x1080] [--samples 96] [--only back,lit,mid]

  back   the glowing wall, the far ring of fins and the floor, with a pool of light where he stands
  lit    the same once the system stands: a light over the sheets as well (the page fades it in)
  mid    the near ring of fins alone, on nothing: it goes further than the wall when the page scrolls

The words' plane is where acts/about_set.py has it; the picture's middle is the page's own (the floor line lies 7 / 9 down the stage)."""
import math
import os
import sys
import time

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hero_set as H
from acts import about_set as G
from render_act import A, L, arg

STAGE, LINE = 9.0, 7.0      # em: how high the page's stage is, and how far down its floor line lies
SHEETS = 9.86               # em from the headline's left edge: the middle of the sheets


kind = lambda o: o.name.split('.')[0]


def arrange(room):
    """The Hero's hall as About has it: no plinth, no glass, its beams over him and over the sheets. Says what is left of it."""
    # its own floor: no plinth here, he stands on the hall's floor, which is raised to his feet
    for o in room.set + room.front:
        o.hide_render = kind(o) in ('plinth', 'lip', 'etch', 'pane', 'foot') or o in room.front
    for o in room.set:
        if kind(o) in ('pave', 'fin', 'wall', 'line'):
            o.location.z += 0.10
    keep = {'pave', 'fin', 'wall', 'line', 'shaft'}; [setattr(o, 'hide_render', True) for o in room.set if kind(o) not in keep]
    # where the lights fall: on him, and later on the sheets
    beams = dict(left=((SHEETS - G.MID) * G.EM, 0.35), him=(0.10, 0.0)); x0 = {'left': H.spot(217, 2.75), 'right': H.spot(146, 2.35), 'him': Vector((0, 0, 0))}
    for name, (x, y) in beams.items():
        move = Vector((x, y, 0)) - x0[name]; ld = room.beams[name][0]
        for o in list(bpy.data.objects):
            if o.data == ld or (kind(o) == 'shaft' and (o.location - next(q for q in bpy.data.objects if q.data == ld).location).length < 1e-4):
                o['go'] = [*move]
    for o in bpy.data.objects:
        if 'go' in o:
            o.location += Vector(o['go'])
    return keep


def main():
    out = os.path.abspath(A[0]); os.makedirs(out, exist_ok=True); sc = bpy.context.scene; [bpy.data.objects.remove(o) for o in list(bpy.data.objects)]; W, Hh = (int(x) for x in arg('--res', '2592x1080').split('x')); L.cycles(dict(samples=int(arg('--samples', 96)), res=f'{W}x{Hh}')); r = sc.render; r.image_settings.file_format = 'PNG'
    room = H.Room(0.0); far = lambda o: math.hypot(o.location.x, o.location.y) > 4.4
    cd = bpy.data.cameras.new('eye'); cam = L.link(bpy.data.objects.new('eye', cd)); sc.camera = cam; cam.location = (0, -G.AWAY, G.EYE); cam.rotation_euler = (math.pi / 2, 0, 0); cd.sensor_fit = 'VERTICAL'; cd.sensor_height = 24; cd.lens = 24 / (STAGE * G.EM / G.AWAY)
    cd.shift_y = -(0.5 - (LINE - G.EYE / G.EM) / STAGE)      # the page has the level line above the middle
    cd.dof.use_dof = True; cd.dof.focus_distance = G.AWAY; cd.dof.aperture_fstop = float(arg('--stop', 1.6))
    keep = arrange(room)
    only = arg('--only', 'back,lit,mid').split(',')
    for p in only:
        t = time.time(); room.light(left=0.85 if p == 'lit' else 0.0, him=0.30); r.film_transparent = p == 'mid'; r.image_settings.color_mode = 'RGBA' if p == 'mid' else 'RGB'
        for o in room.set:
            k = kind(o); near = k in ('fin', 'line') and not far(o)
            if k in keep:
                o.hide_render = False; o.visible_camera = near if p == 'mid' else not near      # (unseen, the near fins still lie in the floor's reflection)
                if p == 'mid' and k == 'shaft':
                    o.hide_render = True
        r.filepath = os.path.join(out, p + '.png'); bpy.ops.render.render(write_still=True); print(f'ROOM {p} {time.time() - t:.1f}s', flush=True)


if __name__ == '__main__':
    os.environ.setdefault('HALL', 'walnut')      # (hall.py)
    main()
