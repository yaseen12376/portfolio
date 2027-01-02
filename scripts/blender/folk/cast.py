"""
The cast, part by part: every shape, the piece it belongs to, its colour
region, what it is made of, which bones move it and how loosely it hangs.
build.py turns this list into meshes and one shared texture.
"""
import functools

import numpy as np

from forms import V, MIRROR, chain, ellipsoid, length, segment, smax, smin, step, unit
import clothes as K
import hair as HR
import head as H
import tools as T
import worn as W

J = K.J
REGIONS = ('eyes', 'white', 'skin', 'top', 'bottom', 'shoes', 'sole', 'hair', 'mouth', 'accent', 'trim', 'vest', 'strip', 'badge', 'lens', 'belt')
# What a surface is made of (people.js and kit/people.py draw each in its own way).
STUFF = ('skin', 'knit', 'fine', 'twill', 'weave', 'hair', 'leather', 'rubber', 'glass', 'metal', 'gloss', 'paper', 'glow', 'fleece')
SIDES = {'L': 1, 'R': -1}

PARTS = {}
_SHARED = {}


def part(piece, name, f, lo, hi, region, tris, stuff='skin', h=.005, shape='lat', bones='head', hide=(), twin=False, hand=0, loose=None, tint=None, bake=True, inner=None, patch=None, same=None, under=None, low=None, fine=None, deep=.0035):
    """twin: built for the left, mirrored for the right, both on one place of the texture.
    What several bodies share (`same`, a name) is built and drawn once."""
    first = _SHARED.setdefault(same, f'{piece}/{name}') if same else None
    PARTS[f'{piece}/{name}'] = dict(piece=piece, name=name, f=f, lo=lo, hi=hi, region=region, tris=tris, stuff=stuff, h=h, shape=shape, bones=bones, hide=hide, twin=twin, hand=hand, loose=loose,
                                    tint=tint, bake=bake, inner=inner, patch=patch, under=under, low=low, fine=fine, deep=deep, same=first if first != f'{piece}/{name}' else None)


# ---------------------------------------------------------------- heads

@functools.lru_cache(None)
def _grin():
    return H.grin()


def head_smile(p):
    return H.head(p)


def head_grin(p):
    return smax(H.head(p), -_grin()[0](p), .0035)


def teeth(p):
    return _grin()[2](p)


def tongue(p):
    return _grin()[3](p)


def _inside_mouth(p):
    cut, depth = _grin()[:2]
    return (cut(p) < .004) & (depth(p - H.C) > .0045)


def _features(p):
    """Where a head needs its triangles: the mouth, the lids, the nose, the ears."""
    q = p - H.C
    m = np.column_stack([np.abs(q[:, 0]), q[:, 1], q[:, 2]])
    mouth = step(.052, .030, length((q - V(0, -.150, H.MOUTH_Z)) * V(1, .3, 1)))
    eye = .55 * step(.085, .050, length((m - V(.073, -.160, -.015)) * V(1, .5, 1)))
    return np.maximum(np.maximum(mouth, eye), .5 * step(.062, .040, length(m - V(.185, .015, -.034))))


def _blush(p):
    return H.blush(p - H.C) * (p[:, 2] > 1.03)


FACE = (-.14, -.22, 1.05), (.14, -.10, 1.28)
HEAD = (-.24, -.23, .92), (.24, .23, 1.42)
_brows = functools.lru_cache(None)(H.brows)
_smile = functools.lru_cache(None)(H.smile)
_hair = functools.lru_cache(None)(HR.build)


def heads(piece, grin, brow):
    """One head for each body: laughing or smiling."""
    if grin:
        part(piece, 'head', head_grin, *HEAD, 'skin', 2000, h=.0034, shape='head', bones='neck', tint=_blush, fine=_features, patch=(_inside_mouth, 'mouth'), same='grin')
        part(piece, 'teeth', teeth, (-.05, -.22, 1.05), (.05, -.12, 1.14), 'white', 70, 'gloss', h=.0011, bake=False)
        part(piece, 'tongue', tongue, (-.05, -.22, 1.05), (.05, -.12, 1.14), 'mouth', 50, 'gloss', h=.0011, bake=False, tint=lambda p: np.ones(len(p)))
    else:
        part(piece, 'head', head_smile, *HEAD, 'skin', 1700, h=.0034, shape='head', bones='neck', tint=_blush, fine=_features, same='smile')
        part(piece, 'mouth', lambda p: _smile()(p), (-.05, -.22, 1.07), (.05, -.12, 1.13), 'mouth', 90, h=.0011, bake=False)
    part(piece, 'brows', lambda p: _brows(brow)(p), (0, -.22, 1.20), (.14, -.10, 1.28), 'hair', 130, h=.0016, twin=True, bake=False)
    part(piece, 'lash', H.lash, (0, -.22, 1.13), (.14, -.10, 1.25), 'lens', 76, h=.0011, twin=True, bake=False)


