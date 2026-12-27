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

    def dusty(t, c, rough, lo=.25, hi=1.25, amount=.62):
        """road dust: heavy near the sills, thin film on top"""
        p = t.n('ShaderNodeTexCoord').outputs['Object']; z = t.xyz(p)[2]; n = t.noise(p, 3.2, 5, .65); f = t.noise(p, 46, 3, .7)
        k = t.math('ADD', t.math('SUBTRACT', 1., t.smooth(z, lo, hi)), t.math('MULTIPLY', t.math('SUBTRACT', n, .5), 1.1))
        k = t.math('MULTIPLY', t.math('ADD', t.math('MULTIPLY', k, .8), t.math('MULTIPLY', f, .22)), amount, clamp=True)
        return t.mix(k, c, (.30, .215, .135, 1)), t.math('ADD', rough, t.math('MULTIPLY', k, .5)), k

    def paint(t):
        c = t.n('ShaderNodeObjectInfo').outputs['Color']; p = t.n('ShaderNodeTexCoord').outputs['Object']
        fl = t.n('ShaderNodeTexVoronoi', {'Vector': p, 'Scale': 900.}); near = t.math('SUBTRACT', 1., t.smooth(t.n('ShaderNodeCameraData').outputs['View Distance'], 2., 7.))
        c = t.mix(t.math('MULTIPLY', near, .18), c, fl.outputs['Color'], 'OVERLAY')
        w = t.math('MULTIPLY', t.attr('wear'), t.math('MULTIPLY', t.smooth(t.noise(p, 22, 4, .7), .50, .62), .55)); c = t.mix(w, c, (.10, .10, .105, 1))
        c, r, k = dusty(t, c, .30, amount=.48)
        return scan(t, t.n('ShaderNodeBsdfPrincipled', {'Base Color': c, 'Roughness': r, 'Metallic': .25, 'Coat Weight': t.math('SUBTRACT', .9, k), 'Coat Roughness': .05,
                                                      'Normal': t.n('ShaderNodeBump', {'Strength': .04, 'Distance': .002, 'Height': t.noise(p, 60, 3)})}))

    def simple(col, rough, metal=0., dust=.6, bump=.12, sc=90., spec=.5, hi=1.0):
        def b(t):
            p = t.n('ShaderNodeTexCoord').outputs['Object']; c, r, k = dusty(t, col, rough, .1, hi, dust)
            return scan(t, t.n('ShaderNodeBsdfPrincipled', {'Base Color': c, 'Roughness': r, 'Metallic': t.math('MULTIPLY', t.math('SUBTRACT', 1., k), metal), 'Specular IOR Level': spec,
                                                          'Normal': t.n('ShaderNodeBump', {'Strength': bump, 'Distance': .003, 'Height': t.noise(p, sc, 3, .6)})}))
        return b

    def glass(t):
        p = t.n('ShaderNodeTexCoord').outputs['Object']; c, r, k = dusty(t, (.006, .009, .012, 1), .035, .9, 1.5, .28)
        return scan(t, t.n('ShaderNodeBsdfPrincipled', {'Base Color': c, 'Roughness': r, 'Specular IOR Level': 1., 'Coat Weight': 1., 'Coat Roughness': .02}))

    def led(col, st):       # object colour R is the brightness
        def b(t): return t.n('ShaderNodeEmission', {0: col, 1: t.math('MULTIPLY', t.n('ShaderNodeSeparateColor', {0: t.n('ShaderNodeObjectInfo').outputs['Color']}).outputs[0], st)})
        return b

    def char(t):
        p = t.n('ShaderNodeTexCoord').outputs['Object']; n, f = t.noise(p, 4, 5, .7), t.noise(p, 38, 4, .7)
        c = t.mix(t.smooth(n, .42, .62), (.010, .009, .008, 1), (.085, .038, .018, 1)); c = t.mix(t.math('MULTIPLY', t.smooth(f, .55, .7), .5), c, (.16, .15, .14, 1))
        hot = t.math('MULTIPLY', t.smooth(t.noise(p, 7, 5, .75), .60, .74), t.n('ShaderNodeSeparateColor', {0: t.n('ShaderNodeObjectInfo').outputs['Color']}).outputs[0])
        return t.n('ShaderNodeBsdfPrincipled', {'Base Color': c, 'Roughness': .85, 'Metallic': .3, 'Emission Color': (1., .17, .02, 1), 'Emission Strength': t.math('MULTIPLY', hot, 7.), 'Normal': t.n('ShaderNodeBump', {'Strength': .5, 'Distance': .01, 'Height': f})})
    M = lambda n, b, **k: material('CAR_' + n, b, **k)
    return dict(c_paint=M('Paint', paint), c_trim=M('Trim', simple((.014, .015, .017, 1), .55)), c_dark=M('Dark', simple((.006, .006, .007, 1), .7, dust=.35)), c_glass=M('Glass', glass),
                c_tire=M('Tire', simple((.014, .013, .012, 1), .82, dust=.55, bump=.3, spec=.25, hi=1.6)), c_rim=M('Rim', simple((.20, .205, .215, 1), .32, .95, .45)), c_metal=M('Metal', simple((.42, .43, .45, 1), .34, 1., .5)),
                c_orange=M('Orange', simple(hexc('#FF641F'), .38, dust=.35)), c_cargo=M('Cargo', simple((.115, .125, .095, 1), .62, dust=.4, bump=.2)), c_panel=M('Panel', simple((.55, .555, .55, 1), .42, .1, .55, hi=1.9)),
                c_text=M('Text', simple((.80, .81, .82, 1), .5, dust=.3)), c_cell=M('SolarCell', simple((.010, .018, .045, 1), .12, .3, .2)),
                c_head=M('Headlight', led((1, .90, .74, 1), 34), haze=False), c_tail=M('Taillight', led((1, .015, .008, 1), 30), haze=False), c_stat=M('Status', lambda t: t.n('ShaderNodeEmission', {0: t.n('ShaderNodeObjectInfo').outputs['Color'], 1: 14.}), haze=False),
                c_char=M('Char', char))


