"""Where things are at the Work store: the page's diorama, carried into his world (src/three/scenes/retail-analytics.js, held on its home view).

The page looks down on the store by 36 degrees, and at him level: he stands behind his model as an architect behind one that is tipped toward you on its table. So every
point of the store is put on the ray of his camera that goes through the pixel it has on the page, as deep as it is there. What he touches in 3D is then what he
touches on the page. The store's own measure is metres (x, y up, z), S units of him to one of them."""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
STORE = os.path.join(HERE, '..', '..', '..', 'hero', 'anim', 'work_store.npz')      # its triangles (hero/anim/work_store.py)
OLD_K, OLD_FLOOR, ROOF = 0.6, -4.211, dict(x=(3.30, 5.65), z=(-3.75, -2.20), top=3.02)      # (that file's own world)
OLD_O = (-OLD_K * 0.5 * sum(ROOF['x']), -0.30 + OLD_K * ROOF['z'][0], OLD_FLOOR + OLD_K * 0.76)
BOX = (650.0, 78.5, 742.0)      # the diorama's square on a 1440 x 900 page
TARGET, DIST, DIR, FOV = np.array([0.3390, 0.3037, 0.5007]), 35.6763, np.array([0.4045, 0.5878, 0.7006]), 26.0      # its camera at home
AT, SIZE, EL, LENS, W, H = (1268.0, 590.0), 440.0, 3.0, 85.0, 1440, 900      # where his place on the floor is on the page, px to a unit of him, and his camera (acts/poses.py: work_a)
MID = np.array([0.5 * sum(ROOF['x']), ROOF['top'], 0.5 * sum(ROOF['z'])])      # the middle of the brick entrance's roof
FRONT = -0.275      # how far before him (y) that is
LINE = (np.array([2.85, 0.0, 0.62]), np.array([2.85, 0.0, -0.82]))      # the counting line at the doors (scene.json); inside is where x is less

n_ = DIR / np.linalg.norm(DIR); EYE = TARGET + n_ * DIST; X_ = np.cross([0, 1.0, 0], n_); X_ /= np.linalg.norm(X_); Y_ = np.cross(n_, X_); F_ = BOX[2] / 2 / np.tan(np.radians(FOV / 2))


def page(p):
    """A point of the store (metres): where it is on the page, and how deep."""
    q = np.asarray(p, float) - EYE; d = -(q @ n_); return np.stack([BOX[0] + BOX[2] / 2 + F_ * (q @ X_) / d, BOX[1] + BOX[2] / 2 - F_ * (q @ Y_) / d, d], -1)


def camera(n, floor):
    e = np.radians(EL); up = np.array([0, np.sin(e), np.cos(e)]); at = np.array([0, 0, floor]) - np.array([1.0, 0, 0]) * (AT[0] - W / 2) / SIZE + up * (AT[1] - H / 2) / SIZE; loc = at + np.array([0, -np.cos(e), np.sin(e)]) * LENS / 24 * H / SIZE; return np.repeat(loc[None], n, 0), np.repeat(at[None], n, 0)


class Set:
    def __init__(self, floor):
        self.floor = floor; c, a = camera(1, floor); self.loc = c[0]; self.fwd = (a[0] - c[0]) / np.linalg.norm(a[0] - c[0]); self.right = np.array([1.0, 0, 0]); self.up = np.cross(self.right, self.fwd); self.f = LENS / 24 * H
        m = page(MID); r = self.ray(m[0], m[1]); self.D = (FRONT - self.loc[1]) / r[1]; self.S = (F_ / m[2]) / (self.f / self.D); self.m = m[2]      # (as deep that it comes FRONT before him; so many units a metre is there)

    def ray(self, u, v):
        return self.fwd + self.right * (np.asarray(u)[..., None] - W / 2) / self.f - self.up * (np.asarray(v)[..., None] - H / 2) / self.f

    def pt(self, p):
        """A point of the store in his world."""
        q = page(p); return self.loc + self.ray(q[..., 0], q[..., 1]) * (self.D + (q[..., 2] - self.m) * self.S)[..., None]

    def see(self, p):
        """A point of his world on the page: (x, y, depth)."""
        q = np.asarray(p, float) - self.loc; d = q @ self.fwd; return np.stack([W / 2 + self.f * (q @ self.right) / d, H / 2 - self.f * (q @ self.up) / d, d], -1)

    def store(self):
        """Its triangles in metres (3 n, 3), and their colours."""
        z = np.load(STORE); v = z['v'].astype(float); return np.stack([(v[:, 0] - OLD_O[0]) / OLD_K, (v[:, 2] - OLD_O[2]) / OLD_K, -(v[:, 1] - OLD_O[1]) / OLD_K], 1), z['c']

    def roof(self, a=0.5, b=0.5, over=0.0):
        """On the roof: a from its left end to its right (as he looks: the picture's left), b from its back to its front edge; over: metres above it."""
        x, z = ROOF['x'], ROOF['z']; a, b = np.broadcast_arrays(np.asarray(a, float), b); return self.pt(np.stack([x[0] + a * (x[1] - x[0]), np.full(a.shape, ROOF['top'] + over), z[0] + b * (z[1] - z[0])], -1))

    def way(self, p, d):
        """A direction in the store (metres) at p, in his world."""
        p = np.asarray(p, float); q = self.pt(p + 0.02 * np.asarray(d, float)) - self.pt(p); return q / np.linalg.norm(q, axis=-1, keepdims=True)


if __name__ == '__main__':
    sys.path.insert(0, os.path.join(HERE, '..')); from rig import Rig
    s = Set(Rig().floor); v, _ = s.store(); print('metres', v.min(0).round(2), v.max(0).round(2), ' units to a metre %.4f, px %.1f' % (s.S, s.S * SIZE))
    for x in ROOF['x']:
        for z in ROOF['z']:
            print('roof corner', page(np.array([x, ROOF['top'], z]))[:2].round(1), 'in his world', (s.pt(np.array([x, ROOF['top'], z])) - [0, 0, s.floor]).round(3))
    for q in LINE:
        for h in (0, 1.2, 1.5):
            print('line, %.1f m up' % h, page(q + [0, h, 0])[:2].round(1), (s.pt(q + np.array([0, h, 0])) - [0, 0, s.floor]).round(3))
    print('the roof slopes', s.way(MID, [0, 1, 0]).round(3), 'to the front', s.way(MID, [0, 0, 1]).round(3), 'to its right', s.way(MID, [1, 0, 0]).round(3)); q = s.pt(v); print('store in his world', (q.min(0) - [0, 0, s.floor]).round(2), (q.max(0) - [0, 0, s.floor]).round(2))
