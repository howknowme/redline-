"""Audi R8 (Type 42, first generation) on the licensed model by IPfuentes (CC BY 4.0, source/audi-r8/LICENSE.txt). The source has no cabin: cabin, engine and running gear are ours."""
import os, sys, math
import numpy as np
from lib import bl, mech, cabin, imported, licensed
from lib.licensed import SRC
WB = 2.650; NOSE, TAIL, WIDTH = -.80, 3.28, .93; K = WB / 2.97
FRONT = dict(x=0, z=.326, R=.326, rw=.2413, W=.240, track=.819, disc=.190); REAR = dict(x=WB, z=.331, R=.331, rw=.2413, W=.297, track=.797, disc=.178)
OBJ = os.path.join(SRC, 'audi-r8', 'car.obj.gz'); PIVOT = dict(Hood=(.10, 0, .83), Door_Left=(.45, -.90, .55), Door_Right=(.45, .90, .55), Trunk=(1.90, 0, 1.12), RearWing=(3.20, 0, .82), Engine=(2.02, 0, .40), Transmission=(2.5, 0, .345), Steering_Wheel=(.985, -.365, .80))
WHEELS = ['five', 'double5', 'blade10']; EYE = (1.38, .365, 1.02); PAINT = ((.86, .46, .008), .1, .28, dict(coat=1, coat_r=.012, flake=.06))
MAT = {'material': 'Paint', 'Material.008': 'BlackGloss', 'Material.011': 'BlackGloss', 'Material.012': 'Steel', 'glass': 'Glass', 'rubber': 'Seal', 'mirror': 'Mirror', 'license_plate': 'BlackSatin'}
LAMP = {'Material.005': 'LedWhite', 'Material.009': 'Reflector', 'Material.007': 'Chrome', 'Material.003': 'LedWhite', 'Material.004': 'Reflector', 'Material.008': 'LampDark', 'glass_lights': 'Lens', 'Material.001': 'LampGlass'}
TAILS = {'back_lights.001': 'TailGlass', 'BACK_LIGHTS_BACK': 'Red', 'back_lights': 'TailGlass', 'back_lights.002': 'Reflector', 'backlight': 'LedRed', 'backlight.001': 'LedAmber', 'backlight.002': 'LedRed'}


def xf(c): return np.stack([(1.34 - c[:, 2]) * K, -c[:, 0] * K, (c[:, 1] + .7727) * K], 1)


def rule(o, m, a, b):
    c = (a + b) / 2; x, y, z = c; side = 'Right' if y > 0 else 'Left'; M = MAT.get(m, 'BlackPlastic')
    if o.startswith('audi_') or o.endswith('_wheel') or '_wheel_' in o: return None                                                # maker's rings: no rights
    if o.startswith(('front_left_glass', 'front_right_glass', 'lights_front')): return 'Headlights|' + LAMP.get(m, 'Reflector')
    if o in ('back_roof_lights', 'break_lights.003'): return 'Body|' + ('LedRed' if m != 'back_lights' else 'TailGlass')
    if o == 'back_lights_glass': return 'Taillights|LampGlass'                                                                     # thick lens: the red sits behind it
    if o.startswith(('back_lights', 'bottom_back_lights', 'back_bottom_light')): return ('RearBumper|' if z < .4 else 'Taillights|') + TAILS.get(m, 'TailGlass')
    if o.startswith(('left_door', 'right_door', 'left_rear_view', 'right_rear_view', 'window_rubber', 'rear_left_window', 'rear_right_window')): return f'Door_{side}|' + M
    if o == 'hood': return 'Hood|Paint' if m == 'material' else 'Fenders|BlackPlastic'
    if o.startswith(('net_front', 'light_nets', 'inside_plate_front', 'front_', 'license_plate')) and x < 0: return 'FrontBumper|' + ('BlackPlastic' if o.startswith('inside') else M)
    if o == 'back_glass': return 'Trunk|' + ('Glass' if m == 'glass' else M)
    if o == 'spoiler': return 'RearWing|' + M
    if o == 'back_trunk' or o.startswith('back_ailerons') and a[2] > .85: return 'Trunk|' + M
    if o == 'exhaust_pipes': return 'Exhaust|BlackGloss'
    if o.startswith(('back', 'inside_plate_back', 'license_plate')): return 'RearBumper|' + ('BlackPlastic' if o.startswith('inside') else 'BlackGloss' if o == 'back_nets' else M)
    if o == 'gas_supply_sides': return 'Body|Carbon'                                                                                # the side blade
    if o == 'wheel_support.003': return 'Fenders|' + M
    return 'Body|' + M


