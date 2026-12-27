"""Contact's finished pictures of him and the sheet, on nothing, in the light of the hall.

  blender -b --factory-startup --python contact_him.py -- <act>_wear <out dir> [--range 1-260 | --frames 1,90] [--samples 256] [--skip 1] [--pass him,sheet,paper] [--tune key=value,...]

  him     him, and the sheet up to the picture in which it leaves his fingers (from there it is the page's: src/sections/contact-sheet.js)
  sheet   white where the sheet is seen, for lay_contact.py
  paper   the sheet alone, as it lies (one picture: paper/f_0001.png; it goes into <out dir of all>/paper/him)

After wear.py and scene_extra.py (the page's camera). The print is contact_clay/print.png (scripts/qa/contact-print.mjs)."""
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
from acts import contact_set as G
from render_act import A, L, arg

LIGHT = dict(key=1.0, eyes=1.0, fill=1.0, hair=1.0, rimR=1.05, rimL=0.55, him=0.55, all=1.0, fly=0.0, through=0.35)      # against the Hero's; him: the hall's own beam over him; fly: how thick his single loose hairs are; through: how much light the paper lets through
PRINT = os.path.join(os.path.dirname(G.FILE), 'print.png')


class Sheet:
    """The résumé: paper, printed on the side that is curled up."""

    def __init__(self, path, through=0.0):
        z = np.load(path); self.v, self.last = z['v'], int(z['held'][1]); h, w = 21, 15; i = np.arange(h * w).reshape(h, w); q = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4)
        m = bpy.data.materials.new('paper'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; img = nt.nodes.new('ShaderNodeTexImage'); img.image = bpy.data.images.load(PRINT); img.interpolation = 'Cubic'; img.extension = 'EXTEND'; geo = nt.nodes.new('ShaderNodeNewGeometry'); mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; f, a, c = [x for x in mix.inputs if x.enabled]; nt.links.new(geo.outputs['Backfacing'], f); nt.links.new(img.outputs['Color'], a); c.default_value = (0.80, 0.80, 0.79, 1); dim = nt.nodes.new('ShaderNodeMix'); dim.data_type = 'RGBA'; dim.blend_type = 'MULTIPLY'; g, d, e = [x for x in dim.inputs if x.enabled]; g.default_value = 1.0; nt.links.new(next(o for o in mix.outputs if o.enabled), d); e.default_value = (0.82, 0.82, 0.81, 1); nt.links.new(next(o for o in dim.outputs if o.enabled), b.inputs['Base Color'])
        b.inputs['Roughness'].default_value = 0.52; b.inputs['Specular IOR Level'].default_value = 0.35; b.inputs['Transmission Weight'].default_value = 0.0; 
        if through:      # (what is held against the light glows a little, and the print shows)
            t = nt.nodes.new('ShaderNodeBsdfTranslucent'); nt.links.new(b.inputs['Base Color'].links[0].from_socket, t.inputs['Color']); mx = nt.nodes.new('ShaderNodeMixShader'); mx.inputs[0].default_value = through; end = nt.nodes['Material Output']; nt.links.new(b.outputs[0], mx.inputs[1]); nt.links.new(t.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], end.inputs['Surface'])
        self.ob = L.mesh('paper', self.v[0], q, m); me = self.ob.data; uv = me.uv_layers.new(name='print'); li = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', li); u = np.stack([(np.arange(h * w) % w) / (w - 1), (np.arange(h * w) // w) / (h - 1)], 1).astype(np.float32); uv.data.foreach_set('uv', u[li].ravel()); s = self.ob.modifiers.new('fine', 'SUBSURF'); s.levels = s.render_levels = 3; s.boundary_smooth = 'PRESERVE_CORNERS'

    def at(self, f):
        self.ob.data.vertices.foreach_set('co', self.v[min(f, self.last)].astype(np.float32).ravel()); self.ob.data.update()


def thin(k):
    """His single loose hairs, thinner: over the big white letters they stand out like scratches."""
    if k < 1:
        for o in bpy.data.objects:
            if o.name.split('.')[0] == 'fly':
                a = o.data.attributes.get('radius'); r = np.empty(len(a.data), np.float32); a.data.foreach_get('value', r); a.data.foreach_set('value', r * k); o.data.update_tag(); o.hide_render = k <= 0
    return True


