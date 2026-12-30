"""Cars built on a licensed exterior and cabin: the author's parts are re-sorted, refined, re-materialled and given real mechanics."""
import bpy, bmesh, math, os, sys
import numpy as np
from mathutils import Matrix, Vector
from . import bl, mech, wheels, tyre, imported, jz
from .kit import Kit
SRC = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'source'); Tr = lambda *p: Matrix.Translation(p)


def frame(path, axles, wb, track_rear, height=None, up=1):
    """Similarity from the author's axes to ours, measured on the wheels: axles = two functions (object, centre) -> bool for front and rear tyres."""
    import gzip
    V, O, o = [], {}, None
    for l in gzip.open(path, 'rt'):
        if l.startswith('v '): V.append(l[2:].split()); O.setdefault(o, []).append(len(V) - 1)
        elif l.startswith('o '): o = l[2:].strip()
        elif l.startswith('usemtl'): m = l[7:].strip(); o = o.split('|')[0] + '|' + m
        elif l.startswith('vt'): pass
    V = np.array(V, float)
    def centre(f):
        P = np.concatenate([V[O[n]] for n in O if f(n)]); return P.mean(0)
    def pair(f, Y):  # centres of the left and right wheel, split along Y
        P = np.concatenate([V[O[n]] for n in O if f(n)]); t = (P - P.mean(0)) @ Y; box = lambda Q: Q.mean(0); return box(P[t > 0]), box(P[t < 0])
    a, b = centre(axles[0]), centre(axles[1]); d = b - a; d[1] = 0; X = d / np.linalg.norm(d)
    for _ in range(3): p, q = pair(axles[1], np.cross((0, 1., 0), X)); e = p - q; e[1] = 0; X = -np.cross((0, 1., 0), e / np.linalg.norm(e)); X = X if X @ d > 0 else -X   # heading from the rear axle: the front wheels may be steered
    b = (p + q) / 2; L = (b - a) @ X; a = b - X * L; Z = np.array([0, 1., 0]); Y = np.cross(Z, X); k = wb / L; z0 = min(V[O[n]][:, 1].min() for n in O if axles[0](n) or axles[1](n))
    return lambda c: np.stack([(c - a) @ X * k, (c - a) @ Y * k * up, (c[:, 1] - z0) * k], 1)


def components(s):
    """Connected pieces of a source object: labels per face."""
    return s.groups(np.ones(len(s.a), bool))


def sort(S, rule, levels=1, crease=32, scene=None, fine=(), hold=False):
    """rule(object, material, lo, hi) -> 'Part|Material' or None, asked once per connected piece; materials in `fine` are asked per patch. Returns {part: [objects]}."""
    out = {}; T = None if scene is False else scene or imported.tree(S)   # scene=False: the author's winding is already right
    for n, s in S.items():
        lab = components(s); names, slot = [], np.full(len(s.G), -1)
        for l in range(lab.max() + 1):
            f = np.nonzero(lab == l)[0]
            for mi in set(s.mi[f].tolist()):
                g = f[s.mi[f] == mi]
                if s.mats[mi] in fine: q = s.groups((s.mi[s.a] == mi) & (s.mi[s.b] == mi))[g]; L = [g[q == i] for i in np.unique(q)]
                else: L = [g]
                for g in L:
                    r = rule(n, s.mats[mi], *s.box(g))
                    if r:
                        if r not in names: names.append(r)
                        slot[g] = names.index(r)
        if not names: continue
        lv = levels(n) if callable(levels) else levels
        for p, o in imported.refine(s, slot, names, lv, crease, orient=T, hold=hold).items(): out.setdefault(p, []).append(o)
    return out


class Rig(Kit):
    """Kit's mechanical builders without its surface machinery."""
    def __init__(k, C, hi): k.C, k.hi, k.parts, k.seg = C, hi, {}, 3 if hi else 2


