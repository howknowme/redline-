"""Environment: terrain, vegetation (GN instances), fence, props, sky. Fictional location, no real symbols."""
from common import *
import random
from mathutils import noise as mnoise

FENCE_X, ROAD_X, POLE_X = 0.0, -6.2, -13.5


# --- terrain -------------------------------------------------------------
def _vn(x, y, seed=0):
    """vectorised value noise, C1"""
    xi, yi = np.floor(x).astype(np.int64), np.floor(y).astype(np.int64)
    xf, yf = x - xi, y - yi
    u, v = xf * xf * (3 - 2 * xf), yf * yf * (3 - 2 * yf)
    def h(a, b):
        n = (a * 374761393 + b * 668265263 + seed * 1274126177) & 0xffffffff
        n = ((n ^ (n >> 13)) * 1274126177) & 0xffffffff
        return ((n ^ (n >> 16)) & 0xffff) / 65535.0
    return (h(xi, yi) * (1 - u) + h(xi + 1, yi) * u) * (1 - v) + (h(xi, yi + 1) * (1 - u) + h(xi + 1, yi + 1) * u) * v


def fbm(x, y, o=4, seed=0):
    s, a = 0, .5
    for i in range(o):
        s = s + a * _vn(x * 2 ** i, y * 2 ** i, seed + i); a *= .5
    return s


