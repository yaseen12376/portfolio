"""What the brass of the three bases mirrors: the hall they stand in at evening, painted here, one panorama for all of them, so that their brass is one brass.
(A model's own panorama is taken from the middle of its floor: a base's edge mirrored parquet in one and nothing in another.)

  python scripts/blender/kit/hall_light.py [out.webp]      public/3d/_shared/hall-light-<hash>.webp

Named by what is in it, as the tiles are (it may be kept for a week); bake_scene.py writes the name into each scene.json.

As three reads it (equirectUv): the front of a model (+z) lies at u 0.75, its right (+x) at 0.5, up is up. Stored in light / SCALE (HALL in src/three/stage.js)."""
import glob
import hashlib
import io
import os
import sys

import numpy as np

W, H, SCALE = 512, 256, 6.0
OUT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'public', '3d', '_shared'))


def name():
    """Where the site finds it."""
    return '/3d/_shared/' + os.path.basename(glob.glob(os.path.join(OUT, 'hall-light-*.webp'))[0])


def paint():
    """In light: [h, w, 3]."""
    u, v = np.meshgrid((np.arange(W) + 0.5) / W, (np.arange(H) + 0.5) / H)
    el, az = 90 - 180 * v, (u - 0.5) * 360                                   # degrees; az 90 is the front
    off = lambda a: np.abs((az - a + 180) % 360 - 180)
    band = lambda x, half, soft: 1 / (1 + np.exp((np.abs(x) - half) / soft))   # 1 within half, soft at its ends
    c = lambda *rgb: np.array(rgb)[None, None]
    up = np.clip(el / 90, 0, 1)[..., None]
    x = c(0.055, 0.040, 0.105) * (1 - 0.55 * up)                             # the dark of the hall
    x = np.where(el[..., None] < 0, c(0.075, 0.046, 0.030), x)                # its floor
    add = lambda k, rgb: x + k[..., None] * c(*rgb)
    x = add(band(off(90), 66, 10) * band(el - 47, 8, 2.0), (6.0, 5.3, 4.2))      # the soft lamp over its front
    x = add(band(off(90), 78, 12) * band(el - 6, 5, 2.0), (1.15, 0.80, 0.46))      # low light along the floor
    x = add(band(off(-90), 84, 14) * band(el - 24, 26, 7.0) * (0.86 + 0.24 * np.cos(np.radians(az + 128))), (1.45, 1.10, 0.72))   # the model itself, lit, behind its edge
    x = add((band(off(0), 16, 6) + band(off(180), 16, 6)) * band(el - 26, 20, 6), (0.70, 0.55, 1.20))      # the violet of the panes, from both ends
    return x


def soft(x, deg):
    """As a surface that is not quite a mirror sees it: spread by so many degrees (a gaussian, round the turn and up and down)."""
    def along(x, sigma, axis, wrap):
        r = int(3 * sigma)
        k = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma) ** 2)
        at = [np.take(x, (np.arange(x.shape[axis]) + d) % x.shape[axis] if wrap else np.clip(np.arange(x.shape[axis]) + d, 0, x.shape[axis] - 1), axis) for d in range(-r, r + 1)]
        return sum(a * w for a, w in zip(at, k / k.sum()))
    return along(along(x, deg * W / 360, 1, True), deg * H / 180, 0, False)


def on(m, colour, deg=15.0):
    """The same in Blender, for the stills: the brass `m` shows the hall and nothing else, as the page has it."""
    import bpy
    x = np.roll(soft(paint(), deg), W // 2, axis=1)[::-1]                    # (Blender: the front at u 0.25, the first row the lowest)
    img = bpy.data.images.new('hall_light', W, H, float_buffer=True, is_data=True)
    img.pixels.foreach_set(np.concatenate([x, np.ones((H, W, 1))], 2).astype(np.float32).ravel())
    nt = m.node_tree
    new = nt.nodes.new
    at, env, tint, glow = new('ShaderNodeTexCoord'), new('ShaderNodeTexEnvironment'), new('ShaderNodeMix'), new('ShaderNodeEmission')
    env.image = img
    tint.data_type, tint.blend_type = 'RGBA', 'MULTIPLY'
    tint.inputs['Factor'].default_value = 1.0
    link = lambda a, b: nt.links.new(a, b)
    link(at.outputs['Reflection'], env.inputs['Vector'])
    colours = [i for i in tint.inputs if i.type == 'RGBA']
    link(env.outputs['Color'], colours[0])
    colours[1].default_value = colour
    link(next(o for o in tint.outputs if o.type == 'RGBA'), glow.inputs['Color'])
    link(glow.outputs['Emission'], next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL').inputs['Surface'])


def save(path=None):
    from PIL import Image                                                    # (Blender's own Python has none, and asks for the name alone)
    x = np.clip(paint() / SCALE, 0, 1)
    s = np.where(x <= 0.0031308, x * 12.92, 1.055 * x ** (1 / 2.4) - 0.055)
    b = io.BytesIO()
    Image.fromarray((s * 255 + 0.5).astype(np.uint8)).save(b, 'WEBP', quality=92, method=6)
    if path is None:
        for old in glob.glob(os.path.join(OUT, 'hall-light*.webp')):
            os.remove(old)
        path = os.path.join(OUT, f'hall-light-{hashlib.sha256(b.getvalue()).hexdigest()[:10]}.webp')
    with open(path, 'wb') as f:
        f.write(b.getvalue())
    print(path, len(b.getvalue()))


if __name__ == '__main__':
    save(sys.argv[1] if len(sys.argv) > 1 else None)