REGIONS = [('Fenders', 'xy', [(-1.05, .490), (-.76, .545), (-.50, .600), (-.25, .640), (0, .662), (.215, .672), (.60, .72), (.60, 1.2), (-1.05, 1.2)], lambda c: abs(c.y) > .40)]


def rim_rule(o, m, a, b):
    x, y, z = (a + b) / 2; k = ('F' if x < WB / 2 else 'R') + ('R' if y > 0 else 'L')
    if m in ('tyre_rin', 'tyre_rin_bolts'): return k + '|Rim'


def car(step=.012, hi=True, only=None):
    P = {}; put = lambda n, *o: P.setdefault(n, []).extend(o); objs = {}; bl.SPEC['Paint'] = PAINT; C = sys.modules[__name__]
    S = imported.parse(OBJ, xf); T = imported.tree(S); W = {n: S[n] for n in S if n.endswith('_wheel')}; tail = {n: S.pop(n) for n in list(S) if n.startswith('back_lights')}; shell = {'hood': S.pop('hood')}
    ext = licensed.sort(S, rule, lambda n: 1 if len(S[n].G) < 1000 else 0, scene=T); sh = licensed.sort(shell, rule, 1, scene=T)
    for n, L in licensed.sort(tail, rule, 0, scene=False).items(): ext.setdefault(n, []).extend(L)
    for n, L in sh.items():
        if n != 'Hood': ext.setdefault(n, []).extend(L); continue
        for o in L:
            for p, q in licensed.cut(o, REGIONS).items(): ext.setdefault({'Seal': 'Hood', 'Body': 'Hood'}.get(p, p), []).extend(q)
    for n, L in ext.items(): put(n, *[imported.fair(o, .0015, 40) for o in L])
    licensed.linings(put, ext, hi, (('Hood', 'BlackSatin', .010), ('Trunk', 'BlackSatin', .010), ('FrontBumper', 'BlackPlastic', .012), ('RearBumper', 'BlackPlastic', .012), ('Door_Left', 'BlackSatin', .024), ('Door_Right', 'BlackSatin', .024), ('Body', 'BlackSatin', .012)))
    licensed.scuttle(put, ext, .13, .68, .888)
    licensed.door_cards(put, ext, (.60, 1.56), (.36, .80), hi)
    licensed.corners(objs, S, licensed.sort(W, rim_rule, 0, scene=T), (FRONT, REAR), ('235/35 ZR19', '295/30 ZR19'), hi, disc=None)
    k = licensed.Rig(C, hi); E = (2.02, 0, .40); k.running_gear(mech.v_engine(10, E, 90, hi, 'Red', False), mech.gearbox((2.36, 0, .345), .62, .160, .10, 1, hi, 'R TRONIC'), .70, .76, drive='all', prop=(.12, 1.66, .24))
    k.exhaust([(1.78 + i * .11, .30, .42) for i in range(5)], (2.40, .42, .30), [(2.66, .46, .34)], (3.06, .48, .42), [(.71, .35, 3.20)], .034, (.12, .32, .10)); k.tub(.46, 1.66, .755, .40, (.70, .76), 'Aluminium', (.78, .86), tank=(.30, .34))
    D = -.365; put('Dashboard', *cabin.dashboard(.74, .845, .68, D, hi, 'StitchGrey', (.18, .10))); put('Interior', *cabin.pedals(.64, D, .19), bl.box('Carpet', (1.10, 1.36, .010), (1.06, 0, .186), 'Carpet', .004), bl.box('Tunnel', (1.25, .23, .22), (1.12, 0, .27), 'Leather', .03, seg=3))
    put('Interior', bl.box('Bulkhead', (.012, 1.44, .52), (.50, 0, .44), 'Carpet', .004, (0, -.18, 0)), *[bl.box('Sill_Trim', (1.15, .012, .24), (1.06, y, .30), 'Carpet', .004) for y in (.69, -.69)])
    for y in (D, -D): put('Seats', *cabin.seat(1.22, y, .175, hi=hi))
    put('Steering_Wheel', *cabin.steering_wheel((.985, D, .775), hi=hi)[0])
    a, b, z0, z1 = 1.56, 1.78, .50, .84; put('Interior', bl.cage('Rear_Shelf', [(a, -.60, z0), (a, .60, z0), (a + .12, .58, z1), (a + .12, -.58, z1), (b, .50, z1 + .06), (b, -.50, z1 + .06)], [[0, 1, 2, 3], [3, 2, 4, 5]], 'Alcantara', 2, .01))
    for n, v in k.parts.items(): put(n, *v)
    mid = (WB / 2, 0, .4); return objs | {n: bl.join(n, v, PIVOT.get(n) or mid) for n, v in P.items()}
