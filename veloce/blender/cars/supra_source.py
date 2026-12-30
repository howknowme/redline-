"""Licensed exterior of the JZA80 (see source/toyota-supra-jza80/LICENSE.txt), brought to factory dimensions and cut into parts."""
import os, numpy as np
from lib import imported
SRC = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'source', 'toyota-supra-jza80')
WB, R = 2.550, .3215                      # wheelbase and tyre radius, metres
XF, SY, SZ = 1.280, 1.017, 1.029          # source front axle, width and height corrections (4520 x 1810 x 1275 mm)


def frame(c, name=''):
    """Source: nose +X, left +Y. Ours: front axle at x = 0, nose at -X, right side +Y."""
    x = XF - c[:, 0]; d = np.clip(x - WB, 0, None); x = x + .085 * (d / .94)**1.6; f = np.clip(-x, 0, None); x = x + .006 * (f / .93)**1.6
    return np.stack([x, -c[:, 1] * SY, c[:, 2] * SZ], 1)


def load(): return imported.load(os.path.join(SRC, 'car.obj.gz'), frame)


# panels('paint') labels come out in source order, one run of ids per pressed part
RUNS = [('Body', 71530, 71620), ('Trunk', 71621, 71633), ('RearWing', 71634, 71635), ('Body', 71636, 71709), ('FrontBumper', 71710, 71743), ('Hood', 71744, 71750), ('Door_Left', 71751, 71804), ('RearBumper', 71805, 71825), ('Door_Right', 71826, 71900)]
FENDERS = (71545, 71549, 71589, 71594); FUEL_LID = 71621


def classify(m, a, b):
    """(part, material) for one connected component from its source material and bounds; None drops it (rebuilt in detail elsewhere)."""
    c = (a + b) / 2; x, y, z = c; side = 'Door_Right' if y > 0 else 'Door_Left'; w = b - a; wide = a[1] < 0 < b[1]
    if m == 'Body_AO' and x > 3: return None                                              # maker's emblem and model script on the hatch: no rights, left out
    if m == 'Body_AO': return side, 'Chrome'
    if m == 'Light-Detail':
        if x < -.55 and z > .55: return 'Headlights', 'LampAtlas'
        if x < 0: return 'FrontBumper', 'LampAtlas'
        return ('RearBumper' if z < .65 else 'Taillights' if z < .9 else 'Trunk'), 'LampAtlas'
    if m == 'Lights': return ('Headlights' if z > .5 else 'FrontBumper', 'LampGlass') if x < 0 else ('Taillights', 'LampGlass')
    if m == 'Window_Glass_-_White': return 'Headlights', 'Lens'
    if m == 'Window_Glass-Rear': return 'Taillights', 'TailGlass'
    if m in ('Window_Glass', 'Window_Glass_not_transparent'): return ('Body' if x < .95 or 1.95 < x < 2.3 else 'Trunk' if x > 2.3 else side), ('Glass' if m == 'Window_Glass' else 'Frit')
    if m == 'Metal_-_Black':
        if x < 0: return 'Headlights', ('LampDark' if w[0] > .1 else 'BlackGloss')
        if .62 < x < .75 and abs(y) > .74 and z < .8: return 'Body', 'Steel'
        if 1.84 < x < 1.92: return side, 'Steel'
        return None
    if m == 'Metal_-_Chrome':
        if x < -.55 and z > .55 and not (abs(y) < .05): return 'Headlights', 'Reflector'
        if abs(y) < .01 and x < -.7 and z > .6: return None                      # maker's emblem: no rights, left out
        if x < -.4: return 'Chassis', 'Aluminium'
        if x > 3.1: return ('Body' if z > .8 else 'RearBumper'), 'Chrome'
        return None
    if m == 'Mirror': return (side, 'Mirror') if abs(y) > .5 else None
    if m == 'Exhaust': return ('Exhaust', 'Steel') if a[2] < .15 else ('Chassis', 'Underbody') if w[0] > .3 else ('RearBumper', 'Steel')
    if m == 'Plastic_-_Matte_-_Black':
        if x < -.5: return ('Headlights', 'BlackPlastic') if a[2] > .5 else ('FrontBumper', 'BlackPlastic')
        if x < .42 and z > .8: return 'Hood', 'BlackPlastic'
        if x < .75 and z > .8: return 'Body', 'BlackPlastic'
        if abs(y) > .8 and w[0] > 1.5: return 'Body', 'BlackPlastic'
        if abs(y) > .75 and x > 2.6: return 'RearBumper', 'BlackPlastic'
        if x > 3.3: return ('Taillights' if z > .7 else 'RearBumper'), 'BlackPlastic'
        if x > 2.2 and z > .94: return 'Trunk', 'BlackPlastic'
        return None
    if m == 'Rubber':
        if x > 3.2: return ('Taillights' if z < .9 else 'Trunk'), 'Seal'
        if x > 2.4 and wide: return 'Trunk', 'Seal'
        if abs(y) > .8 and w[0] < .1: return side, 'Seal'
        if w[0] > 1.1 and abs(y) > .75: return side, 'Seal'
        return 'Body', 'Seal'
    if m == 'Step': return 'Body', 'BlackPlastic'
    if m == 'Structure': return ('Chassis', 'Underbody') if w[0] > 3 else ('Taillights', 'BlackPlastic') if x > 3.3 else None
    return None


def exterior(levels=1):
    """{part: object} of the refined licensed exterior."""
    s = load()['body']; names, slot = [], np.full(len(s.G), -1)
    def put(f, n): 
        if n not in names: names.append(n)
        slot[f] = names.index(n)
    lab = s.panels('paint')
    for i in np.unique(lab[lab >= 0]):
        p = 'Fenders' if i in FENDERS else 'Body' if i == FUEL_LID else next(n for n, a, b in RUNS if a <= i <= b); put(lab == i, p + '|Paint')
    l = s.groups(s.mi[s.a] == s.mi[s.b]); order = np.argsort(l, kind='stable'); cut = np.nonzero(np.diff(l[order]))[0] + 1
    for f in np.split(order, cut):
        m = s.mats[s.mi[f[0]]]
        if m == 'paint': continue
        r = classify(m, *s.box(f))
        if r: put(f, '|'.join(r))
    return imported.refine(s, slot, names, levels)
