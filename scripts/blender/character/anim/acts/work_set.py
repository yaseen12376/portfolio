"""Where things are at the Work store: the page's diorama in his world, and the one camera that sees both.

He stands behind his model as an architect does. The camera is higher than his head and level, its lens shifted down (as for a picture of a building): you look
down into the store, and he, the hall's columns and the store's walls all stay upright. The store is `K` of its size, turned by `YAW`, its brick roof under his
hand; its own measure is metres (x, y up, z), as in src/three/. Page pixels are a 1440 x 900 page's: a hundredth of them is one `--wl` (src/styles/work-layers.css).

The other two models stand in the same place, before the same camera, each with a flat roof of its own under his hand: WORK=constructsafe or WORK=finmind before
any of these commands (every script here that asks this file). ConstructSafe stands at the left of its page: there everything is the other way round, so his world has
its mirror image, and pack_work.py turns the pictures over in the end. What is said here of its places is said of that image (x to the other side).

  python acts/work_set.py [--write]      where it all is; --write: src/three/scenes/<retail>-stand.json, from which the page's live model takes the same camera
  python acts/work_set.py --store        the baked model's triangles (public/3d/<id>/scene.glb), for what hides him and what he may touch: after every bake"""
import json
import os
import subprocess
import sys
import tempfile

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..', '..'))
# roof: the flat top he leans on (metres), mid: what of it is under his hand; k: its scale; floor: the model's; first: where its three plates begin; clip: what his pieces are called; taken: the thing of the model's own that he takes away
SITES = {
    'retail-analytics': dict(json='retail', clip='store', roof=dict(x=(3.30, 5.65), z=(-3.75, -2.20), top=3.02), mid=(4.475, -2.975), k=0.125, floor=(11.5, 7.7), first=-5.35),
    'constructsafe': dict(json='constructsafe', clip='site', roof=dict(x=(1.45, 6.15), z=(-4.17, -2.48), top=3.40), mid=(4.95, -3.50), k=0.111, floor=(13.1, 9.1), first=-6.05, mirror=True, taken='spare_hat_2'),
    'finmind': dict(json='finmind', clip='mind', roof=dict(x=(4.75, 6.29), z=(-3.81, -2.09), top=3.43), mid=(5.50, -2.95), k=0.110, floor=(12.8, 8.1), first=-6.02),
}
SITE = os.environ.get('WORK', 'retail-analytics'); IT = SITES[SITE]; MIRROR = bool(IT.get('mirror')); CLIP = IT['clip']; JSON = os.path.join(ROOT, 'src', 'three', 'scenes', IT['json'] + '-stand.json')
STORE = os.path.join(ROOT, 'build', '3d', SITE, 'store.npz')      # its triangles, in metres (as it is, not mirrored)
ROOF = IT['roof']
W, H = 1440, 900
AT, SIZE = (1325.0, 563.5), 400.0      # where his place on the floor is on the page, and px to a unit of him there
HIGH, FAR = 1.60, 4.20      # the camera: over the floor, and before him
F = SIZE * FAR; SKY = AT[1] - F * HIGH / FAR      # its lens in px, and where on the page it looks straight ahead (over the page's top: that is the shift)
LENS = F * 24 / H
K, YAW = IT['k'], np.radians(-20.0)
HAND = np.array([-0.012, -0.290, 0.583])      # the middle of the roof, from his place on the floor
MID = np.array([IT['mid'][0], ROOF['top'], IT['mid'][1]])
BASE = HAND[2] - ROOF['top'] * K      # the store's floor over the hall's
LINE = (np.array([2.85, 0.0, 0.62]), np.array([2.85, 0.0, -0.82]))      # the counting line at the doors (scene.json); inside is where x is less
BOX = (566.0, 292.0, 1440.0, 836.0)      # the live store's canvas on the page
# Its base (metres): what it is grown by round the floor, down to the hall's; and the brass plates on its front: from x to x, from y to y, how far forward
PER = 0.125 / K      # (what of the base has one size on the page: metres of the store's to this one's)
FLOOR, GROWN, DOWN = IT['floor'], 0.34 * PER, BASE / K
PLATES = dict(x=[(IT['first'] + 3.62 * PER * i, IT['first'] + (3.62 * i + 3.25) * PER) for i in range(3)], y=(0.42 * PER - DOWN, -0.52 * PER), z=FLOOR[1] / 2 + GROWN + 0.012)
C_, S_ = np.cos(YAW), np.sin(YAW); TURN = np.array([[C_, 0, S_], [S_, 0, -C_], [0, 1.0, 0]])      # store (x, y up, z) to his world (x, y away, z up)


