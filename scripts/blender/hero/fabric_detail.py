"""
Tiling knit textures for the sweater, built in numpy (no UVs on the SDF
meshes, so the material box-projects them in object space, like the skin
relief in skin_detail.py).

jersey(n): stocking stitch, the face of a plain fine-gauge sweater. Each
stitch is a V of two yarn legs leaning in toward the bottom, each leg a
rounded lobe that runs up behind the row above (so neighbouring rows
interlock), the yarn made of plies twisted round each other (fine diagonal
stripes along each leg), every stitch a little different in size, tilt and
shade, with a fuzz of fibre noise on top. Returns (height, shade): height
for the bump, shade (per stitch and per fibre, around 0) for colour.

Proportions: real stocking stitch is wider than tall (gauge ~7 stitches to
10 rows), so WALES x COURSES stitches make a square tile.
"""

from __future__ import annotations

import numpy as np

WALES = 32
COURSES = 44          # 32 / 44: each stitch 0.73 as tall as wide


def _blur(a, sigma_px):
    n = a.shape[0]
    k = np.fft.fftfreq(n)
    kk = k[:, None] ** 2 + k[None, :] ** 2
    return np.real(np.fft.ifft2(np.fft.fft2(a) * np.exp(-2 * (np.pi * sigma_px) ** 2 * kk))).astype(np.float32)


def jersey(n=1024, seed=5):
    rng = np.random.default_rng(seed)
    W, C = WALES, COURSES
    u = (np.arange(n, dtype=np.float32) + 0.5) / n
    X = (u * W)[None, :].repeat(n, 0)          # across, in stitches
    Y = (u * C)[:, None].repeat(n, 1)          # up, in rows
    i0 = np.floor(X).astype(int)
    j0 = np.floor(Y).astype(int)
    jit = rng.normal(0, 1, (W, C, 4)).astype(np.float32)
    tone = rng.normal(0, 1, (W, C)).astype(np.float32)
    h = np.zeros((n, n), np.float32)
    shade = np.zeros((n, n), np.float32)
    aspect = C / W                              # a row's height in stitch widths is 1/aspect
    for di in (-1, 0, 1):
        for dj in (-1, 0, 1):
            i = i0 + di
            j = j0 + dj
            im, jm = i % W, j % C
            jt = jit[im, jm]
            for side in (-1.0, 1.0):
                # A leg runs from near the stitch's bottom middle up and out
                # to past the row's top corner (1.25 rows: it climbs behind
                # the row above, so rows interlock with no gap).
                rowh = 1.0 / aspect                     # a row's height in stitch widths
                x0, y0 = side * 0.06, 0.0
                x1, y1 = side * (0.40 + 0.02 * jt[..., 0]), 1.25 * rowh
                mx, my = (x0 + x1) * 0.5, (y0 + y1) * 0.5
                L = np.hypot(x1 - x0, y1 - y0)
                ex, ey = (x1 - x0) / L, (y1 - y0) / L    # along the leg
                dx = X - (i + 0.5) - mx
                dy = (Y - j) / aspect - my - 0.03 * jt[..., 1]
                b = dx * ex + dy * ey
                a = -dx * ey + dy * ex
                r = np.sqrt((a / (0.20 + 0.01 * jt[..., 2])) ** 2 + (b / (L * 0.5 + 0.06)) ** 2)
                leg = np.sqrt(np.clip(1.0 - r * r, 0.0, 1.0))
                # Plies: fine stripes slanting across the leg.
                ply = 0.86 + 0.14 * np.cos(2 * np.pi * (b * 7.0 + a * 4.0 * side))
                leg = leg * ply
                # The top of each leg passes behind the row above.
                behind = np.clip((b / (L * 0.5) - 0.45) / 0.5, 0.0, 1.0) * 0.4
                leg = leg * (1.0 - behind)
                take = leg > h
                h = np.where(take, leg, h)
                shade = np.where(take, 0.06 * tone[im, jm], shade)
    fibre = rng.normal(0, 1, (n, n)).astype(np.float32)
    fibre = _blur(fibre, 0.8) * 2.0 + _blur(rng.normal(0, 1, (n, n)).astype(np.float32), 3.0) * 4.0
    h = h + 0.05 * fibre
    shade = shade + 0.03 * _blur(fibre, 1.5)
    h = (h - h.min()) / (h.max() - h.min())
    return h.astype(np.float32), shade.astype(np.float32)


def jersey_rib(n=1024, seed=5):
    """(jersey height, shade, 1x1 rib height). The rib: every other wale
    knit and standing out, the purl wales between sunk deep in valleys, so
    the band reads as fine vertical cords, as on a sweater's cuffs, hem
    and turtleneck."""
    h, shade = jersey(n, seed)
    u = (np.arange(n, dtype=np.float32) + 0.5) / n
    X = (u * WALES)[None, :].repeat(n, 0)
    col = 0.5 + 0.5 * np.cos(np.pi * (X - 0.5))
    rib = h * (0.35 + 0.65 * col) + 0.45 * col
    rib = (rib - rib.min()) / (rib.max() - rib.min())
    return h, shade, rib.astype(np.float32)


if __name__ == '__main__':
    import sys
    from PIL import Image
    h, s = jersey(int(sys.argv[2]) if len(sys.argv) > 2 else 512)
    Image.fromarray((np.flipud(h) * 255).astype(np.uint8)).save(sys.argv[1])   # Blender rows run bottom-up
    print('ok', h.shape, float(s.min()), float(s.max()))
