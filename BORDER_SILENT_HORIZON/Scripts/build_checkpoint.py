"""BORDER - SILENT HORIZON, part two "Checkpoint": drones stop a driverless convoy, one vehicle fails the scan.
blender -b Blender/007_Final.blend --python Scripts/build_checkpoint.py -- <project dir>      writes Blender/008_Checkpoint.blend"""
import sys, os, time; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import random, drone, env, cars
from env import H, road_center

PROJ = os.path.abspath(sys.argv[sys.argv.index('--') + 1]) if '--' in sys.argv else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
T0 = time.time(); sc = bpy.context.scene; bpy.context.preferences.filepaths.save_version = 0; rnd = random.Random(77)
SHOT = dict(S1=(1, 60), S2=(61, 120), S3=(121, 168), S4=(169, 222), S5=(223, 264), S6=(265, 342), S7=(343, 384)); END = 384; IMPACT = 290
def say(*a): print('[BSH]', f'{time.time() - T0:.0f}s', *a, flush=True)
def shot_of(f): return next(k for k, (a, b) in SHOT.items() if a <= f <= b)
def ss(x, a, b): t = min(max((x - a) / (b - a), 0), 1); return t * t * (3 - 2 * t)


# --- reuse 007: sky, sun, haze, grading, drones; rebuild the rest --------------------
def wipe(c):
    for k in list(c.children): wipe(k)
    for o in list(c.objects): bpy.data.objects.remove(o, do_unlink=True)
    bpy.data.collections.remove(c)
for n in ('ENVIRONMENT', 'Prototypes', 'CAMERAS', 'DRONES'): wipe(bpy.data.collections[n])
sc.timeline_markers.clear(); bpy.data.orphans_purge(do_recursive=True)
sc.frame_end = END; vs = sc.view_settings; vs.exposure = .3; sc.animation_data_clear()
for f, v in ((1, -6.), (10, .3), (END - 22, .3), (END, -9.)): vs.exposure = v; vs.keyframe_insert('exposure', frame=f)
emats = env.env_materials(); dmats = drone.drone_materials(); cmats = cars.car_materials(); mats = {**emats, **dmats, **cmats}
root = collection('ENVIRONMENT'); collection('Prototypes'); fl = collection('DRONES'); cams = collection('CAMERAS'); lights = bpy.data.collections['LIGHTING']; vh = collection('VEHICLES'); fx = collection('EFFECTS')
bpy.context.view_layer.layer_collection.children['Prototypes'].exclude = True
_ax = env._axis; env._axis = lambda lo, hi, step, a, b, g=1.10: _ax(*((-90, 84) if lo == -24 else (lo, hi)), step, a, b, g)
env.terrain(root, emats)
env.ZONES = [(-4.9, -.3, -5, 41), (-14, -7.6, 1, 30), (-14, 0, 55, 71)]
CAMXY = [(-2.7, 14.5), (-10.4, 8.6), (-10.7, 23.4), (-10.3, 6.0), (-3.9, 66.0)]
env.CLEAR = [(x, y, 1.0) for x, y in CAMXY] + [(-19, 62, 5.5), (15.5, 84, 4)]
env.vegetation(collection('Vegetation', root), emats); env.structures(collection('Structures', root), emats); say('environment')
for n in ('Lamp_02', 'Lamp_04', 'Delineator_06', 'Delineator_07', 'Delineator_08', 'RoadSign_1'): bpy.data.objects.remove(bpy.data.objects[n], do_unlink=True)      # they stand in front of the lens


# --- helpers ---------------------------------------------------------------------
class Bake:
    """Per-frame channels written straight into F-curves (linear)."""
    def __init__(self, o): self.o, self.d = o, {}
    def put(self, f, path, val):
        for i, v in enumerate(val if hasattr(val, '__len__') else [val]): self.d.setdefault((path, i), []).append((f, float(v)))
    def done(self):
        o = self.o; act = o.animation_data.action if o.animation_data and o.animation_data.action else None
        for (path, i), ks in self.d.items():
            ks.sort()
            if path == 'rotation_euler' and len(ks) > 1: ks = list(zip([k[0] for k in ks], np.unwrap([k[1] for k in ks]).tolist()))      # a 2*pi jump would smear the motion blur
            if path in ('location', 'rotation_euler', 'scale'):      # hold the motion through the shutter time of the last frame before a cut
                q = dict(ks); ks = sorted(ks + [(z + .9, q[z] + .9 * (q[z] - q[z - 1])) for _, z in SHOT.values() if z in q and z - 1 in q and z + 1 in q])
            k0, v0 = ks[0]; cur = getattr(o, path)
            if hasattr(cur, '__len__'): cur[i] = v0; o.keyframe_insert(path, index=i, frame=k0)
            else: setattr(o, path, v0 if not isinstance(cur, bool) else bool(v0)); o.keyframe_insert(path, frame=k0)
            fc = next(c for c in fcurves(o) if c.data_path == path and c.array_index == i)
            fc.keyframe_points.clear(); fc.keyframe_points.add(len(ks)); fc.keyframe_points.foreach_set('co', [x for k in ks for x in k])
            const = path in ('hide_render', 'hide_viewport')
            for k in fc.keyframe_points: k.interpolation = 'CONSTANT' if const else 'LINEAR'
            fc.update()


def visible(o, spans):
    """hide_render keyed so the object exists only inside [(first, last), ...]"""
    b = Bake(o); b.put(0, 'hide_render', 1.)
    for a, z in spans: b.put(a, 'hide_render', 0.); b.put(z + 1, 'hide_render', 1.)
    b.done()


def steps(o, path, keys):
    b = Bake(o)
    for f, v in keys: b.put(f, path, v)
    b.done()


# --- vehicles ----------------------------------------------------------------------
data = cars.make_cars(mats); say('vehicles')
WHITE, SAND, BLACK, ORANGE, GREEN, TEAL = (.50, .515, .53, 1), (.33, .235, .13, 1), (.016, .017, .020, 1), (.58, .17, .028, 1), (.075, .10, .055, 1), (.03, .13, .15, 1)
CARS = [('wagon', 18., WHITE), ('pickup', 10.4, SAND), ('wagon', 1.0, BLACK), ('hauler', -9.0, ORANGE), ('wagon', -18.4, TEAL), ('pickup', -26.4, GREEN), ('hauler', -36.0, WHITE), ('wagon', -45.5, SAND), ('pickup', -53.5, TEAL), ('wagon', -61.4, ORANGE), ('hauler', -71.0, SAND), ('wagon', -80.5, WHITE)]
ROGUE = 2; V0 = 10 / 24; fleet = [cars.spawn_car(i + 1, k, data, collection(f'Car_{i + 1:02d}', vh), c) for i, (k, _, c) in enumerate(CARS)]
BRAKE, STOPT = 74, 30