def camera(n, floor):
    loc = np.array([0.0, -FAR, floor + HIGH]); return np.repeat(loc[None], n, 0), np.repeat((loc + [0, FAR, 0])[None], n, 0)


class Set:
    f, S = F, K

    def __init__(self, floor):
        self.floor = floor; self.loc = np.array([0.0, -FAR, floor + HIGH]); self.right, self.fwd, self.up = np.eye(3)[0], np.eye(3)[1], np.eye(3)[2]; self.o = HAND + [0, 0, floor]

    def pt(self, p):
        """A point of the store in his world."""
        return self.o + K * (np.asarray(p, float) - MID) @ TURN.T

    def see(self, p):
        """A point of his world on the page: (x, y, depth)."""
        q = np.asarray(p, float) - self.loc; d = q[..., 1]; return np.stack([AT[0] + F * q[..., 0] / d, SKY - F * q[..., 2] / d, d], -1)

    def store(self):
        """Its triangles in metres (3 n, 3), and their colours."""
        z = np.load(STORE); v = z['v'].astype(float); return (v * [-1, 1, 1] if MIRROR else v), z['c']

    def taken(self):
        """Which of its triangles are the thing he takes away: there until it is in his fingers, and not after (held.py: gone)."""
        z = np.load(STORE); return z['taken'] if 'taken' in z else np.zeros(len(z['c']), bool)

    def roof(self, a=0.5, b=0.5, over=0.0):
        """On the roof: a from its left end to its right (the picture's), b from its back to its front edge; over: metres above it."""
        x, z = ROOF['x'], ROOF['z']; a, b = np.broadcast_arrays(np.asarray(a, float), b); return self.pt(np.stack([x[0] + a * (x[1] - x[0]), np.full(a.shape, ROOF['top'] + over), z[0] + b * (z[1] - z[0])], -1))

    def way(self, p, d):
        """A direction in the store at p, in his world."""
        q = np.asarray(d, float) @ TURN.T; return np.broadcast_to(q / np.linalg.norm(q, axis=-1, keepdims=True), np.broadcast_shapes(np.shape(p), q.shape)).copy()


# where in the store he looks (metres): the till, the tables, the counting line, the street before the door
TILL, TABLE, ROOM, DOOR, STREET, INSIDE = (-3.8, 1.2, 1.5), (0.2, 1.0, 1.1), (-2.4, 1.2, 1.5), (2.7, 1.1, -0.10), (3.9, 1.2, 2.3), (1.2, 1.2, 0.6)


def page(p):
    """A point of the store (metres): where it is on the page, and how deep."""
    return Set(0.0).see(Set(0.0).pt(p))


