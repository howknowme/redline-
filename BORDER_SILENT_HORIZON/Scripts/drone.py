"""Master Drone 'SH-X4': original civil quadcopter design. Forward is +Y, units are metres."""
from common import *

PROP_R = .32
MOTORS = [(-.56, .50, .075), (.56, .50, .075), (-.56, -.50, .075), (.56, -.50, .075)]
YS = [-.47, -.42, -.30, -.12, .06, .22, .36, .46, .52]
WS = [.050, .098, .145, .168, .170, .155, .122, .080, .030]
HT = [.022, .056, .092, .112, .113, .098, .071, .042, .014]
HB = [.020, .040, .058, .068, .068, .062, .050, .032, .012]


def _curve(y, tab):
    i = int(np.clip(np.searchsorted(YS, y) - 1, 0, len(YS) - 2))
    def sl(k):
        if k in (0, len(YS) - 1): return 0
        return (tab[k + 1] - tab[k - 1]) / (YS[k + 1] - YS[k - 1])
    h = YS[i + 1] - YS[i]; t = (y - YS[i]) / h
    return ((2*t**3 - 3*t*t + 1) * tab[i] + (t**3 - 2*t*t + t) * h * (sl(i) or (tab[i+1]-tab[i])/h) + (3*t*t - 2*t**3) * tab[i + 1] + (t**3 - t*t) * h * (sl(i + 1) or (tab[i+1]-tab[i])/h))


def surf(y, a, off=0.0, n=2.7):
    """Superellipse loft: a in degrees, 0 = +X, 90 = up."""
    a = math.radians(a); c, s = math.cos(a), math.sin(a)
    w = max(_curve(y, WS) + off, .002)
    h = max(_curve(y, HT if s >= 0 else HB) + off, .002)
    return (w * math.copysign(abs(c) ** (2 / n), c), y, h * math.copysign(abs(s) ** (2 / n), s))


def patch(mb, y0, y1, a0, a1, mat, t=.010, off=0.0, ny=22, na=22, e=.0035, slant=0.0, cut=None):
    """Closed shell panel cut out of the hull, with bevelled border: panel gaps are real geometry."""
    def axis(p0, p1, n, ee):
        s = math.copysign(1, p1 - p0)
        xs = [p0, p0, p0 + s * ee * .35, p0 + s * ee] + list(np.linspace(p0, p1, n + 2)[1:-1]) + [p1 - s * ee, p1 - s * ee * .35, p1, p1]
        d = [-t, -e, -e * .3, 0] + [0] * n + [0, -e * .3, -e, -t]
        return xs, d
    ys, dy = axis(y0, y1, ny, e)
    aa, da = axis(a0, a1, na, e / .14 * 57.3)
    vs = [surf(y + slant * (abs(a - 90) / 90), a, off + min(p, q)) for y, p in zip(ys, dy) for a, q in zip(aa, da)]
    I, J = len(ys), len(aa); fs = []
    for i in range(I - 1):
        for j in range(J - 1):
            fs.append([i * J + j, i * J + j + 1, (i + 1) * J + j + 1, (i + 1) * J + j])
    rim = [j for j in range(J)] + [i * J + J - 1 for i in range(1, I)] + [(I - 1) * J + j for j in range(J - 2, -1, -1)] + [i * J for i in range(I - 2, 0, -1)]
    b = len(vs)
    c = tuple(np.mean([vs[k] for k in rim], 0))
    # inner skin follows the hull so booleans see a closed solid
    inner = {}
    for i in range(I):
        for j in range(J):
            if i in (0, I - 1) or j in (0, J - 1): inner[i, j] = i * J + j
            else:
                inner[i, j] = len(vs); vs.append(surf(ys[i] + slant * (abs(aa[j] - 90) / 90), aa[j], off - t))
    for i in range(I - 1):
        for j in range(J - 1):
            f = [inner[i, j], inner[i + 1, j], inner[i + 1, j + 1], inner[i, j + 1]]
            if len(set(f)) == 4 and f != fs[0]: fs.append(f)
    bm = bmesh.new()
    bv = [bm.verts.new(v) for v in vs]
    for f in fs:
        try: bm.faces.new([bv[k] for k in f])
        except ValueError: pass
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if cut:
        bm = boolean(bm, cut)
    mb.add_bm(bm, mat)


def boolean(bm, cutter):
    a, b = bpy.data.meshes.new('tmpA'), bpy.data.meshes.new('tmpB')
    bm.to_mesh(a); bm.free(); b.from_pydata(cutter.v, [], cutter.f)
    sc = bpy.context.scene.collection
    oa, ob = bpy.data.objects.new('tmpA', a), bpy.data.objects.new('tmpB', b)
    sc.objects.link(oa); sc.objects.link(ob)
    md = oa.modifiers.new('cut', 'BOOLEAN'); md.object = ob; md.operation = 'DIFFERENCE'; md.solver = 'EXACT'
    ev = oa.evaluated_get(bpy.context.evaluated_depsgraph_get())
    out = bmesh.new(); out.from_mesh(ev.to_mesh()); ev.to_mesh_clear()
    for o in (oa, ob): bpy.data.objects.remove(o)
    bpy.data.meshes.remove(a); bpy.data.meshes.remove(b)
    return out


