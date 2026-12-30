"""Toyota Supra RZ (JZA80), second generation of the model: licensed exterior and rims, everything under the skin modelled here."""
import bpy, bmesh, math
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
from lib import bl, mech, jz, wheels, tyre, cockpit, imported
from lib.mech import Tr, Rx, Ry, Rz
from lib.surf import rounded, smooth_closed
from cars import supra_source as src

ID = 'toyota-supra-mk4'; WB = src.WB; NOSE, TAIL, WIDTH = -.929, 3.581, .905
FRONT = dict(x=0, z=.3205, R=.3205, rw=.2235, W=.235, track=.758, disc=.1615)
REAR = dict(x=WB, z=.3205, R=.3205, rw=.2235, W=.255, track=.745, disc=.162)
E = (.05, 0, .345)                                    # engine datum
PIVOT = dict(Hood=(.50, 0, .87), Door_Left=(.70, -.86, .55), Door_Right=(.70, .86, .55), Trunk=(2.16, 0, 1.18), RearWing=(3.33, 0, .90), Engine=(.06, 0, .335), Transmission=(.7, 0, .32), Steering_Wheel=(1.135, .365, .765))
WHEELS = ['five', 'mesh', 'blade10']; EYE = (1.545, .365, 1.07); PAINT = ((.0055, .030, .30), .30, .24, dict(coat=1, coat_r=.03, flake=.14))


def bvh(*obs):
    b = bmesh.new()
    for o in obs: b.from_mesh(o.data)
    t = BVHTree.FromBMesh(b); b.free(); return t


def body_frame(P, body, hood, hi):
    """Body-in-white behind the skins: sills, pillars, roof bows, tunnel, rear floor, longerons, towers, crash beams."""
    out = []; sq = lambda a, b, r=.006: rounded([(-a, -b), (a, -b), (a, b), (-a, b)], r, 4); add = out.append; T = bvh(body)
    up = lambda x, y, d=.020: next((h[0].z - d for h in [T.ray_cast(Vector((x, y, .95)), Vector((0, 0, 1)), 1)] if h[0]), 1.15)
    for s in (1, -1):
        add(bl.sweep('Sill', bl.spline([(.58, s * .69, .275), (1.0, s * .725, .270), (1.7, s * .730, .270), (2.12, s * .705, .285)], 8), sq(.055, .065, .014), 'BodyShade')); add(bl.sweep('A_Post', bl.spline([(.62, s * .70, .22), (.625, s * .72, .50), (.64, s * .70, .84)], 7), sq(.045, .035, .010), 'BodyShade', up=(1, 0, 0)))
        add(bl.sweep('B_Post', bl.spline([(1.98, s * .74, .24), (1.99, s * .745, .55), (2.01, s * .710, .82)], 7), sq(.040, .050, .010), 'BodyShade', up=(1, 0, 0))); add(bl.sweep('Rear_Rail', bl.spline([(1.95, s * .52, .30), (2.30, s * .47, .40), (2.75, s * .47, .44), (3.36, s * .47, .42)], 8), sq(.034, .045, .008), 'BodyShade'))
        add(bl.loft('Rear_Tower', [[Vector((WB + .02 + r * math.cos(a), s * (.455 + dy) + r * .9 * math.sin(a), z)) for a in (2 * math.pi * i / 28 for i in range(28))] for r, z, dy in ((.150, .42, .03), (.130, .62, .01), (.105, .690, 0), (.090, .700, 0))], 'BodyShade', 0)); bl.shade(out[-1], 40)
        add(bl.loft('Crash_Box', [[Vector((x, s * (.40 + a * k), .365 + b * k)) for a, b in sq(.045, .055, .010)] for x, k in ((-.62, 1.1), (-.66, 1), (-.75, .92), (-.78, 1.05))], 'BodyShade', 0))
    add(bl.sweep('Bumper_Beam', bl.spline([(-.62, -.60, .40), (-.76, -.42, .40), (-.80, 0, .40), (-.76, .42, .40), (-.62, .60, .40)], 8), sq(.020, .045, .008), 'Aluminium')); add(bl.sweep('Rear_Beam', bl.spline([(3.30, -.66, .47), (3.42, -.42, .47), (3.45, 0, .47), (3.42, .42, .47), (3.30, .66, .47)], 8), sq(.020, .050, .008), 'Aluminium'))
    for x in (1.27, 1.52, 1.78, 2.04): add(bl.sweep('Roof_Bow', [(x, y, up(x, y, .022)) for y in np.linspace(-.44, .44, 15)], sq(.022, .004, .002), 'BodyShade'))
    add(bl.sweep('Cowl_Beam', bl.spline([(.63, -.68, .80), (.60, -.3, .84), (.60, .3, .84), (.63, .68, .80)], 8), bl.circ(.030, 16), 'BodyShade')); add(bl.sweep('Rear_Cross', [(2.18, -.60, .36), (2.18, .60, .36)], sq(.035, .045, .008), 'BodyShade')); add(bl.box('Fuel_Tank', (.34, .84, .17), (2.98, -.05, .52), 'BlackSatin', .040, seg=5))
    add(cockpit.patch('Rear_Floor', np.array([[(x, y, .60 + .09 * min(1, max(0, (2.62 - abs(x - 2.62)) - 2.42) / .15) * (1 - (y / .6)**4) + .02 * math.sin(y * 40) * (abs(y) < .4)) for y in np.linspace(-.60, .60, 41)] for x in np.linspace(2.36, 3.38, 34)]), 'BodyShade', thick=.004)); return out


