"""A seconds-fast look at the Work lean: his skinned meshes as shaded points,
from the page camera, the front, the side and above, with the building's box.

usage: python lean_look.py <work_lean.json> <out.jpg> [pose index]
"""
import os, sys, json, math
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import skin_contact as K  # noqa: E402
from rigfk import pose  # noqa: E402
import clips as CL  # noqa: E402
import work_arms as WA  # noqa: E402

C = {'sweater_body': (150, 45, 70), 'sleeves': (175, 60, 85), 'trousers': (60, 70, 110), 'shoes': (90, 90, 95)}
FILES = {'sweater_body': 'sweater_body_0.006_a_c661a2ca', 'sleeves': K.SLEEVES, 'trousers': 'trousers_0.006_0386ff89', 'shoes': 'shoes_0.006_a_0386ff89'}


def box():
    n = 260
    u, v = np.meshgrid(np.linspace(0, 1, n), np.linspace(0, 1, n)); u, v = u.ravel(), v.ravel()
    x = WA.X0 + u * (WA.X1 - WA.X0); y = WA.BACK + v * (WA.FRONT - WA.BACK); z = WA.TOP - 1.2 * v
    one = np.ones_like(u)
    top = np.stack([x, y, WA.TOP * one], 1)
    fr = np.stack([x, WA.FRONT * one, z], 1)
    sd = np.stack([WA.X1 * one, WA.BACK + u * (WA.FRONT - WA.BACK), z], 1)
    N = lambda a: np.tile(a, (len(u), 1)).astype(float)
    return np.vstack([top, fr, sd]), np.vstack([N((0, 0, 1)), N((0, -1, 0)), N((1, 0, 0))])


def view(V, N, col, tg, az, el, half, W=760, H=620):
    a, e = math.radians(az), math.radians(el)
    d = np.array([math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)])
    r = np.array([math.cos(a), math.sin(a), 0.0]); u = np.cross(d, r)
    if u[2] < 0:
        u = -u
    q = V - np.array(tg); s = W / 2 / half
    px, py, z = W / 2 + q @ r * s, H / 2 - q @ u * s, q @ d
    lit = 0.25 + 0.75 * np.clip(N @ (0.75 * d + 0.5 * u - 0.45 * r) / 1.0, 0, 1)
    face = N @ d > -0.05
    im, zb = np.full((H, W, 3), 22, np.uint8), np.full((H, W), -1e9)
    o = np.nonzero(face)[0]; o = o[np.argsort(z[o])]
    cc = np.clip(col[o] * lit[o, None], 0, 255).astype(np.uint8)
    for dx in (0, 1):
        for dy in (0, 1):
            ix, iy = (px[o] + dx).astype(int), (py[o] + dy).astype(int)
            m = (ix >= 0) & (ix < W) & (iy >= 0) & (iy < H)
            zz = np.full((H, W), -1e9); ii = np.zeros((H, W, 3), np.uint8)
            zz[iy[m], ix[m]] = z[o][m]; ii[iy[m], ix[m]] = cc[m]        # painter's order: the last is the nearest
            t = zz > zb
            im[t] = ii[t]; zb[t] = zz[t]
    return im


def main():
    p = json.load(open(sys.argv[1]))['poses'][int(sys.argv[3]) if len(sys.argv) > 3 else 0]
    P = pose({b: tuple(v) for b, v in p['rot'].items()}, {b: tuple(v) for b, v in p['loc'].items()})
    V, N, co = [], [], []
    for nm, f in FILES.items():
        z = np.load(os.path.join(K.CACHE, f + '.npz')); v, n = z['v'].astype(float), z['n'].astype(float)
        for s in 'LR':
            part = K.Part(v, n, K.RG.WEIGHTS[nm], s)
            a, b = part.at(P, normals=True); V.append(a); N.append(b); co.append(np.tile(C[nm], (len(a), 1)))
    for s, kind in (('L', 'fist'), ('R', p.get('hand_R', 'fist'))):
        part = K.Part(*K.hand_mesh(kind), K.RG.weights_hand, s)
        a, b = part.at(P, normals=True); V.append(a); N.append(b)
        co.append(np.tile((225, 180, 150) if s == 'L' else (200, 150, 120), (len(a), 1)))
    # the head as a ball, for where it is
    M = P['head'] @ K.IREST['head']
    t = np.random.default_rng(0).normal(size=(60000, 3)); t /= np.linalg.norm(t, axis=1, keepdims=True)
    h = (t * np.array([0.52, 0.55, 0.72]) + np.array([0, -0.15, -0.35])) @ M[:3, :3].T + M[:3, 3]
    V.append(h); N.append(t); co.append(np.tile((95, 80, 72), (len(h), 1)))
    a, b = box(); V.append(a); N.append(b); co.append(np.tile((170, 170, 180), (len(a), 1)))
    V, N, co = np.vstack(V), np.vstack(N), np.vstack(co).astype(float)
    tg = (0.0, -0.6, WA.TOP + 0.25)
    az, el = CL.WORK_CAM[2], CL.WORK_CAM[3]
    ims = [view(V, N, co, tg, az, el, 1.25), view(V, N, co, tg, 0.0, 8.0, 1.25),
           view(V, N, co, tg, 80.0, 8.0, 1.25), view(V[V[:, 2] < WA.TOP + 0.62], N[V[:, 2] < WA.TOP + 0.62], co[V[:, 2] < WA.TOP + 0.62], tg, 0.0, 89.0, 1.25)]
    Image.fromarray(np.vstack([np.hstack(ims[:2]), np.hstack(ims[2:])])).save(sys.argv[2], quality=90)


if __name__ == '__main__':
    main()
