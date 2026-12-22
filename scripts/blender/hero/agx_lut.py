"""Blender's own view transform as one 3D LUT, for the live hero.

The hero frames are rendered with view 'AgX', look 'AgX - Punchy' on the
sRGB display. three.js ships only a fitted AgX (no looks, and not the
Rec.1886 encoding Blender's sRGB display uses), which drifts in colour and
contrast against the frames. This bakes the exact chain, scene-linear
Rec.709 -> Punchy -> AgX Base -> display values, through Blender's OCIO, on
the same log2 shaper AgX itself uses (allocation lg2 -12.47393..12.526), so
the page applies it as: x -> log2 shaper -> trilinear 3D LUT -> pixel.

Run with Blender's Python (it bundles PyOpenColorIO and numpy):

  blender --background --factory-startup --python scripts/blender/hero/agx_lut.py -- \
      --out public/hero/live/agx_punchy.bin [--size 65]

Output: little-endian float16 RGBA, size^3 texels, red fastest then green
then blue (a three.js Data3DTexture's layout), with a JSON sidecar holding
size and shaper range. It also prints the error of the shaper + trilinear
lookup against OCIO itself on random scene colours.
"""
import json
import os
import sys

import numpy as np
import PyOpenColorIO as OCIO

LO, HI = -12.47393, 12.5260688117  # AgX's own lg2 allocation (config.ocio)


def processor(look='AgX - Punchy', view='AgX', display='sRGB'):
    import bpy  # only to find the bundled config

    cfg_path = os.path.join(bpy.utils.resource_path('LOCAL'), 'datafiles', 'colormanagement', 'config.ocio')
    cfg = OCIO.Config.CreateFromFile(cfg_path)
    dvt = OCIO.DisplayViewTransform(src='Linear Rec.709', display=display, view=view)
    vp = OCIO.LegacyViewingPipeline()
    vp.setDisplayViewTransform(dvt)
    if look:
        vp.setLooksOverrideEnabled(True)
        vp.setLooksOverride(look)
    return vp.getProcessor(cfg).getDefaultCPUProcessor(), cfg_path


def shaper(x):
    return np.clip((np.log2(np.maximum(x, 2.0**LO)) - LO) / (HI - LO), 0, 1)


def trilinear(lut, u):
    """lut: [b, g, r, 3]; u: [n, 3] in 0..1 (r, g, b), texel centres at i/(N-1)."""
    n = lut.shape[0]
    p = u * (n - 1)
    i0 = np.clip(np.floor(p).astype(int), 0, n - 2)
    f = p - i0
    out = 0
    for dr in (0, 1):
        for dg in (0, 1):
            for db in (0, 1):
                w = (f[:, 0] if dr else 1 - f[:, 0]) * (f[:, 1] if dg else 1 - f[:, 1]) * (f[:, 2] if db else 1 - f[:, 2])
                out = out + w[:, None] * lut[i0[:, 2] + db, i0[:, 1] + dg, i0[:, 0] + dr]
    return out


def main():
    argv = sys.argv[sys.argv.index('--') + 1 :] if '--' in sys.argv else []
    out = argv[argv.index('--out') + 1] if '--out' in argv else 'public/hero/live/agx_punchy.bin'
    size = int(argv[argv.index('--size') + 1]) if '--size' in argv else 65
    look = argv[argv.index('--look') + 1] if '--look' in argv else 'AgX - Punchy'

    cpu, cfg_path = processor(look=look or None)
    u = np.linspace(0.0, 1.0, size)
    lin = 2.0 ** (LO + u * (HI - LO))
    b, g, r = np.meshgrid(lin, lin, lin, indexing='ij')  # [b][g][r]: red fastest when flattened
    rgb = np.stack([r, g, b], -1).reshape(-1, 3).astype(np.float32).copy()
    cpu.applyRGB(rgb)
    lut = rgb.reshape(size, size, size, 3)

    rgba = np.concatenate([lut, np.ones((size, size, size, 1), np.float32)], -1)
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    rgba.astype('<f2').tofile(out)
    with open(os.path.splitext(out)[0] + '.json', 'w') as f:
        json.dump({'size': size, 'lo': LO, 'hi': HI, 'look': look, 'view': 'AgX', 'display': 'sRGB', 'format': 'rgba16f'}, f)

    # Check: random scene colours (log-uniform brightness, varied hue), the
    # page's lookup vs OCIO itself, in 8-bit display levels.
    rng = np.random.default_rng(3)
    n = 200000
    lum = 2.0 ** rng.uniform(-9, 5, n)
    hue = rng.dirichlet([0.6, 0.6, 0.6], n)
    x = (lum[:, None] * hue * 3).astype(np.float32)
    ref = x.copy()
    cpu.applyRGB(ref)
    got = trilinear(lut.astype(np.float16).astype(np.float32), shaper(x))
    err = np.abs(got - ref) * 255
    print(f'[agx_lut] config {cfg_path}')
    print(f'[agx_lut] {size}^3 -> {out}  ({os.path.getsize(out) / 1e6:.2f} MB)')
    print(f'[agx_lut] error vs OCIO, 8-bit levels: mean {err.mean():.3f}  p99 {np.percentile(err, 99):.3f}  max {err.max():.3f}')
    grey = np.array([[0.18, 0.18, 0.18]], np.float32)
    cpu.applyRGB(grey)
    print(f'[agx_lut] mid grey 0.18 -> {grey[0] * 255}')


main()