def car_y(i, f):
    """distance along the road, continuous inside every shot (also before its first frame, for dust pre-roll)"""
    stop = CARS[i][1]; t = f - BRAKE - i * 1.4; run = V0 * STOPT / 2
    if i != ROGUE or f < 150:
        if t <= 0: return stop - run + V0 * t
        t = min(t, STOPT); return stop - run + V0 * t - V0 * t * t / (2 * STOPT)
    if f <= 222 and f >= 150: t = max(0, f - 203); return stop + .5 * .0165 * t * t
    if f < 265: return 7.5 + (f - 223) * .52 + .0016 * (f - 223) ** 2
    t = f - 265; return 50.0 - .66 * (IMPACT - 265) + .66 * t if f <= IMPACT else 50.0


def car_x(i, y):
    off = 0
    if i == ROGUE: off = 3.05 * ss(y, 1.2, 9.5) * (1 - ss(y, 22.5, 36))
    return float(road_center(y)) + off


def car_pose(i, f):
    y = car_y(i, f); x = car_x(i, y); sp = fleet[i]['spec']; e = 1.2; yaw = math.atan2(-(car_x(i, y + e) - car_x(i, y - e)), 2 * e)
    c, s = math.cos(yaw), math.sin(yaw); tr = sp['track']; ya, yb = max(sp['axles']), min(sp['axles'])
    g = lambda lx, ly: H(x + c * lx - s * ly, y + s * lx + c * ly)
    fl_, fr_, rl, rr = g(-tr, ya), g(tr, ya), g(-tr, yb), g(tr, yb)
    return (x, y, (fl_ + fr_ + rl + rr) / 4 - .015), (math.atan2((fl_ + fr_ - rl - rr) / 2, ya - yb), -math.atan2((fr_ + rr - fl_ - rl) / 2, 2 * tr), yaw)


for i, car in enumerate(fleet):
    R = car['spec']['R']; br, bs, bw = Bake(car['root']), Bake(car['susp']), [Bake(w[0]) for w in car['wheels']]; bst = [Bake(w[1]) for w in car['wheels']]; last = IMPACT if i == ROGUE else END
    for k, (a, b) in SHOT.items():
        roll = 0.; p = pv = q = qv = 0.; prev = car_y(i, a - 12); v = car_y(i, a - 11) - prev
        for f in range(a - 11, min(b, last) + 1):
            y = car_y(i, f); nv = y - prev; prev = y; acc = nv - v; v = nv
            slip = .35 if i == ROGUE and 203 <= f <= 216 else 0.                                   # wheelspin at the start
            loc, rot = car_pose(i, f); yaw2 = car_pose(i, f + 1)[1][2]; roll -= (nv + slip) / R
            for _ in range(4):                                                                           # sprung body: pitch and roll follow the acceleration
                pv += (-.30 * p - .28 * pv + acc * .55) / 4 * 1.; p += pv / 4; qv += (-.30 * q - .26 * qv + (yaw2 - rot[2]) * v * 1.6) / 4; q += qv / 4
            if f < a: continue
            n = v / V0; h = .006 * n * math.sin(f * 1.9 + i) + .004 * n * math.sin(f * 3.1 + 2 * i)
            br.put(f, 'location', loc); br.put(f, 'rotation_euler', rot); bs.put(f, 'rotation_euler', (max(-.05, min(.05, p)), max(-.05, min(.05, q)) + .004 * n * math.sin(f * 1.3 + i), 0)); bs.put(f, 'location', (0, 0, h))
            steer = max(-.5, min(.5, (car_pose(i, f + 4)[1][2] - rot[2]) * 2.2)) if v > .01 or i == ROGUE else 0
            for (w, st, ax, s), b1, b2 in zip(car['wheels'], bw, bst): b1.put(f, 'rotation_euler', (roll, 0, math.pi if s < 0 else 0)); b2.put(f, 'rotation_euler', (0, 0, steer if ax == 0 else 0))
    for b in [br, bs] + bw + bst: b.done()
    # lights
    t0 = BRAKE + i * 1.4
    steps(car['Tail'], 'color', [(1, (.15, 0, 0, 1)), (t0 - 1, (.15, 0, 0, 1)), (t0 + 1, (1, 0, 0, 1)), (300, (1, 0, 0, 1)), (301, (.35, 0, 0, 1))])
    CY, GR, RD = (.04, .50, .85, 1), (.03, .95, .16, 1), (1., .025, .01, 1); OFF = (.02, .002, .001, 1)
    if i == ROGUE:
        ks = [(1, CY), (198, CY), (199, RD)]
        for f in range(203, IMPACT, 4): ks += [(f, OFF), (f + 1, OFF), (f + 2, RD), (f + 3, RD)]
    else: g = 158 if i == 0 else 176 + 3 * i; ks = [(1, CY), (g - 1, CY), (g, GR), (END, GR)]
    steps(car['Stat'], 'color', ks)
say('convoy animated')

# --- drones ---------------------------------------------------------------------------
NDR = 48; dd = drone.make_master(dmats); slots = [drone.spawn(n, dd, dmats, collection(f'Drone_{n:02d}', fl))[0] for n in range(1, NDR + 1)]
HERO, SCAN1, SCAN2 = 0, 5, 6; BLOCK = [3, 1, 4, 2, 11]
PH = [(rnd.uniform(0, 6.28), rnd.uniform(.8, 1.2)) for _ in range(NDR)]; JT = [[rnd.uniform(-1, 1) for _ in range(3)] for _ in range(NDR)]
grid = [((i - 1) * 3.0 + (.75 if j % 2 == 0 else -.75), (1.5 - j) * 3.4) for j in range(4) for i in range(3)]


