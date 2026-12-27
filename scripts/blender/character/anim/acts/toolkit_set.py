"""Where things are in Toolkit: he stands behind the line over the three lists as at a counter (src/sections/toolkit-cameo.js).

SIZE px of the page to a unit of him (1.27 tall). The line is LINE over his floor, and its front edge EDGE nearer to us than the middle of him; what is behind it and under it is not
seen. The camera looks straight at the line: it stays one thin line however far he reaches over it."""
import numpy as np

SIZE, LENS, W, H, UNIT = 430.0, 85.0, 1440, 900, 88.0      # UNIT: px of what the page's script counts in
LINE, EDGE = 0.488, -0.135


def camera(n, floor):
    at = np.array([0, 0, floor + LINE]); loc = at + [0, -LENS / 24 * H / SIZE, 0]; return np.repeat(loc[None], n, 0), np.repeat(at[None], n, 0)


def see(p, floor):
    """Points of his world, where the page's script has them: units to the right of his place and under the line."""
    p = np.asarray(p, float); d = LENS / 24 * H / SIZE; k = d / (d + p[..., 1]) * SIZE / UNIT; return np.stack([p[..., 0] * k, (floor + LINE - p[..., 2]) * k], -1)
