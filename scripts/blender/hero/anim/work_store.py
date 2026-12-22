"""The store as something solid, for posing him over it: its triangles (dumped
from scene.glb by store_dump.mjs) into his world, and a distance field of
"under its highest surface", since an arm always comes in from above.

usage: node store_dump.mjs <dir>; python work_store.py <dir>   (writes work_store.npz)
"""
import os, sys
import numpy as np
from scipy.ndimage import distance_transform_edt, map_coordinates
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from rigfk import RG  # noqa: E402,F401  (sets up the paths)
import clips as CL  # noqa: E402
FILE = os.path.join(HERE, 'work_store.npz')
DOME = (np.array(CL.work_pt((3.06, 2.30, -0.10))), 0.05)
LO, HI, H = np.array([-3.0, -3.6, -3.80]), np.array([1.3, 0.5, -1.30]), 0.02


def build(d):
    p = np.fromfile(os.path.join(d, 'store_p.f32'), '<f4').reshape(-1, 3)
    c = np.fromfile(os.path.join(d, 'store_c.f32'), '<f4').reshape(-1, 4)
    v = np.stack([CL.WORK_K * p[:, 0] + CL.WORK_O[0], -CL.WORK_K * p[:, 2] + CL.WORK_O[1], CL.WORK_K * p[:, 1] + CL.WORK_O[2]], 1)
    from cpu_view import raster
    n = np.ceil((HI - LO) / H).astype(int)
    zb = np.full((n[1], n[0]), -1e9); im = np.zeros((n[1], n[0], 3))
    # the entrance camera hangs in the air: it is a ball (DOME), not a column
    m = p.reshape(-1, 3, 3).mean(1)
    hang = (np.abs(m[:, 0] - 3.06) < 0.12) & (np.abs(m[:, 2] + 0.10) < 0.12) & (m[:, 1] > 2.2)
    raster((v[:, 0] - LO[0]) / H, (v[:, 1] - LO[1]) / H, v[:, 2].astype(float), np.zeros((len(v), 3)),
           np.arange(len(v)).reshape(-1, 3)[~hang], n[0], n[1], zb, im)
    top = zb.T                                                       # [x, y] -> highest surface
    z = LO[2] + H * (np.arange(n[2]) + 0.5)
    solid = z[None, None, :] < top[:, :, None]
    sd = (distance_transform_edt(~solid) - distance_transform_edt(solid)) * H
    np.savez_compressed(FILE, sd=sd.astype(np.float32), top=top.astype(np.float32), v=v.astype(np.float32), c=c.astype(np.float32))
    print('store', v.min(0).round(2), v.max(0).round(2), 'field', sd.shape)


class Store:
    def __init__(self):
        z = np.load(FILE)
        self.sd, self.top, self.v, self.c = z['sd'].astype(float), z['top'], z['v'].astype(float), z['c']

    def gap(self, X):
        """Distance to the store (negative inside); far outside the map, free."""
        q = (X - LO) / H - 0.5
        d = map_coordinates(self.sd, q.T, order=1, mode='nearest')
        out = np.linalg.norm(np.maximum(0, np.maximum(LO - X, X - HI)), axis=1)
        return np.minimum(d + out, np.linalg.norm(X - DOME[0], axis=1) - DOME[1])


if __name__ == '__main__':
    build(sys.argv[1])
    s = Store()
    for nm, q in (('roof top middle + 10 cm', (0, -.8, CL.WORK_ROOF_Z + .1)), ('over the line', (-.97, -2.4, -3.2)), ('in the back wall', (-1.5, -.81, -2.6)), ('behind the back wall', (-1.5, -.5, -2.6))):
        print(nm, s.gap(np.array([q], float)).round(3))
