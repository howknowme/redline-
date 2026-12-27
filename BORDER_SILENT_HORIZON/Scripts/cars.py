"""Original driverless vehicles "Nomad": 4x4 wagon, pickup and 6x6 hauler. Forward is +Y, origin on the ground."""
from common import *
from drone import text_geo, weighted
import random

SPEC = {   # wheels: (y, radius); track: half track; hw: half width
    'wagon': dict(axles=(1.42, -1.42), R=.42, track=.82, hw=.96, tw=.29, length=(2.52, -2.62)),
    'pickup': dict(axles=(1.42, -1.62), R=.42, track=.82, hw=.96, tw=.29, length=(2.52, -2.80)),
    'hauler': dict(axles=(2.55, -1.35, -2.65), R=.54, track=.92, hw=1.14, tw=.36, length=(3.95, -3.95)),
}


# --- materials ---------------------------------------------------------------
def scan_group():
    """World-space laser line with a fading grid behind it. The RGB / Value nodes inside are animated by the film script."""
    g = bpy.data.node_groups.get('BSH_Scan')
    if g: return g
    g = bpy.data.node_groups.new('BSH_Scan', 'ShaderNodeTree'); g.interface.new_socket('Shader', in_out='INPUT', socket_type='NodeSocketShader'); g.interface.new_socket('Shader', in_out='OUTPUT', socket_type='NodeSocketShader')
    t = NT(g); gi, go = t.n('NodeGroupInput'), t.n('NodeGroupOutput'); P = t.xyz(t.n('ShaderNodeNewGeometry').outputs['Position'])
    v = {}
    for k, d in (('ScanY', -999.), ('ScanOn', 0.)): v[k] = t.n('ShaderNodeValue', name=k); v[k].outputs[0].default_value = d
    col = t.n('ShaderNodeRGB', name='ScanColor'); col.outputs[0].default_value = (.05, .75, 1., 1)
    d = t.math('SUBTRACT', P[1], v['ScanY'])
    line = t.math('SUBTRACT', 1., t.smooth(t.math('ABSOLUTE', d), .006, .035))
    halo = t.math('MULTIPLY', t.math('EXPONENT', t.math('MULTIPLY', t.math('ABSOLUTE', d), -7.)), .10)
    def grid(q): return t.math('SUBTRACT', 1., t.smooth(t.math('ABSOLUTE', t.math('SUBTRACT', t.math('FRACT', t.math('MULTIPLY', q, 7.)), .5)), .02, .07))
    net = t.math('MULTIPLY', t.math('MAXIMUM', t.math('MAXIMUM', grid(P[1]), grid(P[2])), grid(P[0])), t.math('MULTIPLY', t.math('GREATER_THAN', d, 0.), t.math('EXPONENT', t.math('MULTIPLY', d, -1.5))))
    f = t.math('ADD', t.math('ADD', t.math('MULTIPLY', line, 9.), halo), t.math('MULTIPLY', net, .55))
    em = t.n('ShaderNodeEmission', {0: col, 1: t.math('MULTIPLY', f, v['ScanOn'])})
    t.set(go, 0, t.n('ShaderNodeAddShader', {0: gi.outputs[0], 1: em}))
    return g


def car_materials():
    def scan(t, sh): g = t.n('ShaderNodeGroup'); g.node_tree = scan_group(); t.set(g, 0, sh); return g

    def occ(t, c, k=.92, cap=1.):
        """baked cavity darkening ('occ' is missing, i.e. 0, on debris)"""
        a = t.math('SUBTRACT', 1., t.math('MULTIPLY', t.math('MINIMUM', t.attr('occ'), cap), k), clamp=True); return t.mix(1., c, t.n('ShaderNodeCombineColor', {0: a, 1: a, 2: a}), 'MULTIPLY'), a

    def dusty(t, c, rough, lo=.42, hi=1.0, amount=.4, film=.10, cap=1.):
        """road dust: sprayed over the sills, thin film elsewhere"""
        p = t.n('ShaderNodeTexCoord').outputs['Object']; z = t.xyz(p)[2]; n = t.noise(p, 2.6, 6, .68); f = t.noise(p, 75, 3, .75)
        k = t.math('ADD', t.math('SUBTRACT', 1., t.smooth(z, lo, hi)), t.math('MULTIPLY', t.math('SUBTRACT', n, .5), .9)); k = t.math('MULTIPLY', t.math('MAXIMUM', k, 0.), t.math('ADD', .45, t.math('MULTIPLY', t.smooth(f, .38, .62), .75)))
        k = t.math('ADD', t.math('MULTIPLY', k, amount), t.math('MULTIPLY', n, film), clamp=True)
        c, a = occ(t, t.mix(k, c, (.27, .20, .135, 1)), .92, cap); return c, t.math('ADD', rough, t.math('MULTIPLY', k, .55)), k, a

    def paint(t):
        c = t.n('ShaderNodeObjectInfo').outputs['Color']; p = t.n('ShaderNodeTexCoord').outputs['Object']
        fl = t.n('ShaderNodeTexVoronoi', {'Vector': p, 'Scale': 900.}); near = t.math('SUBTRACT', 1., t.smooth(t.n('ShaderNodeCameraData').outputs['View Distance'], 2., 7.))
        c = t.mix(t.math('MULTIPLY', near, .14), c, fl.outputs['Color'], 'OVERLAY')
        c, r, k, a = dusty(t, c, .24, .45, .98, .42, .07, .55)
        return scan(t, t.n('ShaderNodeBsdfPrincipled', {'Base Color': c, 'Roughness': r, 'Metallic': .12, 'Specular IOR Level': t.math('MULTIPLY', a, .5), 'Coat Weight': t.math('MULTIPLY', a, t.math('SUBTRACT', 1., t.math('MULTIPLY', k, 1.4), clamp=True)), 'Coat Roughness': .025, 'Coat IOR': 1.6}))

    def simple(col, rough, metal=0., dust=.35, bump=.12, sc=90., spec=.5, hi=.95, film=.12):
        def b(t):
            p = t.n('ShaderNodeTexCoord').outputs['Object']; c, r, k, a = dusty(t, col, rough, .1, hi, dust, film)
            return scan(t, t.n('ShaderNodeBsdfPrincipled', {'Base Color': c, 'Roughness': r, 'Metallic': t.math('MULTIPLY', t.math('SUBTRACT', 1., k), metal), 'Specular IOR Level': t.math('MULTIPLY', a, spec),
                                                          'Normal': t.n('ShaderNodeBump', {'Strength': bump, 'Distance': .003, 'Height': t.noise(p, sc, 3, .6)})}))
        return b

    def tire(t):
        p = t.n('ShaderNodeTexCoord').outputs['Object']; x, y, z = t.xyz(p); q = t.math('SQRT', t.math('ADD', t.math('MULTIPLY', y, y), t.math('MULTIPLY', z, z)))
        n = t.noise(p, 9, 5, .7); k = t.math('MULTIPLY', t.math('ADD', .16, t.math('MULTIPLY', t.smooth(q, .30, .41), .38)), t.math('ADD', .35, n)); c, a = occ(t, t.mix(k, (.013, .013, .0135, 1), (.23, .175, .12, 1)))
        return t.n('ShaderNodeBsdfPrincipled', {'Base Color': c, 'Roughness': .74, 'Specular IOR Level': .35, 'Normal': t.n('ShaderNodeBump', {'Strength': .25, 'Distance': .002, 'Height': t.noise(p, 120, 3)})})

    def rim(t):
        p = t.n('ShaderNodeTexCoord').outputs['Object']; n = t.noise(p, 11, 5, .7); k = t.math('MULTIPLY', t.smooth(n, .40, .75), .45); c, a = occ(t, t.mix(k, (.115, .118, .125, 1), (.20, .155, .11, 1)))
        return t.n('ShaderNodeBsdfPrincipled', {'Base Color': c, 'Roughness': t.math('ADD', .27, t.math('MULTIPLY', k, .8)), 'Metallic': t.math('SUBTRACT', .92, k), 'Specular IOR Level': t.math('MULTIPLY', a, .5)})

    def glass(t):
        c, r, k, a = dusty(t, (.006, .009, .012, 1), .035, .9, 1.5, .12, .05)
        return scan(t, t.n('ShaderNodeBsdfPrincipled', {'Base Color': c, 'Roughness': r, 'Specular IOR Level': 1., 'Coat Weight': 1., 'Coat Roughness': .02}))

    def window(t):
        """see-through tinted pane: fresnel reflection of the sky, wiped dust film near the edges"""
        p = t.n('ShaderNodeTexCoord').outputs['Object']; fr = t.n('ShaderNodeFresnel', {'IOR': 1.62}); d = t.math('MULTIPLY', t.smooth(t.noise(p, 3.4, 6, .7), .48, .80), .16)
        g_ = t.n('ShaderNodeBsdfGlossy', {'Color': (1, 1, 1, 1), 'Roughness': .015}); tr = t.n('ShaderNodeBsdfTransparent', {'Color': (.60, .655, .635, 1)})
        return scan(t, t.n('ShaderNodeMixShader', {0: d, 1: t.n('ShaderNodeMixShader', {0: t.math('ADD', t.math('MULTIPLY', fr, 1.25), .03, clamp=True), 1: tr, 2: g_}), 2: t.n('ShaderNodeBsdfDiffuse', {'Color': (.34, .27, .19, 1)})}))

    def lens(t):
        fr = t.n('ShaderNodeFresnel', {'IOR': 1.5}); return t.n('ShaderNodeMixShader', {0: t.math('ADD', fr, .02), 1: t.n('ShaderNodeBsdfTransparent', {'Color': (.93, .95, .95, 1)}), 2: t.n('ShaderNodeBsdfGlossy', {'Color': (1, 1, 1, 1), 'Roughness': .02})})

    def led(col, st):       # object colour R is the brightness
        def b(t): return t.n('ShaderNodeEmission', {0: col, 1: t.math('MULTIPLY', t.n('ShaderNodeSeparateColor', {0: t.n('ShaderNodeObjectInfo').outputs['Color']}).outputs[0], st)})
        return b

    def char(t):
        p = t.n('ShaderNodeTexCoord').outputs['Object']; n, f = t.noise(p, 4, 5, .7), t.noise(p, 38, 4, .7)
        c = t.mix(t.smooth(n, .42, .62), (.010, .009, .008, 1), (.085, .038, .018, 1)); c = t.mix(t.math('MULTIPLY', t.smooth(f, .55, .7), .5), c, (.16, .15, .14, 1))
        hot = t.math('MULTIPLY', t.smooth(t.noise(p, 7, 5, .75), .60, .74), t.n('ShaderNodeSeparateColor', {0: t.n('ShaderNodeObjectInfo').outputs['Color']}).outputs[0])
        return t.n('ShaderNodeBsdfPrincipled', {'Base Color': c, 'Roughness': .85, 'Metallic': .3, 'Emission Color': (1., .17, .02, 1), 'Emission Strength': t.math('MULTIPLY', hot, 7.), 'Normal': t.n('ShaderNodeBump', {'Strength': .5, 'Distance': .01, 'Height': f})})
    M = lambda n, b, **k: material('CAR_' + n, b, **k)
    w, l = M('Window', window), M('Lens', lens)
    for m_ in (w, l): m_.surface_render_method = 'BLENDED'; m_.use_transparency_overlap = False
    return dict(c_paint=M('Paint', paint), c_trim=M('Trim', simple((.020, .021, .023, 1), .52, dust=.24)), c_dark=M('Dark', simple((.007, .007, .008, 1), .65, dust=.18, film=.05)), c_gloss=M('Gloss', simple((.006, .006, .007, 1), .12, dust=.15, bump=0., film=.05)), c_glass=M('Glass', glass), c_window=w, c_lens=l,
                c_tire=M('Tire', tire), c_rim=M('Rim', rim), c_metal=M('Metal', simple((.40, .41, .43, 1), .30, 1., .3)), c_chrome=M('Chrome', simple((.72, .73, .75, 1), .10, 1., .05, bump=0., film=.03)),
                c_seat=M('Seat', simple((.11, .098, .088, 1), .60, dust=0., bump=.3, sc=240, film=0.)), c_amber=M('Amber', simple((.75, .20, .015, 1), .15, dust=.15, bump=0.)), c_redlens=M('RedLens', simple((.30, .006, .006, 1), .08, dust=.15, bump=0.)),
                c_orange=M('Orange', simple(hexc('#D9480F'), .38, dust=.25)), c_cargo=M('Cargo', simple((.115, .125, .095, 1), .62, dust=.3, bump=.2)), c_panel=M('Panel', simple((.55, .555, .55, 1), .40, .1, .4, hi=1.9)),
                c_text=M('Text', simple((.80, .81, .82, 1), .5, dust=.2)), c_cell=M('SolarCell', simple((.010, .018, .045, 1), .12, .3, .1)),
                c_head=M('Headlight', led((1, .90, .74, 1), 22), haze=False), c_tail=M('Taillight', led((1, .015, .008, 1), 22), haze=False), c_stat=M('Status', lambda t: t.n('ShaderNodeEmission', {0: t.n('ShaderNodeObjectInfo').outputs['Color'], 1: 9.}), haze=False),
                c_char=M('Char', char))


