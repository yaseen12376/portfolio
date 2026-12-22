"""The résumé as paper: a small position-based simulation of the sheet through
the Contact act (anim/contact_act.json), pinched by the right hand.

    python paper_sim.py            simulate, report, write contact_paper.npz
    python paper_sim.py --droop    only the cantilever test (tuning the bend)

The sheet lies on the floor (a little curl, as paper lies) until the grab.
From the grab the middle of its near short edge is held in the right hand's
pinch (thumb pad on the index finger's side, paper_pinch.py), eased in over
the lift's first frames; the row beside it softly holds the angle the sheet
leaves the fingers at. The rest is free: gravity, the bend of paper (stiff
but not a board), air on its face (what makes paper float and flutter), the
floor, his body. At the release the hand lets go and the sheet keeps the
speed the throw gave it; the page takes it over at the hand-off
(clips.ACT_HANDOFF).

Units: the rig's (he is ~4.4 tall: ~2.5 units a metre).
Output contact_paper.npz: verts (frames, 2*NX*NY, 3) world positions of the
sheet's top and bottom faces (clip_paper's vertex order), for frames
0 .. HANDOFF-1; nx, ny, thick.
"""
import json, math, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rigfk as FK  # noqa: E402
import act_rig as A  # noqa: E402
import solve_act as SA  # noqa: E402
import paper_pinch as PP  # noqa: E402

L, S = SA.PAPER_SIZE
NX, NY = 15, 11
THICK = 0.002
FPS = 24
G = 9.81 * 2.5
SUB, ITERS = 16, 6
K_STRETCH, K_SHEAR, K_BEND = 1.0, 0.9, 0.4
K_LONG = 0.6                   # the longer spans' share of the bend stiffness
K_TAN = (0.7, 0.35, 0.15)      # the rows beside the pinch: held flat at the angle the fingers set, less and less
DRAG_N, DRAG_T, DAMP = 0.55, 0.03, 0.8
HAIR = 0.18                    # the hair stands this far off the skull field
MARGIN = 0.012
THETA = -65.0                  # the sheet's way out of the pinch (paper_pinch.py: clearest of the hand)
GRAB, LIFT, RELEASE = 50, 53, 84
# Art direction: while he reads it and shows it, the sheet is drawn toward
# hanging still from the pinch (in the plane the fingers set, its curl
# bowing it), so those beats read; the physics still sways and flexes it.
# (frames, peak pull per substep)
GOAL = ((57, 65, 0.035), (66, 76, 0.06))
SET = 61                       # by here the pinch holds the sheet's edge at its own angle (from the grab: one point)
HANDOFF = 88                   # clips.ACT_HANDOFF
OUT = os.path.join(HERE, 'contact_paper.npz')

us = (np.arange(NX) / (NX - 1) - 0.5) * L
vs = (np.arange(NY) / (NY - 1) - 0.5) * S
IDX = lambda i, j: j * NX + i  # noqa: E731
N = NX * NY


def _curl(i, j):
    """The sheet's own shape: the slight curl paper keeps (the floor sheet's),
    so lifting it doesn't iron it flat; the bend constraints remember it."""
    u, v = us[i], vs[j]
    return np.array([u, v, 0.055 * (2 * u / L) ** 2 + 0.016 * (2 * v / S) ** 2])


