"""The jars' finished pictures of him, on nothing, in the light of the hall, between two lit jars.

  blender -b --factory-startup --python shelf_him.py -- <out dir> <shelf_x_wear>[:1,30-90] ... [--samples 256] [--skip 1] [--tune key=value,...]      <out>/<x>/him/f_0001.png ...

After wear.py and scene_extra.py (the page's camera, cut to clay_shelf.py's box). The page puts a picture anywhere along the shelf, and one after another in any order: so the hall and
its lamps go along with his camera, and he is lit the same wherever he is. The jars are the page's: here only the warm light of their gilded feet falls on him, from below, from both
sides. Shadow and reflection are put under him by lay_shelf.py."""
import os
import sys
import time

import bpy
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import about_him as AH
import about_room as AR
import case_room as CR
import render_act as RA
from acts import shelf_set as G
from contact_him import thin
from render_act import A, L, arg

LIGHT = dict(key=1.0, eyes=1.0, fill=0.95, hair=1.0, rimR=1.05, rimL=0.75, him=0.55, jars=1.0, all=1.0, fly=0.0)      # against the Hero's; him: the hall's own beam over him; jars: their light; fly: how thick his single loose hairs are


def glows(floor, k, on):
    """The lit feet of the jars at both sides of him."""
    out = []
    for s in (-1, 1):
        p = G.Jar(floor, s).pt(np.array([[0.0, 0.0, 0.20]]))[0]; ld = bpy.data.lights.new('jar', 'AREA'); ld.shape = 'DISK'; ld.size = 0.42; ld.color = (1.0, 0.62, 0.30); ld.energy = 3.2 * k; o = L.link(bpy.data.objects.new('jar', ld)); o.location = p; o.rotation_euler = (np.pi, 0.62 * s, 0); o.visible_camera = False; o.light_linking.receiver_collection = on; out.append(o)
    return out


def main():
    li = dict(LIGHT); li.update({k: float(v) for k, v in (x.split('=') for x in arg('--tune', '').split(',') if x)}); out = os.path.abspath(A[0]); many = int(arg('--samples', 256))
    for what in [x for i, x in enumerate(A[1:], 1) if x[:2] != '--' and A[i - 1][:2] != '--']:
        i = what.rfind(':'); path, some = (what[:i], what[i + 1:]) if i > 2 else (what, ''); t0 = time.time(); act = RA.Act(os.path.abspath(path)); s, F = act.sc, act.info['frames']; r = bpy.context.scene.render; assert str(s['view']) == 'shelf', 'run scene_extra.py on the act first'; name = os.path.basename(os.path.abspath(path))[6:-5]
        frames = list(range(1, F + 1)) if not some else [i for x in some.split(',') for i in range(int(x.split('-')[0]), int(x.split('-')[-1]) + 1)]; W, Hh = (int(x) for x in s['size']); L.cycles(dict(samples=many, res=f'{W}x{Hh}')); r.use_persistent_data = False; r.image_settings.file_format = 'PNG'; r.image_settings.color_mode = 'RGBA'; r.film_transparent = True
        bpy.data.objects['sweep'].hide_render = True; his = [o for o in bpy.data.objects if o.type in ('MESH', 'CURVES') and o.name != 'sweep']; AH.lids(); thin(li['fly']); before = set(bpy.data.objects); fl = float(s['floor']); room, keep = CR.hall(fl)
        for o in room.set + room.front:
            o.visible_camera = False
        [setattr(o, 'hide_render', True) for o in room.set if AR.kind(o) == 'shaft']; room.light(left=0.0, him=li['him']); on = bpy.data.collections.new('on him'); [on.objects.link(o) for o in his]; film = {}
        for o, _ in act.lamps:
            if o.type == 'LIGHT':
                k = o.name.split('.')[0]; o.light_linking.receiver_collection = on; film[o] = o.data.energy * li.get(k, 1.0) * li['all']; o.visible_glossy = k != 'fill'
        glows(fl, li['jars'] * li['all'], on); along = [(o, o.location.x) for o in set(bpy.data.objects) - before if o.parent is None]
        cd = act.cam.data; cd.sensor_height = 24; cd.lens = float(s['lens']); ax = s['axis']; cd.shift_x = (0.5 - float(ax[0])) * W / Hh; cd.shift_y = -(0.5 - float(ax[1])); cd.dof.use_dof = False; print(f'LOADED {name} {time.time() - t0:.1f}s {W}x{Hh} light {li}', flush=True)
        for f in frames:
            to = os.path.join(out, name, 'him', f'f_{f:04d}.png')
            if '--skip' in A and os.path.exists(to):
                continue
            act.at(f - 1)
            for o, x in along:
                o.location.x = x + float(s['go'][f - 1])
            for o, e in film.items():
                o.data.energy = e
            os.makedirs(os.path.dirname(to), exist_ok=True); t1 = time.time(); r.filepath = to; bpy.ops.render.render(write_still=True); print(f'FRAME {name} {f} {time.time() - t1:.1f}s', flush=True)


if __name__ == '__main__':
    main()
