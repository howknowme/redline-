"""Licensed source meshes -> car parts: weld, cut along modelled panel gaps, correct proportions, refine, regroup."""
import bpy, bmesh, gzip, os, tempfile, math
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from . import bl


class Source:
    """Triangle soup of one source object: welded points W, faces G, corner uvs, material per face."""
    def __init__(s, me, xf):
        n = len(me.vertices); co = np.empty(n * 3); me.vertices.foreach_get('co', co); co = xf(co.reshape(-1, 3))
        s.W, inv = np.unique(np.round(co, 5), axis=0, return_inverse=True); inv = inv.ravel()
        s.G = inv[np.array([p.vertices[:] for p in me.polygons])]; uv = np.empty(len(me.loops) * 2); me.uv_layers[0].data.foreach_get('uv', uv); s.uv = uv.reshape(-1, 3, 2)
        s.mats = [m.name for m in me.materials]; s.mi = np.array([p.material_index for p in me.polygons]); s.finish()

    @classmethod
    def raw(cls, V, F, U, FU, mats, mi):
        """From plain arrays: vertices (already in the car frame), faces, uvs, uv faces, material names and per-face index."""
        s = cls.__new__(cls); s.W, inv = np.unique(np.round(V, 5), axis=0, return_inverse=True); s.G = inv.ravel()[F]; s.uv = U[FU]; s.mats = mats; s.mi = mi; s.finish(); return s

    def finish(s):
        ok = (s.G[:, 0] != s.G[:, 1]) & (s.G[:, 1] != s.G[:, 2]) & (s.G[:, 0] != s.G[:, 2]); s.G, s.uv, s.mi = s.G[ok], s.uv[ok], s.mi[ok]
        P = s.W[s.G]; N = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); s.area = np.linalg.norm(N, axis=1) / 2; s.N = N / np.maximum(s.area * 2, 1e-12)[:, None]
        e = np.sort(np.concatenate([s.G[:, [0, 1]], s.G[:, [1, 2]], s.G[:, [2, 0]]]), 1); f = np.tile(np.arange(len(s.G)), 3); o = np.lexsort((e[:, 1], e[:, 0])); e, f = e[o], f[o]
        k = (e[1:] == e[:-1]).all(1); s.a, s.b, s.edge = f[:-1][k], f[1:][k], e[1:][k]; s.cos = (s.N[s.a] * s.N[s.b]).sum(1)

    def groups(s, ok):
        n, l = connected_components(coo_matrix((np.ones(ok.sum()), (s.a[ok], s.b[ok])), shape=(len(s.G),) * 2), directed=False); return l

    def panels(s, mat, deg=25, min_area=.008):
        """Segments of one material separated by the modelled shut lines; gap walls join the panel they fold from."""
        m = s.mi == s.mats.index(mat); same = m[s.a] & m[s.b]; l = s.groups(same & (s.cos > math.cos(math.radians(deg)))); size = np.bincount(l, weights=s.area * m); seed = size > min_area
        par = np.arange(len(size)); owned = seed.copy()
        def find(i):
            while par[i] != i: par[i] = par[par[i]]; i = par[i]
            return i
        E = np.nonzero(same)[0]
        for i in E[np.argsort(-s.cos[E])]:
            p, q = find(l[s.a[i]]), find(l[s.b[i]])
            if p != q and not (owned[p] and owned[q]): par[p] = q; owned[q] = owned[p] or owned[q]
        root = np.array([find(i) for i in range(len(size))]); lab = root[l]; lab[~m] = -1; return lab

    def box(s, f): p = s.W[s.G[f].ravel()]; return p.min(0), p.max(0)