def sstep(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def road_center(y): return ROAD_X + .55 * np.sin(y * .035) + .3 * np.sin(y * .083 + 1)


def height(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float)
    far = np.maximum(sstep(np.abs(x), 28, 230), np.maximum(sstep(y, 170, 420), sstep(-y, 90, 300)))
    z = (fbm(x * .06, y * .06, 3, 5) - .45) * .9 * (1 - .75 * np.exp(-((x + 3) / 9) ** 2)) + (fbm(x * .5, y * .5, 2, 9) - .4) * .10
    z = z + far * (fbm(x * .011 + 7, y * .011, 4, 2) * 24 - 3.5)
    d = x - road_center(y); rd = np.exp(-(d / 2.1) ** 4)
    z = z * (1 - .7 * rd) - .07 * rd
    for r in (-.82, .82): z = z - .055 * np.exp(-((d - r) / .24) ** 2) * (.6 + .8 * _vn(x * 0 + r, y * .35, 3))
    z = z + .045 * np.exp(-(d / .38) ** 2)
    return z


def _axis(lo, hi, step, a, b, g=1.10):
    c = list(np.arange(lo, hi + 1e-6, step))
    s, x = step, hi
    while x < b: s *= g; x += s; c.append(x)
    s, x, l = step, lo, []
    while x > a: s *= g; x -= s; l.append(x)
    return np.array(l[::-1] + c)


def terrain(col, mats):
    X, Y = _axis(-12, 14, .22, -520, 520), _axis(-24, 75, .5, -480, 720)
    gx, gy = np.meshgrid(X, Y); z = height(gx, gy)
    n, m = len(X), len(Y)
    vs = np.stack([gx, gy, z], -1).reshape(-1, 3)
    i = (np.arange(m - 1)[:, None] * n + np.arange(n - 1)[None]).reshape(-1)
    fs = np.stack([i, i + 1, i + n + 1, i + n], 1)
    me = bpy.data.meshes.new('Terrain'); me.from_pydata(vs.tolist(), [], fs.tolist()); me.materials.append(mats['ground'])
    me.polygons.foreach_set('use_smooth', [True] * len(fs))
    d = (gx - road_center(gy)).reshape(-1)
    a = me.attributes.new('road', 'FLOAT', 'POINT'); a.data.foreach_set('value', d.astype(np.float32))
    return add_obj('Terrain', me, col)


# --- materials -------------------------------------------------------------
def env_materials():
    def wpos(t): return t.n('ShaderNodeNewGeometry').outputs['Position']

    def ground(t):
        p = wpos(t); d = t.attr('road')
        n1, n2, n3 = t.noise(p, .35, 5, .6), t.noise(p, 2.6, 5, .65), t.noise(p, 26, 4, .7)
        grass = t.mix(n2, (.032, .062, .012, 1), (.095, .125, .026, 1))
        grass = t.mix(t.smooth(n1, .42, .66), grass, (.135, .110, .040, 1))
        fieldn = t.smooth(t.noise(p, .018, 2), .46, .56)
        grass = t.mix(t.math('MULTIPLY', fieldn, t.smooth(t.n('ShaderNodeCameraData').outputs['View Distance'], 40, 120)), grass, (.19, .135, .042, 1))
        soil = t.mix(n3, (.150, .098, .058, 1), (.340, .245, .155, 1))
        soil = t.mix(t.smooth(n2, .5, .7), soil, (.14, .115, .09, 1))
        ad = t.math('ABSOLUTE', d)
        edge = t.math('ADD', ad, t.math('MULTIPLY', t.math('SUBTRACT', n2, .5), 1.6))
        road = t.math('SUBTRACT', 1., t.smooth(edge, 1.35, 2.05))
        strip = t.math('MULTIPLY', t.math('SUBTRACT', 1., t.smooth(t.math('ADD', ad, t.math('MULTIPLY', t.math('SUBTRACT', n2, .5), .5)), .12, .42)), .75)
        rut = t.math('SUBTRACT', 1., t.smooth(t.math('ABSOLUTE', t.math('SUBTRACT', ad, .82)), .13, .30))
        # tyre tread: chevrons pressed in the ruts
        py = t.xyz(p)[1]
        tread = t.math('SINE', t.math('MULTIPLY', t.math('ADD', py, t.math('MULTIPLY', t.math('ABSOLUTE', t.math('SUBTRACT', ad, .82)), 1.)), 58.))
        tread = t.math('MULTIPLY', t.smooth(tread, -.2, .5), rut)
        soil = t.mix(t.math('MULTIPLY', rut, .45), soil, (.085, .055, .034, 1))
        jag = t.math('MULTIPLY', t.math('SUBTRACT', n2, .5), .9)
        wet = t.math('MULTIPLY', t.smooth(t.math('ADD', rut, jag), .45, .75), t.smooth(t.math('ADD', t.noise(p, .34, 4, .6), t.math('MULTIPLY', jag, .25)), .56, .66))
        wet = t.math('MULTIPLY', wet, road)
        c = t.mix(road, grass, t.mix(strip, soil, grass))
        # raked sand strip under the fence: a leading line for the aerial shot
        fx = t.math('ADD', t.math('ABSOLUTE', t.xyz(p)[0]), t.math('MULTIPLY', t.math('SUBTRACT', n2, .5), .5))
        c = t.mix(t.math('SUBTRACT', 1., t.smooth(fx, .38, .68)), c, t.mix(n3, (.22, .165, .11, 1), (.40, .31, .21, 1)))
        c = t.mix(wet, c, (.030, .022, .015, 1))
        r = t.n('ShaderNodeMix', {0: wet, 2: .93, 3: .07}).outputs[0]
        h = t.math('ADD', t.math('MULTIPLY', n3, .03), t.math('ADD', t.math('MULTIPLY', n2, .05), t.math('MULTIPLY', tread, .014)))
        b = t.n('ShaderNodeBump', {'Strength': t.math('SUBTRACT', .8, t.math('MULTIPLY', wet, .78)), 'Distance': 1., 'Height': h})
        return t.n('ShaderNodeBsdfPrincipled', {'Base Color': c, 'Roughness': r, 'Normal': b, 'Specular IOR Level': .35})

    def leaf(root, tip, dry, trans=.45, k=.30):
        def b(t):
            rnd = t.n('ShaderNodeObjectInfo').outputs['Random']; h = t.attr('h')
            c = t.mix(h, root, tip)
            c = t.mix(t.math('MULTIPLY', t.smooth(rnd, .45, 1.), k * 2), c, dry)
            big = t.noise(wpos(t), .30, 2)
            c = t.mix(t.math('MULTIPLY', t.smooth(big, .4, .7), k), c, dry)
            d = t.n('ShaderNodeBsdfPrincipled', {'Base Color': c, 'Roughness': .68, 'Specular IOR Level': .16})
            tr = t.n('ShaderNodeBsdfTranslucent', {0: t.mix(.35, c, (.55, .50, .08, 1))})
            return t.n('ShaderNodeMixShader', {0: trans, 1: d, 2: tr})
        return b

    def flat(col, rough=.6, metal=0., var=.4, sc=6, bump=.25, second=None, thr=(.55, .7)):
        def b(t):
            p = t.n('ShaderNodeTexCoord').outputs['Object']; n = t.noise(p, sc, 5, .65); f = t.noise(p, sc * 9, 3)
            c = t.mix(t.math('MULTIPLY', n, var), col, tuple(x * .45 for x in col[:3]) + (1,)); m = metal; r = rough
            if second:
                k = t.smooth(t.math('ADD', n, t.math('MULTIPLY', t.math('SUBTRACT', f, .5), .25)), *thr)
                c = t.mix(k, c, second); m = t.math('MULTIPLY', t.math('SUBTRACT', 1., k), metal); r = t.math('ADD', rough, t.math('MULTIPLY', k, .3))
            return t.n('ShaderNodeBsdfPrincipled', {'Base Color': c, 'Roughness': r, 'Metallic': m, 'Normal': t.n('ShaderNodeBump', {'Strength': bump, 'Distance': .01, 'Height': f})})
        return b
    emi = lambda c, s: (lambda t: t.n('ShaderNodeEmission', {0: c, 1: s}))
    rust = (.16, .055, .022, 1)
    M = lambda n, b, **k: material('ENV_' + n, b, **k)
    return dict(
        ground=M('Ground', ground),
        grass=M('Grass', leaf((.012, .024, .005, 1), (.115, .215, .030, 1), (.30, .250, .070, 1), .55, .22)),
        drygrass=M('DryGrass', leaf((.05, .05, .015, 1), (.42, .32, .14, 1), (.50, .36, .15, 1), .5)),
        leaves=M('Leaves', leaf((.020, .042, .010, 1), (.070, .105, .022, 1), (.15, .115, .026, 1), .4, .22)),
        leaves2=M('LeavesDark', leaf((.012, .028, .010, 1), (.036, .065, .020, 1), (.09, .08, .022, 1), .3, .2)),
        daisy=M('PetalWhite', leaf((.75, .74, .68, 1), (.85, .84, .8, 1), (.8, .7, .55, 1), .4, .1)),
        yellow=M('PetalYellow', leaf((.8, .42, .03, 1), (.85, .55, .04, 1), (.8, .4, .03, 1), .3, .1)),
        blue=M('PetalBlue', leaf((.09, .10, .55, 1), (.18, .20, .75, 1), (.30, .16, .55, 1), .4, .1)),
        poppy=M('PetalRed', leaf((.35, .02, .01, 1), (.65, .05, .02, 1), (.5, .06, .02, 1), .5, .1)),
        bark=M('Bark', flat((.11, .080, .055, 1), .9, sc=5, bump=.8)),
        wood=M('WeatheredWood', flat((.20, .155, .115, 1), .85, sc=3, bump=.6)),
        stone=M('Stone', flat((.24, .22, .195, 1), .85, sc=4, bump=.7)),
        concrete=M('Concrete', flat((.36, .345, .32, 1), .88, sc=3, bump=.45, second=(.14, .13, .10, 1), thr=(.6, .8))),
        galv=M('Galvanised', flat((.42, .44, .45, 1), .42, .9, sc=5, bump=.12, second=rust, thr=(.66, .76))),
        paint=M('AgedPaint', flat((.075, .115, .095, 1), .48, .1, sc=4, bump=.2, second=rust, thr=(.60, .68))),
        steel=M('Steel', flat((.30, .31, .32, 1), .4, .95, sc=8, second=rust, thr=(.66, .78))),
        wall=M('PanelWall', flat((.40, .39, .36, 1), .65, sc=1.2, bump=.1, second=(.20, .17, .13, 1), thr=(.62, .85))),
        roof=M('Roof', flat((.10, .115, .125, 1), .5, .5, sc=2)),
        sign=M('SignWhite', flat((.72, .72, .69, 1), .4, sc=5, var=.2, second=rust, thr=(.72, .78))),
        sign_o=M('SignOrange', flat((.78, .16, .02, 1), .42, sc=5, var=.2)),
        ink=M('SignInk', flat((.02, .022, .026, 1), .5)),
        window=M('Window', lambda t: t.n('ShaderNodeBsdfPrincipled', {'Base Color': (.01, .013, .017, 1), 'Roughness': .06, 'Specular IOR Level': .9, 'Emission Color': (1, .55, .2, 1), 'Emission Strength': .12})),
        lamp=M('LampGlow', emi((1, .62, .28, 1), 9)), beacon=M('Beacon', emi((1, .05, .02, 1), 8)),
        dust=M('Dust', emi((1, .66, .34, 1), 1.1), haze=False),
    )


# --- vegetation prototypes ---------------------------------------------------
def blade(mb, x, y, h, w, az, bend, mat, seg=3, base=0.):
    dx, dy = math.cos(az), math.sin(az); vs, hs = [], []
    for i in range(seg + 1):
        t = i / seg; o = bend * h * t ** 2; z = h * t * (1 - .35 * bend * t)
        ww = w * (1 - t ** 1.6) * .5
        if i == seg: vs.append((x + dx * o, y + dy * o, base + z)); hs.append(1.)
        else:
            vs += [(x + dx * o - dy * ww, y + dy * o + dx * ww, base + z), (x + dx * o + dy * ww, y + dy * o - dx * ww, base + z)]; hs += [t, t]
    fs = [[2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2] for i in range(seg - 1)] + [[2 * seg - 2, 2 * seg - 1, 2 * seg]]
    mb.add(vs, fs, mat, h=hs)


def clump(r, n, rad, h0, h1, w, mat='grass', dry=.12, seg=3, seeds=0):
    m = MB()
    for _ in range(n):
        a, q = r.uniform(0, 6.28), rad * math.sqrt(r.random())
        blade(m, q * math.cos(a), q * math.sin(a), r.uniform(h0, h1), w * r.uniform(.7, 1.3), r.uniform(0, 6.28), r.uniform(.1, .75), 'drygrass' if r.random() < dry else mat, seg)
    for _ in range(seeds):
        a, q = r.uniform(0, 6.28), rad * math.sqrt(r.random()); x, y = q * math.cos(a), q * math.sin(a); H = h1 * r.uniform(1.15, 1.6)
        lx, ly = r.uniform(-.12, .12), r.uniform(-.12, .12)
        m.tube([(x, y, 0), (x + lx * .4, y + ly * .4, H * .6), (x + lx, y + ly, H)], .0013, 'drygrass', sides=3, cap=False)
        for k in range(30):
            t = k / 30; blade(m, x + lx * (.85 + .15 * t), y + ly * (.85 + .15 * t), .017, .0042, k * 2.4, .45, 'drygrass', 2, base=H * (.86 + .14 * t))
    return m


def flower(r, kind):
    m = MB()
    for _ in range(r.randint(3, 6)):
        a, q = r.uniform(0, 6.28), .16 * math.sqrt(r.random()); x, y = q * math.cos(a), q * math.sin(a); H = r.uniform(.35, .62)
        lx, ly = r.uniform(-.08, .08), r.uniform(-.08, .08)
        m.tube([(x, y, 0), (x + lx * .4, y + ly * .4, H * .6), (x + lx, y + ly, H)], .0018, 'grass', sides=4, cap=False)
        for k in range(5): blade(m, x + lx * .1 * k, y + ly * .1 * k, .13, .014, r.uniform(0, 6.28), .8, 'grass', 2, base=H * .12 * k)
        M = T(x + lx, y + ly, H, rx=r.uniform(-28, 28), ry=r.uniform(-28, 28))
        np_, pl, pw = {'daisy': (14, .026, .0085), 'blue': (10, .021, .011), 'poppy': (5, .032, .036), 'yellow': (8, .016, .012)}[kind]
        for k in range(np_):
            R = M @ Matrix.Rotation(k * 6.2832 / np_ + r.uniform(-.1, .1), 4, 'Z'); up = .35 if kind == 'poppy' else .12
            m.add([(.004, -pw * .25, 0), (.004, pw * .25, 0), (pl * .65, pw * .5, pl * up * .7), (pl, pw * .2, pl * up), (pl, -pw * .2, pl * up), (pl * .65, -pw * .5, pl * up * .7)], [[0, 5, 4, 3, 2, 1]], kind, R, h=[0, 0, .6, 1, 1, .6])
        m.lathe([(0, -.002), (.0055, 0), (.005, .004), (0, .006)], 'yellow' if kind != 'poppy' else 'ink', M, 8)
    return m


def tree(r, H, spread, leaves, mat, lsize, conic=False):
    m = MB(); tips = []
    def branch(p, d, L, rad, lvl):
        pts, q, v = [p], p.copy(), d.copy(); n = 5
        for i in range(n):
            v = (v + Vector((r.uniform(-.2, .2), r.uniform(-.2, .2), r.uniform(-.05, .16)))).normalized(); q = q + v * L / n; pts.append(q)
        m.tube(pts, list(np.linspace(rad, rad * .45, n + 1)), 'bark', sides=7 if lvl == 0 else 4, cap=False)
        if lvl >= 2:
            tips.extend((x, L * .42) for x in pts[2:]); return
        for i in range(9 if lvl == 0 else 5):
            t = r.uniform(.30, 1.) if lvl == 0 else r.uniform(.35, 1.); s = pts[min(int(t * n), n)]
            a = r.uniform(0, 6.28); w = (Vector((math.cos(a), math.sin(a), r.uniform(.15, .8)))).normalized()
            shrink = (1.25 - t) if conic else 1.
            branch(s, (w * spread + v * .35).normalized(), L * r.uniform(.38, .58) * (shrink if lvl == 0 else 1), rad * (1 - .5 * t) * .5, lvl + 1)
        tips.append((pts[-1], L * .3))
    branch(Vector((0, 0, -.2)), Vector((0, 0, 1)), H * .78, H * .022, 0)
    top = max(p.z for p, _ in tips)
    for _ in range(leaves):
        p, s = r.choice(tips); g = Vector((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, .8))); g *= s * .40 * min(1, 1.7 / (g.length + .01)); c = p + g
        n = (g.normalized() * .6 + Vector((r.uniform(-1, 1), r.uniform(-1, 1), r.uniform(-.3, 1)))).normalized()
        u = n.orthogonal().normalized(); w = n.cross(u); a = r.uniform(0, 6.28); u, w = u * math.cos(a) + w * math.sin(a), w * math.cos(a) - u * math.sin(a)
        L = lsize * r.uniform(.6, 1.3)
        hh = min(max(c.z / top, 0), 1) * .6 + .4 * min(g.length / (s + .01), 1)
        m.add([c - u * L * .5, c + w * L * .28 + n * L * .08, c + u * L * .5, c - w * L * .28 + n * L * .08], [[0, 1, 2, 3]], mat, h=[hh] * 4)
    return m


