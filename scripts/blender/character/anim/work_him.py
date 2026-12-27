"""The Work store's finished pictures of him, on nothing, in the light of the hall, with the store before him.

  blender -b --factory-startup --python work_him.py -- <act>_wear <out dir> [--range 1-349 | --frames 1,90] [--samples 256] [--skip 1] [--tune key=value,...]      <out>/him/f_0001.png ...

After wear.py and scene_extra.py (the page's camera, cut to clay_work.py's box). The store itself is the page's, live (src/three/scenes/retail-giant.js): here its shape cuts him where it
stands before him, and it gives him light from below, as a lit model does. What he keeps from the roof is clay_work.py's (Shot.shade), put under him by lay_work.py."""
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
from acts import work_set as G
from render_act import A, L, arg

LIGHT = dict(key=1.0, eyes=1.0, fill=0.9, hair=1.0, rimR=1.05, rimL=0.60, him=0.55, store=1.0, all=1.0, fly=0.0)      # against the Hero's; him: the hall's own beam over him; store: what the lit model throws up at him


def store(floor, k):
    """The page's diorama in his world: not seen, but before him where it is, and as bright as it is there."""
    g = G.Set(floor); v, c = g.store(); m = v.reshape(-1, 3, 3).mean(1); air = (np.abs(m[:, 0] - 3.06) < 0.12) & (np.abs(m[:, 2] + 0.10) < 0.12) & (m[:, 1] > 2.2); v = v.reshape(-1, 3, 3)[~air].reshape(-1, 3); c = np.asarray(c, float)
    c = c[~air] if len(c) == len(air) else c.reshape(-1, 3, c.shape[-1])[~air].mean(1); n = L.Nodes('store'); o = L.mesh('store', g.pt(v), np.arange(len(v)).reshape(-1, 3), n.surface(n.node('Emission', {'Color': n.node('Attribute', attribute_name='tint').outputs[0], 'Strength': 0.75 * k}).outputs[0])); at = o.data.attributes.new('tint', 'FLOAT_COLOR', 'FACE')
    at.data.foreach_set('color', np.concatenate([np.clip(c[:, :3], 0, 1), np.ones((len(c), 1))], 1).astype(np.float32).ravel()); o.is_holdout = True; o.visible_shadow = False; return o


def thin(k):
    """His single loose hairs, thinner: over the big white letters they stand out like scratches."""
    if k < 1:
        for o in bpy.data.objects:
            if o.name.split('.')[0] == 'fly':
                a = o.data.attributes.get('radius'); r = np.empty(len(a.data), np.float32); a.data.foreach_get('value', r); a.data.foreach_set('value', r * k); o.data.update_tag(); o.hide_render = k <= 0
    return True


def main():
    t0 = time.time(); act = RA.Act(os.path.abspath(A[0])); s, F = act.sc, act.info['frames']; out = os.path.abspath(A[1]); r = bpy.context.scene.render; assert str(s['view']) == 'store', 'run scene_extra.py on the act first'
    W, Hh = (int(x) for x in s['size']); many = int(arg('--samples', 256)); L.cycles(dict(samples=many, res=f'{W}x{Hh}')); r.use_persistent_data = False; r.image_settings.file_format = 'PNG'; r.image_settings.color_mode = 'RGBA'; r.film_transparent = True
    li = dict(LIGHT); li.update({k: float(v) for k, v in (x.split('=') for x in arg('--tune', '').split(',') if x)}); bpy.data.objects['sweep'].hide_render = True; his = [o for o in bpy.data.objects if o.type in ('MESH', 'CURVES') and o.name != 'sweep']
    a, b = map(int, arg('--range', f'1-{F}').split('-')); frames = [int(x) for x in arg('--frames', '').split(',') if x] or list(range(a, b + 1)); AH.lids(); fl = float(s['floor']); room, keep = CR.hall(fl)
    for o in room.set + room.front:
        o.visible_camera = False
    [setattr(o, 'hide_render', True) for o in room.set if AR.kind(o) == 'shaft']; room.light(left=0.0, him=li['him'])
    on = bpy.data.collections.new('on him'); [on.objects.link(o) for o in his]; film = {}
    for o, _ in act.lamps:
        if o.type == 'LIGHT':
            k = o.name.split('.')[0]; o.light_linking.receiver_collection = on; film[o] = o.data.energy * li.get(k, 1.0) * li['all']; o.visible_glossy = k != 'fill'
    store(fl, li['store'] * li['all'])
    cd = act.cam.data; cd.sensor_height = 24; cd.lens = float(s['lens']); ax = s['axis']; cd.shift_x = (0.5 - float(ax[0])) * W / Hh; cd.shift_y = -(0.5 - float(ax[1])); cd.dof.use_dof = False; print(f'LOADED {time.time() - t0:.1f}s {W}x{Hh} light {li}', flush=True)
    thinned = False
    for f in frames:
        to = os.path.join(out, 'him', f'f_{f:04d}.png')
        if '--skip' in A and os.path.exists(to):
            continue
        act.at(f - 1); thinned = thinned or thin(li['fly'])
        for o, e in film.items():
            o.data.energy = e
        os.makedirs(os.path.dirname(to), exist_ok=True); t1 = time.time(); r.filepath = to; bpy.ops.render.render(write_still=True); print(f'FRAME {f} him {time.time() - t1:.1f}s', flush=True)


if __name__ == '__main__':
    main()
