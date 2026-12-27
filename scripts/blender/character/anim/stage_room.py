"""What Contact, Experience and the Work store have of the hall for themselves: the light that falls on him, and what stands right before the lens.

  blender -b --factory-startup --python stage_room.py -- <out dir> --for contact|exp|work [--samples 128] [--only beam,none,watch,pane,dark,lit] [--res 2592x1080] [--tune key=value,...]

  dark, lit   the hall as the page has it (about_room.py), without and with a beam on where he is: only to look at
  beam, none  the beam alone, in the air and on the floor, everything else black; and the same without it (the floor has a haze of its own): pack_rooms.py makes
              the page's picture of light from the two, which is added to the hall that moves behind it
  watch       a camera on a stand, watching him, close to our lens and out of focus: the nearest layer
  pane        the lit edge of a sheet of glass, as near

A place on the page is said in em: to the right of the stage's middle, and up from the lower edge of the hall's picture (PAGE: how the page lays that picture)."""
import math
import os
import sys
import time

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import about_room as AR
import hero_set as H
from acts import about_set as G
from render_act import A, L, arg

WIDE = AR.STAGE * 2.4               # em of the hall's picture: how wide it is where the words stand
SKY = AR.LINE - G.EYE / G.EM        # and how far down in it the horizon is
PAGE = dict(contact=dict(wide=25.44, off=-0.68, him=(1.70, 0.74), lamp=(1.70, 0.74), watch=(-6.15, 1.42), look=(1.6, 4.6), pane=(6.62, 5.0)),
            exp=dict(wide=27.0, off=0.60, him=(5.55, 4.85), lamp=(5.55, None), watch=(6.85, 1.55), look=(3.4, 4.9), deep=1.75, pane=(-6.75, 5.0)),
            work=dict(wide=24.5, off=2.6, him=(3.2, 1.5), lamp=(3.1, 1.55), watch=(-5.35, 6.42), look=(2.6, 2.4), deep=2.6, hang=True, pane=(6.62, 5.0)))      # (the store: the camera hangs over it from above)
COOL = (0.62, 0.50, 1.0)      # the beam's colour: the hall's own light, not the warm one of the Hero's plinth
TUNE = dict(him=0.95, near=1.18, stop=7.0, size=1.0, pnear=1.05, pstop=1.5)


def spot(p, x, up, deep):
    """Where a place on the page is in the hall, deep metres before the lens."""
    k = p['wide'] / WIDE; ex, ey = (x - p['off']) / k, AR.STAGE - up / k; m = G.EM * deep / G.AWAY
    return Vector((ex * m, deep - G.AWAY, G.EYE - (ey - SKY) * m))


def floor(p, x, up):
    """The same, of the floor."""
    k = p['wide'] / WIDE; ey = AR.STAGE - up / k; return spot(p, x, up, G.AWAY * (AR.LINE - SKY) / (ey - SKY)) * Vector((1, 1, 0))


def move(room, name, to):
    """A beam of the hall, to where it falls on the floor."""
    ld = room.beams[name][0]; ld.color = COOL; shaft = next(m for m in bpy.data.materials if m.name.startswith('shaft.' + name))
    for n in shaft.node_tree.nodes:
        if n.type == 'EMISSION':
            n.inputs['Color'].default_value = (*COOL, 1)
    lamp = next(o for o in bpy.data.objects if o.data == ld); go = to - Vector((lamp.location.x - (0.05 if name == 'him' else 0), lamp.location.y - (0.62 if name == 'him' else 0.30), 0)); at = lamp.location.copy()
    for o in bpy.data.objects:
        if o == lamp or (AR.kind(o) == 'shaft' and (o.location - at).length < 1e-3):
            o.location += go


def lamp(name, at, to, size, power, color):
    ld = bpy.data.lights.new(name, 'AREA'); ld.size, ld.energy, ld.color = size, power, color; o = L.link(bpy.data.objects.new(name, ld)); o.location = at; o.rotation_euler = (to - at).to_track_quat('-Z', 'Y').to_euler(); o.visible_camera = False; return o


def watcher(room, at, to, size, hang=False):
    """The Hero's camera, on a stand. Says what it is made of."""
    d = (to - at).normalized(); q = d.to_track_quat('Z', 'Y').to_euler(); body = room.front[-4:-1]; side = d.cross(Vector((0, 0, 1))).normalized()
    for o in body:
        led = o.data.materials[0].name.startswith('led'); o.location = at + (side * -0.0160 * size if led else Vector((0, 0, 0))); o.rotation_euler = q; o.scale = (size,) * 3
    foot = at - d * 0.02 * size; z = -1 if hang else 1; v, f = H.tube([foot - Vector((0, 0, z * 0.030 * size)), foot - Vector((0, 0, z * 0.12 * size)), foot - Vector((0, 0, z * 1.2))], 0.0105 * size, 20); pole = L.mesh('stand', v, np.array([x for x in f if len(x) == 4]), body[0].data.materials[0])
    # a hood over its lens, and its cable, from the back down to the stand: from behind too one sees what it is
    shell = body[0].data.materials[0]; a = np.radians(np.linspace(-100, 100, 41)); up = side.cross(d).normalized(); at3 = lambda r, z, w: np.array(at) + size * (r * (np.cos(w)[:, None] * np.array(up) + np.sin(w)[:, None] * np.array(side)) + z * np.array(d)); rows = [at3(r_, z, a) for r_, z in ((0.0385, -0.050), (0.0410, -0.050), (0.0410, 0.108), (0.0385, 0.108), (0.0385, -0.050))]; n = len(a); hood = L.mesh('hood', np.concatenate(rows), np.array([[k * n + i, k * n + i + 1, (k + 1) * n + i + 1, (k + 1) * n + i] for k in range(4) for i in range(n - 1)]), shell)
    c = [at - d * 0.086 * size + side * 0.012 * size - v0 * size for v0 in (Vector((0, 0, 0.010)),)][0]; way = [c + d * 0.01 * size, c - d * 0.030 * size, c - d * 0.040 * size - Vector((0, 0, z * 0.030 * size)), c - d * 0.012 * size - Vector((0, 0, z * 0.075 * size)), foot - Vector((0, 0, z * 0.115 * size)) - d * 0.011 * size, foot - Vector((0, 0, z * 0.30 * size)) - d * 0.012 * size]
    k = np.array([list(w) for w in way]); t = np.linspace(0, len(k) - 1, 60); e = np.vstack([2 * k[0] - k[1], k, 2 * k[-1] - k[-2]]); i = np.minimum(t.astype(int), len(k) - 2); u = (t - i)[:, None]; p0, p1, p2, p3 = e[i], e[i + 1], e[i + 2], e[i + 3]; line = 0.5 * (2 * p1 + (p2 - p0) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u ** 2 + (3 * p1 - p0 - 3 * p2 + p3) * u ** 3); v, f = H.tube([Vector(x) for x in line], 0.0036 * size, 12); cable = L.mesh('cable', v, np.array([x for x in f if len(x) == 4]), shell)
    return [*body, pole, hood, cable]


