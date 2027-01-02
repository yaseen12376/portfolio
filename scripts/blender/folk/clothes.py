"""
The clothes, cut as real ones are: a knitted sweater with cables, a hoodie,
dungarees over a tee, a shirt under a knitted vest, and a site worker's
things. Each garment has thickness, hems, ribs and folds where a body makes
them. The joints are the page's (people.py BASE), so every clip fits.
"""
import numpy as np

from forms import V, MIRROR, around, both_sides, box, bump, chain, ellipsoid, folds, length, mirrored, profile, segment, smax, smin, step, unit, upright

J = {'neck': V(0, .012, .955), 'sh.L': V(.162, .012, .900), 'el.L': V(.200, .020, .720), 'wr.L': V(.212, 0, .565),
     'hp.L': V(.082, 0, .560), 'kn.L': V(.088, -.010, .300), 'an.L': V(.090, .008, .075)}
for _k in list(J):
    if _k.endswith('.L'):
        J[_k[:-1] + 'R'] = J[_k] * MIRROR
SIDE = {'L': 1, 'R': -1}


def _flip(p, s):
    return p if s == 'L' else p * MIRROR


# ---------------------------------------------------------------- above the belt

# Half-widths from the hem to the neck (z, across, deep, how far back): soft shoulders, a little belly.
TORSO = profile([(.548, .149, .128, 0), (.580, .150, .129, 0), (.620, .147, .129, -.002), (.680, .138, .125, -.002), (.740, .131, .118, .001), (.800, .131, .113, .004), (.835, .136, .110, .006),
                 (.872, .134, .103, .010), (.903, .116, .091, .012), (.932, .091, .079, .012), (.962, .071, .068, .012), (.990, .068, .065, .012)])

ARM = lambda s: [J['sh.' + s] + V(-.072, 0, -.028) * V(SIDE[s], 1, 1), J['sh.' + s] + V(-.014, 0, -.050) * V(SIDE[s], 1, 1), J['el.' + s] + V(.006, 0, 0) * V(SIDE[s], 1, 1), J['wr.' + s]]


def torso(p):
    return upright(p, TORSO, 2.15)


def rib(a, n, h):
    return h * (np.abs(np.cos(a * n / 2)) ** 0.7 - 0.5)


TORSO_FOLDS = mirrored([
    ([V(.100, -.095, .845), V(.050, -.118, .790), V(-.010, -.120, .755)], .0110, .0036),
    ([V(.125, -.085, .800), V(.085, -.108, .735), V(.030, -.122, .690)], .0125, .0046),
    ([V(.135, -.055, .745), V(.115, -.095, .690), V(.070, -.122, .645)], .0115, .0050),
    ([V(.135, .030, .780), V(.120, .085, .720), V(.060, .122, .670)], .0130, .0048),
    ([V(.100, .090, .850), V(.050, .115, .800), V(.000, .118, .765)], .0120, .0036),
    ([V(.147, -.020, .700), V(.140, -.060, .650), V(.115, -.100, .625)], .0105, .0048),
    ([V(.145, .040, .660), V(.120, .090, .632), V(.070, .122, .628)], .0105, .0046)], .006, 4)


def _sleeve_folds(s, amount=1.0):
    """Folds round the crook of the elbow, and where the sleeve gathers over its cuff."""
    k, e, w = SIDE[s], J['el.' + s], J['wr.' + s]
    at = lambda x, y, z: V(x * k, y, z)
    r = np.random.default_rng(7 if k > 0 else 9)
    u = unit(w - e)
    st = []
    for i, z in enumerate((.036, .010, -.018)):
        c = e + V(0, 0, z)
        st.append(([c + at(-.045, -.028, .004 * i), c + at(-.012, -.056, -.004), c + at(.036, -.036, .010 + .004 * i)], .0092, .0058 * amount * r.uniform(.8, 1.2)))
    for i, (z, h) in enumerate(((.034, 0), (.056, 1), (.080, 0))):
        c, g = w - u * z, r.uniform(-.5, .5) + (np.pi if h else 0)
        st.append(([c + np.cos(g + q) * V(.050, 0, 0) + np.sin(g + q) * V(0, .050, 0) + u * .006 * np.sin(2 * q) for q in np.linspace(-1.5, 1.5, 6)], .0086, .0056 * amount * r.uniform(.8, 1.2)))
    st.append(([at(.132, -.050, .880), at(.168, -.058, .830), at(.190, -.036, .785)], .0120, .0046 * amount))
    st.append(([at(.130, .062, .870), at(.168, .068, .815), at(.195, .055, .770)], .0125, .0046 * amount))
    return st


_FOLDS = {}


