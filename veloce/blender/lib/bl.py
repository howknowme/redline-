"""Blender helpers: objects from kernel meshes, modelling shortcuts, materials, studio, export."""
import bpy, bmesh, math, os
import numpy as np
from mathutils import Vector, Matrix

COLL = {}


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    COLL.clear(); MATS.clear()


def coll(name):
    if name not in COLL:
        c = bpy.data.collections.new(name); bpy.context.scene.collection.children.link(c); COLL[name] = c
    return COLL[name]


def link(ob, c='Car'):
    coll(c).objects.link(ob); return ob


def obj(name, m, mats, smooth=True, custom=True, c='Car'):
    """Object from kernel dict(v, n, f, uv, tag)."""
    me = bpy.data.meshes.new(name)
    me.from_pydata(m['v'].tolist(), [], m['f'])
    for x in mats: me.materials.append(mat(x))
    me.polygons.foreach_set('material_index', np.minimum(m['tag'], len(mats) - 1).astype(np.int32))
    me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool))
    li = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', li)
    if m.get('uv') is not None:
        uv = me.uv_layers.new(name='UVMap'); uv.data.foreach_set('uv', m['uv'][li].astype(np.float32).ravel())
    if custom and m.get('n') is not None:
        n = m['n'] / np.maximum(np.linalg.norm(m['n'], axis=1, keepdims=True), 1e-9)
        me.normals_split_custom_set_from_vertices(n.tolist())
    me.validate(clean_customdata=False)
    return link(bpy.data.objects.new(name, me), c)


def bm_obj(name, bm, mats, smooth=True, c='Car', angle=40):
    me = bpy.data.meshes.new(name); bm.normal_update(); bm.to_mesh(me); bm.free()
    for x in (mats if isinstance(mats, (list, tuple)) else [mats]): me.materials.append(mat(x))
    ob = link(bpy.data.objects.new(name, me), c)
    if smooth: shade(ob, angle)
    return ob


def shade(ob, angle=40):
    me = ob.data
    me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool))
    me.set_sharp_from_angle(angle=math.radians(angle))
    return ob


def mod(ob, kind, **k):
    m = ob.modifiers.new(kind.title(), kind)
    for a, b in k.items(): setattr(m, a, b)
    return m


def bevel(ob, w=0.003, seg=2, angle=35, harden=True):
    m = mod(ob, 'BEVEL', width=w, segments=seg, limit_method='ANGLE', angle_limit=math.radians(angle), harden_normals=harden)
    m.use_clamp_overlap = True
    return ob


def subsurf(ob, lv=2):
    mod(ob, 'SUBSURF', levels=lv, render_levels=lv); shade(ob, 180); return ob


def mirror_y(ob):
    mod(ob, 'MIRROR', use_axis=(False, True, False)); return ob


def apply(ob):
    """Bake modifiers + object transform into the mesh."""
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
    old = ob.data; ob.modifiers.clear(); ob.data = me
    if old.users == 0: bpy.data.meshes.remove(old)
    me.transform(ob.matrix_basis)
    if ob.matrix_basis.determinant() < 0: me.flip_normals()
    ob.matrix_basis = Matrix()
    return ob


def join(name, obs, origin=None, c='Car'):
    """Apply and merge into one object with a meaningful pivot."""
    obs = [o for o in obs if o is not None]
    dg = bpy.context.evaluated_depsgraph_get()                     # one evaluation for the whole batch
    new = [bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg) for o in obs]
    for o, me in zip(obs, new):
        old = o.data; o.modifiers.clear(); o.data = me; me.transform(o.matrix_basis)
        if o.matrix_basis.determinant() < 0: me.flip_normals()
        o.matrix_basis = Matrix()
        if old.users == 0: bpy.data.meshes.remove(old)
    with bpy.context.temp_override(active_object=obs[0], object=obs[0], selected_objects=obs, selected_editable_objects=obs):
        if len(obs) > 1: bpy.ops.object.join()
    o = obs[0]; o.name = name; o.data.name = name
    if origin is not None: pivot(o, origin)
    return o


def pivot(o, p):
    p = Vector(p); o.data.transform(Matrix.Translation(-p)); o.location = p; return o


def dup(ob, name=None, mat4=None, c='Car'):
    o = ob.copy(); o.data = ob.data.copy(); o.name = name or ob.name
    link(o, c)
    if mat4 is not None: o.matrix_basis = mat4 @ o.matrix_basis
    return o


