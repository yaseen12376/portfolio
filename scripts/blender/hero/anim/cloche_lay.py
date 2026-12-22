"""A lit frame of the case study's three moments put together: him (build_cloche.py's f_####.png), and over him, where its
m_####.png says the glass is the first thing seen, the light on the glass (worked out here: a formula, no rendering). What comes
out is a picture the page can lay over itself: a highlight on clear glass covers what is behind it as far as it is bright.

picture(...) is what scripts/pack_cameo_cloche.py packs and what the review sheets show."""
import json, math
import cv2
import numpy as np
from PIL import Image


SOFT = 3                                                # px of these pictures: two of the page's

BARE, HIM = 0.80, 0.55                                  # (m_####.png's green, 0..1)


def neutral(c):
    """Scene light -> the page's own drawing of it (Khronos Neutral, as three.js draws the jar), 0..1."""
    c = np.maximum(np.asarray(c, np.float32), 0); x = c.min(-1, keepdims=True); c = c - np.where(x < 0.08, x - 6.25 * x * x, 0.04)
    peak = np.maximum(c.max(-1, keepdims=True), 1e-9); s, d = 0.76, 0.24; new = 1 - d * d / (peak + d - s); g = 1 - 1 / (0.15 * (peak - new) + 1)
    c = np.where(peak < s, c, c * new / peak * (1 - g) + new * g); return np.where(c <= 0.0031308, 12.92 * c, 1.055 * np.maximum(c, 1e-9) ** (1 / 2.4) - 0.055)


