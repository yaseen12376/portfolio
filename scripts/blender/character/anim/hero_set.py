"""The Hero's room, built in layers, and its three passes.

He stands on a round plinth in a dark hall. From far to near: a glowing wall, two rings of tall fins with haze between them, two sheets of
glass with a drawing etched in them, him, and in front of him a third sheet and a camera on a pole. The page puts its own words between
the room and him, so each pass is a picture of its own:

  set     the room, with his shadow and his reflection in it, but not him
  him     him and the plinth he stands on (so the room can move behind them), on nothing
  front   what stands between him and us, on nothing

  blender -b --factory-startup --python hero_set.py -- <act>_wear <out dir> [--pass set,him,front] [--frames 1,60 | --range 1-180] [--res 1600x900]
          [--samples 64] [--skip 1] [--part arm | rest]

--part draws his right forearm and hand alone, or him without them (forearm.py says where they begin). What is left out still shades the rest.

The act's scene may say, per frame: lights (left, right, him, near: 0..1), blur (1: a wide open lens), watch (the near camera is there),
turn (the room turned about him instead of our camera going round: for single poses, which are drawn from in front).
Angles on the floor are the camera's: 0 is in front of the plinth (-y), + goes round to his left (+x)."""
import json
import math
import os
import sys
import time

import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import render_act as RA
from pose_render import tube, turned
from render_act import A, L, arg

ETCH = os.path.join(L.D, 'P', 'anim', 'etch')
VIOLET, TEAL, MINT, WARM = (0.36, 0.17, 0.95), (0.06, 0.42, 0.62), (0.10, 0.95, 0.62), (1.0, 0.72, 0.50)
PLINTH = 0.66
PANES = dict(near=dict(at=-69, r=1.34, w=0.74, h=1.80, face=-52), right=dict(at=146, r=2.35, w=0.82, h=1.86, face=-20, draw='points'), left=dict(at=217, r=2.75, w=0.86, h=1.98, face=20, draw='depth'))
ease = lambda a, b, x: (lambda u: u * u * (3 - 2 * u))(min(max((x - a) / (b - a), 0.0), 1.0))


def spot(a, r=1.0):
    a = math.radians(a); return Vector((math.sin(a) * r, -math.cos(a) * r, 0))


def box(w, d, h, bevel=0.0):
    """A box standing on the floor, its corners rounded."""
    import bmesh
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((0, 0, h / 2)) @ Matrix.Diagonal((w, d, h, 1)))
    if bevel:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=3, profile=0.5, affect='EDGES')
    me = bpy.data.meshes.new('box'); bm.to_mesh(me); bm.free(); return me