def sleeve(p, s, radii=(.046, .0570, .0515, .0460), cuff='rib', drape=1.0, tight=.0045):
    """One sleeve, from inside the shoulder to the wrist."""
    key = (s, drape)
    if key not in _FOLDS:
        _FOLDS[key] = _sleeve_folds(s, drape)
    c = chain(p, ARM(s), list(radii), .03)
    e, w = J['el.' + s], J['wr.' + s]
    a, along = around(p, e, w)
    L = length(w - e)
    inside = np.zeros(len(p))
    near = c < .03
    if near.any():
        inside[near] = folds(p[near], _FOLDS[key])
    if cuff == 'rib':
        k = step(L - .021, L - .015, along)
        c = c - .0065 * bump(along - (L - .034), .022) * (1 - k) + k * tight - k * rib(a, 30, .0018) - inside * (1 - k)
        c = c + .0024 * bump(along - (L - .018), .0022)
        return np.maximum(c, along - (L + .020))
    if cuff == 'shirt':
        k = step(L - .022, L - .019, along)
        c = c + .0080 * step(L - .060, L - .022, along) * (1 - k) + k * .0035 - inside * (1 - k)
        c = c + .0022 * bump(along - (L - .020), .0016) + .0014 * bump(along - (L + .012), .0012)
        button = length(p - (w + V(0, -.0475, .006))) - .0050
        return np.minimum(np.maximum(c, along - (L + .016)), button)
    # a tee's: cut above the elbow, with a turned hem
    b, top = around(p, J['sh.' + s] + V(-.010, 0, -.040) * V(SIDE[s], 1, 1), e)
    hem = .098
    c = c - .0030 - .0035 * step(.03, hem, top)
    c = smax(c, top - hem, .003) + .0016 * bump(top - (hem - .012), .0014)
    return c


def _neckband(p, z=.955, r=.072, thick=.0115, tall=1.25, dip=.0, ribs=58):
    """A ring of ribbing round the neck, lower in front by `dip`."""
    x, y = p[:, 0], p[:, 1] - .012
    zz = z - dip * step(-.02, .07, -y)
    d = np.sqrt((np.hypot(x, y / .96) - r) ** 2 + ((p[:, 2] - zz) / tall) ** 2) - thick
    return d - rib(np.arctan2(y, x), ribs, .0014)


def _low(p, d, z):
    """The body of a garment ends at its neckband."""
    return smax(d, p[:, 2] - z + .25 * np.maximum(-(p[:, 1] - .012), 0), .003)


def _hem(p, d, z=.604, ribs=70, amount=.0018, pinch=.0030):
    """A ribbed band at the foot of a knitted thing, and the line where it joins."""
    k = step(z + .004, z - .002, p[:, 2])
    a = np.arctan2(p[:, 1], p[:, 0] * .8)
    d = d + k * pinch * .4 - k * rib(a, ribs, amount) + .0030 * bump(p[:, 2] - z, .0024)
    return smax(d, .564 - p[:, 2], .006)


def _cable(u, v, w=.0125, period=.060, h=.0040):
    """A cable: two cords crossing over and under (u across, v along)."""
    out = np.full(len(u), -1.0)
    for k in (0, 1):
        ph = 2 * np.pi * v / period + np.pi * k
        x = u - w * .42 * np.sin(ph)
        over = .70 + .30 * np.cos(ph)
        out = np.maximum(out, np.sqrt(np.clip(1 - (x / (w * .56)) ** 2, 0, 1)) * over)
    side = .45 * bump(np.abs(u) - w * 1.30, .0016)
    well = -.30 * step(w * 1.55, w * 1.15, np.abs(u))
    return h * (np.maximum(out, side) * step(w * 1.55, w * 1.35, np.abs(u)) + well)


def _across(p):
    """How far round the body from the middle of the front (or the back), in metres."""
    a = np.arctan2(p[:, 0], np.abs(p[:, 1] - .004))
    return a * .128


def _set_in(p, d, s, c, soft=.060):
    """A sleeve set into the body: free below the armpit, one soft line at the shoulder."""
    return smin(d, c, .004 + soft * step(.775, .865, p[:, 2]))


def over(p):
    """The body with its shoulders filled out by the sleeves: what a vest or a strap lies on."""
    d = torso(p)
    near = p[:, 2] > .80
    if near.any():
        q = p[near]
        k = .004 + .060 * step(.775, .865, q[:, 2])
        for s in 'LR':
            d[near] = smin(d[near], chain(q, ARM(s), [.046, .0560, .0515, .0460], .03) + .05 * step(.850, .800, q[:, 2]), k)
    return d


def sweater(p):
    """Chunky knit, a rolled neck, cables down the front, the back and the sleeves."""
    front = step(.600, .625, p[:, 2])
    d = torso(p) - folds(p, TORSO_FOLDS) * front * .75
    u, z = _across(p), p[:, 2]
    keep = front * step(.925, .890, z)
    for c in (0.0, .0480, -.0480):
        d = d - _cable(u - c * (1 - .30 * step(.78, .94, z)), z + 4 * c, h=.0042) * keep
    d = _hem(p, d)
    for s in 'LR':
        c = sleeve(p, s)
        a, al = around(_flip(p, s), J['sh.L'] + V(0, 0, 0), J['el.L'])
        d = _set_in(p, d, s, c)
    roll = _neckband(p, .958, .0735, .0150, 1.15, .006, 54)
    return smin(d, roll, .004)


