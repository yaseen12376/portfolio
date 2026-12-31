"""What the hall is made of: columns with ribs that catch the light, and a polished floor with thin lines of brass in it.

  walnut, as chosen on 2026-12-29, wherever a room is drawn (about_room.py, case_room.py, work_room.py, hero_set.py --pass set); before them: HALL=stone for the other one, HALL= for the bare hall it was

For the rooms' pictures only, not for his: he is lit by the hall as it was, everywhere, and must stay the same from one picture to the next.

The columns were seen against a lit wall and had no light on them, so nothing of what they are made of could show. Now each has a lamp at its foot, close to its
face, that shines up along it: ribs, grain and joints are drawn by that light alone. They keep their places and their size, and the names hero_set.py gives them."""
import math

import bpy
import numpy as np
from mathutils import Vector

KIND = dict(
    stone=dict(ribs=0.058, sink=0.021, foot=0.055, lamp=(0.70, 0.54, 1.0), power=7.5, far=0.8, brass=(0.86, 0.60, 0.30)),
    walnut=dict(ribs=0.050, sink=0.026, foot=0.055, lamp=(1.0, 0.76, 0.56), power=6.5, far=0.8, brass=(0.86, 0.60, 0.30)))


def outline(w, d, look, kind):
    """Once round a column, seen from above, with its ribs: (x, y), anticlockwise."""
    out = []; p, sink = look['ribs'], look['sink']
    for a, b, nx, ny in ((w, d, 0, -1), (d, w, 1, 0), (w, d, 0, 1), (d, w, -1, 0)):      # each face: how wide, how far off the middle, which way it looks
        n = max(2, round((a - 0.03) / p)); q = (a - 0.03) / n; tx, ty = -ny, nx
        for i in range(n):
            s0 = -a / 2 + 0.015 + i * q
            if kind == 'stone':      # a hollow between two narrow flats
                u = np.linspace(0, 1, 11); prof = [(0.09, 0.0)] + [(0.09 + 0.82 * x, math.sin(math.pi * x) ** 0.75 * sink) for x in u[1:-1]] + [(0.91, 0.0)]
            else:      # a slat with rounded corners, and a deep joint
                r = 0.10; prof = [(0.0, sink), (0.10, sink), (0.10, r * q), (0.10 + 0.3 * r, 0.3 * r * q), (0.10 + r, 0.0), (0.90 - r, 0.0), (0.90 - 0.3 * r, 0.3 * r * q), (0.90, r * q), (0.90, sink), (1.0, sink)]
            for x, z in prof:
                s = s0 + x * q; o = b / 2 - z; out.append((tx * s + nx * o, ty * s + ny * o))
    return np.array(out)


def column(L, w, d, h, look, kind):
    """The column, standing on the floor: a plain foot, a joint in the shadow, and the ribs from there up."""
    v, f = [], []

    def tower(ring, z0, z1, cap):
        k, n = len(v), len(ring); v.extend([(*q, z0) for q in ring] + [(*q, z1) for q in ring]); f.extend([(k + i, k + (i + 1) % n, k + n + (i + 1) % n, k + n + i) for i in range(n)])
        if cap:
            f.append(tuple(range(k + n, k + 2 * n)))
    rect = lambda a, b, c=0.006: np.array([(-a / 2 + c, -b / 2), (a / 2 - c, -b / 2), (a / 2, -b / 2 + c), (a / 2, b / 2 - c), (a / 2 - c, b / 2), (-a / 2 + c, b / 2), (-a / 2, b / 2 - c), (-a / 2, -b / 2 + c)])
    tower(rect(w + 0.030, d + 0.030), 0.0, look['foot'], True); tower(rect(w - 0.03, d - 0.03), look['foot'], look['foot'] + 0.016, False); tower(outline(w, d, look, kind), look['foot'] + 0.016, h, True)
    me = bpy.data.meshes.new('fin'); me.from_pydata(v, [], f); me.polygons.foreach_set('use_smooth', [True] * len(f)); me.set_sharp_from_angle(angle=0.70); me.update(); return me


def haze(room, n, sh, clear, thick):
    """A surface that fades into lit haze with its distance from the lens, as hero_set.Room.hazy does it."""
    z = n.node('CameraData').outputs['View Distance']; far = n.math('SUBTRACT', 1.0, n.math('EXPONENT', n.math('DIVIDE', n.math('MULTIPLY', n.math('MAXIMUM', n.math('SUBTRACT', z, clear), 0.0), -1.0), thick)))
    h = n.node('SeparateXYZ', {0: n.node('NewGeometry').outputs['Position']}).outputs['Z']; low = n.ramp(h, room.fl, room.fl + 3.4); e = n.node('Emission', {'Color': n.mix(low, (0.060, 0.026, 0.160), (0.008, 0.005, 0.034)), 'Strength': 1.0}); room.haze = getattr(room, 'haze', []) + [e]
    return n.surface(n.node('MixShader', {0: far, 1: sh, 2: e.outputs[0]}).outputs[0])


