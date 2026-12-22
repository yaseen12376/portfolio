"""Where the right hand pinches the résumé: the thumb pad against the side of
the index finger (a key pinch, the relaxed rest hand's own thumb placement),
as a frame carried by hand.R.

    python paper_pinch.py      prints the pinch frame and how well a sheet
                               leaving it clears the hand at each in-plane angle

The frame (rest space, then carried by hand.R like the hand mesh):
  o  the contact between the thumb pad and the index finger's side
  n  the sheet's normal there (index side toward the thumb pad)
  s  the way the sheet leaves the pinch (in the sheet's plane, away from the
     hand: the in-plane angle that keeps the sheet clearest of the hand)
  e  along the pinched edge (n x s)
"""
import math, os, sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rigfk  # noqa: E402  (sets up bpy stubs, imports body)
import body as BD  # noqa: E402

F = np.float32


def _to_rest_R(q):
    """Hand-frame points -> rest-space points of the right hand."""
    turn, k = BD._hand_tk()
    R = BD.S.rot_z(turn)
    m = (np.atleast_2d(q).astype(float) * float(k)) @ np.asarray(R, float).T + np.asarray(BD.hand_wrist(), float)
    return m * np.array([-1.0, 1.0, 1.0])


def _closest(a0, a1, b0, b1):
    """Closest points of two segments."""
    d1, d2, r = a1 - a0, b1 - b0, a0 - b0
    A, E, Fv = d1 @ d1, d2 @ d2, d2 @ r
    C, B = d1 @ r, d1 @ d2
    den = A * E - B * B
    s = np.clip((B * Fv - C * E) / den, 0, 1) if den > 1e-12 else 0.0
    t = np.clip((B * s + Fv) / E, 0, 1)
    s = np.clip((B * t - C) / A, 0, 1)
    return a0 + s * d1, b0 + t * d2


def pinch_frame():
    BD.HAND_POSE = 'fist'
    fingers = BD._finger_paths()
    (tp, tr) = BD._thumb()
    idx_pts, idx_r = fingers[0]
    tp = np.asarray(tp, float)
    idx_pts = np.asarray(idx_pts, float)
    best = None
    for a in range(len(tp) - 1):
        for b in range(len(idx_pts) - 1):
            p, q = _closest(tp[a], tp[a + 1], idx_pts[b], idx_pts[b + 1])
            d = np.linalg.norm(p - q)
            if best is None or d < best[0]:
                best = (d, p, q, a, b)
    d, pt, pi, a, b = best
    rt = tr[min(a + 1, len(tr) - 1)]
    ri = idx_r[min(b + 1, len(idx_r) - 1)]
    n = (pt - pi) / max(d, 1e-9)                      # index side -> thumb pad
    # the contact: between the two surfaces, weighted by their radii
    o = pi + n * (ri + 0.5 * (d - ri - rt))
    return _to_rest_R(o)[0], _to_rest_R(o + 0.05 * n)[0], (d, ri, rt)


def hand_sdf_rest_R(p):
    """The right (fist) hand's field at rest-space points (mirrored to the left)."""
    BD.HAND_POSE = 'fist'
    return BD.hands(np.atleast_2d(p).astype(F)).astype(float)


def frame(theta_deg):
    """The pinch frame (rest space) with the sheet leaving at in-plane angle theta."""
    o, on, _ = pinch_frame()
    n = (on - o) / np.linalg.norm(on - o)
    # in-plane reference: away from the wrist (down the hand), made normal to n
    wr = np.asarray(BD.hand_wrist(), float) * np.array([-1.0, 1.0, 1.0])
    ref = o - wr
    ref = ref - (ref @ n) * n
    ref /= np.linalg.norm(ref)
    side = np.cross(n, ref)
    th = math.radians(theta_deg)
    s = math.cos(th) * ref + math.sin(th) * side
    e = np.cross(n, s)
    return o, n, s, e


def clearance(theta_deg, L=0.71, S=0.55, start=0.06):
    """Least hand field over the sheet beyond `start` from the pinch (a half
    sheet around the pinched edge's middle), at angle theta."""
    o, n, s, e = frame(theta_deg)
    us = np.linspace(start, 0.5 * L, 8)
    vs = np.linspace(-0.25 * S, 0.25 * S, 9)
    P = np.array([o + u * s + v * e for u in us for v in vs])
    return float(hand_sdf_rest_R(P).min())


if __name__ == '__main__':
    o, on, (d, ri, rt) = pinch_frame()
    print(f'pinch (rest, right hand) {np.round(o, 4)}  thumb-index gap {d:.3f} (radii {ri:.3f}, {rt:.3f}, hand frame)')
    res = [(th, clearance(th)) for th in range(-180, 180, 15)]
    for th, c in res:
        print(f'  theta {th:+4d}  least clearance {c:+.3f}')
    th = max(res, key=lambda r: r[1])[0]
    print('best theta', th)