HOOD_FOLDS = mirrored([([V(.02, .150, .905), V(.055, .140, .900), V(.090, .100, .915)], .010, .005), ([V(.00, .145, .935), V(.05, .130, .935), V(.085, .085, .945)], .009, .004)], .002, 2)


def hoodie(p):
    """Heavy fleece: a hood lying on the shoulders, a pouch pocket, ribbed hems."""
    z = p[:, 2]
    d = torso(p) - .0035 * step(.60, .64, z) - folds(p, TORSO_FOLDS) * step(.600, .625, z) * 1.05
    d = _hem(p, d, ribs=64)
    for s in 'LR':
        d = _set_in(p, d, s, sleeve(p, s, (.048, .0595, .0535, .0480), drape=1.15))
    m = both_sides(p)
    # The pouch: a flat pocket with slanted mouths and a stitched edge.
    wide = .078 - .030 * step(.655, .715, z)
    edge = np.maximum(np.maximum(m[:, 0] - wide, z - .722), .618 - z)
    on = step(.0020, -.0020, edge) * (p[:, 1] < 0)
    d = d - .0050 * on + .0018 * bump(edge + .0060, .0013) * (p[:, 1] < 0)
    # The hood: a soft collar crossing in front, and the bag of it behind.
    y = p[:, 1] - .012
    lift = .950 - .034 * step(.0, .075, -y) + .008 * step(.0, .06, y)
    ring = np.sqrt((np.hypot(p[:, 0], y) - .0800) ** 2 + ((z - lift) / 1.45) ** 2) - .0165
    bag = smax(ellipsoid(p, V(0, .100, .925), V(.108, .066, .060)), -ellipsoid(p, V(0, .068, .985), V(.066, .050, .062)), .014) - folds(p, HOOD_FOLDS)
    hood = smin(ring, bag, .020)
    hood = hood + .0018 * bump(np.hypot(p[:, 0], y) - .0690, .0016) * (z > lift)
    return smin(_low(p, d, .950), hood, .006)


def strings(p):
    """The hoodie's two cords, knotted at their ends."""
    m = both_sides(p)
    front = -_front(.033, np.array([.895, .860, .825, .800]))
    pts = [V(.024, -.095, .918)] + [V(.030 + .002 * i, -y - .0045, zz) for i, (y, zz) in enumerate(zip(front, (.895, .860, .825, .800)))]
    d = chain(m, pts, [.0036] * 5, .003)
    return smin(d, ellipsoid(m, pts[-1] + V(0, 0, -.004), V(.0052, .0052, .0090)), .002)


def _front(x, z, f=None, back=False):
    """Where the front (or the back) of a garment is at (x, z)."""
    f = f or (lambda q: torso(q) - .0035)
    z = np.atleast_1d(np.asarray(z, float))
    x = np.broadcast_to(x, z.shape)
    k = -1 if back else 1
    y = np.full(z.shape, -.30 * k)
    for _ in range(40):
        y = y + k * np.clip(f(np.column_stack([x, y, z])), -.02, .02) * .9
    return y


def tee(p):
    """Under the dungarees: a soft long-sleeved jersey with a round neck."""
    d = torso(p) + .0030 - folds(p, TORSO_FOLDS) * step(.600, .625, p[:, 2]) * .5
    for s in 'LR':
        d = _set_in(p, d, s, sleeve(p, s, (.045, .0545, .0500, .0440), drape=.9))
    d = d + .0100 * step(.700, .670, p[:, 2])            # (tucked in)
    return smin(_low(p, d, .946), _neckband(p, .940, .0760, .0088, 1.1, .012, 60), .004)


def _neck_of_v(p, wide=.014, slope=.62, foot=.800):
    """Inside a V-shaped opening at the front: under zero."""
    return np.maximum(np.maximum(wide + slope * np.maximum(p[:, 2] - foot, 0) * 0 + np.abs(p[:, 0]) - wide - slope * (p[:, 2] - foot), p[:, 1] - .004), foot - p[:, 2])


def _armhole(p, r=.064, z=.842, x=.094):
    """Inside an armhole: under zero."""
    ax, zz = np.abs(p[:, 0]), p[:, 2]
    hole = smax(length(np.column_stack([p[:, 1] - .010, (zz - z) / 1.45])) - r, x - ax, .016)
    end = .118 + .010 * step(.93, .86, zz) + .110 * step(.806, .752, zz)        # past the shoulder there is only sleeve
    return smin(hole, .9 * (end - ax), .012)


