"""Finished frames of an act.

  blender -b --factory-startup --python render_act.py -- <act>_wear <out dir> [--frames 1,40,90 | --range 1-300] [--res 1200x800] [--samples 96] [--light film] [--skip 1]"""
import json
import math
import os
import sys
import time

import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.dirname(HERE)]
import denim
import look as L

A = sys.argv[sys.argv.index('--') + 1:]
arg = lambda k, d: A[A.index(k) + 1] if k in A else d


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def pin_patterns(names):
    """Patterns drawn by position stay on the cloth: they read where each point was in the model, not where it is now."""
    mats = set()
    for n in names:
        ob = bpy.data.objects[n]; me = ob.data; co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', co); a = me.attributes.new('rest0', 'FLOAT_VECTOR', 'POINT'); a.data.foreach_set('vector', co); mats |= {s.material for s in ob.material_slots}
    for m in mats:
        nt = m.node_tree
        for l in [l for l in nt.links if l.from_node.type == 'TEX_COORD' and l.from_socket.name == 'Object']:
            to = l.to_socket; nt.links.remove(l); at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_name = 'rest0'; nt.links.new(at.outputs['Vector'], to)


def flat(name, color, rough, sss=0.0, coat=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*color, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = 0.08
    if sss:
        b.inputs['Subsurface Weight'].default_value = sss; b.inputs['Subsurface Radius'].default_value = (0.6, 0.25, 0.15); b.inputs['Subsurface Scale'].default_value = 0.006
    return m


class Act:
    def __init__(self, path):
        self.path = path; self.info = i = json.load(open(os.path.join(path, 'wear.json'))); bpy.ops.wm.open_mainfile(filepath=os.path.join(L.D, 'P', 'anim', 'puppet.blend')); ld = lambda n: np.load(os.path.join(path, n + '.npy'), mmap_mode='r'); pin_patterns([n for n in i['mesh'] if n in bpy.data.objects and bpy.data.objects[n].material_slots and bpy.data.objects[n].material_slots[0].material.name in ('knit', 'shoe', 'trousers')])
        jn = os.path.join(L.D, 'P', 'anim', 'jeans.npz'); os.path.exists(jn) and denim.dress(jn)
        if float(os.environ.get('YARN', 0.0200)):      # (a column of stitches, in his units: yarn.py; 0: the fine knit he had until 2026-12-29)
            import yarn; yarn.coarse(float(os.environ.get('YARN', 0.0200)))
        teeth, gum, tongue = flat('teeth', (0.86, 0.82, 0.74), 0.22, 0.35, 0.5), flat('gum', (0.42, 0.10, 0.10), 0.35, 0.5, 0.4), flat('tongue', (0.45, 0.13, 0.13), 0.45, 0.5)
        for n in i['new']:
            q = np.load(os.path.join(path, n + '.q.npy')); v = ld(n)[0] if n in i['mesh'] else np.load(os.path.join(path, n + '.v0.npy')); f = [tuple(dict.fromkeys(x)) for x in q.tolist()]; f = [x for x in f if len(x) > 2]; me = bpy.data.meshes.new(n); me.from_pydata([tuple(x) for x in np.array(v, float)], [], f); me.polygons.foreach_set('use_smooth', [True] * len(f)); ob = L.link(bpy.data.objects.new(n, me)); s = ob.modifiers.new('sub', 'SUBSURF'); s.levels = s.render_levels = 2 if n.startswith('pocket') else 1
            if n.startswith('pocket'):      # cut from the same denim: its thread and colour from the cloth under it
                src = bpy.data.objects['trousers'].data; me.materials.append(src.materials[0]); co = np.empty(len(src.vertices) * 3, np.float32); src.attributes['rest0'].data.foreach_get('vector', co); co = co.reshape(-1, 3); near = np.array([((co - x) ** 2).sum(1).argmin() for x in np.array(v, float)])
                for a in ('hem', 'fade', 'press'):
                    if a in src.attributes:
                        x = np.empty(len(src.vertices), np.float32); src.attributes[a].data.foreach_get('value', x); b = me.attributes.new(a, 'FLOAT', 'POINT'); b.data.foreach_set('value', x[near])
                for a in [x.name for x in src.attributes if x.name.startswith('j_')]:      # (the seams are drawn on the cloth, not on the pocket's edge)
                    b = me.attributes.new(a, 'FLOAT', 'POINT'); b.data.foreach_set('value', np.full(len(v), 0.0 if a == 'j_ridge' else 0.05, np.float32))
                b = me.attributes.new('rest0', 'FLOAT_VECTOR', 'POINT'); b.data.foreach_set('vector', np.array(v, np.float32).ravel()); uv = np.zeros((len(src.vertices), 2), np.float32); li = np.empty(len(src.loops), np.int32); src.loops.foreach_get('vertex_index', li); u = np.empty(len(src.loops) * 2, np.float32); src.uv_layers[0].data.foreach_get('uv', u); uv[li] = u.reshape(-1, 2); w = me.uv_layers.new(name=src.uv_layers[0].name); lj = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', lj); w.data.foreach_set('uv', uv[near][lj].ravel())
            else:
                me.materials.append(teeth if n.startswith('teeth') else gum if n.startswith('gum') else tongue)
        self.soft = {n: ld(n) for n in i['mesh']}; self.move = {n: np.load(os.path.join(path, n + '.mat.npy')) for n in i['move']}; self.ties = {n: tuple(np.load(os.path.join(path, f'{n}.{k}.npy')) for k in 'tul') for n in i['ties']}
        for n in list(self.soft) + list(self.ties):
            bpy.data.objects[n].matrix_world = Matrix.Identity(4)
        b = bpy.data.objects['skin'].data.attributes['beard'].data; x = np.empty(len(b), np.float32); b.foreach_get('value', x); x = 1.45 * x; bf = os.path.join(L.D, 'P', 'anim', 'beard.npz')
        if os.path.exists(bf):      # and none beside the chin, where hairs were added
            z = np.load(bf); me = bpy.data.objects['skin'].data; co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3); m = np.nonzero((np.abs(co[:, 0]) < 0.06) & (co[:, 2] > 0.57) & (co[:, 2] < 0.67))[0]; near = np.array([((z['at'] - p) ** 2).sum(1).argmin() for p in co[m]]); x[m] = np.maximum(x[m], 0.95 * z['patch'][near])
        b.foreach_set('value', np.clip(x, 0, 1)); r = bpy.data.objects['beard'].data.attributes['radius'].data; x = np.empty(len(r), np.float32); r.foreach_get('value', x); r.foreach_set('value', 1.22 * x)      # no skin shining through his beard
        self.sc = np.load(os.path.join(path, 'scene.npz')); self.stage()

    def stage(self):
        s = self.sc; fl = float(s['floor']); hf = 1.274; y, z = [], []; x0, y0 = s['root'][-1][:2]
        for t in np.linspace(0, 1, 24):
            y.append(hf * 2.3 + math.sin(t * math.pi / 2) * hf * 0.9); z.append(fl + (1 - math.cos(t * math.pi / 2)) * hf * 0.9)
        y, z = [-6 * hf] + y + [hf * 3.2], [fl] + z + [fl + 6 * hf]; a = np.array([[(x, yy, zz) for x in (-9 * hf, 9 * hf)] for yy, zz in zip(y, z)]).reshape(-1, 3); n = L.Nodes('sweep'); L.mesh('sweep', a, np.array([[2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2] for i in range(len(y) - 1)]), n.surface(n.node('BsdfPrincipled', {'Base Color': (0.105, 0.052, 0.235), 'Roughness': 0.8}).outputs[0]))
        before = set(bpy.data.objects); L.lights(arg('--light', 'film'), (0, 0, fl + 0.62 * hf), hf * 1.15); self.lamps = [(o, o.matrix_world.copy()) for o in set(bpy.data.objects) - before]; bpy.context.view_layer.update(); self.lamps = [(o, o.matrix_world.copy()) for o, _ in self.lamps]
        k = np.exp(-0.5 * (np.arange(-60, 61) / 20.0) ** 2); k /= k.sum(); r = np.pad(s['root'][:, :2], ((60, 60), (0, 0)), mode='edge'); self.follow = np.stack([np.convolve(r[:, c], k, 'valid') for c in range(2)], 1)      # the lamps go with him, slower than he does
        cam = L.link(bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))); bpy.context.scene.camera = cam; cam.data.sensor_fit = 'VERTICAL'; cam.data.sensor_height = 24; cam.data.clip_start = 0.01; cam.data.lens = float(np.ravel(s['lens'])[0]); self.cam = cam

    def at(self, f):
        surf = np.concatenate([self.soft[n][f] for n in self.info['surf']]).astype(np.float32)
        for n, x in self.soft.items():
            me = bpy.data.objects[n].data; me.vertices.foreach_set('co', np.asarray(x[f], np.float32).ravel()); me.update()
        for n, (t, u, l) in self.ties.items():
            a, b, c = surf[t[:, 0]], surf[t[:, 1]], surf[t[:, 2]]; e = unit(b - a); m = unit(np.cross(e, c - a)); R = np.stack([e, np.cross(m, e), m], -1); p = (a * u[:, :1] + b * u[:, 1:2] + c * u[:, 2:])[:, None] + np.einsum('sij,skj->ski', R, l); d = bpy.data.objects[n].data; p = p.astype(np.float32).ravel()
            if bpy.data.objects[n].type == 'CURVES':
                d.position_data.foreach_set('vector', p); d.update_tag()
            else:
                d.vertices.foreach_set('co', p); d.update()
        for n, M in self.move.items():
            bpy.data.objects[n].matrix_world = Matrix(M[f].tolist())
        g = Matrix.Translation(Vector((*self.follow[f], 0)))
        for o, m in self.lamps:
            o.matrix_world = g @ m
        c, a = Vector(self.sc['cam'][f].tolist()), Vector(self.sc['cam_at'][f].tolist()); self.cam.location = c; self.cam.rotation_euler = (a - c).to_track_quat('-Z', 'Y').to_euler(); bpy.context.view_layer.update()


