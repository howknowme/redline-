"""Ferrari SF90 Stradale on the licensed model by _Sheep19 (CC BY 4.0, source/ferrari-sf90-stradale/LICENSE.txt)."""
import os, sys, math
import numpy as np
from lib import bl, mech, imported, licensed
from lib.licensed import SRC
WB = 2.650; NOSE, TAIL, WIDTH = -.84, 3.46, .985
FRONT = dict(x=0, z=.348, R=.348, rw=.2540, W=.255, track=.845, disc=.199); REAR = dict(x=WB, z=.355, R=.355, rw=.2540, W=.315, track=.825, disc=.180)
OBJ = os.path.join(SRC, 'ferrari-sf90-stradale', 'car.obj.gz'); PIVOT = dict(Hood=(.33, 0, .80), Door_Left=(.50, -.88, .60), Door_Right=(.50, .88, .60), Trunk=(2.05, 0, 1.05), RearWing=(3.4, 0, .9), Engine=(2.05, 0, .42), Transmission=(2.5, 0, .345), Steering_Wheel=(1.10, -.36, .72))
WHEELS = ['five', 'double5', 'mesh']; EYE = (1.45, .365, 1.0); PAINT = ((.50, .0025, .004), .0, .30, dict(coat=1, coat_r=.012, flake=.0))
MAT = dict(body_paint='Paint', black_metallic='BlackGloss', black_metallic_Holes='Grille', carbon_fibre='Carbon', carbon_fibre_G='Carbon', plastic='BlackPlastic', leather='Leather', suede='Alcantara', silver='Steel', silver_G='Steel', interior='GaugeFace', mirror='Mirror', mesh='Grille', engine='CastAlu', exhaust='Titanium', glass='Glass', metal='RimDark', **{'metal.001': 'RimLip'})


def rule(o, m, a, b):
    c = (a + b) / 2; x, y, z = c; side = 'Right' if y > 0 else 'Left'; M = MAT.get(m); wide = a[1] < 0 < b[1]
    if o == 'badge': return ('Hood|Paint' if abs(y) < .2 else 'Fenders|Paint') if x < .8 else None   # blank plates close the recesses
    if m in ('badges', 'logos', 'interior_logos', 'rubber', 'brake_dics') or o.startswith(('tyre', 'brake')): return None       # no rights to the marks; tyres and discs are ours, rims sorted apart
    if o in ('hood', 'hood.001'): return 'Hood|' + M
    if o == 'front_fenders': return 'Fenders|' + M
    if o.startswith('front_bumper'): return 'FrontBumper|' + M if x < .1 else 'Body|' + M
    if o in ('front_lights', 'body.003', 'windows.001'): return 'Headlights|' + dict(lights='LedWhite', glass='LampGlass').get(m, 'BlackGloss')
    if o == 'body.002': return 'FrontBumper|BlackGloss'
    if o.startswith('doors'): return f'Door_{side}|{M}'
    if o == 'side_mirrors': return f'Door_{side}|{M}'
    if o in ('back_lid', 'body', 'engine_lid', 'engine_cover'): return 'Trunk|' + ('Grille' if o == 'engine_cover' else M)
    if o == 'spoiler': return 'RearWing|Paint'
    if o in ('back_lights', 'windows.002'): return 'Taillights|' + ('LedRed' if m == 'lights' else 'TailGlass')
    if o in ('diffuser', 'rear_bumper'): return 'RearBumper|' + M
    if o == 'lights': return 'RearBumper|LedRed'
    if o == 'exhaust': return 'Exhaust|Titanium'
    if o == 'mesh': return ('FrontBumper|' if x < .3 else 'Trunk|' if z > .80 else 'RearBumper|' if x > 2.6 else 'Body|') + M
    if o == 'side_vents': return 'Body|' + M
    if o == 'windows': return ('Body|Glass' if wide and x < 1.6 else 'Trunk|Glass' if wide or x > 2.1 else f'Door_{side}|Glass')
    if o.startswith('dashboard') or o == 'screen': return 'Dashboard|' + M
    if o.startswith('seats'): return 'Seats|' + ('BlackSatin' if m == 'black_metallic' else M)
    if o == 'steering_wheel': return 'Steering_Wheel|' + ('LeatherWheel' if m == 'leather' else M)
    if o == 'seatbelts': return 'Seats|' + ('Belt' if m == 'leather' else M)
    if o in ('floor', 'pedals'): return 'Interior|' + ('Carpet' if m == 'suede' and z < .3 else M)
    if o == 'roof.001': return 'Interior|' + ('Alcantara' if m == 'leather' else M)
    if o.startswith('engine'): return 'Engine|' + ('BlackSatin' if m == 'black_metallic' else M)
    if o == 'chassis': return 'Chassis|' + ('Underbody' if m == 'plastic' else 'BlackSatin')
    return 'Body|' + (M or 'BlackPlastic')


def rim_rule(part):
    def f(o, m, a, b):
        x, y, z = (a + b) / 2; ax = 'F' if x < WB / 2 else 'R'; k = ax + ('R' if y > 0 else 'L')
        if part == 'Rim' and o.startswith('tyre') and m.startswith('metal'): return k + '|' + MAT[m]
        if part == 'Caliper' and o.startswith('brake_calipers'): return k + '|Caliper'
    return f


def car(step=.012, hi=True, only=None):
    P = {}; put = lambda n, *o: P.setdefault(n, []).extend(o); objs = {}; bl.SPEC['Paint'] = PAINT; C = sys.modules[__name__]
    S = imported.parse(OBJ, licensed.frame(OBJ, (lambda n: n == 'tyre.001|rubber', lambda n: n == 'tyre|rubber'), WB, REAR['track']))
    ext = licensed.sort(S, rule, 1)
    for n, L in ext.items(): put(n, *L)
    licensed.linings(put, ext, hi, (('Hood', 'BlackSatin', .010), ('Trunk', 'BlackSatin', .010), ('Fenders', 'BlackPlastic', .010), ('FrontBumper', 'BlackPlastic', .010), ('RearBumper', 'BlackPlastic', .010), ('Door_Left', 'BlackSatin', .012), ('Door_Right', 'BlackSatin', .012), ('Body', 'BlackSatin', .010)))
    R = {}; [R.setdefault(k, []).extend(v) for k, v in licensed.sort({n: s for n, s in S.items() if n.startswith('tyre')}, rim_rule('Rim'), 1).items()]; K = licensed.sort({n: s for n, s in S.items() if n.startswith('brake_cal')}, rim_rule('Caliper'), 1)
    licensed.corners(objs, S, R, (FRONT, REAR), ('255/35 ZR20', '315/30 ZR20'), hi, calipers=K)
    k = licensed.Rig(C, hi); E = (2.05, 0, .36); k.running_gear(mech.v_engine(8, E, 90, hi, 'Red', True), mech.gearbox((2.40, 0, .345), .58, .160, .10, 1, hi, 'F1 DCT'), .64, .72, drive='rear')
    k.exhaust([(1.86 + i * .11, .30, .44) for i in range(4)], (2.40, .42, .42), [(2.66, .40, .56)], (3.02, .34, .60), [(.18, .60, 3.50)], .034, (.12, .26, .10)); k.tub(.46, 1.62, .74, .38, (.62, .74), 'Aluminium', (.70, .82), tank=(1.62, .30)); licensed.hybrid(k.put, WB, True, (1.80, .24, .50))
    for n, v in k.parts.items(): put(n, *v)
    mid = (WB / 2, 0, .4); return objs | {n: bl.join(n, v, PIVOT.get(n) or mid) for n, v in P.items()}