def rock(r, s):
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=s); o = Vector((r.uniform(0, 90),) * 3); q = Vector((r.uniform(.8, 1.3), r.uniform(.7, 1.1), r.uniform(.45, .75)))
    for v in bm.verts:
        v.co *= 1 + .55 * mnoise.noise(v.co / s * .9 + o) + .18 * mnoise.noise(v.co / s * 2.6 + o); v.co = Vector(a * b for a, b in zip(v.co, q))
    m = MB(); m.add_bm(bm, 'stone'); return m


# --- GN scatter ----------------------------------------------------------------
def scatter(name, protos, pts, col, mats, wind=0., angle=180):
    """pts: list of (x, y, z, rot, scale, proto index). GN: Instance on Points + wind driven by Scene Time."""
    lib = collection(name + '_Protos', bpy.data.collections['Prototypes'])
    for i, p in enumerate(protos): add_obj(f'{name}_{i:02d}', p.mesh(f'{name}_{i:02d}', mats, angle=angle), lib)
    me = bpy.data.meshes.new(name + '_Points'); A = np.array(pts, float); me.from_pydata(A[:, :3].tolist(), [], [])
    for k, i in (('rot', 3), ('scl', 4)):
        at = me.attributes.new(k, 'FLOAT', 'POINT'); at.data.foreach_set('value', A[:, i].astype(np.float32))
    at = me.attributes.new('idx', 'INT', 'POINT'); at.data.foreach_set('value', A[:, 5].astype(np.int32))
    o = add_obj(name, me, col)
    if name in ('Grass_LOD1', 'Grass_LOD2', 'Flowers', 'Stones'):   # shadows dominate the frame time; these are too small or far
        for q in list(lib.objects) + [o]: q.visible_shadow = False
    g = bpy.data.node_groups.new('GN_' + name, 'GeometryNodeTree'); g.is_modifier = True
    g.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry'); g.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    t = NT(g); gi, go = t.n('NodeGroupInput'), t.n('NodeGroupOutput')
    def na(n, ty='FLOAT'):
        nd = t.n('GeometryNodeInputNamedAttribute', {0: n}, data_type=ty); return next(s for s in nd.outputs if s.enabled)
    ci = t.n('GeometryNodeCollectionInfo', {'Separate Children': True, 'Reset Children': True}); ci.inputs['Collection'].default_value = lib
    rx = ry = 0.
    if wind:
        tm = t.n('GeometryNodeInputSceneTime').outputs['Seconds']; pos = t.n('GeometryNodeInputPosition')
        gust = t.noise(t.vmath('ADD', t.vmath('SCALE', pos, scale=.11), t.n('ShaderNodeCombineXYZ', {0: t.math('MULTIPLY', tm, .30), 1: t.math('MULTIPLY', tm, -.12)})), 1., 1.)
        flut = t.math('SINE', t.math('ADD', t.math('MULTIPLY', tm, 3.1), t.math('MULTIPLY', na('rot'), 5.)))
        rx = t.math('MULTIPLY', t.math('ADD', t.math('SUBTRACT', gust, .42), t.math('MULTIPLY', flut, .05)), wind); ry = t.math('MULTIPLY', rx, 1.6)
    # lean is applied in world axes after the random spin
    lean = t.n('FunctionNodeEulerToRotation', {0: t.n('ShaderNodeCombineXYZ', {0: rx, 1: ry})})
    spin = t.n('FunctionNodeEulerToRotation', {0: t.n('ShaderNodeCombineXYZ', {2: na('rot')})})
    rot = t.n('FunctionNodeRotateRotation', {0: spin, 1: lean}, rotation_space='GLOBAL')
    ip = t.n('GeometryNodeInstanceOnPoints', {'Points': t.n('GeometryNodeMeshToPoints', {0: gi.outputs[0]}), 'Instance': ci, 'Pick Instance': True, 'Instance Index': na('idx', 'INT'), 'Rotation': rot, 'Scale': na('scl')})
    t.set(go, 0, ip)
    o.modifiers.new('Scatter', 'NODES').node_group = g
    return o