# --- geometry helpers ----------------------------------------------------------
def boolean(bm, cutter, *more):
    """Difference with a cutter made of many overlapping closed pieces."""
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); a, b = bpy.data.meshes.new('tmpA'), bpy.data.meshes.new('tmpB'); bm.to_mesh(a); bm.free()
    c = bmesh.new(); vs = [c.verts.new(v) for v in cutter.v]; [c.faces.new([vs[i] for i in f]) for f in cutter.f]; bmesh.ops.recalc_face_normals(c, faces=c.faces); c.to_mesh(b); c.free()
    for me in (a, b):
        me.materials.clear(); me.materials.append(None); me.materials.append(None)
    b.polygons.foreach_set('material_index', [1] * len(b.polygons))      # cut faces keep index 1 and become dark seals
    col = bpy.context.scene.collection; oa, ob = bpy.data.objects.new('tmpA', a), bpy.data.objects.new('tmpB', b); col.objects.link(oa); col.objects.link(ob)
    md = oa.modifiers.new('cut', 'BOOLEAN'); md.object = ob; md.operation = 'DIFFERENCE'; md.solver = 'EXACT'; md.use_self = True; md.material_mode = 'INDEX'
    ev = oa.evaluated_get(bpy.context.evaluated_depsgraph_get()); out = bmesh.new(); out.from_mesh(ev.to_mesh()); ev.to_mesh_clear()
    for o in (oa, ob): bpy.data.objects.remove(o)
    bpy.data.meshes.remove(a); bpy.data.meshes.remove(b)
    if more: return boolean(out, *more)                                # hollow first, then openings
    print('[CAR] boolean', len(out.verts), 'z', round(min(v.co.z for v in out.verts), 2), round(max(v.co.z for v in out.verts), 2))
    return out


def shell(poly, hw, fn=None, bev=.05, seg=3, ystep=.30, zstep=.17, xcuts=(-.75, -.4, 0, .4, .75)):
    """Side profile (y, z) extruded across the width, bevelled, sliced and shaped by fn(co)."""
    bm = bmesh.new(); a = [bm.verts.new((-hw, y, z)) for y, z in poly]; b = [bm.verts.new((hw, y, z)) for y, z in poly]; n = len(poly)
    bm.faces.new(a); bm.faces.new(b[::-1])
    for i in range(n): bm.faces.new((a[i], b[i], b[(i + 1) % n], a[(i + 1) % n]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bev: bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bev, segments=seg, profile=.5, affect='EDGES', clamp_overlap=True)
    ys, zs = [p[0] for p in poly], [p[1] for p in poly]
    for co, no in [((x * hw, 0, 0), (1, 0, 0)) for x in xcuts] + [((0, y, 0), (0, 1, 0)) for y in np.arange(min(ys) + ystep / 2, max(ys), ystep)] + [((0, 0, z), (0, 0, 1)) for z in np.arange(min(zs) + zstep / 2, max(zs), zstep)]:
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=co, plane_no=no, dist=1e-5)
    if fn:
        for v in bm.verts: fn(v.co)
    return bm


def arc(mb, M, r0, r1, x0, x1, a0, a1, mat, seg=28, bev=.012):
    """Rectangular section swept around X. Angles in degrees from +Y to +Z."""
    s = [(r0, x0), (r1 - bev, x0), (r1, x0 + bev), (r1, x1 - bev), (r1 - bev, x1), (r0, x1)]; vs, fs, k = [], [], len(s)
    for i in range(seg + 1):
        a = math.radians(a0 + (a1 - a0) * i / seg); vs += [(x, r * math.cos(a), r * math.sin(a)) for r, x in s]
    for i in range(seg):
        for j in range(k): q = (j + 1) % k; fs.append([i * k + j, i * k + q, i * k + k + q, i * k + k + j])
    fs += [list(range(k))[::-1], [seg * k + j for j in range(k)]]
    if (x1 > x0) != (a1 > a0): fs = [f[::-1] for f in fs]
    mb.add(vs, fs, mat, M)


def groove(cut, pts, x, w=.007, depth=.050):
    """Panel gap on the side: a thin closed trench along pts (y, z), on both sides of the car."""
    n = len(pts)
    for i in range(n):
        (y0, z0), (y1, z1) = pts[i], pts[(i + 1) % n]; L = math.hypot(y1 - y0, z1 - z0); a = math.degrees(math.atan2(z1 - z0, y1 - y0))
        for s in (-1, 1): cut.rbox(depth * 2 + .06, L + w, w, 'c', T(s * (x + .03), (y0 + y1) / 2, (z0 + z1) / 2, rx=a), 0)