def hybrid(put, wb, front=True, pack=(1.38, .30, .70)):
    """High-voltage side of a plug-in hybrid: cell pack behind the seats, front axle motors, inverter and orange cabling."""
    x, z, w = pack; put('Chassis', bl.box('Hv_Pack', (.20, w * 1.35, .30), (x, 0, z + .08), 'Aluminium', .018, seg=3), *[bl.box('Hv_Rib', (.206, .010, .27), (x, float(y), z + .08), 'CastAlu', .003) for y in np.linspace(-w * .6, w * .6, 9)], bl.box('Hv_Lid', (.12, w * .8, .028), (x, 0, z + .244), 'BlackSatin', .008))
    if front:
        for s in (1, -1):
            o = bl.lathe('Front_Motor', [(0, -.10), (.075, -.10), (.098, -.085), (.102, -.02), (.102, .06), (.088, .09), (.05, .10), (0, .10)], 'CastAlu', 56); o.matrix_basis = Tr(.02, s * .135, .315) @ bl.axis_mat((0, s, 0)); put('Transmission', o)
            for i in range(14): a = 2 * math.pi * i / 14; put('Transmission', bl.box('Motor_Fin', (.012, .11, .005), (.02 + .104 * math.cos(a), s * .15, .315 + .104 * math.sin(a)), 'CastAlu', .001, (0, -a, 0)))
            put('Transmission', *mech.shaft((.02, s * .235, .315), (0, s * .60, .335)), bl.tube('Hv_Cable', [(.06, s * .12, .42), (.20, s * .10, .52), (.30, s * .06, .54)], .0085, 'HvOrange', 14, 6))
        put('Transmission', bl.box('Inverter', (.26, .36, .11), (.30, 0, .50), 'CastAlu', .014, seg=3), *[bl.box('Inverter_Fin', (.24, .004, .012), (.30, float(y), .560), 'CastAlu', 0) for y in np.linspace(-.16, .16, 17)])
    for y in (.035, -.035): put('Chassis', bl.tube('Hv_Main', [(.42, y, .46), (.52, y, .24), (.62, y, .185), (x - .25, y, .185), (x - .12, y, .24), (x - .11, y, .34)], .0095, 'HvOrange', 14, 7))


def corners(objs, S, rims, dims, tyres, hi, disc='CarbonDisc', calipers=None, drilled=True):
    """Our tyres and discs around the author's rims and calipers."""
    for ax, d in (('F', dims[0]), ('R', dims[1])):
        ty = tyre.tyre(d['R'], d['rw'], d['W'], hi, size=tyres[0 if ax == 'F' else 1]); di, ca = wheels.brake(d['disc'], -.03, 0 if ax == 'F' else math.pi, ax == 'F', hi, drilled=drilled)
        if disc: [di.data.materials.__setitem__(i, bl.mat(disc)) for i, m in enumerate(di.data.materials) if m.name.split('.')[0] == 'Disc']
        for s, sn in ((1, 'R'), (-1, 'L')):
            c = (d['x'], d['track'] * s, d['z']); M = Tr(*c) @ Matrix.Rotation(-math.pi / 2 if s > 0 else math.pi / 2, 4, 'X')
            for o, n in ((ty, 'Tyre_'), (di, 'Disc_')) + (((ca, 'Caliper_'),) if not calipers else ()): q = bl.dup(o, n + ax + sn, M); bl.apply(q); bl.pivot(q, c); objs[q.name] = q
            if isinstance(rims, str):  # the source has no usable rim: one of our forged designs
                q = wheels.rim(rims, d['rw'], d['W'] - .022, face=.055 if ax == 'F' else .075); q.name = 'Rim_' + ax + sn; q.data.transform(M); bl.pivot(q, c); objs[q.name] = q
            for part, R in (('Rim_', None if isinstance(rims, str) else rims), ('Caliper_', calipers)):
                if R: o = bl.join(part + ax + sn, R[ax + sn], c); objs[o.name] = o; o.data.transform(Matrix(M4)) if part == 'Caliper_' else None
                if R and part == 'Caliper_': y = max(s * q.co.y for q in o.data.vertices); o.data.transform(Matrix.Translation((0, s * min(0, d['W'] / 2 - .078 - y), 0)))   # clear of the spokes
                if R and part == 'Rim_':  # straighten a steered wheel and centre it on the hub
                    v = np.array([q.co[:] for q in o.data.vertices]); span = lambda t: np.ptp(v[:, :2] @ (math.sin(t), math.cos(t))); ang = min(np.radians(np.arange(-40, 40.1, .25)), key=span)   # a wheel is thinnest along its own axis
                    if abs(ang) < .01: ang = 0.
                    B = np.array([[math.cos(ang), -math.sin(ang), 0], [math.sin(ang), math.cos(ang), 0], [0, 0, 1.]]); q = v @ B.T; h = (q.min(0) + q.max(0)) / 2 @ B
                    M4 = Matrix.Rotation(ang, 4, 'Z') @ Matrix.Translation((-h[0], -h[1], -h[2])); o.data.transform(M4); v = np.array([q.co[:] for q in o.data.vertices]); face = d['W'] / 2 + .002; o.data.transform(Matrix.Translation((0, s * face - (v[:, 1].max() if s > 0 else v[:, 1].min()), 0))); k = d['rw'] * 1.035 / np.hypot(v[:, 0], v[:, 2]).max(); o.data.transform(Matrix.Diagonal((k, 1, k, 1)))
                    M4 = Matrix.Rotation(ang, 4, 'Z'); print(o.name, 'steer', round(math.degrees(ang), 1), 'scale', round(k, 3))
        for o in (ty, di, ca): bpy.data.objects.remove(o)


