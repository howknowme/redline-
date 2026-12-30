"""Lamborghini Revuelto on the licensed model by ALIEEEN (CC BY 4.0, source/lamborghini-revuelto/LICENSE.txt)."""
import os, sys, math
import numpy as np
import bpy
from mathutils import Vector
from lib import bl, mech, imported, licensed
from lib.licensed import SRC
WB = 2.779; NOSE, TAIL, WIDTH = -.84, 3.52, 1.0
FRONT = dict(x=0, z=.352, R=.352, rw=.2540, W=.265, track=.862, disc=.205); REAR = dict(x=WB, z=.378, R=.378, rw=.2667, W=.345, track=.840, disc=.195)
OBJ = os.path.join(SRC, 'lamborghini-revuelto', 'car.obj.gz'); PIVOT = dict(Hood=(.33, 0, .80), Door_Left=(.42, -.88, .80), Door_Right=(.42, .88, .80), Trunk=(2.15, 0, 1.05), RearWing=(3.6, 0, .9), Engine=(2.15, 0, .42), Transmission=(2.6, 0, .345), Steering_Wheel=(.95, -.44, .72))
WHEELS = ['y5', 'double5', 'mesh']; EYE = (1.40, .42, .98); PAINT = ((.78, .105, .002), .25, .30, dict(coat=1, coat_r=.012, flake=.05))
MAT = dict(Body='Paint', Carbon='Carbon', Plastic='BlackSatin', Exhaust='Titanium', Vents='Grille', Engine='CastAlu', Metal='Steel', Interior_black='LeatherSoft', Interior_Black='Leather', Interior_color='TrimColour', Steering_wheel='LeatherWheel', mirror='Mirror', Windows='Glass', Cluster='GaugeFace', Start_button_lol='Red', material='RimDark')
LAMP = {'Light': 'LedWhite', 'Inside_Headlight': 'BlackPlastic', 'Headlight_glass.001': 'LampGlass', 'Headlight_glass': 'LampGlass', 'Headlight': 'LampDark', 'Headlight_ligh_second': 'Reflector', 'Headlight_light': 'LedWhite', 'Carbon': 'Carbon'}


def rule(o, m, a, b):
    c = (a + b) / 2; x, y, z = c; side = 'Right' if y > 0 else 'Left'; M = MAT.get(m, 'BlackPlastic'); wide = a[1] < 0 < b[1]
    if m in ('Logo', 'Tire', 'Brake_rotor') or o.startswith(('Wheel_', 'Logo')): return None
    if o.startswith(('Daylight', 'Headlight')): return 'Headlights|' + LAMP[m]
    if o.startswith('Tail_light') or o == 'Rear_part_3.001': return 'Taillights|' + dict(Plastic='BlackGloss', Tail_light='LedRed', Taillight_glass='TailGlass').get(m, 'LedRed')
    if o == 'Brake_light': return 'Trunk|' + ('LedRed' if m == 'Tail_light_brake' else 'TailGlass')
    if m.startswith('Turning_light'): return ('Fenders|' if x < 1 else 'Body|') + dict(Turning_light_glass='LampGlass', Turning_light_inside='LampDark').get(m, 'LedAmber')
    if o.startswith('Front_part') or o.startswith('Front_vents'): return 'FrontBumper|' + ('Gap' if m == 'Sphere' else M)
    if o.startswith(('Rear_part', 'Rear_plastic', 'Rear_vent', 'Vents_rear')): return 'RearBumper|' + M
    if o.startswith('Exhaust'): return 'Exhaust|' + M
    if o in ('Engine', 'Rear_engine_carbon', 'Rear_engine_carbon_vents'): return ('Engine|' if o == 'Engine' else 'Trunk|') + M
    if o == 'Rear_window': return 'Body|GlassDark'
    if o in ('Windshield',): return 'Body|Glass'
    if o.startswith('Right&Left'): return f'Door_{side}|Glass'
    if o in ('Mirrors', 'Interior_doors'): return f'Door_{side}|{M}'
    if o == 'Seat': return 'Seats|' + M
    if o.startswith('Steering_wheel') and o != 'Steering_wheel_holder': return 'Steering_Wheel|' + M
    if o.startswith(('Interior_middle', 'Speedometer', 'Steering_wheel_holder', 'Mid_part_3.001')): return 'Dashboard|' + M
    if o.startswith(('Interior', 'Pedal')): return 'Interior|' + M
    if o == 'Mid_part_2': return 'Interior|Alcantara'
    return 'Body|' + M