# ------------------------------------------------------------------ modelling
def box(name, size, loc, mats, bev=0.004, rot=(0, 0, 0), seg=2, c='Car'):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    o = bm_obj(name, bm, mats, c=c); o.location = loc; o.rotation_euler = rot
    if bev: bevel(o, bev, seg)
    return o


def cyl(name, r, h, loc, mats, axis='y', seg=48, r2=None, bev=0.0, c='Car', hollow=None):
    prof = [(0, -h / 2), (r, -h / 2), (r if r2 is None else r2, h / 2), (0, h / 2)]
    if hollow: prof = [(hollow, -h / 2), (r, -h / 2), (r if r2 is None else r2, h / 2), (hollow, h / 2)]
    o = lathe(name, prof, mats, seg, closed=bool(hollow), c=c)
    o.matrix_basis = Matrix.Translation(loc) @ axis_mat(axis)
    if bev: bevel(o, bev, 2)
    return o


def axis_mat(axis):
    """Lathe runs around local Z -> requested axis (name or vector)."""
    if isinstance(axis, str):
        axis = dict(x=(1, 0, 0), y=(0, 1, 0), z=(0, 0, 1))[axis]
    return Vector(axis).normalized().to_track_quat('Z', 'Y').to_matrix().to_4x4()


def lathe(name, prof, mats, seg=64, closed=False, c='Car', mi=None, angle=35):
    """Revolve (r, z) profile around Z."""
    bm = bmesh.new(); rings = []
    for r, z in prof:
        if r < 1e-6: rings.append([bm.verts.new((0, 0, z))])
        else: rings.append([bm.verts.new((r * math.cos(t), r * math.sin(t), z)) for t in (2 * math.pi * i / seg for i in range(seg))])
    pairs = list(zip(rings[:-1], rings[1:])) + ([(rings[-1], rings[0])] if closed else [])
    for k, (a, b) in enumerate(pairs):
        for i in range(seg):
            j = (i + 1) % seg
            if len(a) == 1 and len(b) == 1: continue
            vs = [a[0], b[j], b[i]] if len(a) == 1 else [a[i], a[j], b[0]] if len(b) == 1 else [a[i], a[j], b[j], b[i]]
            f = bm.faces.new(vs)
            if mi: f.material_index = mi[k]
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm_obj(name, bm, mats, c=c, angle=angle)


def spline(pts, n=8, closed=False):
    """Catmull-Rom in 3D."""
    P = [Vector(p) for p in pts]; N = len(P); out = []
    rng = range(N if closed else N - 1)
    for i in rng:
        p0 = P[i - 1] if (closed or i) else P[0] * 2 - P[1]
        p1, p2 = P[i], P[(i + 1) % N]
        p3 = P[(i + 2) % N] if (closed or i + 2 < N) else P[-1] * 2 - P[-2]
        for k in range(n):
            t = k / n
            out.append(0.5 * ((2 * p1) + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (3 * p1 - p0 - 3 * p2 + p3) * t**3))
    if not closed: out.append(P[-1])
    return out