def linings(put, ext, hi, spec):
    for n, m, off in spec:
        for o in ext.get(n, []):
            if any(x.name.split('.')[0] in ('Paint', 'PaintSecond', 'Carbon') for x in o.data.materials): put(n, imported.lining(o, off, m, .5 if hi else .3, solid=0. if off > .02 else .045))


def door_cards(put, ext, xr, zr, hi, gap=.024):
    """Moulded cards fitted to the measured inside of licensed doors that came as bare shells. xr, zr: extent of the card."""
    from scipy.interpolate import RectBivariateSpline
    from . import cockpit
    from mathutils.bvhtree import BVHTree
    X, Z = np.linspace(.76, 1.86, 14), np.linspace(.345, .855, 9); kx, kz = (xr[1] - xr[0]) / 1.10, (zr[1] - zr[0]) / .51; M = Matrix.Translation((xr[0] - .76 * kx, 0, zr[0] - .345 * kz)) @ Matrix.Diagonal((kx, 1, kz, 1))
    for sd, n in ((1, 'Door_Right'), (-1, 'Door_Left')):
        V, F = [], []
        for o in ext[n]: k = len(V); V += [v.co[:] for v in o.data.vertices]; F += [[i + k for i in q.vertices] for q in o.data.polygons]
        T = BVHTree.FromPolygons(V, F); G = np.full((14, 9), .80)
        for i, x in enumerate(X):
            for j, z in enumerate(Z):
                h = T.ray_cast(M @ Vector((x, 0, z)), Vector((0, sd, 0)), 1.2)[0]; G[i, j] = min(abs(h.y), .86) if h else .80
        G = np.minimum(np.median(G, 0)[None] + .02, G); f = RectBivariateSpline(X, Z, G, kx=2, ky=2, s=.01); L = cockpit.door_card(sd, lambda x, z: float(f(x, z)[0, 0]) - gap, hi)
        for o in L: bpy.context.view_layer.update(); o.data.transform(M @ o.matrix_world); o.matrix_world = Matrix(); o.matrix_basis = Matrix()
        put(n, *L)


def scuttle(put, ext, x0, x1, z1, half=.66, gap=.024):
    """Dash top carried forward to the base of the windscreen, following the glass and bonnet from below: closes the view into the front structure."""
    from mathutils.bvhtree import BVHTree
    V, F = [], []
    for o in ext['Body'] + ext.get('Hood', []): k = len(V); V += [v.co[:] for v in o.data.vertices]; F += [[i + k for i in q.vertices] for q in o.data.polygons]
    T = BVHTree.FromPolygons(V, F); X = np.linspace(x0, x1, 26); Y = np.linspace(-half, half, 33); Z = np.zeros((26, 33))
    for i, x in enumerate(X):
        for j, y in enumerate(Y): h = T.ray_cast(Vector((x, y, 1.6)), Vector((0, 0, -1)), 1.1)[0]; Z[i, j] = min(z1, (h.z if h else z1) - gap)
    n = len(Y); me = bpy.data.meshes.new('Scuttle'); me.from_pydata([(x, y, Z[i, j]) for i, x in enumerate(X) for j, y in enumerate(Y)], [], [[i * n + j, (i + 1) * n + j, (i + 1) * n + j + 1, i * n + j + 1] for i in range(len(X) - 1) for j in range(n - 1)]); me.materials.append(bl.mat('Leather'))
    if sum(f.normal.z for f in me.polygons) < 0: me.flip_normals()
    o = bl.link(bpy.data.objects.new('Scuttle', me)); bl.shade(o); put('Dashboard', o)


