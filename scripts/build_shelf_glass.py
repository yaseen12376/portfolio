"""What each jar of the collection hides of someone walking behind it (src/sections/shelf-cameo.js):
build/assets/character/shelf/glass/<piece>.webp, STEPS pictures of it as it turns, in a COLS wide sheet, all
of them only alpha: how much of him is gone there. All of him behind what is in the jar and its
wooden base, a little behind the glass, more where it shines. What is in a jar is what its picture
has that the empty jar's hasn't.

usage: python scripts/build_shelf_glass.py [id id ...]      (from build/pieces/<id>/loop; no 3D needed)"""
import os, sys, json, math, glob
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image
from scipy import ndimage as nd
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
OUT = f'{ROOT}/build/assets/character/shelf/glass'
STEPS, COLS, SIZE = 36, 6, 240
PITCH, FOV, FRAME, MID = 20.0, 21.0, 1.92, 0.50         # the jars' camera (scripts/blender/pieces/_kit.py)
DOME, WALL, BASE, BASE_H = 0.431, 0.60, 0.57, 0.13
HZ, DULL = 540, 0.16                                    # worked out at this size; how much the plain glass takes away


def seen(p):
    """Points round a jar (metres), in its picture (0..1)."""
    a = math.radians(PITCH); D = FRAME / 2 / math.tan(math.radians(FOV / 2)); x, y, z = np.asarray(p, float).T; z = z - MID
    up, away = z * math.cos(a) + y * math.sin(a), y * math.cos(a) - z * math.sin(a); k = D / (D + away) / FRAME
    return np.stack([0.5 + x * k, 0.5 - up * k], 1)


def hull(p):
    from scipy.spatial import ConvexHull
    from PIL import ImageDraw
    q = seen(p); q = q[ConvexHull(q).vertices] * HZ; im = Image.new('L', (HZ, HZ)); ImageDraw.Draw(im).polygon([tuple(a) for a in q], fill=255); return np.asarray(im) > 127


ring = lambda r, z: np.stack([r * np.cos(T), r * np.sin(T), np.full(len(T), z)], 1)
T = np.linspace(0, 2 * math.pi, 180)
base = hull(np.vstack([ring(BASE, 0), ring(BASE, BASE_H)]))
dome = hull(np.vstack([ring(DOME, BASE_H), ring(DOME, BASE_H + WALL)] + [ring(DOME * math.cos(a), BASE_H + WALL + DOME * math.sin(a)) for a in np.linspace(0.1, 1.5, 12)]))
read = lambda f: np.asarray(Image.open(f).convert('RGB').resize((HZ, HZ), Image.LANCZOS)).astype(np.float32)
empty = read(f'{ROOT}/public/pieces/_empty/poster-1080.webp'); BG = empty[4, 4]
shine = np.clip((nd.gaussian_filter((empty - BG).max(-1), 0.8) - 14) / 120, 0, 1)

TOP = int(np.nonzero(dome.any(1))[0][0])
knob = nd.binary_fill_holes(nd.binary_closing((empty - BG).max(-1) > 14, iterations=3)) & (np.arange(HZ)[:, None] < TOP + 2)
shine = np.where(knob, np.minimum(1, 1.9 * shine), shine)
LOW = seen([[0, 0, BASE_H + 0.14]])[0, 1] * HZ           # from here down what is in it reaches the glass


def step(q):
    n, i = q; a = read(f'{ROOT}/build/pieces/{n}/loop/f_{i * 144 // STEPS:04d}.png'); d = np.abs(a - empty).max(-1)
    inner = nd.binary_erosion(dome, iterations=13) | (dome & (np.arange(HZ)[:, None] > LOW))      # (round its edge the glass only mirrors them)
    m = nd.gaussian_filter(d, 0.8); solid = (m > 30) & (inner | base | nd.binary_dilation(base, iterations=26) & ~dome)
    solid = nd.binary_closing(nd.binary_opening(solid, iterations=1), iterations=4)
    part, k = nd.label(solid)                           # patches in the glass overhead, faint: the lamps mirrored in it, not things
    for j, at in enumerate(nd.find_objects(part)):
        here = part[at] == j + 1
        if at[0].stop < TOP + 155 and m[at][here].mean() < 56 and not (at[0].stop > TOP + 120 and here.sum() > 600):
            solid[at][here] = False
    holes, k = nd.label(nd.binary_fill_holes(solid) & ~solid)
    if k:
        area = nd.sum_labels(np.ones_like(holes), holes, np.arange(1, k + 1)); dark = nd.mean(m, holes, np.arange(1, k + 1)); solid = solid | np.isin(holes, 1 + np.nonzero((area < 1500) | (dark > 14))[0])
    hide = np.maximum(np.maximum(solid, base), np.maximum(np.maximum(dome * DULL, knob * 0.24), 0.85 * shine))
    hide = nd.gaussian_filter(hide.astype(np.float32), 0.9)
    return np.asarray(Image.fromarray((np.clip(hide, 0, 1) * 255 + 0.5).astype(np.uint8)).resize((SIZE, SIZE), Image.BOX))


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    ids = sys.argv[1:] or sorted(d for d in os.listdir(f'{ROOT}/build/pieces') if os.path.exists(f'{ROOT}/build/pieces/{d}/loop/f_0143.png'))
    for n in ids:
        with ThreadPoolExecutor(3) as ex:
            C = list(ex.map(step, [(n, i) for i in range(STEPS)]))
        s = np.zeros((SIZE * -(-STEPS // COLS), SIZE * COLS), np.uint8)
        for i, c in enumerate(C):
            s[i // COLS * SIZE:(i // COLS + 1) * SIZE, i % COLS * SIZE:(i % COLS + 1) * SIZE] = c
        Image.fromarray(np.dstack([np.zeros((*s.shape, 3), np.uint8), s]), 'RGBA').save(f'{OUT}/{n}.webp', quality=1, alpha_quality=70, method=5); print(n, os.path.getsize(f'{OUT}/{n}.webp') // 1024, 'KB', flush=True)