def sweep(name, path, section, mats, closed=False, caps=True, c='Car', up=(0, 0, 1), scale=None, twist=None, angle=40):
    """Sweep a closed 2D section (x: side, y: up) along a 3D path with a stable frame."""
    P = [Vector(p) for p in path]; N = len(P); up = Vector(up); bm = bmesh.new(); rings = []
    prev = None
    for i, p in enumerate(P):
        t = (P[(i + 1) % N] - P[i - 1]) if closed else (P[min(i + 1, N - 1)] - P[max(i - 1, 0)])
        t.normalize()
        u = up if abs(t.dot(up)) < 0.98 else (prev or Vector((1, 0, 0)))
        s = t.cross(u).normalized(); w = s.cross(t).normalized(); prev = w
        k = scale(i / (N - 1)) if scale else 1
        kx, ky = k if isinstance(k, tuple) else (k, k)
        a = twist(i / (N - 1)) if twist else 0
        ca, sa = math.cos(a), math.sin(a)
        rings.append([bm.verts.new(p + s * (x * kx * ca - y * ky * sa) + w * (x * kx * sa + y * ky * ca)) for x, y in section])
    M = len(section)
    for i in range(N if closed else N - 1):
        a, b = rings[i], rings[(i + 1) % N]
        for j in range(M): bm.faces.new([a[j], b[j], b[(j + 1) % M], a[(j + 1) % M]])
    if caps and not closed: bm.faces.new(rings[0]); bm.faces.new(rings[-1][::-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm_obj(name, bm, mats, c=c, angle=angle)


def circ(r, n=12, ry=None): return [(r * math.cos(2 * math.pi * i / n), (ry or r) * math.sin(2 * math.pi * i / n)) for i in range(n)]


def tube(name, path, r, mats, n=12, sub=8, closed=False, c='Car', scale=None):
    return sweep(name, spline(path, sub, closed), circ(r, n), mats, closed, c=c, scale=scale)


def extrude(name, poly, h, mats, M=None, bev=0.002, c='Car', holes=(), seg=2, crown=0):
    """Solid from a 2D outline (local XY) extruded by h along local Z (centred)."""
    import mathutils.geometry as g
    loops = [[Vector((p[0], p[1], 0)) for p in poly]] + [[Vector((p[0], p[1], 0)) for p in q] for q in holes]
    flat = [v for l in loops for v in l]
    tris = g.tessellate_polygon(loops)
    bm = bmesh.new()
    top = [bm.verts.new((v.x, v.y, h / 2)) for v in flat]; bot = [bm.verts.new((v.x, v.y, -h / 2)) for v in flat]
    for t in tris:
        if len(set(t)) < 3: continue
        try: bm.faces.new([top[i] for i in t]); bm.faces.new([bot[i] for i in reversed(t)])
        except ValueError: pass
    k = 0
    for l in loops:
        n = len(l)
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new([top[k + i], bot[k + i], bot[k + j], top[k + j]])
        k += n
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.dissolve_limit(bm, angle_limit=0.001, verts=bm.verts, edges=bm.edges)
    o = bm_obj(name, bm, mats, c=c)
    if bev: bevel(o, bev, seg)
    if M is not None: o.matrix_basis = M
    return o


def frame(o, x, y):
    """4x4 matrix with origin o and local axes x, y."""
    x = Vector(x).normalized(); z = x.cross(Vector(y)).normalized(); y = z.cross(x)
    m = Matrix((x, y, z)).transposed().to_4x4(); m.translation = Vector(o); return m


def cage(name, verts, faces, mats, lv=2, solid=0, c='Car', mirror=False, crease=None):
    """Subdivision-surface object from a hand-placed quad cage."""
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in verts], [], faces); me.update()
    for x in (mats if isinstance(mats, (list, tuple)) else [mats]): me.materials.append(mat(x))
    o = link(bpy.data.objects.new(name, me), c)
    if mirror: m = mod(o, 'MIRROR', use_axis=(False, True, False)); m.use_clip = True
    if solid: mod(o, 'SOLIDIFY', thickness=solid, offset=-1)
    subsurf(o, lv); return o


def loft(name, sections, mats, lv=2, caps=True, c='Car', closed=True):
    """Subdivided quad loft through equally sized 3D rings."""
    n = len(sections[0]); V = [p for s in sections for p in s]; F = []
    for i in range(len(sections) - 1):
        for j in range(n if closed else n - 1):
            k = (j + 1) % n; F.append([i * n + j, i * n + k, (i + 1) * n + k, (i + 1) * n + j])
    if caps and closed: F.append(list(range(n))[::-1]); F.append([(len(sections) - 1) * n + j for j in range(n)])
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in V], [], F)
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    for x in (mats if isinstance(mats, (list, tuple)) else [mats]): me.materials.append(mat(x))
    o = link(bpy.data.objects.new(name, me), c)
    if lv: subsurf(o, lv)
    else: shade(o)
    return o


def text(name, s, size, depth, mats, M, font=None, c='Car', shear=0.0, bev=0.0, spacing=1.0):
    cu = bpy.data.curves.new(name, 'FONT'); cu.body = s; cu.size = size; cu.extrude = depth; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'
    cu.shear = shear; cu.bevel_depth = bev; cu.resolution_u = 4; cu.space_character = spacing
    if font: cu.font = bpy.data.fonts.load(font, check_existing=True)
    o = bpy.data.objects.new(name, cu); link(o, c)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); bpy.data.objects.remove(o)
    me.materials.clear(); me.materials.append(mat(mats)); ob = link(bpy.data.objects.new(name, me), c); ob.matrix_basis = M
    shade(ob, 30); return ob


