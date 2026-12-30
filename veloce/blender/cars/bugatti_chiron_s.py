"""Bugatti Chiron on the licensed model by ALIEEEN (CC BY 4.0, source/bugatti-chiron/LICENSE.txt). Hood, engine cover and doors are the author's; bumpers and fenders are cut here, mechanics are ours."""
import os, sys, math
import numpy as np
from lib import bl, mech, imported, licensed
from lib.licensed import SRC
WB = 2.711; NOSE, TAIL, WIDTH = -.76, 3.36, .96
FRONT = dict(x=0, z=.342, R=.342, rw=.2540, W=.285, track=.862, disc=.208); REAR = dict(x=WB, z=.358, R=.358, rw=.2667, W=.350, track=.832, disc=.200)
OBJ = os.path.join(SRC, 'bugatti-chiron', 'car.obj.gz'); PIVOT = dict(Hood=(.05, 0, .88), Door_Left=(.50, -.93, .60), Door_Right=(.50, .93, .60), Trunk=(1.90, 0, 1.18), RearWing=(3.30, 0, .84), Engine=(2.06, 0, .40), Transmission=(1.5, 0, .31), Steering_Wheel=(.70, -.39, .735))
WHEELS = ['multi7', 'blade10', 'mesh']; EYE = (1.24, .39, 1.0); PAINT = ((.004, .095, .52), .4, .28, dict(coat=1, coat_r=.012, flake=.10)); SECOND = ((.004, .010, .030), .4, .28, dict(coat=1, coat_r=.012, flake=.08))
MAT = {'Body': 'Paint', 'Darker_Parts': 'PaintSecond', 'Carbon': 'Carbon', 'Silver': 'Aluminium', 'Steel': 'Steel', 'Plastic': 'BlackSatin', 'Vents-texture': 'Grille', 'Interior_1': 'LeatherSoft', 'Interior_1_Darker': 'Leather', 'Interior_2': 'Alcantara', 'Interior_3': 'TrimColour', 'Buttons': 'BlackPlastic', 'Mirror': 'Mirror', 'Interior-light': 'LedWhite', 'Speedo': 'GaugeFace', 'seats': 'LeatherSoft', 'Windshield': 'Glass', 'Glass': 'LampGlass', 'exhaust': 'Titanium', 'Headlight-1': 'LampDark'}
LAMP = {'Headlights': 'LampDark', 'Headlights-light': 'LedWhite', 'Headlights-Lights': 'LedWhite', 'Glass': 'Lens', 'Headlight_glass': 'LampGlass'}
TAILS = {'Tail-light-LIGHT': 'LedRed', 'Tail-light-glass': 'TailGlass', 'Tail-light-glass-turning': 'TailGlass', 'Tail-light-insides': 'LedRed', 'Tail-light_holder': 'BlackGloss', 'Brake-lights': 'LedRed', 'Reverse-light.001': 'LampGlass'}


def rule(o, m, a, b):
    c = (a + b) / 2; x, y, z = c; side = 'Right' if y > 0 else 'Left'; M = MAT.get(m, 'BlackPlastic')
    if o == 'Engine' and x > 3.0: return None
    if m == 'Logo' or o.startswith(('Wheel', 'Brake_rotor')): return None                      # maker's emblems: no rights
    if o == 'Headlight': return 'Headlights|' + LAMP.get(m, 'Reflector')
    if o == 'Tail-light' and abs(y) < .1 and b[1] - a[1] < .2: return None
    if o == 'Tail-light': return 'Taillights|' + TAILS.get(m, 'TailGlass')
    if o.startswith('Door'): return f'Door_{side}|' + {'Darker_Parts': 'PaintSecond', 'Turning_lights_left': 'LampGlass', 'Turning_lights_right': 'LampGlass'}.get(m, M)
    if o.lower().startswith('spoiler'): return 'RearWing|' + M
    if o == 'Engine': return 'FrontBumper|Grille' if x < 1.2 else 'Engine|' + ('CastAlu' if m == 'Silver' else 'CamCover' if m == 'Interior_2' else M)
    if o == 'Windshields': return 'Body|Glass'
    if o == 'Steering-wheel' and b[0] - a[0] < .008 and .035 < b[1] - a[1] < .05 and b[2] - a[2] < .035: return None      # monogram on the hub
    if o == 'Steering-wheel': return 'Steering_Wheel|' + ('LeatherWheel' if m == 'Interior_1' else M)
    if o == 'Interior':
        if m == 'seats': return 'Seats|LeatherSoft'
        if m in ('Speedo', 'Interior-light', 'Buttons') and x < 1.1: return 'Dashboard|' + M
        return 'Interior|' + M
    if o in ('Vents', 'Plastic-parts'):
        if m == 'exhaust': return 'Exhaust|Titanium'
        if m == 'Headlight-1': return 'Headlights|LampDark' if x < .5 else 'RearBumper|LampDark'
        return ('FrontBumper|' if b[0] < -.25 else 'RearBumper|' if a[0] > 2.95 else 'Body|') + ('Grille' if m == 'Vents-texture' else M)
    if o == 'Body' and a[1] < 0 < b[1] and b[0] < .60: return 'Hood|' + M
    return 'Body|' + M


