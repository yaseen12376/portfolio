"""Aim his eyes by angles in the head, not at a point.

In Work the store is so far below him that eyes on a real point in it turn
46 degrees aside and 40 to 49 down: past what eyes do, and behind the lower
lids for a camera 35 degrees above his face (the first lit stills had white
eyes). So the look is set as angles in the head, chosen for how it reads from
the page, and turned into the point build_hero aims the eyes at."""
import math
import numpy as np
from rigfk import pose, REST
import figure as FG


def gaze_point(rot, loc, az, pitch, dist=6.0):
    """A world point `az` degrees toward his left and `pitch` up, out of the head."""
    P = pose({b: tuple(v) for b, v in rot.items()}, {b: tuple(v) for b, v in loc.items()})
    M = P['head'] @ np.linalg.inv(REST['head'])
    mid = 0.5 * (np.array(FG.eyeball_center(1), float) + np.array(FG.eyeball_center(-1), float))
    a, p = math.radians(az), math.radians(pitch)
    d = np.array([math.sin(a) * math.cos(p), -math.cos(a) * math.cos(p), math.sin(p)])
    return [round(float(x), 4) for x in M[:3, :3] @ (mid + dist * d) + M[:3, 3]]