def main():
    t0 = time.time(); act = Act(os.path.abspath(A[0])); out = os.path.abspath(A[1]); os.makedirs(out, exist_ok=True); F = act.info['frames']; fr = [int(x) for x in arg('--frames', '').split(',') if x] or list(range(int(arg('--range', f'1-{F}').split('-')[0]), int(arg('--range', f'1-{F}').split('-')[1]) + 1)); L.cycles(dict(samples=arg('--samples', 96), res=arg('--res', 'x'.join(str(x) for x in act.sc['size'])))); sc = bpy.context.scene; sc.render.use_persistent_data = '--fresh' not in A; sc.render.image_settings.file_format = 'PNG'; print(f'LOADED {time.time() - t0:.1f}s', flush=True)
    if '--crop' in A:      # part of the picture, larger: x0,y0,x1,y1 of the frame from its top left, times
        x0, y0, x1, y1, k = (float(x) for x in arg('--crop', '').split(',')); r = sc.render; r.use_border = r.use_crop_to_border = True; r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = x0, x1, 1 - y1, 1 - y0; r.resolution_percentage = int(100 * k)
    for f in fr:
        path = os.path.join(out, f'f_{f:04d}.png')
        if '--skip' in A and os.path.exists(path):
            continue
        t1 = time.time(); act.at(f - 1); t2 = time.time(); sc.render.filepath = path; bpy.ops.render.render(write_still=True); print(f'FRAME {f} pose {t2 - t1:.1f}s render {time.time() - t2:.1f}s', flush=True)


if __name__ == '__main__':
    main()