def drone_materials():
    def pbr(name, col, rough, metal=0., coat=0., wear=None, scratch=.5, spec=.5):
        def b(t):
            pos = t.n('ShaderNodeTexCoord').outputs['Object']
            big = t.noise(pos, 9, 4); fine = t.noise(pos, 130, 2)
            scr = t.noise(t.vmath('MULTIPLY', pos, (380, 18, 260)), 1, 2, .7)
            r = t.math('ADD', rough, t.math('MULTIPLY', t.math('SUBTRACT', big, .5), .28 * (rough + .1)))
            r = t.math('ADD', r, t.math('MULTIPLY', t.smooth(scr, .62, .72), .12 * scratch))
            c = t.mix(t.math('MULTIPLY', t.smooth(big, .35, .75), .22), col, tuple(x * .72 for x in col[:3]) + (1,))
            m = metal
            if wear:
                w = t.math('MULTIPLY', t.attr('wear'), t.math('MULTIPLY', t.smooth(t.noise(pos, 60, 4, .7), .46, .60), .7))
                c = t.mix(w, c, wear); m = t.math('MAXIMUM', metal, t.math('MULTIPLY', w, .85))
            bump = t.n('ShaderNodeBump', {'Strength': .06, 'Distance': .0006, 'Height': t.math('ADD', fine, t.math('MULTIPLY', scr, .4 * scratch))})
            return t.n('ShaderNodeBsdfPrincipled', {'Base Color': c, 'Roughness': r, 'Metallic': m, 'Coat Weight': coat, 'Coat Roughness': .08, 'Specular IOR Level': spec, 'Normal': bump})
        return material('BSH_' + name, b)

    def carbon(t):
        p = t.xyz(t.n('ShaderNodeTexCoord').outputs['Object'])
        u = t.math('MULTIPLY', t.math('ADD', p[0], p[2]), 170.); v = t.math('MULTIPLY', p[1], 170.)
        # 2x2 twill: warp visible when floor(u)+floor(v) mod 4 < 2
        tw = t.math('LESS_THAN', t.math('FLOORED_MODULO', t.math('ADD', t.math('FLOOR', u), t.math('FLOOR', v)), 4.), 2.)
        su = t.math('ABSOLUTE', t.math('SINE', t.math('MULTIPLY', u, math.pi)))
        sv = t.math('ABSOLUTE', t.math('SINE', t.math('MULTIPLY', v, math.pi)))
        hgt = t.math('ADD', t.math('MULTIPLY', tw, su), t.math('MULTIPLY', t.math('SUBTRACT', 1., tw), sv))
        near = t.math('SUBTRACT', 1., t.smooth(t.n('ShaderNodeCameraData').outputs['View Distance'], 4., 10.))
        c = t.mix(t.math('MULTIPLY', tw, near), hexc('#101214'), (.022, .025, .030, 1))
        bump = t.n('ShaderNodeBump', {'Strength': t.math('MULTIPLY', near, .22), 'Distance': .0008, 'Height': hgt})
        return t.n('ShaderNodeBsdfPrincipled', {'Base Color': c, 'Roughness': t.math('ADD', .34, t.math('MULTIPLY', tw, .12)), 'Metallic': .25, 'Normal': bump, 'Coat Weight': .8, 'Coat Roughness': .06})

    def coated(name, a, b_):
        def b(t):
            lw = t.n('ShaderNodeLayerWeight', {0: .35}).outputs['Facing']
            c = t.mix(lw, a, b_)
            em = t.n('ShaderNodeBsdfPrincipled', {'Base Color': (.002, .003, .006, 1), 'Roughness': .03, 'Specular IOR Level': 1., 'Specular Tint': c, 'Coat Weight': 1., 'Coat Tint': (.8, .9, 1, 1), 'Coat Roughness': .01})
            return em
        return material('BSH_' + name, b)

    def front(t):
        fr = t.n('ShaderNodeFresnel', {0: 1.45})
        g = t.n('ShaderNodeBsdfGlossy', {0: (.55, .78, 1., 1), 'Roughness': .015})
        return t.n('ShaderNodeMixShader', {0: t.math('ADD', fr, .05), 1: t.n('ShaderNodeBsdfTransparent', {0: (.90, .95, 1, 1)}), 2: g})

    def led(name, col, st):
        def b(t):
            k = t.n('ShaderNodeSeparateColor', {0: t.n('ShaderNodeObjectInfo').outputs['Color']}).outputs[0]
            return t.n('ShaderNodeEmission', {0: col, 1: t.math('MULTIPLY', k, st)})
        return material('BSH_' + name, b, haze=False)

    def disc(t):
        p = t.xyz(t.n('ShaderNodeTexCoord').outputs['Object'])
        r = t.math('SQRT', t.math('ADD', t.math('MULTIPLY', p[0], p[0]), t.math('MULTIPLY', p[1], p[1])))
        a = t.math('MULTIPLY', t.smooth(r, .03, .10), t.math('SUBTRACT', 1., t.smooth(r, .30, .322)))
        a = t.math('MULTIPLY', a, t.math('ADD', .07, t.math('MULTIPLY', t.smooth(r, .29, .305), .02)))
        c = t.mix(t.smooth(r, .285, .292), (.03, .032, .036, 1), hexc('#FF641F'))
        s = t.n('ShaderNodeBsdfPrincipled', {'Base Color': c, 'Roughness': .4})
        return t.n('ShaderNodeMixShader', {0: a, 1: t.n('ShaderNodeBsdfTransparent'), 2: s})

    TI = hexc('#898F96')
    m = dict(
        white=pbr('CeramicWhite', hexc('#D9DCE0'), .30, coat=.55, wear=(.25, .26, .28, 1)),
        graphite=pbr('GraphiteBlack', hexc('#24282D'), .42, .15, wear=(.13, .135, .145, 1)),
        titanium=pbr('TitaniumSilver', TI, .30, 1., scratch=1.),
        orange=pbr('SignalOrange', hexc('#FF641F'), .36, coat=.4, wear=(.3, .3, .3, 1)),
        copper=pbr('CopperWinding', (.72, .27, .12, 1), .32, 1.),
        rubber=pbr('Rubber', (.012, .012, .013, 1), .75, spec=.3),
        black=pbr('MatteBlack', (.006, .006, .007, 1), .55),
        blade=pbr('PropBlade', (.020, .022, .025, 1), .38, coat=.3),
        decal=pbr('Decal', (.62, .64, .67, 1), .5, scratch=.2),
        decal_dark=pbr('DecalDark', (.03, .033, .038, 1), .5, scratch=.2),
        carbon=material('BSH_CarbonFiber', carbon),
        lens_in=coated('LensCoatViolet', (.25, .10, .9, 1), (.1, .55, .9, 1)),
        lens_mid=coated('LensCoatBlue', (.05, .35, 1., 1), (.7, .25, .8, 1)),
        glass=material('BSH_FrontGlass', front, haze=False),
        led_red=led('LedRed', (1, .02, .01, 1), 26), led_green=led('LedGreen', (.02, 1, .12, 1), 18), led_white=led('LedWhite', (.85, .93, 1, 1), 7),
        disc=material('BSH_PropDisc', disc, haze=False))
    for k in ('glass', 'disc'):
        m[k].surface_render_method = 'BLENDED'
        m[k].use_transparent_shadow = True
    return m


