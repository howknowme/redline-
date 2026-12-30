"""McLaren 720S on the licensed model by _Sheep19 (CC BY 4.0, source/mclaren-720s/LICENSE.txt). The source is a light mesh: panels, wheels, lamps and mechanics are ours."""
import os, sys, math
import numpy as np
from lib import bl, mech, imported, licensed
from lib.licensed import SRC
WB = 2.670; NOSE, TAIL, WIDTH = -.86, 3.30, .965
FRONT = dict(x=0, z=.335, R=.335, rw=.2413, W=.245, track=.835, disc=.195); REAR = dict(x=WB, z=.345, R=.345, rw=.2540, W=.305, track=.815, disc=.190)
OBJ = os.path.join(SRC, 'mclaren-720s', 'car.obj.gz'); PIVOT = dict(Hood=(.05, 0, .76), Door_Left=(.40, -.88, .80), Door_Right=(.40, .88, .80), Trunk=(1.75, 0, 1.05), RearWing=(3.1, 0, .8), Engine=(2.10, 0, .42), Transmission=(2.52, 0, .345), Steering_Wheel=(.90, -.38, .72))
WHEELS = ['double5', 'mesh', 'blade10']; EYE = (1.38, .36, .96); PAINT = ((.86, .16, .003), .12, .30, dict(coat=1, coat_r=.012, flake=.03))
MAT = dict(body='Paint', black_metallic='BlackSatin', carbon_fibre='Carbon', glass='Glass', silver='Steel', mesh='Grille', interior='Leather', mirror='Mirror', interior_A='GaugeFace')

DOOR = [(.470, .800), (.392, .700), (.372, .600), (.470, .235), (1.500, .240), (1.700, .455), (1.800, .700), (1.795, .845), (1.60, .885), (1.0, .850)]
HOOD = [(-.62, -.1), (-.62, .30), (-.50, .52), (-.30, .66), (.00, .60), (-.10, .36), (-.150, .12), (-.152, -.1)]
NOSE_CUT = [(-1.2, .0), (-1.2, .640), (-.76, .600), (-.60, .520), (-.42, .515), (-.345, .505), (-.30, .0)]
TAIL_CUT = [(3.00, .0), (3.03, .520), (3.14, .640), (3.6, .640), (3.6, .0)]
REGIONS = [('Door_Right', 'xz', DOOR, lambda c: c.y > .62), ('Door_Left', 'xz', DOOR, lambda c: c.y < -.62), ('Hood', 'xy', HOOD, lambda c: c.z > .50 and c.x < .1),
           ('FrontBumper', 'xz', NOSE_CUT, lambda c: c.x < -.28), ('RearBumper', 'xz', TAIL_CUT, lambda c: c.x > 2.95), ('Fenders', 'xz', [(-1.2, .0), (-1.2, 1.0), (.05, 1.0), (.18, .775), (.462, .800), (.386, .700), (.364, .600), (.42, .30), (.42, .0)], lambda c: c.x < .5 and (c.z < .80 or c.x < .1) and abs(c.y) > .45)]