def parse(path, xf):
    """Obj from tools/gltf_to_obj.py -> {object: Source}, keeping the author's object names."""
    V, U, F, FU, O = [], [], [], [], {}; o = m = None
    for l in gzip.open(path, 'rt'):
        if l.startswith('v '): V.append(l[2:].split())
        elif l.startswith('vt'): U.append(l[3:].split())
        elif l.startswith('f '): O.setdefault(o, []).append((m, [[int(i) - 1 for i in c.split('/')] for c in l[2:].split()]))
        elif l.startswith('o '): o = l[2:].strip()
        elif l.startswith('usemtl'): m = l[7:].strip()
    V = xf(np.array(V, float)); U = np.array(U, float); out = {}
    for n, fs in O.items():
        ms = sorted({f[0] for f in fs}); I = np.array([f[1] for f in fs]); a, b = I[..., 0], I[..., 1]; us, inv = np.unique(a, return_inverse=True); out[n] = Source.raw(V[us], inv.reshape(a.shape), U, b, ms, np.array([ms.index(f[0]) for f in fs]))
    return out


def load(path, xf):
    """Opens a gzipped OBJ and returns {object name: Source}."""
    with tempfile.NamedTemporaryFile(suffix='.obj', delete=False) as t: t.write(gzip.open(path).read())
    before = set(bpy.data.objects); bpy.ops.wm.obj_import(filepath=t.name); os.unlink(t.name); out = {}
    for o in set(bpy.data.objects) - before:
        M = np.array(o.matrix_world); out[o.name.split('.')[0]] = Source(o.data, lambda c, n=o.name: xf(c @ M[:3, :3].T + M[:3, 3], n)); me = o.data; bpy.data.objects.remove(o); bpy.data.meshes.remove(me)
    for m in list(bpy.data.materials):
        if not m.users: bpy.data.materials.remove(m)
    return out


def tree(S):
    """BVH over every source object: the rest of the car hides the inner side of its skins."""
    from mathutils.bvhtree import BVHTree
    V, F, n = [], [], 0
    for s in S.values(): V.append(s.W); F.append(s.G + n); n += len(s.W)
    return BVHTree.FromPolygons(np.concatenate(V).tolist(), np.concatenate(F).tolist())


def outward(bm, T):
    """Turn every skin patch to the side that sees open space. Patches end at folds and at edges shared by more than two faces."""
    from mathutils import Vector
    bm.faces.ensure_lookup_table(); bm.faces.index_update(); bm.normal_update(); seen = set(); flip = []; rng = np.random.default_rng(1); J = rng.normal(size=(5, 3)) * .35; J[0] = 0
    for f0 in bm.faces:
        if f0.index in seen: continue
        st, isl = [(f0, 1)], []; seen.add(f0.index)
        while st:
            f, sg = st.pop(); isl.append((f, sg))
            for l in f.loops:
                e = l.edge
                if len(e.link_loops) != 2: continue
                m = next(k for k in e.link_loops if k is not l)
                if m.face.index in seen: continue
                same = m.vert is not l.vert; s2 = sg if same else -sg                      # neighbours wind the shared edge in opposite directions
                if (f.normal * sg).dot(m.face.normal * s2) < .35: continue
                seen.add(m.face.index); st.append((m.face, s2))
        isl.sort(key=lambda q: -q[0].calc_area()); vote = 0.
        for f, sg in isl[:60]:
            c = f.calc_center_median(); a = f.calc_area(); n = f.normal; vote += .35 * a * sg * (1 if n.y * c.y * 1.2 + n.z * (c.z - .45) + n.x * (c.x - 1.3) * .35 > 0 else -1)   # tie-break: away from the middle of the car
            for d in J:
                v = (f.normal + Vector(d)).normalized()
                if v.dot(f.normal) < .3: continue
                for w in (1, -1):
                    if T.ray_cast(c + v * w * .004, v * w, 30)[0] is None: vote += a * sg * w
        for f, sg in isl:
            if (sg > 0) != (vote >= 0): flip.append(f)
    bmesh.ops.reverse_faces(bm, faces=flip); bm.normal_update()


