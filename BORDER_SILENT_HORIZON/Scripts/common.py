"""Shared helpers: mesh builder, node builder, version compatibility (Blender 4.5 LTS - 5.x)."""
import bpy, bmesh, math
import numpy as np
from mathutils import Matrix, Vector, Euler

V5 = bpy.app.version >= (5, 0, 0)
SUN_AZ = math.radians(20)      # from +Y towards -X
SUN_EL = math.radians(8.5)
SUN = Vector((-math.sin(SUN_AZ) * math.cos(SUN_EL), math.cos(SUN_AZ) * math.cos(SUN_EL), math.sin(SUN_EL)))


def hexc(h):
    h = h.lstrip('#')
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c) + (1.0,)


def T(x=0, y=0, z=0, rx=0, ry=0, rz=0, s=1.0):
    return Matrix.Translation((x, y, z)) @ Euler((math.radians(rx), math.radians(ry), math.radians(rz))).to_matrix().to_4x4() @ Matrix.Scale(s, 4)


def collection(name, parent=None):
    c = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    par = parent or bpy.context.scene.collection
    if c.name not in par.children:
        par.children.link(c)
    return c


def add_obj(name, data, col, parent=None, matrix=None):
    o = bpy.data.objects.new(name, data)
    col.objects.link(o)
    if parent:
        o.parent = parent
    if matrix is not None:
        o.matrix_local = matrix
    return o


class MB:
    """Accumulates geometry with material names, then emits one mesh."""

    def __init__(self):
        self.v, self.f, self.m, self.mats, self.h = [], [], [], [], []

    def mi(self, mat):
        if mat not in self.mats:
            self.mats.append(mat)
        return self.mats.index(mat)

    def add(self, vs, fs, mat, M=None, h=None):
        b = len(self.v)
        flip = M is not None and M.determinant() < 0
        for p in vs:
            self.v.append(tuple(M @ Vector(p)) if M is not None else tuple(p))
        k = self.mi(mat)
        for f in fs:
            self.f.append([b + i for i in (reversed(f) if flip else f)])
            self.m.append(k)
        self.h.extend(h if h is not None else [0.0] * len(vs))

    def add_bm(self, bm, mat, M=None):
        bm.verts.index_update()
        self.add([v.co[:] for v in bm.verts], [[v.index for v in f.verts] for f in bm.faces], mat, M)
        bm.free()

    def merge(self, other, M=None):
        for k, name in enumerate(other.mats):
            self.mi(name)
        b = len(self.v)
        flip = M is not None and M.determinant() < 0
        self.v.extend(tuple(M @ Vector(p)) if M is not None else p for p in other.v)
        self.h.extend(other.h)
        for f, m in zip(other.f, other.m):
            self.f.append([b + i for i in (reversed(f) if flip else f)])
            self.m.append(self.mi(other.mats[m]))

    # --- primitives -----------------------------------------------------
    def rbox(self, sx, sy, sz, mat, M=None, bev=.004, seg=2):
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1)
        bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=bm.verts)
        if bev:
            bmesh.ops.bevel(bm, geom=list(bm.edges), offset=min(bev, .49 * min(sx, sy, sz)), segments=seg, profile=.5, affect='EDGES')
        self.add_bm(bm, mat, M)

    def lathe(self, prof, mat, M=None, seg=32):
        """prof: list of (radius, z), revolved around Z. Outward normals when z grows along the outer side."""
        vs, rings = [], []
        for r, z in prof:
            if r < 1e-6:
                rings.append([len(vs)]); vs.append((0, 0, z))
            else:
                rings.append(list(range(len(vs), len(vs) + seg)))
                vs += [(r * math.cos(2 * math.pi * i / seg), r * math.sin(2 * math.pi * i / seg), z) for i in range(seg)]
        fs = []
        for a, b in zip(rings, rings[1:]):
            if len(a) == 1 and len(b) == 1:
                continue
            for i in range(seg):
                j = (i + 1) % seg
                if len(a) == 1:
                    fs.append([a[0], b[j], b[i]])
                elif len(b) == 1:
                    fs.append([a[i], a[j], b[0]])
                else:
                    fs.append([a[i], a[j], b[j], b[i]])
        self.add(vs, fs, mat, M)

    def cyl(self, r, z0, z1, mat, M=None, seg=24, c=.0015):
        c = min(c, r * .4, abs(z1 - z0) * .4)
        self.lathe([(0, z0), (r - c, z0), (r, z0 + c), (r, z1 - c), (r - c, z1), (0, z1)], mat, M, seg)

    def tube(self, pts, r, mat, M=None, sides=8, cap=True):
        pts = [Vector(p) for p in pts]
        rs = r if hasattr(r, '__len__') else [r] * len(pts)
        vs, fs, n = [], [], len(pts)
        ref = Vector((0, 0, 1))
        d0 = (pts[1] - pts[0]).normalized()
        if abs(d0.dot(ref)) > .95:
            ref = Vector((1, 0, 0))
        for i, p in enumerate(pts):
            d = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized()
            u = d.cross(ref).normalized(); w = d.cross(u).normalized()
            for k in range(sides):
                a = 2 * math.pi * (k + .5) / sides
                vs.append(p + (u * math.cos(a) + w * math.sin(a)) * rs[i])
        for i in range(n - 1):
            for k in range(sides):
                q = (k + 1) % sides
                fs.append([i * sides + k, i * sides + q, (i + 1) * sides + q, (i + 1) * sides + k][::-1])
        if cap:
            fs.append(list(range(sides))); fs.append([(n - 1) * sides + k for k in range(sides)][::-1])
        self.add(vs, fs, mat, M)

    def bolt(self, r, mat, M=None):
        """Socket-head screw with a hexagonal recess, sits on z=0."""
        self.lathe([(r * 1.35, 0), (r * 1.35, r * .15), (r, r * .2), (r, r * .75), (r * .85, r * .9), (r * .55, r * .9), (r * .5, r * .3), (0, r * .3)], mat, M, 12)

    def mesh(self, name, mats, angle=35, smooth=True):
        me = bpy.data.meshes.new(name)
        me.from_pydata(self.v, [], self.f)
        for m in self.mats:
            me.materials.append(mats[m])
        me.polygons.foreach_set('material_index', self.m)
        me.polygons.foreach_set('use_smooth', [smooth] * len(self.f))
        me.validate(); me.update()
        if smooth and angle < 180:
            me.set_sharp_from_angle(angle=math.radians(angle))
        if any(self.h) and len(self.h) == len(me.vertices):
            a = me.attributes.new('h', 'FLOAT', 'POINT'); a.data.foreach_set('value', self.h)
        return me


