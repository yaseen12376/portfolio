"""
What people carry, each made round the hand that holds it: x toward the
thumb, y out of the back of the hand, z up the arm (clothes._hand_space).
A closed hand holds along x, through GRIP; an open one on its palm.
"""
import numpy as np

from forms import V, box, bump, chain, ellipsoid, folds, length, rot, segment, smax, smin, step
import clothes as K

G = K.GRIP


def _rope(a, side):
    z, y = -.1590, .0040 + side * .030
    return chain(a, [V(-.044, y, z), V(-.037, y * .7 - .004, -.105), V(-.022, -.0190, G[2] - .002), V(.022, -.0190, G[2] - .002), V(.037, y * .7 - .004, -.105), V(.044, y, z)], [.0036] * 6, .004)


def bag(a):
    """A paper carrier, open at the top, a fold along its sides."""
    c = V(0, .0040, -.2520)
    q = a - c
    wide = .094 + .0030 * np.cos(q[:, 2] * 22)
    thin = .036 - .0090 * bump(q[:, 0], .2) * step(.02, .095, q[:, 2]) * 0
    side = .0100 * bump(q[:, 1], .012) * step(-.07, .07, q[:, 2])                   # the gusset goes in
    d = smax(smax(np.abs(q[:, 0]) - wide + side, np.abs(q[:, 1]) - thin, .005), np.abs(q[:, 2]) - .100, .004)
    hollow = np.maximum(np.maximum(np.abs(q[:, 0]) - wide + side + .0045, np.abs(q[:, 1]) - thin + .0040), .060 - q[:, 2])
    d = smax(d, -hollow, .0015)
    return d + .0010 * bump(q[:, 2] - .078, .0012) + .0010 * bump(q[:, 2] + .070, .0012)


def tissue(a):
    """What it was wrapped in, looking out."""
    q = a - V(0, .0040, -.1560)
    top = .010 + .010 * np.sin(q[:, 0] * 130) * np.cos(q[:, 1] * 120 + 1) + .008 * np.sin(q[:, 0] * 61 + 2)
    return np.maximum(np.maximum(np.maximum(np.abs(q[:, 0]) - .083, np.abs(q[:, 1]) - .028), q[:, 2] - top), -.030 - q[:, 2])


def ropes(a):
    return np.minimum(_rope(a, 1), _rope(a, -1))


def _phone_space(a):
    return rot(a - V(.0020, -.0350, -.0930), 'x', -9)


def phone(a):
    q = _phone_space(a)
    d = box(q, V(0, 0, 0), V(.0265, .0046, .0520), .0042)
    return np.minimum(d, box(q, V(.0130, .0050, .0370), V(.0090, .0028, .0100), .0022))


def screen(a):
    q = _phone_space(a)
    return box(q, V(0, -.0040, 0), V(.0243, .0012, .0490), .0008)


def card(a):
    q = rot(a - V(.0130, -.0330, -.1120), 'x', -14)
    return box(q, V(0, 0, 0), V(.0300, .0016, .0200), .0012) - .0005 * step(.0012, -.0012, np.maximum(np.abs(q[:, 0] + .013) - .006, np.abs(q[:, 2] - .002) - .0045))


def hanger(a):
    """A wooden hanger, its hook through the closed hand."""
    q = a - V(0, G[1], 0)
    hook = chain(q, [V(-.0100, 0, G[2] - .008), V(-.0090, 0, G[2] + .004), V(.0020, 0, G[2] + .008), V(.0100, 0, G[2] - .001), V(.0020, 0, G[2] - .014), V(0, 0, -.1050)], [.0026] * 6, .003)
    m = np.column_stack([np.abs(q[:, 0]), q[:, 1], q[:, 2]])
    return smin(hook, chain(m, [V(0, 0, -.1060), V(.050, 0, -.1180), V(.092, 0, -.1420)], [.0070, .0064, .0056], .006), .004)


GARMENT_FOLDS = [([V(.03, 0, -.16), V(.020, 0, -.24), V(.030, 0, -.34)], .012, .0045), ([V(-.04, 0, -.17), V(-.046, 0, -.26), V(-.040, 0, -.36)], .013, .0050), ([V(-.005, 0, -.20), V(-.012, 0, -.28), V(-.004, 0, -.37)], .011, .0040), ([V(.070, 0, -.20), V(.066, 0, -.28), V(.072, 0, -.36)], .011, .0042)]


def garment(a):
    """A shirt on it: sleeves hanging, a round neck, a hem that waves."""
    q = a - V(0, G[1], 0)
    m = np.column_stack([np.abs(q[:, 0]), q[:, 1], q[:, 2]])
    wave = .0050 * np.sin(q[:, 0] * 75) * step(-.18, -.36, q[:, 2])
    y = q[:, 1] - wave
    top = -.1120 - .30 * np.maximum(m[:, 0] - .030, 0)
    body = smax(smax(m[:, 0] - (.094 + .010 * step(-.2, -.38, q[:, 2])), q[:, 2] - top, .016), -.380 - q[:, 2], .006)
    d = smax(body, np.abs(y) - .0150, .014)
    arm = chain(np.column_stack([m[:, 0], y * 1.25, m[:, 2]]), [V(.086, 0, -.152), V(.118, 0, -.215), V(.122, 0, -.265)], [.0240, .0230, .0225], .01)
    d = smin(d, np.maximum(arm, -.262 - q[:, 2]), .012)
    d = smax(d, -(length((m - V(0, 0, -.108)) * V(1, .2, 1)) - .0300), .004)
    neck = np.sqrt((length((m - V(0, 0, -.108)) * V(1, 0, 1)) - .0310) ** 2 + (np.abs(y) - .0090) ** 2) - .0042
    d = smin(d, np.maximum(neck, q[:, 2] - top - .006), .002)
    return d - folds(q * V(1, 0, 1), GARMENT_FOLDS) + .0012 * bump(q[:, 2] + .368, .0013)