def slot_cutter(items):
    c = MB()
    for M, sx, sy, sz in items: c.rbox(sx, sy, sz, 'x', M, bev=min(sx, sy) * .45, seg=3)
    return c


def build_body():
    b = MB()
    # inner carbon core, visible in the panel gaps
    core = []
    ys = np.linspace(-.468, .518, 44)
    na = 48
    vs = [surf(y, 360 * k / na, -.009) for y in ys for k in range(na)]
    fs = [[i * na + k, i * na + (k + 1) % na, (i + 1) * na + (k + 1) % na, (i + 1) * na + k][::-1] for i in range(len(ys) - 1) for k in range(na)]
    fs += [list(range(na)), [(len(ys) - 1) * na + k for k in range(na)][::-1]]
    b.add(vs, fs, 'black')
    # --- top shells
    louv = slot_cutter([(T(sx * (.040 + .0), .235 + .020 * k, .095, rz=sx * -18), .048, .0075, .06) for k in range(5) for sx in (-1, 1)])
    patch(b, .168, .500, 26, 154, 'white', slant=-.03, na=36, ny=30, cut=louv)
    patch(b, -.150, .160, 26, 154, 'white', slant=-.03, na=36)
    patch(b, -.445, -.158, 26, 154, 'white', slant=-.03, na=36)
    # orange belt between the canopy and the tail
    patch(b, -.1565, -.1515, 28, 152, 'orange', slant=-.03, t=.006, off=-.001, ny=2, na=36, e=.001)
    # --- flanks with boolean vents
    for s in (0, 1):
        f = (lambda a: 180 - a) if s else (lambda a: a)
        sx = -1 if s else 1
        vents = slot_cutter([(T(sx * .15, -.35 + .022 * k, .012, rx=28), .12, .0085, .040) for k in range(7)])
        patch(b, -.430, -.175, f(-20), f(24), 'graphite', na=12, cut=vents)
        patch(b, -.168, .130, f(-20), f(24), 'graphite', na=12)
        patch(b, .137, .470, f(-20), f(12), 'graphite', na=12)
        patch(b, .200, .485, f(15), f(20.5), 'black', na=4, off=-.003, e=.001)
        # belly
    bel = slot_cutter([(T(-.05 + .02 * k, -.20, -.066), .0085, .085, .04) for k in range(6)])
    patch(b, -.430, -.110, 204, 336, 'graphite', na=30, cut=bel)
    patch(b, -.103, .180, 204, 336, 'carbon', na=30)
    patch(b, .187, .470, 204, 336, 'graphite', na=30)
    # battery hatch with latch and grip
    b.rbox(.176, .215, .020, 'graphite', T(0, -.030, .117), .008, 4)
    b.rbox(.156, .195, .006, 'carbon', T(0, -.030, .1275), .0028, 3)
    b.rbox(.060, .012, .010, 'titanium', T(0, .060, .133), .004, 3)
    b.rbox(.030, .008, .006, 'orange', T(0, .060, .1385), .0025, 2)
    for x in (-.069, .069):
        for y in (-.118, .058): b.bolt(.0042, 'titanium', T(x, y, .1303))
    # GNSS puck, twin antennas
    b.lathe([(.034, .0), (.034, .010), (.031, .016), (.022, .0195), (0, .021)], 'graphite', T(0, -.285, .090), 40)
    b.lathe([(.0345, .004), (.0352, .005), (.0352, .0065), (.0345, .0075)], 'orange', T(0, -.285, .090), 40)
    for sx in (-1, 1):
        b.lathe([(.0075, 0), (.0075, .018), (.0045, .022), (.0045, .115), (.003, .12), (0, .121)], 'rubber', T(sx * .062, -.375, .058, rx=24, ry=sx * 14), 14)
    # screws along panel edges
    for y in (-.40, -.20, -.135, .135, .195, .41):
        for a in (31, 149):
            p = Vector(surf(y - .03 * abs(a - 90) / 90, a)); q = Vector(surf(y - .03 * abs(a - 90) / 90, a, .01)) - p
            b.bolt(.0030, 'titanium', Matrix.Translation(p - q.normalized() * .0008) @ q.to_track_quat('Z', 'Y').to_matrix().to_4x4())
    for y in (-.40, -.13, -.075, .155, .215, .43):
        for a in (212, 328):
            p = Vector(surf(y, a)); q = Vector(surf(y, a, .01)) - p
            b.bolt(.0030, 'titanium', Matrix.Translation(p - q.normalized() * .0008) @ q.to_track_quat('Z', 'Y').to_matrix().to_4x4())
    # nose cap
    b.lathe([(.0215, -.022), (.0215, .010), (.020, .018), (.016, .024), (.009, .0275), (0, .0285)], 'graphite', T(0, .500, .001, rx=-90) @ Matrix.Diagonal((1.75, .80, 1, 1)), 40)
    # tail: heat-sink fins and status bar
    for k in range(9): b.rbox(.0035, .030, .036, 'titanium', T(-.032 + .008 * k, -.455, .004), .001, 1)
    b.rbox(.086, .012, .050, 'black', T(0, -.448, .004), .004)
    # stereo vision in the nose and belly sensors
    for x in (-.034, .034):
        lens_unit(b, T(x, .497, .012, rx=-90), .0125)
        lens_unit(b, T(x, .03, -.066, rx=180), .013)
    b.rbox(.040, .060, .012, 'titanium', T(0, .03, -.067), .004)
    # --- arms
    for (mx, my, mz) in MOTORS:
        sx, sy = math.copysign(1, mx), math.copysign(1, my)
        p0, p1 = Vector((sx * .115, sy * .22 + .0, .028)), Vector((mx, my, mz - .012))
        N, A = 26, 24
        def pt(t):
            p = p0.lerp(p1, t); p.z += .030 * math.sin(math.pi * t); p.y += sy * .022 * math.sin(math.pi * t); return p
        def ring(t, w, h, n=3.0):
            d = (pt(min(t + .02, 1.02)) - pt(t - .02)).normalized(); side = d.cross(Vector((0, 0, 1))).normalized(); up = side.cross(d)
            r = []
            for k in range(A):
                a = 2 * math.pi * k / A; c, s = math.cos(a), math.sin(a)
                r.append(pt(t) + side * w * math.copysign(abs(c) ** (2 / n), c) + up * h * math.copysign(abs(s) ** (2 / n), s))
            return r
        def loft(ts, wf, hf, mat):
            vs = [v for t in ts for v in ring(t, wf(t), hf(t))]
            fs = [[i * A + k, i * A + (k + 1) % A, (i + 1) * A + (k + 1) % A, (i + 1) * A + k] for i in range(len(ts) - 1) for k in range(A)]
            fs += [list(range(A))[::-1], [(len(ts) - 1) * A + k for k in range(A)]]
            b.add(vs, fs, mat)
        W, H = (lambda t: .034 - .014 * t), (lambda t: .021 - .006 * t)
        loft(list(np.linspace(0, 1, N)), W, H, 'carbon')
        for t0, t1, g, mat in ((.15, .245, .006, 'titanium'), (.255, .275, .0035, 'orange'), (.285, .33, .005, 'graphite'), (.80, .86, .005, 'titanium')):
            loft([t0, t0 + .004, t1 - .004, t1], lambda t, a=t0, c=t1, g=g: W(t) + (g if a + .002 < t < c - .002 else g * .55), lambda t, a=t0, c=t1, g=g: H(t) + (g if a + .002 < t < c - .002 else g * .55), mat)
        # folding hinge: knuckles, pin, screws
        h = pt(.10)
        b.lathe([(0, -.030), (.024, -.030), (.026, -.028), (.026, -.012), (.023, -.011), (.023, .011), (.026, .012), (.026, .030), (.024, .032), (.010, .032), (.009, .029), (0, .029)], 'titanium', Matrix.Translation(h), 32)
        b.bolt(.007, 'graphite', Matrix.Translation(h + Vector((0, 0, .029))))
        for t in (.175, .215):
            q = ring(t, W(t) + .0055, H(t) + .0055); b.bolt(.0032, 'graphite', Matrix.Translation(q[6]))
        # white arm stripe (thin inlay on top)
        vs, fs = [], []
        for i, t in enumerate(np.linspace(.38, .76, 14)):
            q = ring(t, W(t) + .0008, H(t) + .0008); vs += [q[7], q[6], q[5]]
            if i: k = 3 * i; fs += [[k - 3, k - 2, k + 1, k], [k - 2, k - 1, k + 2, k + 1]]
        b.add(vs, [f[::-1] for f in fs], 'orange' if sy > 0 else 'decal')
        # external harness
        b.tube([pt(t) + Vector((0, 0, -H(t) - .0035)) for t in np.linspace(.12, .93, 18)], .0040, 'rubber', sides=8)
        b.tube([pt(t) + Vector((sx * .006, -sy * .006, -H(t) - .0028)) for t in np.linspace(.12, .93, 18)], .0026, 'orange', sides=6)
        for t in (.40, .55, .70):
            loft([t, t + .003, t + .012, t + .015], lambda q: W(q) + .001, lambda q: H(q) + .0085, 'black')
        # --- motor
        M = T(mx, my, mz)
        b.lathe([(0, -.048), (.030, -.048), (.036, -.044), (.046, -.022), (.047, -.006), (.047, .002), (.044, .005), (0, .005)], 'graphite', M, 48)
        b.lathe([(.0472, -.014), (.0482, -.013), (.0482, -.009), (.0472, -.008)], 'titanium', M, 48)
        b.cyl(.030, .004, .034, 'black', M, 32)
        for k in range(12):
            R = Matrix.Rotation(2 * math.pi * k / 12, 4, 'Z')
            b.rbox(.013, .0115, .017, 'copper', M @ R @ T(.0345, 0, .0145), .0035, 2)
            b.rbox(.004, .0125, .020, 'titanium', M @ R @ T(.0425, 0, .0145), .001, 1)
            b.rbox(.0045, .0075, .014, 'titanium', M @ R @ T(.0445, 0, .0315, rz=22), .0015, 1)   # bell ribs / cooling slots
        b.lathe([(.0415, .0245), (.0465, .0245), (.0475, .0255), (.0475, .0285), (.0465, .0295), (.0415, .0295), (.0415, .0245)], 'titanium', M, 48)
        b.lathe([(.0475, .037), (.0475, .046), (.0455, .050), (.030, .054), (.014, .055), (.014, .066), (.012, .068), (0, .068)], 'titanium', M, 48)
        b.lathe([(.0480, .040), (.0484, .041), (.0484, .043), (.0480, .044)], 'orange', M, 48)
        for k in range(6): b.bolt(.0026, 'graphite', M @ Matrix.Rotation(k * math.pi / 3, 4, 'Z') @ T(.034, 0, .0528, ry=9))
        b.lathe([(.022, -.050), (.021, -.056), (.0175, -.058), (.0165, -.052)][::-1], 'titanium', M, 32)
    # --- landing gear
    for sx in (-1, 1):
        for sy in (-1, 1):
            a, c = Vector((sx * .085, sy * .145 - .02, -.050)), Vector((sx * .250, sy * .175 - .02, -.292))
            pts = [a.lerp(c, t) + Vector((sx * .028 * math.sin(math.pi * t), 0, 0)) for t in np.linspace(0, 1, 12)]
            b.tube(pts, list(np.linspace(.0125, .0085, 12)), 'carbon', sides=14)
            b.lathe([(0, -.012), (.021, -.012), (.022, -.010), (.022, .010), (.020, .012), (0, .012)], 'titanium', Matrix.Translation(a) @ T(ry=sx * 12), 24)
            b.lathe([(.0125, -.016), (.0150, -.014), (.0150, .014), (.0125, .016)], 'titanium', Matrix.Translation(c) @ T(rx=90), 20)
        y = np.linspace(-.27, .23, 16)
        b.tube([(sx * .250, q, -.292 + .030 * max(0, abs(q + .02) - .19) / .06 * .5) for q in y], .0095, 'carbon', sides=14)
        for y0, y1 in ((-.275, -.215), (.175, .235)):
            b.tube([(sx * .250, y0, -.279), (sx * .250, (y0 + y1) / 2, -.284), (sx * .250, y1, -.279)] , .0145, 'rubber', sides=14)
    # gimbal damper plate on a pedestal that sinks into the belly
    b.rbox(.070, .080, .026, 'graphite', T(0, .325, -.052), .006, 3)
    for x in (-.040, .040):
        for y in (.293, .377): b.bolt(.0026, 'graphite', T(x, y, -.0690, rx=180))
    b.rbox(.092, .098, .006, 'titanium', T(0, .335, -.066), .0025)
    b.rbox(.082, .088, .006, 'graphite', T(0, .335, -.088), .0025)
    for x in (-.034, .034):
        for y in (.300, .370):
            b.lathe([(.0055, -.086), (.0095, -.081), (.0105, -.077), (.0095, -.073), (.0055, -.068)], 'rubber', T(x, y, 0), 16)
    return b