# ------------------------------------------------------------------ materials
MATS = {}
SPEC = {
    # name: (base, metallic, roughness, extra)
    'Paint':        ((.50, .003, .004), .0, .32, dict(coat=1, coat_r=.02, flake=.0)),
    'PaintSecond':  ((.50, .003, .004), .0, .32, dict(coat=1, coat_r=.02)),
    'Carbon':       ((.018, .018, .02), .0, .34, dict(coat=1, coat_r=.05, carbon=1)),
    'CarbonMatte':  ((.02, .02, .022), .0, .5, dict(carbon=1)),
    'BlackPlastic': ((.012, .012, .013), .0, .55, {}),
    'Grille':       ((.012, .012, .013), .35, .42, dict(hexcut=1)),
    'TrimColour':   ((.42, .05, .004), .0, .8, dict(sheen=.4, bump=(1500, .3))),
    'HvOrange':     ((.85, .16, .0), .0, .42, {}),
    'CarbonDisc':   ((.10, .10, .105), .1, .5, dict(bump=(900, .5))),
    'RimDark':      ((.035, .036, .038), .9, .30, {}),
    'BlackGloss':   ((.006, .006, .007), .0, .12, dict(coat=1, coat_r=.02)),
    'Underbody':    ((.008, .008, .008), .0, .8, {}),
    'Gap':          ((.002, .002, .002), .0, .9, {}),
    'Glass':        ((.05, .055, .06), .0, .02, dict(glass=.92, alpha=.28)),
    'GlassDark':    ((.01, .01, .012), .0, .03, dict(glass=.6, alpha=.5)),
    'LampGlass':    ((.9, .92, .95), .0, .01, dict(glass=1, alpha=.10)),
    'TailGlass':    ((.10, .004, .006), .0, .04, dict(glass=.7, alpha=.72, coat=1, coat_r=.02)),
    'Chrome':       ((.85, .86, .88), 1., .06, {}),
    'Reflector':    ((.72, .74, .78), 1., .16, {}),
    'LampDark':     ((.06, .062, .068), .7, .30, {}),
    'LedWhite':     ((.9, .95, 1), .0, .2, dict(emit=((.92, .96, 1), 3))),
    'LedRed':       ((.5, .0, .01), .0, .2, dict(emit=((1, .012, .012), 1.6))),
    'LedAmber':     ((.6, .2, .01), .0, .25, dict(emit=((1, .35, .02), .5))),
    'Rim':          ((.46, .47, .49), 1., .28, {}),
    'RimLip':       ((.7, .71, .73), 1., .16, {}),
    'Steel':        ((.42, .42, .43), 1., .34, dict(brushed=1)),
    'Disc':         ((.30, .30, .31), .85, .42, dict(brushed=1)),
    'Aluminium':    ((.62, .63, .65), 1., .36, {}),
    'CastMetal':    ((.32, .33, .34), 1., .55, dict(bump=(260, .25))),
    'Titanium':     ((.42, .38, .34), 1., .32, {}),
    'ExhaustHot':   ((.33, .27, .24), 1., .38, {}),
    'Caliper':      ((.75, .02, .02), .0, .3, dict(coat=1, coat_r=.05)),
    'Rubber':       ((.030, .030, .031), .0, .78, dict(bump=(900, .15))),
    'Leather':      ((.028, .027, .028), .0, .55, dict(bump=(420, .35))),
    'Alcantara':    ((.034, .033, .035), .0, .95, dict(sheen=.6, bump=(1500, .3))),
    'Stitch':       ((.62, .02, .02), .0, .7, {}),
    'Screen':       ((.01, .012, .016), .0, .08, dict(emit=((.25, .45, .8), .35))),
    'Mesh':         ((.02, .02, .022), .6, .45, {}),
    'GrilleBar':    ((.72, .73, .75), 1, .20, {}),
    'Red':          ((.55, .01, .012), .0, .45, {}),
    'Blue':         ((.02, .12, .5), .0, .35, dict(coat=1, coat_r=.05)),
    'Yellow':       ((.8, .52, .02), .0, .5, {}),
    'Gold':         ((.75, .52, .2), 1., .3, {}),
    'White':        ((.75, .75, .75), .0, .4, {}),
    'Spring':       ((.6, .03, .03), .0, .35, dict(coat=1, coat_r=.1)),
    'RubberMark':   ((.028, .028, .029), .0, .62, {}),
    'CastIron':     ((.115, .105, .098), .85, .62, dict(bump=(420, .5))),
    'CastAlu':      ((.40, .41, .42), 1., .50, dict(bump=(520, .35))),
    'CamCover':     ((.20, .205, .215), .75, .44, dict(bump=(700, .5))),
    'BlackSatin':   ((.014, .014, .015), .0, .38, dict(bump=(900, .12))),
    'Zinc':         ((.56, .53, .44), 1., .34, {}),
    'HeatShield':   ((.50, .49, .47), 1., .42, dict(bump=(260, .4))),
    'Hose':         ((.013, .013, .014), .0, .50, {}),
    'Loom':         ((.010, .010, .011), .0, .55, {}),
    'Injector':     ((.35, .12, .05), .0, .40, {}),
    'FilterWhite':  ((.70, .70, .68), .0, .32, dict(coat=.6, coat_r=.1)),
    'TankWhite':    ((.66, .66, .60), .0, .42, {}),
    'BatteryTop':   ((.55, .56, .58), .0, .45, {}),
    'BodyShade':    ((.012, .035, .17), .15, .38, dict(coat=.6, coat_r=.12)),
    'Felt':         ((.030, .030, .032), .0, .95, dict(bump=(1100, .6))),
    'StitchGrey':   ((.10, .10, .105), .0, .7, {}),
    'LeatherSoft':  ((.020, .020, .021), .0, .60, dict(bump=(520, .30))),
    'LeatherWheel': ((.016, .016, .017), .0, .46, dict(bump=(620, .35))),
    'SeatCloth':    ((.034, .034, .037), .0, .90, dict(sheen=.35, bump=(1500, .8))),
    'Carpet':       ((.020, .020, .021), .0, 1., dict(sheen=.3, bump=(1900, 1.))),
    'Headliner':    ((.26, .255, .24), .0, .95, dict(bump=(1300, .5))),
    'Belt':         ((.022, .022, .023), .0, .70, dict(bump=(2200, .4))),
    'GaugeFace':    ((.007, .007, .008), .0, .55, {}),
    'GaugeWhite':   ((.80, .80, .78), .0, .5, dict(emit=((1, .97, .90), .35))),
    'GaugeRed':     ((.80, .03, .01), .0, .5, dict(emit=((1, .08, .02), .8))),
    'LcdAmber':     ((.10, .035, .0), .0, .2, dict(emit=((1, .42, .05), .7))),
    'LcdGreen':     ((.0, .06, .035), .0, .2, dict(emit=((.1, .95, .55), .45))),
    'PlateWhite':   ((.72, .72, .70), .0, .38, {}),
    'PlateInk':     ((.01, .06, .03), .0, .42, {}),
    'Frit':         ((.006, .006, .007), .0, .22, {}),
    'Seal':         ((.012, .012, .013), .0, .62, {}),
    'Mirror':       ((.92, .93, .94), 1., .015, {}),
    'Lens':         ((.9, .93, .96), .0, .01, dict(glass=1, alpha=.06)),
    'LampAtlas':    ((1, 1, 1), .0, .22, dict(coat=1, coat_r=.03, image='lamps.png', emit=((1, 1, 1), .10))),
}
IMAGES = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'source')


