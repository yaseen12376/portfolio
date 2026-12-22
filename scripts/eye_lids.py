"""Where his eyes open, for a blink on the page (src/character/frames.js `lids`).
Only his eyes open and his eyes shut are drawn; in between the page lays the
shut ones over the open ones as far down as the lid has come, and for that it
has to know each eye's opening. Read by pack_cameo_toolkit.py and
pack_cameo_experience.py."""
import numpy as np
from scipy.ndimage import binary_closing, binary_opening, label


def openings(a, b, px):
    """a: the frame, b: the same with his eyes shut (H x W x 4, 0-255), px: pixels in a unit.
    -> per eye [left corner x, y, right corner x, y, the upper lid's middle, the lower lid's]: whole pixels."""
    k = px / 160
    d = np.abs(a[..., :3].astype(np.float32) - b[..., :3].astype(np.float32)).max(2) * (a[..., 3] > 128)
    m = binary_opening(binary_closing(d > 42, iterations=max(1, round(2 * k))), iterations=max(1, round(1.5 * k)))
    L, n = label(m)
    if not n:
        return []
    size = np.bincount(L.ravel())[1:]
    out = []
    for q in np.argsort(-size)[:2]:
        if size[q] < 60 * k * k or size[q] < 0.12 * size.max():
            continue
        y, x = np.nonzero(L == q + 1)
        x0, x1 = int(x.min()), int(x.max())
        w = max(2, round(0.08 * (x1 - x0)))
        mid = np.abs(x - (x0 + x1) / 2) <= 0.14 * (x1 - x0) + 1
        out.append([x0, round(float(y[x < x0 + w].mean())), x1 + 1, round(float(y[x > x1 - w].mean())), int(y[mid].min()), int(y[mid].max()) + 1])
    return sorted(out)
