"""What makes his jeans jeans, drawn by the distances jeans.py measured: the fly, the pockets' stitching, the yoke and the back
pockets, both leg seams where a tailor puts them, and the pale wear on the ridge of every fold."""
import bpy
import numpy as np

THREAD = (0.235, 0.135, 0.062)      # tobacco, a shade above the cloth: seen close, quiet from afar


def dress(path):
    ob = bpy.data.objects['trousers']; me = ob.data; z = np.load(path); names = [n for n in z.files if n not in ('v', 'base', 'crotch', 'pocketL', 'pocketR')]
    for n in names:
        a = me.attributes.get('j_' + n) or me.attributes.new('j_' + n, 'FLOAT', 'POINT'); a.data.foreach_set('value', z[n].astype(np.float32))
    m = ob.material_slots[0].material; nt = m.node_tree; new = nt.nodes.new; link = nt.links.new

    def val(x, sock):
        if isinstance(x, (int, float)):
            sock.default_value = x
        else:
            link(x, sock)

    def math(op, a, b=0.0, c=0.0):
        n = new('ShaderNodeMath'); n.operation = op; val(a, n.inputs[0]); val(b, n.inputs[1]); val(c, n.inputs[2]); return n.outputs[0]

    def soft(x, a, b):
        n = new('ShaderNodeMapRange'); n.interpolation_type = 'SMOOTHSTEP'; val(x, n.inputs['Value']); n.inputs['From Min'].default_value = a; n.inputs['From Max'].default_value = b; return n.outputs['Result']
    att = lambda n: (lambda k: (setattr(k, 'attribute_name', 'j_' + n), k.outputs['Fac'])[1])(new('ShaderNodeAttribute'))
    line = lambda d, at, w: math('SUBTRACT', 1.0, soft(math('ABSOLUTE', math('SUBTRACT', d, at)), w * 0.55, w))
    most = lambda *x: x[0] if len(x) == 1 else math('MAXIMUM', x[0], most(*x[1:]))

    def mix(f, a, b):
        n = new('ShaderNodeMix'); n.data_type = 'RGBA'; val(f, n.inputs[0]); i = [s for s in n.inputs if s.type == 'RGBA']
        link(a, i[0]); (setattr(i[1], 'default_value', (*b, 1)) if isinstance(b, tuple) else link(b, i[1])); return [s for s in n.outputs if s.type == 'RGBA'][0]
    d = {n: att(n) for n in names}; b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); bump = next(n for n in nt.nodes if n.type == 'BUMP'); col = b.inputs['Base Color'].links[0].from_socket; hgt = bump.inputs['Height'].links[0].from_socket
    # the two seams of a leg: where they were drawn until now, the new ones
    old = [n for n in nt.nodes if n.type == 'MATH' and n.operation == 'MINIMUM' and not any(l.to_node.type == 'MATH' and l.to_node.operation == 'MINIMUM' for l in n.outputs[0].links)]; assert len(old) == 1, len(old)
    one = lambda n: math('ADD', math('ABSOLUTE', d[n]), soft(math('MULTIPLY', d[n + 'on'], -1.0), -0.25, 0.0)); seam = math('MINIMUM', one('outs'), one('inns'))
    for l in list(old[0].outputs[0].links):
        to = l.to_socket; nt.links.remove(l); link(seam, to)
    front, rear = soft(d['rear'], -0.0005, -0.0015), soft(d['rear'], 0.0005, 0.0015)
    uv = next(n for n in nt.nodes if n.type == 'UVMAP'); s = new('ShaderNodeSeparateXYZ'); link(uv.outputs[0], s.inputs[0]); dash = soft(math('SINE', math('MULTIPLY', math('ADD', s.outputs[0], s.outputs[1]), 6.283 / 0.0030)), -0.75, -0.35)
    w = 0.00085; up = soft(d['innson'], -1.2, -1.8)      # (up: above the crotch)
    st = most(math('MULTIPLY', math('MULTIPLY', front, up), most(line(d['fly'], 0.0, w), line(d['fly'], 0.0030, w), line(d['mid'], 0.0022, w))), math('MULTIPLY', front, most(line(d['pocket'], 0.0046, w), line(d['pocket'], 0.0076, w))), math('MULTIPLY', rear, most(line(d['yoke'], 0.0022, w), line(d['yoke'], 0.0050, w), line(d['back'], 0.0022, w), line(d['back'], 0.0050, w))))
    groove = most(math('MULTIPLY', up, line(d['mid'], 0.0, 0.0016)), math('MULTIPLY', rear, most(line(d['yoke'], 0.0, 0.0016), line(d['back'], -0.0008, 0.0016))))
    # colour: pale on the ridges, deep in the hollows and beside the seams
    deep, pale = (0.0105, 0.0165, 0.0420), (0.130, 0.165, 0.315); no = new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value = 60; no.inputs['Detail'].default_value = 3; wear = math('MULTIPLY_ADD', no.outputs[0], 0.9, 0.25)
    yarn = lambda across, along, k: (lambda t, sc: (link(uv.outputs[0], sc.inputs[0]), setattr(sc, 'operation', 'MULTIPLY'), setattr(sc.inputs[1], 'default_value', (across, along, 1)), link(sc.outputs[0], t.inputs['Vector']), setattr(t.inputs['Scale'], 'default_value', 1.0), setattr(t.inputs['Detail'], 'default_value', 2), t.outputs[0])[-1])(new('ShaderNodeTexNoise'), new('ShaderNodeVectorMath')); slub = math('ADD', math('MULTIPLY', yarn(620, 14, 0), 0.6), math('MULTIPLY', yarn(1500, 60, 1), 0.4)); fill = yarn(50, 1200, 2)
    c = mix(math('MULTIPLY', soft(slub, 0.48, 0.70), 0.34), col, pale); c = mix(math('MULTIPLY', soft(slub, 0.50, 0.32), 0.50), c, deep); c = mix(math('MULTIPLY', soft(fill, 0.52, 0.74), 0.16), c, pale)
    c = mix(math('MULTIPLY', soft(d['ridge'], 0.0006, 0.0046), math('MULTIPLY', wear, 0.26)), c, pale); c = mix(math('MULTIPLY', soft(d['ridge'], -0.0004, -0.0034), 0.34), c, deep); c = mix(math('MULTIPLY', groove, 0.55), c, deep); c = mix(math('MULTIPLY', st, math('MULTIPLY', dash, 0.80)), c, THREAD); link(c, b.inputs['Base Color'])
    patch = soft(d['back'], -0.0006, 0.0010); h = math('ADD', math('ADD', hgt, math('MULTIPLY', slub, 1.3)), math('MULTIPLY', math('MULTIPLY', rear, patch), 1.6)); b.inputs['Specular IOR Level'].default_value = 0.06; b.inputs['Roughness'].default_value = 0.96; b.inputs['Sheen Weight'].default_value = 0.07; h = math('SUBTRACT', h, math('MULTIPLY', groove, 2.0)); h = math('SUBTRACT', h, math('MULTIPLY', st, 0.7)); link(h, bump.inputs['Height'])
    return m
