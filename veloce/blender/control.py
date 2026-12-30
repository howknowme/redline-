"""Control renders of one car: python control.py <module> <out-dir> [views] [width] [samples]
Views: 01_front … 11_disassembly, plus the transparent site stills card, side, hero (written as <id>.<kind>.webp when --id is given)."""
import sys, os, argparse, importlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector
from lib import bl, photo
ap = argparse.ArgumentParser(); ap.add_argument('car'); ap.add_argument('out'); ap.add_argument('views', nargs='?', default='01_front,02_rear,03_side,04_top,05_front34,06_rear34,07_headlight,08_wheel,09_interior,10_engine,11_disassembly')
ap.add_argument('width', nargs='?', type=int, default=1280); ap.add_argument('spp', nargs='?', type=int, default=40); ap.add_argument('--id'); ap.add_argument('--blend'); ap.add_argument('--look', default='dark'); ap.add_argument('--step', type=float, default=.012); a = ap.parse_args()
OUT = os.path.abspath(a.out); os.makedirs(OUT, exist_ok=True)
HOOD = (-.55, 0, .95); MV = dict(Hood=HOOD, Door_Left=(-.12, -1.15, .02), Door_Right=(-.12, 1.15, .02), RearWing=(.62, 0, 1.35), Trunk=(.52, 0, 1.05), Headlights=(-1.25, 0, .42), Taillights=(1.45, 0, .46), FrontBumper=(-1, 0, 0), RearBumper=(1.55, 0, 0), Fenders=(-.42, 0, .78), Body=(0, 0, 1.45),
          Engine=(-.16, 0, .42), Exhaust=(.55, 0, -.06), Cooling=(-1.55, 0, .1), Ancillaries=(-.1, 0, 1.02), Dashboard=(-.3, 0, .74), Seats=(.1, 0, .80), Steering_Wheel=(.04, 0, .66), Interior=(0, 0, .45))
SITE = {'side': ((1.23, -11.5, .75), (1.23, 0, .60), 72, (900, 340)), 'card': ((-5.9, -5.2, 1.25), (1.12, 0, .56), 58, (1200, 620)), 'hero': ((-5.6, -4.3, 1.15), (1.05, 0, .58), 56, (1600, 834))}


def build(look, catcher=False):
    bl.reset(); C = importlib.import_module('cars.' + a.car); P = C.car(a.step, True); photo.build(look, catcher=catcher); photo.lamps_off(); return C, P


def cabin(C):
    """Seen from between the headrests, lit through the glass by a large overhead panel."""
    x, y, z = C.EYE; s = 1 if y > 0 else -1; photo.softbox('Cabin', (x + .1, 0, z + .10), (x - .8, 0, .5), .9, .22, 1.6, edge=.4); return (x + .12, -s * abs(y) * -.10, z + .03), (x - .95, s * .10, z - .36), 19


V = a.views.split(','); plain = [v for v in V if v not in SITE and v not in ('09_interior', '10_engine', '11_disassembly')]; H = lambda w: w * 9 // 16
C = None
if plain:
    C, P = build(a.look)
    if a.blend: bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(a.blend), compress=True)
    for v in plain: photo.shoot(v, f'{OUT}/{v}.png', a.width, H(a.width), a.spp)
if '09_interior' in V: C, P = build('dark') if not C else (C, P); photo.shoot(cabin(C), f'{OUT}/09_interior.png', a.width, H(a.width), a.spp + 16, exposure=1.5)
if '10_engine' in V:
    C, P = build('grey'); mid = P['Engine'].location.x > 1.0; [setattr(P[n], 'hide_render', True) for n in (('Trunk',) if mid else ('Hood',)) if n in P]; e = P['Engine'].location
    photo.shoot(((e.x + 1.75, -1.5, 2.15), (e.x + .05, 0, .60), 45) if mid else '10_engine', f'{OUT}/10_engine.png', a.width, H(a.width), a.spp)
if '11_disassembly' in V:
    C, P = build('grey'); mid = P['Engine'].location.x > 1.0; M = dict(MV, **(dict(Engine=(.30, 0, .46), Transmission=(.10, 0, .06), Exhaust=(1.02, 0, 0)) if mid else {}))
    for n, o in P.items():
        k = n.split('_')[0]
        if n in M: o.location += Vector(M[n])
        if k in ('Tyre', 'Rim', 'Disc', 'Caliper'): o.location += Vector((0, (1 if n.endswith('R') else -1) * dict(Tyre=1.12, Rim=.86, Disc=.46, Caliper=.28)[k], 0))
    photo.shoot(((-7.2, -7.4, 3.6), (1.1, 0, 1.0), 52), f'{OUT}/11_disassembly.png', a.width, H(a.width), a.spp)
S = [v for v in V if v in SITE]
if S:
    from PIL import Image
    from soften import soften
    C, P = build('grey', True)
    xs = [(o.matrix_world @ Vector(c)).x for o in P.values() for c in o.bound_box]; dx = (min(xs) + max(xs)) / 2 - 1.23
    for k in S:
        p, t, lens, (w, h) = SITE[k]; f = f'{OUT}/{a.car}.{k}.png'; photo.shoot(((p[0] + dx, *p[1:]), (t[0] + dx, *t[1:]), lens * min(1, 4.62 / (max(xs) - min(xs)))), f, w, h, a.spp, transparent=True); im = soften(Image.open(f)); im.save(f'{OUT}/{a.id or a.car}.{k}.webp', quality=88, method=6)
print('done')
