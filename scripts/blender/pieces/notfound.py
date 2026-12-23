"""
Nothing: the jar on the page for an address that isn't there (src/sections/not-found.js).

The kit's jar with only its felt floor under the glass, and a tag that says so.
Not a project's: nothing on the shelf shows it.
"""

import bpy

import common as C
from kit import geo
from pieces import _kit as K

META = {'id': 'notfound', 'tag': ('404', '', 'NOT FOUND'), 'accent': None}


def _letter(name, body, size, weight):
    """The kit letters a tag for a project's title on two lines; three figures
    can be larger, and heavier: the same line, in its place, set again."""
    o = bpy.data.objects[name]
    cu = bpy.data.curves.new(f'{name}_set', 'FONT')
    cu.body, cu.size, cu.extrude, cu.offset, cu.resolution_u = body, size, 0.0003, weight, 4
    cu.align_x = cu.align_y = 'CENTER'
    cu.font = bpy.data.fonts.load(K.FONT, check_existing=True)
    cu.materials.append(o.active_material)
    new = geo.realize(C.link(bpy.data.objects.new(f'{name}_set', cu), o.users_collection[0]))
    o.data = new.data
    bpy.data.objects.remove(new)


def build(col):
    _letter('tag_big0', '404', 0.094, 0.0016)
    _letter('tag_small', 'NOT FOUND', 0.034, 0.0006)
    bpy.context.view_layer.update()
    return {}
