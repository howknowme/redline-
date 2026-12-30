"""Porsche 911 GT3 RS (991.2). The shell is the 911 Carrera 4S by Karol Miklas (CC BY-SA 4.0, source/porsche-911/LICENSE.txt, share-alike);
wing, lip, skirts, louvres, NACA ducts, side intakes, central exhaust, wheels, cabin and running gear are ours, so this model stays CC BY-SA 4.0."""
import os, sys, math
import numpy as np, bpy, bmesh
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
from lib import bl, cabin, imported, licensed
from lib.surf import rounded, smooth_closed
from lib.licensed import SRC
from cars import porsche_911_gt3rs as old          # flat-six, exhaust manifolds, tub: same layout in both generations
WB = 2.456
FRONT = dict(x=0, z=.343, R=.343, rw=.254, W=.262, track=.794, disc=.205); REAR = dict(x=WB, z=.357, R=.357, rw=.2667, W=.322, track=.772, disc=.195)
OBJ = os.path.join(SRC, 'porsche-911', 'car.obj.gz'); WHEELS = ['y5', 'mesh', 'blade10']; EYE = (1.40, .365, 1.06)
PIVOT = dict(Hood=(-.70, 0, .66), Door_Left=(.56, -.88, .55), Door_Right=(.56, .88, .55), Trunk=(2.93, 0, .98), RearWing=(3.12, 0, .92), Engine=(2.835, 0, .395), Transmission=(2.30, 0, .37), Steering_Wheel=(.945, -.365, .765))
MAT = {'paint': 'Paint', 'plastic': 'BlackPlastic', 'silver': 'BlackSatin', 'window': 'Glass', 'full_black': 'BlackPlastic', 'glass': 'LampGlass'}
Ry = lambda y: Matrix.Translation((0, y, 0)) @ Matrix.Rotation(math.pi / 2, 4, 'X')          # drawings in x-z, extruded along y


def xf(c):
    """Source metres -> car frame. The source wheelbase is 2.4 % long and the tail 6 cm short: both are corrected along smooth ramps."""
    s = lambda t: (lambda t: t - np.sin(2 * np.pi * t) / (2 * np.pi))(np.clip(t, 0, 1)); u = (1.2735 - c[:, 2]) * 1.03
    return np.stack([u - .061 * s((u - .42) / 1.68) + .12 * s((u - 2.88) / 1.2), -(c[:, 0] + .015) * 1.04, (c[:, 1] + .63) * 1.04 + .012], 1)


def take(s, f): return imported.Source.raw(s.W, s.G[f], s.uv[f].reshape(-1, 2), np.arange(len(f) * 3).reshape(-1, 3), s.mats, s.mi[f])


def panels(S):
    """The author welded hood, bumper, fender and door through their shut-line walls: take them apart again."""
    s = S.pop('boot.008'); lab = s.panels('paint', 18)
    for i in np.unique(lab):
        f = np.nonzero(lab == i)[0]; a, b = s.box(f); c = (a + b) / 2; n = 'Side'
        if b[0] < 0: n = 'FrontBumper'
        elif c[0] < .1 and b[1] - a[1] > 1.2: n = 'Hood'
        elif c[0] < .3 and a[2] < .5: n = 'Fenders'
        elif a[2] > 1.1: n = 'Body'
        elif a[0] > 2.8: n = 'Slat'
        elif c[0] < .8 and b[1] - a[1] > 1.2: n = 'Cowl'
        S[f'P_{n}_{i}'] = take(s, f)


