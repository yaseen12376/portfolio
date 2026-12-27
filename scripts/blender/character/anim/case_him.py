"""The case study's finished pictures of him, on nothing, in the light of the hall he and the jar stand in.

  blender -b --factory-startup --python case_him.py -- <act>_wear <out dir> [--range 1-451 | --frames 1,90] [--every 2] [--samples 256] [--skip 1]
          [--pass him,near] [--near 200,201] [--crop l,t,r,b (px of the page)] [--tune key=value,...]

  him    all of him, cut to his view's box
  near   white where he is nearer to us than the jar and its glass are, for lay_case.py: what goes over them (only the frames --near names; all without it)

The scene comes from wear.py and scene_extra.py: the page's camera on that view, and where the glass is in every frame."""
import os
import sys
import time

import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import about_him as AH
import about_room as AR
import case_room as CR
import render_act as RA
from acts import case_set as G
from render_act import A, L, arg

# how strong each light is against the Hero's; ring in watts: the light round the piece's foot, which reaches his shins and hands
LIGHT = dict(key=1.0, eyes=1.0, fill=1.0, hair=1.0, rimR=1.05, rimL=0.55, him=0.55, jar=0.30, ring=5.0, all=1.0)


def jar():
    """The jar as the page has it, as a shape only: him it hides, itself it is not seen."""
    r = {}
    for n, (v, t) in dict(dome=G.DOME, knob=G.KNOB, foot=G.FOOT).items():
        o = r[n] = L.mesh('jar.' + n, v, t, bpy.data.materials.new('jar.' + n)); o.is_holdout = True; o.hide_render = True
        for k in ('visible_shadow', 'visible_diffuse', 'visible_glossy', 'visible_transmission'):
            setattr(o, k, False)
    return r


def main():
    t0 = time.time(); act = RA.Act(os.path.abspath(A[0])); s, F = act.sc, act.info['frames']; out = os.path.abspath(A[1]); sc = bpy.context.scene; r = sc.render; assert 'axis' in s and 'view' in s, 'run scene_extra.py on the act first'
    W, Hh = (int(x) for x in s['size']); many = int(arg('--samples', 256)); L.cycles(dict(samples=many, res=f'{W}x{Hh}')); r.use_persistent_data = False; r.image_settings.file_format = 'PNG'; r.film_transparent = True; view = str(s['view'])
    li = dict(LIGHT); li.update({k: float(v) for k, v in (x.split('=') for x in arg('--tune', '').split(',') if x)}); bpy.data.objects['sweep'].hide_render = True; his = [o for o in bpy.data.objects if o.type in ('MESH', 'CURVES') and o.name != 'sweep']; fl = float(s['floor'])
    a, b = map(int, arg('--range', f'1-{F}').split('-')); frames = [int(x) for x in arg('--frames', '').split(',') if x] or list(range(a, b + 1, int(arg('--every', 1)))); passes = [p for p in arg('--pass', 'him,near').split(',') if p != 'near' or view != 'arrow']; near = {int(x) for x in arg('--near', '').split(',') if x} if '--near' in A else set(frames)
    AH.lids()
    # the hall round him: only its light and what shows in his glasses and shoes
    room, keep = CR.hall(fl); hall = [o for o in room.set if AR.kind(o) in keep and AR.kind(o) != 'shaft']
    for o in room.set + room.front:
        o.visible_camera = False
    [setattr(o, 'hide_render', True) for o in room.set if AR.kind(o) == 'shaft']; room.light(left=0.0 if view == 'arrow' else li['jar'], him=li['him'])
    on = bpy.data.collections.new('on him'); [on.objects.link(o) for o in his]; film = {}
    for o, _ in act.lamps:
        if o.type == 'LIGHT':
            k = o.name.split('.')[0]; o.light_linking.receiver_collection = on; film[o] = o.data.energy * li.get(k, 1.0) * li['all']; o.visible_glossy = k != 'fill'
    glass = None
    if view != 'arrow':
        glass = jar(); ld = bpy.data.lights.new('ring', 'AREA'); ld.shape = 'DISK'; ld.size = 1.7 * G.BASE; ld.color = (1.0, 0.70, 0.42); ld.energy = li['ring'] * li['all']; o = L.link(bpy.data.objects.new('ring', ld)); o.location = (0, 0, fl + G.BASE_H + 0.01); o.rotation_euler = (np.pi, 0, 0); o.visible_camera = o.visible_glossy = False; o.light_linking.receiver_collection = on; glass['foot'].location = (0, 0, fl)
    cam = act.cam; cd = cam.data; cd.sensor_height = 24; cd.lens = float(s['lens']); ax = s['axis']; cd.shift_x = (0.5 - float(ax[0])) * W / Hh; cd.shift_y = -(0.5 - float(ax[1])); cd.dof.use_dof = False
    n = L.Nodes('white'); white = n.surface(n.node('Emission', {'Color': (1, 1, 1), 'Strength': 1.0}).outputs[0]); c = sc.cycles; vl = bpy.context.view_layer
    if '--crop' in A:
        k = [float(x) for x in arg('--crop', '').split(',')]; o_ = [720 - float(ax[0]) * W / float(s['px']), 450 - float(ax[1]) * Hh / float(s['px'])]; f = lambda v: min(max(v, 0.0), 1.0); r.use_border = r.use_crop_to_border = True
        r.border_min_x, r.border_max_x = (f((k[i] - o_[0]) * float(s['px']) / W) for i in (0, 2)); r.border_max_y, r.border_min_y = (f(1 - (k[i] - o_[1]) * float(s['px']) / Hh) for i in (1, 3))
    print(f'LOADED {time.time() - t0:.1f}s {W}x{Hh} {view} light {li}', flush=True)
    for f in frames:
        todo = [(p, os.path.join(out, p, f'f_{f:04d}.png')) for p in passes if p != 'near' or f in near]; todo = [x for x in todo if not ('--skip' in A and os.path.exists(x[1]))]
        if not todo:
            continue
        act.at(f - 1)
        for o, x in film.items():
            o.data.energy = x
        if glass:
            m = Matrix.Translation(Vector(s['glass_at'][f - 1].tolist())) @ Matrix(s['glass_M'][f - 1].tolist()).to_4x4(); glass['dome'].matrix_world = glass['knob'].matrix_world = m
        for p, path in todo:
            os.makedirs(os.path.dirname(path), exist_ok=True); t1 = time.time(); m = p == 'near'; vl.material_override = white if m else None; c.use_denoising = c.use_adaptive_sampling = not m; c.samples = 48 if m else many; r.image_settings.color_mode = 'RGBA'
            for o in hall:
                o.hide_render = m
            for o in (glass or {}).values():
                o.hide_render = not m
            r.filepath = path; bpy.ops.render.render(write_still=True); print(f'FRAME {f} {p} {time.time() - t1:.1f}s', flush=True)


if __name__ == '__main__':
    main()
