"""Where things are in About: the page's headline and he in one room.

The page measures in em of the headline (src/sections/about-layers.js: 1em = its type size) from its top left corner; he is in units.
The words stand on the plane y = 0; 1em is 0.24 there, as in the poses that were signed off."""
import numpy as np

EM = 0.24
MID, FLOOR = 5.92, 4.25                 # em: what is straight ahead of the camera, and the floor under the words
WORD = (2.3824, 1.785)                  # where "system," starts, on its line
NAIL = (0.20, 0.30)                     # what it turns about, from there: right, up
M_, COMMA = (1.955, 2.5825), (2.656, 2.808)      # its "m" and its comma, from there
TOP, TAIL = 0.6075, -0.130              # how high the "m" is, how far the comma hangs
OUT, LEFT_ = 5.5, 1.6                   # degrees: as he finds it, and what is left after the lift
BOX, PX = (4.31, -1.02, 8.16, 4.98), 180      # em: what the finished pictures of him show (all he does, and a margin); pixels to an em
EYE, AWAY, LENS = 0.75, 4.5, 50.0       # the camera: over the floor, from the words; 1em is LENS / 24 * height * EM / AWAY pixels


def world(ex, ey, floor):
    """em on the page (right, down) -> his room."""
    return np.stack(np.broadcast_arrays((np.asarray(ex, float) - MID) * EM, 0.0, floor + (FLOOR - np.asarray(ey, float)) * EM), -1)


def on_word(right, up, tilt, floor):
    """A place on the word (em from its start, on its line), with the word turned by tilt degrees (its end down)."""
    a = np.radians(tilt); r, u = right - NAIL[0], up - NAIL[1]; return world(WORD[0] + NAIL[0] + r * np.cos(a) + u * np.sin(a), WORD[1] - NAIL[1] + r * np.sin(a) - u * np.cos(a), floor)


def view(px=PX):
    """The camera of the finished pictures: level, as for the clay, but it takes only BOX. size (px), lens (24 mm high), axis (where straight ahead is: 0..1 right, down)."""
    w, h = (round((BOX[2 + i] - BOX[i]) * px) for i in (0, 1)); return dict(size=np.array([w, h]), lens=24 * px / EM * AWAY / h, axis=np.array([(MID - BOX[0]) * px / w, (FLOOR - EYE / EM - BOX[1]) * px / h]))


def camera(n, floor):
    e = np.repeat([[0.0, -AWAY, floor + EYE]], n, 0); return e, e * [1, 0, 1]