def lens_unit(b, M, r):
    b.lathe([(r * 1.35, -.006), (r * 1.35, .002), (r * 1.2, .0035), (r, .0035), (r * .92, 0), (r * .8, -.001)], 'titanium', M, 28)
    b.lathe([(r * .95, 0), (r * .6, r * .16), (r * .3, r * .22), (0, r * .24)], 'lens_mid', M, 28)


def build_gimbal():
    """Origin = roll/pitch centre of the camera."""
    g = MB()
    g.lathe([(0, .052), (.021, .052), (.023, .054), (.023, .076), (.021, .079), (0, .079)], 'graphite', seg=32)
    g.lathe([(.0232, .061), (.0240, .062), (.0240, .066), (.0232, .067)], 'orange', seg=32)
    g.rbox(.098, .030, .012, 'titanium', T(.034, -.008, .056), .004, 3)
    g.rbox(.013, .032, .078, 'titanium', T(.080, -.008, .026), .005, 3)
    g.cyl(.022, 0, .022, 'graphite', T(.060, 0, 0, ry=90), 32)
    g.cyl(.0165, .022, .031, 'titanium', T(.060, 0, 0, ry=90), 32)
    for k in range(5): g.bolt(.0018, 'graphite', T(.0905, 0, 0, ry=90) @ T(.0115 * math.cos(k * 1.2566), .0115 * math.sin(k * 1.2566), 0))
    g.tube([(.030, -.026, .058), (.060, -.040, .050), (.074, -.036, .020), (.058, -.034, .0)], .0028, 'rubber', sides=8)
    # housing
    g.rbox(.106, .092, .088, 'graphite', T(0, -.018, 0), .018, 5)
    g.rbox(.088, .010, .072, 'carbon', T(0, -.064, 0), .004, 3)
    for k in range(6): g.rbox(.058, .004, .0045, 'black', T(0, -.0695, -.020 + .008 * k), .001, 1)
    g.rbox(.030, .050, .003, 'orange', T(-.018, -.020, .0445), .001, 1)
    for x in (-.039, .039):
        for z in (-.030, .030): g.bolt(.0026, 'titanium', T(x, .0275, z, rx=-90))
    # lens barrel, axis -> +Y
    L = T(0, .020, 0, rx=-90)
    g.lathe([(.0425, 0), (.0425, .010), (.0400, .012), (.0400, .030), (.0415, .031), (.0415, .044), (.0400, .046), (.0372, .046), (.0360, .044), (.0350, .036), (.0330, .034), (.0325, .024), (.0290, .022), (.0285, .014), (.0240, .012), (0, .010)], 'black', L, 72)
    for z0, r in ((.0135, .0406), (.0185, .0406), (.0235, .0406)): g.lathe([(r - .0004, z0), (r + .0003, z0 + .0006), (r + .0003, z0 + .0024), (r - .0004, z0 + .003)], 'graphite', L, 72)
    g.lathe([(.0416, .0335), (.0421, .034), (.0421, .0355), (.0416, .036)], 'orange', L, 72)
    g.lathe([(.0398, .0461), (.0392, .0472), (.0376, .0472), (.0371, .0461)], 'titanium', L, 72)
    g.lathe([(.0350, .0362), (.0346, .0372), (.0334, .0372), (.0330, .0350)], 'titanium', L, 72)
    g.lathe([(.0292, .0222), (.0286, .0232), (.0272, .0232), (.0266, .0215)], 'titanium', L, 72)
    g.lathe([(.0325, .0245), (.024, .0285), (.014, .0308), (0, .0318)], 'lens_mid', L, 72)
    g.lathe([(.0240, .0318), (.0200, .0322), (.0190, .0326), (.0185, .0318)], 'black', L, 72)
    g.lathe([(.0184, .0305), (.012, .0338), (.006, .0350), (0, .0353)], 'lens_in', L, 72)
    g.lathe([(.0370, .0440), (.0300, .0475), (.0200, .0502), (.0100, .0516), (0, .0520)], 'glass', L, 72)
    # auxiliary sensor + rangefinder
    lens_unit(g, T(-.036, .029, .032, rx=-90), .0060); lens_unit(g, T(.036, .029, .032, rx=-90), .0045)
    return g


