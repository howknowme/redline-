"""Nissan GT-R Nismo (R35) on the licensed model by vecarz (CC BY 4.0, source/nissan-gt-r-nismo/LICENSE.txt). Panels are separate in the source; everything below them is ours."""
import os, sys, math
import numpy as np
from lib import bl, mech, cabin, imported, licensed
from lib.kit import turned
from lib.licensed import SRC
WB = 2.780; NOSE, TAIL, WIDTH = -.82, 3.60, .945; K = WB / 274.5
FRONT = dict(x=0, z=.356, R=.356, rw=.2540, W=.255, track=.795, disc=.195); REAR = dict(x=WB, z=.360, R=.360, rw=.2540, W=.285, track=.805, disc=.190)
OBJ = os.path.join(SRC, 'nissan-gt-r-nismo', 'car.obj.gz'); PIVOT = dict(Hood=(.62, 0, 1.0), Door_Left=(.75, -.90, .60), Door_Right=(.75, .90, .60), Trunk=(3.02, 0, 1.08), RearWing=(3.5, 0, 1.0), Engine=(.10, 0, .355), Transmission=(2.4, 0, .33), Steering_Wheel=(1.29, -.36, .86))
WHEELS = ['mesh', 'double5', 'blade10']; EYE = (1.72, .365, 1.13); PAINT = ((.052, .010, .190), .55, .26, dict(coat=1, coat_r=.012, flake=.16))
MAT = dict(body='Paint', black='Gap', black_m='BlackGloss', breakesdisks='Disc', carbon='Carbon', chrome='Chrome', d_glass='Glass', dash='Leather', door='Leather', glass='LampGlass', material='BlackSatin', material_11='LampDark', nismorims='RimDark', o_glass='LedAmber', orange_m='Caliper', r_glass='TailGlass', red_m='Red', silver='Steel', stwheel='LeatherWheel')
MISS = []


def xf(c): return np.stack([(137.5 - c[:, 2]) * K, -c[:, 0] * K, c[:, 1] * K], 1)


def rule(o, m, a, b):
    c = (a + b) / 2; x, y, z = c; M = MAT[m]; side = 'Right' if y > 0 else 'Left'; wide = a[1] < 0 < b[1]; w = b - a; ay = abs(y)
    wheel = min(abs(x), abs(x - WB)) < .36 and z < .75 and min(abs(a[1]), abs(b[1])) > .60
    if wheel and m in ('nismorims', 'breakesdisks', 'orange_m', 'chrome', 'silver', 'black', 'material') and z < .62 and max(w[0], w[2]) < .72 and (m != 'material' or w[0] < .12): return None
    if x < -.0 and z > .60 and m in ('nismorims', 'material_11', 'chrome', 'glass', 'd_glass', 'silver', 'material', 'black', 'black_m') and ay > .5 and b[0] < .05:
        return 'Headlights|' + dict(nismorims='LampDark', material_11='BlackGloss', chrome='Reflector', silver='Reflector', glass='LampGlass', d_glass='LampGlass').get(m, 'LampDark') if m != 'chrome' or w[0] > .13 else 'Headlights|LedWhite'
    if m in ('chrome', 'red_m', 'silver') and z > .56 and (x < -.6 and ay < .5 or x > 3.2 and z < .955 and ay < .62) and w[1] < .2 and w[2] < .09: return None       # maker's scripts and emblem: no rights
    if m in ('material', 'stwheel') and 1.12 < x < 1.45 and -.62 < y < -.10 and .60 < z < 1.12 or m == 'dash': return None                                       # simplified cockpit, ours is fitted instead
    if m == 'o_glass': return 'Headlights|LedAmber'
    if m == 'body':
        if b[0] < 0: return 'FrontBumper|Paint'
        if a[0] > 3.0 and z < 1.0 and wide: return 'RearBumper|Paint'
        if a[0] > 2.9 and wide: return 'Trunk|Paint'
        if wide and b[0] < .70: return 'Hood|Paint'
        if b[0] < .85 and a[0] < 0: return 'Fenders|Paint'
        if .70 < a[0] and b[0] < 2.10 and z < .98 and ay > .7: return f'Door_{side}|Paint'
        if b[0] < -.2: return 'FrontBumper|Paint'
        return 'Body|Paint'
    if a[0] > 2.95 and z > .955 and m in ('carbon', 'silver', 'red_m', 'black_m'): return 'RearWing|' + M
    if x > 3.0 and m in ('r_glass', 'glass', 'chrome') and z > .62: return 'Taillights|' + dict(r_glass='LedRed', glass='TailGlass', chrome='Reflector')[m]
    if x > 3.2 and m == 'r_glass': return 'RearBumper|LedRed'
    if x > 3.2 and ay > .45 and z < .48 and m in ('silver', 'black'): return 'Exhaust|' + ('Titanium' if m == 'silver' else 'Gap')
    if x > 2.9: return ('Trunk|' if z > .72 else 'RearBumper|') + M
    if m == 'black_m' and .75 < x < 1.2 and ay > .75: return f'Door_{side}|BlackGloss'
    if m == 'red_m' and .75 < x < 1.3 and ay > .8 and z > .8: return f'Door_{side}|Red'
    if m == 'chrome' and .75 < x < 1.3 and ay > .8: return f'Door_{side}|Mirror'
    if m == 'black_m' and x < .3 and z > .85: return 'Hood|BlackPlastic'
    if x < -.30: return 'FrontBumper|' + ('LampGlass' if m in ('glass', 'd_glass') else 'Reflector' if m == 'chrome' and ay > .5 else 'Chrome' if m == 'silver' else M)
    if m == 'silver' and x < .75 and ay > .8: return 'Fenders|Steel'
    if m == 'd_glass': return 'Body|Glass' if wide else (f'Door_{side}|Glass' if x < 2.15 and a[0] > .6 else 'Body|Glass')
    if m == 'stwheel': return 'Steering_Wheel|LeatherWheel'
    if m == 'material' and x > 1.22 and x < 2.1 and .1 < ay < .7 and w[1] < .62 and w[2] > .5: return 'Seats|Leather'
    if m in ('dash',): return 'Interior|Leather'
    if m == 'door': return f'Door_{side}|Leather'
    if m in ('carbon', 'red_m') and z < .35: return 'Body|' + M
    if m in ('chrome', 'red_m', 'black_m') and .5 < x < .56 and ay > .85 and .75 < z < .80: return None        # maker's badge on the vent
    if m == 'material' and .45 < x < .78 and ay > .84: return 'Fenders|BlackPlastic'
    if m == 'material' and 1.0 < x < 1.2 and ay > .84: return f'Door_{side}|BlackPlastic'
    if m == 'black_m' and x < 1.5 and ay > .6 and a[0] > .6 and z > .9: return f'Door_{side}|BlackGloss'
    if m == 'material' and 1.85 < x < 2.75 and .3 < z < 1.05: return 'Seats|Leather'
    if m == 'material' and 1.2 < x < 1.8 and ay < .1: return 'Interior|BlackSatin'
    if m == 'material' and .6 < x < 1.6 and ay < .1 and z < .6: return 'Interior|Leather'
    if m == 'chrome' and 1.2 < x < 1.24 and z > 1.2: return 'Body|Mirror'
    MISS.append((m, tuple(np.round(a, 2)), tuple(np.round(b, 2)))); return 'Body|' + ('BlackPlastic' if m == 'material' else M)


