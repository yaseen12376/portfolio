"""Toolkit's finished pictures of him behind the bench, the glass's handle in his fist, on nothing, in the light of the hall.

  blender -b --factory-startup --python toolkit_him.py -- <out dir> <tool_x_wear>[:1,30-90] ... [--samples 256] [--skip 1] [--tune key=value,...]      <out>/tool_x/him/f_0001.png ...

After wear.py and scene_extra.py (the page's camera, cut to clay_toolkit.py's box). What the bench hides of him is left out; its glowing edge lights him from below. The tubes and the
glass are the page's (src/sections/toolkit-layers.js)."""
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
from acts import toolkit_set as G
from contact_him import thin
from exp_him import turned
from render_act import A, L, arg

LIGHT = dict(key=1.0, eyes=1.0, fill=0.95, hair=1.0, rimR=1.05, rimL=0.75, him=0.55, line=1.0, page=1.0, all=1.0, fly=0.0)      # against the Hero's; him: the hall's own beam over him; line: the bench's edge; page: what the page throws back up at his face; fly: how thick his single loose hairs are
BUTT, NOSE, RAD = 0.066, 0.086, 0.0112      # the handle, from the middle of his fist (clay_toolkit.py)


def handle():
    """Black rubber with fine rings, a steel collar where the tubes come out."""
    e = NOSE - 0.020; rings = [(RAD - 0.0009 * (0.5 - 0.5 * np.cos(2 * np.pi * (z - 0.0) / 0.0042)) * (1 if -BUTT + 0.010 < z < e - 0.004 else 0), z) for z in np.arange(-BUTT + 0.004, e - 0.001, 0.0006)]
    grip = [(0.0003, -BUTT - 0.003), (0.0060, -BUTT - 0.003), (0.0086, -BUTT - 0.0022), (0.0104, -BUTT), (0.0111, -BUTT + 0.002)] + rings + [(RAD, e)]; steel = [(RAD, e), (0.0124, e + 0.0010), (0.0127, e + 0.0022), (0.0127, NOSE - 0.0040), (0.0121, NOSE - 0.0014), (0.0108, NOSE), (0.0082, NOSE), (0.0074, NOSE - 0.0008), (0.0070, NOSE - 0.006), (0.0003, NOSE - 0.006)]
    n = L.Nodes('rubber'); co = n.node('TexCoord').outputs['Object']; rub = n.surface(n.node('BsdfPrincipled', {'Base Color': (0.020, 0.020, 0.024), 'Roughness': n.math('ADD', 0.46, n.math('MULTIPLY', n.noise(co, 260, 3, 0.5, 0.0), 0.16)), 'Specular IOR Level': 0.45}).outputs[0])
    m = L.Nodes('steel'); st = m.surface(m.node('BsdfPrincipled', {'Base Color': (0.62, 0.62, 0.66), 'Metallic': 1.0, 'Roughness': 0.24, 'Anisotropic': 0.5}).outputs[0]); return [L.mesh('handle.grip', *turned(grip, 72), rub), L.mesh('handle.collar', *turned(steel, 72), st)]


def held(h):
    c, d = np.array(h[:3], float), np.array(h[3:], float); d /= np.linalg.norm(d); x = np.cross(d, [0.0, 1.0, 0.02]); x /= np.linalg.norm(x); M = np.eye(4); M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = x, np.cross(d, x), d, c; return Matrix(M.tolist())


