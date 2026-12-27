"""The models on offer, in one place: which base each is built on, its size, and what it wears.

A closest to the site's character, on its skeleton    D younger film look, side-swept waves, crew neck, jeans, sneakers
B grown-up film look, wool jacket                      E between film and real, middle part, bomber
C semi-realistic                                       F tall and slim film look, waves swept back, long coat
"""
ALL = 'ABCDEF'
# Faces alone (faces.py): film ones and finer, more real ones. LIKE: the model whose body and clothes each wears in its pictures.
FACES, FINE = 'GHIJKLMN', 'LMN'
LIKE = {c: 'B' for c in FACES}
# The more cartoonish ones (toon.py), O to T: on A's body (the site's joints) or D's.
# P was chosen; U is P on the site's joints, in P's clothes.
TOON = 'OPQRSTU'
LIKE.update(O='A', P='D', Q='A', R='D', S='A', T='A', U='A')
# S: the stylized bust with the film body; R: the realistic body, head included.
FAM = dict(A='S', B='S', C='R', D='S', E='R', F='S')
# Clothes are made at human size and scaled by this.
SIZE = dict(A=0.50, B=0.80, C=1.0, D=0.66, E=0.80, F=0.90)
NAME = dict(A='closest to him today', B='grown-up film look', C='semi-realistic', D='younger film look', E='between film and real', F='tall and slim')

WEAR = {
    'A': dict(neck='turtle', outer=None, cloth='wool', shoe='chelsea', cut='slim'),
    'B': dict(neck='turtle', outer='jacket', cloth='wool', shoe='laced', cut='slim'),
    'C': dict(neck='turtle', outer=None, cloth='wool', shoe='chelsea', cut='straight'),
    'D': dict(neck='crew', outer=None, cloth='denim', shoe='sneaker', cut='slim'),
    'E': dict(neck='crew', outer='bomber', cloth='denim', shoe='sneaker', cut='slim'),
    'F': dict(neck='turtle', outer='coat', cloth='wool', shoe='chelsea', cut='slim'),
}


def real(cid):
    return FAM[cid[0]] == 'R'

for _c, _l in LIKE.items():
    FAM[_c], SIZE[_c], WEAR[_c] = FAM[_l], SIZE[_l], dict(WEAR[_l], outer=None)
WEAR['U'] = dict(WEAR['P'])
NAME.update(G='round and friendly', H='the site\'s face, grown up', I='strong jaw', J='long and lean', K='broad and warm', L='fine and calm', M='sharp', N='between film and real')
NAME.update(O='the charmer', P='the thinker', Q='the gentle giant', R='the cool one', S='the sunny one', T='him today, turned up', U='the thinker, on the current body')


# How far up the neck each open garment is cut.
NECK = {'jacket': 0.026, 'coat': 0.026, 'bomber': 0.044}
