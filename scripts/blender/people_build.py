"""
Build the shared cast: public/3d/_shared/people.glb (+ people.json).

  blender --background --factory-startup --python scripts/blender/people_build.py -- [--preview]

One armature; the outfits bound to it (the site worker's with a hi-vis vest
over it); the hair styles and the things people wear and carry as rigid pieces
the page parents to a bone; every clip as its own glTF animation. The meshes
come from folk/build.py, which runs first. --preview also renders build/3d/_shared/people-board.png (a lineup
in different clips and outfits) and people-faces.png (close-ups), to judge
proportions, faces and poses by eye.
"""

from __future__ import annotations

import math
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))

import bpy  # noqa: E402
from mathutils import Matrix  # noqa: E402

import common as C  # noqa: E402
from kit import geo, people as P  # noqa: E402

def build(col):
    rig = P.build_rig(col)
    figure = geo.pbr('figure', '#ffffff', rough=0.46)
    skinned = [P.bind(P.piece(n, col), rig) for n in P.bodies()]
    rigid = []
    for n, bone in [(f'hair_{s}', 'head') for s in P.hair_styles()] + list(P.attachments().items()):
        o = P.piece(n, col, bones=False)
        o['attach'] = bone
        rigid.append(o)
    for o in skinned + rigid:
        o.data.materials.append(figure)
    return rig, skinned, rigid, P.key_clips(rig)


def export(rig, bodies, rigid, clips):
    C.out_dir('_shared', public=True)
    C.select([rig] + bodies + rigid, rig)
    kw = dict(filepath=os.path.join(C.BUILD, '_shared', 'people.glb'), export_format='GLB', use_selection=True,
              export_apply=True, export_yup=True, export_animations=True, export_animation_mode='ACTIONS',
              export_skins=True, export_def_bones=True, export_optimize_animation_size=True, export_force_sampling=True,
              export_materials='EXPORT', export_vertex_color='ACTIVE', export_lights=False, export_cameras=False,
              export_extras=True)
    os.makedirs(os.path.join(C.BUILD, '_shared'), exist_ok=True)
    while True:
        try:
            bpy.ops.export_scene.gltf(**kw)
            break
        except TypeError as e:
            bad = str(e).split('"')[1] if '"' in str(e) else None
            if not bad or bad not in kw:
                raise
            print('gltf: dropping unsupported option', bad)
            kw.pop(bad)
    C.write_json(os.path.join(C.BUILD, '_shared', 'people.json'), {
        'regions': list(P.REGIONS),
        'stuff': list(P.STUFF),
        # How many metres of cloth the whole of the shared picture covers, from edge to edge.
        'metres': round(float(P.folk()['metres']), 4),
        'bodies': [b.name for b in bodies if not b.name.startswith('vest_')],
        # Skinned overlays (body_w + vest_w = a worker in hi-vis).
        'overlays': [b.name for b in bodies if b.name.startswith('vest_')],
        'hair': [f'hair_{s}' for s in P.hair_styles()],
        # Rigid pieces and the bone each rides on.
        'attachments': {o.name: o['attach'] for o in rigid},
        'gripped': P.gripped(),
        'clips': clips,
        'walkStride': P.measure_stride(),
        'height': round(P.HEAD_C[2] + P.HEAD_R, 3),
    })
    print('EXPORTED people', [b.name for b in bodies], len(rigid), 'rigid pieces', list(clips))