def stretched(n, co, k):
    return n.node('VectorMath', {0: co, 1: k}, operation='MULTIPLY').outputs[0]


def own(n, co):
    """Each column is cut from another place of the block."""
    r = n.node('ObjectInfo').outputs['Random']; return n.node('VectorMath', {0: co, 1: n.node('CombineXYZ', {0: n.math('MULTIPLY', r, 31.0), 1: n.math('MULTIPLY', r, 17.0), 2: n.math('MULTIPLY', r, 53.0)}).outputs[0]}, operation='ADD').outputs[0]


def stone(L, room):
    n = L.Nodes('fin'); co = own(n, n.node('TexCoord').outputs['Object']); warp = n.node('TexNoise', {'Vector': co, 'Scale': 1.3, 'Detail': 5.0}).outputs['Color']; at = n.node('VectorMath', {0: co, 1: n.node('VectorMath', {0: warp, 'Scale': 0.7}, operation='SCALE').outputs[0]}, operation='ADD').outputs[0]
    bed = n.noise(stretched(n, at, (1.0, 1.0, 5.5)), 1.5, 7, 0.62); vein = n.ramp(n.math('ABSOLUTE', n.math('SUBTRACT', n.noise(at, 1.05, 4, 0.5), 0.5)), 0.020, 0.0); pit = n.noise(co, 95.0, 3, 0.6)
    c = n.mix(n.ramp(bed, 0.32, 0.70), (0.085, 0.070, 0.125), (0.205, 0.175, 0.270)); c = n.mix(n.math('MULTIPLY', vein, 0.45), c, (0.42, 0.36, 0.52)); c = n.mix(n.ramp(pit, 0.40, 0.30, 0.0, 0.5), c, (0.04, 0.032, 0.06))
    b = n.node('BsdfPrincipled', {'Base Color': c, 'Roughness': n.ramp(bed, 0.3, 0.7, 0.62, 0.44), 'Specular IOR Level': 0.45, 'Normal': n.node('Bump', {'Height': n.math('ADD', n.math('MULTIPLY', pit, 0.7), bed), 'Strength': 0.5, 'Distance': 0.004}).outputs[0]}); return haze(room, n, b.outputs[0], 3.6, 7.0)


def walnut(L, room):
    n = L.Nodes('fin'); co = own(n, n.node('TexCoord').outputs['Object']); slow = n.noise(stretched(n, co, (2.0, 2.0, 0.35)), 1.0, 3, 0.5); cells = n.node('VectorMath', {0: stretched(n, co, (20.0, 20.0, 0.0)), 1: (0.5, 0.5, 0.0)}, operation='FLOOR').outputs[0]      # (a slat to a cell, about)
    each = n.node('TexWhiteNoise', {'Vector': cells}).outputs['Value']; at = n.node('VectorMath', {0: co, 1: n.node('CombineXYZ', {0: n.math('MULTIPLY', slow, 0.30), 1: n.math('MULTIPLY', slow, 0.22), 2: n.math('MULTIPLY', each, 9.0)}).outputs[0]}, operation='ADD').outputs[0]
    grain = n.noise(stretched(n, at, (34.0, 34.0, 1.1)), 1.0, 5, 0.65); pore = n.noise(stretched(n, at, (260.0, 260.0, 7.0)), 1.0, 2, 0.6)
    c = n.mix(n.ramp(grain, 0.34, 0.68), (0.050, 0.021, 0.013), (0.190, 0.092, 0.050)); c = n.mix(n.ramp(pore, 0.42, 0.30, 0.0, 0.55), c, (0.022, 0.010, 0.007)); c = n.mix(n.math('MULTIPLY', each, 0.45), c, (0.070, 0.030, 0.018))
    b = n.node('BsdfPrincipled', {'Base Color': c, 'Roughness': n.ramp(grain, 0.3, 0.7, 0.46, 0.34), 'Coat Weight': 0.18, 'Coat Roughness': 0.28, 'Normal': n.node('Bump', {'Height': n.math('ADD', n.math('MULTIPLY', grain, 0.6), pore), 'Strength': 0.35, 'Distance': 0.002}).outputs[0]}); return haze(room, n, b.outputs[0], 3.6, 7.0)