def _constraints():
    c = []
    for j in range(NY):
        for i in range(NX):
            # neighbours (stretch, shear), then ever longer spans: paper
            # resists bending over its whole width, not just between
            # neighbours (one-apart spans alone let it roll into a tube)
            for di, dj, k in ((1, 0, K_STRETCH), (0, 1, K_STRETCH), (1, 1, K_SHEAR), (1, -1, K_SHEAR),
                              (2, 0, K_BEND), (0, 2, K_BEND), (2, 2, K_BEND * 0.5), (2, -2, K_BEND * 0.5),
                              (3, 0, K_BEND * K_LONG), (0, 3, K_BEND * K_LONG), (4, 0, K_BEND * K_LONG), (0, 4, K_BEND * K_LONG),
                              (3, 3, K_BEND * K_LONG * 0.5), (3, -3, K_BEND * K_LONG * 0.5)):
                i2, j2 = i + di, j + dj
                if 0 <= i2 < NX and 0 <= j2 < NY:
                    a, b = IDX(i, j), IDX(i2, j2)
                    rest = float(np.linalg.norm(_curl(i2, j2) - _curl(i, j)))
                    c.append((a, b, rest, k))
    # Gauss-Seidel in groups that share no vertex (greedy colouring): each
    # group is one vectorised step, and the sheet converges like a sequential
    # solve (averaged Jacobi let it stretch a fifth under a fast hand)
    groups, used = [], []
    for a, b, r, k in sorted(c, key=lambda q: -q[3]):
        for g, u in zip(groups, used):
            if a not in u and b not in u:
                g.append((a, b, r, k)); u.update((a, b))
                break
        else:
            groups.append([(a, b, r, k)]); used.append({a, b})
    return [tuple(np.array([q[m] for q in g]) for m in range(4)) for g in groups]


GROUPS = _constraints()


def project(x, w):
    """One Gauss-Seidel pass over the distance constraints, group by group."""
    x = x.copy()
    for CA, CB, CR, CK in GROUPS:
        d = x[CB] - x[CA]
        ln = np.linalg.norm(d, axis=1) + 1e-12
        wa, wb = w[CA], w[CB]
        ws = wa + wb
        ok = ws > 0
        f = np.zeros(len(CA))
        f[ok] = (ln[ok] - CR[ok]) / ln[ok] / ws[ok] * CK[ok]
        corr = f[:, None] * d
        x[CA] += corr * wa[:, None]
        x[CB] -= corr * wb[:, None]
    return x


def normals(x):
    g = x.reshape(NY, NX, 3)
    du = np.gradient(g, axis=1)
    dv = np.gradient(g, axis=0)
    n = np.cross(du, dv)
    n /= np.linalg.norm(n, axis=2, keepdims=True) + 1e-12
    return n.reshape(-1, 3)


# ------------------------------------------------------------------ the body
class Body:
    """His body at one frame, for keeping the sheet out of it."""

    def __init__(self, P):
        self.P = P
        X = A.posed_samples(P)
        keep = (A.SK == 'arm') & ~np.array([b.endswith('.R') for b in A.SB])
        keep |= (A.SK == 'hand') & np.array([b.endswith('.L') for b in A.SB])
        self.sph, self.rad = X[keep], A.SR[keep]

    def sdf(self, X):
        P = self.P
        d = A.torso_sdf(A.rest_of(P, X, A.TORSO_B))
        d = np.minimum(d, A.head_sdf(A.rest_of(P, X, ('head',))) - HAIR)
        for s in 'LR':
            d = np.minimum(d, A.leg_sdf(A.rest_of(P, X, (f'thigh.{s}', f'shin.{s}')), s))
        if len(self.sph):
            ds = np.linalg.norm(X[:, None, :] - self.sph[None], axis=2) - self.rad[None]
            d = np.minimum(d, ds.min(1))
        return d

    def push(self, x, free):
        """Points inside (or within MARGIN of) the body pushed out along the field's gradient."""
        X = x[free]
        d = self.sdf(X)
        near = d < MARGIN
        if not near.any():
            return x, 0.0
        Xn = X[near]
        h = 0.01
        gr = np.zeros_like(Xn)
        for k in range(3):
            e = np.zeros(3); e[k] = h
            gr[:, k] = (self.sdf(Xn + e) - self.sdf(Xn - e)) / (2 * h)
        gr /= np.linalg.norm(gr, axis=1, keepdims=True) + 1e-9
        X[near] = Xn + (MARGIN - d[near])[:, None] * gr
        x = x.copy()
        x[free] = X
        return x, float(max(0.0, -(d.min())))


# ------------------------------------------------------------------ the act
def frames():
    return json.load(open(os.path.join(HERE, 'contact_act.json'), encoding='utf-8'))['frames']


def posed(fr):
    return FK.pose({b: tuple(v) for b, v in fr['rot'].items()}, {b: tuple(v) for b, v in fr['loc'].items()})