def rounded(poly, r=.05, n=5):
    """polygon with filleted corners"""
    out, k = [], len(poly)
    for i in range(k):
        a, b, c = (Vector((*poly[(i + d) % k], 0)) for d in (-1, 0, 1)); u, w = (a - b).normalized(), (c - b).normalized(); q = min(r, (a - b).length * .45, (c - b).length * .45)
        for t in np.linspace(0, 1, n): p = (b + u * q) * (1 - t) ** 2 + b * 2 * t * (1 - t) + (b + w * q) * t * t; out.append((p.x, p.y))
    return out


def prism(mb, poly, h0, h1, mat, M, bev=.006, seg=2):
    """polygon in XY extruded along Z with rounded edges"""
    bm = bmesh.new(); a = [bm.verts.new((x, y, h0)) for x, y in poly]; b = [bm.verts.new((x, y, h1)) for x, y in poly]; n = len(poly); bm.faces.new(a[::-1]); bm.faces.new(b)
    for i in range(n): bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bev: bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bev, segments=seg, profile=.5, affect='EDGES', clamp_overlap=True)
    mb.add_bm(bm, mat, M)


def build_wheel(R, W, spokes=6):
    """Axis along X, outer face towards +X. All-terrain tyre on a cast six-spoke rim with brakes behind."""
    m = MB(); X = T(ry=90); rr = R * .595; h = W / 2
    m.lathe([(rr, -h * .86), (rr + .015, -h * .95), (R * .74, -h * 1.0), (R * .84, -h * 1.01), (R * .92, -h * .95), (R - .020, -h * .80), (R - .014, -h * .3), (R - .014, h * .3), (R - .020, h * .80), (R * .92, h * .95), (R * .84, h * 1.01), (R * .74, h * 1.0), (rr + .015, h * .95), (rr, h * .86)], 'c_tire', X, 84)
    for q in (.655, .675, .87): m.lathe([(R * q - .004, h * .985), (R * q, h * 1.028), (R * q + .004, h * .985)], 'c_tire', X, 72)
    N = 42                                                                    # tread: interlocking centre blocks, shoulder lugs
    for i in range(N):
        a = 360 / N * i
        for s in (-1, 1):
            b = a + (180 / N if s > 0 else 0); g = 1 if i % 2 else .82
            m.rbox(W * .175, R * .112 * g, .024, 'c_tire', T(rx=b) @ T(s * W * .115, 0, R - .004, rz=s * 20), .003, 1); m.rbox(W * .10, R * .085, .023, 'c_tire', T(rx=b + 90 / N) @ T(s * W * .265, 0, R - .006, rz=-s * 26), .003, 1)
            m.rbox(W * .150, R * .098 * g, .026, 'c_tire', T(rx=b + 90 / N) @ T(s * W * .405, 0, R - .011, ry=s * 14, rz=-s * 6), .004, 1); m.rbox(.012, R * .075, R * .075 * g, 'c_tire', T(rx=b + 90 / N) @ T(s * h * .985, 0, R * .915, ry=s * 11), .004, 1)
    for k0 in (0, 180):                                                      # sidewall lettering
        for i, ch in enumerate('NOMAD A/T'):
            if ch != ' ': text_geo(ch, R * .115, T(rx=k0 + (4 - i) * 7.2) @ T(h * 1.000, 0, R * .755, rx=90, rz=90), m, 'c_text', .0012)
    m.lathe([(rr * .93, -h * .86), (rr + .004, -h * .88), (rr + .004, -h * .70), (rr * .90, -h * .6), (rr * .88, h * .45), (rr * .96, h * .72), (rr + .004, h * .80), (rr + .010, h * .95), (rr * .985, h * .98), (rr * .945, h * .90), (rr * .90, h * .62), (rr * .86, h * .40), (rr * .84, -h * .6), (rr * .93, -h * .86)], 'c_rim', X, 72)
    a0, a1 = rr * .20, rr * .915; w0, w1, w2 = rr * .150, rr * .095, rr * .165                    # spoke outline in the wheel plane, dished along the axle
    for i in range(spokes):
        for d in (-1, 1):
            vs = []; st = np.linspace(0, 1, 7)
            for t in st:
                rad = a0 + (a1 - a0) * t; off = d * (rr * .055 + rr * .105 * t); wd = (w0 * (1 - t) ** 2 + w1 * 2 * t * (1 - t) + w2 * t * t) * .60; zf = h * (.52 + .20 * math.sin(t * 2.2)); zb = zf - .036 + .008 * t
                vs += [(zb, off - wd, rad), (zf - .007, off - wd, rad), (zf, off - wd + .006, rad), (zf, off + wd - .006, rad), (zf - .007, off + wd, rad), (zb, off + wd, rad)]
            fs = [[i_ * 6 + j_, i_ * 6 + (j_ + 1) % 6, i_ * 6 + 6 + (j_ + 1) % 6, i_ * 6 + 6 + j_] for i_ in range(6) for j_ in range(6)]; bm = bmesh.new(); V = [bm.verts.new(v) for v in vs]; [bm.faces.new([V[q] for q in f]) for f in fs]; bmesh.ops.recalc_face_normals(bm, faces=bm.faces); m.add_bm(bm, 'c_rim', T(rx=360 / spokes * i))
    m.lathe([(rr * .30, h * .25), (rr * .30, h * .50), (rr * .275, h * .56), (rr * .17, h * .57), (rr * .155, h * .50)], 'c_rim', X, 48); m.lathe([(rr * .155, h * .46), (rr * .150, h * .66), (rr * .135, h * .69), (0, h * .70)], 'c_gloss', X, 36); m.lathe([(rr * .100, h * .690), (rr * .105, h * .705), (rr * .112, h * .690)], 'c_chrome', X, 32)
    for i in range(6): m.lathe([(.0165, 0), (.0165, .006), (.0115, .010), (.0110, .026), (.008, .030), (0, .030)], 'c_chrome', T(rx=60 * i + 30) @ T(h * .545, 0, rr * .222, ry=90), 6)
    m.cyl(.0045, 0, .035, 'c_dark', T(rx=14) @ T(h * .80, 0, rr * .90, ry=100), 8)
    m.lathe([(rr * .30, -h * .10), (rr * .78, -h * .10), (rr * .785, -h * .06), (rr * .785, h * .06), (rr * .78, h * .10), (rr * .30, h * .10)], 'c_metal', X, 56)               # ventilated disc
    for i in range(36): m.cyl(.0045, 0, .002, 'c_dark', T(rx=10 * i) @ T(h * .10, 0, rr * (.45 + .09 * (i % 3)), ry=90), 8, 0)
    return m


def running_gear(m, sp, zc=.0):
    R, tr, tw = sp['R'], sp['track'], sp['tw']; y0, y1 = min(sp['axles']), max(sp['axles'])
    for s in (-1, 1): m.rbox(.09, y1 - y0 + 1.1, .13, 'c_dark', T(s * .44, (y0 + y1) / 2, R + .10), .015, 1)
    m.rbox(.78, y1 - y0 - 2 * R - .30, .20, 'c_dark', T(0, (y0 + y1) / 2, R + .04), .03, 2)
    for y in sp['axles']:
        m.tube([(-tr + .10, y, R), (tr - .10, y, R)], .045, 'c_dark', sides=10); m.lathe([(0, -.13), (.09, -.12), (.14, -.05), (.14, .05), (.09, .12), (0, .13)], 'c_dark', T(.1, y, R, rx=90), 20)
        for s in (-1, 1):
            m.tube([(s * (tr - .24), y + .10, R - .02), (s * (tr - .30), y + .12, R + .46)], .022, 'c_metal', sides=10); m.tube([(s * (tr - .24), y + .10, R + .08), (s * (tr - .29), y + .12, R + .36)], .036, 'c_orange', sides=12)
            m.tube([(s * (tr - .27) + .062 * math.cos(q), y + .11 + .062 * math.sin(q), R + .06 + .012 * q) for q in np.linspace(0, 25, 90)], .0085, 'c_trim', sides=6)
            m.tube([(s * .40, y + (.62 if y < 0 else -.62), R + .02), (s * (tr - .20), y, R - .05)], .026, 'c_dark', sides=8)


def lidar(m, M, r=.10):
    m.lathe([(r * .9, 0), (r * 1.15, .01), (r * 1.15, .035), (r, .042)], 'c_trim', M, 32); m.lathe([(r, .042), (r, .115)], 'c_glass', M, 32); m.lathe([(r, .115), (r * 1.06, .118), (r * 1.06, .135), (r * .9, .150), (0, .154)], 'c_trim', M, 32)


def case(m, M, sx, sy, sz, mat='c_cargo'):
    m.rbox(sx, sy, sz, mat, M, .02, 2)
    for y in np.linspace(-sy * .38, sy * .38, 4): m.rbox(sx + .014, .035, sz * .94, mat, M @ T(0, y, 0), .006, 1)
    m.rbox(sx + .01, sy + .01, .014, 'c_dark', M @ T(0, 0, sz * .22), .003, 1)
    for y in (-sy * .25, sy * .25): m.rbox(.012, .06, .07, 'c_metal', M @ T(sx / 2 + .010, y, sz * .22), .004, 1); m.rbox(.012, .06, .07, 'c_metal', M @ T(-sx / 2 - .010, y, sz * .22), .004, 1)


