"""BMW M4 Competition (G82) on the licensed model by SLB (CC BY 4.0, source/bmw-m4-g82/LICENSE.txt). Panels and cabin are separate in the source; tyres, brakes and everything under the skin are ours."""
import os, sys
import numpy as np
from lib import bl, mech, imported, licensed
from lib.kit import turned
from lib.licensed import SRC
WB = 2.857; NOSE, TAIL, WIDTH = -.85, 3.93, .944; K = WB / 2.855 * 1.5125e-3; X0 = 1.53
FRONT = dict(x=0, z=.342, R=.342, rw=.252, W=.275, track=.793, disc=.190); REAR = dict(x=WB, z=.342, R=.342, rw=.257, W=.285, track=.793, disc=.185)
OBJ = os.path.join(SRC, 'bmw-m4-g82', 'car.obj.gz'); PIVOT = dict(Hood=(.68, 0, 1.0), Door_Left=(.72, -.90, .60), Door_Right=(.72, .90, .60), Trunk=(3.32, 0, 1.08), RearWing=(3.74, 0, 1.05), Engine=(.13, 0, .365), Transmission=(.85, 0, .34), Steering_Wheel=(1.13, -.39, .87))
WHEELS = ['mesh', 'double5', 'blade10']; EYE = (1.78, .39, 1.13); PAINT = ((.006, .120, .052), .6, .26, dict(coat=1, coat_r=.012, flake=.16))
MAT = dict(Material='Glass', Material_001='Paint', Material_002='Carbon', Material_003='BlackGloss', Material_004='BlackPlastic', Material_005='BlackSatin', Material_006='Alcantara', Material_007='Leather', Material_008='LeatherSoft', Material_010='BlackSatin', Material_011='Chrome', Material_012='BlackGloss', Material_013='Steel', Material_015='Blue', Material_016='LampGlass', Material_017='Carbon',
           Material_018='TailGlass', Material_019='BlackSatin', Material_020='Red', Material_021='BlackGloss', Material_022='LedRed', Material_023='TailGlass', Material_029='BlackSatin', Material_030='Carbon', Material_031='Screen', none='Reflector')
WHEEL = ('model_3', 'model_3_001', 'model_21', 'model_22', 'model_23', 'model_24')


def xf(c): return np.stack([c[:, 1] * K + X0, -c[:, 0] * K, c[:, 2] * K], 1)


def rule(o, m, a, b):
    c = (a + b) / 2; x, y, z = c; side = 'Right' if y > 0 else 'Left'; wide = a[1] < 0 < b[1]; w = b - a; ay = abs(y)
    if x > 3.74 and .36 < ay < .52 and .92 < z < .985 and max(w) < .11: return None      # model lettering on the boot lid
    if o in WHEEL or m in ('Material_009', 'Material_014', 'Material_027'): return None
    if min(abs(x), abs(x - WB)) < .36 and z < .72 and ay > .70 and max(w) < .72 and m not in ('Material_001', 'Material_004', 'Material_002', 'Material_005'): return None                 # hub caps and nuts with the maker's roundel
    M = MAT[m]; small = max(w) < .13
    if small and (x < -.72 and ay < .05 and z > .66 or x > 3.80 and ay < .06 and .88 < z < 1.0 or x > 3.78 and .33 < ay < .44 and z > .92 or x < -.76 and .17 < ay < .26 and .62 < z < .68 or abs(x - .51) < .04 and ay > .88 and .67 < z < .73 or 1.12 < x < 1.18 and -.43 < y < -.35 and .84 < z < .90 or 1.88 < x < 1.95 and ay > .30 and .94 < z < 1.01 or z > .69 and x < -.74 and ay < .05): return None   # maker's roundels and scripts: no rights
    if m == 'Material_031' and not (w[1] > .3 and w[2] > .1): return 'Steering_Wheel|BlackGloss' if ay > .2 else 'Dashboard|BlackGloss'          # button textures of the source are not carried over
    if m == 'Material_017': return 'Body|Carbon'
    if m == 'Material_001':
        if b[0] < -.19 and z < .75 and not (small and ay > .8 and x > -.3): return 'FrontBumper|Paint'
        if wide and b[0] < .72: return 'Hood|Paint'
        if b[0] < .84 and w[0] > 1 and ay > .7: return 'Fenders|Paint'
        if .60 < a[0] and b[0] < 2.10 and ay > .75: return f'Door_{side}|Paint'
        if wide and a[0] > 3.28 and z > .74: return 'Trunk|Paint'
        if wide and a[0] > 3.05 or x > 3.5 and small: return 'RearBumper|Paint'
        return 'Body|Paint'
    if .80 < a[0] and b[0] < 1.16 and ay > .69 and z > .90 and m in ('Material_002', 'Material_003', 'Material_004', 'Material_005', 'Material_011', 'Material_013', 'Material_016', 'Material_012', 'Material_020', 'Material_029'): return f'Door_{side}|' + ('Mirror' if m == 'Material_011' and w[1] > .1 and w[2] > .1 else 'LedAmber' if m == 'Material_016' else M)
    if b[0] < -.05 and z > .56 and ay > .38 and m in ('Material_016', 'Material_013', 'Material_015', 'Material_011', 'none', 'Material_005', 'Material', 'Material_010', 'Material_008', 'Material_003', 'Material_007', 'Material_012'):
        return 'Headlights|' + (dict(Material_016='LampGlass', Material_013='LampDark', Material_015='Blue', Material_011='Reflector', none='Reflector', Material='Lens', Material_005='LampDark', Material_003='LedWhite').get(m, 'LampDark') if not (m == 'Material_016' and w[0] < .40) else 'LedWhite')
    if x > 3.30 and z > .76 and m in ('Material_018', 'Material_020', 'Material_021', 'Material_022', 'Material_023') or x > 3.33 and m in ('Material_003', 'Material_016', 'Material_013', 'Material_011') and .8 < z < .94 and ay > .25: return 'Taillights|' + M
    if m == 'Material_003' and wide and x > 3.6 and z > 1.0: return 'RearWing|Carbon'
    if m == 'Material': return 'Body|Glass' if wide or x > 2.0 else f'Door_{side}|Glass'
    if m == 'Material_012':
        if x < -.60: return 'FrontBumper|BlackGloss'
        if w[0] > 4: return 'Body|Underbody'
        if x > 3.6: return 'RearBumper|BlackGloss'
        return 'Body|Frit'
    if x > 2.65 and z > .8 and wide and z > 1.2: return 'Body|' + ('LedRed' if m == 'Material_016' else 'LampDark')
    if x > 3.0 and z < .72:
        if m in ('Material_013', 'Material_011', 'Material_004', 'Material_005') and .28 < ay < .62 and w[1] < .16 and w[2] < .16 and z < .42: return 'Exhaust|' + ('Gap' if m == 'Material_005' else 'BlackGloss')
        return 'RearBumper|' + ('LedRed' if m in ('Material_020', 'Material_022') else 'BlackPlastic' if m == 'Material_013' else M)
    if x > 3.3 and (z > .70): return 'Trunk|' + M
    if b[0] < -.30: return 'FrontBumper|' + ('BlackGloss' if m == 'Material_004' and ay < .40 and z > .25 else 'BlackSatin' if m in ('Material_013', 'Material_011') else M)
    if m == 'Material_003' and .3 < a[0] and b[0] < .70 and ay > .85 and z < .82: return 'Fenders|BlackGloss'
    if x < .72 and ay > .84 and small: return 'Fenders|' + M
    if x < .72 and z > .88 and w[2] < .16: return 'Body|BlackPlastic'                                                          # wiper cowl
    if m == 'Material_004' and w[0] > 1.5 and ay > .8: return 'Body|BlackGloss'
    if .62 < a[0] and b[0] < 2.10 and ay > .66 and w[1] < .24 and z < 1.02 and m not in ('Material_006',): return f'Door_{side}|' + M      # door cards, handles, seals
    if m == 'Material_003': return 'Body|BlackGloss' if ay > .45 or z > 1.2 else 'Interior|BlackGloss'
    # cabin
    if 1.0 < x < 1.24 and -.60 < y < -.18 and .70 < z < 1.05 and w[1] < .42: return 'Steering_Wheel|' + ('LeatherWheel' if m in ('Material_010', 'Material_007') and w[2] > .25 else M)
    if x < 1.12 and z > .62 and m not in ('Material_004',) or m == 'Material_031': return 'Dashboard|' + M
    if 1.1 < x < 2.95 and .10 < ay < .66 and m in ('Material_006', 'Material_007', 'Material_008', 'Material_030', 'Material_004', 'Material_005', 'Material_013') and z < 1.26 and w[0] < 1: return 'Seats|' + M
    return 'Interior|' + ('Headliner' if z > 1.2 and wide else M)