def rule(o, m, a, b):
    c = (a + b) / 2; x, y, z = c; side = 'Right' if y > 0 else 'Left'; M = MAT.get(m, 'BlackPlastic')
    if o.startswith('P_'):
        n = o.split('_')[1]; return {'Side': f'Door_{side}|Paint', 'Slat': 'Trunk|BlackPlastic', 'Cowl': 'Body|BlackPlastic'}.get(n, n + '|Paint')
    if o in ('Plane', 'boot', 'window_rear.001', 'Cube.002', 'boot.007', 'Plane.002', 'Plane.003', 'Plane.004', 'Plane.005', 'Plane.006') or o.startswith('Cylinder') or m == 'coat': return None   # ground, badges and crest, plates, clear-coat duplicate
    if o == 'underbody': return 'Body|Underbody' if (b - a)[2] > .45 and (b - a)[0] > .6 else None
    if o == 'boot.001': return 'RearBumper|Paint'
    if o == 'boot.005': return 'Fenders|Paint'
    if o == 'boot.002': return 'Trunk|Paint' if abs(y) < .1 else 'Body|Paint'
    if o == 'boot.009' and x > 3: return None                                                                                        # Carrera tail pipes
    if o == 'boot.004': return f'Door_{side}|Glass' if x < 1.5 else 'Body|Glass'
    if o.startswith('bumper_front.004'): return 'Headlights|' + {'lights': 'LedWhite', 'plastic': 'LampDark', 'silver': 'Reflector'}[m]
    if o.startswith('bumper_front.001'): return 'FrontBumper|' + {'lights': 'LedWhite', 'plastic': 'LampDark', 'silver': 'Reflector'}[m]
    if o == 'bumper_front.007': return 'Headlights|LampGlass'
    if o == 'bumper_front.003': return 'FrontBumper|' + ('LampGlass' if m == 'glass' else 'BlackPlastic')
    if o == 'bumper_front.009': return 'FrontBumper|LedAmber'
    if o == 'Plane.001': return 'RearBumper|Red' if z < .5 else 'RearBumper|BlackGloss' if z > .755 else 'Taillights|LampGlass'
    if o == 'boot.003': return 'RearBumper|Paint'
    if o == 'boot.010' and b[2] < .23: return None                                                                                 # replaced by the RS lip
    if o == 'boot.010': return f'Door_{side}|BlackPlastic' if .5 < x < 1.5 else ('FrontBumper|' if x < 0 else 'RearBumper|') + 'BlackPlastic'
    return 'Body|' + M


RING = [(100, 757), (112, 735), (150, 672), (185, 650), (400, 666), (560, 690), (598, 700), (604, 740), (590, 748), (400, 750), (250, 753)]; BAR = [(140, 697), (300, 699), (450, 704), (588, 710)]   # traced on the author's lamp texture, 800 px


def lamps(s):
    """Rear lamp internals: the light ring, the white bar and the red bowl are laid out in the lens' own uv space."""
    out = []; lab = licensed.components(s)
    for i in range(lab.max() + 1):
        f = np.nonzero(lab == i)[0]; a, b = s.box(f)
        if a[2] < .5 or a[2] > .755: continue
        U = s.uv[f]; X = s.W[s.G[f]]; out_ = np.sign((a + b)[1]); ok = s.N[f][:, 1] * out_ + s.N[f][:, 0] > .3; U, X, N = U[ok], X[ok], s.N[f][ok]; v0 = U[..., 1].min(); flip = v0 < .3   # obj v runs up
        def at(px, d):
            q = np.array([px[0] / 800, 1 - px[1] / 800 if flip else px[1] / 800]); A, B, C_ = U[:, 0], U[:, 1], U[:, 2]; D = (B[:, 0] - A[:, 0]) * (C_[:, 1] - A[:, 1]) - (C_[:, 0] - A[:, 0]) * (B[:, 1] - A[:, 1]); D = np.where(abs(D) < 1e-12, 1e-12, D)
            u = ((q[0] - A[:, 0]) * (C_[:, 1] - A[:, 1]) - (C_[:, 0] - A[:, 0]) * (q[1] - A[:, 1])) / D; v = ((B[:, 0] - A[:, 0]) * (q[1] - A[:, 1]) - (q[0] - A[:, 0]) * (B[:, 1] - A[:, 1])) / D; k = np.argmin(np.maximum.reduce([-u, -v, u + v - 1])); return Vector(X[k, 0] + (X[k, 1] - X[k, 0]) * u[k] + (X[k, 2] - X[k, 0]) * v[k] - N[k] * d)
        ring = bl.spline([at(p, .008) for p in RING], 5, True); out.append(bl.sweep('Light_Ring', ring, bl.circ(.0036, 8), 'LedRed', closed=True)); out.append(bl.sweep('Light_Bar', bl.spline([at(p, .008) for p in BAR], 5), [(-.004, -.006), (.004, -.006), (.004, .006), (-.004, .006)], 'Reflector'))
        for k in range(3): out.append(bl.tube('Marker', [at((640 + 30 * k, 703 + 5 * k), .007), at((643 + 30 * k, 738 + 2 * k), .007)], .0030, 'LedRed', 8, 2))
        me = bpy.data.meshes.new('Bowl'); V, inv = np.unique(np.round(X.reshape(-1, 3), 5), axis=0, return_inverse=True); vn = np.zeros_like(V); np.add.at(vn, inv.ravel(), np.repeat(N, 3, 0)); vn /= np.linalg.norm(vn, axis=1)[:, None]; me.from_pydata((V - vn * .014).tolist(), [], inv.reshape(-1, 3).tolist()); me.materials.append(bl.mat('TailGlass')); o = bl.link(bpy.data.objects.new('Bowl', me)); out.append(imported.lining(o, .008, 'LampDark', 1)); bl.shade(o); out.append(o)
    return out