def points(r, x0, x1, y0, y1, dens, n_proto, s0, s1, keep=None, weights=None):
    n = int((x1 - x0) * (y1 - y0) * dens); X, Y = r.uniform(x0, x1, n), r.uniform(y0, y1, n)
    d = np.abs(X - road_center(Y)); k = (d > 1.75 + .5 * r.random(n)) | ((d < .30) & (r.random(n) < .5)); k &= np.abs(X - FENCE_X) > .30 + .3 * r.random(n)
    if keep is not None: k &= keep(X, Y)
    X, Y = X[k], Y[k]; n = len(X); patchy = _vn(X * .45, Y * .45, 21)
    s = r.uniform(s0, s1, n) * (.65 + .6 * patchy) * np.where(np.abs(X - road_center(Y)) < 2.4, .45, 1)
    return np.stack([X, Y, height(X, Y) - .01, r.uniform(0, 6.28, n), s, r.choice(n_proto, n, p=weights)], 1)


ZONES = [(-3.5, 13, -11, 13), (-1.5, 9, 19.5, 37)]          # dense LOD0 grass, in front of the ground cameras
CLEAR = [(4.9, -11.6, 1.0), (7.5, 20.4, 1.0), (-19, 62, 5.5), (15.5, 84, 4)]   # lenses and buildings