def add_cut(m, bm, mat, seal='c_dark'):
    bm.verts.index_update(); vs = [v.co[:] for v in bm.verts]
    for k, mt in ((0, mat), (1, seal)):
        fc = [f for f in bm.faces if (f.material_index == 1) == (k == 1)]; fs = [[v.index for v in f.verts] for f in fc]
        if k == 0 and callable(mt):                                          # material picked per face
            b = len(m.v); m.add(vs, [], 'c_paint')
            for q, f in zip(fs, fc): m.f.append([b + i for i in q]); m.m.append(m.mi(mt(f)))
        elif k == 0: b = len(m.v); m.add(vs, fs, mt)
        else: i = m.mi(mt); m.f += [[b + q for q in f] for f in fs]; m.m += [i] * len(fs)
    bm.free()


# --- wagon / pickup --------------------------------------------------------------
SIDE = ((.44, .885), (.52, .915), (.60, .936), (.72, .941), (.84, .936), (.94, .938), (1.01, .948), (1.045, .953), (1.075, .945), (1.13, .932), (1.20, .912), (1.26, .890))      # half width over height


def opening(cut, poly, hw=1.2, r=.055):
    """side windows: a rounded (y, z) outline cut across the whole cabin"""
    poly = rounded(poly, r); cut.add([(-hw, y, z) for y, z in poly] + [(hw, y, z) for y, z in poly], [list(range(len(poly))), list(range(len(poly), 2 * len(poly)))[::-1]] + [[i, i + len(poly), (i + 1) % len(poly) + len(poly), (i + 1) % len(poly)] for i in range(len(poly))], 'c')


def seat(m, x, y, z=1.0):
    m.rbox(.50, .50, .15, 'c_seat', T(x, y + .22, z - .12, rx=5), .05, 3); m.rbox(.47, .13, .66, 'c_seat', T(x, y - .06, z + .24, rx=12), .05, 3)
    for q in (-1, 1): m.rbox(.08, .16, .50, 'c_seat', T(x + q * .205, y - .035, z + .20, rx=12), .035, 2); m.cyl(.006, 0, .09, 'c_chrome', T(x + q * .06, y - .135, z + .56, rx=12), 8)
    m.rbox(.27, .10, .19, 'c_seat', T(x, y - .150, z + .685, rx=12), .04, 3)


def lamp(m, head, gl, M, r=.095):
    """round headlight: black bezel, chrome reflector, projector, clear cover"""
    m.lathe([(r * 1.16, -.05), (r * 1.16, .020), (r * 1.08, .030), (r, .022), (r * .98, -.01)], 'c_gloss', M, 48); m.lathe([(r * .98, -.01), (r * .80, -.030), (r * .50, -.045), (r * .42, -.045)], 'c_chrome', M, 48)
    head.lathe([(r * .95, .006), (r * .86, .008), (r * .86, .004)], 'c_head', M, 48)
    m.lathe([(r * .46, -.045), (r * .46, .000), (r * .40, .004)], 'c_gloss', M, 36); head.lathe([(r * .40, -.012), (r * .22, .000), (0, .004)], 'c_head', M, 32); m.rbox(r * 1.5, .007, .012, 'c_gloss', M @ T(0, 0, -.012), .002, 1)
    gl.lathe([(r * 1.0, .020), (r * .75, .029), (r * .4, .034), (0, .036)], 'c_lens', M, 40)