def shirt(p):
    """A pressed shirt: a collar with points, a button band, proper cuffs."""
    d = torso(p) + .0030 - folds(p, TORSO_FOLDS) * step(.600, .625, p[:, 2]) * .35
    d = np.maximum(d + .0120 * step(.612, .596, p[:, 2]), .580 - p[:, 2])       # (tucked in)
    for s in 'LR':
        d = _set_in(p, d, s, sleeve(p, s, (.046, .0560, .0515, .0460), 'shirt', .95))
    y, z = p[:, 1] - .012, p[:, 2]
    stand = np.maximum(np.abs(np.hypot(p[:, 0], y / .97) - .0665) - .0026, np.abs(z - .968) - .018)
    band = np.maximum(np.maximum(np.abs(p[:, 0]) - .0110, torso(p) - .0005), p[:, 1])
    d = np.minimum(_low(p, d, .962), np.maximum(np.maximum(band, .79 - z), z - .945))
    return smin(d, stand, .003)


def collar(p):
    """The leaf folds over the stand and ends in two points in front."""
    m, y, z = both_sides(p), p[:, 1] - .012, p[:, 2]
    r = np.hypot(p[:, 0], y / .97)
    a = np.arctan2(m[:, 0], -y)          # 0 in front
    low = .950 - .034 * bump(a - .62, .46) + .004 * step(.9, 2.4, a)
    cone = np.abs(r - (.0715 + .46 * (.988 - z))) * .90 - .0028
    leaf = smax(smax(cone, z - .988, .003), low - z, .003)
    leaf = np.maximum(leaf, .062 * 1.0 * (.16 - a))
    leaf = leaf + .0012 * bump(z - low - .0050, .0010)
    return leaf


def under_waistcoat(p):
    """Where the vest hides the shirt for certain: there the shirt is left out."""
    z = p[:, 2]
    d = np.maximum(over(p) - .0045, np.maximum(-(_armhole(p, .0690, .838, .088) - .022), -(_neck_of_v(p) - .024)))
    return np.maximum(d, z - .910)


def under_bib(p):
    """The same for the tee under the dungarees."""
    z, m = p[:, 2], both_sides(p)
    front = np.maximum(np.maximum(m[:, 0] - (.072 - .018 * step(.66, .84, z)), z - .824), p[:, 1])
    return np.maximum(over(p) - .0045, np.minimum(front, z - (.636 + .040 * step(.02, .10, p[:, 1]))))


def under_vest(p):
    """And for the worker's sweatshirt under the hi-vis."""
    z = p[:, 2]
    d = np.maximum(over(p) - .0110, np.maximum(-(_armhole(p, .0720, .838, .086) - .022), -(_neck_of_v(p, .018, .55, .808) - .024)))
    return np.maximum(d, np.maximum(z - .910, .603 - z))


def buttons(p):
    """Three down the front of the knitted vest."""
    d = None
    for z in (.772, .722, .672):
        y = _front(0.0, z, lambda q: torso(q) - .0135)[0]
        e = ellipsoid(p, V(0, y - .0006, z), V(.0062, .0030, .0062))
        d = e if d is None else np.minimum(d, e)
    return d


def waistcoat(p):
    """A fine-knit vest over the shirt: a deep V, ribbed edges."""
    z = p[:, 2]
    body = over(p)
    shell = body - .0085 - folds(p, TORSO_FOLDS) * step(.600, .625, z) * .7
    shell = smax(_hem(p, shell, .622, 76, .0015), .592 - z, .004)
    hole, vee = _armhole(p, .0690, .838, .088), _neck_of_v(p)
    edge = np.minimum(np.abs(hole), np.abs(vee))
    shell = shell - .0026 * step(.0125, .0095, edge) + .0018 * bump(edge - .0120, .0014)
    d = smax(shell, -(body + .004), .002)
    d = smax(d, -hole, .004)
    d = smax(d, -vee, .004)
    placket = .0016 * step(.0105, .0085, np.abs(p[:, 0])) * (p[:, 1] < 0) * step(.81, .795, z)
    return np.maximum(d - placket, z - .935)


def sweatshirt(p):
    """A worker's: loop-back cotton, raglan seams, a crew neck."""
    z = p[:, 2]
    d = torso(p) + .0005 - folds(p, TORSO_FOLDS) * step(.600, .625, z)
    d = _hem(p, d, ribs=66)
    for s in 'LR':
        d = _set_in(p, d, s, sleeve(p, s, (.047, .0570, .0515, .0465), drape=1.1))
    m = both_sides(p)
    for sy in (-1, 1):
        seam, _ = segment(m, V(.070, .012 + sy * .060, .945), V(.142, .012 + sy * .052, .800))
        d = d + .0022 * bump(seam, .0020)
    return smin(_low(p, d, .950), _neckband(p, .944, .0755, .0105, 1.15, .010, 56), .004)


