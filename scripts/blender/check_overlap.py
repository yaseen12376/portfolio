"""What stands inside what in a scene's model.

  blender --background --factory-startup --python scripts/blender/check_overlap.py -- <scene> [name ...]

Every two of its pieces whose surfaces cut each other: which, and where and how large the place is (metres). Much of it is as it should be, a post in the
ground, a pipe in its bracket: read the list for what it shouldn't be. With names, only the pairs with one of those in them, and the smallest places too."""
import importlib
import os
import sys

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bake_scene as BS

DEEP = 0.012      # what touches or rests on something is let be


def solid(o):
    """Its corners, world, and its triangles."""
    dg = bpy.context.evaluated_depsgraph_get(); m = o.evaluated_get(dg).to_mesh(); m.calc_loop_triangles()
    v = np.empty(len(m.vertices) * 3); m.vertices.foreach_get('co', v); t = np.empty(len(m.loop_triangles) * 3, int); m.loop_triangles.foreach_get('vertices', t)
    M = np.array(o.matrix_world); return v.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3], t.reshape(-1, 3)


def main():
    a = sys.argv[sys.argv.index('--') + 1:]; S = BS.load(a[0]); only = set(a[1:]); BS.assemble(S, figures=False); bpy.context.view_layer.update(); T = {}
    for o in bpy.data.objects:
        if o.type == 'MESH' and not o.hide_render and o.users_collection:
            v, t = solid(o)
            if len(t):
                T[o.name] = (v, t, BVHTree.FromPolygons([tuple(p) for p in v], [tuple(map(int, f)) for f in t]), o.get('role'))
    N = sorted(T); print('OVERLAP', a[0], len(N), 'pieces')
    for i, p in enumerate(N):
        for q in N[i + 1:]:
            if only and not only & {p, q}:
                continue
            (v, t, b, _), (w, u, c, _) = T[p], T[q]
            if (v.min(0) > w.max(0)).any() or (w.min(0) > v.max(0)).any():
                continue
            hit = b.overlap(c)
            if not hit:
                continue
            x, y = (np.array(sorted({h[k] for h in hit})) for k in (0, 1)); A, B = v[t[x]].reshape(-1, 3), w[u[y]].reshape(-1, 3); lo, hi = np.maximum(A.min(0), B.min(0)), np.minimum(A.max(0), B.max(0)); size = hi - lo
            if np.sort(size)[0] > DEEP or (only and size.max() > DEEP):
                print('OVERLAP  %-26s %-26s at (%.2f, %.2f, %.2f), %.2f x %.2f x %.2f' % (p, q, *(0.5 * (lo + hi)), *size))


main()