def rule(o, m, a, b):
    c = (a + b) / 2; x, y, z = c; side = 'Right' if y > 0 else 'Left'; M = MAT.get(m, 'BlackPlastic'); wide = a[1] < 0 < b[1]
    if o == 'badges' or o.startswith(('tyres', 'brake')): return None
    if m == 'lights': return ('Fenders|LedAmber' if x > -.4 else 'Headlights|LampDark' if z > .58 else 'Headlights|LedWhite') if x < 1 else 'RearBumper|BlackGloss' if z < .4 else 'Taillights|LedRed'
    if o == 'side_mirrors': return f'Door_{side}|{M}'
    if o == 'wipers': return 'Body|BlackPlastic'
    if o == 'spoiler': return ('RearWing|' if z > .6 and b[1] - a[1] > 1 else 'Exhaust|' if m == 'silver' else 'RearBumper|') + ('Titanium' if m == 'silver' else M)
    if o == 'windows':
        M = 'BlackGloss' if m != 'glass' else 'Glass'
        if m == 'glass' and x > 1.65 and not wide and c[2] < 1.02: M = 'GlassDark'
        return ('Trunk|' if x > 1.65 else 'Body|' if wide or abs(y) < .5 else f'Door_{side}|') + M
    if o == 'interior': return 'Dashboard|GaugeFace'
    if o == 'interior.001':
        if m == 'mirror': return 'Interior|Mirror'
        if a[0] > .74 and b[0] < 1.6 and b[1] - a[1] < .6 and .05 < abs(y) < .6: return 'Seats|' + ('Alcantara' if z > .4 else 'Leather')
        return 'Interior|' + ('Leather' if len(str(m)) else M)
    if m == 'silver' and x > 3 and b[0] - a[0] < .012: return 'Exhaust|Gap'      # bore of the tail pipe
    if m == 'silver' and x > 3: return 'Exhaust|Titanium'
    if m in ('black_metallic', 'mesh') and x > 3: return 'RearBumper|' + ('Grille' if m == 'mesh' else 'BlackGloss')
    if m == 'mesh': return 'FrontBumper|Grille' if x < 1 else 'Body|Grille'
    if m == 'carbon_fibre' and x > 2.9: return 'RearBumper|Carbon'
    if m == 'carbon_fibre' and b[0] < -.2: return 'FrontBumper|Carbon'
    if wide and 2.4 < x < 3.1 and m == 'black_metallic': return 'Trunk|Carbon'
    return 'Body|' + M


def car(step=.012, hi=True, only=None):
    P = {}; put = lambda n, *o: P.setdefault(n, []).extend(o); objs = {}; bl.SPEC['Paint'] = PAINT; C = sys.modules[__name__]
    S = imported.parse(OBJ, licensed.frame(OBJ, (lambda n: n == 'tyres|tyres', lambda n: n == 'tyres.001|tyres'), WB, .83)); T = imported.tree(S); shell = {'body': S.pop('body')}
    ext = licensed.sort(S, rule, 2, scene=T); sh = licensed.sort(shell, rule, 2, 40, scene=T, fine=('lights', 'silver'))
    for n, L in sh.items():
        if n != 'Body': ext.setdefault(n, []).extend(L); continue
        for o in L:
            for p, q in licensed.cut(o, REGIONS).items(): ext.setdefault('Body' if p == 'Seal' else p, []).extend(q)
    for n, L in ext.items(): put(n, *L)
    licensed.linings(put, ext, hi, (('Hood', 'BlackSatin', .010), ('Fenders', 'BlackPlastic', .012), ('FrontBumper', 'BlackPlastic', .012), ('RearBumper', 'BlackPlastic', .012), ('Door_Left', 'BlackSatin', .012), ('Door_Right', 'BlackSatin', .012), ('Body', 'BlackSatin', .012)))
    licensed.corners(objs, S, 'double5', (FRONT, REAR), ('245/35 ZR19', '305/30 ZR20'), hi)
    k = licensed.Rig(C, hi); E = (2.10, 0, .36); k.running_gear(mech.v_engine(8, E, 90, hi, 'BlackSatin', True), mech.gearbox((2.46, 0, .345), .56, .160, .10, 1, hi, 'SSG 7'), .64, .72, drive='rear')
    k.exhaust([(1.90 + i * .11, .30, .44) for i in range(4)], (2.44, .42, .42), [(2.70, .38, .60)], (2.98, .30, .66), [(.30, .66, 3.38)], .036, (.12, .24, .10)); k.tub(.46, 1.62, .74, .38, (.62, .76), 'Carbon', (.70, .84), tank=(1.62, .30))
    for x, y, z, r in ((-.575, .690, .592, .026), (-.500, .775, .612, .028)): k.projector(x, y, z, r, (.62, .30))
    for n, v in k.parts.items(): put(n, *v)
    mid = (WB / 2, 0, .4); return objs | {n: bl.join(n, v, PIVOT.get(n) or mid) for n, v in P.items()}