def build_4x4(kind):
    sp = SPEC[kind]; pk = kind == 'pickup'; fa, ra = sp['axles']; R = sp['R']; tail = -2.36 if not pk else -2.62
    m, head, tl, stat, gl = MB(), MB(), MB(), MB(), MB(); sm = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(min(max((x - a) / (b - a), 0), 1))

    def shape(c):
        sg = 1 if c.x > 0 else -1; u = abs(c.x) / .955; y, z = c.y, c.z; w = float(np.interp(z, [q[0] for q in SIDE], [q[1] for q in SIDE]))
        w *= 1 - .085 * max(0, (y - 1.55) / .85) ** 2.4 - .045 * max(0, (-1.6 - y) / .9) ** 2.4                                # plan taper of nose and tail
        for ay in (fa, ra): w += .040 * (1 - sm(math.hypot(y - ay, z - R), R + .10, R + .36)) * sm(z, .45, .60)               # flared fenders
        c.x = sg * u * w
        if y > 1.7: c.y -= .115 * u ** 2.6 * sm(y, 1.7, 2.3)                                                                   # bowed front and rear faces
        if y < -1.9: c.y += .055 * u ** 2.6 * sm(-y, 1.9, 2.4)
        if z > 1.0 and y > .9: c.z += .034 * (1 - u * u) + .020 * (1 - sm(u, .38, .47)) * sm(y, .95, 1.2) * (1 - sm(y, 2.0, 2.3)) - .012 * sm(u, .50, .62) * (1 - sm(u, .70, .82))      # bonnet crown, power dome
        elif z > 1.12 and pk: c.z += .010 * u
    low = [(tail + .03, .58), (tail - .02, .70), (tail - .03, 1.00), (tail - .01, 1.16), (tail + .03, 1.21), (.98, 1.225), (1.15, 1.215), (1.75, 1.180), (2.18, 1.115), (2.32, 1.045), (2.37, .93), (2.36, .72), (2.26, .58), (1.3, .49), (-1.3, .49)]
    cut = MB()
    for y in (fa, ra):
        for s in (-1, 1): cut.cyl(R + .095, 0, .60, 'c', T(s * .56, y, R + .03, ry=90 * s), 72, 0)
    sx = .955; bd = -.88 if not pk else -.80
    groove(cut, rounded([(.86, .60), (.86, 1.24), (-.16, 1.24), (-.16, .60)], .05), sx); groove(cut, rounded([(-.172, 1.24), (bd, 1.24), (bd, .84), (-.74, .60), (-.172, .60)], .05), sx)
    if not pk: groove(cut, rounded([(-1.78, 1.10), (-1.78, .95), (-1.62, .95), (-1.62, 1.10)], .03, 4), sx, .005)               # filler flap
    for s in (-1, 1): cut.rbox(.006, 1.30, .07, 'c', T(s * .815, 1.68, 1.17, rx=-5.4, rz=s * 2.2), 0)                              # bonnet shut lines
    cut.rbox(1.64, .006, .08, 'c', T(0, 1.055, 1.245), 0)
    for s in (-1, 1): [cut.rbox(.24, .022, .06, 'c', T(s * .60, 1.30 + .055 * k, 1.205, rx=-5, rz=s * 6), 0) for k in range(4)]     # louvres
    prism(cut, rounded([(-.80, .795), (.80, .795), (.80, 1.005), (-.80, 1.005)], .06), -.16, .14, 'c', T(0, 2.34, 0, rx=90), 0)   # grille and lamp recess
    prism(cut, rounded([(-.40, .625), (.40, .625), (.36, .725), (-.36, .725)], .02), -.10, .10, 'c', T(0, 2.36, 0, rx=90), 0)
    cut.rbox(1.54, 1.86 if not pk else 1.80, .62, 'c', T(0, .05 if not pk else .08, 1.04), 0)                                        # cabin well
    if pk: cut.rbox(1.54, 1.54, .62, 'c', T(0, -1.75, 1.20), 0); cut.rbox(1.62, .06, .006, 'c', T(0, tail - .02, .70), 0); [cut.rbox(.006, .09, .50, 'c', T(s * .80, tail - .02, .97), 0) for s in (-1, 1)]
    else: cut.rbox(1.00, 1.36, .40, 'c', T(0, -1.52, 1.10), 0); cut.rbox(1.30, .06, .006, 'c', T(0, tail - .03, .74), 0); [cut.rbox(.006, .09, .55, 'c', T(s * .65, tail - .02, 1.015), 0) for s in (-1, 1)]
    add_cut(m, boolean(shell(low, .955, shape, .055, 4, .045, .036, (-.80, -.70, -.60, -.52, -.44, -.38, -.2, 0, .2, .38, .44, .52, .60, .70, .80)), cut), 'c_paint')

    # cabin: hollow frame, thin tinted panes, furnished interior
    gr = -2.27 if not pk else -.92
    def cab(ins, zb=1.16): return [(gr + ins, zb), (gr + .015 + ins, 1.30), (gr + .10 + ins, 1.74 - ins * .6), (gr + .17 + ins, 1.84 - ins * .8), (gr + .34 + ins, 1.895 - ins), (-.6 if not pk else -.3, 1.918 - ins), (.10, 1.905 - ins), (.34 - ins * .4, 1.870 - ins), (1.10 - ins * 1.1, 1.19), (1.10 - ins * 1.1, zb)]
    def cabin(c):
        t = max(0, c.z - 1.18) / .70; u = abs(c.x) / .86; c.x *= 1 - .055 * t - .085 * t * t
        if c.z > 1.60: c.z += .034 * (1 - min(u, 1) ** 2) * sm(c.z, 1.60, 1.85)
        if c.y > .1: c.y -= .115 * u ** 2.4 * sm(c.y, .1, .5)
        if c.y < gr + .4: c.y += .05 * u ** 2.4 * (1 - sm(c.y, gr + .1, gr + .4))
    XC = (-.75, -.6, -.45, -.3, -.15, 0, .15, .3, .45, .6, .75)
    g_ = shell(cab(.013), .862, cabin, .045, 4, .16, .10, XC); bmesh.ops.delete(g_, geom=[f for f in g_.faces if max(v.co.z for v in f.verts) < 1.21 or f.calc_center_median().z > 1.86], context='FACES'); gl.add_bm(g_, 'c_window')
    hollow = MB(); hollow.add_bm(shell(cab(.050, 1.05), .822, cabin, .03, 2, .3, .2), 'c'); cut = MB()
    def through(poly, hw=1.2):
        opening(cut, poly, hw)
    through([(.815, 1.250), (.350, 1.745), (.262, 1.815), (-.105, 1.825), (-.115, 1.250)])
    through([(-.215, 1.250), (-.205, 1.825), (-.735, 1.80), (-.80, 1.250)] if pk else [(-.215, 1.250), (-.205, 1.825), (-1.06, 1.815), (-1.17, 1.250)])
    if not pk: through([(-1.30, 1.285), (-1.17, 1.812), (-1.97, 1.780), (-2.08, 1.285)])
    a = math.degrees(math.atan2(1.19 - 1.870, 1.10 - .34)); prism(cut, rounded([(-.74, -.44), (.74, -.44), (.665, .44), (-.665, .44)], .07), -.10, .30, 'c', T(0, .72, 1.530, rx=a) @ T(0, 0, 0, rz=180), 0)      # windscreen
    prism(cut, rounded([(-.68, -.20), (.68, -.20), (.63, .21), (-.63, .21)], .07), -.35, .35, 'c', T(0, gr + .02, 1.545, rx=90), 0)
    strips = [((-.110, 1.25), (-.110, 1.82)), ((-.210, 1.25), (-.207, 1.82))] + ([] if pk else [((-1.170, 1.25), (-1.060, 1.815)), ((-1.306, 1.25), (-1.168, 1.815))])
    def skin(f):                                                                                                                     # blacked-out pillars between the panes
        c = f.calc_center_median()
        if abs(f.normal.x) > .75 and 1.252 < c.z < 1.812:
            at = [y0 + (y1_ - y0) * (c.z - 1.25) / .568 for (y0, _), (y1_, _) in strips]
            if any(at[q + 1] < c.y < at[q] for q in range(0, len(at), 2)): return 'c_gloss'
        return 'c_paint'
    sh_ = shell(cab(0), .875, cabin, .050, 4, .10, .07, XC)
    for co, no in [((0, 0, 1.252), (0, 0, 1)), ((0, 0, 1.812), (0, 0, 1))] + [((0, y0, z0_), (0, z1_ - z0_, y0 - y1_)) for (y0, z0_), (y1_, z1_) in strips]: bmesh.ops.bisect_plane(sh_, geom=sh_.verts[:] + sh_.edges[:] + sh_.faces[:], plane_co=co, plane_no=no, dist=1e-5)
    fr = boolean(sh_, hollow, cut); fr.normal_update(); add_cut(m, fr, skin)
    for s in (-1, 1):                                                                                                                # belt seal, roof ribs
        m.tube([(s * .872, y, 1.236) for y in np.linspace(.92, gr + .10, 12)], .009, 'c_gloss', sides=6)
    if not pk:
        for x in np.linspace(-.42, .42, 5): m.rbox(.045, 1.15, .014, 'c_paint', T(x, -1.35, 1.936 - .030 * (x / .6) ** 2), .006, 2)
    m.tube([(x, 1.105 - .12 * abs(x / .86) ** 2.4, 1.212 - .01 * abs(x)) for x in np.linspace(-.84, .84, 15)], .016, 'c_trim', sides=8)                    # cowl
    for s in (-1, 1): m.tube([(s * .40 - .28, 1.085, 1.225), (s * .40 - .30, 1.03, 1.27)], .010, 'c_dark', sides=8); m.tube([(s * .40 - .30, 1.03, 1.272), (s * .40 + .22, .985, 1.300)], .0065, 'c_dark', sides=6); m.rbox(.56, .008, .014, 'c_dark', T(s * .40 - .02, 1.013, 1.290, ry=-3.2, rz=-5), .002, 1)
    # interior
    m.rbox(1.46, .40, .20, 'c_seat', T(0, .80, 1.13), .06, 3); m.rbox(1.36, .24, .08, 'c_dark', T(0, .72, 1.235), .03, 2); m.rbox(.34, .03, .17, 'c_gloss', T(0, .56, 1.24, rx=-14), .01, 2); m.rbox(.26, 1.05, .28, 'c_dark', T(0, -.05, .90), .04, 2)
    for x in (-.40, .40): seat(m, x, -.22 if not pk else -.12, 1.0)
    if not pk: [seat(m, x, -1.02, 1.0) for x in (-.42, 0, .42)]; m.rbox(.96, .70, .34, 'c_cargo', T(0, -1.80, 1.12), .03, 2)
    head.rbox(.10, .03, .012, 'c_head', T(0, .20, 1.835), .003, 1); m.rbox(.24, .035, .07, 'c_gloss', T(0, .40, 1.72, rx=10), .02, 2)

    # arches: slim moulded trim, liners
    for y in (fa, ra):
        for s in (-1, 1):
            arc(m, T(0, y, R + .03), R + .078, R + .128, s * .90, s * 1.000, -12, 192, 'c_trim', 48, .016); arc(m, T(0, y, R + .03), R + .090, R + .100, s * .50, s * .93, -6, 186, 'c_dark', 36, .002)
        for s in (-1, 1): m.rbox(.30, .012, .30, 'c_dark', T(s * .83, y - R - .115, .40, rx=-6), .003, 1)                               # mud flaps
    for s in (-1, 1):
        L = fa - ra - 2 * R - .30; yc = (fa + ra) / 2
        m.rbox(.050, L, .105, 'c_trim', T(s * .925, yc, .545), .018, 3); m.tube([(s * .90, yc + L / 2 - .06, .50), (s * 1.00, yc + L / 2 - .17, .425), (s * 1.00, yc - L / 2 + .17, .425), (s * .90, yc - L / 2 + .06, .50)], .026, 'c_dark', sides=14)
        m.rbox(.115, L - .46, .012, 'c_dark', T(s * .985, yc, .452), .004, 1); [m.rbox(.09, .012, .006, 'c_metal', T(s * .985, yc + q, .460), .002, 1) for q in np.linspace(-L * .33, L * .33, 22)]
        for y, x in ((.00, .953), (bd + .14, .952)):                                                                                    # flush pull handles
            m.rbox(.010, .215, .062, 'c_gloss', T(s * (x - .006), y, 1.090), .004, 2); m.rbox(.024, .185, .024, 'c_paint', T(s * (x + .012), y, 1.096), .010, 3)
        # mirror on the door, amber repeater
        m.tube([(s * .885, .80, 1.262), (s * .985, .775, 1.300)], .018, 'c_trim', sides=10); m.rbox(.215, .105, .160, 'c_gloss', T(s * 1.065, .775, 1.360, rz=-s * 8), .036, 4); m.rbox(.180, .008, .125, 'c_chrome', T(s * 1.060, .720, 1.360, rz=-s * 8), .003, 1); m.rbox(.11, .012, .010, 'c_amber', T(s * 1.085, .830, 1.330, rz=-s * 8), .003, 1)
        m.rbox(.010, .085, .030, 'c_amber', T(s * .925, 2.02, .985, rz=s * 5), .004, 2); m.rbox(.010, .085, .030, 'c_redlens', T(s * .925, tail + .20, .985), .004, 2)
        text_geo('NOMAD', .060, T(s * .954, 1.125, 1.128, rx=88, rz=90 * s), m, 'c_chrome', .003); m.lathe([(.024, 0), (.024, .006), (0, .007)], 'c_dark', T(s * .940, -1.70, 1.025, ry=90 * s), 20)
    sn = [(.86, 1.62, 1.05), (.935, 1.50, 1.12), (.940, 1.22, 1.21), (.905, 1.02, 1.32), (.775, .46, 1.80), (.765, .42, 1.94)]; m.tube(sn, [.034, .036, .034, .032, .030, .032], 'c_trim', sides=16); m.rbox(.085, .115, .125, 'c_trim', T(.765, .425, 1.99), .028, 3); [m.rbox(.066, .004, .008, 'c_dark', T(.765, .484, 1.955 + .016 * k), .001, 1) for k in range(5)]

    # front end
    m.rbox(1.62, .03, .23, 'c_dark', T(0, 2.215, .90), .005, 1)
    prism(m, rounded([(-.465, .815), (.465, .815), (.465, .985), (-.465, .985)], .03), -.012, .012, 'c_dark', T(0, 2.300, 0, rx=90), .004, 1)
    for k in range(4): m.rbox(.93, .030, .016, 'c_gloss', T(0, 2.318, .838 + .0425 * k), .005, 2)
    for x in np.linspace(-.40, .40, 9): m.rbox(.010, .022, .16, 'c_gloss', T(x, 2.316, .900), .003, 1)
    text_geo('NOMAD', .095, T(0, 2.338, .902, rx=90, rz=180), m, 'c_chrome', .006)
    for s in (-1, 1):
        lamp(m, head, gl, T(s * .625, 2.268, .902, rx=-90, rz=0), .088); m.rbox(.030, .02, .15, 'c_amber', T(s * .755, 2.232, .902, rz=-s * 14), .006, 2)
    # steel winch bumper with tapered ends, fogs, hoop, plate, recovery points
    prism(m, rounded([(-.56, 2.36), (.56, 2.36), (.94, 2.12), (.985, 1.99), (.90, 1.99), (.84, 2.09), (.52, 2.27), (-.52, 2.27), (-.84, 2.09), (-.90, 1.99), (-.985, 1.99), (-.94, 2.12)][::-1], .03, 4), .555, .690, 'c_trim', T(0, .115, 0), .014, 3)
    m.rbox(.98, .13, .03, 'c_trim', T(0, 2.505, .565), .010, 2); m.rbox(.62, .012, .050, 'c_dark', T(0, 2.480, .625), .004, 1); m.rbox(.20, .016, .034, 'c_metal', T(0, 2.488, .625), .006, 2); m.lathe([(.016, 0), (.020, .012), (.012, .030), (0, .034)], 'c_metal', T(0, 2.494, .625, rx=-90), 12)
    for s in (-1, 1):
        m.lathe([(.046, -.02), (.046, .010), (.040, .014), (.036, 0)], 'c_gloss', T(s * .70, 2.385, .625, rx=-90, rz=0) @ T(0, 0, 0, ry=s * 32), 28); m.lathe([(.036, .000), (.015, -.012), (0, -.012)], 'c_chrome', T(s * .70, 2.385, .625, rx=-90) @ T(0, 0, 0, ry=s * 32), 24); gl.lathe([(.037, .008), (.018, .012), (0, .013)], 'c_lens', T(s * .70, 2.385, .625, rx=-90) @ T(0, 0, 0, ry=s * 32), 24)
        m.rbox(.024, .10, .075, 'c_trim', T(s * .43, 2.51, .600), .008, 2); m.tube([(s * .43 + .001, 2.555 + .030 * math.cos(q), .590 + .034 * math.sin(q)) for q in np.linspace(-2.3, 2.3, 13)], .0085, 'c_redlens', sides=8)
    m.tube([(-.40, 2.45, .69), (-.385, 2.465, .80), (-.33, 2.47, .845), (.33, 2.47, .845), (.385, 2.465, .80), (.40, 2.45, .69)], .019, 'c_trim', sides=12); m.rbox(.98, .34, .012, 'c_metal', T(0, 2.30, .490, rx=22), .004, 1)
    [m.rbox(.030, .22, .010, 'c_dark', T(x, 2.30, .499, rx=22), .003, 1) for x in (-.24, -.08, .08, .24)]
    # rear
    zb = .60; prism(m, rounded([(-.90, .06), (-.80, -.09), (.80, -.09), (.90, .06)], .03, 4), zb - .065, zb + .065, 'c_trim', T(0, tail - .03, 0), .014, 3); m.rbox(.09, .15, .07, 'c_dark', T(0, tail - .15, zb - .07), .01, 1); m.cyl(.026, 0, .10, 'c_metal', T(-.62, tail - .02, .46, rx=90), 18)
    for s in (-1, 1):
        x = s * .800; m.rbox(.120, .040, .285, 'c_gloss', T(x, tail - .004, .985, rz=-s * 5), .014, 3); tl.rbox(.082, .012, .120, 'c_tail', T(x, tail - .026, 1.045, rz=-s * 5), .010, 2); m.rbox(.082, .012, .045, 'c_amber', T(x, tail - .026, .955, rz=-s * 5), .006, 2); m.rbox(.082, .012, .040, 'c_chrome', T(x, tail - .026, .900, rz=-s * 5), .006, 2)
        m.rbox(.10, .008, .025, 'c_redlens', T(s * .66, tail - .122, zb), .003, 1)
    tl.rbox(.30, .010, .012, 'c_tail', T(0, gr - .004 if not pk else gr + .02, 1.800 if not pk else 1.86), .003, 1)
    if not pk:
        m.merge(build_wheel(R * .95, sp['tw'] * .88), T(.10, tail - .155, 1.075, rz=-90)); m.rbox(.26, .10, .26, 'c_dark', T(.10, tail - .06, 1.06), .02, 1); m.rbox(.10, .03, .05, 'c_gloss', T(-.50, tail - .035, 1.02), .012, 2)
        for z in (.86, 1.14): m.rbox(.06, .035, .05, 'c_paint', T(.64, tail - .035, z), .010, 2)
        case(m, T(-.30, -1.02, 2.110), .62, .85, .20); case(m, T(.36, -1.14, 2.095), .55, .60, .17, 'c_dark'); m.rbox(.95, .34, .035, 'c_cell', T(.0, -1.80, 2.045), .006, 1)
        for x in (-.34, -.20, .30, .44): m.rbox(.028, *((.862, .004, 'c_dark', T(x, -1.02, 2.212)) if x < 0 else (.612, .004, 'c_seat', T(x, -1.14, 2.182))), .001, 1)
    else:
        for k in range(9): m.rbox(1.50, .035, .012, 'c_dark', T(0, -1.10 - .155 * k, .895), .003, 1)
        case(m, T(-.36, -1.45, 1.17), .70, .92, .52); case(m, T(.40, -1.34, 1.09), .62, .62, .36, 'c_panel'); case(m, T(.40, -1.34, 1.36), .56, .56, .16, 'c_dark'); case(m, T(.10, -2.20, 1.03), 1.2, .36, .26)
        for s in (-1, 1): m.tube([(s * .76, -.98, 1.20), (s * .73, -1.02, 1.74), (s * .66, -1.02, 1.86), (s * .55, -1.02, 1.91), (0, -1.02, 1.92)], .030, 'c_trim', sides=16); m.tube([(s * .735, -1.03, 1.72), (s * .78, -2.10, 1.22)], .024, 'c_trim', sides=12); m.rbox(.075, 1.62, .035, 'c_trim', T(s * .845, -1.78, 1.238), .012, 2)
        text_geo('NOMAD', .15, T(0, tail - .034, .98, rx=90), m, 'c_gloss', .003)
    # roof rack with tie-downs, light bar with separate cells, lidar
    zr = 1.915; y1 = gr + .32
    for s in (-1, 1):
        m.tube([(s * .64, .06, zr + .055), (s * .64, .02, zr + .095), (s * .64, y1 + .04, zr + .095), (s * .64, y1, zr + .055)], .014, 'c_trim', sides=12)
        for y in np.linspace(-.05, y1 + .12, 4 if not pk else 2): m.rbox(.05, .07, .085, 'c_trim', T(s * .66, y, zr + .02, ry=-s * 12), .012, 2)
    for y in np.linspace(-.02, y1 + .10, 9 if not pk else 4): m.rbox(1.28, .045, .018, 'c_trim', T(0, y, zr + .088), .006, 2)
    m.rbox(1.02, .060, .062, 'c_gloss', T(0, .13, zr + .070), .014, 3); [m.tube([(s * .53, .13, zr + .07), (s * .56, .10, zr + .00)], .012, 'c_trim', sides=8) for s in (-1, 1)]
    for k in range(12): x = -.4565 + .083 * k; m.rbox(.072, .004, .046, 'c_chrome', T(x, .160, zr + .070), .002, 1); head.rbox(.022, .004, .022, 'c_head', T(x, .163, zr + .070), .004, 2)
    gl.rbox(.99, .003, .050, 'c_lens', T(0, .169, zr + .070), 0)
    lidar(m, T(0, -.16, zr + .100), .085); stat.lathe([(.101, .012), (.104, .016), (.104, .022), (.101, .026)], 'c_stat', T(0, -.16, zr + .100), 40)
    for s in (-1, 1): stat.rbox(.006, .34, .008, 'c_stat', T(s * .944, .35, .655), .002, 1); m.lathe([(.026, 0), (.026, .03), (.016, .040), (0, .042)], 'c_glass', T(s * .60, .20, zr - .035), 18)
    m.tube([(-.60, y1 + .10, zr), (-.62, y1 - .02, zr + .80)], [.006, .002], 'c_dark', sides=6); m.lathe([(.016, 0), (.012, .05), (.006, .055)], 'c_dark', T(-.60, y1 + .10, zr - .01), 12)
    running_gear(m, sp)
    return m, head, tl, stat, gl