# ---------------------------------------------------------------- below the belt

HIPS = profile([(.428, .060, .056, .002), (.460, .104, .083, .007), (.500, .130, .102, .006), (.545, .135, .111, .004), (.600, .128, .105, .001), (.640, .123, .101, 0)])


def _leg(p, s, radii, break_folds=1.0, flare=0.0):
    k = SIDE[s]
    at = lambda x, y, z: V(x * k, y, z)
    c = chain(p, [J['hp.' + s] + at(-.004, -.006, .014), J['kn.' + s] + V(0, .002, 0), J['an.' + s] + V(0, -.004, -.018)], list(radii), .0006)      # (a blend swells the knee, and on dark cloth that shows as a pale band)
    near = c < .03
    st = []
    for i, (z, a0) in enumerate(((.106, 0), (.138, 2.6))):      # the break over the shoe (soft: on dark cloth a sharp one reads as a stripe)
        cc = V(J['an.' + s][0], J['an.' + s][1] - .002, z)
        st.append(([cc + V(np.cos(a0 + q) * .058, np.sin(a0 + q) * .058, .010 * np.sin(1.5 * q)) for q in np.linspace(-1.7, 1.7, 6)], .0135, (.0036 - .0006 * i) * break_folds))
    for z, h in ((.316, .0022), (.280, .0026)):                  # behind the knee
        st.append(([at(.045, .045, z), at(.090, .062, z - .006), at(.140, .035, z + .008)], .0135, h))
    st += [([at(.010, -.096, .512), at(.050, -.094, .496), at(.105, -.080, .492)], .0125, .0020), ([at(.018, .098, .490), at(.060, .098, .470), at(.112, .072, .466)], .0130, .0024)]
    f = np.zeros(len(p))
    if near.any():
        f[near] = folds(p[near], st)
    return c - f


def trousers(p, kind='chino'):
    """chino: turned up. jeans: stitched, turned up once. cargo: pockets at the thighs, patches at the knees."""
    radii = {'chino': (.0710, .0600, .0535), 'jeans': (.0715, .0620, .0560), 'cargo': (.0735, .0660, .0645), 'dungaree': (.0745, .0665, .0610), 'dress': (.0700, .0590, .0525)}[kind]
    h = upright(p, HIPS, 2.25)
    z, legs = p[:, 2], None
    m = both_sides(p)
    turned = kind in ('chino', 'jeans', 'dungaree')
    for s in 'LR':
        k = SIDE[s]
        c = _leg(p, s, radii, {'dress': .7}.get(kind, 1.0))
        foot = .058 if turned else .046
        x = p[:, 0] * k
        seam = bump(p[:, 1] - .002, .0016) * (x > .105) * (z < .54)
        c = c + (.0026 if kind in ('jeans', 'dungaree') else .0018) * seam
        if turned:
            cuff = step(foot + .0330, foot + .0300, z)
            c = c - .0055 * cuff + .0016 * bump(z - foot - .0070, .0012)
        elif kind == 'dress':
            crease = bump(x - .088, .0022) * (p[:, 1] < 0) * step(.50, .44, z)
            c = c - .0028 * crease
        else:
            c = c + .0030 * bump(z - foot - .0120, .0015)
        if kind == 'cargo':
            # A pocket with a flap on the outside of the thigh, a double patch over the knee.
            q = np.column_stack([x - .088, p[:, 1], z])
            a = np.arctan2(q[:, 0], -q[:, 1])
            round_ = (a - 1.35) * .070
            pk = np.maximum(np.abs(round_) - .036, np.abs(z - .405) - .040)
            fl = np.maximum(np.abs(round_) - .038, np.abs(z - .440) - .013)
            c = c - .0075 * step(.0016, -.0016, pk) - .0030 * step(.0014, -.0014, fl) + .0014 * bump(pk + .005, .0011)
            kn = np.maximum(np.abs(q[:, 0]) * 1.0 - .038, np.abs(z - .295) - .050) + .035 * (p[:, 1] > -.015)
            c = c - .0034 * step(.0016, -.0016, kn) + .0013 * bump(kn + .005, .0011)
        c = np.maximum(c, foot - z)
        legs = c if legs is None else smin(legs, c, .012)
    d = smin(h, legs, .014 + .024 * step(.560, .450, z))      # (a belly that curves under sharply takes no light, and its cloth loses its weave there)
    if kind != 'dungaree':
        pocket, _ = segment(m, V(.075, -.100, .574), V(.126, -.045, .515))       # slanted pockets
        d = d + .0026 * bump(pocket, .0022)
    fly, _ = segment(p, V(.004, -.112, .570), V(.002, -.104, .490))
    d = d + .0016 * bump(fly, .0018)
    back = np.maximum(np.abs(m[:, 0] - .062) - .030, np.abs(z - .505) - .034)
    return d - (.0024 * step(.002, -.001, back) - .0012 * bump(back + .004, .0010)) * (p[:, 1] > .05)