class Room:
    def __init__(self, floor, turn=0.0):
        self.fl, self.set, self.front, self.wake = floor, [], [], {}; self.root = L.link(bpy.data.objects.new('room', None)); self.root.location = (0, 0, floor); self.root.rotation_euler = (0, 0, math.radians(turn)); os.path.isdir(ETCH) or os.makedirs(ETCH)
        self.hall(); self.glass(); self.lamps(); self.watcher(); bpy.context.view_layer.update()

    def put(self, ob, group, at=(0, 0, 0), yaw=0.0, mat=None):
        if mat and not ob.data.materials:
            ob.data.materials.append(mat)
        ob.parent = self.root; ob.location = at; ob.rotation_euler = (0, 0, math.radians(yaw)); group.append(ob); return ob

    # ---- the far layers
    def hazy(self, name, color, rough, clear, thick, bump=0.0, spec=0.5):
        """A plain surface that fades into lit haze with its distance from the lens: what sets one ring of fins off from the next."""
        n = L.Nodes(name); z = n.node('CameraData').outputs['View Distance']; far = n.math('SUBTRACT', 1.0, n.math('EXPONENT', n.math('DIVIDE', n.math('MULTIPLY', n.math('MAXIMUM', n.math('SUBTRACT', z, clear), 0.0), -1.0), thick)))
        co = n.node('TexCoord').outputs['Object']; b = n.node('BsdfPrincipled', {'Base Color': color, 'Roughness': n.ramp(n.noise(co, 5.0, 5), 0.3, 0.7, rough * 0.8, min(rough * 1.2, 1)), 'Specular IOR Level': spec})
        geo = n.node('NewGeometry').outputs['Position']; h = n.node('SeparateXYZ', {0: geo}).outputs['Z']; low = n.ramp(h, self.fl, self.fl + 3.4); e = n.node('Emission', {'Color': n.mix(low, (0.060, 0.026, 0.160), (0.008, 0.005, 0.034)), 'Strength': 1.0}); self.haze = getattr(self, 'haze', []) + [e]
        return n.surface(n.node('MixShader', {0: far, 1: b.outputs[0], 2: e.outputs[0]}).outputs[0])

    def hall(self):
        fin, pave = self.hazy('fin', (0.060, 0.046, 0.105), 0.62, 3.4, 5.2), self.hazy('pave', (0.034, 0.026, 0.060), 0.30, 3.2, 7.5)
        a = np.linspace(0, 2 * np.pi, 129)[:-1]; ring = lambda r, z: np.stack([r * np.sin(a), -r * np.cos(a), 0 * a + z], 1); k = np.arange(128); rim = lambda i: np.stack([k + 128 * i, (k + 1) % 128 + 128 * i, (k + 1) % 128 + 128 * (i + 1), k + 128 * (i + 1)], 1)
        look = os.environ.get('HALL')      # (what columns and floor are made of: hall.py; the scripts that draw a room choose it, those that draw him leave it bare)
        if look:
            import hall; hall.build(self, look)
        else:
            o = L.mesh('pave', np.concatenate([ring(0.01, -0.10), ring(8.5, -0.10)]), rim(0)[:, ::-1], pave); self.put(o, self.set)
        n = L.Nodes('plinth'); co = n.node('TexCoord').outputs['Object']; top = n.surface(n.node('BsdfPrincipled', {'Base Color': (0.105, 0.072, 0.185), 'Roughness': n.ramp(n.noise(co, 9.0, 6), 0.3, 0.7, 0.24, 0.38), 'Coat Weight': 0.3, 'Coat Roughness': 0.12}).outputs[0]); R = PLINTH
        o = L.mesh('plinth', np.concatenate([ring(0.0001, 0), ring(R - 0.014, 0), ring(R - 0.004, -0.003), ring(R, -0.012), ring(R, -0.050), ring(R - 0.03, -0.056)]), np.concatenate([rim(i) for i in range(5)])[:, ::-1], top); self.put(o, self.set)
        n = L.Nodes('lip'); self.lip = n.node('Emission', {'Color': (0.36, 0.13, 1.0), 'Strength': 1.5}); o = L.mesh('lip', np.concatenate([ring(R - 0.035, -0.057), ring(R - 0.035, -0.099)]), rim(0)[:, ::-1], n.surface(self.lip.outputs[0])); self.put(o, self.set)      # a line of light under its edge: it floats
        for r, step, w, d, off in () if look else ((3.5, 15.0, 0.30, 0.52, 4.0), (5.3, 10.0, 0.30, 0.50, 0.0)):
            me = box(w, d, 6.0, 0.012); me.materials.append(fin)
            for phi in np.arange(20 + off, 262, step):
                self.put(bpy.data.objects.new('fin', me), self.set, spot(phi, r) + Vector((0, 0, -0.10)), phi); L.link(self.set[-1])
        n = L.Nodes('line'); z = n.node('SeparateXYZ', {0: n.node('TexCoord').outputs['Object']}).outputs['Z']; line = n.surface(n.node('Emission', {'Color': (0.50, 0.24, 1.0), 'Strength': n.math('MULTIPLY', n.ramp(z, 3.4, 0.2), 5.0)}).outputs[0])
        for phi, r, sd in ((69, 3.24, 1), (99, 3.24, 1), (149, 5.05, 1), (159, 3.24, -1), (204, 3.24, 1), (219, 5.05, -1)):
            v, f = tube([(0, 0, 0), (0, 0, 1.2), (0, 0, 2.4), (0, 0, 3.6)], 0.0055, 8); o = L.mesh('line', v, np.array([x for x in f if len(x) == 4]), line); self.put(o, self.set, spot(phi + sd * math.degrees(0.158 / r), r))
        # the wall behind it all: brightest low down, and where he stands against it
        n = L.Nodes('glow'); co = n.node('TexCoord').outputs['Object']; s = n.node('SeparateXYZ', {0: co}); az = n.node('Math', {0: s.outputs['X'], 1: n.math('MULTIPLY', s.outputs['Y'], -1.0)}, operation='ARCTAN2').outputs[0]; az = n.math('MODULO', n.math('ADD', az, 2 * math.pi), 2 * math.pi)
        pool = n.math('MAXIMUM', n.ramp(n.math('ABSOLUTE', n.math('SUBTRACT', az, math.radians(90))), 0.50, 0.0), n.ramp(n.math('ABSOLUTE', n.math('SUBTRACT', az, math.radians(181))), 0.60, 0.0)); up = n.ramp(s.outputs['Z'], 4.6, -0.2)
        col = n.mix(up, (0.006, 0.004, 0.030), n.mix(pool, (0.022, 0.011, 0.085), (0.235, 0.070, 0.520))); self.glow = n.node('Emission', {'Color': col, 'Strength': 1.15}); b = np.radians(np.linspace(0, 280, 121)); w = lambda z: np.stack([8.0 * np.sin(b), -8.0 * np.cos(b), 0 * b + z], 1); i = np.arange(120)
        o = L.mesh('wall', np.concatenate([w(-0.1), w(7.0)]), np.stack([i, i + 1, i + 122, i + 121], 1), n.surface(self.glow.outputs[0])); self.put(o, self.set)

    # ---- sheets of glass, lit from their foot: whatever is etched in them glows
    def glass(self):
        clear = L.Nodes('clear'); fr = clear.node('LayerWeight', {'Blend': 0.24}).outputs['Fresnel']; clear = clear.surface(clear.node('MixShader', {0: clear.math('MULTIPLY', fr, 0.75), 1: clear.node('BsdfTransparent', {'Color': (0.93, 0.95, 0.99)}).outputs[0], 2: clear.node('BsdfGlossy', {'Color': (1, 1, 1), 'Roughness': 0.03}).outputs[0]}).outputs[0])
        metal = L.Nodes('foot'); metal = metal.surface(metal.node('BsdfPrincipled', {'Base Color': (0.05, 0.045, 0.07), 'Roughness': 0.32, 'Metallic': 0.9}).outputs[0])
        for name, p in PANES.items():
            g = self.front if name == 'near' else self.set; w, h = p['w'], p['h']; at = spot(p['at'], p['r']) + Vector((0, 0, -0.10)); yaw = p['face']; low = name == 'near'
            o = L.link(bpy.data.objects.new('pane', box(w, 0.018, h, 0.003))); self.put(o, g, at + Vector((0, 0, 0.05)), yaw, clear); o.visible_shadow = False
            o = L.link(bpy.data.objects.new('foot', box(w + 0.05, 0.10, 0.055, 0.006))); self.put(o, g, at, yaw, metal)
            n = L.Nodes('edge.' + name); z = n.node('SeparateXYZ', {0: n.node('TexCoord').outputs['Object']}).outputs['Z']; e = n.node('Emission', {'Color': MINT if low else (0.62, 0.50, 1.0), 'Strength': 0.0}); fade = n.ramp(z, 0.0, h * 1.25, 1.0, 0.25, False); m = n.math('MULTIPLY', fade, 1.0); e2 = n.node('MixShader', {0: m, 1: n.node('BsdfTransparent').outputs[0], 2: e.outputs[0]}); mat = n.surface(e2.outputs[0])
            q = [(-w / 2, 0, 0), (-w / 2, 0, h), (w / 2, 0, h), (w / 2, 0, 0)]; f = tube(q[:1] * 1 + [q[0], q[1]], 0.0042, 8)[0:2]; lines = [tube(np.linspace(q[i], q[i + 1], 6), 0.0040, 8) for i in range(3)]; v = np.concatenate([x[0] for x in lines]); fs = []; k = 0
            for x in lines:
                fs += [[j + k for j in y] for y in x[1] if len(y) == 4]; k += len(x[0])
            o = L.mesh('edge', v, np.array(fs), mat); self.put(o, g, at + Vector((0, 0, 0.05)), yaw); o.visible_shadow = False; self.wake[name] = [(e, 3.4)]
            if p.get('draw') and os.path.exists(os.path.join(ETCH, p['draw'] + '.png')):
                n = L.Nodes('etch.' + name); im = n.nt.nodes.new('ShaderNodeTexImage'); im.image = bpy.data.images.load(os.path.join(ETCH, p['draw'] + '.png')); im.image.colorspace_settings.name = 'Non-Color'; im.extension = 'CLIP'; e = n.node('Emission', {'Color': MINT, 'Strength': 0.0}); frost = n.node('BsdfDiffuse', {'Color': (0.75, 0.72, 0.9)}); lit = n.node('AddShader', {0: e.outputs[0], 1: frost.outputs[0]})
                mat = n.surface(n.node('MixShader', {0: im.outputs[0], 1: n.node('BsdfTransparent').outputs[0], 2: lit.outputs[0]}).outputs[0]); hh = h * 0.93; ww = min(w * 0.96, hh / 2); me = bpy.data.meshes.new('etch'); me.from_pydata([(-ww / 2, 0, 0), (ww / 2, 0, 0), (ww / 2, 0, hh), (-ww / 2, 0, hh)], [], [(0, 1, 2, 3)]); uv = me.uv_layers.new(); uv.data.foreach_set('uv', [0, 0, 1, 0, 1, 1, 0, 1])
                o = L.link(bpy.data.objects.new('etch', me)); me.materials.append(mat); self.put(o, g, at + Vector((0, 0, 0.055)) + spot(yaw, 0.0095), yaw); o.visible_shadow = False; self.wake[name].append((e, 2.6))

    # ---- three lights: one for each sheet behind him, the last for him
    def lamps(self):
        self.beams = {}; hang = 3.25
        for name, col, aim, power, wide in (('left', VIOLET, spot(217, 2.75), 260, 0.42), ('right', TEAL, spot(146, 2.35), 220, 0.42), ('him', (0.80, 0.70, 1.0), Vector((0.0, 0.0, 0.0)), 330, 0.42)):
            top = aim + Vector((0.05 if name == 'him' else 0, 0.62 if name == 'him' else 0.30, hang)); ld = bpy.data.lights.new('beam.' + name, 'SPOT'); ld.spot_size = wide; ld.spot_blend = 0.55; ld.color = col; ld.energy = 0; ld.shadow_soft_size = 0.05; o = L.link(bpy.data.objects.new('beam.' + name, ld)); d = aim - top; o.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler(); q = o.rotation_euler.copy(); self.put(o, []); o.location = top; o.rotation_euler = q
            ln = d.length * 1.01; r1 = math.tan(wide / 2) * ln; v, f = turned([(0.035, 0.0), (r1, -ln)], 96); n = L.Nodes('shaft.' + name); z = n.node('SeparateXYZ', {0: n.node('TexCoord').outputs['Object']}).outputs['Z']; face = n.math('SUBTRACT', 1.0, n.node('LayerWeight', {'Blend': 0.5}).outputs['Facing']); soft = n.math('POWER', face, 2.6); down = n.math('POWER', n.ramp(z, -ln, 0.0, 0.0, 1.0, False), 1.5)
            e = n.node('Emission', {'Color': col, 'Strength': 0.0}); m = n.surface(n.node('AddShader', {0: n.node('BsdfTransparent').outputs[0], 1: e.outputs[0]}).outputs[0]); s = n.math('MULTIPLY', n.math('MULTIPLY', soft, down), 0.0); n.nt.links.new(s, e.inputs['Strength']); c = L.mesh('shaft', v, np.array(f), m); self.put(c, self.set); c.location = top; c.rotation_euler = q; c.visible_shadow = c.visible_diffuse = c.visible_glossy = False
            self.beams[name] = (ld, power, s.node.inputs[1], 0.62 if name != 'him' else 0.22)

    # ---- the camera that watches him, close to our lens: the nearest layer
    def watcher(self):
        n = L.Nodes('shell'); shell = n.surface(n.node('BsdfPrincipled', {'Base Color': (0.050, 0.044, 0.070), 'Roughness': 0.36, 'Coat Weight': 0.4}).outputs[0]); n = L.Nodes('eye'); eye = n.surface(n.node('BsdfPrincipled', {'Base Color': (0.004, 0.004, 0.010), 'Roughness': 0.04, 'Coat Weight': 1.0}).outputs[0]); n = L.Nodes('led'); led = n.surface(n.node('Emission', {'Color': (1.0, 0.06, 0.03), 'Strength': 9.0}).outputs[0])
        at = Vector((0.418, -2.0, 1.122)); to = Vector((0, 0, 0.98)) - at; q = to.to_track_quat('Z', 'Y').to_euler()
        for v, f, m in ((*turned([(0.0005, -0.085), (0.030, -0.085), (0.036, -0.079), (0.037, 0.060), (0.034, 0.066), (0.029, 0.066), (0.029, 0.056), (0.0005, 0.056)]), shell), (*turned([(0.0005, 0.0605), (0.012, 0.0600), (0.021, 0.0575), (0.024, 0.056)]), eye), (*turned([(0.0005, -0.0875), (0.0022, -0.0870), (0.0024, -0.0850)], 12), led)):
            o = L.mesh('watcher', v, np.array(f), m); self.put(o, self.front); o.location = at + (to.normalized().cross(Vector((0, 0, 1))) * 0.0160 if m is led else Vector((0, 0, 0))); o.rotation_euler = q
        self.watch = self.front[-3:]
        v, f = tube([at + Vector((0, 0, 0.030)) - to.normalized() * 0.03, at + Vector((0, 0, 0.11)) - to.normalized() * 0.035, at + Vector((0, 0, 1.6)) - to.normalized() * 0.035], 0.0095, 16); o = L.mesh('pole', v, np.array([x for x in f if len(x) == 4]), shell); self.watch.append(self.put(o, self.front))

    def aim(self, turn):
        self.root.rotation_euler = (0, 0, math.radians(turn)); bpy.context.view_layer.update()

    def light(self, left=0.0, right=0.0, him=0.0, near=0.35):
        """How far each light is on, 0..1."""
        for k, x in (('left', left), ('right', right), ('him', him)):
            ld, p, s, g = self.beams[k]; ld.energy = p * x; s.default_value = g * x
        for k, x in (('left', left), ('right', right), ('near', near)):
            for e, s in self.wake[k]:
                e.inputs['Strength'].default_value = s * (0.035 + 0.965 * x)