# --- 6x6 hauler -------------------------------------------------------------------
def build_hauler():
    sp = SPEC['hauler']; R = sp['R']; m, head, tl, stat, gl = MB(), MB(), MB(), MB(), MB(); hw = 1.12

    sm = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(min(max((x - a) / (b - a), 0), 1));

    def shape(c):
        u = abs(c.x) / hw; t = max(0, c.z - 1.55); c.x *= 1 - .035 * t - .03 * t * t - .035 * max(0, (1.1 - c.z) / .4) ** 2
        c.x *= 1 - .05 * sm(c.y, 3.2, 3.8)
        if c.y > 3.0: c.y -= .13 * u ** 2.6 * sm(c.y, 3.0, 3.45)
        if c.z > 2.3: c.z += .05 * (1 - u * u) * sm(c.z, 2.3, 2.55)
    def pod(ins, zb=0.): return [(1.56 + ins, max(.80, zb)), (1.50 + ins, max(.95, zb + .02)), (1.50 + ins, 2.46 - ins * .5), (1.60 + ins, 2.60 - ins), (2.45, 2.65 - ins), (3.10 - ins * .3, 2.61 - ins), (3.34 - ins, 2.50 - ins * .6), (3.67 - ins, 1.56), *(((3.67 - ins, zb),) if zb else ((3.75, 1.44), (3.77, 1.02), (3.70, .80), (3.2, .70)))]
    XC = (-1.0, -.85, -.65, -.45, -.25, 0, .25, .45, .65, .85, 1.0); a = math.degrees(math.atan2(1.56 - 2.50, 3.67 - 3.34)); scr = lambda q: T(0, 3.505, 2.03, rx=a) @ T(0, 0, q)
    g_ = shell(pod(.015, 1.45), hw - .015, shape, .05, 4, .16, .12, XC); bmesh.ops.delete(g_, geom=[f for f in g_.faces if max(v.co.z for v in f.verts) < 1.56 or f.calc_center_median().z > 2.50 or f.calc_center_median().y < 1.60], context='FACES'); gl.add_bm(g_, 'c_window')
    hollow = MB(); hollow.add_bm(shell(pod(.07, 1.38), hw - .07, shape, .03, 2, .3, .25), 'c'); cut = MB()
    for s in (-1, 1): cut.cyl(R + .13, 0, .6, 'c', T(s * .60, 2.55, R + .02, ry=90 * s), 72, 0)
    opening(cut, [(3.40, 1.60), (3.135, 2.38), (2.16, 2.40), (2.16, 1.60)], 1.4, .07); prism(cut, rounded([(-.97, -.415), (.97, -.415), (.90, .415), (-.90, .415)], .09), -.16, .35, 'c', scr(0), 0)
    groove(cut, rounded([(3.36, 1.30), (3.43, 1.50), (3.10, 2.50), (2.07, 2.50), (2.07, 1.30)], .05), hw, .007, .07); prism(cut, rounded([(-.93, .98), (.93, .98), (.93, 1.38), (-.93, 1.38)], .07), -.20, .16, 'c', T(0, 3.76, 0, rx=90), 0)
    for k in range(7): [cut.rbox(.10, .30, .020, 'c', T(s * hw, 1.80, 1.62 + .055 * k), 0) for s in (-1, 1)]
    def skin(f):
        c = f.calc_center_median(); return 'c_gloss' if c.y > 3.0 and abs(f.normal.x) > .6 and 1.62 < c.z < 2.38 else 'c_paint'
    fr = boolean(shell(pod(0), hw, shape, .07, 5, .07, .06, XC), hollow, cut); fr.normal_update(); add_cut(m, fr, skin)
    # driverless interior: dash, displays, two jump seats
    m.rbox(1.85, .34, .20, 'c_seat', T(0, 3.30, 1.52), .06, 3); m.rbox(.60, .03, .22, 'c_gloss', T(0, 3.10, 1.66, rx=-14), .012, 2)
    for x in (-.55, .55): seat(m, x, 2.10, 1.50)
    for s in (-1, 1): m.rbox(.86, .012, .018, 'c_dark', T(s * .42, 3.655, 1.655, ry=-4), .003, 1); m.tube([(s * .80, 3.70, 1.57), (s * .80, 3.65, 1.65)], .012, 'c_dark', sides=8)
    # nose: grille, lamps, bumper
    m.rbox(1.86, .03, .42, 'c_dark', T(0, 3.60, 1.18), .005, 1)
    for k in range(5): m.rbox(1.08, .035, .022, 'c_gloss', T(0, 3.705, 1.055 + .062 * k), .006, 2)
    for x in np.linspace(-.48, .48, 9): m.rbox(.012, .025, .34, 'c_gloss', T(x, 3.700, 1.18), .003, 1)
    text_geo('NOMAD', .13, T(0, 3.728, 1.18, rx=90, rz=180), m, 'c_chrome', .007)
    for s in (-1, 1):
        lamp(m, head, gl, T(s * .74, 3.625, 1.21, rx=-90), .105); m.rbox(.22, .02, .045, 'c_amber', T(s * .74, 3.640, 1.045, rz=-s * 9), .008, 2)
        arc(m, T(0, 2.55, R + .02), R + .11, R + .17, s * .98, s * 1.17, -14, 194, 'c_trim', 48, .018); arc(m, T(0, 2.55, R + .02), R + .122, R + .132, s * .55, s * 1.06, -5, 185, 'c_dark', 36, .002); m.rbox(.36, .014, .34, 'c_dark', T(s * .95, 1.80, .52, rx=-5), .004, 1)
        m.tube([(s * 1.06, 3.22, 2.36), (s * 1.24, 3.36, 2.34), (s * 1.24, 3.36, 1.66), (s * 1.09, 3.30, 1.62)], .014, 'c_trim', sides=10); m.rbox(.20, .085, .38, 'c_gloss', T(s * 1.25, 3.35, 2.07, rz=-s * 10), .035, 4); m.rbox(.165, .008, .22, 'c_chrome', T(s * 1.243, 3.305, 2.13, rz=-s * 10), .003, 1); m.rbox(.20, .085, .17, 'c_gloss', T(s * 1.25, 3.35, 1.76, rz=-s * 10), .03, 4); m.rbox(.165, .008, .12, 'c_chrome', T(s * 1.243, 3.305, 1.76, rz=-s * 10), .003, 1)
        for y in (2.26,): m.rbox(.012, .22, .065, 'c_gloss', T(s * 1.116, y, 1.47), .004, 2); m.rbox(.026, .19, .026, 'c_paint', T(s * 1.134, y, 1.476), .010, 3)
        m.tube([(s * 1.09, 2.02, 1.42), (s * 1.15, 2.02, 1.46), (s * 1.12, 2.02, 2.26), (s * 1.06, 2.02, 2.30)], .013, 'c_trim', sides=10)
        m.rbox(.18, .30, .030, 'c_trim', T(s * 1.04, 3.36, .50), .008, 2)
        text_geo('NOMAD H6', .085, T(s * 1.118, 1.80, 1.46, rx=90, rz=90 * s), m, 'c_chrome', .003); m.rbox(.012, .10, .035, 'c_amber', T(s * 1.118, 1.66, 1.10), .004, 2)
    prism(m, rounded([(-.62, 3.98), (.62, 3.98), (1.10, 3.78), (1.14, 3.50), (1.02, 3.50), (.98, 3.70), (.58, 3.88), (-.58, 3.88), (-.98, 3.70), (-1.02, 3.50), (-1.14, 3.50), (-1.10, 3.78)][::-1], .04, 4), .60, .86, 'c_trim', T(0, 0, 0), .02, 3); m.rbox(1.96, .24, .16, 'c_trim', T(0, 3.72, .90), .03, 2)
    m.rbox(1.0, .16, .03, 'c_trim', T(0, 3.96, .60), .010, 2); m.rbox(.62, .012, .07, 'c_dark', T(0, 3.985, .73), .004, 1); m.rbox(1.3, .46, .016, 'c_metal', T(0, 3.72, .50, rx=24), .006, 1)
    for s in (-1, 1):
        for x in (.72, .90): m.rbox(.13, .03, .085, 'c_gloss', T(s * x, 3.945 - (x - .62) * .42, .73, rz=-s * 22), .02, 3); m.rbox(.10, .012, .058, 'c_chrome', T(s * x, 3.963 - (x - .62) * .42, .73, rz=-s * 22), .012, 2)
        m.rbox(.030, .12, .09, 'c_trim', T(s * .44, 4.02, .66), .010, 2); m.tube([(s * .44, 4.08 + .038 * math.cos(q), .65 + .042 * math.sin(q)) for q in np.linspace(-2.3, 2.3, 13)], .011, 'c_redlens', sides=8)
    m.rbox(1.96, .16, .030, 'c_gloss', T(0, 3.42, 2.56, rx=-16), .010, 2)                                                               # sun visor
    m.tube([(-.93, 1.40, .95), (-.93, 1.40, 2.72)], .058, 'c_metal', sides=20); m.tube([(-.93, 1.40, 2.68), (-.93, 1.40, 2.78), (-.93, 1.33, 2.86)], .046, 'c_dark', sides=16); m.tube([(-.93, 1.40, 1.35), (-.93, 1.40, 2.25)], .078, 'c_dark', sides=20)
    # frame and tandem fenders
    m.rbox(.95, 5.7, .20, 'c_dark', T(0, -1.05, .98), .02, 1); m.rbox(2.2, 5.35, .08, 'c_dark', T(0, -1.22, 1.17), .01, 1)
    for y in (-1.35, -2.65):
        for s in (-1, 1): arc(m, T(0, y, R), R + .07, R + .10, s * .74, s * 1.14, 20, 160, 'c_trim', 22, .006)
    for s in (-1, 1):
        m.rbox(.34, 1.25, .46, 'c_cargo', T(s * .93, .42, .84), .03, 2); m.rbox(.02, 1.1, .36, 'c_metal', T(s * 1.10, .42, .84), .006, 1)
        for q in range(8): m.rbox(.012, .02, .34, 'c_dark', T(s * 1.112, -.07 + .14 * q, .84), .002, 1)
        m.rbox(.03, .60, .44, 'c_dark', T(s * .95, -3.52, .62), .006, 1)
    # container: ribbed panels, corner castings, locking bars, solar roof
    z0, z1, ya, yb = 1.22, 3.06, -3.86, 1.36; cz, cy = (z0 + z1) / 2, (ya + yb) / 2; m.rbox(2.18, yb - ya - .06, z1 - z0 - .06, 'c_panel', T(0, cy, cz), .02, 1)
    for s in (-1, 1):
        for y in np.arange(ya + .20, yb - .1, .205): m.rbox(.05, .105, z1 - z0 - .30, 'c_panel', T(s * 1.095, y, cz), .018, 1)
        for z in (z0 + .06, z1 - .06): m.rbox(.09, yb - ya, .12, 'c_paint', T(s * 1.10, cy, z), .012, 1)
        for y in (ya + .06, yb - .06): m.rbox(.13, .13, z1 - z0, 'c_paint', T(s * 1.085, y, cz), .012, 1); [m.rbox(.17, .17, .14, 'c_metal', T(s * 1.085, y, z), .012, 2) for z in (z0 + .05, z1 - .05)]
        m.rbox(.012, 1.5, .55, 'c_paint', T(s * 1.123, -1.2, 2.25), .004, 1); text_geo('07-B  AUTONOMOUS CARGO', .092, T(s * 1.131, -1.2, 2.33, rx=90, rz=90 * s), m, 'c_text', .002); text_geo('NO CREW ON BOARD', .085, T(s * 1.131, -1.2, 2.14, rx=90, rz=90 * s), m, 'c_text', .002)
        stat.rbox(.008, .60, .012, 'c_stat', T(s * 1.150, yb - .5, z0 + .06), .003, 1); [m.rbox(.006, .16, .045, 'c_redlens' if q % 2 else 'c_text', T(s * 1.148, ya + .35 + .16 * q, z0 + .06), 0) for q in range(26)]
    for x in (-.78, -.28, .28, .78): m.tube([(x, ya - .035, z0 + .1), (x, ya - .035, z1 - .1)], .018, 'c_metal', sides=8); m.rbox(.05, .05, .24, 'c_metal', T(x + .06, ya - .05, cz - .2), .008, 1)
    m.rbox(.012, .03, z1 - z0 - .2, 'c_dark', T(0, ya, cz), 0)
    for x in (-.54, .54):
        for y in np.arange(ya + .55, yb - .3, .98): m.rbox(.98, .92, .035, 'c_cell', T(x, y, z1 + .01), .006, 1); m.rbox(1.0, .94, .02, 'c_metal', T(x, y, z1 + .002), .004, 1)
    m.rbox(2.1, .16, .20, 'c_trim', T(0, ya - .04, .92), .02, 2)
    for s in (-1, 1): tl.rbox(.30, .014, .07, 'c_tail', T(s * .84, ya - .125, .93), .006, 1); tl.rbox(.045, .014, .16, 'c_tail', T(s * 1.085, ya - .075, 2.75), .006, 1)
    lidar(m, T(0, 2.25, 2.70), .12); stat.lathe([(.140, .012), (.144, .017), (.144, .026), (.140, .031)], 'c_stat', T(0, 2.25, 2.70), 40); m.rbox(1.50, .07, .072, 'c_gloss', T(0, 2.98, 2.745), .015, 3); gl.rbox(1.46, .003, .058, 'c_lens', T(0, 3.022, 2.745), 0); [m.rbox(.05, .08, .09, 'c_trim', T(s * .60, 2.98, 2.675), .01, 2) for s in (-1, 1)]
    for k in range(18): x = -.68 + .08 * k; m.rbox(.070, .004, .054, 'c_chrome', T(x, 3.013, 2.745), .002, 1); head.rbox(.022, .004, .022, 'c_head', T(x, 3.016, 2.745), .004, 2)
    m.tube([(.9, 1.7, 2.5), (.92, 1.6, 3.6)], [.010, .004], 'c_dark', sides=6)
    running_gear(m, sp)
    return m, head, tl, stat, gl