# ---------------------------------------------------------------- bodies

TOP = (-.31, -.18, .53), (.31, .20, 1.03)
LEGS = (-.19, -.16, .03), (.19, .16, .66)
TRUNK = (-.20, -.19, .52), (.20, .19, .99)
HAND = {'open': K.hand, 'fist': K.fist}
OPEN, FIST, UNDER_VEST = 1, 2, 5        # (3 and 4 are the right hand's)


def _below(z0, z1, k):
    return lambda p: k * step(z0, z1, p[:, 2])


def hands(piece):
    b = J['wr.L']
    for name, f in HAND.items():
        part(piece, name, functools.partial(f, s='L'), b + V(-.075, -.085, -.125), b + V(.075, .06, .045), 'skin', 330, h=.0028, shape='hand', bones='hand', twin=True, hand=OPEN if name == 'open' else FIST, same=name)


SHOES = {'sneaker': (K.sneaker, ('weave', 'rubber', 'weave'), 'white', 'sole'), 'boot': (K.boot, ('leather', 'rubber', 'weave'), 'belt', 'sole'), 'loafer': (K.loafer, ('gloss', 'rubber', 'gloss'), 'shoes', 'sole')}


def shoes(piece, kind):
    f, stuff, lace, sole = SHOES[kind]
    a = J['an.L']
    lo, hi = (a[0] - .08, -.19, -.01), (a[0] + .08, .10, .14)
    for i, (n, region, tris, h) in enumerate((('shoe', 'shoes', 420, .0035), ('sole', sole, 300, .0032), ('lace', lace, 130, .0016))):
        part(piece, n, lambda p, i=i: f(p, 'L')[i], lo, hi, region, tris, stuff[i], h=h, shape='shoe', bones='foot', hide=('shoe',) if i != 0 else ('sole',), twin=True, same=f'{kind} {n}')         # (whole under the trouser leg: an ankle bends)


def outward(p, m):
    """The inner side of a shell round the trunk."""
    r = unit((p - V(0, .010, 0)) * V(1, 1, 0))
    return (m * r).sum(1) < -.30


heads('body_a', True, 'soft')
part('body_a', 'top', K.sweater, *TOP, 'top', 2500, 'knit', shape='top', bones='top', hide=('bottom', 'head'), loose=_below(.68, .58, .30))
part('body_a', 'bottom', lambda p: K.trousers(p, 'chino'), *LEGS, 'bottom', 1750, 'twill', shape='legs', bones='legs', hide=('top', 'shoe', 'shoe_R'))
hands('body_a')
shoes('body_a', 'sneaker')

heads('body_b', False, 'full')
part('body_b', 'top', K.hoodie, *TOP, 'top', 2600, 'fleece', shape='top', bones='top', hide=('bottom', 'head'), loose=_below(.68, .58, .34))
part('body_b', 'strings', K.strings, (0, -.17, .76), (.06, -.05, .95), 'white', 150, 'weave', h=.0020, shape='strip', bones='top', twin=True, loose=lambda p: .95 * step(.905, .80, p[:, 2]))
part('body_b', 'bottom', lambda p: K.trousers(p, 'jeans'), *LEGS, 'bottom', 1750, 'twill', shape='legs', bones='legs', hide=('top', 'shoe', 'shoe_R'))
hands('body_b')
shoes('body_b', 'sneaker')

heads('body_c', True, 'fine')
part('body_c', 'top', K.tee, *TOP, 'top', 2300, 'weave', shape='top', bones='top', hide=('bottom', 'head', 'bib'), under=(K.under_bib, None))
part('body_c', 'bottom', lambda p: K.trousers(p, 'dungaree'), *LEGS, 'bottom', 1750, 'twill', shape='legs', bones='legs', hide=('top', 'bib', 'shoe', 'shoe_R'))
part('body_c', 'bib', K.bib, *TRUNK, 'bottom', 1300, 'twill', h=.0032, shape='trunk', bones='trunk', hide=('top',), inner=outward)
part('body_c', 'buttons', K.bib_buttons, (0, -.18, .80), (.09, -.07, .85), 'accent', 90, 'metal', h=.0014, shape='strip', bones='trunk', twin=True, bake=False)
hands('body_c')
shoes('body_c', 'sneaker')