def floor(L, room, look, kind):
    """Dark marble, polished, with rings and spokes of brass let into it round where he stands."""
    n = L.Nodes('pave'); co = n.node('TexCoord').outputs['Object']; s = n.node('SeparateXYZ', {0: co}); r = n.node('VectorMath', {0: co}, operation='LENGTH').outputs['Value']
    az = n.math('DIVIDE', n.node('Math', {0: s.outputs['X'], 1: s.outputs['Y']}, operation='ARCTAN2').outputs[0], 2 * math.pi)
    rings = [1.55, 1.62, 3.02]; line = 0.0
    for q, wide in ((rings[0], 0.0075), (rings[1], 0.0035), (rings[2], 0.0075)):
        line = n.math('MAXIMUM', line, n.ramp(n.math('ABSOLUTE', n.math('SUBTRACT', r, q)), wide + 0.0015, wide))
    spoke = n.math('MULTIPLY', n.math('ABSOLUTE', n.math('SUBTRACT', n.math('FRACT', n.math('MULTIPLY_ADD', az, 12.0, 0.5)), 0.5)), n.math('MULTIPLY', r, 2 * math.pi / 12)); line = n.math('MAXIMUM', line, n.math('MULTIPLY', n.ramp(spoke, 0.0070, 0.0055), n.ramp(r, rings[1], rings[1] + 0.004)))
    # each slab between two spokes is another piece of the stone; inside the rings it is one round piece
    slab = n.node('TexWhiteNoise', {'Vector': n.node('CombineXYZ', {0: n.math('MULTIPLY', n.math('FLOOR', n.math('MULTIPLY_ADD', az, 12.0, 0.5)), n.math('GREATER_THAN', r, rings[0])), 1: n.math('ADD', n.math('GREATER_THAN', r, rings[0]), n.math('GREATER_THAN', r, rings[2]))}).outputs[0]}).outputs['Color']
    co = n.node('VectorMath', {0: co, 1: n.node('VectorMath', {0: slab, 'Scale': 23.0}, operation='SCALE').outputs[0]}, operation='ADD').outputs[0]; warp = n.node('TexNoise', {'Vector': co, 'Scale': 1.1, 'Detail': 6.0, 'Roughness': 0.6}).outputs['Color']; at = n.node('VectorMath', {0: co, 1: n.node('VectorMath', {0: warp, 'Scale': 1.1}, operation='SCALE').outputs[0]}, operation='ADD').outputs[0]
    v1 = n.ramp(n.math('ABSOLUTE', n.math('SUBTRACT', n.noise(at, 0.75, 3, 0.5), 0.5)), 0.010, 0.0); v2 = n.ramp(n.math('ABSOLUTE', n.math('SUBTRACT', n.noise(at, 2.1, 4, 0.55), 0.5)), 0.012, 0.0); cloud = n.noise(at, 0.9, 6, 0.6)
    c = n.mix(n.ramp(cloud, 0.35, 0.70), (0.012, 0.009, 0.024), (0.046, 0.036, 0.078)); c = n.mix(n.math('MULTIPLY', v2, 0.22), c, (0.24, 0.20, 0.33)); c = n.mix(n.math('MULTIPLY', v1, n.ramp(cloud, 0.30, 0.65, 0.15, 0.50)), c,      # (thin and quiet: under the lamp thick ones look like flames)
              (0.46, 0.40, 0.56) if kind == 'stone' else (0.46, 0.36, 0.30))
    wear = n.ramp(n.noise(co, 3.4, 6, 0.65), 0.35, 0.72, 0.055, 0.17); b = n.node('BsdfPrincipled', {'Base Color': n.mix(line, c, look['brass']), 'Roughness': n.math('ADD', wear, n.math('MULTIPLY', line, 0.12)), 'Metallic': line, 'Specular IOR Level': 0.5}); return haze(room, n, b.outputs[0], 3.4, 9.0)


def build(room, kind):
    """In hero_set.Room.hall's place, as far as columns and floor go."""
    import hero_set as H
    from render_act import L
    look = KIND[kind]; fin = dict(stone=stone, walnut=walnut)[kind](L, room); pave = floor(L, room, look, kind)
    a = np.linspace(0, 2 * np.pi, 129)[:-1]; ring = lambda r, z: np.stack([r * np.sin(a), -r * np.cos(a), 0 * a + z], 1); k = np.arange(128); o = L.mesh('pave', np.concatenate([ring(0.01, -0.10), ring(8.5, -0.10)]), np.stack([k, (k + 1) % 128, (k + 1) % 128 + 128, k + 128], 1)[:, ::-1], pave); room.put(o, room.set); ground = o
    for r, step, w, d, off, dim in ((3.5, 15.0, 0.30, 0.52, 4.0, 1.0), (5.3, 10.0, 0.30, 0.50, 0.0, look['far'])):
        me = column(L, w, d, 6.0, look, kind); me.materials.append(fin); ld = bpy.data.lights.new('wash', 'AREA'); ld.shape = 'RECTANGLE'; ld.size, ld.size_y = w * 0.9, 0.05; ld.spread = math.radians(112); ld.color = look['lamp']; ld.energy = look['power'] * dim
        for phi in np.arange(20 + off, 262, step):
            room.put(bpy.data.objects.new('fin', me), room.set, H.spot(phi, r) + Vector((0, 0, -0.10)), phi); L.link(room.set[-1])
            # its lamp: on the floor (and with it, where a room raises that), a hand before the face that looks to the middle, tipped to it
            o = L.link(bpy.data.objects.new('wash', ld)); o.parent = ground; o.location = H.spot(phi, r - d / 2 - 0.10) + Vector((0, 0, -0.10 + 0.012)); o.rotation_euler = (math.radians(180 - 12), 0, math.radians(phi)); o.visible_camera = False; o.visible_glossy = False