def refine(s, slot, names, levels=1, crease=32, quad=True, orient=None, hold=False):
    """slot: per-face index into names ('Part|Material', -1 = drop). Rebuilds quads, subdivides with creased edges, returns {part: object}. hold: creases panel edges too, so flush shut lines keep their width."""
    keep = slot >= 0; G, S, U = s.G[keep], slot[keep], s.uv[keep]; used, inv = np.unique(G, return_inverse=True); G = inv.reshape(G.shape)
    me = bpy.data.meshes.new('src'); me.from_pydata(s.W[used].tolist(), [], G.tolist())
    for n in names: me.materials.append(bl.mat(n.split('|')[1]))
    me.polygons.foreach_set('material_index', S.astype(np.int32)); me.polygons.foreach_set('use_smooth', np.ones(len(G), bool)); me.uv_layers.new(name='Src').data.foreach_set('uv', U.astype(np.float32).ravel()); me.validate()
    bm = bmesh.new(); bm.from_mesh(me)
    if orient is not None: outward(bm, orient)
    cr = bm.edges.layers.float.new('crease_edge'); lim = math.radians(crease)
    for e in bm.edges:
        sh = len(e.link_faces) != 2 or e.calc_face_angle(0) > lim; part = len(e.link_faces) == 2 and names[e.link_faces[0].material_index].split('|')[0] != names[e.link_faces[1].material_index].split('|')[0]
        e.smooth = not sh; e.seam = sh or part
    if quad: bmesh.ops.join_triangles(bm, faces=bm.faces, cmp_seam=True, cmp_sharp=True, cmp_materials=True, angle_face_threshold=math.radians(30), angle_shape_threshold=math.radians(50))
    for e in bm.edges: e[cr] = 1. if not e.smooth or hold and len(e.link_faces) == 2 and e.link_faces[0].material_index != e.link_faces[1].material_index else 0.
    bm.to_mesh(me); bm.free(); o = bl.link(bpy.data.objects.new('src', me))
    if levels: m = bl.mod(o, 'SUBSURF', levels=levels, render_levels=levels); m.uv_smooth = 'NONE'; m.boundary_smooth = 'PRESERVE_CORNERS'; bl.apply(o)
    me = o.data; mi = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get('material_index', mi); part = np.array([sorted({n.split('|')[0] for n in names}).index(n.split('|')[0]) for n in names])[mi]; out = {}
    for i, p in enumerate(sorted({n.split('|')[0] for n in names})):
        if not (part == i).any(): continue
        q = o.copy(); q.data = me.copy(); q.name = p; bl.link(q); b = bmesh.new(); b.from_mesh(q.data); b.faces.ensure_lookup_table(); bmesh.ops.delete(b, geom=[b.faces[j] for j in np.nonzero(part != i)[0]], context='FACES'); b.to_mesh(q.data); b.free(); slim(q); q.data.set_sharp_from_angle(angle=math.radians(38)); out[p] = q
    bpy.data.objects.remove(o); return out


def slim(o):
    """Drop unused material slots."""
    me = o.data; mi = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get('material_index', mi); us = sorted(set(mi.tolist())); ms = [me.materials[i] for i in us]
    uniq = list(dict.fromkeys(ms)); lut = np.zeros(max(us) + 1, np.int32); [lut.__setitem__(i, uniq.index(m)) for i, m in zip(us, ms)]; new = lut[mi]; me.materials.clear(); [me.materials.append(m) for m in uniq]; me.polygons.foreach_set('material_index', new); me.update()


def lining(o, off=.0035, mat='Underbody', ratio=.35, where=None, solid=0.):
    """Inner skin of a pressed panel, so an opened or detached part has a real back side."""
    q = o.copy(); q.data = o.data.copy(); q.name = o.name + '_Inner'; bl.link(q); b = bmesh.new(); b.from_mesh(q.data); paint = [i for i, m in enumerate(q.data.materials) if m.name.split('.')[0] in ('Paint', 'PaintSecond')]
    if solid:  # skins that already have thickness need no second one
        from mathutils.bvhtree import BVHTree
        T = BVHTree.FromBMesh(b); near = lambda f: T.ray_cast(f.calc_center_median() - f.normal * .0004, -f.normal, solid)[0] is not None; bmesh.ops.delete(b, geom=[f for f in b.faces if near(f)], context='FACES')
    bmesh.ops.delete(b, geom=[f for f in b.faces if f.material_index not in paint or (where and not where(f.calc_center_median()))], context='FACES'); b.normal_update()
    for v, n in [(v, v.normal.copy()) for v in b.verts]: v.co -= n * off
    bmesh.ops.reverse_faces(b, faces=b.faces); b.to_mesh(q.data); b.free(); q.data.materials.clear(); q.data.materials.append(bl.mat(mat)); q.data.polygons.foreach_set('material_index', np.zeros(len(q.data.polygons), np.int32))
    if ratio < 1: bl.mod(q, 'DECIMATE', ratio=ratio); bl.apply(q)
    return q