def follow(tree, pts, off, d=(0, 0, -1)):
    """Path under a skin: xy points projected on it, moved inwards by off."""
    out = []
    for x, y in bl.spline([Vector((*p, 0)) for p in pts], 8) if False else [(p.x, p.y) for p in bl.spline([Vector((*p, 0)) for p in pts], 8)]:
        h = tree.ray_cast(Vector((x, y, 2)), Vector(d), 3)
        if h[0]: out.append(h[0] - h[1] * off)
    return out


def plate(T, y=0, z=.592):
    """Japanese-size plate with a neutral legend, set square to the bumper recess."""
    h = [T.ray_cast(Vector((6, y + dy, z + dz)), Vector((-1, 0, 0)), 5)[0] for dy, dz in ((0, .05), (0, -.05))]; a = math.atan2(h[0].x - h[1].x, .10); M = Tr(max(h[0].x, h[1].x) + .012, y, z) @ Ry(a); out = [bl.box('Plate', (.004, .330, .165), (0, 0, 0), 'PlateWhite', .003), bl.box('Plate_Frame', (.006, .338, .173), (-.003, 0, 0), 'BlackSatin', .003)]
    for o in out: o.matrix_basis = M @ o.matrix_basis
    F = Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1))); out += [bl.text('Plate_Text', 'JZA 80', .078, .0012, 'PlateInk', M @ Tr(.002, 0, -.040) @ F), bl.text('Plate_Text', 'VELOCE', .026, .0012, 'PlateInk', M @ Tr(.002, 0, .048) @ F)]
    for s in (1, -1): q = bl.cyl('Plate_Bolt', .006, .004, (.003, s * .105, .060), 'Zinc', 'x', 16, bev=.001); q.matrix_basis = M @ q.matrix_basis; out.append(q)
    return out


def bulbs():
    """Light sources behind the licensed lenses; the site switches them by material name."""
    H, T = [], []
    for s in (1, -1):
        for x, y, z, r in ((-.6475, .4175, .617, .034), (-.6535, .5375, .616, .018), (-.5915, .635, .6085, .016)): o = bl.lathe('Bulb', [(0, .004), (r * .5, .0034), (r, 0), (r * .9, -.004), (0, -.004)], 'LedWhite', 32); o.matrix_basis = Tr(x, s * y, z) @ bl.axis_mat((-1, 0, 0)); H.append(o)
        for x, y, z in ((3.374, .467, .800), (3.399, .356, .801), (3.340, .570, .797)): o = bl.lathe('Tail_Bulb', [(0, .003), (.010, .002), (.013, -.002), (0, -.002)], 'LedRed', 24); o.matrix_basis = Tr(x, s * y, z) @ bl.axis_mat((1, .1 * s, .15)); T.append(o)
    return H, T