def wear_attribute(me):
    """Convexity per vertex -> 'wear' attribute, drives edge wear in the shaders."""
    n = len(me.vertices)
    co = np.empty(n * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    no = np.empty(n * 3); me.vertices.foreach_get('normal', no); no = no.reshape(-1, 3)
    e = np.empty(len(me.edges) * 2, int); me.edges.foreach_get('vertices', e); e = e.reshape(-1, 2)
    acc, cnt = np.zeros(n), np.zeros(n)
    d = co[e[:, 1]] - co[e[:, 0]]; L = np.linalg.norm(d, axis=1) + 1e-9
    np.add.at(acc, e[:, 0], -(no[e[:, 0]] * d).sum(1) / L); np.add.at(acc, e[:, 1], (no[e[:, 1]] * d).sum(1) / L)
    np.add.at(cnt, e[:, 0], 1); np.add.at(cnt, e[:, 1], 1)
    w = np.clip((acc / np.maximum(cnt, 1) - .12) * 3.2, 0, 1)
    a = me.attributes.new('wear', 'FLOAT', 'POINT'); a.data.foreach_set('value', w)


# --- nodes ---------------------------------------------------------------
class NT:
    """Terse node-tree builder. Node inputs accept constants, sockets or nodes."""

    def __init__(self, nt, clear=True):
        self.nt = nt
        if clear:
            nt.nodes.clear()

    def n(self, typ, inp=None, **props):
        nd = self.nt.nodes.new(typ)
        for k, v in props.items():
            setattr(nd, k, v)
        for k, v in (inp or {}).items():
            self.set(nd, k, v)
        return nd

    def set(self, nd, k, v):
        s = nd.inputs[k]
        if isinstance(v, bpy.types.Node):
            v = next(o for o in v.outputs if o.enabled)
        if isinstance(v, bpy.types.NodeSocket):
            self.nt.links.new(v, s)
        else:
            if s.type == 'RGBA' and len(v) == 3:
                v = tuple(v) + (1,)
            s.default_value = v

    def math(self, op, a, b=None, c=None, clamp=False):
        inp = {0: a}
        if b is not None: inp[1] = b
        if c is not None: inp[2] = c
        return self.n('ShaderNodeMath', inp, operation=op, use_clamp=clamp).outputs[0]

    def vmath(self, op, a, b=None, out=0, scale=None):
        inp = {0: a}
        if b is not None: inp[1] = b
        nd = self.n('ShaderNodeVectorMath', inp, operation=op)
        if scale is not None: self.set(nd, 'Scale', scale)
        return nd.outputs[out]

    def mix(self, f, a, b, blend='MIX'):
        nd = self.n('ShaderNodeMix', data_type='RGBA', blend_type=blend)
        for i, v in ((0, f), (6, a), (7, b)):
            self.set(nd, i, v)
        return nd.outputs[2]

    def smooth(self, x, a, b):
        return self.n('ShaderNodeMapRange', {0: x, 1: a, 2: b}, interpolation_type='SMOOTHSTEP').outputs[0]

    def noise(self, vec, scale, detail=3.0, rough=.55, dist=0.0, dim='3D', w=None):
        nd = self.n('ShaderNodeTexNoise', {'Scale': scale, 'Detail': detail, 'Roughness': rough, 'Distortion': dist}, noise_dimensions=dim)
        if vec is not None: self.set(nd, 'Vector', vec)
        if w is not None: self.set(nd, 'W', w)
        return nd.outputs[0]

    def attr(self, name, out='Fac'):
        return self.n('ShaderNodeAttribute', attribute_name=name).outputs[out]

    def xyz(self, v):
        return self.n('ShaderNodeSeparateXYZ', {0: v}).outputs

    def ramp(self, f, stops):
        nd = self.n('ShaderNodeValToRGB', {0: f})
        el = nd.color_ramp.elements
        while len(el) < len(stops): el.new(.5)
        for e, (p, c) in zip(el, stops):
            e.position = p; e.color = tuple(c) + (1,) if len(c) == 3 else c
        return nd.outputs[0]


def frame_driver(owner, path, expr, idx=-1):
    """Driver on built-in `frame` only: 'simple expression', works with auto-run disabled."""
    d = owner.driver_add(path, idx).driver
    d.type = 'SCRIPTED'; d.expression = expr
    return d


def fcurves(idb):
    ad = idb.animation_data; act = ad.action; slot = getattr(ad, 'action_slot', None)
    if slot and getattr(act, 'layers', None):          # an object and its data may share one action in different slots
        return [f for l in act.layers for s in l.strips for b in s.channelbags if b.slot_handle == slot.handle for f in b.fcurves]
    if hasattr(act, 'fcurves'):
        return list(act.fcurves)
    return [f for l in act.layers for s in l.strips for b in s.channelbags for f in b.fcurves]


def haze_group():
    g = bpy.data.node_groups.get('BSH_Haze')
    if g: return g
    g = bpy.data.node_groups.new('BSH_Haze', 'ShaderNodeTree')
    g.interface.new_socket('Shader', in_out='INPUT', socket_type='NodeSocketShader')
    g.interface.new_socket('Shader', in_out='OUTPUT', socket_type='NodeSocketShader')
    t = NT(g)
    gi, go = t.n('NodeGroupInput'), t.n('NodeGroupOutput')
    dist = t.n('ShaderNodeCameraData').outputs['View Distance']
    geo = t.n('ShaderNodeNewGeometry')
    z = t.xyz(geo.outputs['Position'])[2]
    hf = t.math('EXPONENT', t.math('MULTIPLY', t.math('MAXIMUM', z, 0.0), -.035))
    fac = t.math('SUBTRACT', 1.0, t.math('EXPONENT', t.math('MULTIPLY', t.math('MULTIPLY', dist, -1 / 720), hf)))
    d = t.vmath('DOT_PRODUCT', t.vmath('SCALE', geo.outputs['Incoming'], scale=-1.0), tuple(SUN), out=1)
    warm = t.math('POWER', t.math('MAXIMUM', d, 0.0), 6.0)
    col = t.mix(warm, (.36, .36, .44, 1), (1.05, .55, .26, 1))
    em = t.n('ShaderNodeEmission', {0: col, 1: .75})
    t.set(go, 0, t.n('ShaderNodeMixShader', {0: t.math('MULTIPLY', fac, .92), 1: gi.outputs[0], 2: em}))
    return g


def material(name, build, haze=True, backface=False):
    """build(t) returns a shader socket."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    t = NT(m.node_tree)
    sh = build(t)
    if haze:
        g = t.n('ShaderNodeGroup'); g.node_tree = haze_group(); t.set(g, 0, sh); sh = g
    t.n('ShaderNodeOutputMaterial', {0: sh})
    m.use_backface_culling = backface
    return m