def belt(p):
    d = upright(p, HIPS, 2.25)
    d = np.maximum(np.abs(d - .0045) - .0055, np.abs(p[:, 2] - .577) - .0135)
    d = d + .0010 * bump(np.abs(p[:, 2] - .577) - .0100, .0010)
    y = _front(0, .577, lambda q: upright(q, HIPS, 2.25) - .010)[0]
    frame = np.maximum(box(p, V(0, y - .002, .577), V(.0190, .0035, .0165), .003), -box(p, V(0, y - .002, .577), V(.0125, .02, .0100), .002))
    return np.minimum(d, frame)


def bib(p):
    """The front of the dungarees, the straps over the shoulders, a chest pocket."""
    z, m = p[:, 2], both_sides(p)
    off = over(p) - folds(p, TORSO_FOLDS) * step(.600, .625, z) * .35
    cloth = np.abs(off - .0075) - .0036
    front = np.maximum(np.maximum(m[:, 0] - (.084 - .018 * step(.66, .84, z)), z - .838), p[:, 1])
    rise = z - (.650 + .040 * step(.02, .10, p[:, 1]))            # the waist, higher behind
    waist = rise
    panel = np.minimum(front, waist)
    edge = np.minimum(np.abs(front), np.abs(rise))
    d = smax(cloth + .0013 * bump(edge - .0060, .0011), panel, .003)
    d = np.maximum(d, .560 - z)
    pk = np.maximum(m[:, 0] - .038, np.abs(z - .772) - .032)
    pocket = np.maximum(np.maximum(np.abs(off - .0115) - .0026, pk), p[:, 1]) + .0012 * bump(pk + .0050, .0010)
    # Straps: up from the bib's corners, over, and crossing toward the middle behind.
    back = p[:, 1] > .010
    xc = np.where(back, .018 + .076 * step(.66, .925, z), .060 + .034 * step(.835, .925, z))
    strap = np.maximum(np.abs(off - .0080) - .0036, np.abs(m[:, 0] - xc) - .0125)
    strap = np.maximum(strap, np.where(back, .668 - z, .812 - z))
    strap = strap + .0011 * bump(np.abs(m[:, 0] - xc) - .0090, .0010)
    return np.minimum(smin(d, pocket, .002), strap)


def bib_buttons(p):
    m = both_sides(p)
    y = _front(.058, .822, lambda q: torso(q) - .0125)[0]
    d = ellipsoid(m, V(.058, y - .0008, .822), V(.0095, .0042, .0095))
    return np.maximum(d, -(length(m - V(.058, y - .0052, .822)) - .0042))


# ---------------------------------------------------------------- on the feet

def _foot_space(p, s):
    a = J['an.' + s]
    q = p - V(a[0], a[1] - .053, 0)
    return q[:, 0] * SIDE[s], q[:, 1], q[:, 2]


def sneaker(p, s):
    """A canvas shoe: (upper, sole with its toe cap, laces)."""
    x, y, z = _foot_space(p, s)
    w = .0490 - .0100 * step(0, .10, y) + .0050 * bump(y + .055, .03)
    cx = -.006 * step(0, -.09, y)
    foot = ((np.abs(x - cx) / w) ** 2.4 + (np.abs(y) / .102) ** 2.8) ** (1 / 2.5)
    r = np.hypot(x, y)
    flat = r * (1 - 1 / np.maximum(foot, 1e-6))
    sole = smax(flat - .0055 + .0016 * bump(z - .019, .0016), np.abs(z - .0165) - .0155, .009)
    top = .034 + .060 * step(-.085, .035, y) - .006 * step(.05, .1, y)
    up = smax(flat + .001 + .50 * np.maximum(z - .024, 0) * step(.03, -.09, y), z - top, .036)
    up = np.maximum(up, .012 - z)
    cap = smax(up - .0022, -(-.0480 - .25 * x * x / .05 - y), .004)             # a rubber toe
    seam = bump(y - .010 - .4 * (z - .03), .0017) * (np.abs(x) > .02)
    up = up + .0018 * seam
    lace = None
    m = np.abs(x)
    for i in range(3):
        over = np.abs(up - .0016) - .0026
        e = np.maximum(over, np.abs(y + .030 - .021 * i + .10 * m) - .0036)
        e = np.maximum(e, m - .021)
        lace = e if lace is None else np.minimum(lace, e)
    return up, np.minimum(sole, cap), np.maximum(lace, .030 - z)