LINEUP = [
    # body, hair, outfit, clip, phase, carried and worn
    ('body_a', 'long', {'skin': C.MAT['skin_a'], 'top': '#8a2f3c', 'bottom': '#b79a72', 'shoes': '#ece6da', 'hair': '#3a2418'}, 'idle', 0.2, ()),
    ('body_b', 'curly', {'skin': C.MAT['skin_b'], 'top': '#4f7f74', 'bottom': '#33435e', 'shoes': '#d9dde2', 'hair': '#1d1512'}, 'phone', 0.1, ('phone',)),
    ('body_c', 'ponytail', {'skin': C.MAT['skin_a'], 'trim': '#efe6d6', 'top': '#efe6d6', 'bottom': '#54708f', 'shoes': '#d9654e', 'hair': '#7a4526', 'eyes': '#3f6b4a', 'accent': '#c8553d'}, 'walk', 0.1, ('bag',)),
    ('body_d', 'short', {'skin': C.MAT['skin_c'], 'top': '#2f4468', 'trim': '#f1ede4', 'bottom': '#3b3f48', 'shoes': '#4a2a1c', 'hair': '#17110f', 'accent': '#c9a14a'}, 'talk', 0.3, ('glasses', 'clipboard')),
    ('body_w+vest', 'crop', {'skin': C.MAT['skin_b'], 'top': '#56657a', 'bottom': '#6d6149', 'shoes': '#a5713d', 'vest': '#f26a1b', 'strip': '#dfe3e6', 'accent': '#f5c518', 'sole': '#2a2725', 'belt': '#4a2e1e'}, 'hammer', 0.3, ('hat', 'mask', 'hammer')),
    ('body_w+vest', 'lowtail', {'skin': C.MAT['skin_a'], 'top': '#6b4a3a', 'bottom': '#4b5563', 'shoes': '#8a5a34', 'vest': '#d9e021', 'strip': '#dfe3e6', 'accent': '#ffffff', 'sole': '#2a2725', 'belt': '#4a2e1e'}, 'sweep', 0.2, ('hat', 'broom')),
    ('body_w+vest', 'crop', {'skin': C.MAT['skin_c'], 'top': '#3f4b3a', 'bottom': '#5b5346', 'shoes': '#8a5a34', 'vest': '#f26a1b', 'strip': '#dfe3e6', 'accent': '#f5c518', 'sole': '#2a2725', 'belt': '#4a2e1e'}, 'weld', 0.2, ('hat', 'torch')),
    ('body_d', 'bun', {'skin': C.MAT['skin_b'], 'top': '#6b4a7a', 'trim': '#efe9df', 'bottom': '#33343c', 'shoes': '#2b1c16', 'hair': '#241c16'}, 'carry', 0.3, ('box',)),
    ('body_a', 'bob', {'skin': C.MAT['skin_c'], 'top': '#c9b79c', 'bottom': '#2c3038', 'shoes': '#ece6da', 'hair': '#141111'}, 'browse', 0.4, ('garment',)),
    ('body_b', 'quiff', {'skin': C.MAT['skin_a'], 'top': '#d7a13b', 'bottom': '#39465c', 'shoes': '#c9503e', 'hair': '#4a2f1e', 'accent': '#2f6fe0'}, 'pay', 0.3, ('card',)),
]


def preview():
    """Rebuilds the cast in a fresh file and renders two review boards."""
    sc = C.reset()
    geo._MATS.clear()  # the reset removed every cached material and piece
    P._CACHE.clear()
    C.engine(sc, 'CYCLES')
    C.view_transform(sc)
    sc.cycles.samples = 128
    sc.cycles.use_denoising = True
    C.world(sc, '#15151a', 0.6)
    col = C.collection('board')
    geo.box('floor', (10, 5, 0.02), (0, 0.8, -0.02), material=geo.pbr('fl', '#bdb6aa', rough=0.7), bev=0)
    n = len(LINEUP)
    for i, (body, hair, outfit, clip, ph, carry) in enumerate(LINEUP):
        P.spawn(col, body, outfit, ((i - (n - 1) / 2) * 0.62, 0), 0, clip, ph, f'fig{i}', hair=hair, attach=carry)
    C.area_light('key', (2.5, -3.5, 4.2), (0, 0, 0.8), 1100, size=2.5, color='#fff4e6')
    C.area_light('fill', (-3.0, -3.0, 1.8), (0, 0, 0.8), 260, size=3.0, color='#dfe6ff')
    C.area_light('rim', (-2.5, 2.5, 3.0), (0, 0, 1.0), 450, size=2.0, color='#b9a6ff')
    sc.render.resolution_x, sc.render.resolution_y = 2400, 900
    C.camera(sc, (1.6, -6.2, 2.5), (0.0, 0, 0.66), fov_deg=30)
    sc.render.filepath = os.path.join(C.BUILD, '_shared', 'people-board.png')
    bpy.ops.render.render(write_still=True)
    print('RENDERED board')
    # Faces: close on the first four heads.
    sc.render.resolution_x, sc.render.resolution_y = 2000, 700
    C.camera(sc, (-0.62 * 1.5, -2.2, 1.3), (-0.62 * 1.5, 0, 1.18), fov_deg=34)
    sc.render.filepath = os.path.join(C.BUILD, '_shared', 'people-faces.png')
    bpy.ops.render.render(write_still=True)
    print('RENDERED faces')


if __name__ == '__main__':
    a = C.argv()
    sc = C.reset()
    col = C.collection('people')
    export(*build(col))
    if a.get('preview'):
        preview()