# --- instances ----------------------------------------------------------------------
def occlusion(me, others, ground=False, rays=20, reach=.9):
    """Baked ambient occlusion per vertex -> 'occ' (0 open .. 1 closed)"""
    from mathutils.bvhtree import BVHTree
    vs, fs = [v.co.copy() for v in me.vertices], [tuple(p.vertices) for p in me.polygons]; sv, n = list(vs), len(vs)
    for o, M in others: b = len(sv); sv += [M @ v.co for v in o.vertices]; fs += [tuple(b + i for i in p.vertices) for p in o.polygons]
    if ground: b = len(sv); sv += [Vector((x, y, 0)) for x, y in ((-9, -9), (9, -9), (9, 9), (-9, 9))]; fs.append((b, b + 1, b + 2, b + 3))
    tree = BVHTree.FromPolygons(sv, fs); dirs = []
    for i in range(rays): u, a = (i + .5) / rays, i * 2.39996; q = math.sqrt(u); dirs.append(Vector((q * math.cos(a), q * math.sin(a), math.sqrt(1 - u))))
    out = np.zeros(n); cache = {}; cast = tree.ray_cast
    for i, v in enumerate(me.vertices):
        no = v.normal; key = (round(vs[i].x, 3), round(vs[i].y, 3), round(vs[i].z, 3), round(no.x, 1), round(no.y, 1), round(no.z, 1)); h = cache.get(key)
        if h is None:
            q = no.to_track_quat('Z', 'Y').to_matrix(); p = vs[i] + no * .004; h = 0.
            for d in dirs:
                t = cast(p, q @ d, reach)[3]
                if t is not None: h += 1 - (t / reach) ** .7
            h = cache[key] = h / rays
        out[i] = h
    a = me.attributes.new('occ', 'FLOAT', 'POINT'); a.data.foreach_set('value', np.clip(out * 1.15 - .04, 0, 1)); print('[CAR] occlusion', me.name, n, len(cache))