def boot(p, s):
    """A work boot: (upper, lugged sole, laces)."""
    x, y, z = _foot_space(p, s)
    w = .0530 - .0095 * step(0, .10, y) + .0060 * bump(y + .055, .03)
    cx = -.006 * step(0, -.09, y)
    foot = ((np.abs(x - cx) / w) ** 2.4 + (np.abs(y) / .107) ** 2.8) ** (1 / 2.5)
    r = np.hypot(x, y)
    flat = r * (1 - 1 / np.maximum(foot, 1e-6))
    a = np.arctan2(y / .107, x / w)
    lug = .0035 * step(.2, .5, np.cos(a * 22)) * step(.018, .014, z)
    sole = smax(flat - .0065 + lug, np.abs(z - .0175) - .0165, .005)
    sole = np.maximum(sole, -(np.maximum(np.abs(y - .030) - .012, z - .007)))           # the heel's step
    top = .066 + .046 * step(-.070, .010, y)
    up = smax(flat + .0005 + .14 * np.maximum(z - .034, 0) * step(.03, -.09, y) + .40 * np.maximum(z - .055, 0) * step(.0, .09, y), z - top, .032)
    up = np.maximum(up, .014 - z)
    up = up - .0030 * step(.0015, -.0015, y + .046 + .25 * x * x / .05)                 # the toe cap, over
    up = up + .0018 * bump(y - .030 - .3 * (z - .03), .0017) * (np.abs(x) > .024)
    lace = None
    for i in range(3):
        e = np.maximum(np.abs(up - .0030) - .0034, np.abs(y + .036 - .020 * i + .10 * np.abs(x)) - .0044)
        e = np.maximum(e, np.abs(x) - .024)
        lace = e if lace is None else np.minimum(lace, e)
    return up, sole, np.maximum(lace, .044 - z)


def loafer(p, s):
    """A plain polished shoe: (upper, thin sole, the strap across it)."""
    x, y, z = _foot_space(p, s)
    w = .0470 - .0095 * step(0, .10, y) + .0035 * bump(y + .055, .03)
    cx = -.006 * step(0, -.09, y)
    foot = ((np.abs(x - cx) / w) ** 2.3 + (np.abs(y) / .104) ** 2.5) ** (1 / 2.4)
    r = np.hypot(x, y)
    flat = r * (1 - 1 / np.maximum(foot, 1e-6))
    sole = smax(flat - .0040, np.abs(z - .0105) - .0095, .004)
    sole = np.maximum(sole, -(np.maximum(np.abs(y - .020) - .016, z - .006)))
    top = .032 + .046 * step(-.080, .030, y)
    up = smax(flat + .55 * np.maximum(z - .018, 0) * step(.03, -.09, y), z - top, .034)
    up = np.maximum(up, .012 - z)
    apron, _ = segment(np.column_stack([np.abs(x), y, z]), V(.026, -.050, .046), V(.030, .020, .070))
    up = up + .0018 * bump(apron, .0018)
    strap = np.maximum(up - .0028, np.abs(y + .006 - .3 * (z - .04)) - .0095)
    return up, sole, np.maximum(strap, .030 - z)


# ---------------------------------------------------------------- hands

def _hand_space(p, s):
    w = J['wr.' + s]
    q = _flip(p, s) - J['wr.L']
    u = unit(V(.05, -.03, -1.0))
    f = V(0, -1, 0.0)
    f = unit(f - u * (f @ u))
    n = np.cross(f, u)        # (away from the body: a hand that hangs has its palm to the thigh)
    return q @ np.stack([f, n, -u], 1)       # toward the thumb, out of the back of the hand, up


def hand(p, s):
    """At rest: four soft fingers a little bent, a round thumb."""
    a = _hand_space(p, s)
    d = ellipsoid(a, V(0, 0, -.042), V(.0330, .0205, .0360))
    d = smin(d, chain(a, [V(0, 0, .035), V(0, 0, -.020)], [.0250, .0235]), .018)
    for i, (x, L, r) in enumerate(((.0230, .0360, .0112), (.0078, .0405, .0116), (-.0074, .0380, .0112), (-.0216, .0300, .0100))):
        b = V(x, 0, -.060 + .002 * abs(i - 1.3))
        c = .30 + .07 * i
        e = b + L * .5 * V(.05 * (1.5 - i), -np.sin(c * .6), -np.cos(c * .6))
        g = e + L * .55 * V(.02 * (1.5 - i), -np.sin(c * 1.9), -np.cos(c * 1.9))
        d = smin(d, chain(a, [b, e, g], [r, r * .98, r * .90], .004), .0050)
    t = chain(a, [V(.0200, -.0040, -.0260), V(.0390, -.0090, -.0430), V(.0420, -.0130, -.0620)], [.0140, .0122, .0106], .005)
    return smin(d, t, .010)


GRIP = V(0, -.0200, -.0640)        # where a handle runs through the closed hand (hand space, along x)


