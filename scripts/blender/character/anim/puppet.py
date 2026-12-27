"""The finished character, built once in his stance (look.py's own code, his head not yet turned) and kept for moving:

  blender -b --factory-startup --python puppet.py -- P
      writes build/3d/character/<id>/anim/puppet.blend   every object with its material, no camera, no light
             build/3d/character/<id>/anim/puppet.npz     each object's own points and faces, for deform.py
"""
import json
import os
import sys

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import look as L

F = np.float32


def points(ob):
    a = ob.data.position_data if ob.type == 'CURVES' else ob.data.vertices
    p = np.empty(len(a) * 3, F); a.foreach_get('vector' if ob.type == 'CURVES' else 'co', p)
    return p.reshape(-1, 3)


def keep(o, mk, H, c, extra=None):
    out = os.path.join(L.D, o['id'], 'anim'); os.makedirs(out, exist_ok=True)
    d, info = {}, {}
    for ob in list(bpy.context.scene.objects):
        if ob.type in ('LIGHT', 'CAMERA') or ob.name.startswith('sweep'):
            bpy.data.objects.remove(ob); continue
        n = ob.name; p = points(ob); d[n + '/v'] = p
        i = dict(type=ob.type, n=len(p), matrix=[list(r) for r in ob.matrix_world], mods=[m.type for m in ob.modifiers])
        if ob.type == 'CURVES':
            i['strand'] = len(p) // len(ob.data.curves)
        else:
            me = ob.data; li = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', li)
            ls = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get('loop_start', ls); lt = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get('loop_total', lt)
            d[n + '/li'], d[n + '/ls'], d[n + '/lt'] = li, ls, lt
        info[n] = i
    info['_'] = dict(mk=mk, H=H, c=list(c), figure=L._figure, eyes=[[sd, list(cc), [x.name for x in obs]] for sd, cc, obs in L.EYES])
    np.savez(os.path.join(out, 'puppet.npz'), info=json.dumps(info), **d)
    bpy.data.orphans_purge(do_recursive=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out, 'puppet.blend'), compress=False)
    for n, i in info.items():
        if n != '_':
            print('PUPPET', n, i['type'], i['n'], i['mods'])


L.shoot = keep
if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:]
    sys.argv = sys.argv[:sys.argv.index('--') + 1] + [a[0], '--out', '.', '--shots', 'full', '--light', 'film', '--parts', 'head,hair,body', '--pose', '0']
    L.main()
