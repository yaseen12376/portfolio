"""His sweater knitted in stitches large enough to be seen on the page, and a grain on his shoes that catches the light.

The scan the sweater is made from (dress.py: knitted_fleece) has stitches under a pixel wide on the page, so it read as felt. Here plain knitting is drawn by its own
geometry, over the scan: columns of V's, each leg a round strand that comes out from under the one below. Columns are a whole part of the cloth's tile, so they close round
him and round his arms. The ribbed collar, cuffs and hem have real ribs already and stay as they are.

  yarn.coarse(width)      after the puppet is loaded; width: of a column, in his units (render_act.py calls it with YARN from the environment)"""
import bpy


def coarse(width=0.0200, deep=0.28, dark=0.66, red=1.62):
    """width: a column of stitches; deep: how far a strand stands out, against that; dark: what the light is worth down between two; red: how much
    stronger the wool's own colour is, so that all in all it stays the colour of its collar."""
    import look as L
    old = bpy.data.materials['knit']; m = old.copy(); m.name = 'knit.coarse'; nt = m.node_tree; n = object.__new__(L.Nodes); n.m, n.nt = m, nt; n.out = next(x for x in nt.nodes if x.type == 'OUTPUT_MATERIAL')
    tile = 1 / next(x for x in nt.nodes if x.type == 'MAPPING').inputs['Scale'].default_value[0]; w = tile / max(1, round(tile / width)); h = 0.82 * w
    uv = n.node('SeparateXYZ', {0: n.node('UVMap').outputs[0]}); co = n.node('UVMap').outputs[0]
    # no two stitches alike: the wool pulls them a little about
    pull = lambda k, by: n.math('MULTIPLY', n.math('SUBTRACT', n.noise(n.node('VectorMath', {0: co, 1: (k, 1.7 * k, 0.0)}, operation='ADD').outputs[0], 0.55 / w, 2, 0.5), 0.5), by)
    x = n.math('FRACT', n.math('ADD', n.math('DIVIDE', uv.outputs[0], w), pull(3.1, 0.22))); side = n.math('ABSOLUTE', n.math('MULTIPLY_ADD', x, 2.0, -1.0))      # 0 in the middle of a V, 1 between two
    along = n.math('FRACT', n.math('ADD', n.math('ADD', n.math('DIVIDE', uv.outputs[1], h), n.math('MULTIPLY', side, -0.95)), pull(7.7, 0.30)))
    a = n.math('MULTIPLY_ADD', side, 2.0, -1.0); round_ = n.math('SQRT', n.math('MAXIMUM', n.math('SUBTRACT', 1.0, n.math('MULTIPLY', a, a)), 0.0))
    out = n.math('POWER', n.math('MAXIMUM', n.math('SINE', n.math('MULTIPLY', along, 3.14159)), 0.0), 0.55); high = n.math('MULTIPLY', round_, n.math('MULTIPLY_ADD', out, 0.55, 0.45))
    twist = n.math('SINE', n.math('MULTIPLY', n.math('ADD', n.math('MULTIPLY', along, 3.0), n.math('MULTIPLY', a, 0.9)), 6.2832)); high = n.math('ADD', high, n.math('MULTIPLY', twist, 0.045))      # its plies
    b = next(x for x in nt.nodes if x.type == 'BSDF_PRINCIPLED'); was = b.inputs['Normal'].links[0].from_socket
    nt.links.new(n.node('Bump', {'Height': high, 'Strength': 1.0, 'Distance': deep * w, 'Normal': was}).outputs[0], b.inputs['Normal'])
    c = b.inputs['Base Color'].links[0].from_socket; shade = n.math('MULTIPLY', n.math('MULTIPLY_ADD', n.ramp(high, 0.05, 0.80), 1.0 - dark, dark), red); b.inputs['Sheen Weight'].default_value *= 0.35; b.inputs['Specular IOR Level'].default_value *= 0.5; nt.links.new(n.node('VectorMath', {0: c, 'Scale': shade}, operation='SCALE').outputs[0], b.inputs['Base Color'])
    ob = bpy.data.objects['sweater']
    for s in ob.material_slots:
        s.material = m if s.material == old else s.material
    grain(); print('YARN columns of %.4f, %.1f px of a page 1440 wide' % (w, 350 * w), flush=True)


def grain(more=2.6):
    """The leather's own grain, deeper, on both shoes."""
    m = bpy.data.materials.get('shoe')
    for x in (m.node_tree.nodes if m else ()):
        if x.type == 'NORMAL_MAP':
            x.inputs['Strength'].default_value = min(1.0, more * x.inputs['Strength'].default_value)