def fist(p, s):
    """Closed round a handle that runs across the palm."""
    a = _hand_space(p, s)
    d = ellipsoid(a, V(0, .002, -.040), V(.0330, .0195, .0330))
    d = smin(d, chain(a, [V(0, 0, .035), V(0, 0, -.020)], [.0250, .0235]), .018)
    for i, (x, r) in enumerate(((.0235, .0108), (.0078, .0112), (-.0076, .0110), (-.0222, .0098))):
        pts = [V(x, .0040, -.0560), V(x, -.0030, -.0850), V(x, -.0230, -.0905), V(x, -.0400, -.0760), V(x, -.0380, -.0560)]
        d = smin(d, chain(a, pts, [r, r, r * .97, r * .94, r * .86], .004), .0035)
    t = chain(a, [V(.0180, -.0060, -.0280), V(.0300, -.0300, -.0400), V(.0140, -.0480, -.0560)], [.0135, .0118, .0104], .005)
    return smin(d, t, .005)


# ---------------------------------------------------------------- what a site asks for

def _vest_folds(p):
    """Less where the tape is sewn on: it is stiff."""
    z, m = p[:, 2], both_sides(p)
    at = np.minimum(np.minimum(np.abs(z - .645), np.abs(z - .740)), np.where(z > .74, np.abs(m[:, 0] - .066), 9))
    return (.10 + .50 * step(.014, .034, at)) * folds(p, TORSO_FOLDS)


def vest(p):
    """Hi-vis: a light shell with a zip, bound edges and a pocket for the radio."""
    z, m = p[:, 2], both_sides(p)
    d = over(p) - .0135 - .0035 * step(.66, .60, z) - _vest_folds(p)
    sh = np.abs(d) - .0028
    sh = smax(sh, .588 - z, .002)
    sh = smax(sh, z - .936, .002)
    arm, vee = _armhole(p, .0720, .838, .086), _neck_of_v(p, .018, .55, .808)
    edge = np.minimum(np.minimum(np.abs(arm), np.abs(vee)), np.abs(z - .588))
    sh = sh - .0016 * step(.0095, .0070, edge)
    sh = smax(sh, -arm, .003)
    sh = smax(sh, -vee, .003)
    zip_ = bump(np.abs(p[:, 0]) - .0032, .0012) * (p[:, 1] < 0)
    pk = np.maximum(np.abs(p[:, 0] - .066) - .026, np.abs(z - .693) - .024)
    return sh + .0018 * zip_ - .0030 * step(.0014, -.0014, pk) * (p[:, 1] < 0)


def tape(p):
    """Its reflective bands: two round, one over each shoulder."""
    z, m = p[:, 2], both_sides(p)
    d = over(p) - .0135 - .0035 * step(.66, .60, z) - _vest_folds(p)
    a = np.minimum(np.abs(z - .645), np.abs(z - .740)) - .0125
    b = np.maximum(np.abs(m[:, 0] - .066) - .0125, .740 - z)
    q = np.maximum(np.abs(d - .0040) - .0022, np.minimum(a, np.maximum(b, z - .922)))
    q = np.maximum(q, -(_armhole(p, .0720, .838, .086) - .008))
    q = np.maximum(q, -(_neck_of_v(p, .018, .55, .808) - .008))
    return np.maximum(q, -np.maximum(m[:, 0] - .0045, p[:, 1]))


def toolbelt(p):
    """Wide leather, two pouches and a loop."""
    d = upright(p, HIPS, 2.25)
    b = np.maximum(np.abs(d - .0060) - .0055, np.abs(p[:, 2] - .580) - .0190)
    b = b + .0012 * bump(np.abs(p[:, 2] - .580) - .0150, .0010)
    out = b
    for c, half, turn in ((V(.122, -.040, .548), V(.017, .034, .040), -14), (V(-.118, -.046, .552), V(.016, .030, .034), 16), (V(-.120, .050, .552), V(.014, .028, .034), -14)):
        q = p - c
        a = np.radians(turn)
        q = np.column_stack([q[:, 0] * np.cos(a) + q[:, 1] * np.sin(a), -q[:, 0] * np.sin(a) + q[:, 1] * np.cos(a), q[:, 2]])
        pouch = box(q, V(0, 0, 0), half, .010)
        flap = box(q, V(.002 * np.sign(c[0]), 0, half[2] - .012), half * V(1.12, 1.06, .36), .006)
        out = np.minimum(out, np.minimum(pouch, flap))
    y = _front(0, .580, lambda q: upright(q, HIPS, 2.25) - .0115)[0]
    return np.minimum(out, np.maximum(box(p, V(0, y - .002, .580), V(.0230, .0040, .0215), .004), -box(p, V(0, y - .002, .580), V(.0150, .02, .0135), .002)))


def brass(p):
    """The pouches' studs."""
    d = None
    for c in (V(.1425, -.0450, .5620), V(-.1375, -.0510, .5660), V(-.1365, .0450, .5660)):
        e = length(p - c) - .0050
        d = e if d is None else np.minimum(d, e)
    return d