def _sdf(poly):
    """Signed distance to a closed polygon, negative inside."""
    A = np.array(poly, float); B = np.roll(A, -1, 0); D = B - A

    def f(p):
        q = p[:, None] - A[None]; t = np.clip((q * D).sum(-1) / (D * D).sum(-1), 0, 1); d = np.linalg.norm(q - t[..., None] * D, axis=-1).min(1)
        a, b = A[None], B[None]; y = p[:, None, 1]; x = p[:, None, 0]; c = (a[..., 1] > y) != (b[..., 1] > y); xi = a[..., 0] + (y - a[..., 1]) * D[None, :, 0] / np.where(D[None, :, 1] == 0, 1e-12, D[None, :, 1]); ins = ((x < xi) & c).sum(1) % 2 == 1
        return np.where(ins, -d, d)
    return f


def _split(bm, f, cond, eps=2e-5):
    """Insert the zero line of field f into the mesh, only where cond(point) holds."""
    bm.verts.ensure_lookup_table(); bm.verts.index_update(); P = np.array([v.co[:] for v in bm.verts]); val = f(P); new = set()
    for v, x in zip(bm.verts, val):
        if abs(x) < eps: new.add(v)
    E = [e for e in bm.edges if val[e.verts[0].index] * val[e.verts[1].index] < 0 and min(abs(val[e.verts[0].index]), abs(val[e.verts[1].index])) >= eps and cond((e.verts[0].co + e.verts[1].co) / 2)]
    for e in E:
        a, b = e.verts; t = val[a.index] / (val[a.index] - val[b.index]); p, q = a.co.copy(), b.co.copy()
        for _ in range(3):  # the field bends near corners: refine the crossing
            x = float(f(np.array([p.lerp(q, t)[:]]))[0]); va, vb = val[a.index], val[b.index]
            if abs(x) < 1e-6: break
            t = min(.999, max(.001, t + x / (va - vb)))
        new.add(bmesh.utils.edge_split(e, a, t)[1])
    for fc in list(bm.faces):
        vs = [v for v in fc.verts if v in new]
        if len(vs) == 2 and not any(e.other_vert(vs[0]) == vs[1] for e in vs[0].link_edges if e in fc.edges): bmesh.utils.face_split(fc, *vs)
        elif len(vs) > 2:
            try: bmesh.ops.connect_verts(bm, verts=vs, check_degenerate=True)
            except Exception: pass


def cut(o, regions, gap=.0032, seal_depth=.007):
    """Separate pressed panels out of a one-piece shell. regions: (part, 'xz' | 'xy', polygon, cond(co) -> bool). Returns {part: object} plus the recessed seal strips under 'Seal'."""
    ax = dict(xz=[0, 2], xy=[0, 1], yz=[1, 2]); F = []; bm = bmesh.new(); bm.from_mesh(o.data); lay = bm.faces.layers.int.new('part'); names = ['Body'] + [r[0] for r in regions] + ['Seal']
    for i, (n, view, poly, cond) in enumerate(regions):
        g = _sdf(poly); h = lambda P, g=g, a=ax[view], v=view: g(np.stack([P[:, a[0]], np.abs(P[:, a[1]]) if v == 'xy' else P[:, a[1]]], 1))
        _split(bm, lambda P: h(P) - gap / 2, cond); _split(bm, lambda P: h(P) + gap / 2, cond); bm.faces.ensure_lookup_table(); C = [f.calc_center_median() for f in bm.faces]; v = h(np.array([c[:] for c in C]))
        for f, c, x in zip(bm.faces, C, v):
            if f[lay] or not cond(c): continue
            if x < -gap / 2: f[lay] = i + 1
            elif x < gap / 2: f[lay] = len(names) - 1
    me = o.data.copy(); bm.to_mesh(me); bm.free(); lab = np.empty(len(me.polygons), np.int32); me.attributes['part'].data.foreach_get('value', lab); out = {}
    for i, n in enumerate(names):
        if not (lab == i).any(): continue
        q = o.copy(); q.data = me.copy(); q.name = n; bl.link(q); b = bmesh.new(); b.from_mesh(q.data); b.faces.ensure_lookup_table(); bmesh.ops.delete(b, geom=[b.faces[j] for j in np.nonzero(lab != i)[0]], context='FACES')
        if n == 'Seal':
            b.normal_update()
            for v, w in [(v, v.normal.copy()) for v in b.verts]: v.co -= w * seal_depth
        b.to_mesh(q.data); b.free(); q.data.attributes.remove(q.data.attributes['part'])
        if n == 'Seal': q.data.materials.clear(); q.data.materials.append(bl.mat('Gap')); q.data.polygons.foreach_set('material_index', np.zeros(len(q.data.polygons), np.int32))
        else: imported.slim(q)
        q.data.set_sharp_from_angle(angle=math.radians(38)); out.setdefault(n, []).append(q)
    bpy.data.objects.remove(o); return out