GROUPS = ('skin', 'power', 'cabin', 'wheels')          # independent stages, may be built in parallel processes


def car(step=.012, hi=True, only=GROUPS):
    P = {}; put = lambda n, *o: P.setdefault(n, []).extend(o); objs = {}; bl.SPEC['Paint'] = PAINT
    if 'skin' in only or 'cabin' in only: skin(put, hi, 'skin' in only, 'cabin' in only)
    if 'power' in only: power(put, hi)
    if 'wheels' in only: objs = rolling(hi)
    mid = (WB / 2, 0, .4); objs |= {n: bl.join(n, v, PIVOT.get(n) or mid) for n, v in P.items()}; return objs


def skin(put, hi, shell=True, cab=True):
    ext = src.exterior(1)
    if shell: panels(put, ext, hi)
    if cab: cabin(put, ext, hi)
    if not shell: [bpy.data.objects.remove(o) for o in ext.values()]


def panels(put, ext, hi):
    # the source carries one flat sheet under the bonnet: the real bay replaces it
    b = bmesh.new(); b.from_mesh(ext['Chassis'].data); bmesh.ops.delete(b, geom=[f for f in b.faces if f.calc_center_median().x < .75 and f.calc_center_median().z > .56 and abs(f.normal.z) > .45 and abs(f.calc_center_median().y) < .84], context='FACES'); b.to_mesh(ext['Chassis'].data); b.free()
    T = bvh(*ext.values()); print('hidden flanges', [imported.drop_hidden(ext[n], T) for n in ('RearBumper', 'FrontBumper')])
    for n, o in ext.items(): put(n, o)
    h, t = bulbs(); put('Headlights', *h); put('Taillights', *t)
    # inner skins, hood frame, latch
    for n, m, off in (('Hood', 'BodyShade', .009), ('Trunk', 'BodyShade', .009), ('Fenders', 'BodyShade', .010), ('FrontBumper', 'BlackPlastic', .010), ('RearBumper', 'BlackPlastic', .010), ('Door_Left', 'BlackSatin', .012), ('Door_Right', 'BlackSatin', .012)): put(n, imported.lining(ext[n], off, m, .5 if hi else .25))
    put('Body', imported.lining(ext['Body'], .010, 'LeatherSoft', .5 if hi else .25, lambda c: c.z > .84 and .72 < c.x < 2.9)); put('RearBumper', *plate(bvh(ext['RearBumper'], ext['Trunk'])))
    H = bvh(ext['Hood']); rib = [(-.020, -.004), (.020, -.004), (.014, .007), (-.014, .007)]
    for s in (1, -1):
        for p in ([(-.60, s * .10), (-.55, s * .36), (-.30, s * .50), (.05, s * .57), (.36, s * .60)], [(-.55, s * .06), (-.15, s * .24), (.36, s * .52)], [(.36, s * .02), (-.15, s * .24), (-.45, s * .42)]):
            q = follow(H, p, .012)
            if len(q) > 3: put('Hood', bl.sweep('Hood_Frame', q, rib, 'BodyShade'))
    put('Chassis', *body_frame(None, ext['Body'], ext['Hood'], hi))


def power(put, hi):
    """Engine bay, drivetrain, exhaust, suspension."""
    put('Engine', *jz.engine(E, hi)); [put(n, *o) for n, o in jz.bay(E, hi).items()]; put('Transmission', *jz.drivetrain(E, WB, REAR['z'], REAR['track'], hi))
    put('Exhaust', *jz.exhaust_line((.48, .15, .255), (2.03, 0, .176)))
    # suspension and brakes
    for s in (1, -1):
        for x, d, f in ((0, FRONT, True), (WB, REAR, False)): put('Suspension', *mech.corner(x, s, d['z'], d['track'], f, .69 if f else .69, .34 if f else .33), bl.cyl('Hub', .046, .150, (x, s * (d['track'] - .045), d['z']), 'Steel', 'y', 36, bev=.004))
    put('Suspension', *mech.subframe(0, 0, .215, .34, .36), *mech.subframe(WB, 0, .225, .335, .42), *mech.antiroll(-.02, .27, .58, -.20), *mech.antiroll(WB + .02, .27, .56, .26), *mech.steering_rack(.13, .235, .32)); put('Suspension', bl.tube('Steer_Shaft', [(.13, .22, .24), (.30, .34, .36), (.60, .365, .55)], .010, 'Steel', 12, 4))