# --- geometry helpers ----------------------------------------------------------
def boolean(bm, cutter):
    """Difference with a cutter made of many overlapping closed pieces."""
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); a, b = bpy.data.meshes.new('tmpA'), bpy.data.meshes.new('tmpB'); bm.to_mesh(a); bm.free()
    c = bmesh.new(); vs = [c.verts.new(v) for v in cutter.v]; [c.faces.new([vs[i] for i in f]) for f in cutter.f]; bmesh.ops.recalc_face_normals(c, faces=c.faces); c.to_mesh(b); c.free()
    for me in (a, b): me.materials.append(None); me.materials.append(None)
    b.polygons.foreach_set('material_index', [1] * len(b.polygons))      # cut faces keep index 1 and become dark seals
    col = bpy.context.scene.collection; oa, ob = bpy.data.objects.new('tmpA', a), bpy.data.objects.new('tmpB', b); col.objects.link(oa); col.objects.link(ob)
    md = oa.modifiers.new('cut', 'BOOLEAN'); md.object = ob; md.operation = 'DIFFERENCE'; md.solver = 'EXACT'; md.use_self = True; md.material_mode = 'INDEX'
    ev = oa.evaluated_get(bpy.context.evaluated_depsgraph_get()); out = bmesh.new(); out.from_mesh(ev.to_mesh()); ev.to_mesh_clear()
    for o in (oa, ob): bpy.data.objects.remove(o)
    bpy.data.meshes.remove(a); bpy.data.meshes.remove(b); print('[CAR] boolean', len(out.verts), 'z', round(min(v.co.z for v in out.verts), 2), round(max(v.co.z for v in out.verts), 2))
    return out