def main():
    li = dict(LIGHT); li.update({k: float(v) for k, v in (x.split('=') for x in arg('--tune', '').split(',') if x)}); out = os.path.abspath(A[0]); many = int(arg('--samples', 256))
    for what in [x for i, x in enumerate(A[1:], 1) if x[:2] != '--' and A[i - 1][:2] != '--']:
        i = what.rfind(':'); path, some = (what[:i], what[i + 1:]) if i > 2 else (what, ''); t0 = time.time(); act = RA.Act(os.path.abspath(path)); s, F = act.sc, act.info['frames']; r = bpy.context.scene.render; assert str(s['view']) == 'bench', 'run scene_extra.py on the act first'; name = os.path.basename(os.path.abspath(path))[:-5]
        frames = list(range(1, F + 1)) if not some else [i for x in some.split(',') for i in range(int(x.split('-')[0]), int(x.split('-')[-1]) + 1)]; W, Hh = (int(x) for x in s['size']); L.cycles(dict(samples=many, res=f'{W}x{Hh}')); r.use_persistent_data = False; r.image_settings.file_format = 'PNG'; r.image_settings.color_mode = 'RGBA'; r.film_transparent = True
        bpy.data.objects['sweep'].hide_render = True; rod = handle(); his = [o for o in bpy.data.objects if o.type in ('MESH', 'CURVES') and o.name != 'sweep']; AH.lids(); thin(li['fly']); fl = float(s['floor']); room, keep = CR.hall(fl)
        for o in room.set + room.front:
            o.visible_camera = False
        [setattr(o, 'hide_render', True) for o in room.set if AR.kind(o) == 'shaft']; room.light(left=0.0, him=li['him']); on = bpy.data.collections.new('on him'); [on.objects.link(o) for o in his]; film = {}
        for o, _ in act.lamps:
            if o.type == 'LIGHT':
                k = o.name.split('.')[0]; o.light_linking.receiver_collection = on; film[o] = o.data.energy * li.get(k, 1.0) * li['all']; o.visible_glossy = k != 'fill'
        # The bench: nothing behind it or under it is seen. Its top is dark and dull; along its edge runs the line.
        top = fl + G.LINE; x, y0, y1, z = 3.0, G.EDGE, 1.2, top - 0.0005; v = np.array([(-x, y0, z), (x, y0, z), (x, y1, z), (-x, y1, z), (-x, y0, fl), (x, y0, fl)]); n = L.Nodes('bench'); dull = n.surface(n.node('BsdfPrincipled', {'Base Color': (0.030, 0.024, 0.050), 'Roughness': 0.45}).outputs[0]); front = L.mesh('bench', v, np.array([[4, 5, 1, 0]]), dull); front.is_holdout = True; front.visible_shadow = False
        n = L.Nodes('line'); glow = n.surface(n.node('Emission', {'Color': (0.60, 0.46, 1.0), 'Strength': 15.0 * li['line']}).outputs[0]); w = np.arange(8) / 8 * 2 * np.pi; ring = np.stack([0 * w, np.cos(w), np.sin(w)], 1) * 0.0014; e = np.stack([ring + [d, G.EDGE + 0.002, top - 0.001] for d in (-1.8, 1.8)]).reshape(-1, 3); line = L.mesh('line', e, np.array([[j, (j + 1) % 8, 8 + (j + 1) % 8, 8 + j] for j in range(8)]), glow); line.visible_camera = False
        # What lies in front of the bench throws its light back up at him: nothing while he stands, soft on his face when he bends down to it.
        la = bpy.data.lights.new('page', 'AREA'); la.shape = 'DISK'; la.size = 0.55; la.color = (0.92, 0.84, 1.0); la.energy = 1.9 * li['page'] * li['all']; back = L.link(bpy.data.objects.new('page', la)); back.light_linking.receiver_collection = on; back.visible_camera = back.visible_glossy = False
        cd = act.cam.data; cd.sensor_height = 24; cd.lens = float(s['lens']); ax = s['axis']; cd.shift_x = (0.5 - float(ax[0])) * W / Hh; cd.shift_y = -(0.5 - float(ax[1])); cd.dof.use_dof = False; print(f'LOADED {name} {time.time() - t0:.1f}s {W}x{Hh} light {li}', flush=True)
        for f in frames:
            to = os.path.join(out, name, 'him', f'f_{f:04d}.png')
            if '--skip' in A and os.path.exists(to):
                continue
            act.at(f - 1); M = held(s['handle'][f - 1]); h = Vector(np.array(s['head'][f - 1], float).tolist()); at = Vector((h.x, G.EDGE - 0.42, top - 0.20)); back.matrix_world = Matrix.Translation(at) @ (h - at).to_track_quat('-Z', 'Y').to_matrix().to_4x4()
            for o in rod:
                o.matrix_world = M
            for o, e_ in film.items():
                o.data.energy = e_
            os.makedirs(os.path.dirname(to), exist_ok=True); t1 = time.time(); r.filepath = to; bpy.ops.render.render(write_still=True); print(f'FRAME {name} {f} {time.time() - t1:.1f}s', flush=True)


if __name__ == '__main__':
    main()
