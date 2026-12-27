"""Where things are in a case study: the big jar, its glass, and the page's own camera on them (src/three/scenes/piece.js).

The page measures in metres of the jar; he is in units, K of them to a metre. The jar's middle is x = y = 0 on the floor: x to the picture's right, -y
toward you. The glass, wherever it is: the middle of its rim (c, over the floor), how it leans (degrees its top goes to the picture's right, and away
from you), how far round it has turned."""
import numpy as np

try:
    from scipy.spatial.transform import Rotation as Ro
except ImportError:      # (Blender's own Python: what needs it is worked out before, by scene_extra.py)
    Ro = None

PULL, FRAME, P = 1.3255, 1.92, 505.0                    # case-cameo.js: how much further off the camera is with him there; metres across the jar's box; px of that box on a 1440 x 900 page
SIZE = 445.0                                            # px to a unit of him on that page, at the jar
K = P / (FRAME * PULL) / SIZE
RIM, WALL, TALL, BALL, BASE, BASE_H = (x * K for x in (0.431, 0.600, 1.103, 0.054, 0.570, 0.130))      # the glass's radius, its straight part, rim to the ball's middle, the ball; the wooden base
MID, FOV, PITCH = 0.5, 21.0, 20.0
DIST = FRAME * PULL * K / 2 / np.tan(np.radians(FOV / 2))
LENS = 24 * SIZE * DIST / 900                           # (24 mm high, for a picture 900 px high)
AXIS = (0.5, 0.5)
ON = (0.0, 0.0, BASE_H)
VIEWS = dict(jar=('present', 'lift', 'stands', 'holds'), lost=('lost',), arrow=('next', 'waits', 'aside'))      # the three pictures' places, and what is played in each
VIEW = {n: v for v, l in VIEWS.items() for n in l}


def turned(profile, n=64):
    """A surface of revolution: profile (r, z) from its foot up."""
    a = np.linspace(0, 2 * np.pi, n, endpoint=False); p = np.asarray(profile, float); v = np.stack([p[:, :1] * np.cos(a), p[:, :1] * np.sin(a), np.repeat(p[:, 1:], n, 1)], -1).reshape(-1, 3)
    i = np.arange(len(p) - 1)[:, None] * n + np.arange(n); j = np.arange(len(p) - 1)[:, None] * n + (np.arange(n) + 1) % n; i, j = i.ravel(), j.ravel(); return v, np.concatenate([np.stack([i, j, j + n], 1), np.stack([i, j + n, i + n], 1)])


e = np.linspace(0, np.pi / 2, 14); b = np.linspace(-np.pi / 2, np.pi / 2, 12)
DOME = turned([(RIM, 0), (RIM, WALL)] + [(RIM * np.cos(x), WALL + RIM * np.sin(x)) for x in e[1:]])
KNOB = turned([(BALL * np.cos(x), TALL + BALL * np.sin(x)) for x in b], 24)
FOOT = turned([(0, 0), (BASE, 0), (BASE, BASE_H), (0, BASE_H)])


def view(box, lens, px):
    """The camera of the finished pictures: the page's own, but it takes only box (px of a 1440 x 900 page), px pixels to one of these."""
    w, h = box[2] - box[0], box[3] - box[1]; return dict(size=np.array([round(w * px), round(h * px)]), lens=lens * 900 / h, axis=np.array([(720 - box[0]) / w, (450 - box[1]) / h]), px=px)


def camera(n, floor):
    a = np.radians(PITCH); at = np.array([0, 0, floor + MID * K]); return np.repeat((at + DIST * np.array([0, -np.cos(a), np.sin(a)]))[None], n, 0), np.repeat(at[None], n, 0)