def _board_space(a):
    return rot(a - V(-.0040, -.0270, -.1350), 'x', -4)


def clipboard(a):
    return box(_board_space(a), V(0, 0, 0), V(.0680, .0030, .0900), .0024)


def sheets(a):
    q = _board_space(a)
    return np.minimum(box(q, V(0, .0036, -.006), V(.0590, .0014, .0780), .0010), box(q, V(.001, -.0036, -.006), V(.0590, .0014, .0780), .0010))


def paper(a):
    """Forms on both faces. (Their lines are in the picture only: cut into so few triangles they let the board show through.)"""
    q, d = _board_space(a), sheets(a)
    for i in range(6):
        line = np.maximum(np.abs(q[:, 2] - .050 + .021 * i) - .0016, np.maximum(-.046 - q[:, 0], q[:, 0] - (.044 - .016 * (i % 3))))
        d = d + .0008 * step(.0008, -.0008, line)
    return d


def clip(a):
    q = _board_space(a)
    return np.minimum(box(q, V(0, -.0046, .0790), V(.0240, .0030, .0095), .0026), segment(q, V(-.017, -.0072, .0850), V(.017, -.0072, .0850))[0] - .0040)         # (on the face away from the palm: the one that is read)


_T = np.radians(20)
_D, _E = V(np.cos(_T), 0, -np.sin(_T)), V(-np.sin(_T), 0, -np.cos(_T))      # along the handle, and toward the face that strikes


def hammer(a):
    """The handle, swelling where it is held."""
    q = a - G
    t = q @ _D
    d, _ = segment(q, -_D * .062, _D * .165)
    return np.maximum(d - .0080 - .0016 * np.cos(t * 62) * step(.06, .02, t), -9)


def hammer_head(a):
    q = a - G - _D * .168
    u, v, w = q @ _D, q[:, 1], q @ _E
    body = np.maximum(length(np.column_stack([u, v])) - (.0125 + .0030 * step(.028, .034, w)), np.abs(w - .012) - .030)
    claw = np.maximum(np.sqrt((u + .0015 * 0) ** 2 + (w + .018) ** 2) * 0 + np.abs(u - .22 * np.minimum(w + .015, 0) ** 2 * 60) - .0055, np.maximum(np.abs(v) - .0115, np.maximum(-.056 - w, w + .010)))
    claw = np.maximum(claw, -(np.maximum(np.abs(v) - .0030, w + .036)))
    return smin(smax(body, -9 * np.ones(len(a)), .002), claw, .006)


def broom(a):
    """The pole, the block and its ferrule."""
    q = a - G
    d = segment(q, V(.300, 0, 0), V(-.530, 0, 0))[0] - .0088
    d = np.minimum(d, ellipsoid(q, V(.302, 0, 0), V(.0125, .0105, .0105)))
    return smin(d, box(q, V(-.535, 0, 0), V(.0150, .1150, .0200), .010), .010)


def bristles(a):
    q = a - G - V(-.5820, 0, 0)
    flare = 1 + 2.2 * np.maximum(-.030 - q[:, 0] * 0 - q[:, 0] - .03, 0)
    b = np.maximum(np.maximum(np.abs(q[:, 1]) - .112 * (1 + .9 * np.maximum(.034 - q[:, 0], 0)), np.abs(q[:, 2]) - .0165 * (1 + 4 * np.maximum(.034 - q[:, 0], 0))), np.abs(q[:, 0]) - .040)
    return b + .0016 * np.cos(q[:, 1] * 520) * step(.03, .0, q[:, 0])


_NECK = [V(.020, -.0200, -.0640), V(.052, -.0200, -.0700), V(.064, -.0200, -.1020), V(.058, -.0200, -.1420)]


def torch(a):
    """A welding gun: a grip, a swan neck, its cable."""
    d = chain(a, [V(-.060, -.0200, -.0640), V(.040, -.0200, -.0650)], [.0100, .0106])
    d = d - .0010 * np.cos(a[:, 0] * 420) * step(.045, .03, np.abs(a[:, 0] + .01))
    d = smin(d, chain(a, [V(-.058, -.0200, -.0640), V(-.100, -.0180, -.0500), V(-.120, -.0120, -.0100)], [.0068, .0062, .0060], .01), .004)
    return smin(d, chain(a, _NECK, [.0062] * 4, .012), .004)


def nozzle(a):
    u = V(-.15, 0, -1) / np.sqrt(1.0225)
    e, _ = segment(a, _NECK[-1], _NECK[-1] + u * .034)
    return e - .0105


def carton(p):
    """A box held against the chest (the figure's own space)."""
    q = p - V(0, -.2850, .7600)
    d = box(q, V(0, 0, 0), V(.1420, .1050, .0950), .005)
    d = d - .0014 * step(.0010, -.0010, np.abs(q[:, 0]) - .0240) * (np.abs(q[:, 2]) > .05)                 # tape
    d = d + .0024 * bump(q[:, 0], .0014) * (q[:, 2] > .09) + .0012 * bump(np.abs(q[:, 2]) - .0780, .0012) * (q[:, 1] < -.1)
    return d