def cabin(put, ext, hi):
    T = bvh(ext['Body']); roof = lambda x, y: next((h[0].z - .026 for h in [T.ray_cast(Vector((x, y, .98)), Vector((0, 0, 1)), 1)] if h[0]), 1.19); put('Dashboard', *cockpit.dash(hi)); put('Interior', *cockpit.console(hi), *cockpit.trim(hi, roof)); [put('Seats', *cockpit.seat(1.56, y, .205, hi)) for y in (.365, -.365)]; put('Steering_Wheel', *cockpit.wheel((1.135, .365, .765)))
    for s, n in ((1, 'Door_Right'), (-1, 'Door_Left')):
        D = bvh(ext[n])
        def plane(x, z):
            h = D.ray_cast(Vector((x, 0, z)), Vector((0, s, 0)), 1.2); return min(abs(h[0].y) if h[0] else .80, .80)
        X = np.linspace(.76, 1.86, 14); Z = np.linspace(.345, .855, 9); G = np.array([[plane(x, z) for z in Z] for x in X]); G = np.minimum(np.median(G, 0)[None] + .02, G); from scipy.interpolate import RectBivariateSpline as RB; f = RB(X, Z, G, kx=2, ky=2, s=.01); put(n, *cockpit.door_card(s, lambda x, z: float(f(x, z)[0, 0]) - .006, hi))


def rolling(hi):
    W = src.load(); objs = {}
    for ax, d, f in (('F', FRONT, True), ('R', REAR, False)):
        ty = tyre.tyre(d['R'], d['rw'], d['W'], hi, size='235/45 ZR17' if f else '255/40 ZR17'); di, ca = wheels.brake(d['disc'], .030, 0 if f else math.pi, f, hi, drilled=False)
        for s, sn in ((1, 'R'), (-1, 'L')):
            M = Tr(d['x'], d['track'] * s, d['z']) @ Rx(-math.pi / 2 if s > 0 else math.pi / 2); piv = (d['x'], d['track'] * s, d['z'])
            for o, n in ((ty, 'Tyre_'), (di, 'Disc_'), (ca, 'Caliper_')): q = bl.dup(o, n + ax + sn, M); bl.apply(q); bl.pivot(q, piv); objs[q.name] = q
            w = W['wheel_' + ax + sn]; k = w.mats.index('material'); r = imported.refine(w, np.where(w.mi == k, 0, -1), ['Rim|Rim'], 1 if hi else 0)['Rim']; r.name = 'Rim_' + ax + sn; val = bl.cyl('Valve', .0040, .026, (d['x'] + .176, s * (d['track'] + .105), d['z']), 'Hose', (-.35, s, 0), 14, bev=.001); cc = np.array([v.co[:] for v in r.data.vertices]); mx = (cc.min(0) + cc.max(0)) / 2; near = np.abs(cc[(np.hypot(cc[:, 0] - mx[0], cc[:, 2] - mx[2]) < .050)][:, 1]).max(); cap = bl.lathe('Centre_Cap', [(0, .0050), (.020, .0044), (.032, .0026), (.0375, .0002), (.0375, -.006), (0, -.006)], 'Rim', 64); cap.matrix_basis = Tr(mx[0], s * near, mx[2]) @ bl.axis_mat((0, s, 0)); r = bl.join('Rim_' + ax + sn, [r, val, cap]); c = np.array([v.co[:] for v in r.data.vertices]); mid = (c.min(0) + c.max(0)) / 2; r.data.transform(Matrix.Translation((d['x'] - mid[0], 0, d['z'] - mid[2]))); bl.pivot(r, piv); objs[r.name] = r
        for o in (ty, di, ca): bpy.data.objects.remove(o)
    return objs