class Part:
    """His right forearm and hand ('arm'), or all but them ('rest'): the other is not seen, but it is there for the light."""
    def __init__(self, path, which):
        self.arm = which == 'arm'; assert which in ('arm', 'rest'), which; T = np.load(os.path.join(path, 'forearm.npz')); self.split = [n for n in T.files if n not in ('handR', 'cuff1')]; self.whole = {'handR', 'cuff1'}; h = np.load(os.path.join(path, 'handR.npy'), mmap_mode='r')[0]
        for o in bpy.data.objects:
            if o.name.split('.')[0] == 'nail' and np.sqrt(((h - np.array(o.matrix_world @ (sum((Vector(c) for c in o.bound_box), Vector()) / 8))) ** 2).sum(1)).min() < 0.02:
                self.whole.add(o.name)
        for n in self.split:
            o = bpy.data.objects[n]; t = T[n]; k = len(o.data.points) // len(t) if o.type == 'CURVES' else len(o.data.vertices) // len(t); a = o.data.attributes.new('forearm', 'FLOAT', 'POINT'); a.data.foreach_set('value', np.repeat(t, k).astype(np.float32)); assert len(a.data) == k * len(t), n
            for s in o.material_slots:
                s.material = self.cut(s.material)
        print('PART', which, sorted(self.whole), self.split, flush=True)

    def cut(self, m):
        m = m.copy(); nt = m.node_tree; out = next(x for x in nt.nodes if x.type == 'OUTPUT_MATERIAL' and x.is_active_output); was = out.inputs['Surface'].links[0].from_socket; at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_name = 'forearm'; r = nt.nodes.new('ShaderNodeMapRange'); r.interpolation_type = 'SMOOTHSTEP'; nt.links.new(at.outputs['Fac'], r.inputs['Value'])
        for k, v in zip(('From Min', 'From Max', 'To Min', 'To Max'), (0.10, 0.18, 1.0, 0.0) if self.arm else (0.20, 0.24, 0.0, 1.0)):      # (both are there in between)
            r.inputs[k].default_value = v
        lp = nt.nodes.new('ShaderNodeLightPath'); x = nt.nodes.new('ShaderNodeMath'); x.operation = 'MULTIPLY'; nt.links.new(lp.outputs['Is Camera Ray'], x.inputs[0]); nt.links.new(r.outputs[0], x.inputs[1]); mix, clear = nt.nodes.new('ShaderNodeMixShader'), nt.nodes.new('ShaderNodeBsdfTransparent'); nt.links.new(x.outputs[0], mix.inputs[0]); nt.links.new(was, mix.inputs[1]); nt.links.new(clear.outputs[0], mix.inputs[2]); nt.links.new(mix.outputs[0], out.inputs['Surface']); return m

    def seen(self, o):
        return o.name in self.split or (o.name in self.whole) == self.arm