def build_prop(sign):
    p = MB(); N, C = 26, 14
    p.lathe([(0, -.006), (.017, -.006), (.0185, -.004), (.0185, .008), (.016, .012), (.009, .0145), (0, .015)], 'titanium', seg=36)
    p.lathe([(.0187, 0), (.0192, .001), (.0192, .003), (.0187, .004)], 'orange', seg=36)
    for b in range(3):
        R = Matrix.Rotation(b * 2 * math.pi / 3, 4, 'Z')
        p.bolt(.0022, 'graphite', R @ T(.0115, 0, .0128)); vs = []
        for i in range(N):
            t = i / (N - 1); r = .012 + (PROP_R - .012) * t
            ch = (.016 + .040 * math.sin(math.pi * min(t * 1.25 + .06, 1)) ** .8 * (1 - .15 * t)) if t < .75 else 0
            if t >= .75:
                c75 = .016 + .040 * math.sin(math.pi * min(.75 * 1.25 + .06, 1)) ** .8 * .8875
                ch = max(.034 * (1 - .28 * (t - .75) / .25), c75 if t < .751 else 0) * math.sqrt(max(1 - ((t - .75) / .2502) ** 4, .002))
            elif t > .45: ch = ch * (1 - (t - .45) / .3) + .034 * ((t - .45) / .3)
            tw = math.radians(30 * (1 - t) ** 1.4 + 9) * sign
            th = ch * (.16 - .07 * t); sweep = -sign * .020 * t * t; z = .004 + .012 * t * t
            for k in range(C):
                a = 2 * math.pi * k / C
                x = ch * .5 * math.cos(a); y = th * .5 * math.sin(a) * (1 + .5 * math.cos(a)) + .05 * ch * (1 - (2 * x / max(ch, 1e-6)) ** 2)
                x = x * sign + sweep
                vs.append((r, x * math.cos(tw) - y * math.sin(tw), z + x * math.sin(tw) + y * math.cos(tw)))
        fs = [[i * C + k, i * C + (k + 1) % C, (i + 1) * C + (k + 1) % C, (i + 1) * C + k] for i in range(N - 1) for k in range(C)]
        if sign < 0: fs = [f[::-1] for f in fs]
        cut = (N - 4) * C
        p.add(vs, fs[:cut], 'blade', R); p.add(vs, fs[cut:] + [[(N - 1) * C + k for k in range(C)]], 'orange', R)
    return p


