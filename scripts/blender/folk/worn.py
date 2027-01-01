"""What is worn on the head: a hard hat, a guard's cap, a dust mask, glasses."""
import numpy as np

from forms import V, bump, chain, ellipsoid, smax, smin, step
import head as H

C = H.C


def hat(p):
    """A site helmet: a shell with three ridges, a peak, a gutter round the rim."""
    q = p - C - V(0, .006, .054)
    x, y, z = q.T
    d = ellipsoid(q, V(0, 0, 0), V(.2130, .2120, .1700))
    ridge = .0085 * bump(x, .0140) + .0055 * bump(np.abs(x) - .054, .0095)
    d = d - ridge * step(.040, .100, z) * step(-.205, -.150, y) * step(.205, .150, y)
    shell = np.maximum(np.abs(d + .0035) - .0040, -z)
    front = step(.06, -.10, y)
    out_r = np.sqrt((x / .2270) ** 2 + (y / (.2280 + .0330 * front)) ** 2)
    r = np.hypot(x, y)
    out = r * (1 - 1 / np.maximum(out_r, 1e-6))
    inn = np.sqrt((x / .2060) ** 2 + (y / .2050) ** 2)
    inn = r * (1 - 1 / np.maximum(inn, 1e-6))
    drop = .16 * np.maximum(-y - .150, 0) + .04 * np.maximum(np.abs(x) - .17, 0)
    brim = smax(smax(out, -inn, .002), np.abs(z - .004 + drop) - .0050, .0045)
    lip = np.sqrt(out ** 2 + (z - .0065 + drop) ** 2) - .0052
    badge = np.maximum(ellipsoid(q, V(0, -.196, .070), V(.0270, .030, .0200)), d - .0052)
    return np.minimum(smin(smin(shell, brim, .010), lip, .003), np.where(y < 0, badge, 9))


def cap(p):
    """Six panels, a button, a curved peak."""
    q = p - C - V(0, .006, .062)
    x, y, z = q.T
    d = ellipsoid(q, V(0, 0, 0), V(.2070, .2060, .1560))
    a = np.arctan2(y, x)
    seam = bump(np.sin(a * 3) * np.hypot(x, y) / 3, .0016)
    shell = np.maximum(np.abs(d + .0030 + .0020 * seam) - .0036, -z)
    band = np.maximum(np.abs(ellipsoid(q * V(1, 1, .25), V(0, 0, 0), V(.2078, .2068, .1560))) - .0042, np.abs(z - .012) - .013)
    curve = -.0040 - 1.9 * x * x * step(-.10, -.22, y) + .05 * (y + .19)
    peak = np.sqrt((x / .128) ** 2 + ((y + .165) / .128) ** 2)
    r = np.hypot(x, y + .165)
    flat = smax(smax(r * (1 - 1 / np.maximum(peak, 1e-6)), y + .150, .01), np.abs(z - curve - .006) - .0050, .0040)
    button = ellipsoid(q, V(0, 0, .1560), V(.0120, .0120, .0060))
    return np.minimum(smin(smin(shell, band, .003), flat, .006), button)


def mask(p):
    """A moulded dust mask over the nose and the chin, pleated, with two bands."""
    q = p - C
    x, y, z = q.T
    ax = np.abs(x)
    skin = H.face(q)
    dome = smin(skin, ellipsoid(q, V(0, -.140, -.086), V(.070, .076, .060)), .035) - .0080
    pleat = .0026 * (np.sin(np.clip((z + .128) / .026, 0, 3.2) * np.pi) ** 2 - .4) * (y < -.10)
    sh = np.abs(dome - pleat) - .0034
    e = np.sqrt((x / .092) ** 2 + ((z + .088) / (.060 - .012 * (ax / .092) ** 2)) ** 2) - 1
    sh = smax(sh, np.maximum(e * .066, y + .02), .005)
    rim = np.maximum(np.maximum(np.abs(dome) - .0050, np.abs(e * .066 + .0035) - .0036), y + .02)
    clip_ = np.maximum(np.maximum(np.abs(dome - .0035) - .0024, np.abs(z + .0405 + 3.0 * x * x) - .0036), np.maximum(ax - .030, y + .02))
    bands = None
    for z0, s in ((-.066, .50), (-.108, .46)):
        b = np.maximum(np.abs(H.skull(q) - .0115 * step(-.13, -.02, y) - .0030) - .0028, np.abs(z - z0 - s * (y + .10) * .6) - .0052)
        bands = b if bands is None else np.minimum(bands, b)
    bands = np.maximum(bands, np.where(y < 0, .080 - ax, -1))
    bands = np.maximum(bands, -(e * .066))
    return np.minimum(np.minimum(smin(sh, rim, .003), clip_), bands)


def _frame():
    """Round frames standing just off the eyes."""
    c = H.EC - H.EN * H.EYE_IN + H.EN * .0300
    return c, H.ES, H.EU


def glasses(p):
    q = p - C
    m = np.column_stack([np.abs(q[:, 0]), q[:, 1], q[:, 2]])
    c, side, up = _frame()
    o = m - c
    u, v, w = o @ side, o @ up, o @ H.EN
    r = np.sqrt((u / .0480) ** 2 + (v / .0520) ** 2)
    ring = np.sqrt(((r - 1) * .050) ** 2 + w ** 2) - .0042
    a = c - side * .0470 + up * .010
    b = V(0, a[1] - .0060, a[2] + .005)
    bridge = chain(m, [a, b], [.0036, .0036], .002)
    hinge = c + side * .0470 + up * .012
    arm = chain(m, [hinge, V(.1790, -.060, hinge[2] + .002), V(.1900, .010, -.004)], [.0036, .0032, .0030], .004)
    return np.minimum(np.minimum(ring, bridge), arm)