def shell(poly, hw, fn=None, bev=.05, seg=3, ystep=.30, zstep=.17):
    """Side profile (y, z) extruded across the width, bevelled, sliced and shaped by fn(co)."""
    bm = bmesh.new(); a = [bm.verts.new((-hw, y, z)) for y, z in poly]; b = [bm.verts.new((hw, y, z)) for y, z in poly]; n = len(poly)
    bm.faces.new(a); bm.faces.new(b[::-1])
    for i in range(n): bm.faces.new((a[i], b[i], b[(i + 1) % n], a[(i + 1) % n]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bev: bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bev, segments=seg, profile=.5, affect='EDGES', clamp_overlap=True)
    ys, zs = [p[0] for p in poly], [p[1] for p in poly]
    for co, no in [((x * hw, 0, 0), (1, 0, 0)) for x in (-.75, -.4, 0, .4, .75)] + [((0, y, 0), (0, 1, 0)) for y in np.arange(min(ys) + ystep / 2, max(ys), ystep)] + [((0, 0, z), (0, 0, 1)) for z in np.arange(min(zs) + zstep / 2, max(zs), zstep)]:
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


def groove(cut, pts, x, w=.007, depth=.022):
    """Panel gap on the side: a thin closed trench along pts (y, z), on both sides of the car."""
    n = len(pts)
    for i in range(n):
        (y0, z0), (y1, z1) = pts[i], pts[(i + 1) % n]; L = math.hypot(y1 - y0, z1 - z0); a = math.degrees(math.atan2(z1 - z0, y1 - y0))
        for s in (-1, 1): cut.rbox(depth * 2 + .06, L + w, w, 'c', T(s * (x + .03), (y0 + y1) / 2, (z0 + z1) / 2, rx=a), 0)


def build_wheel(R, W, spokes=8):
    """Axis along X, outer face towards +X."""
    m = MB(); X = T(ry=90); rr = R * .60; h = W / 2
    m.lathe([(rr, -h * .86), (rr + .02, -h * .97), (R * .80, -h), (R * .93, -h * .93), (R - .018, -h * .78), (R - .012, -h * .3), (R - .012, h * .3), (R - .018, h * .78), (R * .93, h * .93), (R * .80, h), (rr + .02, h * .97), (rr, h * .86)], 'c_tire', X, 72)
    for q in (.70, .74): m.lathe([(R * q - .004, h * .985), (R * q, h * 1.012), (R * q + .004, h * .985)], 'c_tire', X, 60)
    N = 34                                                                    # tread: alternating centre blocks, shoulder lugs, side biters
    for i in range(N):
        a = 360 / N * i
        for s in (-1, 1):
            b = a + (180 / N if s > 0 else 0)
            m.rbox(W * .20, R * .125, .030, 'c_tire', T(rx=b) @ T(s * W * .13, 0, R - .004, rz=s * 24), .004, 1)
            m.rbox(W * .19, R * .110, .032, 'c_tire', T(rx=b + 90 / N) @ T(s * W * .385, 0, R - .012, ry=s * 13, rz=-s * 10), .005, 1)
            if i % 2: m.rbox(.016, R * .09, R * .10, 'c_tire', T(rx=b) @ T(s * h * .985, 0, R * .895, ry=s * 10), .004, 1)
    m.lathe([(rr * .93, -h * .86), (rr + .004, -h * .88), (rr + .004, -h * .70), (rr * .90, -h * .6), (rr * .88, h * .45), (rr * .96, h * .72), (rr + .004, h * .80), (rr + .006, h * .93), (rr * .97, h * .95), (rr * .93, h * .80), (rr * .85, h * .45), (rr * .83, -h * .6), (rr * .93, -h * .86)], 'c_rim', X, 56)
    for i in range(spokes):
        for d in (-7, 7):
            p0, p1 = T(rx=360 / spokes * i + d * .6) @ Vector((h * .50, 0, rr * .24)), T(rx=360 / spokes * i + d) @ Vector((h * .62, 0, rr * .90)); m.tube([p0, (p0 + p1) / 2 + Vector((.012, 0, 0)), p1], [.021, .016, .019], 'c_rim', sides=8)
    for i in range(24): m.bolt(.006, 'c_metal', T(rx=15 * i) @ T(h * .945, 0, rr * .985, ry=90))
    m.lathe([(0, h * .30), (rr * .33, h * .30), (rr * .33, h * .52), (rr * .24, h * .60), (rr * .15, h * .62), (rr * .13, h * .70), (0, h * .71)], 'c_trim', X, 28); m.lathe([(rr * .15, h * .625), (rr * .165, h * .64), (rr * .18, h * .60)], 'c_orange', X, 28)
    for i in range(6): m.bolt(.009, 'c_metal', T(rx=60 * i) @ T(h * .56, 0, rr * .26, ry=90))
    m.lathe([(rr * .30, -h * .02), (rr * .80, -h * .02), (rr * .80, h * .05), (rr * .30, h * .05)], 'c_metal', X, 40)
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
        fs = [[v.index for v in f.verts] for f in bm.faces if (f.material_index == 1) == (k == 1)]
        if k == 0: b = len(m.v); m.add(vs, fs, mt)
        else: i = m.mi(mt); m.f += [[b + q for q in f] for f in fs]; m.m += [i] * len(fs)
    bm.free()


# --- wagon / pickup --------------------------------------------------------------
def build_4x4(kind):
    sp = SPEC[kind]; pk = kind == 'pickup'; fa, ra = sp['axles']; R = sp['R']; tail = -2.36 if not pk else -2.62
    m, head, tl, stat = MB(), MB(), MB(), MB()

    def shape(c):
        f = max(0, (c.y - 1.55) / .9); c.x *= 1 - .055 * f * f                      # nose taper in plan
        c.x *= 1 - .035 * abs((c.z - .92) / .4) ** 2.2                                # barrel sides
        if c.z > 1.05: c.z += .030 * (1 - (c.x / .95) ** 2) * (1 if c.y > .9 else 0)     # crowned bonnet
    low = [(tail, .60), (tail - .03, .72), (tail - .03, 1.10), (tail, 1.20), (.98, 1.22), (1.15, 1.20), (2.20, 1.10), (2.34, 1.02), (2.36, .70), (2.22, .58), (1.3, .50), (-1.3, .50)]
    cut = MB()
    for y in (fa, ra):
        for s in (-1, 1): cut.cyl(R + .115, 0, .52, 'c', T(s * .56, y, R + .02, ry=90 * s), 48, 0)
    sx = .955
    groove(cut, [(.86, .60), (.86, 1.215), (-.16, 1.215), (-.16, .60)], sx); groove(cut, [(-.17, 1.215), (-.88 if not pk else -.80, 1.215), (-.88 if not pk else -.80, .82), (-.72, .60), (-.17, .60)], sx)
    for s in (-1, 1): cut.rbox(.007, 1.22, .05, 'c', T(s * .80, 1.68, 1.17, rx=-5.4), 0)                                                      # bonnet shut lines
    cut.rbox(1.62, .007, .06, 'c', T(0, 1.07, 1.235), 0); cut.rbox(1.60, .05, .007, 'c', T(0, 2.36, .995), 0)
    for s in (-1, 1): cut.rbox(.30, .035, .05, 'c', T(s * .46, 1.42, 1.215, rx=-5, rz=s * 8), 0); cut.rbox(.30, .035, .05, 'c', T(s * .46, 1.50, 1.21, rx=-5, rz=s * 8), 0)
    cut.rbox(1.50, .12, .20, 'c', T(0, 2.36, .865), 0)                                                                                            # grille recess
    if pk: cut.rbox(1.56, 1.52, .62, 'c', T(0, -1.75, 1.20), 0)
    else: cut.rbox(1.30, .06, .007, 'c', T(0, tail - .03, .74), 0); [cut.rbox(.007, .06, .50, 'c', T(s * .65, tail - .03, .99), 0) for s in (-1, 1)]
    add_cut(m, boolean(shell(low, .955, shape), cut), 'c_paint')

    # cabin: dark glass core inside a frame with window openings
    gr = -2.27 if not pk else -.92
    def cab(ins): return [(gr + ins, 1.16), (gr + .02 + ins, 1.30), (gr + .13 + ins, 1.80 - ins * .6), (gr + .30 + ins, 1.885 - ins), (.15, 1.905 - ins), (.40 - ins * .4, 1.875 - ins), (1.09 - ins * 1.1, 1.19), (1.09 - ins * 1.1, 1.16)]
    def tumble(k): return lambda c: setattr(c, 'x', c.x * (1 - k * max(0, c.z - 1.18) / .70))
    m.add_bm(shell(cab(.028), .845, tumble(.135), .03, 2, 9, 9), 'c_glass')
    cut = MB()
    def through(poly, hw=1.2):
        cut.add([(-hw, y, z) for y, z in poly] + [(hw, y, z) for y, z in poly], [list(range(len(poly))), list(range(len(poly), 2 * len(poly)))[::-1]] + [[i, i + len(poly), (i + 1) % len(poly) + len(poly), (i + 1) % len(poly)] for i in range(len(poly))], 'c')
    through([(.86, 1.255), (.38, 1.76), (.33, 1.79), (-.10, 1.80), (-.12, 1.255)])
    through([(-.22, 1.255), (-.22, 1.80), (-.78, 1.795), (-.80, 1.255)] if pk else [(-.22, 1.255), (-.22, 1.80), (-1.04, 1.79), (-1.18, 1.255)])
    if not pk: through([(-1.32, 1.36), (-1.20, 1.785), (-1.93, 1.765), (-2.06, 1.36)])
    a = math.degrees(math.atan2(1.19 - 1.875, 1.09 - .40)); cut.rbox(1.32, .84, .30, 'c', T(0, .765, 1.545, rx=a) @ T(0, .0, .06), .05, 3)               # windscreen
    cut.rbox(1.22, .40, .34, 'c', T(0, gr + .02, 1.55), .04, 2)
    if not pk: cut.rbox(.84, .95, .08, 'c', T(0, -.75, 1.915), .05, 3)                                                                              # roof glass
    add_cut(m, boolean(shell(cab(0), .875, tumble(.135), .035, 3, 9, 9), cut), 'c_paint')
    m.rbox(1.70, .03, .03, 'c_trim', T(0, 1.075, 1.225), .008, 1)
    for s in (-1, 1): m.tube([(s * .30, 1.05, 1.24), (s * .12, .80, 1.50)], .008, 'c_trim', sides=6)

    # arches, cladding, sliders
    for y in (fa, ra):
        for s in (-1, 1):
            arc(m, T(0, y, R + .02), R + .085, R + .175, s * .86, s * 1.035, -14, 194, 'c_trim', 34)
            arc(m, T(0, y, R + .02), R + .10, R + .118, s * .50, s * .93, -8, 188, 'c_dark', 26, .002)
            for q in range(7): m.bolt(.008, 'c_metal', T(0, y, R + .02) @ T(rx=-3 + 31 * q) @ T(s * 1.034, R + .148, 0, ry=90 * s))
    for s in (-1, 1):
        L = fa - ra - 2 * R - .34; yc = (fa + ra) / 2
        m.rbox(.07, L, .13, 'c_trim', T(s * .935, yc, .565), .015, 2); m.tube([(s * .95, yc + L / 2, .50), (s * 1.03, yc + L / 2 - .12, .435), (s * 1.03, yc - L / 2 + .12, .435), (s * .95, yc - L / 2, .50)], .032, 'c_dark', sides=12)
        for q in np.linspace(-L * .32, L * .32, 6): m.rbox(.10, .03, .010, 'c_metal', T(s * 1.03, yc + q, .468), .002, 1)
        for y, z in ((.02, 1.10), (-.70 if pk else -.76, 1.10)): m.rbox(.030, .17, .030, 'c_trim', T(s * .962, y, z), .010, 2); m.rbox(.012, .20, .060, 'c_dark', T(s * .950, y, z - .002), .006, 2)
        for y in (.80, -.23):
            for z in (.75, 1.06): m.rbox(.028, .055, .05, 'c_trim', T(s * .950, y, z), .008, 2)
        m.tube([(s * .87, .84, 1.27), (s * 1.02, .87, 1.33)], .014, 'c_trim', sides=8); m.rbox(.09, .11, .075, 'c_trim', T(s * 1.06, .87, 1.345), .022, 3); m.lathe([(0, .0), (.024, 0), (.024, .010), (0, .016)], 'c_glass', T(s * 1.06, .925, 1.345, rx=-90), 20)
        text_geo('NOMAD', .085, T(s * .966, 1.12 if s > 0 else 1.12, 1.045, rx=90, rz=90 * s), m, 'c_text', .002)
    m.tube([(.90, 1.52, 1.00), (.955, 1.42, 1.10), (.93, 1.08, 1.30), (.80, .55, 1.80), (.79, .50, 1.98)], .036, 'c_trim', sides=12); m.rbox(.09, .12, .13, 'c_trim', T(.79, .50, 2.03), .02, 2)

    # front
    m.rbox(1.48, .03, .19, 'c_dark', T(0, 2.315, .865), .005, 1)
    for k in range(5): m.rbox(.92, .018, .012, 'c_trim', T(0, 2.338, .80 + .032 * k), .003, 1)
    head.rbox(.96, .014, .014, 'c_head', T(0, 2.352, .945), .003, 1)
    for s in (-1, 1):
        M = T(s * .60, 2.33, .865, rx=-90); m.lathe([(.092, 0), (.092, .035), (.082, .042), (.078, .020)], 'c_metal', M, 32); head.lathe([(.078, .020), (.066, .020)], 'c_head', M, 32); m.lathe([(.064, .012), (.05, .03), (.02, .038), (0, .040)], 'c_glass', M, 28); head.lathe([(.028, .040), (0, .043)], 'c_head', M, 20)
        head.rbox(.012, .014, .15, 'c_head', T(s * .715, 2.345, .865), .003, 1); m.rbox(.05, .10, .05, 'c_orange', T(s * .48, 2.60, .56), .012, 2); m.tube([(s * .48 + .035 * math.cos(q), 2.63 + .035 * math.sin(q), .56) for q in np.linspace(-1.6, 1.6, 9)], .011, 'c_orange', sides=8)
    m.rbox(1.70, .20, .17, 'c_trim', T(0, 2.44, .62), .035, 3); m.rbox(1.30, .06, .06, 'c_dark', T(0, 2.545, .63), .01, 1)
    for s in (-1, 1): m.rbox(.26, .34, .16, 'c_trim', T(s * .90, 2.32, .625, rz=-s * 24), .03, 3)
    m.rbox(1.10, .42, .02, 'c_metal', T(0, 2.36, .475, rx=24), .006, 1); m.tube([(-.42, 2.50, .72), (-.36, 2.56, .92), (.36, 2.56, .92), (.42, 2.50, .72)], .024, 'c_dark', sides=10)
    m.cyl(.045, -.17, .17, 'c_metal', T(0, 2.47, .735, ry=90), 20); m.rbox(.09, .12, .12, 'c_dark', T(.21, 2.47, .735), .015, 2); m.rbox(.09, .12, .12, 'c_dark', T(-.21, 2.47, .735), .015, 2)
    # rear
    zb = .62; m.rbox(1.72, .18, .16, 'c_trim', T(0, tail - .09, zb), .03, 3); m.rbox(.10, .16, .08, 'c_dark', T(0, tail - .20, zb - .05), .01, 1)
    for s in (-1, 1): m.rbox(.115, .035, .30, 'c_dark', T(s * .845, tail - .035, .98), .012, 2); tl.rbox(.075, .016, .24, 'c_tail', T(s * .845, tail - .055, .98), .006, 1)
    tl.rbox(1.24 if not pk else 1.5, .012, .012, 'c_tail', T(0, tail - .038, 1.145 if not pk else 1.165), .003, 1)
    if not pk:
        m.merge(build_wheel(R * .96, sp['tw'] * .9), T(.10, tail - .19, 1.10, rz=-90)); m.rbox(.30, .10, .30, 'c_dark', T(.10, tail - .06, 1.08), .02, 1)
        case(m, T(-.30, -.98, 2.10), .62, .85, .20); case(m, T(.38, -1.10, 2.09), .55, .60, .18, 'c_orange'); m.rbox(.36, .90, .04, 'c_cell', T(.0, -1.75, 2.05), .006, 1)
    else:
        for k in range(9): m.rbox(1.50, .035, .012, 'c_dark', T(0, -1.10 - .155 * k, .895), .003, 1)
        case(m, T(-.36, -1.45, 1.17), .70, .92, .52); case(m, T(.40, -1.34, 1.09), .62, .62, .36, 'c_panel'); case(m, T(.40, -1.34, 1.36), .56, .56, .16, 'c_orange'); case(m, T(.10, -2.20, 1.03), 1.2, .36, .26)
        for s in (-1, 1): m.tube([(s * .76, -.98, 1.20), (s * .72, -1.02, 1.80), (s * .30, -1.02, 1.93), (0, -1.02, 1.93)], .034, 'c_dark', sides=12); m.tube([(s * .72, -1.02, 1.78), (s * .78, -2.15, 1.21)], .026, 'c_dark', sides=10)
    # roof
    zr = 1.905; y1 = gr + .32
    for s in (-1, 1): m.tube([(s * .66, .12, zr), (s * .66, .06, zr + .075), (s * .66, y1 + .06, zr + .075), (s * .66, y1, zr)], .017, 'c_dark', sides=10)
    for y in np.linspace(.0, y1 + .14, 6 if not pk else 3): m.tube([(-.66, y, zr + .075), (.66, y, zr + .075)], .012, 'c_dark', sides=8)
    m.rbox(1.02, .06, .062, 'c_trim', T(0, .19, zr + .05), .014, 2); head.rbox(.94, .010, .030, 'c_head', T(0, .223, zr + .052), .003, 1)
    lidar(m, T(0, -.10, zr + .08)); stat.lathe([(.119, .012), (.122, .018), (.122, .028), (.119, .034)], 'c_stat', T(0, -.10, zr + .08), 40)
    for s in (-1, 1): stat.rbox(.010, .90, .012, 'c_stat', T(s * .957, .35 - .52, .655), .002, 1); m.lathe([(.035, 0), (.035, .05), (.020, .065), (0, .068)], 'c_glass', T(s * .60, .28, zr - .01), 18)
    m.tube([(-.60, y1 + .10, zr), (-.62, y1 - .02, zr + .85)], [.008, .003], 'c_dark', sides=6)
    running_gear(m, sp)
    return m, head, tl, stat


# --- 6x6 hauler -------------------------------------------------------------------
def build_hauler():
    sp = SPEC['hauler']; R = sp['R']; m, head, tl, stat = MB(), MB(), MB(), MB(); hw = 1.12

    def shape(c):
        f = max(0, (c.y - 2.3) / 1.4); c.x *= 1 - .10 * f * f; c.x *= 1 - .03 * abs((c.z - 1.35) / .9) ** 2.5
    pod = [(1.55, .78), (1.50, .95), (1.50, 2.42), (1.62, 2.55), (2.45, 2.56), (2.72, 2.48), (3.62, 1.62), (3.74, 1.42), (3.74, .95), (3.55, .74), (2.6, .66)]
    cut = MB()
    for s in (-1, 1): cut.cyl(R + .14, 0, .6, 'c', T(s * .60, 2.55, R + .02, ry=90 * s), 48, 0)
    groove(cut, [(1.74, 1.24), (1.74, 2.36), (2.52, 2.36), (2.90, 1.98), (2.90, 1.32), (2.66, 1.24)], 1.10); cut.rbox(1.9, .10, .24, 'c', T(0, 3.76, 1.16), 0)
    cut.rbox(1.70, 1.10, .10, 'c', T(0, 3.17, 2.05, rx=-43.7) @ T(0, 0, .03), .06, 3)
    for k in range(6): cut.rbox(.05, .42, .022, 'c', T(1.10, 2.10, 1.50 + .06 * k, rx=0), 0); cut.rbox(.05, .42, .022, 'c', T(-1.10, 2.10, 1.50 + .06 * k), 0)
    add_cut(m, boolean(shell(pod, hw, shape, .07, 4), cut), 'c_paint')
    m.rbox(1.68, 1.08, .06, 'c_glass', T(0, 3.17, 2.05, rx=-43.7) @ T(0, 0, -.045), .03, 3)                         # sensor windscreen
    for x in (-.45, .45): m.lathe([(.09, 0), (.09, .012), (.07, .016), (.05, .006), (0, .004)], 'c_trim', T(0, 3.17, 2.05, rx=-43.7) @ T(x, .1, -.012), 28)
    m.rbox(1.88, .04, .22, 'c_dark', T(0, 3.70, 1.16), .01, 1); head.rbox(1.62, .016, .020, 'c_head', T(0, 3.726, 1.245), .004, 1)
    for s in (-1, 1):
        for k in range(3): head.rbox(.12, .016, .085, 'c_head', T(s * (.86 - .155 * k), 3.724, 1.14), .012, 2)
        arc(m, T(0, 2.55, R + .02), R + .11, R + .20, s * .98, s * 1.20, -12, 192, 'c_trim', 34); arc(m, T(0, 2.55, R + .02), R + .125, R + .142, s * .55, s * 1.06, -5, 185, 'c_dark', 26, .002)
        m.rbox(.07, .12, .55, 'c_trim', T(s * 1.19, 2.95, 2.02), .025, 3); m.tube([(s * 1.02, 2.80, 2.22), (s * 1.19, 2.95, 2.22)], .016, 'c_trim', sides=8)
        for z in (.52, .80): m.rbox(.18, .46, .03, 'c_metal', T(s * 1.06, 1.72, z), .006, 1)
        text_geo('NOMAD H6', .16, T(s * 1.116, 2.32, 1.95, rx=90, rz=90 * s), m, 'c_text', .002)
    m.rbox(2.10, .26, .26, 'c_trim', T(0, 3.78, .74), .05, 3); m.rbox(1.3, .50, .025, 'c_metal', T(0, 3.68, .52, rx=26), .006, 1)
    for s in (-1, 1): m.rbox(.06, .12, .06, 'c_orange', T(s * .6, 3.94, .70), .014, 2)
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
        m.rbox(.012, 1.5, .55, 'c_paint', T(s * 1.123, -1.2, 2.25), .004, 1); text_geo('07-B  AUTONOMOUS CARGO', .115, T(s * 1.131, -1.2, 2.33, rx=90, rz=90 * s), m, 'c_text', .002); text_geo('NO CREW ON BOARD', .085, T(s * 1.131, -1.2, 2.14, rx=90, rz=90 * s), m, 'c_text', .002)
        stat.rbox(.010, 4.9, .016, 'c_stat', T(s * 1.150, cy, z0 + .06), .003, 1)
    for x in (-.78, -.28, .28, .78): m.tube([(x, ya - .035, z0 + .1), (x, ya - .035, z1 - .1)], .018, 'c_metal', sides=8); m.rbox(.05, .05, .24, 'c_metal', T(x + .06, ya - .05, cz - .2), .008, 1)
    m.rbox(.012, .03, z1 - z0 - .2, 'c_dark', T(0, ya, cz), 0)
    for x in (-.54, .54):
        for y in np.arange(ya + .55, yb - .3, .98): m.rbox(.98, .92, .035, 'c_cell', T(x, y, z1 + .01), .006, 1); m.rbox(1.0, .94, .02, 'c_metal', T(x, y, z1 + .002), .004, 1)
    m.rbox(2.1, .16, .20, 'c_trim', T(0, ya - .04, .92), .02, 2)
    for s in (-1, 1): tl.rbox(.30, .014, .07, 'c_tail', T(s * .84, ya - .125, .93), .006, 1); tl.rbox(.05, .014, .60, 'c_tail', T(s * 1.085, ya - .075, 2.4), .006, 1)
    lidar(m, T(0, 2.25, 2.55), .13); stat.lathe([(.152, .012), (.156, .018), (.156, .030), (.152, .036)], 'c_stat', T(0, 2.25, 2.55), 40); head.rbox(1.5, .012, .04, 'c_head', T(0, 2.70, 2.60), .004, 1); m.rbox(1.6, .08, .075, 'c_trim', T(0, 2.655, 2.60), .015, 2)
    m.tube([(.9, 1.7, 2.5), (.92, 1.6, 3.6)], [.010, .004], 'c_dark', sides=6)
    running_gear(m, sp)
    return m, head, tl, stat


# --- instances ----------------------------------------------------------------------
def make_cars(mats):
    out = {}
    for k, sp in SPEC.items():
        parts = build_hauler() if k == 'hauler' else build_4x4(k); d = {}
        for n, p in zip(('Body', 'Head', 'Tail', 'Stat'), parts):
            me = p.mesh(f'Car_{k}_{n}', mats, angle=34)
            if n == 'Body': wear_attribute(me); me = weighted(me)
            d[n] = me
        w = build_wheel(sp['R'], sp['tw'], 8 if k != 'hauler' else 10).mesh(f'Car_{k}_Wheel', mats, angle=35); d['Wheel'] = weighted(w); out[k] = d
    return out


def spawn_car(n, kind, data, col, color):
    """Root (path) > Susp (pitch, roll, heave) > body, lights; wheels hang on the root."""
    sp, d = SPEC[kind], data[kind]; root = add_obj(f'Car_{n:02d}', None, col); root.empty_display_size = 1.5; root.empty_display_type = 'ARROWS'
    sus = add_obj(f'Car_{n:02d}_Susp', None, col, root); o = dict(root=root, susp=sus, spec=sp, kind=kind, wheels=[])
    for k, c in (('Body', color), ('Head', (1, 1, 1, 1)), ('Tail', (.18, 0, 0, 1)), ('Stat', (.05, .6, 1, 1))):
        q = add_obj(f'Car_{n:02d}_{k}', d[k], col, sus); q.color = c; o[k] = q
        if k != 'Body': q.visible_shadow = False
    for i, y in enumerate(sp['axles']):
        for s in (-1, 1):
            st = add_obj(f'Car_{n:02d}_Steer{i}{"LR"[s > 0]}', None, col, root); st.location = (s * sp['track'], y, sp['R']); st.empty_display_size = .2
            w = add_obj(f'Car_{n:02d}_Wheel{i}{"LR"[s > 0]}', d['Wheel'], col, st); w.rotation_mode = 'ZXY'                # mirror turn (Z) first, then roll about the axle (X): same sign on both sides
            if s < 0: w.rotation_euler.z = math.pi
            o['wheels'].append((w, st, i, s))
    return o
