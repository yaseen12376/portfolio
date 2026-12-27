"""About's finished pictures of him, on nothing, in the light of About's hall.

  blender -b --factory-startup --python about_him.py -- <act>_wear <out dir> [--range 1-441 | --frames 1,90] [--samples 256] [--skip 1]
          [--pass him,near] [--near 200,201] [--cells about_look.json] [--px 180] [--crop l,t,r,b (em)] [--tune key=value,...]

  him    all of him, cut to acts/about_set.py's BOX
  near   white where he is nearer to us than the letters are, for lay_about.py: what goes over them (only the frames --near names; all without it)

The scene comes from wear.py and scene_extra.py: 'screen' says how far the sheets beside him run; they light his side. With --cells only the
part of each picture that the cursor grid needs is drawn (acts/about_look.py: his head, and for the blinks his eyes)."""
import json
import math
import os
import sys
import time

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import about_room as AR
import hero_set as H
import render_act as RA
from acts import about_set as G
from render_act import A, L, arg

# how strong each light is against the Hero's; screen in watts, low: what is left of it while the sheets hang loose
LIGHT = dict(key=1.0, eyes=1.0, fill=1.0, hair=1.0, rimR=1.15, rimL=0.20, him=0.55, screen=42.0, low=0.30, all=1.0)


def lids():
    """In profile, with his eyes down, a lot of the white shows, and evenly lit it looks like a chip of glass: towards its corners it goes into the lids' shade."""
    for m in {o.material_slots[0].material for o in bpy.data.objects if o.name.startswith('sclera')}:
        nt = m.node_tree; b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); k = b.inputs['Base Color']; src = k.links[0].from_socket; t = nt.nodes.new('ShaderNodeAttribute'); t.attribute_name = 't'; g = nt.nodes.new('ShaderNodeMapRange'); g.interpolation_type = 'SMOOTHSTEP'
        for i, v in (('From Min', 1.35), ('From Max', 2.25), ('To Min', 0.0), ('To Max', 0.88)):
            g.inputs[i].default_value = v
        x = nt.nodes.new('ShaderNodeMix'); x.data_type = 'RGBA'; f, a, c = [q for q in x.inputs if q.enabled]; nt.links.new(t.outputs['Fac'], g.inputs['Value']); nt.links.new(g.outputs[0], f); nt.links.new(src, a); c.default_value = (0.26, 0.135, 0.10, 1); nt.links.new(next(q for q in x.outputs if q.enabled), k); b.inputs['Specular IOR Level'].default_value = 0.22