def in_zone(x, y): return np.any([(x > a) & (x < b) & (y > c) & (y < d) for a, b, c, d in ZONES], 0)


def not_clear(x, y): return np.all([(x - a) ** 2 + (y - b) ** 2 > q * q for a, b, q in CLEAR], 0)


def vegetation(col, mats):
    r, R = random.Random(4), np.random.default_rng(4)
    # LOD0
    P = [clump(r, 34, .15, .22, .50, .0065, seg=4) for _ in range(3)] + [clump(r, 22, .13, .30, .62, .0060, dry=.5, seg=4, seeds=5), clump(r, 40, .19, .10, .24, .0075, dry=.05)]
    a = np.concatenate([points(R, *z, 17, 5, .8, 1.35, not_clear, [.27, .24, .2, .11, .18]) for z in ZONES])
    scatter('Grass_LOD0', P, a, col, mats, wind=.55)
    # LOD1
    P = [clump(r, 46, .42, .20, .48, .013, seg=2) for _ in range(3)] + [clump(r, 34, .38, .28, .60, .012, dry=.55, seg=2, seeds=3)]
    a = points(R, -30, 32, -45, 120, 2.6, 4, .85, 1.4, lambda x, y: ~in_zone(x, y) & not_clear(x, y), [.3, .27, .25, .18])
    scatter('Grass_LOD1', P, a, col, mats, wind=.5)
    # LOD2
    P = [clump(r, 34, 1.1, .30, .65, .050, seg=1, dry=.2) for _ in range(3)]
    a = np.concatenate([points(R, -110, 110, -80, 230, .33, 3, .9, 1.7, lambda x, y: (np.abs(x - 1) > 30) | (y > 119) | (y < -44))])
    scatter('Grass_LOD2', P, a, col, mats, wind=0)
    # flowers
    F = [flower(r, k) for k in ('daisy', 'daisy', 'blue', 'poppy', 'yellow', 'yellow')]; bed = lambda x, y: (_vn(x * .16, y * .16, 33) > .50) & not_clear(x, y)
    a = np.concatenate([points(R, *z, 2.6, 6, 1.0, 1.5, bed) for z in ZONES] + [points(R, -25, 28, -30, 100, .35, 6, 1., 1.7, lambda x, y: bed(x, y) & ~in_zone(x, y))])
    scatter('Flowers', F, a, col, mats, wind=.6)
    # bushes, trees
    B = [tree(r, 1.9, 1.5, 1500, 'leaves', .10), tree(r, 1.4, 1.7, 1300, 'leaves2', .09), tree(r, 2.4, 1.2, 1700, 'leaves', .11)]
    a = np.concatenate([points(R, 13, 45, -40, 130, .016, 3, .7, 1.5, not_clear), points(R, -46, -16.5, -40, 130, .018, 3, .7, 1.6, not_clear)])
    a[:, 2] -= .1; scatter('Bushes', B, a, col, mats, wind=.10)
    def forest(k, q):
        return [tree(r, 11, 1.25, int(9500 * k), 'leaves', .33 * q), tree(r, 9, 1.4, int(8500 * k), 'leaves2', .31 * q), tree(r, 13, 1.1, int(10500 * k), 'leaves', .34 * q), tree(r, 15, .55, int(8500 * k), 'leaves2', .31 * q, True)]
    belts = [points(R, -78, -52, -120, 230, .016, 4, .8, 1.25), points(R, 58, 84, -120, 230, .015, 4, .8, 1.25), points(R, -240, 240, 238, 275, .012, 4, .8, 1.3, lambda x, y: np.abs(x + 45) > 34),
             points(R, -200, 200, -190, -140, .010, 4, .8, 1.3), points(R, -45, 50, 95, 225, .0009, 4, .6, .95, lambda x, y: np.abs(x) > 24), points(R, -330, 330, 280, 520, .0011, 4, .9, 1.5)]
    a = np.concatenate(belts); a[:, 4] = np.clip(a[:, 4], .55, 1.5); a[:, 2] -= .15
    near = (np.abs(a[:, 0]) < 90) & (a[:, 1] > -60) & (a[:, 1] < 130)
    scatter('Trees_LOD0', forest(1., 1.), a[near], col, mats); scatter('Trees_LOD1', forest(.22, 2.1), a[~near], col, mats)
    # stones
    S = [rock(r, s) for s in (.05, .08, .14, .26)]
    n = 2600; Y = R.uniform(-30, 110, n); X = road_center(Y) + R.normal(0, 1.5, n)
    a = np.stack([X, Y, height(X, Y), R.uniform(0, 6.28, n), R.uniform(.12, .6, n), R.choice(3, n)], 1)
    b = points(R, -24, 26, -30, 110, .035, 4, .6, 1.5, not_clear)
    scatter('Stones', S, np.concatenate([a, b]), col, mats, angle=50)


# --- built objects --------------------------------------------------------------
def H(x, y): return float(height(x, y))