def stand():
    """The same camera in the store's own measure, for three.js: where it is, which way is ahead, its lens and its place on the canvas."""
    eye = MID + ((np.array([0.0, -FAR, HIGH]) - HAND) / K) @ TURN; ahead = np.array([0.0, 1.0, 0]) @ TURN; x0, y0, x1, y1 = BOX; r = lambda v: [round(float(x), 6) for x in v]
    on = lambda x, y, z: r(page(np.array([x, y, z]))[:2] - [x0, y0]); (lo, hi), z = PLATES['y'], PLATES['z']
    if MIRROR:      # the page has the model itself: everything back to its own side
        eye, ahead = eye * [-1, 1, 1], ahead * [-1, 1, 1]; flip = lambda p: [round(x1 - x0 - p[0], 6), p[1]]
        return dict(eye=r(eye), ahead=r(ahead), lens=round(F, 4), axis=r((x1 - AT[0], SKY - y0)), size=r((x1 - x0, y1 - y0)), box=r((W / 2 - x1, y0 - H / 2, W / 2 - x0, y1 - H / 2)), mirror=True,
                    base=dict(floor=r(FLOOR), grown=round(GROWN, 4), down=round(DOWN, 4), plates=dict(x=[r((-b, -a)) for a, b in PLATES['x'][::-1]], y=r((lo, hi)), z=round(z, 4))),
                    plates=[[flip(on(b, hi, z)), flip(on(a, hi, z)), flip(on(a, lo, z)), flip(on(b, lo, z))] for a, b in PLATES['x'][::-1]])
    return dict(eye=r(eye), ahead=r(ahead), lens=round(F, 4), axis=r((AT[0] - x0, SKY - y0)), size=r((x1 - x0, y1 - y0)), box=r((x0 - W / 2, y0 - H / 2, x1 - W / 2, y1 - H / 2)),
                base=dict(floor=r(FLOOR), grown=round(GROWN, 4), down=round(DOWN, 4), plates=dict(x=[r(p) for p in PLATES['x']], y=r((lo, hi)), z=round(z, 4))),
                plates=[[on(a, hi, z), on(b, hi, z), on(b, lo, z), on(a, lo, z)] for a, b in PLATES['x']])      # (their corners on the canvas: top left, top right, bottom right, bottom left)


def dump():
    with tempfile.TemporaryDirectory() as t:
        subprocess.run(['node', os.path.join(ROOT, 'scripts', 'blender', 'hero', 'anim', 'store_dump.mjs'), t, SITE], cwd=ROOT, check=True); v, c = (np.fromfile(os.path.join(t, f'store_{k}.f32'), '<f4').reshape(-1, n) for k, n in (('p', 3), ('c', 4))); n = json.load(open(os.path.join(t, 'store_n.json'))); it = np.array([x.split('|')[0] == IT.get('taken') for x in n['names']])[np.array(n['ids'])]; assert it.any() == ('taken' in IT), IT; np.savez_compressed(STORE, v=v, c=c, taken=it); print('STORE', len(c), 'triangles', v.min(0).round(2), v.max(0).round(2))


if __name__ == '__main__':
    if '--store' in sys.argv:
        dump()
    sys.path.insert(0, os.path.join(HERE, '..')); from rig import Rig
    s = Set(Rig().floor); v = s.store()[0] if os.path.exists(STORE) else np.array([[x * FLOOR[0] / 2, y, w * FLOOR[1] / 2] for x in (-1, 1) for y in (-DOWN, 0.0) for w in (-1, 1)]); z = np.array([0, 0, s.floor]); print('px to a metre at the roof %.1f; its floor %.3f over the hall\'s; the page\'s horizon at %.0f; it looks down on the store by %.1f degrees' % (K * F / page(MID)[2], BASE, SKY, np.degrees(np.arctan2(HIGH - BASE, FAR + s.pt(np.zeros(3))[1]))))
    for x in ROOF['x']:
        for y in ROOF['z']:
            q = np.array([x, ROOF['top'], y]); print('roof corner', page(q)[:2].round(1), 'in his world', (s.pt(q) - z).round(3))
    for q in LINE if SITE == 'retail-analytics' else ():
        for h in (0, 1.5, 2.0):
            print('line, %.1f m up' % h, page(q + [0, h, 0])[:2].round(1), (s.pt(q + np.array([0, h, 0])) - z).round(3))
    q = page(v)[:, :2]; print('store on the page', q.min(0).round(), q.max(0).round())
    if '--write' in sys.argv:
        json.dump(stand(), open(JSON, 'w', newline='\n'), indent=1); print('WROTE', JSON)