def upright(c, floor):
    """The lean (degrees, F x 2) that makes the glass look as if it stood flat. The page's camera looks down, so whatever stands beside its middle seems to lean
    outward, at the glass's place at his side by 5 degrees; round and see-through as it is, that reads as badly put down. On the jar's base it is 0."""
    a = np.radians(PITCH); loc = camera(1, floor)[0][0]; q = np.asarray(c, float) + [0, 0, floor] - loc; deep = q @ np.array([0, np.cos(a), -np.sin(a)]); x = np.degrees(np.arctan(-q[:, 0] * np.sin(a) / deep)); return np.stack([x, 0 * x], 1)


# ---- by the arrow, at the page's end: he is smaller there, and seen level
ARROW_SIZE, ARROW = 292.0, np.array([-0.43, 0.16, 0.74])      # px to a unit of him; the arrow's middle, from where he ends up standing (x = y = 0)
ARROW_LENS = 24 * ARROW_SIZE * DIST / 900


def arrow_camera(n, floor):
    a = np.radians(3.0); at = np.array([-0.20, 0, floor + 0.62]); return np.repeat((at + DIST * np.array([0, -np.cos(a), np.sin(a)]))[None], n, 0), np.repeat(at[None], n, 0)


class Glass:
    """The glass, frame by frame. c (F, 3) over the floor; lean (F, 2), spin (F) degrees."""

    def __init__(self, c, lean, spin, floor):
        self.c = np.asarray(c, float) + [0, 0, floor]; a, b = np.radians(np.asarray(lean, float)).T; self.lean = np.asarray(lean, float); self.M = (Ro.from_rotvec(np.stack([-b, a, 0 * a], 1)) * Ro.from_euler('z', np.asarray(spin, float), True)).as_matrix(); self.F = len(self.c)
        self.tip = Ro.from_rotvec(np.stack([-b, a, 0 * a], 1)).as_matrix()

    def ball(self, up=0.0):
        return self.c + self.M[:, :, 2] * (TALL + up)

    def way(self, d):
        """A direction that leans with the glass, but does not turn with it."""
        d = np.asarray(d, float); return np.einsum('fij,fj->fi', self.tip, np.broadcast_to(d, (self.F, 3)))

    def side(self, az, h, off=0.0):
        """On its side, h over the rim, az degrees round from the picture's left toward you: (where, the way out)."""
        a = np.radians(np.broadcast_to(np.asarray(az, float), (self.F,))); n = np.stack([-np.cos(a), -np.sin(a), 0 * a], 1); h = np.broadcast_to(np.asarray(h, float), (self.F,)); over = np.maximum(h - WALL, 0) / RIM; e = np.arcsin(np.clip(over, 0, 0.98)); out = n * np.cos(e)[:, None] + np.array([0, 0, 1.0]) * np.sin(e)[:, None]
        q = np.array([0, 0, 1.0]) * np.minimum(h, WALL)[:, None] + out * (RIM + off); return self.c + self.way(q), self.way(out)

    def gap(self, f, q):
        """How far points are from the glass in frame f, less than 0 inside it."""
        q = (q - self.c[f]) @ self.M[f]; r, z = np.hypot(q[:, 0], q[:, 1]), q[:, 2]; return np.minimum(np.where(z < WALL, np.maximum(r - RIM, -z), np.hypot(r, z - WALL) - RIM), np.linalg.norm(q - [0, 0, TALL], axis=1) - BALL)

    def page(self, floor):
        """As the page wants it (metres of the jar, y up, z toward you): 12 numbers a frame, the three columns of its turn and how far it has gone from its place on the base."""
        X = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float); M = X @ self.M @ X.T; c = (self.c - np.array(ON) - [0, 0, floor]) @ X.T / K; return np.concatenate([M.transpose(0, 2, 1).reshape(-1, 9), c], 1)


def base_gap(q, floor):
    """How far points are from the jar's base."""
    r, z = np.hypot(q[:, 0], q[:, 1]) - BASE, np.abs(q[:, 2] - floor - BASE_H / 2) - BASE_H / 2; return np.hypot(np.maximum(r, 0), np.maximum(z, 0)) + np.minimum(np.maximum(r, z), 0)