heads('body_d', False, 'soft')
part('body_d', 'top', K.shirt, *TOP, 'trim', 2500, 'weave', h=.0042, shape='top', bones='top', hide=('bottom', 'head', 'knit'), under=(K.under_waistcoat, None))
part('body_d', 'collar', K.collar, (-.13, -.13, .90), (.13, .13, 1.0), 'trim', 620, 'weave', h=.0024, shape='top', bones='trunk', hide=('head',))
part('body_d', 'knit', K.waistcoat, *TRUNK, 'top', 2300, 'fine', h=.0034, shape='trunk', bones='trunk', hide=('top',), inner=outward, loose=_below(.68, .59, .25))
part('body_d', 'buttons', K.buttons, (-.02, -.17, .64), (.02, -.08, .80), 'accent', 90, 'metal', h=.0016, shape='strip', bones='trunk', bake=False)
part('body_d', 'belt', K.belt, (-.17, -.16, .55), (.17, .16, .61), 'belt', 520, 'leather', h=.0030, shape='ring', bones='legs', hide=('bottom', 'top'))
part('body_d', 'bottom', lambda p: K.trousers(p, 'dress'), *LEGS, 'bottom', 1750, 'twill', shape='legs', bones='legs', hide=('top', 'belt', 'shoe', 'shoe_R'))
hands('body_d')
shoes('body_d', 'loafer')

heads('body_w', True, 'full')
part('body_w', 'top', K.sweatshirt, *TOP, 'top', 2300, 'fleece', shape='top', bones='top', hide=('bottom', 'head'), under=(K.under_vest, UNDER_VEST))
part('body_w', 'bottom', lambda p: K.trousers(p, 'cargo'), *LEGS, 'bottom', 1850, 'twill', shape='legs', bones='legs', hide=('top', 'belt', 'shoe', 'shoe_R'))
part('body_w', 'belt', K.toolbelt, (-.20, -.18, .48), (.20, .18, .63), 'belt', 700, 'leather', h=.0032, shape='ring', bones='legs', hide=('bottom', 'top'))
part('body_w', 'studs', K.brass, (-.17, -.08, .54), (.17, .08, .59), 'sole', 60, 'metal', h=.0016, shape='strip', bones='legs', bake=False)
hands('body_w')
shoes('body_w', 'boot')

part('vest_w', 'vest', K.vest, *TRUNK, 'vest', 2000, 'weave', h=.0036, shape='trunk', bones='trunk', inner=outward, loose=_below(.72, .59, .60))
part('vest_w', 'tape', K.tape, *TRUNK, 'strip', 1100, 'glass', h=.0028, shape='trunk', bones='trunk', hide=('vest',), inner=outward, loose=_below(.72, .59, .60))

# ---------------------------------------------------------------- hair

HAIR = {'quiff': 2200, 'short': 2100, 'crop': 1400, 'curly': 2900, 'ponytail': 2400, 'bun': 2500, 'bob': 2600, 'long': 2700, 'lowtail': 1900}
WINGS = ('ponytail', 'bun', 'bob', 'long', 'lowtail')        # with longer lashes
SWING = {'ponytail': lambda p: step(1.27, 1.06, p[:, 2]) * (p[:, 1] > .195) * step(.195, .225, p[:, 1]), 'lowtail': lambda p: .8 * step(1.12, .99, p[:, 2]) * step(.165, .195, p[:, 1]),
         'bob': lambda p: .30 * step(1.14, 1.07, p[:, 2]), 'long': lambda p: .55 * step(1.15, .98, p[:, 2])}


def _tie(name):
    return lambda p: _hair(name)[1](p)


