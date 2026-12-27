"""Where things are at the collection's shelf: the page's jars, carried into his world (src/three/scenes/piece.js, src/sections/shelf-cameo.js).

The page's camera looks down on every jar by 20 degrees. Seen from there his glasses hide his eyes, so his own looks down by 14 (EL): whatever he touches of a jar is put on
the ray of his camera that goes through the pixel it has on the page, and the floor behind the jars goes on further back in his world than in theirs, so that it rises on the
page as theirs does. What he touches in 3D he touches on the page; a foot that stands, stands.

His place is x = y = 0 on the floor, between two jars; the page puts each picture at its own place along the shelf."""
import numpy as np

SIZE, EL, LENS, W, H = 350.0, 14.0, 85.0, 1440, 900      # px to a unit of him (1.27 tall) where he stands, on a page 1440 wide; his camera
AT = (720.0, 640.0)                                      # where his place on the floor is in the page-sized picture he is worked out in
MEDIA, FRAME = 425.0, 1.92                               # a jar's box on that page (px), and what of the jar's world it is across (metres)
PITCH, FOV, MID = 20.0, 21.0, 0.5                        # the jars' camera: down, its opening, and how high over the floor it looks (metres)
GAP, SMALL, SMALL_GAP = 459.5, 272.0, 307.0              # px from jar to jar; the box of a small one, and theirs from each other
FRONT = 25.0                                             # px his place is lower on the page than the jars' middles: a little nearer to us
RIM, WALL, TALL, BALL, BASE, BASE_H = 0.431, 0.600, 1.103, 0.054, 0.570, 0.130      # metres: the glass's radius, its straight part, foot to the ball's middle, the ball; the wooden base


def camera(n, floor):
    e = np.radians(EL); up = np.array([0, np.sin(e), np.cos(e)]); at = np.array([0, 0, floor]) + up * (AT[1] - H / 2) / SIZE; loc = at + np.array([0, -np.cos(e), np.sin(e)]) * LENS / 24 * H / SIZE; return np.repeat(loc[None], n, 0), np.repeat(at[None], n, 0)


class Jar:
    """A jar beside him: side -1 at his place's left on the page, 1 at its right; its middle is `off` px from him."""

    def __init__(self, floor, side, off=0.5 * GAP, media=MEDIA, front=FRONT):
        self.floor, self.m, self.x = floor, media, AT[0] + side * off; c, a = camera(1, floor); self.loc = c[0]; self.fwd = (a[0] - c[0]) / np.linalg.norm(a[0] - c[0]); self.right = np.array([1.0, 0, 0]); self.up = np.cross(self.right, self.fwd); self.f = LENS / 24 * H
        p = np.radians(PITCH); self.dist = FRAME / 2 / np.tan(np.radians(FOV / 2)); self.eye = np.array([0, -np.cos(p), np.sin(p)]) * self.dist + [0, 0, MID]; self.n = np.array([0, -np.cos(p), np.sin(p)]); self.u = np.array([0, np.sin(p), np.cos(p)]); self.F = media / 2 / np.tan(np.radians(FOV / 2)); self.k = media / FRAME / SIZE      # (k: units of him to a metre of the jar)
        self.y = AT[1] - front - self.raw(np.zeros((1, 3)))[0, 1]
        e = np.radians(EL); self.D = float((np.array([0, front / SIZE / np.sin(e), floor]) - self.loc) @ self.fwd)      # (as deep as the floor is there)

    def raw(self, p):
        """A point of the jar (metres; x right, y away, z up from the floor under it): px from its box's middle, and how deep."""
        q = np.asarray(p, float) - self.eye; d = -(q @ self.n); return np.stack([self.F * q[..., 0] / d, -self.F * (q @ self.u) / d, d], -1)

    def page(self, p):
        q = self.raw(p); q[..., 0] += self.x; q[..., 1] += self.y; return q

    def pt(self, p):
        """That point in his world."""
        q = self.page(p); r = self.fwd + self.right * (q[..., 0:1] - W / 2) / self.f - self.up * (q[..., 1:2] - H / 2) / self.f; return self.loc + r * (self.D + (q[..., 2:3] - self.dist) * self.k)

    def glass(self, az, z, out=0.0):
        """On its glass: az degrees round it from the side toward us (+ to the picture's right), z metres over the base; out: metres off it."""
        a = np.radians(np.asarray(az, float)); z = np.asarray(z, float); over = np.clip((z - WALL) / RIM, 0, 1); r = np.where(z <= WALL, RIM, RIM * np.sqrt(1 - over ** 2)); n = np.stack([np.sin(a) * r / RIM, -np.cos(a) * r / RIM, over * np.ones_like(a)], -1); return self.pt(np.stack([r * np.sin(a), -r * np.cos(a), z + BASE_H + 0 * a], -1) + n * out)

    def way(self, p, d):
        """A direction at p (metres), in his world."""
        p = np.asarray(p, float); q = self.pt(p + 0.01 * np.asarray(d, float)) - self.pt(p); return q / np.linalg.norm(q, axis=-1, keepdims=True)


def see(p, floor):
    """A point of his world on the page-sized picture: (x, y)."""
    c, a = camera(1, floor); f = (a[0] - c[0]) / np.linalg.norm(a[0] - c[0]); r = np.array([1.0, 0, 0]); u = np.cross(r, f); q = np.asarray(p, float) - c[0]; d = q @ f; k = LENS / 24 * H; return np.stack([W / 2 + k * (q @ r) / d, H / 2 - k * (q @ u) / d], -1)


BACK = np.sin(np.radians(PITCH)) / np.sin(np.radians(EL))      # how much further back in his world a place on the floor is than in the jars'
LANE = FRONT / SIZE / np.sin(np.radians(EL)) + (BASE * MEDIA / FRAME / SIZE + 0.075) * BACK      # how far back he walks, from his place: clear of the wood by his foot


# Where he raps, breathes on or wipes the glass: the jar's side, degrees round it, metres up it, and whether it's one of the small ones.
SPOTS = dict(indoor=(-1, 38, 0.80, False), mission=(-1, 64, 0.86, False), cleano=(1, -49, 0.88, True))


def spot(name, floor):
    s, az, z, small = SPOTS[name]; return (Jar(floor, s, 0.5 * SMALL_GAP, SMALL) if small else Jar(floor, s)).glass(az, z, 0.0)