def drop_hidden(o, T, rays=40, mats=('Paint',)):
    """Delete painted flanges nobody can see on the assembled car: every ray from both sides of the face ends inside it."""
    rng = np.random.default_rng(3); D = rng.normal(size=(rays, 3)); D /= np.linalg.norm(D, axis=1)[:, None]; from mathutils import Vector; D = [Vector(d) for d in D]; bm = bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table()
    idx = {i for i, m in enumerate(o.data.materials) if m.name.split('.')[0] in mats}; free = np.zeros(len(bm.faces), bool)
    for f in bm.faces:
        if f.material_index not in idx: free[f.index] = True; continue
        c = f.calc_center_median(); n = f.normal
        for d in D:
            if T.ray_cast(c + n * (.0015 if d.dot(n) > 0 else -.0015), d, 20)[0] is None: free[f.index] = True; break
    near = {g.index for f in bm.faces if free[f.index] for v in f.verts for g in v.link_faces}   # one ring of overlap behind the visible edge
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if not free[f.index] and f.index not in near], context='FACES'); n = len(o.data.polygons); bm.to_mesh(o.data); bm.free(); return n - len(o.data.polygons)


def fair(o, limit=.0025, rounds=60, mats=('Paint', 'PaintSecond')):
    """Calm the highlight lines of a coarse source panel: relax smooth interior points along their normals, never further than `limit` from the author's surface; outlines and creases stay."""
    me = o.data; n = len(me.vertices); V = np.empty(n * 3); me.vertices.foreach_get('co', V); V = V.reshape(-1, 3); N = np.empty(n * 3); me.vertices.foreach_get('normal', N); N = N.reshape(-1, 3)
    bm = bmesh.new(); bm.from_mesh(me); ok = [i for i, m in enumerate(me.materials) if m.name.split('.')[0] in mats]; free = np.zeros(n, bool); bm.verts.ensure_lookup_table()
    for v in bm.verts: free[v.index] = bool(v.link_faces) and all(f.material_index in ok for f in v.link_faces) and all(len(e.link_faces) == 2 and e.smooth and e.calc_face_angle(9) < .45 for e in v.link_edges)
    E = np.array([[e.verts[0].index, e.verts[1].index] for e in bm.edges]); bm.free()
    if not free.any(): return o
    L = np.maximum(np.linalg.norm(V[E[:, 0]] - V[E[:, 1]], axis=1), 1e-4); w = 1 / L; W = np.bincount(E.ravel('F'), np.r_[w, w], n); d = np.zeros(n)
    for _ in range(rounds):
        P = V + N * d[:, None]; Q = np.stack([np.bincount(E.ravel('F'), np.r_[w * P[E[:, 1], k], w * P[E[:, 0], k]], n) for k in range(3)], 1) / np.maximum(W, 1e-9)[:, None]; c = ((Q - P) * N).sum(1)      # mean-curvature-like normal offset
        c = np.bincount(E.ravel('F'), np.r_[w * c[E[:, 1]], w * c[E[:, 0]]], n) / np.maximum(W, 1e-9) - c                                                                                                         # its own Laplacian: keeps the crown, removes ripples
        d = np.where(free, np.clip(d - .35 * c, -limit, limit), 0)
    me.vertices.foreach_set('co', (V + N * d[:, None]).ravel()); me.update(); return o