def escort_pos(n, f):
    """36 more drones in three streams: west of the power line, over the road, over the fence"""
    q = n - 12; g, i = q % 3 - 1, q // 3; c, row = i % 3, i // 3; k = shot_of(f); j = JT[n]; jx, jy, jz = j[0] * .45, j[1] * 1.1, j[2] * .35
    lane = {-1: -15.5 - 2.6 * c, 0: -6.2 + 2.3 * (c - 1), 1: 1.9 + 2.5 * c}[g] + jx; into = {-1: -math.pi / 2, 0: math.pi, 1: math.pi / 2}[g]
    if k == 'S1':
        y = car_y(0, f) - 7 + .16 * (f - 1); return (lane, y + jy + (-11 - 4.5 * row if g == 0 else 5 - 5.5 * row - 1.5 * c), (8.4 + .5 * row if g == 0 else 7. + .8 * c + .5 * row) + jz), 0.
    if k in ('S2', 'S3', 'S4'):
        e = ss(f - 2.2 * row - 1.2 * c, 61, 90)
        if g == 0: p = (lane, 31 + 5 * row + jy, 4.4 + .9 * row + jz) if k == 'S2' else (lane, -13 - 8 * row + jy, 5.4 + .5 * c + jz)
        else: p = (lane, 23 - 8 * row - 2.2 * c + jy, 4.0 + .85 * c + jz)
        return (p[0], p[1] - 9 * (1 - e), p[2] + 4.5 * (1 - e)), into * e
    if k in ('S5', 'S6'):
        t = min(f, IMPACT); y = car_y(ROGUE, t); b = f - IMPACT; x = lane + (car_x(ROGUE, y) - car_x(ROGUE, 60.)) * (g == 0 and k == 'S5')
        if b > 0: y += .66 * 7 * (1 - math.exp(-b / 7)) - 6. * ss(b, 2, 24)
        z = (6.0 + .6 * row if k == 'S5' else 7.2 + .6 * row) if g == 0 else 4.4 + .9 * c + .4 * row
        return (x, y + jy - (12 + 4.6 * row if g == 0 else 8 + 5.5 * row + 1.6 * c), z + jz + (2.2 * ss(b, 1, 20) if b > 0 else 0)), 0.
    a = 2 * math.pi * q / 36 + .0045 * (f - 343); R_ = 15 + 3.4 * c; return (-6.2 + R_ * math.cos(a), 51 + R_ * math.sin(a), 12.4 + 1.5 * c + jz), a + math.pi


def drone_pos(n, f):
    """returns location, heading (0 = +Y)"""
    if n >= 12: (x, y, z), h = escort_pos(n, f); a, s = PH[n]; return (x + .10 * math.sin(f * .05 * s + a), y + .10 * math.sin(f * .043 * s + 2 * a), z + .08 * math.sin(f * .061 * s + a)), h
    k = shot_of(f); gx, gy = grid[n]; cx = -6.2
    if k == 'S1': y = car_y(0, f) - 7 + .16 * (f - 1); return (cx + gx, y + gy, 6.6 + .4 * math.sin(n) - .012 * f), 0.
    side = -1 if n % 2 else 1; hold = (cx + side * (2.9 + .3 * (n % 3)), 14.5 - 6.2 * (n - 5), 4.3 + .35 * (n % 3))
    if n in BLOCK or n == HERO:
        q = BLOCK.index(n) if n in BLOCK else 5; X = cx + (-3.0, -1.5, 0, 1.5, 3.0, -.75)[q]; Z = (2.1, 1.75, 1.55, 1.75, 2.1, 3.1)[q]; Y = 25.2 + .28 * abs(q - 2) if q < 5 else 25.6
        if k == 'S2': e = ss(f - q * 1.5, 61, 92); p = (X * e + (cx + gx * 1.2) * (1 - e), Y * e + (22 + gy * .5) * (1 - e), Z * e + (6.4 + .35 * q) * (1 - e) + 2.6 * abs(q - 2) * e * (1 - e)); return p, math.pi * ss(f - q * 1.5, 70, 92)
        p, h = (X, Y, Z), math.pi
    else: p, h = hold, side * math.pi / 2
    if n == SCAN1 and k in ('S2', 'S3'):
        y = 21.6 - 7.0 * ss(f, 124, 156) if k == 'S3' else 21.6; p, h = (cx + .1, y, 3.55), math.pi
    if n == SCAN2 and k in ('S3', 'S4'):
        y = 4.6 - 7.0 * ss(f, 170, 197) if k == 'S4' else 4.6; p = (cx + .1, y, 3.5); h = math.pi
        if f > 205: e = ss(f, 205, 224); p = (p[0] + 2.5 * e, p[1] + 5.5 * e, p[2] + .5 * e); h = math.pi * (1 - e)
    if k == 'S5':
        y = car_y(ROGUE, f); x = car_x(ROGUE, y)
        if n == HERO: p, h = (x + .5, y - 5.2 + 1.6 * ss(f, 225, 264), 3.9 - .9 * ss(f, 230, 264)), 0
        if n == SCAN2: p, h = (x - 1.9, y - 7.8 + 1.0 * ss(f, 223, 260), 3.3), 0
        if n == 7: p, h = (x + 1.5, y - 10.5 + 1.5 * ss(f, 223, 264), 4.6), 0
        if n in BLOCK: e = ss(f, 226, 246); p = (p[0] + (p[0] - cx) * .8 * e, p[1], p[2] + 3.4 * e)
    if k == 'S6':
        y = car_y(ROGUE, f); x = car_x(ROGUE, y)
        if n == HERO:
            e = ss(f, 268, IMPACT) ** 1.25; q = (f - 265) / (IMPACT - 265); return (x + .7 * (1 - e), y - 6.5 * (1 - q) + 1.0 * q, 6.4 * (1 - e) + 1.42 * e), 0
        b = f - IMPACT; push = 2.2 * ss(b, 1, 16)
        if n == SCAN2: p, h = (-8.6, min(y - 9, 38.5) - push, 4.4 + push * .5), 0
        elif n == 7: p, h = (-3.6, min(y - 11, 37) - push, 5.4 + push * .5), 0
        elif n in BLOCK: p, h = (cx + (p[0] - cx) * 1.7, 26., p[2] + 1.0), 0
    if k == 'S7':
        a = [(-10.5, 43), (-1.8, 44.5), (-15.6, 51), (-.6, 53)]
        if n in (SCAN2, 7, 8, 9): q = (SCAN2, 7, 8, 9).index(n); X, Y = a[q]; p, h = (X, Y, 6.2 + .7 * q + .010 * (f - 343)), math.atan2(-(cx - X), 51 - Y)
        elif n in BLOCK: q = BLOCK.index(n); p, h = (cx + (q - 2) * 2.6, 27 + abs(q - 2) * .9, 5.2 + .4 * abs(q - 2)), 0
    a, s = PH[n]; return (p[0] + .05 * math.sin(f * .05 * s + a), p[1] + .05 * math.sin(f * .043 * s + 2 * a), p[2] + .05 * math.sin(f * .061 * s + a)), h


for n, o in enumerate(slots):
    b = Bake(o); last = IMPACT if n == HERO else END
    for k, (a, z) in SHOT.items():
        for f in range(a, min(z, last) + 1):
            p, h = drone_pos(n, f); f0, f1 = max(a, f - 1), min(z, f + 1); v = (Vector(drone_pos(n, f1)[0]) - Vector(drone_pos(n, f0)[0])) / max(f1 - f0, 1)
            fwd = v.x * -math.sin(h) + v.y * math.cos(h); lat = v.x * math.cos(h) + v.y * math.sin(h)
            pitch = -max(-.55, min(.55, fwd * .50)); roll = max(-.45, min(.45, lat * 1.0))
            if n == HERO and k == 'S6': pitch -= .55 * ss(f, 270, 286)
            b.put(f, 'location', p); b.put(f, 'rotation_euler', (pitch, roll, h))
    b.done(); o.rotation_mode = 'XYZ'
