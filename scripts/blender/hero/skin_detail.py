"""
A tiling skin micro-relief height map, built in numpy.

Free CC0 skin-detail scans are hard to come by: ambientCG and Poly Haven have
none, and the one CC0 set found ("Human Materials 1" on Sketchfab) needs a
signed-in download. So the map is built from the structure of real skin
(what scanned micro maps such as texturing.xyz's show up close):

  plateaus  skin is divided into small flat polygonal plateaus by fine
            grooves: the edges of a Voronoi diagram (thin, mostly straight,
            meeting in junctions), at two scales, the fine one shallower;
  pores     small round pits, a spread of sizes, more of them sitting in
            the groove junctions;
  swell     a faint low-frequency unevenness, so the relief isn't uniform.

(Band-noise zero crossings, the first try, meandered like brain coral.)

Sites wrap round the tile and the blurs are periodic (FFT), so the tile
repeats without a seam. The figure has no UVs, so the material box-projects
this tile in object space and feeds it to a bump, not a tangent-space normal
map.
"""

from __future__ import annotations

import numpy as np


def _blur(a, k, sigma_px):
    return np.real(np.fft.ifft2(np.fft.fft2(a) * np.exp(-2 * (np.pi * sigma_px * k) ** 2))).astype(np.float32)


def _voronoi_edges(rng, n, cells, stretch=1.0, rows=256):
    """Distance (px) from each pixel to the nearest Voronoi edge, for a
    jittered grid of cells x cells sites wrapping round an n x n tile; and
    the distance to the nearest site (F1)."""
    c = n / cells
    sites = (np.stack(np.meshgrid(np.arange(cells), np.arange(cells), indexing='ij'), -1)
             + rng.uniform(0.1, 0.9, (cells, cells, 2))) * c        # [i, j] -> (y, x) px
    edge = np.empty((n, n), np.float32)
    f1 = np.empty((n, n), np.float32)
    xs = np.arange(n, dtype=np.float32) + 0.5
    for r0 in range(0, n, rows):
        ys = np.arange(r0, min(r0 + rows, n), dtype=np.float32) + 0.5
        Y, X = np.meshgrid(ys, xs, indexing='ij')
        ci, cj = (Y // c).astype(int), (X // c).astype(int)
        d = []
        for di in (-1, 0, 1):
            for dj in (-1, 0, 1):
                ii, jj = ci + di, cj + dj
                s = sites[ii % cells, jj % cells]
                sy = s[..., 0] + (ii - ii % cells) * c
                sx = s[..., 1] + (jj - jj % cells) * c
                d.append(np.sqrt(((sy - Y) * stretch) ** 2 + (sx - X) ** 2))
        d = np.sort(np.stack(d), axis=0)
        edge[r0:r0 + len(ys)] = 0.5 * (d[1] - d[0])
        f1[r0:r0 + len(ys)] = d[0]
    return edge, f1, c


def micro_relief(n=2048, seed=11):
    """Height in 0..1 (1 the plateau tops), shape (n, n)."""
    rng = np.random.default_rng(seed)
    f = np.fft.fftfreq(n).astype(np.float32)
    kx, ky = np.meshgrid(f, f)
    k = np.sqrt(kx * kx + ky * ky)

    e1, f1, c1 = _voronoi_edges(rng, n, 64, stretch=1.25)    # ~32 px plateaus
    e2, _, _ = _voronoi_edges(rng, n, 150)                   # ~14 px subdivisions
    grooves = np.exp(-(e1 / 1.6) ** 2) + 0.45 * np.exp(-(e2 / 1.0) ** 2)
    junction = np.exp(-(e1 / 3.0) ** 2) * np.exp(-(e2 / 3.0) ** 2)
    dome = 0.12 * np.clip(1.0 - f1 / c1, 0, 1)                # plateau tops a touch rounded

    pores = np.zeros((n, n), np.float32)
    # Face skin is pore-led (the hand-like groove net alone read as the back
    # of a hand).
    for density, sigma, depth in ((1 / 520, 2.0, 1.0), (1 / 320, 1.1, 0.6)):
        p = (rng.random((n, n)) < density * (0.3 + 3.0 * junction)).astype(np.float32)
        pit = _blur(p, k, sigma)
        pores += depth * pit / max(np.percentile(pit[p > 0], 50), 1e-6)

    swell = _blur(rng.standard_normal((n, n)).astype(np.float32), k, 40.0)
    swell /= swell.std()
    h = 1.0 - 0.36 * np.clip(grooves, 0, 1.2) - 0.75 * np.clip(pores, 0, 1) + dome + 0.06 * swell
    h = _blur(h, k, 0.5)
    lo, hi = np.percentile(h, [0.5, 99.5])
    return np.clip((h - lo) / (hi - lo), 0, 1).astype(np.float32)