NOSE_CUT = [(-1.3, .0), (-1.3, .82), (-.775, .82), (-.76, .615), (-.60, .578), (-.44, .555), (-.30, .52), (-.30, .0)]
TAIL_CUT = [(3.10, .0), (3.10, .42), (3.165, .60), (3.175, .95), (4, .95), (4, .0)]
REGIONS = [('FrontBumper', 'xz', NOSE_CUT, lambda c: c.x < -.28), ('RearBumper', 'xz', TAIL_CUT, lambda c: c.x > 3.0),
           ('Fenders', 'xz', [(-1.2, .0), (-1.2, 1.1), (.30, 1.1), (.462, .875), (.470, .60), (.492, .31), (.492, .0)], lambda c: c.x < .56), ('Trunk', 'xy', [(1.885, -.1), (1.885, .5315), (3.165, .463), (3.165, -.1)], lambda c: c.z > .80 and 1.8 < c.x < 3.3)]


def rim_rule(part):
    def f(o, m, a, b):
        x, y, z = (a + b) / 2; k = ('F' if x < WB / 2 else 'R') + ('R' if y > 0 else 'L')
        if part == 'Rim' and m == 'Rims': return k + '|RimDark'
        if part == 'Caliper' and m == 'Caliper': return k + '|Caliper'
    return f


def car(step=.012, hi=True, only=None):
    P = {}; put = lambda n, *o: P.setdefault(n, []).extend(o); objs = {}; bl.SPEC['Paint'] = PAINT; bl.SPEC['PaintSecond'] = SECOND; C = sys.modules[__name__]
    S = imported.parse(OBJ, licensed.frame(OBJ, (lambda n: n.startswith('Wheel-F') and n.endswith('Tire'), lambda n: n.startswith('Wheel-B') and n.endswith('Tire')), WB, REAR['track'])); T = imported.tree(S)
    W = {n: S[n] for n in S if n.startswith(('Wheel', 'Brake_rotor'))}; shell = {'Body': S.pop('Body')}
    ext = licensed.sort(S, rule, 1, scene=T); sh = licensed.sort(shell, rule, 1, scene=T)
    for n, L in sh.items():
        if n != 'Body': ext.setdefault(n, []).extend(L); continue
        for o in L:
            for p, q in licensed.cut(o, REGIONS).items(): ext.setdefault('Body' if p == 'Seal' else p, []).extend(q)
    for n, L in ext.items(): put(n, *[imported.fair(o) for o in L])
    licensed.linings(put, ext, hi, (('Hood', 'BlackSatin', .010), ('Trunk', 'BlackSatin', .010), ('Fenders', 'BlackPlastic', .012), ('FrontBumper', 'BlackPlastic', .012), ('RearBumper', 'BlackPlastic', .012), ('Door_Left', 'BlackSatin', .012), ('Door_Right', 'BlackSatin', .012), ('Body', 'BlackSatin', .012)))
    licensed.corners(objs, S, licensed.sort(W, rim_rule('Rim'), 1), (FRONT, REAR), ('285/30 ZR20', '355/25 ZR21'), hi, calipers=licensed.sort(W, rim_rule('Caliper'), 1))
    k = licensed.Rig(C, hi); E = (2.06, 0, .40); k.running_gear(mech.v_engine(16, E, 90, hi, 'Aluminium', True, .066), mech.gearbox((1.60, 0, .30), .55, .140, .09, -1, hi, 'DSG'), .70, .76, drive='all', prop=(.12, 1.04, .24)); k.differential(WB - .02, .345, .12)
    k.exhaust([(1.80 + i * .13, .32, .42) for i in range(5)], (2.50, .30, .28), [(2.80, .28, .32)], (3.10, .26, .42), [(.10, .40, 3.40)], .036, (.13, .32, .10)); k.tub(.46, 1.62, .775, .40, (.70, .78), 'Carbon', (.78, .86), tank=(1.52, .30))
    for n, v in k.parts.items(): put(n, *v)
    mid = (WB / 2, 0, .4); return objs | {n: bl.join(n, v, PIVOT.get(n) or mid) for n, v in P.items()}