def main():
    out = os.path.abspath(A[0]); os.makedirs(out, exist_ok=True); sc = bpy.context.scene; [bpy.data.objects.remove(o) for o in list(bpy.data.objects)]; W, Hh = (int(x) for x in arg('--res', '2592x1080').split('x')); L.cycles(dict(samples=int(arg('--samples', 128)), res=f'{W}x{Hh}')); r = sc.render; r.image_settings.file_format = 'PNG'
    p = PAGE[arg('--for', 'contact')]; t = dict(TUNE); t.update({k: float(v) for k, v in (x.split('=') for x in arg('--tune', '').split(',') if x)})
    room = H.Room(0.0); far = lambda o: math.hypot(o.location.x, o.location.y) > 4.4
    cd = bpy.data.cameras.new('eye'); cam = L.link(bpy.data.objects.new('eye', cd)); sc.camera = cam; cam.location = (0, -G.AWAY, G.EYE); cam.rotation_euler = (math.pi / 2, 0, 0); cd.sensor_fit = 'VERTICAL'; cd.sensor_height = 24; cd.lens = 24 / (AR.STAGE * G.EM / G.AWAY); cd.shift_y = -(0.5 - SKY / AR.STAGE); cd.dof.use_dof = True; cd.dof.focus_distance = G.AWAY
    keep = AR.arrange(room); x, up = p['lamp']; at = floor(p, x, up) if up is not None else Vector((spot(p, x, 0, G.AWAY).x, 0, 0)); move(room, 'him', at); print('BEAM', [round(q, 2) for q in at], flush=True)
    eye, look = spot(p, *p['watch'], t['near']), spot(p, *p['look'], p.get('deep', G.AWAY - 0.9)); cam3 = watcher(room, eye, look, t['size'], p.get('hang', False)); glass = [o for o in room.front if AR.kind(o) in ('pane', 'edge')]; v = Vector((0, 0, 1))
    for o in glass:
        q = spot(p, *p['pane'], t['pnear']); o.location = Vector((q.x + (0.37 if q.x > 0 else -0.37), q.y, G.EYE - 0.9)); o.rotation_euler = (0, 0, math.radians(-14 if q.x > 0 else 14))
    others = [o for o in bpy.data.objects if o.type == 'LIGHT' and o.data != room.beams['him'][0]]; air = sc.world.node_tree.nodes['Background'].inputs['Strength'].default_value
    near = [lamp('back', eye + Vector((0.25 if eye.x < 0 else -0.25, 0.9, 0.75)), eye, 0.5, 9.0, (0.55, 0.36, 1.0)), lamp('side', eye + Vector((0.8 if eye.x < 0 else -0.8, 0.35, 0.1)), eye, 0.35, 2.2, (1.0, 0.86, 0.78)), lamp('sky', eye + Vector((0, -0.35, 0.9)), eye, 0.7, 3.2, (0.50, 0.45, 1.0))]
    for q in arg('--only', 'beam,none,watch,pane').split(','):
        t0 = time.time(); hall = q in ('dark', 'lit', 'beam', 'none'); alone = q in ('beam', 'none'); room.light(him=t['him'] if q in ('lit', 'beam') else 0.0, near=1.0); r.film_transparent = not hall; r.image_settings.color_mode = 'RGB' if hall else 'RGBA'; cd.dof.aperture_fstop = 0.55 if hall else t['pstop' if q == 'pane' else 'stop']
        for o in room.set:
            if AR.kind(o) in keep:
                o.hide_render = (not hall and AR.kind(o) == 'shaft') or (alone and AR.kind(o) not in ('shaft', 'pave')); o.visible_camera = hall and not (AR.kind(o) in ('fin', 'line') and not far(o))
        for o in room.front + cam3:
            o.hide_render = o not in (cam3 if q == 'watch' else glass if q == 'pane' else [])
        for o in near:
            o.hide_render = q != 'watch'
        for o in others:
            o.hide_render = alone
        sc.world.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.0 if alone else air
        r.filepath = os.path.join(out, q + '.png'); bpy.ops.render.render(write_still=True); print(f'ROOM {q} {time.time() - t0:.1f}s', flush=True)


if __name__ == '__main__':
    main()