def main():
    t0 = time.time(); act = RA.Act(os.path.abspath(A[0])); s, F = act.sc, act.info['frames']; out = os.path.abspath(A[1]); sc = bpy.context.scene; r = sc.render; px = float(arg('--px', G.PX)); W, Hh = (round((G.BOX[2 + i] - G.BOX[i]) * px) for i in (0, 1)); many = int(arg('--samples', 256)); L.cycles(dict(samples=many, res=f'{W}x{Hh}')); r.use_persistent_data = False; r.image_settings.file_format = 'PNG'; r.film_transparent = True
    assert 'screen' in s and list(s['size']) == [round((G.BOX[2 + i] - G.BOX[i]) * G.PX) for i in (0, 1)], 'run scene_extra.py on the act first'
    li = dict(LIGHT); li.update({k: float(v) for k, v in (x.split('=') for x in arg('--tune', '').split(',') if x)}); bpy.data.objects['sweep'].hide_render = True; his = [o for o in bpy.data.objects if o.type in ('MESH', 'CURVES') and o.name != 'sweep']; fl = float(s['floor'])
    frames = [int(x) for x in arg('--frames', '').split(',') if x] or list(range(*(lambda a, b: (a, b + 1))(*map(int, arg('--range', f'1-{F}').split('-'))))); passes = arg('--pass', 'him,near').split(','); near = {int(x) for x in arg('--near', '').split(',') if x} if '--near' in A else set(frames)
    lids()
    # the hall round him: only its light and what shows in his glasses and shoes
    room = H.Room(fl); keep = AR.arrange(room); hall = [o for o in room.set if AR.kind(o) in keep and AR.kind(o) != 'shaft']
    for o in room.set + room.front:
        o.visible_camera = False
    [setattr(o, 'hide_render', True) for o in room.set if AR.kind(o) == 'shaft']; room.light(him=li['him'])
    on = bpy.data.collections.new('on him'); [on.objects.link(o) for o in his]; film = {}
    for o, _ in act.lamps:
        if o.type == 'LIGHT':
            k = o.name.split('.')[0]; o.light_linking.receiver_collection = on; film[o] = o.data.energy * li.get(k, 1.0) * li['all']; o.visible_glossy = k != 'fill'
    # the sheets beside him: a soft light the size of one, from the side and a little behind, in their colours
    ld = bpy.data.lights.new('screen', 'AREA'); ld.shape = 'RECTANGLE'; ld.size, ld.size_y = 0.80, 0.96; ld.color = (0.44, 0.66, 1.0); scr = L.link(bpy.data.objects.new('screen', ld)); scr.location = (0.98, 0.42, fl + 0.70); scr.rotation_euler = (Vector((0.22, 0.12, fl + 0.72)) - scr.location).to_track_quat('-Z', 'Y').to_euler(); scr.visible_camera = False; kind = AR.kind; parts = {k: bpy.data.collections.new('screen on ' + k) for k in ('him', 'hair')}
    for o in his:      # not on his eyes and lenses, where it lies as a hard white bar; on his hair a part of it, or the brown goes grey
        k = kind(o)
        if not k.startswith(('sclera', 'iris', 'pupil', 'cornea', 'glasseslens', 'tearrim')):
            parts['hair' if k in ('curls', 'shorts', 'fly', 'beard', 'brows', 'lashes') else 'him'].objects.link(o)
    lh = ld.copy(); sch = L.link(bpy.data.objects.new('screen.hair', lh)); sch.matrix_world = scr.matrix_basis.copy(); sch.visible_camera = False; scr.light_linking.receiver_collection, sch.light_linking.receiver_collection = parts['him'], parts['hair']
    cam = act.cam; cd = cam.data; cd.sensor_height = 24; cd.lens = 24 * px / G.EM * G.AWAY / Hh; ax = (G.MID - G.BOX[0]) * px / W, (G.FLOOR - G.EYE / G.EM - G.BOX[1]) * px / Hh; cd.shift_x = (0.5 - ax[0]) * W / Hh; cd.shift_y = -(0.5 - ax[1]); cd.dof.use_dof = False
    n = L.Nodes('white'); white = n.surface(n.node('Emission', {'Color': (1, 1, 1), 'Strength': 1.0}).outputs[0]); c = sc.cycles; vl = bpy.context.view_layer; cells = json.load(open(arg('--cells', ''))) if '--cells' in A else None

    def only(b):      # em: left, top, right, bottom; the rest of the picture stays empty
        r.use_border = True; r.use_crop_to_border = '--crop' in A; f = lambda v: min(max(v, 0.0), 1.0); r.border_min_x, r.border_max_x = (f((b[i] - G.BOX[0]) * px / W) for i in (0, 2)); r.border_max_y, r.border_min_y = (f(1 - (b[i] - G.BOX[1]) * px / Hh) for i in (1, 3))
    '--crop' in A and only([float(x) for x in arg('--crop', '').split(',')]); print(f'LOADED {time.time() - t0:.1f}s {W}x{Hh} light {li}', flush=True)
    for f in frames:
        todo = [(p, os.path.join(out, p, f'f_{f:04d}.png')) for p in passes if p != 'near' or f in near]; todo = [x for x in todo if not ('--skip' in A and os.path.exists(x[1]))]
        if not todo:
            continue
        act.at(f - 1); e = float(s['screen'][f - 1]); ld.energy = li['screen'] * li['all'] * (li['low'] + (1 - li['low']) * e); lh.energy = 0.38 * ld.energy
        for o, x in film.items():
            o.data.energy = x
        if cells:
            v = cells['places']['rest']; b = v['move' if f <= cells['gx'] * cells['gy'] else 'eyes']; only([b[0] - 0.12, b[1] - 0.12, b[2] + 0.12, b[3] + 0.12])
        for p, path in todo:
            os.makedirs(os.path.dirname(path), exist_ok=True); t1 = time.time(); m = p == 'near'; vl.material_override = white if m else None; cd.clip_end = G.AWAY if m else 100.0; c.use_denoising = c.use_adaptive_sampling = not m; c.samples = 48 if m else many; r.image_settings.color_mode = 'RGBA'
            for o in hall:
                o.hide_render = m
            r.filepath = path; bpy.ops.render.render(write_still=True); print(f'FRAME {f} {p} {time.time() - t1:.1f}s', flush=True)


if __name__ == '__main__':
    main()