def text_geo(txt, size, M, mb, mat, extrude=.0004):
    cu = bpy.data.curves.new('tmpT', 'FONT'); cu.body = txt; cu.size = size; cu.extrude = extrude
    cu.align_x = 'CENTER'; cu.align_y = 'CENTER'; cu.resolution_u = 3
    o = bpy.data.objects.new('tmpT', cu); bpy.context.scene.collection.objects.link(o)
    dg = bpy.context.evaluated_depsgraph_get(); ev = o.evaluated_get(dg); me = ev.to_mesh()
    mb.add([v.co[:] for v in me.vertices], [list(p.vertices) for p in me.polygons], mat, M)
    ev.to_mesh_clear(); bpy.data.objects.remove(o); bpy.data.curves.remove(cu)


def build_serial(n, mats):
    s = MB()
    text_geo(f'SH-{n:02d}', .046, T(0, -.030, .1308), s, 'decal')
    text_geo('SILENT HORIZON  /  X4', .0095, T(0, -.072, .1308), s, 'decal')
    text_geo('CIVIL SURVEY UNIT', .0085, T(0, .012, .1308), s, 'decal')
    for sx in (-1, 1):
        M = T(sx * .1712, -.02, .006, rx=90, rz=90 * sx)
        text_geo(f'BSH-{n:02d}-{(n * 7919) % 9000 + 1000}', .022, M, s, 'decal')
        text_geo('MAX TOW 9.8 KG   IP55', .0075, M @ T(0, -.020, 0), s, 'decal')
    return s.mesh(f'Serial_{n:02d}', mats, angle=30)