def main():
    t0 = time.time(); act = RA.Act(os.path.abspath(A[0])); out = os.path.abspath(A[1]); sc = bpy.context.scene; s = act.sc; F = act.info['frames']; bpy.data.objects['sweep'].hide_render = True; passes = arg('--pass', 'set,him,front').split(','); frames = [int(x) for x in arg('--frames', '').split(',') if x] or list(range(*(lambda a, b: (a, b + 1))(*map(int, arg('--range', f'1-{F}').split('-')))))
    if passes == ['set']:      # the room is walnut, and he is lit by the bare hall, as everywhere (hall.py): so the two are drawn apart
        os.environ.setdefault('HALL', 'walnut')
    else:
        assert not os.environ.get('HALL'), 'the room alone (--pass set), then him (--pass him,front) without HALL'
    his = [o for o in bpy.data.objects if o.type in ('MESH', 'CURVES') and o.name != 'sweep']; room = Room(float(s['floor']), -float(arg('--turn', 0))); many = int(arg('--samples', 64)); L.cycles(dict(samples=many, res=arg('--res', '1600x900'))); r = sc.render; r.use_persistent_data = False; r.image_settings.file_format = 'PNG'
    assert 'lights' in s or '--still' in A, 'the scene has no lights: run scene_extra.py on the act first (or say --still for a test picture)'
    still = [float(x) for x in arg('--still', '0,0,0').split(',')]; film = {o.name: o.data.energy for o, _ in act.lamps if o.type == 'LIGHT'}; cam = act.cam.data; cam.dof.use_dof = True
    # the lights that model him: at full strength on him, a sixth of it on the plinth
    on, base = bpy.data.collections.new('on him'), bpy.data.collections.new('on the plinth'); [on.objects.link(o) for o in his]; [base.objects.link(o) for o in room.set if o.name.split('.')[0] == 'plinth']; weak = []; lamps = [(o, m) for o, m in act.lamps if o.type == 'LIGHT']
    for o, m in lamps:
        c = L.link(o.copy()); c.data = o.data.copy(); c.data.energy *= 0.16; c.light_linking.receiver_collection = base; c.visible_camera = False; weak.append(c); act.lamps.append((c, m)); o.light_linking.receiver_collection = on
    if '--border' in A:      # only this part of the picture (left, top, right, bottom: 0..1)
        x0, y0, x1, y1 = map(float, arg('--border', '').split(',')); r.use_border = r.use_crop_to_border = True; r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = x0, x1, 1 - y1, 1 - y0
    part = None
    print(f'LOADED {time.time() - t0:.1f}s', flush=True)
    for f in frames:
        act.at(f - 1); L3 = s['lights'][f - 1] if 'lights' in s else still; room.light(*L3); 'turn' in s and room.aim(float(s['turn'][f - 1])); blur = float(s['blur'][f - 1]) if 'blur' in s else 1.0; act.cam.data.lens = float(np.ravel(s['lens'])[min(f - 1, np.size(s['lens']) - 1)]); hd = Vector(np.asarray(s['head'][f - 1], float).tolist()) if 'head' in s else Vector((*np.asarray(s['root'][f - 1][:2], float).tolist(), float(s['floor']) + 0.95)); cam.dof.focus_distance = max((act.cam.matrix_world.translation - hd).length, 0.2)
        if '--part' in A and part is None:
            part = Part(os.path.abspath(A[0]), arg('--part', '')); sc.cycles.transparent_max_bounces = 256      # (the wool's loose fibres lie many deep along his outline)
        for p in passes:
            path = os.path.join(out, p, f'f_{f:04d}.png')
            if '--skip' in A and os.path.exists(path):
                continue
            os.makedirs(os.path.dirname(path), exist_ok=True); t1 = time.time(); r.film_transparent = p != 'set'; r.image_settings.color_mode = 'RGBA' if p != 'set' else 'RGB'; cam.dof.aperture_fstop = 22.0 if p == 'him' else 0.26 / max(blur, 0.02) * (1.0 if p == 'set' else 4.0 if blur > 0.3 else 1.6)
            for o in his:
                o.visible_camera = p == 'him' and (part is None or part.seen(o)); o.hide_render = p == 'front'
            for o in weak:
                o.hide_render = p != 'him'
            for o in room.set:
                o.hide_render = p == 'front' or (p == 'him' and o.name.split('.')[0] not in ('plinth', 'lip', 'shaft')); o.visible_camera = p == ('him' if o.name.split('.')[0] in ('plinth', 'lip') else 'set') and not (part and part.arm)
            for o in room.front:
                o.hide_render = p == 'him' or (o in room.watch and 'watch' in s and not s['watch'][f - 1]); o.visible_camera = p == 'front'
            for o, _ in lamps:
                if o.type == 'LIGHT':      # the lights that model him stay off the room, and out of the near glass
                    o.visible_glossy = p == 'him' and o.name.split('.')[0] != 'fill'
                    o.data.energy = film[o.name] * (0.16 if p == 'set' else 0.94 + 0.20 * float(L3[2])); o.light_linking.receiver_collection = on if p == 'him' else None
            r.resolution_percentage = int(100 * float(arg('--soft', 1.0))) if p == 'set' else 100; sc.cycles.samples = many * 4 if p == 'front' else many; r.filepath = path; bpy.ops.render.render(write_still=True); print(f'FRAME {f} {p} {time.time() - t1:.1f}s', flush=True)


if __name__ == '__main__':
    main()