def make_cars(mats, only=None):
    out = {}
    for k, sp in SPEC.items():
        if only and k not in only: continue
        parts = build_hauler() if k == 'hauler' else build_4x4(k); d = {}
        for n, p in zip(('Body', 'Head', 'Tail', 'Stat', 'Glass'), parts):
            me = p.mesh(f'Car_{k}_{n}', mats, angle=34)
            if n == 'Body': me = weighted(me)
            d[n] = me
        w = build_wheel(sp['R'], sp['tw'], 6 if k != 'hauler' else 8).mesh(f'Car_{k}_Wheel', mats, angle=35); d['Wheel'] = weighted(w); out[k] = d
        occlusion(d['Wheel'], []); occlusion(d['Body'], [(d['Wheel'], T(s * sp['track'], y, sp['R'], rz=180 if s < 0 else 0)) for y in sp['axles'] for s in (-1, 1)], True)
    return out


def spawn_car(n, kind, data, col, color):
    """Root (path) > Susp (pitch, roll, heave) > body, lights; wheels hang on the root."""
    sp, d = SPEC[kind], data[kind]; root = add_obj(f'Car_{n:02d}', None, col); root.empty_display_size = 1.5; root.empty_display_type = 'ARROWS'
    sus = add_obj(f'Car_{n:02d}_Susp', None, col, root); o = dict(root=root, susp=sus, spec=sp, kind=kind, wheels=[])
    for k, c in (('Body', color), ('Head', (1, 1, 1, 1)), ('Tail', (.18, 0, 0, 1)), ('Stat', (.05, .6, 1, 1)), ('Glass', (1, 1, 1, 1))):
        q = add_obj(f'Car_{n:02d}_{k}', d[k], col, sus); q.color = c; o[k] = q
        if k != 'Body': q.visible_shadow = False
    for i, y in enumerate(sp['axles']):
        for s in (-1, 1):
            st = add_obj(f'Car_{n:02d}_Steer{i}{"LR"[s > 0]}', None, col, root); st.location = (s * sp['track'], y, sp['R']); st.empty_display_size = .2
            w = add_obj(f'Car_{n:02d}_Wheel{i}{"LR"[s > 0]}', d['Wheel'], col, st); w.rotation_mode = 'ZXY'                # mirror turn (Z) first, then roll about the axle (X): same sign on both sides
            if s < 0: w.rotation_euler.z = math.pi
            o['wheels'].append((w, st, i, s))
    return o
