"""Where a clip_check problem is: for a frame and a check, the deepest mesh
points, the bone they ride (their biggest weight) and their rest position."""
import sys, json, numpy as np
import clip_check as C
from rigfk import pose
frames = json.load(open('contact_act.json'))['frames']
parts = C.load()


def main_bone(part, idx):
    names = list(part['w'])
    W = np.stack([part['w'][b][idx] for b in names], 1)
    return [names[i] for i in W.argmax(1)]


def run(n):
    fr = frames[n]
    P = pose({b: tuple(v) for b, v in fr['rot'].items()}, {b: tuple(v) for b, v in fr['loc'].items()})
    X = {nm: C.skin(p, P) for nm, p in parts.items()}
    sv, hv, tv, shv = (parts[k]['v'] for k in ('sleeves', 'hands', 'trousers', 'shoes'))
    out = []
    def rep(name, d, part, idx_map=None, against=''):
        m = d > C.TOL
        if not m.any():
            return
        i = np.argsort(-d)[:300]
        i = i[d[i] > C.TOL]
        bones = main_bone(parts[part], i if idx_map is None else idx_map[i])
        from collections import Counter
        cnt = Counter(bones)
        out.append(f'  {name:12s} max {d.max():.3f} n {m.sum():5d}  {part} on {dict(cnt.most_common(3))} {against}')
    for s in 'LR':
        o = 'R' if s == 'L' else 'L'
        q = C.to_rest(X['sleeves'], P, [f'thigh.{s}', f'shin.{s}'])
        rep('sleeve>leg' + s, C.depth(C.leg_sdf(q, s), C.leg_sdf(sv, s)), 'sleeves')
        q = C.to_rest(X['hands'], P, [f'thigh.{s}', f'shin.{s}'])
        rep('hand>leg' + s, C.depth(C.leg_sdf(q, s), C.leg_sdf(hv, s)), 'hands')
        mo = np.nonzero(C.side_mask(shv, o))[0]
        q = C.to_rest(X['shoes'][mo], P, [f'foot.{s}', f'toe.{s}'])
        rep('shoe>shoe' + s, C.depth(C.shoe_sdf(q, s), C.shoe_sdf(shv[mo], s)), 'shoes', mo)
        ms = np.nonzero(C.side_mask(tv, s))[0]
        q = C.to_rest(X['trousers'][ms], P, [f'foot.{s}', f'toe.{s}'])
        rep('leg>shoe' + s, C.depth(C.shoe_sdf(q, s), C.shoe_sdf(tv[ms], s)), 'trousers', ms)
        ms = np.nonzero(C.side_mask(shv, s))[0]
        q = C.to_rest(X['shoes'][ms], P, [f'shin.{s}'])
        rep('shoe>leg' + s, C.depth(C.leg_sdf(q, s), C.leg_sdf(shv[ms], s)), 'shoes', ms)
    q = C.to_rest(X['sleeves'], P, ['hips', 'spine', 'chest'])
    rep('sleeve>torso', C.depth(C.torso_sdf(q), C.torso_sdf(sv)), 'sleeves')
    q = C.to_rest(X['hands'], P, ['hips', 'spine', 'chest'])
    rep('hand>torso', C.depth(C.torso_sdf(q), C.torso_sdf(hv)), 'hands')
    q = C.to_rest(X['hands'], P, ['head'])
    rep('hand>head', C.depth(C.head_sdf(q), C.head_sdf(hv)), 'hands')
    q = C.to_rest(X['trousers'], P, ['hips', 'spine', 'chest'])
    rep('thigh>torso', C.depth(C.torso_sdf(q), C.torso_sdf(tv)), 'trousers')
    fl = np.maximum(0.0, C.A.ZS - 0.004 - X['shoes'][:, 2])
    rep('floor', fl, 'shoes')
    print(f'f{n}:'); print('\n'.join(out))


for a in sys.argv[1:]:
    run(int(a))