def main():
    t0 = time.time(); path = os.path.abspath(A[0]); act = RA.Act(path); s, F = act.sc, act.info['frames']; out = os.path.abspath(A[1]); sc = bpy.context.scene; r = sc.render; assert str(s['view']) == 'contact', 'run scene_extra.py on the act first'; brings = os.path.basename(path).startswith('contact_act')
    W, Hh = (int(x) for x in s['size']); many = int(arg('--samples', 256)); L.cycles(dict(samples=many, res=f'{W}x{Hh}')); r.use_persistent_data = False; r.image_settings.file_format = 'PNG'; r.image_settings.color_mode = 'RGBA'; r.film_transparent = True
    li = dict(LIGHT); li.update({k: float(v) for k, v in (x.split('=') for x in arg('--tune', '').split(',') if x)}); bpy.data.objects['sweep'].hide_render = True; his = [o for o in bpy.data.objects if o.type in ('MESH', 'CURVES') and o.name != 'sweep']; hidden = {o: o.hide_render for o in his}
    a, b = map(int, arg('--range', f'1-{F}').split('-')); frames = [int(x) for x in arg('--frames', '').split(',') if x] or list(range(a, b + 1)); passes = arg('--pass', 'him,sheet').split(','); AH.lids(); sheet = Sheet(path[:-5] + '_sheet.npz', li['through']) if brings else None
    room, keep = CR.hall(float(s['floor'])); hall = [o for o in room.set if AR.kind(o) in keep and AR.kind(o) != 'shaft']
    for o in room.set + room.front:
        o.visible_camera = False
    [setattr(o, 'hide_render', True) for o in room.set if AR.kind(o) == 'shaft']; room.light(left=0.0, him=li['him'])
    on = bpy.data.collections.new('on him'); [on.objects.link(o) for o in his + ([sheet.ob] if sheet else [])]; film = {}
    for o, _ in act.lamps:
        if o.type == 'LIGHT':
            k = o.name.split('.')[0]; o.light_linking.receiver_collection = on; film[o] = o.data.energy * li.get(k, 1.0) * li['all']; o.visible_glossy = k != 'fill'
    cd = act.cam.data; cd.sensor_height = 24; cd.lens = float(s['lens']); ax = s['axis']; cd.shift_x = (0.5 - float(ax[0])) * W / Hh; cd.shift_y = -(0.5 - float(ax[1])); cd.dof.use_dof = False
    n = L.Nodes('white'); white = n.surface(n.node('Emission', {'Color': (1, 1, 1), 'Strength': 1.0}).outputs[0]); c = sc.cycles; vl = bpy.context.view_layer; print(f'LOADED {time.time() - t0:.1f}s {W}x{Hh} light {li}', flush=True)
    thinned = False
    for f in frames:
        todo = [(p, os.path.join(out, p, f'f_{f:04d}.png')) for p in passes if p == 'him' or (sheet and f - 1 <= sheet.last and (p == 'sheet' or f == 1))]; todo = [x for x in todo if not ('--skip' in A and os.path.exists(x[1]))]
        if not todo:
            continue
        act.at(f - 1); sheet and sheet.at(f - 1); thinned = thinned or thin(li['fly'])      # (once: it stays)
        for o, x in film.items():
            o.data.energy = x
        for p, to in todo:
            os.makedirs(os.path.dirname(to), exist_ok=True); t1 = time.time(); m = p == 'sheet'; vl.material_override = white if m else None; c.use_denoising = c.use_adaptive_sampling = not m; c.samples = 48 if m else many
            for o in his:
                o.is_holdout = m; o.hide_render = hidden[o] or p == 'paper'
            for o in hall:
                o.hide_render = m
            if sheet:
                sheet.ob.hide_render = f - 1 > sheet.last
            r.filepath = to; bpy.ops.render.render(write_still=True); print(f'FRAME {f} {p} {time.time() - t1:.1f}s', flush=True)


if __name__ == '__main__':
    main()
