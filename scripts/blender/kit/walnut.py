"""A figured walnut veneer of our own, painted here: long grain in waves, as a wide board shows it. It repeats without a seam both ways.

  python scripts/blender/kit/walnut.py <out.png>      to look at it"""
import os
import struct
import zlib

import numpy as np

ID, SIZE = 'own_walnut', (1.0, 0.25)      # of a tile a metre long
W, H = 1000, 250


def field(rng, ax, ay, slope):
    """Smooth noise that repeats: ax, ay: how many hills along and across."""
    fx, fy = np.meshgrid(np.fft.fftfreq(W, 1 / W), np.fft.fftfreq(H, 1 / H)); r = np.hypot(fx / ax, fy / ay)
    s = np.fft.ifft2(np.fft.fft2(rng.standard_normal((H, W))) * np.where(r > 0, 1 / (1 + r ** slope), 0)).real; return (s - s.mean()) / s.std()


def paint():
    """In light, not in code values: [h, w, 3]."""
    rng = np.random.default_rng(7); y = np.arange(H)[:, None] / H
    hills = field(rng, 1.6, 1.5, 5.0) * 0.50 + field(rng, 6.0, 2.6, 5.0) * 0.07      # the board's figure: rings cut lengthwise
    ring = 6.0 * y + 1.55 * hills; t = np.abs((ring % 1.0) * 2 - 1); t = t * t * (3 - 2 * t)
    fine, pore = field(rng, 14, 70, 3.0), field(rng, 26, 120, 4.0); tone = field(rng, 2.0, 1.0, 5.0)
    v = np.clip(0.18 + 0.52 * t + 0.10 * fine + 0.07 * tone, 0, 1); v = np.where(pore > 1.5, v * 0.72, v)
    a, b, c = (np.array(x) for x in ((0.030, 0.0125, 0.0065), (0.125, 0.056, 0.026), (0.255, 0.128, 0.062))); v = v[..., None]
    return np.where(v < 0.55, a + (b - a) * v / 0.55, b + (c - b) * (v - 0.55) / 0.45)


def save(path):
    x = paint(); s = (np.where(x <= 0.0031308, x * 12.92, 1.055 * x ** (1 / 2.4) - 0.055) * 255 + 0.5).astype(np.uint8); os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    part = lambda k, d: struct.pack('>I', len(d)) + k + d + struct.pack('>I', zlib.crc32(k + d)); rows = np.concatenate([np.zeros((H, 1), np.uint8), s.reshape(H, -1)], 1).tobytes()      # (a PNG by hand: Blender's Python has nothing to write one)
    with open(path, 'wb') as f:
        f.write(b'\x89PNG\r\n\x1a\n' + part(b'IHDR', struct.pack('>IIBBBBB', W, H, 8, 2, 0, 0, 0)) + part(b'IDAT', zlib.compress(rows, 9)) + part(b'IEND', b''))


def ready(geo, assets):
    """Known to geo.textured from here on."""
    file = f'textures/{ID}/{ID}.png'; path = os.path.join(assets, file)
    if not os.path.exists(path) or os.path.getmtime(path) < os.path.getmtime(__file__):
        save(path)
    geo._manifest()['textures'][ID] = {'name': 'Walnut', 'size': list(SIZE), 'file': file}; return ID


if __name__ == '__main__':
    import sys
    save(sys.argv[1])