def fence_panel(hero):
    """3 m bay: post with base plate, rails, chain-link, concrete footing."""
    m = MB(); L, Z0, Z1 = 3.0, .12, 2.12; s = 24 if hero else 8
    m.rbox(.40, .40, .50, 'concrete', T(0, 0, -.13), .025, 3 if hero else 1)
    m.rbox(.20, .20, .012, 'galv', T(0, 0, .126), .003, 1)
    m.rbox(.07, .07, 2.36, 'paint', T(0, 0, 1.30), .008, 2 if hero else 1)
    m.lathe([(.046, 0), (.046, .012), (.03, .03), (0, .036)], 'galv', T(0, 0, 2.48), s)
    m.tube([(0, 0, 2.42), (.10, 0, 2.62), (.24, 0, 2.78)], .018, 'paint', sides=8)
    for k in range(3): m.tube([(.08 + .07 * k, y, 2.58 + .085 * k) for y in np.linspace(0, L, 5)], .0028, 'galv', sides=4, cap=False)
    for z in (Z0, 1.12, Z1): m.tube([(0, .035, z), (0, L - .035, z)], .021 if z != 1.12 else .013, 'paint', sides=s // 2)
    if hero:
        for x in (-.075, .075):
            for y in (-.075, .075): m.bolt(.011, 'steel', T(x, y, .132))
        for z in (Z0, 1.12, Z1):
            for y in (.035, L - .035):  # collars and weld beads
                m.lathe([(.022, -.02), (.029, -.017), (.029, .017), (.022, .02)], 'galv', T(0, y + (.02 if y < 1 else -.02), z, rx=90), 20)
                m.lathe([(.030, -.004), (.034, 0), (.030, .004)], 'steel', T(0, y, z, rx=90), 12)
            m.bolt(.007, 'steel', T(.036, 0, z, ry=90)); m.bolt(.007, 'steel', T(-.036, 0, z, ry=-90))
    # chain link: two families of wires, zig-zag over/under for the hero LOD
    c = .075 if hero else .11; wr = .0021 if hero else .0024; hz = Z1 - Z0 - .04
    for sg in (1, -1):
        k = -int(hz / c) - 1
        while k * c < L:
            y0 = k * c; a, b = max(0, -y0 if sg > 0 else -y0), min(hz, L - y0)
            if b - a > .02:
                n = max(2, int((b - a) / (c / 2)) + 1) if hero else 2
                q = np.linspace(a, b, n); X = [sg * .0026 * (1 if (i % 2) else -1) if hero else sg * .001 for i in range(n)]
                m.tube([(X[i], y0 + q[i], Z0 + .02 + (q[i] if sg > 0 else hz - q[i])) for i in range(n)], wr, 'galv', sides=4 if hero else 3, cap=False)
            k += 1
    return m


def sign(txts, w, h, orange=False):
    import drone
    m = MB(); m.rbox(.004, w, h, 'sign', bev=.0015, seg=1); m.rbox(.0045, w, h * .20, 'sign_o', T(.0003, 0, h * .37), .0015, 1)
    for x in (.0026,):
        for t, s, z in txts: drone.text_geo(t, s, T(x, 0, z, rx=90, rz=90), m, 'ink', .0002)
    for y in (-w * .45, w * .45):
        for z in (-h * .44, h * .44): m.bolt(.006, 'steel', T(.002, y, z, ry=90))
    return m


def structures(col, mats):
    c = collection('Fence', col)
    me = {h: fence_panel(h).mesh('FencePanel_' + ('LOD0' if h else 'LOD1'), mats, angle=40) for h in (True, False)}
    for i in range(-32, 95):
        y = i * 3.0; hero = -12 <= y <= 48
        o = add_obj(f'Fence_{i:03d}', me[hero], c); o.location = (FENCE_X, y, H(0, y) - .04)
        o.rotation_euler = (math.atan2(H(0, y + 3) - H(0, y), 3.0), 0, 0)
    sg = [sign([('ZONE 7', .15, .02), ('SILENT HORIZON', .062, -.115), ('AUTOMATED AIR SURVEY', .034, -.19)], .75, .5).mesh('Sign_A', mats), sign([('SECTOR', .07, .05), ('07-B', .17, -.09)], .52, .46).mesh('Sign_B', mats)]
    for k, y in enumerate((-4.5, 13.5, 28.5, 43.5, 67.5, 91.5)):
        o = add_obj(f'FenceSign_{k}', sg[k % 2], c); o.location = (.032, y, H(0, y) + 1.52)
    p = collection('Props', col)
    # power line
    m = MB()
    m.tube([(0, 0, -.8), (0, 0, 4), (0, 0, 8.6)], [.15, .13, .10], 'wood', sides=14)
    for z, w in ((8.1, 2.2), (7.3, 1.7)):
        m.rbox(w, .10, .12, 'wood', T(0, .11, z), .008, 1)
        for sx in (-1, 1): m.tube([(sx * w * .36, .11, z - .03), (0, .10, z - .62)], .012, 'steel', sides=6)
        for x in (-w * .46, -w * .2, w * .2, w * .46): m.lathe([(.012, 0), (.012, .05), (.045, .06), (.05, .08), (.03, .10), (.045, .115), (.045, .135), (.022, .15), (.022, .165), (0, .17)], 'sign', T(x, .11, z + .06), 14)
    for z in np.arange(1.2, 7, .45): m.tube([(-.13 if int(z / .45) % 2 else .13, -.02, z), (-.24 if int(z / .45) % 2 else .24, -.02, z + .02)], .009, 'steel', sides=5)
    m.rbox(.34, .30, .55, 'galv', T(0, -.28, 5.6), .02, 2)
    pole = m.mesh('PowerPole', mats, angle=40); ys = list(range(-104, 330, 31)); base = [(POLE_X + .4 * math.sin(y), y, H(POLE_X, y)) for y in ys]
    for i, b in enumerate(base): o = add_obj(f'PowerPole_{i:02d}', pole, p); o.location = b; o.rotation_euler = (math.radians(1.3 * math.sin(i * 2.1)), math.radians(1.2 * math.sin(i * 3.3)), 0)
    w = MB()
    for a, b in zip(base, base[1:]):
        for z, ww in ((8.33, 2.2), (7.53, 1.7)):
            for x in (-ww * .46, -ww * .2, ww * .2, ww * .46):
                w.tube([(a[0] + (b[0] - a[0]) * t + x, a[1] + .11 + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t + z - .85 * 4 * t * (1 - t) * (1 + .1 * math.sin(x * 9))) for t in np.linspace(0, 1, 13)], .011, 'ink', sides=4, cap=False)
    add_obj('PowerLines', w.mesh('PowerLines', mats), p)
    # lamps along the fence (road side)
    m = MB(); m.rbox(.34, .34, .3, 'concrete', T(0, 0, 0), .02, 2); m.tube([(0, 0, .1), (0, 0, 3), (0, 0, 5.0), (-.12, 0, 5.35), (-.55, 0, 5.55), (-1.05, 0, 5.58)], [.06, .05, .045, .04, .035, .03], 'galv', sides=14)
    m.rbox(.55, .20, .07, 'paint', T(-1.25, 0, 5.57), .02, 3); m.rbox(.42, .14, .012, 'lamp', T(-1.27, 0, 5.531), .003, 1); m.rbox(.02, .12, .34, 'ink', T(.052, 0, .85), .004, 1)
    lamp = m.mesh('LampPost', mats, angle=40)
    for k, y in enumerate(range(-52, 200, 28)): o = add_obj(f'Lamp_{k:02d}', lamp, p); x = float(road_center(y)) - 3.1; o.location = (x, y, H(x, y)); o.rotation_euler.z = math.pi
    # observation tower
    m = MB(); hh = 9.0
    leg = lambda sx, sy, z: Vector((sx * (1.7 - .075 * z), sy * (1.7 - .075 * z), z))
    for sx in (-1, 1):
        for sy in (-1, 1): m.rbox(.6, .6, .5, 'concrete', T(sx * 1.7, sy * 1.7, .0), .03, 2); m.tube([leg(sx, sy, 0), leg(sx, sy, hh)], .075, 'paint', sides=8)
    for k in range(5):
        z0, z1 = k * 1.8, (k + 1) * 1.8
        for a, b in (((-1, -1), (1, -1)), ((1, -1), (1, 1)), ((1, 1), (-1, 1)), ((-1, 1), (-1, -1))):
            m.tube([leg(*a, z0), leg(*b, z1)], .028, 'paint', sides=6); m.tube([leg(*b, z0), leg(*a, z1)], .028, 'paint', sides=6); m.tube([leg(*a, z1), leg(*b, z1)], .035, 'paint', sides=6)
    m.rbox(3.5, 3.5, .14, 'steel', T(0, 0, hh), .02, 1); m.rbox(2.3, 2.3, 1.0, 'wall', T(0, 0, hh + .57), .03, 1); m.rbox(2.24, 2.24, .95, 'window', T(0, 0, hh + 1.5), .02, 1)
    for sx in (-1, 0, 1):
        for sy in (-1, 0, 1):
            if sx or sy: m.rbox(.09, .09, 1.0, 'wall', T(sx * 1.11, sy * 1.11, hh + 1.5), .01, 1)
            if sx or sy: m.tube([(sx * 1.7, sy * 1.7, hh), (sx * 1.7, sy * 1.7, hh + 1.1)], .022, 'galv', sides=6)
    for z in (.55, 1.1): m.tube([(1.7, 1.7, hh + z), (-1.7, 1.7, hh + z), (-1.7, -1.7, hh + z), (1.7, -1.7, hh + z), (1.7, 1.7, hh + z)], .022, 'galv', sides=6)
    m.rbox(3.0, 3.0, .14, 'roof', T(0, 0, hh + 2.1), .03, 2); m.rbox(2.1, 2.1, .16, 'roof', T(0, 0, hh + 2.24), .05, 2)
    m.tube([(.6, .6, hh + 2.3), (.6, .6, hh + 4.4)], [.025, .010], 'galv', sides=6); m.lathe([(.05, 0), (.05, .08), (0, .13)], 'beacon', T(-.6, -.6, hh + 2.32), 14); m.lathe([(.30, 0), (.26, .10), (0, .17)], 'sign', T(.1, -.9, hh + 2.75, rx=70), 24)
    for sx in (-.2, .2): m.tube([(sx, -1.95, 0), (sx, -1.35, hh)], .02, 'galv', sides=6)
    for k in range(28): q = k / 28; m.tube([(-.2, -1.95 + .6 * q, hh * q + .2), (.2, -1.95 + .6 * q, hh * q + .2)], .011, 'galv', sides=5)
    tw = m.mesh('ObservationTower', mats, angle=40)
    for k, (x, y, rz) in enumerate(((15.5, 84, 12), (-24, 150, -8), (22, 215, 5), (20, -75, 0))): o = add_obj(f'Tower_{k}', tw, p); o.location = (x, y, H(x, y) - .05); o.rotation_euler.z = math.radians(rz)
    # technical building
    m = MB(); m.rbox(5.4, 3.8, .5, 'concrete', T(0, 0, 0), .03, 1); m.rbox(5, 3.4, 2.7, 'wall', T(0, 0, 1.55), .03, 2)
    for k in range(17): m.rbox(.05, .03, 2.6, 'wall', T(-2.4 + .3 * k, -1.71, 1.55), .008, 1); m.rbox(.05, .03, 2.6, 'wall', T(-2.4 + .3 * k, 1.71, 1.55), .008, 1)
    for k in range(11): m.rbox(.03, .05, 2.6, 'wall', T(2.51, -1.5 + .3 * k, 1.55), .008, 1); m.rbox(.03, .05, 2.6, 'wall', T(-2.51, -1.5 + .3 * k, 1.55), .008, 1)
    m.rbox(5.6, 4.0, .14, 'roof', T(0, 0, 2.98, ry=2), .03, 2); m.rbox(.05, .95, 2.05, 'paint', T(2.55, -.7, 1.28), .012, 2); m.rbox(.07, .03, .14, 'steel', T(2.60, -.36, 1.25), .008, 1)
    m.rbox(.05, .95, .62, 'window', T(2.55, .8, 1.85), .01, 1); m.rbox(.10, 1.05, .05, 'galv', T(2.56, .8, 1.51), .01, 1)
    for k in range(6): m.rbox(.62, .02, .035, 'galv', T(.8, -1.76, 2.05 + .07 * k, rx=25), .003, 1)
    m.rbox(.95, .42, .75, 'sign', T(-1.2, -2.0, .75), .03, 2); m.lathe([(.27, 0), (.27, .03), (.24, .035), (.05, .035), (0, .04)], 'ink', T(-1.1, -2.215, .75, rx=90), 24)
    m.tube([(-2, 1, 3), (-2, 1, 6.2)], [.03, .014], 'galv', sides=6); m.lathe([(.36, 0), (.32, .09), (.18, .16), (0, .19)], 'sign', T(-1.3, .4, 3.5, ry=55, rx=15), 28); m.tube([(-1.3, .4, 3), (-1.3, .4, 3.5)], .03, 'galv', sides=6)
    m.lathe([(.05, 0), (.05, .1), (0, .14)], 'lamp', T(2.6, -.7, 2.45), 12)
    b = m.mesh('TechBuilding', mats, angle=40)
    for k, (x, y, rz) in enumerate(((-19, 62, 6), (-21, -34, -4), (12, 176, 30))): o = add_obj(f'TechBuilding_{k}', b, p); o.location = (x, y, H(x, y) + .05); o.rotation_euler.z = math.radians(rz)
    # road signs
    m = MB(); m.tube([(0, 0, -.2), (0, 0, 2.45)], .03, 'galv', sides=10)
    s = sign([('SURVEY ROAD', .10, .015), ('KEEP CLEAR', .075, -.12)], .95, .5); m.merge(s, T(0, -.036, 2.1, rz=-90)); m.rbox(.06, .05, .04, 'steel', T(0, -.015, 2.2), .004, 1)
    rs = m.mesh('RoadSign', mats)
    for k, y in enumerate((-2, 34, 72, 120)): o = add_obj(f'RoadSign_{k}', rs, p); x = float(road_center(y)) + 2.7; o.location = (x, y, H(x, y)); o.rotation_euler.z = math.radians(5 * (-1) ** k)
    # delineators
    m = MB(); m.rbox(.11, .045, .95, 'sign', T(0, 0, .42), .012, 2); m.rbox(.115, .05, .12, 'sign_o', T(0, 0, .74), .012, 2); m.rbox(.115, .05, .05, 'ink', T(0, 0, .60), .008, 1); dl = m.mesh('Delineator', mats)
    for k in range(-6, 24): x = float(road_center(k * 9. + 3)) - 2.5; o = add_obj(f'Delineator_{k+6:02d}', dl, p); o.location = (x, k * 9. + 3, H(x, k * 9. + 3)); o.rotation_euler = (0, math.radians(4 * math.sin(k * 5)), 0)


def dust(col, mats):
    R = np.random.default_rng(8)
    for n, (x0, x1, y0, y1, z1) in enumerate(((0, 10, -10, 4, 4.), (-1, 9, 21, 33, 3.5))):
        m = MB()
        for _ in range(420):
            s = R.uniform(.0012, .0036); c = (R.uniform(x0, x1), R.uniform(y0, y1), R.uniform(.4, z1)); m.lathe([(0, -s), (s * .9, -s * .3), (s * .9, s * .3), (0, s)], 'dust', T(*c), 5)
        o = add_obj(f'Dust_{n}', m.mesh(f'Dust_{n}', mats), col); o.visible_shadow = False
        frame_driver(o, 'location', 'frame*0.0022', 0); frame_driver(o, 'location', '0.12*sin(frame*0.021)', 2)


# --- sky ---------------------------------------------------------------------
def sky(sc):
    w = bpy.data.worlds.new('BSH_Sky'); sc.world = w; w.use_nodes = True; t = NT(w.node_tree)
    d = t.vmath('NORMALIZE', t.n('ShaderNodeTexCoord').outputs['Generated']); x, y, z = t.xyz(d)
    s = t.vmath('DOT_PRODUCT', d, tuple(SUN), out=1); sp = t.math('MAXIMUM', s, 0.)
    up = t.math('MAXIMUM', z, 0.)
    warm = t.ramp(up, [(0, (1.10, .50, .20)), (.07, (1.05, .58, .30)), (.17, (.72, .54, .46)), (.34, (.33, .41, .55)), (.62, (.13, .23, .42)), (1, (.06, .13, .30))])
    cool = t.ramp(up, [(0, (.50, .42, .46)), (.08, (.52, .43, .48)), (.20, (.38, .42, .55)), (.45, (.17, .27, .46)), (1, (.06, .13, .30))])
    c = t.mix(t.smooth(s, -.35, .85), cool, warm)
    glow = t.math('ADD', t.math('MULTIPLY', t.math('POWER', sp, 14.), .55), t.math('MULTIPLY', t.math('POWER', sp, 220.), 1.6))
    c = t.mix(1., c, t.mix(1., (1., .56, .24, 1), t.n('ShaderNodeCombineColor', {0: glow, 1: glow, 2: glow}), 'MULTIPLY'), 'ADD')
    # clouds on a virtual plane, slowly drifting, lit from the sun side
    den = t.math('ADD', up, .09); P = t.n('ShaderNodeCombineXYZ', {0: t.math('DIVIDE', x, den), 1: t.math('DIVIDE', y, den)}); drift = t.n('ShaderNodeValue'); frame_driver(drift.outputs[0], 'default_value', 'frame*0.00042')
    q = t.vmath('ADD', t.vmath('MULTIPLY', P, (.62, .95, 1)), t.n('ShaderNodeCombineXYZ', {0: drift, 1: t.math('MULTIPLY', drift, .4), 2: t.math('MULTIPLY', drift, .5)}))
    def dens(v): return t.noise(v, 1.25, 7, .60, .35)
    n1, n2 = dens(q), dens(t.vmath('ADD', q, tuple(Vector((SUN.x, SUN.y, 0)) * .16)))
    cov = t.math('MULTIPLY', t.smooth(n1, .50, .70), t.smooth(up, .015, .13)); lit = t.math('ADD', .42, t.math('MULTIPLY', t.math('SUBTRACT', n1, n2), 3.4), clamp=True)
    side = t.smooth(s, -.2, 1.)
    cl = t.mix(lit, t.mix(side, (.27, .27, .36, 1), (.40, .28, .29, 1)), t.mix(side, (.80, .58, .52, 1), (1.65, .92, .48, 1)))
    c = t.mix(t.math('MULTIPLY', cov, .82), c, cl)
    disc = t.math('MULTIPLY', t.smooth(s, math.cos(math.radians(.85)), math.cos(math.radians(.62))), 22.)
    lp = t.n('ShaderNodeLightPath').outputs['Is Camera Ray']
    c = t.mix(1., c, t.mix(1., (1., .70, .36, 1), t.n('ShaderNodeCombineColor', {0: disc, 1: disc, 2: disc}), 'MULTIPLY'), 'ADD')
    c = t.mix(t.smooth(z, -.02, -.10), c, (.10, .085, .055, 1))
    t.n('ShaderNodeOutputWorld', {0: t.n('ShaderNodeBackground', {0: c, 1: 1.12})})
    if hasattr(w, 'sun_threshold'): w.sun_threshold = 0
    return w