class Light:
    """The light on the glass, by frame name: what its near wall and its knob mirror of the jar's lamps, worked out as the
    page's own glass does it (src/three/piece-glass.js: outsideLight, jarAt, the knob), so that one can take over from the
    other. The low light behind, in the project's own colour, stays the page's: it only draws a hair-thin line."""
    FAR = 1.0                                           # how far along the lamps go with the glass: all the way, as lamps a long way off seem to (standing still, one ends up beside it and its shine a ragged shard)
    ETA, R, HW, WALL, NECK, BALL = 1.17, 0.42, 0.60, 0.011, 0.024, 0.052                 # pieces/_kit.py
    LAMPS = (((-2.5, -2.1, 1.55), 440, 0.85, 2.1, '#f1f4ff'), ((-1.75, 1.55, 1.1), 420, 0.3, 2.3, '#e6ecff'), ((1.85, 1.35, 1.1), 360, 0.3, 2.3, '#bdabfb'))

    def __init__(self, scene, view='jar', ss=4):
        D = scene; v = D['views'][view]; self.D, self.v, self.ss = D, v, ss; self.at_ = np.array([*D['jar'], D['floor']]); jk = D['jk']
        p = math.radians(v['pitch']); self.fw = np.array([0, math.cos(p), -math.sin(p)]); self.up = np.array([0, math.sin(p), math.cos(p)]); self.eye = (np.array(v['target']) - self.at_) / jk - self.fw * v['dist'] / jk; self.dist = v['dist'] / jk
        lin = lambda h: np.array([(lambda c: c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)(int(h[i:i + 2], 16) / 255) for i in (1, 3, 5)]); unit = lambda q: q / np.linalg.norm(q); mid = np.array([0, 0, 0.13 + 0.45]); self.lamps = []
        for q, w, sx, sy, col in self.LAMPS:
            q = np.array(q, float); n = unit(mid - q); x = unit(np.cross(n, [0, 0, 1.0])); y = np.cross(x, n)
            self.lamps.append((q, n, x, y, sx / 2, sy / 2, w / (sx * sy * math.pi) * lin(col)))
        nz = math.sqrt(self.BALL ** 2 - self.NECK ** 2); self.neck = self.HW + math.sqrt((self.R + self.WALL) ** 2 - self.NECK ** 2); self.ball = self.neck + 0.026 + nz; self.last = (None, None); self.by = {f['name']: f.get('glass') for f in v['frames']}

    @staticmethod
    def fresnel(c, n):
        t = np.sqrt(np.maximum(0, 1 - (1 - c * c) / (n * n))); rs = (c - n * t) / (c + n * t); rp = (n * c - t) / (n * c + t); return 0.5 * (rs * rs + rp * rp)

    def outside(self, P, R):
        L = np.zeros_like(P)
        for q, n, x, y, hx, hy, rad in self.lamps:
            den = -(R @ n); t = -((q - P) @ n) / np.maximum(den, 1e-4); h = P + R * t[:, None] - q; L += (((den > 1e-4) & (t > 0) & (np.abs(h @ x) < hx) & (np.abs(h @ y) < hy))[:, None]) * rad
        return L

    def wall(self, P, N, V):
        """Its near wall, both faces of it, at P (the lamps' own frame)."""
        c0 = np.clip((N * V).sum(1), 1e-4, 1); r1 = self.fresnel(c0, self.ETA); r2 = self.fresnel(np.sqrt(np.maximum(0, 1 - (1 - c0 * c0) / self.ETA ** 2)), self.ETA)
        r = r1 + (1 - r1) ** 2 * r2 / np.maximum(1e-4, 1 - r1 * r2); return self.outside(P, 2 * c0[:, None] * N - V) * r[:, None]

    def at(self, name, box):
        """(what is drawn of it, how much of each pixel is glass, how squarely it is seen there: 1 face on, 0 at its outline) in a part of the picture (px: left, top, width, height)."""
        g = self.by[name]; key = json.dumps([g, list(box)])
        if self.last[0] == key:
            return self.last[1]
        x0, y0, w, h = box; ss, v, jk = self.ss, self.v, self.D['jk']; Rm = np.array(g['R']); c = (np.array(g['c']) - self.at_) / jk; ro, H = self.R + self.WALL, self.HW; far = (c - [0, 0, 0.13]) * self.FAR
        # only where it is: the box round it
        pts = np.array([[a, b, z] for a in (-ro, ro) for b in (-ro, ro) for z in (0, self.ball + self.BALL)]) @ Rm.T + c - self.eye; dep = pts @ self.fw; k = self.dist / dep * jk * v['px']; X, Y = pts[:, 0] * k - v['box'][0] * v['px'], v['box'][1] * v['px'] - (pts @ self.up) * k
        X0, X1, Y0, Y1 = max(x0, int(X.min()) - 2), min(x0 + w, int(X.max()) + 3), max(y0, int(Y.min()) - 2), min(y0 + h, int(Y.max()) + 3); L, on, face = np.zeros((h, w, 3), np.float32), np.zeros((h, w), np.float32), np.zeros((h, w), np.float32)
        if X1 > X0 and Y1 > Y0:
            u = ((np.arange((X1 - X0) * ss) + 0.5) / ss + X0) / v['px'] + v['box'][0]; q = v['box'][1] - ((np.arange((Y1 - Y0) * ss) + 0.5) / ss + Y0) / v['px']; uu, qq = np.meshgrid(u / jk, q / jk); n = uu.size
            d = uu.reshape(-1, 1) * [1.0, 0, 0] + qq.reshape(-1, 1) * self.up + self.fw * self.dist; d /= np.linalg.norm(d, axis=1)[:, None]; o = (self.eye - c) @ Rm; d = d @ Rm; T, N = np.full(n, 1e9), np.zeros((n, 3))    # (in the glass's own frame)
            def hit(t, ok, nrm):
                m = ok & (t > 0) & (t < T); T[m] = t[m]; N[m] = nrm(o + d[m] * t[m, None])
            def tube(r, lo, hi):
                a = (d[:, :2] ** 2).sum(1); b = d[:, :2] @ o[:2]; e = b * b - a * (o[:2] @ o[:2] - r * r); t = (-b - np.sqrt(np.maximum(e, 0))) / a; z = o[2] + d[:, 2] * t; hit(t, (e > 0) & (z >= lo) & (z <= hi), lambda p: np.c_[p[:, :2] / r, np.zeros(len(p))])
            def ball(z0, r, ok):
                q_ = o - [0, 0, z0]; b = d @ q_; e = b * b - (q_ @ q_ - r * r); t = -b - np.sqrt(np.maximum(e, 0)); z = o[2] + d[:, 2] * t; hit(t, (e > 0) & ok(z), lambda p: (p - [0, 0, z0]) / r)
            tube(ro, 0.0, H); ball(H, ro, lambda z: z > H); shell = T.copy(); tube(self.NECK, self.neck, self.neck + 0.026); ball(self.ball, self.BALL, lambda z: z > self.neck + 0.026)
            m = np.nonzero(T < 1e8)[0]; top = T[m] < shell[m] - 1e-9; S = np.zeros((n, 3)); V = -d[m]; P = o + d[m] * T[m, None]; N = N[m]; back = lambda p: p @ Rm.T
            out = np.zeros((len(m), 3)); i = ~top; out[i] = self.wall(back(P[i]) + c - far, back(N[i]), back(V[i]))
            if top.any():                               # the knob: solid glass, the room in its surface, and through it the dome below
                p, nn, vv = P[top], N[top], V[top]; c0 = np.clip((nn * vv).sum(1), 1e-4, 1); r1 = self.fresnel(c0, self.ETA); out[top] = self.outside(back(p) + c - far, back(2 * c0[:, None] * nn - vv)) * r1[:, None]
            S[m] = out; hits, fc = np.zeros(n), np.zeros(n); hits[m] = 1; fc[m] = (N * V).sum(1); sh = (Y1 - Y0, ss, X1 - X0, ss); t = (slice(Y0 - y0, Y1 - y0), slice(X0 - x0, X1 - x0))
            # (the light is averaged first and drawn after, as the page does it: a hair-thin bright line keeps its strength)
            # (and, as there, over a pixel of the page either side: these lamps are so bright that a sliver of one is white)
            L[t] = neutral(cv2.blur(S.reshape(*sh, 3).mean((1, 3)).astype(np.float32), (SOFT, SOFT))); on[t] = hits.reshape(sh).mean((1, 3)); face[t] = fc.reshape(sh).mean((1, 3)) / np.maximum(on[t], 1e-3)
        self.last = (key, (L, on, face)); return L, on, face


def picture(f, m=None, light=None, name=None, box=None, gain=1.0):
    """-> (colour times cover, cover), 0..1."""
    a = np.asarray(Image.open(f).convert('RGBA'), np.float32) / 255; c, al = a[..., :3] * a[..., 3:], a[..., 3]
    if light is None:
        return c, al
    q = np.asarray(Image.open(m), np.float32) / 255; m, room = (q[..., 0], q[..., 1]) if q.ndim == 3 else (q, 1 - al); L, on, face = light.at(name, box); part = np.clip(m / np.maximum(on, 1e-3), 0, 1)[..., None]
    # through the glass only he covers the page: the glass's own tint and edges are the page's to draw. (What little of the
    # room's light he gives back himself, his skin most, is not the empty room: BARE is what the clearest glass keeps, HIM what he leaves.)
    him = np.clip((BARE - room) / (BARE - HIM), 0, 1); al = al * (1 - m) + np.minimum(al, him) * m
    c = 1 - (1 - np.minimum(c, np.maximum(al, 0.12)[..., None])) * (1 - np.clip(L * gain * part, 0, 1)); return c, np.maximum(al, c.max(-1))