for _n, _t in HAIR.items():
    part(f'hair_{_n}', 'hair', lambda p, n=_n: _hair(n)[0](p), (-.27, -.27, .93), (.27, .34, 1.52), 'hair', _t, 'hair', low=lambda p, n=_n: _hair(n, .010)[0](p), h=.0048, shape='curls' if _n == 'curly' else 'hair', bones='rigid', hide=('skin',), deep=.020 if _n in ('bob', 'long') else .0035, loose=SWING.get(_n))
    if _n in ('ponytail', 'bun', 'lowtail'):
        part(f'hair_{_n}', 'tie', _tie(_n), (-.12, -.05, 1.05), (.12, .30, 1.52), 'accent', 240, 'weave', h=.0030, shape='ring', bones='rigid', hide=('hair',))
    if _n in WINGS:
        part(f'hair_{_n}', 'lashes', H.flicks, (0, -.22, 1.13), (.16, -.08, 1.27), 'lens', 60, h=.0010, twin=True, bones='rigid', bake=False)

# ---------------------------------------------------------------- worn and carried

ON = {'hat': 'head', 'cap': 'head', 'glasses': 'head', 'mask': 'head', 'box': 'chest', 'garment': 'hand.L', 'clipboard': 'hand.L', 'bag': 'hand.R', 'phone': 'hand.R', 'card': 'hand.R', 'hammer': 'hand.R', 'broom': 'hand.R', 'torch': 'hand.R'}
GRIPPED = ('bag', 'garment', 'hammer', 'broom', 'torch')        # the hand closes round these


def _underside(p, m):
    q = p - H.C
    return ((m * q).sum(1) < 0) & (length((q - V(0, .006, .054)) * V(1, 1, 0)) < .200)


part('hat', 'hat', W.hat, (-.26, -.31, 1.20), (.26, .27, 1.46), 'accent', 1500, 'gloss', h=.0042, shape='hat', bones='rigid', inner=_underside)
part('cap', 'cap', W.cap, (-.26, -.34, 1.20), (.26, .26, 1.46), 'accent', 1200, 'twill', h=.0042, shape='hat', bones='rigid', inner=_underside)
part('glasses', 'glasses', W.glasses, (0, -.27, 1.08), (.24, .06, 1.28), 'lens', 420, 'gloss', h=.0020, twin=True, bones='rigid', bake=False)
part('mask', 'mask', W.mask, (-.24, -.27, 1.02), (.24, .23, 1.30), 'white', 1100, 'paper', h=.0026, shape='shell', bones='rigid', hide=('skin',))


def held(piece, name, f, lo, hi, region, tris, stuff, h, **kw):
    """A shape made in a hand's own space, put where that hand is."""
    s = ON[piece][-1]
    c = np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])])
    w, axes = J['wr.L'], K._hand_space(np.eye(3) + J['wr.L'], 'L')         # rows: the world's axes, seen from the hand
    world = (c @ axes.T + w) * (V(1, 1, 1) if s == 'L' else MIRROR)
    low = kw.pop('low', None)
    part(piece, name, lambda p: f(K._hand_space(p, s)), world.min(0) - .004, world.max(0) + .004, region, tris, stuff, h=h, shape=kw.pop('shape', 'box'), bones='rigid', low=low and (lambda p: low(K._hand_space(p, s))), **kw)