def tree(objs):
    V, F = [], []
    for o in objs: k = len(V); V += [v.co.copy() for v in o.data.vertices]; F += [[k + i for i in p.vertices] for p in o.data.polygons]
    return BVHTree.FromPolygons(V, F)


def hit(T, view, a, b, s=1):
    p, n, _, _ = T.ray_cast(*{'xy': (Vector((a, b * s, 2)), Vector((0, 0, -1))), 'xz': (Vector((a, 2 * s, b)), Vector((0, -s, 0))), 'yz': (Vector((-3 * s, a, b)), Vector((s, 0, 0)))}[view]); return p, n


def inset(o, view, poly, depth, sides, blades=(), mat='BlackPlastic'):
    """Real opening pressed into a panel: the cut-out drops to a bed, a collar closes the wall, blades span it. Returns (panel, additions)."""
    T = tree([o]); out = []; q = licensed.cut(o, [('Bed', view, poly, lambda c: any(c.y * s > .02 for s in sides))], gap=.0012, seal_depth=.004); base = q['Body'][0]; bed = q['Bed'][0]; bm = bmesh.new(); bm.from_mesh(bed.data); bm.normal_update()
    for v, n in [(v, v.normal.copy()) for v in bm.verts]: v.co -= n * depth(v.co)
    bm.to_mesh(bed.data); bm.free(); bed.data.materials.clear(); bed.data.materials.append(bl.mat(mat)); bed.data.polygons.foreach_set('material_index', np.zeros(len(bed.data.polygons), np.int32)); out.append(bed); P = np.array(poly)
    for s in sides:
        ring = [hit(T, view, *(r + (P.mean(0) - r) * .004), s) for r in P]; ring = [(p, n) for p, n in ring if p is not None]; k = len(ring); V = [tuple(p + n * .0005) for p, n in ring] + [tuple(p - n * (depth(p) + .002)) for p, n in ring]
        me = bpy.data.meshes.new('Collar'); f = [[i, (i + 1) % k, (i + 1) % k + k, i + k] for i in range(k)]; me.from_pydata(V, [], f + [x[::-1] for x in f]); me.materials.append(bl.mat(mat)); out.append(bl.link(bpy.data.objects.new('Collar', me)))
        for a, b in blades:   # each blade follows the original surface between two points of the opening
            L = [hit(T, view, *(np.array(a) + (np.array(b) - np.array(a)) * t), s) for t in np.linspace(0, 1, 12)]; L = [(p, n) for p, n in L if p is not None]
            if len(L) > 3: out.append(bl.sweep('Blade', [p - n * .010 for p, n in L], [(-.013, -.010), (-.011, -.012), (.013, .007), (.011, .009)], mat, up=tuple(L[len(L) // 2][1])))
    return base, out


def foil(ch, th, cam, n=14):
    up, lo = [], []
    for i in range(n + 1):
        t = (1 - math.cos(math.pi * i / n)) / 2; y = 5 * th * (.2969 * math.sqrt(t) - .126 * t - .3516 * t * t + .2843 * t**3 - .1036 * t**4); c = cam * 4 * t * (1 - t); up.append((t * ch, (y - c) * ch)); lo.append((t * ch, (-y - c) * ch))
    return up + lo[-2:0:-1]


def wing(lid):
    out = []; sec = foil(.335, .095, .050); cp, sp = math.cos(.13), math.sin(.13); X, Z = 3.075, 1.195
    out.append(bl.loft('Main_Plane', [[Vector((X + a * cp - b * sp, t * .855, Z + a * sp + b * cp)) for a, b in sec] for t in np.linspace(-1, 1, 21)], 'Paint', lv=0, caps=True)); bl.shade(out[-1], 50)
    out.append(bl.sweep('Gurney', [(X + .333 * cp, y, Z + .333 * sp + .006) for y in np.linspace(-.855, .855, 9)], [(-.002, -.006), (.002, -.006), (.002, .008), (-.002, .008)], 'Carbon'))
    ep = rounded([(3.050, 1.150, .03), (3.300, 1.105, .05), (3.420, 1.135, .03), (3.448, 1.300, .02), (3.300, 1.268, .10), (3.062, 1.222, .02)], .03, 8)
    for s in (1, -1):
        out.append(bl.extrude('End_Plate', ep, .009, 'Carbon', Ry(.859 * s), .003, seg=3)); y = .375 * s; z = hit(lid, 'xy', 3.10, abs(y), s)[0]; z = z.z if z else .88
        out.append(bl.extrude('Upright', rounded([(3.060, z - .008), (3.180, z - .038), (3.255, 1.16), (3.262, 1.196), (3.165, 1.180), (3.150, 1.15)], .014, 8), .011, 'BlackSatin', Ry(y), .003, seg=3))
        out.append(bl.box('Upright_Foot', (.200, .040, .010), (3.120, y, z - .018), 'BlackSatin', .004, (0, .22, 0)))
        for k in range(3): out.append(bl.cyl('Bolt', .006, .015, (3.165 + .045 * k, y, 1.165 + .007 * k), 'Steel', 'y', 12))
    return out


def aero(shell):
    """Lip, skirts and tail trim follow the licensed shell by ray casting."""
    F, R = [], []; T = tree([o for o in shell['FrontBumper'] if any(m.name.startswith('Paint') for m in o.data.materials)]); Q = []
    for y in np.linspace(-.84, .84, 57):   # lower edge of the painted bumper, then one smooth even curve through it
        h = [hit(T, 'yz', y, z)[0] for z in (.15, .17, .19, .21, .23, .25)]; h = [p for p in h if p is not None and p.x < -.40]
        if h: Q.append((y, h[0].x))
    Q = np.array(Q); k = np.polyfit(np.concatenate([Q[:, 0], -Q[:, 0]]), np.concatenate([Q[:, 1], Q[:, 1]]), 8); L = [Vector((np.polyval(k, y), y, 0)) for y in np.linspace(-.775, .775, 49)]
    F.append(bl.sweep('Front_Lip', [p + Vector((0, 0, .134)) for p in L], [(-.16, .008), (.004, .008), (.024, .003), (.025, -.001), (.006, -.004), (-.16, -.004)], 'BlackPlastic', angle=30)); F.append(bl.sweep('Lip_Wall', [p + Vector((0, 0, .165)) for p in L], [(-.040, -.026), (-.004, -.026), (-.012, .022), (-.040, .030)], 'BlackPlastic', angle=30))
    B = tree(shell['Body']); side = []
    for s in (1, -1):
        L = [hit(B, 'xz', x, .200, s)[0] for x in np.linspace(.47, 2.00, 24)]; L = [Vector((p.x, p.y, .150)) for p in L if p is not None and abs(p.y) > .6]; sec = [(-.05, .045), (.004, .040), (.020, .016), (.046, .003), (.046, -.006), (-.05, -.014)]
        if len(L) > 4: side.append(bl.sweep('Skirt', L, [(a * -s, b) for a, b in sec][::s], 'BlackPlastic', angle=30))
        R += [bl.extrude('Strake', rounded([(3.06, .190), (3.10, .165), (3.34, .178), (3.425, .215), (3.41, .275), (3.30, .27)], .012), .008, 'BlackPlastic', Ry(y * s), .002) for y in (.22, .32, .42)]
        M = Matrix.Translation((3.445, .062 * s, .262)) @ bl.axis_mat((1, 0, .02))
        for n, prof, m in (('Tip', [(.047, -.22), (.049, .060), (.051, .069), (.0545, .067), (.056, .054), (.056, -.20)], 'BlackGloss'), ('Tip_Core', [(0, -.03), (.046, -.03)], 'Gap')): t = bl.lathe(n, prof, m, 64, closed=n == 'Tip'); t.matrix_basis = M; R.append(t)
    return F, R, side


def car(step=.012, hi=True, only=None):
    P = {}; put = lambda n, *o: P.setdefault(n, []).extend(o); objs = {}; C = sys.modules[__name__]
    S = imported.parse(OBJ, xf); panels(S); glow = lamps(S['Plane.001']); s = S['Plane.001']; c = s.W[s.G].mean(1); S['Plane.001'] = take(s, np.nonzero((c[:, 2] < .5) | (c[:, 2] > .755) & (abs(c[:, 1]) < .42) | (s.N[:, 1] * np.sign(c[:, 1]) + s.N[:, 0] > .2))[0]); ext = licensed.sort(S, rule, 0, scene=False); T = tree(ext['Trunk'] + ext['Body'])
    front, rear, side = aero(ext); put('Taillights', *glow)
    def press(part, pick, *a, **k):
        for i, o in enumerate(ext[part]):
            if pick(o): ext[part][i], add = inset(o, *a, **k); put(part, *add)
    y = lambda o: sum(v.co.y for v in o.data.vertices) / len(o.data.vertices); L = rounded([(-.155, .668), (.150, .700), (.150, .838), (-.155, .832)], .022, 6); naca = smooth_closed([(-.50, .212), (-.42, .232), (-.33, .266), (-.265, .300), (-.235, .300), (-.228, .212), (-.235, .124), (-.265, .124), (-.33, .158), (-.42, .192)], 6)
    vent = smooth_closed([(1.885, .575), (1.945, .555), (1.985, .66), (2.035, .775), (2.025, .835), (1.972, .845), (1.915, .74)], 8); big = lambda o: len(o.data.vertices) > 800
    for s in (1, -1): press('Fenders', lambda o: big(o) and y(o) * s > 0, 'xy', L, lambda c: .034, (s,), [((-.125 + .054 * i, .660), (-.125 + .054 * i, .845)) for i in range(5)])
    press('Hood', big, 'xy', naca, lambda c: .004 + .034 * min(1, max(0, (c.x + .50) / .26)), (1, -1))
    press('Body', lambda o: big(o) and o.data.materials[0].name.startswith('Paint') and max(v.co.y for v in o.data.vertices) > .8, 'xz', vent, lambda c: .050, (1, -1), [((1.90, .66), (2.02, .735))])
    for n, o in ext.items(): put(n, *o)
    licensed.linings(put, ext, hi, (('Hood', 'BlackSatin', .010), ('Trunk', 'BlackSatin', .010), ('FrontBumper', 'BlackPlastic', .012), ('RearBumper', 'BlackPlastic', .012), ('Door_Left', 'BlackSatin', .024), ('Door_Right', 'BlackSatin', .024), ('Body', 'BlackSatin', .012)))
    licensed.scuttle(put, ext, .30, .64, .884)
    licensed.door_cards(put, ext, (.72, 1.62), (.36, .80), hi)
    put('FrontBumper', *front); put('RearBumper', *rear); put('Body', *side); put('RearWing', *wing(T))
    licensed.corners(objs, S, 'y5', (FRONT, REAR), ('265/35 ZR20', '325/30 ZR21'), hi)
    q = {}; old.internals.__globals__['interior'] = lambda *a: None; old.internals(q, hi); q['Chassis'] = [o for o in q['Chassis'] if not o.name.startswith(('Bumper_Beam', 'Crash_Box'))]; [o.data.materials.__setitem__(0, bl.mat('BlackSatin')) for o in q['Chassis'] if o.name.startswith('Radiator')]; [put(n, *v) for n, v in q.items()]
    D = -.365; put('Dashboard', *cabin.dashboard(.70, .835, .66, D, hi)); put('Interior', *cabin.pedals(.60, D, .19), *cabin.roll_cage(1.90, .575, .42, 1.150, 2.42), bl.box('Carpet', (1.10, 1.36, .010), (1.12, 0, .186), 'Alcantara', .004), bl.box('Tunnel', (1.25, .23, .22), (1.20, 0, .27), 'Alcantara', .03, seg=3))
    put('Interior', bl.box('Bulkhead', (.012, 1.44, .52), (.50, 0, .44), 'Carpet', .004, (0, -.18, 0)), *[bl.box('Sill_Trim', (1.25, .012, .24), (1.12, y, .30), 'Carpet', .004) for y in (.70, -.70)], bl.box('Room_Mirror', (.018, .20, .052), (1.02, 0, 1.125), 'BlackPlastic', .010, seg=3))
    for y in (D, -D): put('Seats', *cabin.seat(1.30, y, .175, hi=hi))
    put('Interior', bl.cage('Rear_Shelf', [(1.80, -.60, .42), (1.80, .60, .42), (1.95, .60, .62), (1.95, -.60, .62), (2.30, .52, .72), (2.30, -.52, .72), (2.62, .36, .86), (2.62, -.36, .86)], [[0, 1, 2, 3], [3, 2, 4, 5], [5, 4, 6, 7]], 'Alcantara', 2, .01))
    put('Steering_Wheel', *cabin.steering_wheel((.945, D, .765), hi=hi)[0])
    mid = (WB / 2, 0, .4); return objs | {n: bl.join(n, v, PIVOT.get(n) or mid) for n, v in P.items()}