for o in bpy.data.objects:
    if o.name.startswith('Drone_01_') and o.type == 'MESH': visible(o, [(1, IMPACT)])
say('drones animated')

# --- laser scan: line on the bodywork, fan, holographic verdict -----------------------------
g = bpy.data.node_groups['BSH_Scan']; g.animation_data_clear(); cyan, green, red = (.05, .72, 1., 1), (.05, 1., .22, 1), (1., .035, .012, 1)
def nk(name, keys, interp='LINEAR'):
    s = g.nodes[name].outputs[0]
    for f, v in keys: s.default_value = v; s.keyframe_insert('default_value', frame=f)
    for c in fcurves(g):
        if name in c.data_path:
            for k in c.keyframe_points: k.interpolation = interp
SY = lambda f: drone_pos(SCAN1 if f < 169 else SCAN2, f)[0][1]
nk('ScanY', [(1, -999.)] + [(f, SY(f)) for f in range(121, 169)] + [(f, SY(f)) for f in range(169, 203)] + [(203, -999.)])
nk('ScanOn', [(1, 0.), (122, 0.), (125, 1.), (155, 1.), (159, 0.), (169, 0.), (171, 1.), (196, 1.), (202, 0.), (203, 0.)]); nk('ScanColor', [(1, cyan), (153, cyan), (155, green), (168, green), (169, cyan), (194, cyan), (197, red)])


def fan(t):
    uv = t.xyz(t.n('ShaderNodeTexCoord').outputs['Object']); z = t.math('MAXIMUM', t.math('MULTIPLY', uv[2], -1.), .001); a = t.math('DIVIDE', uv[0], z)
    st = t.math('ADD', .35, t.math('MULTIPLY', t.smooth(t.noise(None, 34., 2, dim='1D', w=t.math('ADD', a, t.math('MULTIPLY', t.math('SINE', t.math('MULTIPLY', z, 3.)), .01))), .42, .62), .9))
    al = t.math('MULTIPLY', st, t.math('ADD', .035, t.math('MULTIPLY', t.math('EXPONENT', t.math('MULTIPLY', z, -6.)), .5)))
    c = t.n('ShaderNodeObjectInfo'); em = t.n('ShaderNodeEmission', {0: c.outputs['Color'], 1: t.math('MULTIPLY', al, 5.)}); return t.n('ShaderNodeAddShader', {0: em, 1: t.n('ShaderNodeBsdfTransparent')})
fm = material('FX_ScanFan', fan, haze=False); fm.surface_render_method = 'BLENDED'
m = MB(); m.add([(0, 0, 0), (-.40, 0, -1), (.40, 0, -1)], [[0, 1, 2]], 'f'); me = m.mesh('ScanFan', dict(f=fm), smooth=False)
for n, (a, b), c1, fc in ((SCAN1, (123, 158), green, 154), (SCAN2, (170, 201), red, 195)):
    o = add_obj(f'ScanFan_{n}', me, fx); o.visible_shadow = False; k = Bake(o)
    for f in range(a, b + 1): p = drone_pos(n, f)[0]; k.put(f, 'location', (p[0], p[1], p[2] - .22)); s = 3.0 * min(1, (f - a + 1) / 4, (b - f + 1) / 4); k.put(f, 'scale', (s, s, s))
    k.done(); visible(o, [(a, b)]); steps(o, 'color', [(a, cyan), (fc, cyan), (fc + 2, c1), (b, c1)])


def holo(kind):
    m = MB(); Q = np.linspace(0, 2 * math.pi, 49); m.tube([(.50 * math.cos(q), 0, .50 * math.sin(q)) for q in Q], .022, 'h', sides=8, cap=False)
    for q0 in (0, 2.1, 4.2): m.tube([(.60 * math.cos(q), 0, .60 * math.sin(q)) for q in np.linspace(q0, q0 + 1.2, 14)], .010, 'h', sides=6)
    for ps in ([[(-.24, 0, .0), (-.06, 0, -.19), (.27, 0, .21)]] if kind == 'ok' else [[(-.21, 0, -.21), (.21, 0, .21)], [(-.21, 0, .21), (.21, 0, -.21)]]): m.tube(ps, .036, 'h', sides=8)
    return m