held('bag', 'bag', T.bag, (-.11, -.045, -.36), (.11, .05, -.14), 'accent', 420, 'paper', .0035)
held('bag', 'tissue', T.tissue, (-.09, -.03, -.20), (.09, .04, -.12), 'white', 160, 'paper', .0035, hide=('bag',))
held('bag', 'ropes', T.ropes, (-.06, -.04, -.17), (.06, .05, -.05), 'white', 260, 'weave', .0022, shape='strip', bake=False)
held('phone', 'phone', T.phone, (-.04, -.06, -.16), (.04, -.01, -.03), 'lens', 220, 'gloss', .0022, bake=False)
held('phone', 'screen', T.screen, (-.04, -.06, -.16), (.04, -.01, -.03), 'lens', 60, 'glow', .0016, bake=False)
held('card', 'card', T.card, (-.03, -.06, -.145), (.06, -.01, -.08), 'accent', 90, 'gloss', .0014)
held('garment', 'garment', T.garment, (-.16, -.06, -.40), (.16, .02, -.08), 'accent', 1000, 'weave', .0038, loose=lambda p: .55 * step(.44, .20, p[:, 2]))
held('garment', 'hanger', T.hanger, (-.11, -.04, -.16), (.11, .00, -.04), 'belt', 260, 'gloss', .0022, hide=('garment',), bake=False)
held('clipboard', 'board', T.clipboard, (-.08, -.05, -.24), (.08, -.01, -.03), 'accent', 110, 'gloss', .0024)
held('clipboard', 'paper', T.paper, (-.08, -.05, -.24), (.08, -.01, -.03), 'white', 130, 'paper', .0020, hide=('board',), low=T.sheets)
held('clipboard', 'clip', T.clip, (-.04, -.05, -.08), (.04, .01, -.03), 'strip', 130, 'metal', .0018, hide=('board',), bake=False)
held('hammer', 'handle', T.hammer, (-.08, -.04, -.14), (.18, .0, -.03), 'accent', 220, 'gloss', .0026)
held('hammer', 'iron', T.hammer_head, (.10, -.05, -.20), (.21, .01, -.04), 'lens', 320, 'metal', .0020)
held('broom', 'pole', T.broom, (-.57, -.15, -.10), (.33, .11, -.03), 'accent', 460, 'gloss', .0036)
held('broom', 'bristles', T.bristles, (-.63, -.16, -.10), (-.53, .12, -.03), 'sole', 260, 'hair', .0030, hide=('pole',))
held('torch', 'gun', T.torch, (-.14, -.04, -.16), (.09, .01, .01), 'lens', 420, 'rubber', .0024)
held('torch', 'nozzle', T.nozzle, (.02, -.04, -.20), (.09, .0, -.11), 'sole', 120, 'metal', .0020, bake=False)
part('box', 'box', T.carton, (-.16, -.41, .65), (.16, -.16, .87), 'accent', 320, 'paper', h=.0040, shape='box', bones='rigid')


def skin_of(piece):
    """The head a piece of hair or a mask sits on."""
    return head_smile


def solids(key):
    """The other shapes of the same piece that can hide this part."""
    p = PARTS[key]
    out = []
    for n in p['hide']:
        if n == 'skin':
            out.append(head_smile)
        elif n.endswith('_R'):
            f = PARTS[f"{p['piece']}/{n[:-2]}"]['f']
            out.append(lambda q, f=f: f(q * MIRROR))
        else:
            out.append(PARTS[f"{p['piece']}/{n}"]['f'])
    return out


# ---------------------------------------------------------------- panels of the pattern

def _reach(z):
    """How far from the middle a sleeve begins, by height."""
    return np.interp(z, [.55, .72, .80, .875, .92, .95], [.168, .160, .152, .136, .124, .2])


def on_sleeve(p):
    """Whether a point of a top is on a sleeve: nearer the arm than the body."""
    m = np.column_stack([np.abs(p[:, 0]), p[:, 1], p[:, 2]])
    arm = chain(m, K.ARM('L'), [.046, .0570, .0515, .0460], .03)
    return np.where(p[:, 2] > .815, m[:, 0] > _reach(p[:, 2]), arm < K.torso(p))


def _axis(p, pts):
    """The nearest point on a limb's middle line, and the way the limb runs there."""
    best, q, u = np.full(len(p), 9.), np.zeros_like(p), np.zeros_like(p)
    for a, b in zip(pts, pts[1:]):
        e, t = segment(p, a, b)
        m = e < best
        best = np.where(m, e, best)
        q[m] = (a + t[:, None] * (b - a))[m]
        u[m] = unit(a - b)
    return q, u


def _limb(c, names):
    left = (c[:, 0] > 0)[:, None]
    (ql, ul), (qr, ur) = _axis(c, [J[n + '.L'] for n in names]), _axis(c, [J[n + '.R'] for n in names])
    return np.where(left, ql, qr), np.where(left, ul, ur)