def rim_rule(part):
    def f(o, m, a, b):
        x, y, z = (a + b) / 2; k = ('F' if x < WB / 2 else 'R') + ('R' if y > 0 else 'L'); w = b - a
        if min(abs(x), abs(x - WB)) > .36 or z > .62 or min(abs(a[1]), abs(b[1])) < .60: return None
        if part == 'Rim' and m == 'nismorims': return k + '|RimDark'
        if part == 'Caliper' and m == 'orange_m': return k + '|Caliper'
    return f


def car(step=.012, hi=True, only=None):
    P = {}; put = lambda n, *o: P.setdefault(n, []).extend(o); objs = {}; bl.SPEC['Paint'] = PAINT; C = sys.modules[__name__]
    S = imported.parse(OBJ, xf)
    ext = licensed.sort(S, rule, 0, scene=False)
    for n, L in ext.items(): put(n, *L)
    licensed.linings(put, ext, hi, (('Hood', 'BlackSatin', .010), ('Trunk', 'BlackSatin', .010), ('Fenders', 'BlackPlastic', .012), ('FrontBumper', 'BlackPlastic', .012), ('RearBumper', 'BlackPlastic', .012), ('Door_Left', 'BlackSatin', .014), ('Door_Right', 'BlackSatin', .014), ('Body', 'BlackSatin', .014)))
    licensed.scuttle(put, ext, .44, .89, .998)
    licensed.corners(objs, S, licensed.sort(S, rim_rule('Rim'), 0, scene=False), (FRONT, REAR), ('255/40 ZRF20', '285/35 ZRF20'), hi, disc=None, calipers=licensed.sort(S, rim_rule('Caliper'), 0, scene=False))
    k = licensed.Rig(C, hi); E = (.10, 0, .355); k.running_gear(turned(mech.v_engine(6, E, 60, hi, 'Red', True), E), mech.gearbox((2.36, 0, .33), .52, .165, .11, 1, hi, 'GR6'), .76, .80, drive='all', prop=(.52, 2.10, .30)); k.differential(WB + .16, .345, .12)
    k.exhaust([], (.75, .20, .20), [(1.4, .20, .18), (2.0, .26, .19), (2.6, .40, .24)], (3.20, .42, .30), [(.62, .35, 3.50)], .036, (.13, .30, .09)); k.tub(.62, 2.18, .77, .42, (.76, .80), 'Aluminium', (.84, .88), engine_front=True, tank=(2.20, .36))
    put('Dashboard', *cabin.dashboard(.95, .955, .70, -.365, hi, 'StitchGrey')); put('Interior', *cabin.pedals(.80, -.365, .21), bl.box('Carpet', (1.15, 1.40, .010), (1.38, 0, .200), 'Carpet', .004), bl.box('Tunnel', (1.25, .23, .22), (1.45, 0, .29), 'Leather', .03, seg=3)); put('Steering_Wheel', *cabin.steering_wheel((1.205, -.365, .895), hi=hi)[0])
    for n, v in k.parts.items(): put(n, *v)
    mid = (WB / 2, 0, .4); return objs | {n: bl.join(n, v, PIVOT.get(n) or mid) for n, v in P.items()}