def rim_rule(part):
    def f(o, m, a, b):
        x, y, z = (a + b) / 2; k = ('F' if x < WB / 2 else 'R') + ('R' if y > 0 else 'L')
        if part == 'Rim' and o in ('model_3', 'model_3_001'): return k + '|RimDark'
        if part == 'Caliper' and o == 'model_24' and max(b - a) > .10: return k + '|Caliper'
    return f


def car(step=.012, hi=True, only=None):
    bl.SPEC['Paint'] = PAINT; P = {}; put = lambda n, *o: P.setdefault(n, []).extend(o); objs = {}; C = sys.modules[__name__]
    S = imported.parse(OBJ, xf); ext = licensed.sort(S, rule, 0, scene=False)
    for n, L in ext.items(): put(n, *L)
    licensed.linings(put, ext, hi, (('Hood', 'BlackSatin', .010), ('Trunk', 'BlackSatin', .010), ('Fenders', 'BlackPlastic', .012), ('FrontBumper', 'BlackPlastic', .012), ('RearBumper', 'BlackPlastic', .012), ('Door_Left', 'BlackSatin', .014), ('Door_Right', 'BlackSatin', .014), ('Body', 'BlackSatin', .014)))
    licensed.corners(objs, S, licensed.sort(S, rim_rule('Rim'), 0, scene=False), (FRONT, REAR), ('275/35 ZR19', '285/30 ZR20'), hi, disc=None, calipers=licensed.sort(S, rim_rule('Caliper'), 0, scene=False))
    k = licensed.Rig(C, hi); E = (.13, 0, .365); k.running_gear(turned(mech.inline_six(E, hi, 'BlackGloss'), E), mech.gearbox((.52, 0, .34), .70, .160, .080, 1, hi, 'M STEPTRONIC'), .76, .80, prop=(1.28, 2.66, .30)); k.differential(WB, .345, .125)
    k.exhaust([], (.95, .20, .20), [(1.6, .20, .18), (2.2, .24, .19), (2.75, .38, .24)], (3.40, .44, .30), [(.38, .33, 3.72), (.50, .33, 3.70)], .034, (.14, .34, .095)); k.tub(.70, 2.30, .775, .42, (.77, .81), 'Aluminium', (.84, .88), engine_front=True, tank=(2.35, .36))
    for n, v in k.parts.items(): put(n, *v)
    mid = (WB / 2, 0, .4); return objs | {n: bl.join(n, v, PIVOT.get(n) or mid) for n, v in P.items()}