hm = material('FX_Holo', lambda t: t.n('ShaderNodeEmission', {0: t.n('ShaderNodeObjectInfo').outputs['Color'], 1: 2.6}), haze=False)
for kind, i, a, b, c, cam in (('ok', 0, 158, 168, green, CAMXY[2]), ('no', ROGUE, 199, 222, red, CAMXY[3]), *(('ok', j, 343, END, green, (-1.3, 2)) for j in (0,))):
    o = add_obj(f'Holo_{kind}_{i}_{a}', holo(kind).mesh(f'Holo_{kind}', dict(h=hm)), fx); o.color = c; o.visible_shadow = False; k = Bake(o)
    for f in range(a, b + 1):
        p, r = car_pose(i, f); s = 1.15 if a == 343 else (1.25 * min(1, (f - a + 1) / 5) + .18 * math.exp(-(f - a - 5) ** 2 / 4)) * (1 if kind == 'ok' or (f // 3) % 3 else .55)
        k.put(f, 'location', (p[0], p[1] + (0 if kind == 'ok' else .3), p[2] + 2.95)); k.put(f, 'scale', (s, s, s)); k.put(f, 'rotation_euler', (0, 0, math.atan2(cam[1] - p[1], cam[0] - p[0]) + math.pi / 2))
    k.done(); visible(o, [(a, b)])

# laser barrier held by the blocking drones
bm2 = material('FX_Barrier', lambda t: t.n('ShaderNodeEmission', {0: (1., .02, .008, 1), 1: 9.}), haze=False); m = MB()
for z_ in (.55, .95, 1.35): m.tube([(-9.6, 25.2, H(-9.6, 25.2) + z_), (-2.6, 25.2, H(-2.6, 25.2) + z_)], .009, 'b', sides=6)
for q_ in (-9.6, -2.6): m.rbox(.10, .10, 1.55, 'c_trim', T(q_, 25.2, H(q_, 25.2) + .72), .02, 2); m.rbox(.30, .30, .05, 'c_orange', T(q_, 25.2, H(q_, 25.2) + .03), .01, 1)
o = add_obj('LaserBarrier', m.mesh('LaserBarrier', dict(mats, b=bm2)), fx); o.visible_shadow = False; visible(o, [(93, 93), (95, 96), (98, 228)])

# --- cameras ------------------------------------------------------------------------------
ry = lambda f: car_y(ROGUE, f); rx = lambda f: car_x(ROGUE, ry(f)); noise = lambda f, k: math.sin(f * .073 + k) * .6 + math.sin(f * .131 + 2.3 * k) * .4
def lerp(a, b, t): return tuple(p + (q - p) * t for p, q in zip(a, b))
def shake(f, k):
    if f < IMPACT: return 0.
    t = f - IMPACT - 1; return .16 * math.exp(-max(t, 0) / 9) * math.sin(t * 2.1 + k * 1.9) + .05 * math.exp(-max(t, 0) / 20) * math.sin(t * 1.1 + k)
CAM = dict(     # position, target, lens, f-stop, focus distance target
    S1=(lambda f, t: lerp((-2.7, 14.6, .78), (-2.75, 14.2, .98), t), lambda f, t: (-6.0, max(car_y(0, f) + 1.5, -14), 2.35 - .8 * t), 32, 4.0),
    S2=(lambda f, t: lerp((-10.5, 8.2, 1.15), (-10.3, 9.0, 1.35), t), lambda f, t: lerp((-6.6, 23, 3.4), (-6.0, 23, 2.0), ss(t, 0, .7)), 27, 5.6),
    S3=(lambda f, t: lerp((-10.8, 23.6, 1.35), (-10.3, 23.2, 1.6), t), lambda f, t: lerp((-6.3, 18.6, 1.75), (-6.2, 18.2, 1.85), t), 29, 4.0),
    S4=(lambda f, t: lerp((-10.6, 6.3, 1.2), (-9.9, 5.6, 1.35), ss(t, 0, .65)), lambda f, t: (-6.1 + .25 * (rx(f) - car_x(ROGUE, 1.)), 1.7 + .75 * (ry(f) - 1.), 1.75), 29, 4.0),
    S5=(lambda f, t: (-1.75 - .35 * t, ry(f) + 7.4 - .9 * t, 1.0 + .25 * t), lambda f, t: (rx(f), ry(f) - 1.5, 1.75), 27, 4.0),
    S6=(lambda f, t: (-3.9 + .06 * shake(f, 1), 66.0, 1.35 + .3 * shake(f, 2)), lambda f, t: (-6.2 + 1.2 * shake(f, 3), 50.5, 2.3 + 2.2 * ss(f, IMPACT - 4, IMPACT + 34) + 1.2 * shake(f, 4)), lambda f: 62 - 14 * ss(f, 265, 284) - 18 * ss(f, 285, 292), 5.6),
    S7=(lambda f, t: lerp((-1.2, 1.0, 5.0), (-1.4, 2.4, 5.6), t), lambda f, t: (-6.6, 50, 4.6), 31, 8.0))
for k, (a, b) in SHOT.items():
    pos, tgt, lens, fst = CAM[k]; cd = bpy.data.cameras.new('C_' + k); o = add_obj('CAM_C_' + k, cd, cams); o.rotation_mode = 'XYZ'; bk, bf = Bake(o), []
    for f in range(a, b + 1):
        t = (f - a) / (b - a); p, q = Vector(pos(f, t)), Vector(tgt(f, t)); am = .10 if k == 'S5' else .025; p += Vector((noise(f * (3 if k == 'S5' else 1), 1), 0, noise(f * (3 if k == 'S5' else 1), 2) * .6)) * am
        p.z = max(p.z, H(p.x, p.y) + .55); bk.put(f, 'location', p); e = (q - p).to_track_quat('-Z', 'Y').to_euler('XYZ', e) if f > a else (q - p).to_track_quat('-Z', 'Y').to_euler(); bk.put(f, 'rotation_euler', e); bf.append((f, (q - p).length))
    bk.done(); cd.lens = lens(a) if callable(lens) else lens; cd.sensor_width = 36; cd.clip_start = .05; cd.clip_end = 2000; cd.dof.use_dof = True; cd.dof.aperture_fstop = fst; cd.dof.aperture_blades = 7
    for f, d in bf[::6] + bf[-1:]: cd.dof.focus_distance = d; cd.dof.keyframe_insert('focus_distance', frame=f)
    if callable(lens):
        for f in range(a, b + 1): cd.lens = lens(f); cd.keyframe_insert('lens', frame=f)
    mk = sc.timeline_markers.new(k, frame=a); mk.camera = o
sc.camera = bpy.data.objects['CAM_C_S1']


# --- wheel dust: soft sprites turned to the camera of their shot ------------------------------
def puff(t):
    p = t.n('ShaderNodeTexCoord').outputs['Object']; oi = t.n('ShaderNodeObjectInfo'); q = t.vmath('ADD', p, t.n('ShaderNodeCombineXYZ', {0: t.math('MULTIPLY', oi.outputs['Random'], 40.), 1: t.math('MULTIPLY', oi.outputs['Random'], 17.)}))
    r = t.vmath('LENGTH', p, out=1); n = t.noise(q, 2.1, 5, .62); a = t.math('MULTIPLY', t.math('POWER', t.math('SUBTRACT', 1., t.smooth(r, .05, .98)), 1.3), t.smooth(t.math('SUBTRACT', n, t.math('MULTIPLY', r, .28)), .26, .62))
    a = t.math('MULTIPLY', a, oi.outputs['Alpha'], clamp=True); c = t.mix(t.smooth(t.math('ADD', t.xyz(p)[1], t.math('MULTIPLY', n, .8)), -.3, 1.), (.20, .135, .085, 1), oi.outputs['Color'])
    return t.n('ShaderNodeMixShader', {0: a, 1: t.n('ShaderNodeBsdfTransparent'), 2: t.n('ShaderNodeEmission', {0: c, 1: .9})})
pm = material('FX_DustPuff', puff); pm.surface_render_method = 'BLENDED'; m = MB(); m.add([(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)], [[0, 1, 2, 3]], 'p'); pme = m.mesh('DustPuff', dict(p=pm), smooth=False); pc = collection('Dust', fx); np_ = 0


def add_puff(f0, life, p, vel, s0, s1, al, shot, col=(.62, .42, .26)):
    global np_; a, b = SHOT[shot]; fa, fb = max(a, f0), min(b, f0 + life)
    if fb < fa: return
    o = add_obj(f'Puff_{np_:04d}', pme, pc); np_ += 1; o.visible_shadow = False; fm_ = (fa + fb) / 2; cam = Vector(CAM[shot][0](fm_, (fm_ - a) / (b - a))); p = Vector(p); spin = rnd.uniform(-.5, .5); k = Bake(o); L = life
    for f in (*range(fa, fb, 3), fb):
        t = (f - f0) / L; q = p + Vector(vel) * (1 - math.exp(-2.2 * t)) / 2.2 * L; s = s0 + (s1 - s0) * (1 - (1 - t) ** 2); q.z += s * .30; k.put(f, 'location', q); k.put(f, 'scale', (s, s * .8, s)); k.put(f, 'color', (*col, al * min(1, t * 9) * (1 - t) ** 1.2))
    e = (cam - (p + Vector((0, 0, s1 * .3)))).to_track_quat('Z', 'Y').to_euler(); e.rotate_axis('Z', spin * .3); o.rotation_euler = e; k.done(); visible(o, [(fa, fb)])


for shot, every, who in (('S1', 5, range(9)), ('S2', 4, range(3)), ('S4', 2, [ROGUE]), ('S5', 2, [ROGUE]), ('S6', 2, [ROGUE])):
    a, b = SHOT[shot]
    for i in who:
        for f in range(a - 26, b + 1, every):
            if shot == 'S6' and f >= IMPACT: break
            if shot == 'S4' and f < 203: continue
            v = car_y(i, f + 1) - car_y(i, f); hard = 1. if i == ROGUE and shot != 'S1' else (.55 + 1.1 * (0 < f - BRAKE - i * 1.4 < STOPT))
            if v < .02 and shot != 'S4': continue
            (x, y, z), (_, _, h) = car_pose(i, f); yb = min(fleet[i]['spec']['axles'])
            for s in ((-1, 1) if i == ROGUE and shot != 'S1' else (rnd.choice((-1, 1)),)):
                lx = s * .8; add_puff(f, rnd.randint(24, 34), (x + math.cos(h) * lx - math.sin(h) * yb, y + math.sin(h) * lx + math.cos(h) * yb - .3, z + .05), (rnd.uniform(-.02, .02) + s * .012, v * .22, .012), .35, rnd.uniform(1.4, 2.3) * (1.15 if i == ROGUE else 1), min(.8, .42 * hard), shot)
say('dust sprites', np_)

# --- impact -----------------------------------------------------------------------------
IP, IR = car_pose(ROGUE, IMPACT); C = Vector((IP[0], IP[1], IP[2])); rc = fleet[ROGUE]; G = 9.81 / 24 ** 2 * .64          # film runs at 0.8 of real time after the hit
for k in ('Body', 'Head', 'Tail', 'Stat', 'Glass'): visible(rc[k], [(1, IMPACT)])
for w in rc['wheels']: visible(w[0], [(1, IMPACT)])
fdir = os.path.join(PROJ, 'Assets', 'Explosion'); files = sorted(x for x in os.listdir(fdir) if x.startswith('fire_')) if os.path.isdir(fdir) else []      # made by fire_render.py
SLABS = dict(S6=np.linspace(7.5, 23.5, 11), S7=np.linspace(40., 60., 6))                                                                                    # keep in step with fire_render.py
for k in SLABS if files else ():
    a, b = max(SHOT[k][0], IMPACT + 1), SHOT[k][1]; cam = bpy.data.objects['CAM_C_' + k]
    for q, d in enumerate((SLABS[k][1:] + SLABS[k][:-1]) / 2):                                                                                            # one camera-facing card per depth slab, so scenery and debris sort correctly
        im = bpy.data.images.load(os.path.join(fdir, f'fire_{k}_{q:02d}_{a:04d}.exr')); im.filepath = f'//../Assets/Explosion/fire_{k}_{q:02d}_{a:04d}.exr'; im.source = 'SEQUENCE'; im.alpha_mode = 'CHANNEL_PACKED'
        def card(t):
            n = t.n('ShaderNodeTexImage', image=im, extension='CLIP'); u = n.image_user; u.frame_start = a; u.frame_offset = a - 1; u.frame_duration = b - a + 1; u.use_auto_refresh = True
            v = t.math('SUBTRACT', 1., n.outputs['Alpha']); return t.n('ShaderNodeAddShader', {0: t.n('ShaderNodeEmission', {0: n.outputs['Color'], 1: 1.}), 1: t.n('ShaderNodeBsdfTransparent', {0: t.n('ShaderNodeCombineColor', {0: v, 1: v, 2: v})})})
        cm = material(f'FX_Fire_{k}_{q:02d}', card, haze=False); cm.surface_render_method = 'BLENDED'; me = bpy.data.meshes.new(f'FireCard_{k}_{q:02d}'); me.from_pydata([(-1, -.5625, 0), (1, -.5625, 0), (1, .5625, 0), (-1, .5625, 0)], [], [(0, 1, 2, 3)])
        uv = me.uv_layers.new(name='UVMap'); uv.data.foreach_set('uv', [0, 0, 1, 0, 1, 1, 0, 1]); me.materials.append(cm); o = add_obj(me.name, me, fx, cam); o.location = (0, 0, -d); o.visible_shadow = False
        bs = Bake(o)
        for f in range(a, b + 1): w = d * 18 / (CAM[k][2](f) if callable(CAM[k][2]) else CAM[k][2]); bs.put(f, 'scale', (w, w, 1))
        bs.done(); visible(o, [(a, b)])
# the cards cast no shadow; an invisible blob does it for the smoke
bl = MB(); bl.lathe([(0, -1), (.55, -.83), (.90, -.42), (1, 0), (.88, .46), (.5, .86), (0, 1)], 'c_dark', seg=18); o = add_obj('SmokeShadow', bl.mesh('SmokeShadow', mats), fx); o.visible_camera = False; k = Bake(o)
for f in range(IMPACT + 1, END + 1): t = f - IMPACT; R_ = 1.2 + 2.3 * (1 - math.exp(-t / 18)); k.put(f, 'location', (C.x, C.y + .6, C.z + 1.4 + 4.4 * (1 - math.exp(-t / 36)))); k.put(f, 'scale', (R_, R_, R_ * 1.05))
k.done(); visible(o, [(IMPACT + 4, END)])
# flash and fire light
for name, hgt, pw in (('BlastLight', 2.6, 1.), ('BlastFill', 5.5, .35)):
    l = bpy.data.lights.new(name, 'POINT'); l.color = (1., .46, .15); l.shadow_soft_size = 1.2; l.use_shadow = name == 'BlastLight'; o = add_obj(name, l, lights); o.location = C + Vector((0, .5, hgt))
    for f in [IMPACT, *range(IMPACT + 1, END + 1)]:
        n = f - IMPACT; e = 0 if n <= 0 else 26000 * math.exp(-(n - 1) / 2.2) + 15000 * math.exp(-((n - 9) / 7) ** 2) + 3200 * math.exp(-n / 26) + 900 + 260 * math.sin(n * 1.7) + 180 * math.sin(n * 2.9); l.energy = e * pw; l.keyframe_insert('energy', frame=f)
    visible(o, [(IMPACT + 1, END)])


def ballistic(o, p, v, w, r, f0=IMPACT + 1, e=.32, rot0=None):
    k = Bake(o); p, v, w = Vector(p), Vector(v), Vector(w); rot = Matrix(rot0.to_3x3()) if rot0 is not None else Euler((rnd.uniform(0, 6), rnd.uniform(0, 6), 0)).to_matrix(); eu = rot.to_euler()
    for f in range(f0, END + 1):
        eu = rot.to_euler('XYZ', eu); k.put(f, 'location', p); k.put(f, 'rotation_euler', eu)
        p = p + v; v.z -= G; v *= .992; g = H(p.x, p.y) + r
        if p.z < g:
            p.z = g; v.z = -v.z * e if v.z < -.03 else 0; v.x *= .62; v.y *= .62; w *= .55
        if w.length > 1e-4: rot = Matrix.Rotation(w.length, 3, w.normalized()) @ rot
    k.done(); visible(o, [(f0, END)])


deb = collection('Debris', fx); body = data['wagon']['Body']; M0 = Matrix.Translation(C) @ Euler(IR).to_matrix().to_4x4()
co = np.empty(len(body.vertices) * 3); body.vertices.foreach_get('co', co); co = co.reshape(-1, 3); polys = [tuple(p.vertices) for p in body.polygons]; pm_ = [p.material_index for p in body.polygons]; names = [m_.name for m_ in body.materials]
cen = np.array([co[list(p)].mean(0) for p in polys]); keep = np.array([names[k].startswith(('CAR_Paint', 'CAR_Glass', 'CAR_Trim', 'CAR_Cargo', 'CAR_Orange', 'CAR_Rim', 'CAR_Tire')) for k in pm_]); rg = np.random.default_rng(12)
# hulk: the lower body without glass and roof, dented and burnt
def sub(ids, name, mat=None, dent=0., thick=0.):
    use = sorted({v for q in ids for v in polys[q]}); ix = {v: n for n, v in enumerate(use)}; P = co[use].copy()
    if dent: n1 = np.sin(P[:, [1, 2, 0]] * 5.1 + 1.3) * np.sin(P[:, [2, 0, 1]] * 3.7 + .4); P += n1 * dent
    me = bpy.data.meshes.new(name); me.from_pydata(P.tolist(), [], [[ix[v] for v in polys[q]] for q in ids])
    if mat: me.materials.append(mat)
    else:
        for m_ in body.materials: me.materials.append(m_)
        me.polygons.foreach_set('material_index', [pm_[q] for q in ids])
    me.validate(); me.update(); return me
low_ = [q for q in range(len(polys)) if cen[q][2] < 1.24 and not names[pm_[q]].startswith('CAR_Glass') and cen[q][1] > -2.75]
hulk = add_obj('Hulk', sub(low_, 'Hulk', mats['c_char'], .075), deb); k = Bake(hulk)
pil = MB()                                                                                          # what is left of the cabin frame
for s in (-1, 1): pil.tube([(s * .82, 1.02, 1.18), (s * .74, .60, 1.52), (s * .60, .38, 1.66)], .045, 'c_char', sides=8); pil.tube([(s * .84, -.17, 1.18), (s * .74, -.24, 1.62), (s * .52, -.40, 1.74)], .04, 'c_char', sides=8); pil.tube([(s * .84, -2.1, 1.18), (s * .80, -2.0, 1.55)], .045, 'c_char', sides=8)
pil.tube([(-.52, -.40, 1.74), (0, -.36, 1.60), (.52, -.40, 1.74)], .035, 'c_char', sides=8); pil.rbox(1.6, 2.9, .05, 'c_char', T(0, -.4, .78, rx=2), .01, 1)
po = add_obj('HulkFrame', pil.mesh('HulkFrame', mats), deb, hulk); visible(po, [(IMPACT + 1, END)])
for f in range(IMPACT + 1, END + 1):
    n = f - IMPACT; t = min(n / 20, 1); hop = 4 * t * (1 - t) * .95 + (.12 * math.sin(math.pi * min(max((n - 20) / 7, 0), 1))); y = C.y + 1.5 * (1 - (1 - min(n / 24, 1)) ** 2); x = car_x(0, y)
    k.put(f, 'location', (x, y, H(x, y) - .02 - .20 * t + hop)); k.put(f, 'rotation_euler', (IR[0] + .30 * math.sin(math.pi * t) - .06 * t, .10 * t + .16 * math.sin(math.pi * t), IR[2] + .30 * ss(n, 0, 22)))
    if n % 3 == 1: k.put(f, 'color', (.42 - .15 * n / 94 + .06 * math.sin(n), 0, 0, 1))
k.done(); visible(hulk, [(IMPACT + 1, END)])
# body shards: painted skin split into cells, every shard gets thickness
top = [q for q in range(len(polys)) if keep[q] and (cen[q][2] > 1.10 or abs(cen[q][0]) > .85 or cen[q][1] > 2.1 or cen[q][1] < -2.2)]; seeds = cen[rg.choice(top, 30, replace=False)]; cell = {}
for q in top: cell.setdefault(int(np.argmin(((cen[q] - seeds) ** 2).sum(1))), []).append(q)
cv = Vector((0, 5.5 / 24, 0))
for n, ids in cell.items():
    c0 = Vector(cen[ids].mean(0)); me = sub(ids, f'Shard_{n:02d}', mats['c_char'] if n % 3 == 0 else None, .05); me.transform(Matrix.Translation(-c0)); o = add_obj(f'Shard_{n:02d}', me, deb); o.color = CARS[ROGUE][2] if n % 3 else (.22, 0, 0, 1)
    sm = o.modifiers.new('Thick', 'SOLIDIFY'); sm.thickness = .012; d = Vector((c0.x * 1.1, (c0.y - .4) * .5, c0.z - .55)).normalized(); sp = rnd.uniform(5, 13) / 24
    ballistic(o, M0 @ c0, (M0.to_3x3() @ d) * sp + Vector((rnd.uniform(-1.5, 1.5) / 24, rnd.uniform(-1.5, 1.5) / 24, rnd.uniform(2.5, 8) / 24)) + cv, [rnd.uniform(-.35, .35) for _ in range(3)], .12, rot0=M0)
for (w, st, ax, s) in rc['wheels']:
    o = add_obj(w.name + '_Loose', w.data, deb); c0 = Vector((s * rc['spec']['track'], rc['spec']['axles'][ax], .42)); o.color = (0, 0, 0, 1)
    ballistic(o, M0 @ c0, Vector((s * rnd.uniform(3.5, 6.5) / 24, rnd.uniform(1, 7) / 24 * (1 if ax == 0 else -.6), rnd.uniform(4.5, 8) / 24)), (rnd.uniform(-.5, -.2), rnd.uniform(-.1, .1), rnd.uniform(-.12, .12)), .30, e=.5, rot0=M0)
# chunks, drone parts, sparks
bits = []
for n in range(5): m = MB(); m.rbox(rnd.uniform(.05, .16), rnd.uniform(.04, .22), rnd.uniform(.015, .06), 'c_char' if n % 2 else 'c_trim', T(rx=n * 20), .004, 1); bits.append(m.mesh(f'Bit_{n}', mats))
bits += [dd['cw'], dd['ccw'], dd['gimbal']]
for n in range(90):
    o = add_obj(f'Bit_{n:03d}', bits[n % 5] if n > 9 else bits[5 + n % 3], deb); o.color = (rnd.uniform(.0, .6), 0, 0, 1); a = rnd.uniform(0, 6.283); el = rnd.uniform(.25, 1.35); sp = rnd.uniform(5, 19) / 24
    ballistic(o, C + Vector((rnd.uniform(-.8, .8), rnd.uniform(-1.5, 1.8), rnd.uniform(.7, 1.7))), Vector((math.cos(a) * math.cos(el), math.sin(a) * math.cos(el), math.sin(el))) * sp + cv * .6, [rnd.uniform(-.8, .8) for _ in range(3)], .03)
sm_ = material('FX_Spark', lambda t: t.n('ShaderNodeEmission', {0: t.mix(t.n('ShaderNodeSeparateColor', {0: t.n('ShaderNodeObjectInfo').outputs['Color']}).outputs[0], (1., .10, .01, 1), (1., .62, .22, 1)), 1: t.math('MULTIPLY', t.n('ShaderNodeObjectInfo').outputs['Alpha'], 26.)}), haze=False)
m = MB(); m.lathe([(0, -.5), (.055, -.1), (.04, .3), (0, .5)], 's', seg=6); sme = m.mesh('Spark', dict(s=sm_))
for n in range(150):
    o = add_obj(f'Spark_{n:03d}', sme, deb); o.visible_shadow = False; a = rnd.uniform(0, 6.283); el = rnd.uniform(.05, 1.45); v = Vector((math.cos(a) * math.cos(el), math.sin(a) * math.cos(el), math.sin(el))) * rnd.uniform(6, 26) / 24 + cv * .5
    late = rnd.choice((0, 0, 8)); f0 = IMPACT + 1 + late; life = rnd.randint(14, 46); p = C + Vector((rnd.uniform(-.5, .5), rnd.uniform(-.8, 1.4), 1.3)); k = Bake(o)
    for f in range(f0, min(END, f0 + life) + 1):
        t = (f - f0) / life; k.put(f, 'location', p); eu = v.to_track_quat('Z', 'Y').to_euler('XYZ', eu) if f > f0 else v.to_track_quat('Z', 'Y').to_euler(); k.put(f, 'rotation_euler', eu); L = .10 + v.length * .7; w_ = .22 * (1 - .6 * t); k.put(f, 'scale', (w_, w_, L)); k.put(f, 'color', (1 - t, 0, 0, (1 - t) ** 1.5)); p = p + v; v.z -= G * .8; v *= .965; g_ = H(p.x, p.y) + .02
        if p.z < g_: p.z = g_; v.z = abs(v.z) * .4; v.x *= .7; v.y *= .7
    k.done(); visible(o, [(f0, min(END, f0 + life))])
# scorched ground
def scorch(t):
    p = t.n('ShaderNodeTexCoord').outputs['Object']; r = t.vmath('LENGTH', t.vmath('MULTIPLY', p, (1, 1, 0)), out=1); n = t.noise(p, 1.6, 5, .65)
    a = t.math('SUBTRACT', 1., t.smooth(t.math('ADD', r, t.math('MULTIPLY', t.math('SUBTRACT', n, .5), 2.6)), 1.5, 3.6)); return t.n('ShaderNodeMixShader', {0: t.math('MULTIPLY', a, .9), 1: t.n('ShaderNodeBsdfTransparent'), 2: t.n('ShaderNodeBsdfDiffuse', {0: (.008, .007, .006, 1)})})
scm = material('FX_Scorch', scorch); scm.surface_render_method = 'BLENDED'; m = MB(); N_ = 36; q = np.linspace(-4.6, 4.6, N_); C2 = C + Vector((0, 1.2, 0))
m.add([(x, y, H(C2.x + x, C2.y + y) + .035) for y in q for x in q], [[j * N_ + i, j * N_ + i + 1, j * N_ + N_ + i + 1, j * N_ + N_ + i] for j in range(N_ - 1) for i in range(N_ - 1)], 's')
o = add_obj('Scorch', m.mesh('Scorch', dict(s=scm)), fx); o.location = (C2.x, C2.y, 0); o.visible_shadow = False; visible(o, [(IMPACT + 3, END)])
say('impact', len(files), 'fire cards')

# cameras for fire_render.py (run it once, then build again to pick the cards up)
import json
os.makedirs(fdir, exist_ok=True); sun_ = next(o for o in bpy.data.objects if o.type == 'LIGHT' and o.data.type == 'SUN'); cj = dict(origin=list(C + Vector((0, .6, .05))), sun=list(sun_.matrix_world.to_quaternion() @ Vector((0, 0, 1))), frames={})
for f in range(IMPACT + 1, END + 1): sc.frame_set(f); c_ = sc.camera; cj['frames'][f] = dict(cam=c_.name, m=[list(q) for q in c_.matrix_world], lens=c_.data.lens)
json.dump(cj, open(os.path.join(fdir, 'cameras.json'), 'w'))

# --- output -----------------------------------------------------------------------------------
for m_ in bpy.data.materials: m_.use_transparent_shadow = False
worst = {}                                                                          # clearance report: drone to drone, drone to cable
wires = [(o.matrix_world @ v.co) for o in bpy.data.objects if o.type == 'MESH' and ('Wire' in o.name or 'Cable' in o.name or 'Line' in o.name) for v in o.data.vertices]; W_ = np.array(wires) if wires else np.zeros((1, 3)) - 999
for f in range(1, END + 1, 3):
    P = np.array([drone_pos(n, f)[0] for n in range(NDR) if n != HERO or f < IMPACT]); d = np.linalg.norm(P[:, None] - P[None], axis=2) + 99 * np.eye(len(P)); w = np.sqrt(((P[:, None] - W_[None]) ** 2).sum(2)).min(1); wn = int(w.argmin()); w = w.min(); k = shot_of(f); a = worst.setdefault(k, [99, 99, 99, 0]); q = np.unravel_index(d.argmin(), d.shape)
    if d.min() < a[0]: a[0], a[2], a[3] = round(float(d.min()), 2), f, (int(q[0]), int(q[1]))
    if w < a[1]: a[1] = round(float(w), 2); a[4:] = [('cable', wn, [round(float(c), 1) for c in P[wn]])]
say('clearance', len(W_), worst)
e = sc.eevee; e.volumetric_samples = 128; e.volumetric_end = 130; e.use_volumetric_shadows = True; e.volumetric_shadow_samples = 12
bpy.data.orphans_purge(do_recursive=True); sc.frame_set(1); sc.name = 'BSH_Checkpoint'
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(PROJ, 'Blender', '008_Checkpoint.blend'), compress=True); say('008_Checkpoint.blend saved')