def pinch_world(P, frame_rest):
    o, n, s, e = frame_rest
    M = P['hand.R'] @ np.linalg.inv(FK.REST['hand.R'])
    R, T = M[:3, :3], M[:3, 3]
    return R @ o + T, R @ n, R @ s, R @ e


def floor_sheet(shift=True):
    """The sheet on the floor (its curl lifts the ends a little), world;
    laid where the hand's pinch comes down (pinch_arm.py writes the shift)."""
    zf = A.W(np.zeros(2), 0.0)[2]
    c = A.W(SA.PAPER_C, 0.0)
    sp = os.path.join(HERE, 'paper_floor_shift.npy')
    if shift and os.path.exists(sp):
        c = c + np.load(sp)
    x0, y0 = A.R / np.linalg.norm(A.R), A.F / np.linalg.norm(A.F)
    U, V = np.meshgrid(us, vs)
    z = 0.055 * (2 * U / L) ** 2 + 0.016 * (2 * V / S) ** 2
    X = c[None, None, :] + U[..., None] * x0 + V[..., None] * y0
    X[..., 2] = zf + THICK / 2 + z
    return X.reshape(-1, 3), zf


def goal_pull(t):
    for a, b, k in GOAL:
        if a - 3 <= t <= b + 3:
            u = min(1.0, (t - (a - 3)) / 3, ((b + 3) - t) / 3)
            return k * u * u * (3 - 2 * u)
    return 0.0