DOOR = [(.490, .815), (.462, .745), (.322, .560), (.455, .545), (.722, .212), (1.505, .262), (1.655, .485), (1.486, .688), (1.60, .80), (1.665, .915), (1.55, .945), (.62, .900)]
HOOD = [(-.800, -.1), (-.800, .30), (-.812, .72), (-.62, .88), (-.595, .792), (.035, .800), (.10, .770), (-.01, .52), (-.072, .372), (-.118, .10), (-.122, -.1)]
LID = [(1.885, -.1), (1.880, .31), (1.80, .50), (2.06, .488), (2.96, .388), (3.185, .268), (3.115, .08), (3.115, -.1)]
NOSE_CUT = [(-1.3, .0), (-1.3, .75), (-.80, .75), (-.80, .62), (-.50, .605), (-.335, .492), (-.30, .0)]
TAIL_CUT = [(3.05, .0), (3.175, .492), (3.30, .560), (3.42, .70), (3.45, .79), (4, .79), (4, .0)]
REGIONS = [('Door_Right', 'xz', DOOR, lambda c: c.y > .60 and c.z < .95), ('Door_Left', 'xz', DOOR, lambda c: c.y < -.60 and c.z < .95), ('Hood', 'xy', HOOD, lambda c: c.z > .45 and c.x < .2), ('Trunk', 'xy', LID, lambda c: c.z > .75 and 1.8 < c.x < 3.3),
           ('FrontBumper', 'xz', NOSE_CUT, lambda c: c.x < -.28), ('RearBumper', 'xz', TAIL_CUT, lambda c: c.x > 3.0), ('RearWing', 'xz', [(3.255, .838), (3.255, .96), (3.8, .96), (3.8, .838)], lambda c: c.x > 3.1 and abs(c.y) < .96), ('Fenders', 'xz', [(-1.2, .0), (-1.2, 1.0), (.10, 1.0), (.205, .795), (.462, .748), (.318, .560), (.40, .30), (.40, .0)], lambda c: c.x < .55 and (c.z < .80 or c.x < .14))]


def rim_rule(part):
    def f(o, m, a, b):
        x, y, z = (a + b) / 2; k = ('F' if x < WB / 2 else 'R') + ('R' if y > 0 else 'L')
        if part == 'Rim' and m == 'material': return k + '|RimDark'
        if part == 'Caliper' and m == 'Caliper': return k + '|Caliper'
    return f


def skirt(o, h=.055, flare=.0):
    """Turned-down edge around the open border of the engine cover, so it reads as a casting when the lid is up."""
    import bmesh
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=.0004); z = max(v.co.z for v in bm.verts)
    E = [e for e in bm.edges if e.is_boundary]; new = bmesh.ops.extrude_edge_only(bm, edges=E)['geom']
    for v in new:
        if isinstance(v, bmesh.types.BMVert): v.co.z -= h
    me = bpy.data.meshes.new('Engine_Skirt'); K = {f for f in new if isinstance(f, bmesh.types.BMFace)}
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f not in K], context='FACES'); bm.normal_update(); mid = sum((v.co for v in bm.verts), Vector()) / max(1, len(bm.verts))
    for f in bm.faces:
        if f.normal.dot(f.calc_center_median() - mid) < 0: f.normal_flip()
    bm.to_mesh(me); bm.free(); me.materials.append(o.data.materials[0]); s = bl.link(bpy.data.objects.new('Engine_Skirt', me)); bl.shade(s); return s


def car(step=.012, hi=True, only=None):
    P = {}; put = lambda n, *o: P.setdefault(n, []).extend(o); objs = {}; bl.SPEC['Paint'] = PAINT; C = sys.modules[__name__]
    S = imported.parse(OBJ, licensed.frame(OBJ, (lambda n: n.startswith('Wheel_F') and n.endswith('Tire'), lambda n: n.startswith('Wheel_B') and n.endswith('Tire')), WB, REAR['track'])); T = imported.tree(S); W = {n: S[n] for n in S if n.startswith('Wheel_')}; shell = {'Hood.075': S.pop('Hood.075')}
    ext = licensed.sort(S, rule, 1, scene=T); sh = licensed.sort(shell, rule, 1, scene=T)
    for n, L in sh.items():
        if n != 'Body': ext.setdefault(n, []).extend(L); continue
        for o in L:
            for p, q in licensed.cut(o, REGIONS).items(): ext.setdefault('Body' if p == 'Seal' else p, []).extend(q)
    ext['Engine'] += [skirt(o) for o in list(ext['Engine'])]
    for n, L in ext.items(): put(n, *L)
    licensed.linings(put, ext, hi, (('Hood', 'BlackSatin', .010), ('Trunk', 'BlackSatin', .010), ('Fenders', 'BlackPlastic', .012), ('FrontBumper', 'BlackPlastic', .012), ('RearBumper', 'BlackPlastic', .012), ('Door_Left', 'BlackSatin', .012), ('Door_Right', 'BlackSatin', .012), ('Body', 'BlackSatin', .012)))
    licensed.corners(objs, S, licensed.sort(W, rim_rule('Rim'), 1), (FRONT, REAR), ('265/35 ZR20', '345/30 ZR21'), hi, calipers=licensed.sort(W, rim_rule('Caliper'), 1))
    k = licensed.Rig(C, hi); E = (2.15, 0, .36); k.running_gear(mech.v_engine(12, E, 60, hi, 'BlackSatin', False), mech.gearbox((2.62, 0, .345), .50, .170, .11, 1, hi, 'DCT'), .64, .74, drive='rear')
    k.exhaust([(1.80 + i * .11, .26, .46) for i in range(6)], (2.62, .40, .44), [(2.86, .36, .60)], (3.18, .26, .68), [(.19, .75, 3.56)], .036, (.13, .22, .09)); k.tub(.46, 1.62, .74, .38, (.62, .76), 'Carbon', (.70, .84), tank=(1.62, .30)); licensed.hybrid(k.put, WB, True, (1.05, .19, .11))
    for n, v in k.parts.items(): put(n, *v)
    mid = (WB / 2, 0, .4); return objs | {n: bl.join(n, v, PIVOT.get(n) or mid) for n, v in P.items()}