def leds():
    out = {}
    for name, idx, mat in (('red', (0, 2), 'led_red'), ('green', (1, 3), 'led_green')):
        l = MB()
        for i in idx: l.lathe([(0, -.066), (.008, -.065), (.0145, -.061), (.0165, -.055), (.0165, -.050)], mat, T(*MOTORS[i]), 28)
        out[name] = l
    w = MB()
    for f in (lambda a: a, lambda a: 180 - a): patch(w, .206, .480, f(16.3), f(19.2), 'led_white', na=3, t=.003, off=-.0005, e=.0008)
    w.rbox(.060, .003, .004, 'led_white', T(0, -.4715, .032), .001, 1)
    out['white'] = w
    return out


def weighted(me):
    """Weighted Normal evaluated once into the shared mesh, so 12 drones keep one GPU copy."""
    o = bpy.data.objects.new('tmpW', me); bpy.context.scene.collection.objects.link(o)
    o.modifiers.new('WN', 'WEIGHTED_NORMAL').keep_sharp = True
    dg = bpy.context.evaluated_depsgraph_get(); out = bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
    name = me.name; bpy.data.objects.remove(o); bpy.data.meshes.remove(me); out.name = name
    return out


def make_master(mats):
    """Meshes shared by every drone (linked duplicates)."""
    body = build_body().mesh('MD_Body', mats, angle=32); wear_attribute(body)
    body = weighted(body)
    gim = build_gimbal().mesh('MD_Gimbal', mats, angle=32); wear_attribute(gim); gim = weighted(gim)
    d = MB(); d.lathe([(.02, .006), (.17, .006), (.324, .006)], 'disc', seg=48)
    data = dict(body=body, gimbal=gim, cw=build_prop(1).mesh('MD_PropCW', mats, angle=40), ccw=build_prop(-1).mesh('MD_PropCCW', mats, angle=40), disc=d.mesh('MD_PropDisc', mats))
    for k, l in leds().items(): data['led_' + k] = l.mesh('MD_Led_' + k, mats)
    return data


