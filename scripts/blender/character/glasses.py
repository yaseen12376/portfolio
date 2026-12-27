"""A pair of glasses fitted to a face: the frame stands just clear of nose, brow and lashes, the arms run back to the ears.
Called by look.py; the sizes come from the head itself."""
import os

import numpy as np

F = np.float32


def ss(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def swept(P, up, w, h, closed, seg=14, n=3.2):
    """A rounded bar along P: w across (in the plane), h along `up`."""
    T = unit(np.roll(P, -1, 0) - np.roll(P, 1, 0)) if closed else unit(np.gradient(P, axis=0))
    U = unit(up - (up * T).sum(1)[:, None] * T); A = np.cross(T, U)
    a = np.linspace(0, 2 * np.pi, seg, endpoint=False); c, s = np.cos(a), np.sin(a)
    x, y = np.sign(c) * np.abs(c) ** (2 / n), np.sign(s) * np.abs(s) ** (2 / n)
    w, h = np.broadcast_to(w, len(P)), np.broadcast_to(h, len(P))
    v = P[:, None] + A[:, None] * (x[None] * w[:, None] / 2)[..., None] + U[:, None] * (y[None] * h[:, None] / 2)[..., None]
    m = len(P); r = range(m if closed else m - 1)
    q = [[i * seg + j, i * seg + (j + 1) % seg, ((i + 1) % m) * seg + (j + 1) % seg, ((i + 1) % m) * seg + j] for i in r for j in range(seg)]
    v = v.reshape(-1, 3)
    if not closed:      # rounded ends
        for e, i0 in ((0, 0), (m - 1, (m - 1) * seg)):
            c_ = v[i0:i0 + seg].mean(0); k = len(v); v = np.vstack([v, c_ + (v[i0:i0 + seg] - c_) * 0.55 + T[e] * (0.25 * w[e]) * (-1 if e == 0 else 1), c_ + T[e] * (0.33 * w[e]) * (-1 if e == 0 else 1)])
            q += [[i0 + j, i0 + (j + 1) % seg, k + (j + 1) % seg, k + j] for j in range(seg)] + [[k + j, k + (j + 1) % seg, k + seg, k + seg] for j in range(seg)]
    return v, np.array(q)


def build(L, cid, mk, k):
    sk = np.load(os.path.join(L.D, cid, 'skin_dense.npz')); S = sk['v'].astype(float); ear = sk['ear'] > 0.5
    e, R = np.array(mk['eye']), mk['R']; M = {n: np.array(p) for n, p in mk['marks'].items()}
    # The rim: a full, soft circle a little wider than high, set slightly low.
    a, b, zc, xc = 1.00 * R, 0.95 * R, e[2] - 0.08 * R, e[0] + 0.15 * R
    th = np.linspace(0, 2 * np.pi, 120, endpoint=False); p = 2.25
    X = xc + a * np.sign(np.cos(th)) * np.abs(np.cos(th)) ** (2 / p); Z = zc + b * np.sign(np.sin(th)) * np.abs(np.sin(th)) ** (2 / p)
    lean, wrap = 0.10, 0.16                       # the top tips forward, the outer side goes back
    plane = lambda x, z, y0: y0 + wrap * np.maximum(np.abs(x) - xc * 0.4, 0) ** 2 / a - lean * (z - zc)
    front = S[(S[:, 1] < e[1] + R) & (np.abs(S[:, 0]) < xc + 1.6 * a) & (np.abs(S[:, 2] - zc) < 1.5 * b)]
    front = front[front[:, 0] > -0.004 * k]
    y0 = 9.0
    for x, z in zip(X, Z):      # as far back as the face allows, everywhere along the rim
        m = np.hypot(front[:, 0] - x, front[:, 2] - z) < 0.0055 * k
        if m.any():
            y0 = min(y0, front[m, 1].min() - 0.0042 * k - (plane(x, z, 0.0)))
    y0 = min(y0, e[1] - 1.30 * R)
    print('BODY glasses', cid, 'stand', round((e[1] - R - y0) / k * 1000, 1), 'mm before the eye')
    n = L.Nodes('acetate')      # dark tortoiseshell: amber clouds in near-black, polished
    co = n.node('TexCoord').outputs['Object']
    c = n.mix(n.ramp(n.noise(co, 62 / k, 3, 0.5, 0.8), 0.50, 0.68), (0.010, 0.006, 0.005), (0.190, 0.066, 0.016))
    mat = n.surface(n.node('BsdfPrincipled', {'Base Color': c, 'Roughness': 0.16, 'Coat Weight': 0.6, 'Coat Roughness': 0.04, 'Subsurface Weight': 0.25, 'Subsurface Radius': (1.0, 0.35, 0.12), 'Subsurface Scale': 0.003 * k}).outputs[0])
    n = L.Nodes('lens'); lp = n.node('LightPath')      # thin glass: clear, with only its reflections
    fr = n.node('Fresnel', {'IOR': 1.36}).outputs[0]
    cam = n.math('MULTIPLY', fr, n.math('MULTIPLY', lp.outputs['Is Camera Ray'], 0.55))
    glass = n.surface(n.node('MixShader', {0: cam, 1: n.node('BsdfTransparent').outputs[0], 2: n.node('BsdfGlossy', {'Roughness': 0.0}).outputs[0]}).outputs[0])
    n = L.Nodes('hinge'); metal = n.surface(n.node('BsdfPrincipled', {'Base Color': (0.80, 0.56, 0.30), 'Metallic': 1.0, 'Roughness': 0.22}).outputs[0])
    w, h = 0.0074 * k, 0.0062 * k
    fwd = np.array([0, -1.0, 0])
    for sg in (1, -1):
        P = np.stack([X * sg, plane(X, Z, y0), Z], 1)
        v, q = swept(P, np.tile(fwd, (len(P), 1)), w * (1 + 0.22 * ss(-0.2, 1.0, np.sin(th))), h, True)
        L.mesh('glassesrim', v, q, mat, sub=1)
        rr = np.linspace(1, 0, 8); G = np.stack([np.stack([(xc + (X - xc) * r) * sg, plane(xc + (X - xc) * r, zc + (Z - zc) * r, y0) - 0.0028 * k * (1 - r ** 2), zc + (Z - zc) * r], 1) for r in rr])
        m = len(th); L.mesh('glasseslens', G.reshape(-1, 3), np.array([[i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j] for i in range(7) for j in range(m)]), glass)
        # The arm: from the rim's upper outer corner round the temple, along the head, down behind the ear.
        i = int(np.argmin(np.abs(th - np.radians(28)))); p0 = np.array([X[i] + 0.002 * k, plane(X[i], Z[i], y0) + 0.002 * k, Z[i]])
        E = S[ear & (S[:, 0] > 0)]; top = E[E[:, 2] > np.quantile(E[:, 2], 0.80)]; root = np.array([np.quantile(top[:, 0], 0.03), top[:, 1].mean(), E[:, 2].max() - 0.010 * k])
        p1 = p0 + np.array([0.010 * k, 0.010 * k, 0.0]); side = S[(~ear) & (S[:, 0] > 0)]
        t = np.linspace(0, 1, 40); pts = p1[None] * (1 - t[:, None]) + root[None] * t[:, None]
        for j, q_ in enumerate(pts):      # never inside the temple
            m = (np.abs(side[:, 1] - q_[1]) < 0.007 * k) & (np.abs(side[:, 2] - q_[2]) < 0.007 * k)
            if m.any():
                pts[j, 0] = max(q_[0], side[m, 0].max() + 0.0034 * k)
        for _ in range(12):
            pts[1:-1, 0] = np.maximum(pts[1:-1, 0], 0.5 * pts[1:-1, 0] + 0.25 * (pts[:-2, 0] + pts[2:, 0]))
        tail = np.array([pts[-1] + [-0.002 * k * s, 0.030 * k * s, -0.030 * k * s ** 2] for s in np.linspace(0.12, 1, 10)])
        A = np.vstack([p0, (p0 + p1) / 2, pts, tail])
        for _ in range(3):
            A[1:-1] = 0.5 * A[1:-1] + 0.25 * (A[:-2] + A[2:])
        A = A * [sg, 1, 1]
        v, q = swept(A, np.tile([0, 0, 1.0], (len(A), 1)), 0.0040 * k, np.linspace(0.0082, 0.0066, len(A)) * k, False)
        L.mesh('glassesarm', v, q, mat, sub=1)
        c_ = p0 * [sg, 1, 1] + np.array([0.001 * k * sg, -h * 0.50, 0])      # two small brass pins on the front
        a_ = np.linspace(0, 2 * np.pi, 20, endpoint=False)
        for dz in (0.0016, -0.0016):
            ring = [np.stack([c_[0] + r * np.cos(a_), np.full(20, c_[1] - y), c_[2] + dz * k + r * np.sin(a_)], 1) for r, y in ((0.0010 * k, 0), (0.0009 * k, 0.0004 * k), (1e-6, 0.0006 * k))]
            L.mesh('glassespin', np.concatenate(ring), np.array([[i * 20 + j, i * 20 + (j + 1) % 20, (i + 1) * 20 + (j + 1) % 20, (i + 1) * 20 + j] for i in range(2) for j in range(20)]), metal)
    # The bridge: a low arch between the rims, over the nose.
    i = int(np.argmin(np.abs(th - np.radians(152)))); q0 = np.array([X[i], plane(X[i], Z[i], y0), Z[i]]); t = np.linspace(-1, 1, 24)
    B = np.stack([q0[0] * t, q0[1] - 0.0030 * k * (1 - t ** 2), q0[2] + 0.0052 * k * (1 - t ** 2)], 1)
    v, q = swept(B, np.tile(fwd, (24, 1)), 0.0072 * k, 0.0058 * k, False)
    L.mesh('glassesbridge', v, q, mat, sub=1)
