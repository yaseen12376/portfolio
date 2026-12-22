"""'lens': a thin ring held from above by the fingertips, as you hold a plate
that hangs from your hand: the fingers down its near face, the thumb on the far
one, the edge an inch clear of the palm. about_grips' holds press a palm onto
an edge, which a hanging arm can only do with its wrist bent flat.

Importing this adds the shape to body.py's table and its frame to the solver.
(Move both there before Blender has to mesh it: body.py must not change while
a render that may restart is reading it.)"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import about_grips as G  # noqa: E402
import about_act_rig as B  # noqa: E402

TILT, EDGE, HALF = 55.0, (-0.11, 0.0, -0.28), 0.05
SPLAY = (2.0, 0.5, -1.5, -4.0)


def make():
    s = G.Slab(0.0, -90.0 + TILT, EDGE, HALF)
    flex = tuple(tuple(round(float(a), 1) for a in G.close(s, i, SPLAY[i], most=(75, 60, 30))) for i in range(4))
    th = G.thumb(s, (0.055, 0.045), 1.0)
    r4 = lambda v: tuple(round(float(c), 4) for c in v)
    return dict(flex=flex, splay=SPLAY, thumb=(th[0], tuple(th[1]))), dict(c=r4(s.c), u=r4(s.u), n=r4(s.n), v=r4(s.v)), s


TABLE, FRAME, SLAB = make()
G.BD.HANDS_MORE['lens'] = TABLE
B.FRAMES['lens'] = FRAME

if __name__ == '__main__':
    print(TABLE); print(FRAME)
    if len(sys.argv) > 1:
        old = G.solve
        G.solve = lambda nm: (TABLE, FRAME, SLAB) if nm == 'lens' else old(nm)
        G.SPECS['lens'] = {}
        G.preview(sys.argv[1], ['lens'])