def panel(shape, c, m):
    """Which panel a face belongs to, and the way its cloth runs (up the panel)."""
    x, y, z = c.T
    side = (x > 0).astype(int)
    up = np.tile(V(0, 0, 1), (len(c), 1))
    if shape == 'top':
        arm = on_sleeve(c) & (z < .93)
        q, u = _limb(c, ('sh', 'el', 'wr'))
        hood = (z > .895) & (y > .088) & ~arm
        r = np.hypot(x, y - .012)
        neck = (z > .934) & (r < .104) & ~hood
        outside = (x * m[:, 0] + (y - .012) * m[:, 1]) > 0
        return np.where(arm, 2 + 2 * side + (y < q[:, 1]), np.where(hood, 6 + (m[:, 2] < 0), np.where(neck, 8 + 2 * outside + (y < .012), (y < .010).astype(int)))), np.where(arm[:, None], u, up)
    if shape == 'legs':
        q, u = _limb(c, ('hp', 'kn', 'an'))
        return 2 * side + (y < q[:, 1]), u
    if shape == 'shoe':
        return np.where(m[:, 2] < -.6, 2, (x > J['an.L'][0]).astype(int)), np.tile(V(0, 1, 0), (len(c), 1))
    if shape == 'hand':
        return (K._hand_space(c, 'L')[:, 1] > -.004).astype(int), up
    if shape == 'head':
        return (y < .03).astype(int), up
    if shape == 'trunk':
        return np.where(y > .010, 2, side), up
    if shape == 'ring':
        return (y < .02).astype(int), up
    if shape == 'hat':
        return (m[:, 2] > -.15).astype(int), np.tile(V(0, 1, 0), (len(c), 1))
    if shape == 'box':
        return np.abs(m).argmax(1) * 2 + (np.take_along_axis(m, np.abs(m).argmax(1)[:, None], 1)[:, 0] > 0), np.where((np.abs(m[:, 2]) > .8)[:, None], V(0, 1, 0), up)
    if shape == 'strip':
        return 0 * side, up
    if shape == 'curls':        # small patches: a curl is too deep to lay out with its neighbours
        i = np.arange(18) + .5
        t, h = np.pi * (1 + 5 ** .5) * i, 1 - 1.5 * i / 18
        w = np.column_stack([np.cos(t) * np.sqrt(1 - h * h), np.sin(t) * np.sqrt(1 - h * h), h])
        return (unit(c - H.C) @ w.T).argmax(1), up
    if shape in ('hair', 'shell'):        # its inside apart from its outside
        return side * 2 + (y < 0) + 4 * ((m * (c - H.C + V(0, 0, .05))).sum(1) < 0), up
    return side * 2 + (y < 0), up


# ---------------------------------------------------------------- bones

def weights(kind, p):
    """How much each bone moves each point: {bone: weight}."""
    one = np.ones(len(p))
    x, y, z = p.T
    if kind in ('hand', 'foot'):
        return {f'{kind}.L': one}
    if kind in ('head', 'rigid'):
        return {'head': one}
    if kind == 'neck':
        h, n = step(.985, 1.045, z), step(.93, .965, z)
        return {'head': h, 'neck': (1 - h) * n, 'chest': (1 - h) * (1 - n)}
    if kind == 'legs':
        B = {'hips': one.copy()}
        for s, k in SIDES.items():
            on = step(-.012, .016, x * k)
            th = on * (1 - step(.455, .575, z))
            sh = 1 - step(.262, .338, z)
            ft = .55 * (1 - step(.055, .10, z))
            B['thigh.' + s], B['shin.' + s], B['foot.' + s] = th * (1 - sh), th * sh * (1 - ft), th * sh * ft
            B['hips'] = B['hips'] - th
        return B
    trunk = kind == 'trunk'         # a vest or a bib: no part of it is a sleeve, however wide it is
    sleeved = np.zeros(len(p), bool) if trunk else on_sleeve(p)
    a, b, c = step(.665, .755, z), step(.80, .895, z), step(.935, .985, z) * (np.hypot(x, y) < .09)
    B = {'hips': 1 - a, 'spine': a * (1 - b), 'chest': a * b * (1 - c), 'neck': a * b * c}
    for s, k in SIDES.items():
        q = p * V(k, 1, 1)
        sh, el, wr = J['sh.L'], J['el.L'], J['wr.L']
        u = unit(el - sh)
        al = (q - sh) @ u
        up = step(.112, .172, q[:, 0] + .20 * np.clip(al, 0, .12)) * (q[:, 0] > .05) * step(-.055, .050, al)
        inner = ~(sleeved & (q[:, 0] > 0))
        side = step(.765, .885, z) * (1 - .85 * step(0, .055, np.maximum(_reach(z) - q[:, 0], 0)))         # the body's own side hardly follows
        up = np.where(inner, up * side, np.maximum(up, step(0, .045, al)))
        f = unit(u + unit(wr - el))
        fo = step(-.034, .034, (q - el) @ f) * (q[:, 0] > .15) * ~inner
        B = {i: w * (1 - up) for i, w in B.items()}
        B['upperarm.' + s], B['forearm.' + s] = up * (1 - fo), up * fo
    return B