def simulate(verbose=True):
    F = frames()
    fr_rest = PP.frame(THETA)
    x, zf = floor_sheet()
    x0 = x.copy()
    v = np.zeros_like(x)
    # which short edge the hand takes: the one nearer the pinch at the grab
    P50 = posed(F[GRAB])
    o50, n50, s50, e50 = pinch_world(P50, fr_rest)
    i_edge = NX - 1 if np.linalg.norm(x[IDX(NX - 1, NY // 2)] - o50) < np.linalg.norm(x[IDX(0, NY // 2)] - o50) else 0
    i_tan = i_edge - 1 if i_edge else 1
    into = x[IDX(i_tan, NY // 2)] - x[IDX(i_edge, NY // 2)]           # from the edge into the sheet
    jc = NY // 2
    pin_j = [jc - 1, jc, jc + 1]
    # the sheet's v (across the edge) along +e or -e, whichever it lies along at the grab
    edge_dir = x[IDX(i_edge, NY - 1)] - x[IDX(i_edge, 0)]
    esign = 1.0 if edge_dir @ e50 >= 0 else -1.0
    if verbose:
        print(f'grab: edge i={i_edge}, pinch {np.round(o50, 3)}, edge middle {np.round(x[IDX(i_edge, jc)], 3)}, '
              f'gap {np.linalg.norm(o50 - x[IDX(i_edge, jc)]):.3f}; floor z {zf:.3f}; '
              f'sheet leaves the pinch along s.into {s50 @ into / np.linalg.norm(into):+.2f}')
    out = []
    du = abs(us[1] - us[0])
    worst = 0.0
    info = {}
    for t in range(HANDOFF):
        if t < GRAB:
            out.append(x0.copy())
            continue
        Pa, Pb = posed(F[t - 1]), posed(F[t])
        A0, A1 = pinch_world(Pa, fr_rest), pinch_world(Pb, fr_rest)
        body = Body(Pb)
        held = t <= RELEASE
        hold = 0.0
        h = 1.0 / FPS / SUB
        for k in range(SUB):
            a = (k + 1) / SUB
            o = (1 - a) * A0[0] + a * A1[0]
            s_ = (1 - a) * A0[2] + a * A1[2]; s_ /= np.linalg.norm(s_)
            e_ = esign * ((1 - a) * A0[3] + a * A1[3]); e_ /= np.linalg.norm(e_)
            w = np.ones(N)
            tgt = {}
            if held:
                tt = t - 1 + a
                ease = min(1.0, (tt - GRAB) / (LIFT - GRAB)) if tt > GRAB else 0.0
                ease = ease * ease * (3 - 2 * ease)
                # the grab takes the edge at one point (a lying sheet can't be
                # pinched square by a hand that comes down edge-on); the
                # fingers' own angle on it comes in once it hangs from them
                hold = min(1.0, max(0.0, (tt - LIFT) / (SET - LIFT)))
                hold = hold * hold * (3 - 2 * hold)
                p = IDX(i_edge, jc)
                goal = o.copy()
                goal[2] = max(goal[2], zf + THICK / 2)
                tgt[p] = (1 - ease) * x0[p] + ease * goal
                w[p] = 0.0
                if hold > 0:
                    for j in (jc - 1, jc + 1):
                        q = IDX(i_edge, j)
                        tgt[q] = o + (vs[j] - vs[jc]) * e_
                        w[q] = 0.0 if hold >= 1 else w[q]
            # forces
            nrm = normals(x)
            vn = np.einsum('ij,ij->i', v, nrm)
            vt = v - vn[:, None] * nrm
            acc = np.zeros_like(x); acc[:, 2] -= G
            acc -= DRAG_N * (vn * np.abs(vn))[:, None] * nrm
            acc -= DRAG_T * vt * np.linalg.norm(vt, axis=1, keepdims=True)
            acc = np.clip(acc, -400, 400)
            v = (v + h * acc * w[:, None]) * (1 - DAMP * h)
            xp = x + h * v * w[:, None]
            for p, g in tgt.items():
                xp[p] = g
            for it in range(ITERS):
                xp = project(xp, w)
                gk = goal_pull(tt) if held else 0.0
                if gk > 0 and it == ITERS - 1:
                    down = np.array([0.0, 0.0, -1.0])
                    ds = down - (down @ e_) * e_
                    ds /= np.linalg.norm(ds)
                    nn = np.cross(e_, ds)
                    ii = np.abs(np.arange(NX) - i_edge)[None, :] * du + np.zeros((NY, 1))
                    jj = (vs[:, None] - vs[jc]) + np.zeros((1, NX))
                    cz = np.array([[_curl(i, j)[2] for i in range(NX)] for j in range(NY)])
                    gx = (o + jj[..., None] * e_ + ii[..., None] * ds + cz[..., None] * nn).reshape(-1, 3)
                    m = w > 0
                    xp[m] += gk * (gx[m] - xp[m])
                if held and hold > 0:
                    for j in pin_j:                     # the edge, then the angle out of the fingers
                        q = IDX(i_edge, j)
                        if j != jc and hold < 1:
                            xp[q] += hold * (tgt[q] - xp[q])
                        step = -1 if i_edge else 1
                        for r, kt in enumerate(K_TAN, start=1):
                            q = IDX(i_edge + step * r, j)
                            goal = o + (vs[j] - vs[jc]) * e_ + r * du * s_
                            xp[q] += kt * hold * (goal - xp[q])
                below = xp[:, 2] < zf + THICK / 2
                xp[below, 2] = zf + THICK / 2
            # floor friction: what touches it barely slides
            on = xp[:, 2] <= zf + THICK / 2 + 1e-4
            xp[on, :2] = x[on, :2] + 0.25 * (xp[on, :2] - x[on, :2])
            free = w > 0
            if held:
                # the part in the fingers is the hand's business, not the body's
                dp = np.linalg.norm(xp - o, axis=1)
                free = free & (dp > 0.12)
            if k % 2 == 1:
                xp, pen = body.push(xp, free)
                worst = max(worst, pen)
            v = (xp - x) / h
            for p, g in tgt.items():
                v[p] = (g - x[p]) / h
            x = xp
        out.append(x.copy())
        if verbose and (t in (GRAB, LIFT, 58, 63, 66, 68, 69, 70, 72, 75, 77, 81, RELEASE) or t == HANDOFF - 1):
            g = x.reshape(NY, NX, 3)
            st = np.linalg.norm(np.diff(g, axis=1), axis=2).mean() / abs(us[1] - us[0])
            far = g[jc, 0 if i_edge else NX - 1]
            near = g[jc, i_edge]
            drop = math.degrees(math.asin(np.clip((near[2] - far[2]) / L, -1, 1)))
            cam = A.CAM - x.mean(0); cam /= np.linalg.norm(cam)
            face = float(np.abs(normals(x) @ cam).mean())
            reach = np.linalg.norm(far - near) / L
            spd = np.linalg.norm(v, axis=1).max()
            fe = g[:, 0 if i_edge else NX - 1]                 # the far short edge
            opened = np.linalg.norm(fe[-1] - fe[0]) / S
            print(f't{t:3d} {"held" if held else "free"}  stretch {st:.3f}  far end {drop:+5.0f} deg below the pinch  '
                  f'faces cam {face:.2f}  open {opened:.2f}  reach {reach:.2f}  speed {spd:5.1f}  body pen {worst:.3f}')
            info[t] = dict(face=face, drop=drop)
            worst = 0.0
    return np.array(out), info


def layers(mid):
    """Top and bottom faces from the mid-surface (clip_paper's vertex order)."""
    out = []
    for x in mid:
        n = normals(x)
        out.append(np.concatenate([x + n * THICK / 2, x - n * THICK / 2]))
    return np.array(out, np.float32)


def droop_test():
    """A sheet held level by the middle of a short edge: how far its far end drops."""
    global GRAB
    x, _ = floor_sheet()
    x = x - x.mean(0) + np.array([0, 0, 50.0])
    v = np.zeros_like(x)
    w = np.ones(N)
    pins = [IDX(NX - 1, j) for j in (NY // 2 - 1, NY // 2, NY // 2 + 1)]
    flat = x.copy(); flat[:, 2] = 50.0
    x = flat.copy()
    w[pins] = 0
    h = 1.0 / FPS / SUB
    for t in range(48):
        for k in range(SUB):
            v = (v + h * np.array([0, 0, -G]) * w[:, None]) * (1 - DAMP * 4 * h)
            xp = x + h * v * w[:, None]
            for it in range(ITERS):
                xp = project(xp, w)
                for j in (NY // 2 - 1, NY // 2, NY // 2 + 1):
                    q = IDX(NX - 2, j)
                    goal = flat[IDX(NX - 1, j)] + np.array([-abs(us[1] - us[0]), 0, 0])
                    xp[q] += K_TAN[0] * (goal - xp[q])
            v = (xp - x) / h
            x = xp
    g = x.reshape(NY, NX, 3)
    far = g[NY // 2, 0]
    print(f'K_BEND {K_BEND}: far end {50 - far[2]:.3f} below the pinch ({math.degrees(math.asin(min(1, (50 - far[2]) / L))):.0f} deg), '
          f'corners {50 - g[0, 0, 2]:.3f}, {50 - g[-1, 0, 2]:.3f}')


def patch_gaze(mid):
    """Where his eyes were on the card sheet (the export's gaze 'paper'),
    they go to this sheet instead (contact_act.json, in place)."""
    p = os.path.join(HERE, 'contact_act.json')
    J = json.load(open(p, encoding='utf-8'))
    fp = os.path.join(HERE, 'paper_gaze_frames.json')
    found = [t for t, fr in enumerate(J['frames'][:len(mid)])
             if fr.get('gaze_at') is not None and (fr.get('paper') or {}).get('c') is not None
             and np.linalg.norm(np.array(fr['gaze_at']) - np.array(fr['paper']['c'])) < 1e-3]
    if found:                                  # a fresh export: remember which frames they were
        json.dump(found, open(fp, 'w'))
    ts = json.load(open(fp)) if os.path.exists(fp) else []
    for t in ts:
        J['frames'][t]['gaze_at'] = [round(float(a), 4) for a in mid[t].mean(0)]
    json.dump(J, open(p, 'w'), indent=0)
    print(f'gaze: {len(ts)} frames now on the paper')


if __name__ == '__main__':
    if '--droop' in sys.argv:
        for kb in (0.05, 0.12, 0.22, 0.4):
            K_BEND = kb
            GROUPS = _constraints()
            droop_test()
        sys.exit()
    mid, info = simulate()
    np.savez_compressed(OUT, verts=layers(mid), nx=NX, ny=NY, thick=THICK)
    patch_gaze(mid)
    print('wrote', OUT, layers(mid).shape)