def spawn(n, data, mats, col, parent=None, loc=(0, 0, 0)):
    """One drone: Slot (formation offset) > Ctrl (individual motion) > parts."""
    import random
    r = random.Random(100 + n)
    slot = add_obj(f'Drone_{n:02d}_Slot', None, col, parent); slot.location = loc; slot.empty_display_size = .3
    c = add_obj(f'Drone_{n:02d}_Ctrl', None, col, slot); c.empty_display_size = .5; c.empty_display_type = 'ARROWS'
    b = add_obj(f'Drone_{n:02d}_Body', data['body'], col, c)
    g = add_obj(f'Drone_{n:02d}_Gimbal', data['gimbal'], col, c); g.location = (0, .335, -.168)
    add_obj(f'Drone_{n:02d}_Serial', build_serial(n, mats), col, c)
    ph = lambda: f'{r.uniform(0, 6.28):.3f}'
    # body: micro-oscillation and banking; gimbal counter-rotates (stabilised lens)
    P = [ph() for _ in range(8)]
    k = [r.uniform(.8, 1.2) for _ in range(8)]
    frame_driver(c, 'location', f'0.045*sin(frame*{.031*k[0]:.4f}+{P[0]})', 0)
    frame_driver(c, 'location', f'0.050*sin(frame*{.026*k[1]:.4f}+{P[1]})', 1)
    frame_driver(c, 'location', f'0.055*sin(frame*{.037*k[2]:.4f}+{P[2]})+0.006*sin(frame*{.21*k[3]:.4f}+{P[3]})', 2)
    pitch = f'0.022*sin(frame*{.029*k[4]:.4f}+{P[4]})-0.085'; roll = f'0.038*sin(frame*{.031*k[0]:.4f}+{P[5]})'
    frame_driver(c, 'rotation_euler', pitch, 0); frame_driver(c, 'rotation_euler', roll, 1)
    frame_driver(c, 'rotation_euler', f'0.020*sin(frame*{.019*k[6]:.4f}+{P[6]})', 2)
    frame_driver(g, 'rotation_euler', f'-1*({pitch})-0.10+0.03*sin(frame*0.017+{P[7]})', 0)
    frame_driver(g, 'rotation_euler', f'-1*({roll})', 1)
    for i, m in enumerate(MOTORS):
        sg = 1 if i in (0, 3) else -1
        p = add_obj(f'Drone_{n:02d}_Prop{i+1}', data['cw' if sg > 0 else 'ccw'], col, c); p.location = (m[0], m[1], m[2] + .072)
        # 47-53 deg/frame: below the 60 deg limit of a 3-blade prop, so never aliases backwards
        frame_driver(p, 'rotation_euler', f'frame*{sg * math.radians(r.uniform(47, 53)):.4f}+{ph()}', 2)
        q = add_obj(f'Drone_{n:02d}_Disc{i+1}', data['disc'], col, c); q.location = p.location; q.visible_shadow = False
    for name, per, w in (('red', 34, 6), ('green', 41, 6), ('white', 58, 2)):
        o = add_obj(f'Drone_{n:02d}_Led_{name}', data['led_' + name], col, c); o.visible_shadow = False
        per *= r.uniform(.92, 1.1)
        frame_driver(o, 'color', f'{.12 if name != "white" else .55}+pow(0.5+0.5*sin(frame*{6.283/per:.4f}+{ph()}),{w})*{1 if name != "white" else .45}', 0)
    return slot, c