def mat(name):
    if name in MATS and MATS[name].name in bpy.data.materials: return MATS[name]
    base, metal, rough, x = SPEC[name]
    m = bpy.data.materials.new(name); MATS[name] = m
    try: m.use_nodes = True
    except Exception: pass
    nt = m.node_tree; N, L = nt.nodes, nt.links
    b = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value = (*base, 1); b.inputs['Metallic'].default_value = metal; b.inputs['Roughness'].default_value = rough
    if 'coat' in x: b.inputs['Coat Weight'].default_value = x['coat']; b.inputs['Coat Roughness'].default_value = x['coat_r']; b.inputs['Coat IOR'].default_value = 1.55
    if 'sheen' in x: b.inputs['Sheen Weight'].default_value = x['sheen']
    if 'emit' in x: b.inputs['Emission Color'].default_value = (*x['emit'][0], 1); b.inputs['Emission Strength'].default_value = x['emit'][1]
    if 'glass' in x:
        # thin-walled automotive glazing: tinted transparent + fresnel reflection (no refraction noise)
        out = next(n for n in N if n.type == 'OUTPUT_MATERIAL')
        tr = N.new('ShaderNodeBsdfTransparent'); tint = tuple((1 - x['alpha']) * (1 - x['alpha'] * (1 - min(1, c / max(max(base), .001)))) for c in base); tr.inputs[0].default_value = (*[max(0, min(1, t)) for t in tint], 1)
        gl = N.new('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value = rough
        fr = N.new('ShaderNodeFresnel'); ge = N.new('ShaderNodeNewGeometry'); io = N.new('ShaderNodeMix'); io.inputs[2].default_value = 1.52; io.inputs[3].default_value = 1 / 1.52
        L.new(ge.outputs['Backfacing'], io.inputs[0]); L.new(io.outputs[0], fr.inputs[0])      # thin pane: same reflection from both sides
        mx = N.new('ShaderNodeMixShader'); L.new(fr.outputs[0], mx.inputs[0]); L.new(tr.outputs[0], mx.inputs[1]); L.new(gl.outputs[0], mx.inputs[2])
        L.new(mx.outputs[0], out.inputs[0]); m['veloce_glass'] = x['alpha']
        b.inputs['Alpha'].default_value = x['alpha']
    if 'image' in x:
        im = N.new('ShaderNodeTexImage'); im.image = bpy.data.images.load(next(os.path.join(d, x['image']) for d, _, f in os.walk(IMAGES) if x['image'] in f), check_existing=True)
        L.new(im.outputs[0], b.inputs['Base Color']); L.new(im.outputs[0], b.inputs['Emission Color'])
    if x.get('flake'): _paint(N, L, b, base, metal, rough, x['flake'])
    if 'bump' in x:
        tc = N.new('ShaderNodeTexCoord'); no = N.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value = x['bump'][0]; no.inputs['Detail'].default_value = 3
        bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = x['bump'][1]; bp.inputs['Distance'].default_value = .0008
        L.new(tc.outputs['Object'], no.inputs['Vector']); L.new(no.outputs[0], bp.inputs['Height']); L.new(bp.outputs[0], b.inputs['Normal'])
    if x.get('hexcut'): _hexcut(N, L, b)
    if x.get('carbon'): _carbon(N, L, b, rough)
    m['veloce'] = name
    return m


def _hexcut(N, L, b, cell=.0115, wall=.17):
    """Honeycomb grille: real see-through holes, projected along the dominant axis."""
    ge = N.new('ShaderNodeNewGeometry'); P = N.new('ShaderNodeSeparateXYZ'); L.new(ge.outputs['Position'], P.inputs[0]); G = N.new('ShaderNodeSeparateXYZ'); L.new(ge.outputs['True Normal'], G.inputs[0])
    def M(op, a, c=None, d=None):
        n = N.new('ShaderNodeMath'); n.operation = op
        for i, v in enumerate((a, c, d)):
            if v is None: continue
            if hasattr(v, 'links'): L.new(v, n.inputs[i])
            else: n.inputs[i].default_value = v
        return n.outputs[0]
    ax, ay, az = (M('ABSOLUTE', G.outputs[i]) for i in range(3)); xy = M('MULTIPLY', M('GREATER_THAN', az, ax), M('GREATER_THAN', az, ay)); yy = M('MULTIPLY', M('GREATER_THAN', ay, ax), M('SUBTRACT', 1, xy)); mix = lambda t, p, q: M('ADD', M('MULTIPLY', t, p), M('MULTIPLY', M('SUBTRACT', 1, t), q)); X, Y, Z = (P.outputs[i] for i in range(3))
    u = M('DIVIDE', mix(yy, X, Y), cell); v = M('DIVIDE', mix(xy, X, Z), cell * 1.7320508)
    def d(o): p = M('ABSOLUTE', M('SUBTRACT', M('FLOORED_MODULO', M('ADD', u, o), 1), .5)); q = M('MULTIPLY', M('ABSOLUTE', M('SUBTRACT', M('FLOORED_MODULO', M('ADD', v, o), 1), .5)), 1.7320508); return M('MAXIMUM', p, M('ADD', M('MULTIPLY', p, .5), M('MULTIPLY', q, .8660254)))
    L.new(M('GREATER_THAN', M('MINIMUM', d(0), d(.5)), .5 - wall / 2), b.inputs['Alpha'])


def _paint(N, L, b, base, metal, rough, flake):
    """Automotive multilayer: pigment that deepens at grazing angles, randomly tilted flakes, clearcoat with orange peel."""
    def node(kind, **k):
        n = N.new(kind); [setattr(n, a, v) for a, v in k.items()]; return n
    tc = node('ShaderNodeTexCoord'); lw = node('ShaderNodeLayerWeight'); lw.inputs[0].default_value = .38
    deep = node('ShaderNodeMix', data_type='RGBA'); deep.inputs[6].default_value = (*[min(1, c * 1.22 + .004) for c in base], 1); deep.inputs[7].default_value = (*[c * .34 for c in base], 1); L.new(lw.outputs['Facing'], deep.inputs[0])
    vo = node('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 1500; L.new(tc.outputs['Object'], vo.inputs['Vector']); sub = node('ShaderNodeVectorMath', operation='SUBTRACT'); sub.inputs[1].default_value = (.5, .5, .5); L.new(vo.outputs['Color'], sub.inputs[0])
    sc = node('ShaderNodeVectorMath', operation='SCALE'); sc.inputs['Scale'].default_value = flake; L.new(sub.outputs[0], sc.inputs[0]); ge = node('ShaderNodeNewGeometry'); add = node('ShaderNodeVectorMath', operation='ADD'); L.new(ge.outputs['Normal'], add.inputs[0]); L.new(sc.outputs[0], add.inputs[1]); nn = node('ShaderNodeVectorMath', operation='NORMALIZE'); L.new(add.outputs[0], nn.inputs[0]); L.new(nn.outputs[0], b.inputs['Normal'])
    wn = node('ShaderNodeSeparateColor'); L.new(vo.outputs['Color'], wn.inputs[0]); sp = node('ShaderNodeMapRange'); sp.inputs[1].default_value = .72; sp.inputs[4].default_value = .55; L.new(wn.outputs[2], sp.inputs[0]); gl = node('ShaderNodeMix', data_type='RGBA'); gl.inputs[7].default_value = (*[min(1, c * 1.9 + .018) for c in base], 1); L.new(sp.outputs[0], gl.inputs[0]); L.new(deep.outputs[2], gl.inputs[6]); L.new(gl.outputs[2], b.inputs['Base Color'])
    b.inputs['Metallic'].default_value = metal; n1 = node('ShaderNodeTexNoise'); n1.inputs['Scale'].default_value = 7; mr = node('ShaderNodeMapRange'); mr.inputs[3].default_value = rough * .9; mr.inputs[4].default_value = rough * 1.12; L.new(tc.outputs['Object'], n1.inputs['Vector']); L.new(n1.outputs[0], mr.inputs[0]); L.new(mr.outputs[0], b.inputs['Roughness'])
    pe = node('ShaderNodeTexNoise'); pe.inputs['Scale'].default_value = 210; pe.inputs['Detail'].default_value = 1; L.new(tc.outputs['Object'], pe.inputs['Vector']); bp = node('ShaderNodeBump'); bp.inputs['Strength'].default_value = .022; bp.inputs['Distance'].default_value = .0005; L.new(pe.outputs[0], bp.inputs['Height']); L.new(bp.outputs[0], b.inputs['Coat Normal'])
    b.inputs['Coat Weight'].default_value = 1; b.inputs['Coat Roughness'].default_value = .028; b.inputs['Coat IOR'].default_value = 1.5


def _carbon(N, L, b, rough):
    """2x2 twill weave: two checker-phased thread directions with anisotropic-looking value split."""
    tc = N.new('ShaderNodeTexCoord'); sep = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Object'], sep.inputs[0])
    def math_(op, a, c=None):
        n = N.new('ShaderNodeMath'); n.operation = op
        for i, k in enumerate((a, c)):
            if k is None: continue
            if isinstance(k, (int, float)): n.inputs[i].default_value = k
            else: L.new(k, n.inputs[i])
        return n.outputs[0]
    s = 260.0
    x = math_('MULTIPLY', sep.outputs[0], s); y = math_('MULTIPLY', math_('ADD', sep.outputs[1], math_('MULTIPLY', sep.outputs[2], .9)), s)
    tw = math_('MODULO', math_('ADD', math_('FLOOR', x), math_('ADD', math_('FLOOR', y), 4000)), 4)
    warp = math_('LESS_THAN', tw, 1.5)
    ax = math_('ABSOLUTE', math_('SUBTRACT', math_('FRACT', x), .5)); ay = math_('ABSOLUTE', math_('SUBTRACT', math_('FRACT', y), .5))
    h = N.new('ShaderNodeMix'); h.data_type = 'FLOAT'; L.new(warp, h.inputs[0]); L.new(ax, h.inputs[2]); L.new(ay, h.inputs[3])
    col = N.new('ShaderNodeMix'); col.data_type = 'RGBA'; L.new(warp, col.inputs[0])
    col.inputs[6].default_value = (.012, .012, .013, 1); col.inputs[7].default_value = (.045, .045, .048, 1)
    L.new(col.outputs[2], b.inputs['Base Color'])
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .35; bp.inputs['Distance'].default_value = .0008; bp.invert = True
    L.new(h.outputs[0], bp.inputs['Height']); L.new(bp.outputs[0], b.inputs['Normal'])


def paint(name, rgb, metallic=0.0, rough=.32, flake=0.0):
    SPEC[name] = (rgb, metallic, rough, dict(coat=1, coat_r=.02, flake=flake))


# ------------------------------------------------------------------ studio
def studio(bg=(.06, .06, .065), floor=(.06, .06, .065), strength=1.0, floor_rough=.28):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'; cy = sc.cycles; cy.device = 'CPU'; cy.use_denoising = True
    cy.max_bounces = 8; cy.transparent_max_bounces = 24; cy.glossy_bounces = 5; cy.diffuse_bounces = 3; cy.caustics_reflective = False; cy.caustics_refractive = False
    cy.sample_clamp_indirect = 6
    sc.view_settings.view_transform = 'AgX'
    try: sc.view_settings.look = 'AgX - Medium High Contrast'
    except Exception: pass
    w = bpy.data.worlds.new('Studio'); sc.world = w
    try: w.use_nodes = True
    except Exception: pass
    bgn = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND'); bgn.inputs[0].default_value = (*bg, 1); bgn.inputs[1].default_value = .5 * strength
    def area(n, loc, target, sx, sy, e, col=(1, 1, 1)):
        l = bpy.data.lights.new(n, 'AREA'); l.shape = 'RECTANGLE'; l.size = sx; l.size_y = sy; l.energy = e * strength; l.color = col
        o = bpy.data.objects.new(n, l); coll('Studio').objects.link(o); o.location = loc
        o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); o.visible_camera = False; return o
    area('Key_Overhead', (1.2, 0, 4.6), (1.2, 0, 0), 2.0, 7.5, 230)
    area('Strip_Left', (1.2, 5.2, 2.2), (1.2, 0, .6), 8, .8, 260)
    area('Strip_Right', (1.2, -5.2, 2.2), (1.2, 0, .6), 8, .8, 260)
    area('Front_Fill', (-6.5, 1.5, 2.4), (0, 0, .5), 3.5, 1.4, 170, (1, .97, .94))
    area('Rear_Rim', (8.5, -1.5, 2.6), (2, 0, .7), 4, 1.2, 240, (.93, .96, 1))
    bpy.ops.mesh.primitive_plane_add(size=60, location=(1.2, 0, 0)); f = bpy.context.object; f.name = 'Floor'
    m = bpy.data.materials.new('Floor'); 
    try: m.use_nodes = True
    except Exception: pass
    b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); b.inputs['Base Color'].default_value = (*floor, 1); b.inputs['Roughness'].default_value = floor_rough
    f.data.materials.append(m)
    return f


def camera(loc, target, lens=70, name='Cam', shift=(0, 0)):
    c = bpy.data.cameras.new(name); c.lens = lens; c.shift_x, c.shift_y = shift; c.clip_end = 200
    o = bpy.data.objects.new(name, c); bpy.context.scene.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); bpy.context.scene.camera = o; return o


def render(path, w=1280, h=720, spp=48, transparent=False, fmt='PNG'):
    s = bpy.context.scene; s.render.resolution_x = w; s.render.resolution_y = h; s.render.resolution_percentage = 100; s.cycles.samples = spp
    s.render.film_transparent = transparent; s.render.image_settings.file_format = fmt
    if fmt == 'PNG': s.render.image_settings.color_mode = 'RGBA' if transparent else 'RGB'
    s.render.filepath = path; bpy.ops.render.render(write_still=True)
