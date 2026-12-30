"""Build a car: python build.py <car> [--hi|--web] [--blend path] [--glb path] [--wheels path]
Runs with Blender's python (`blender -b --python build.py -- ...`) or with the official bpy wheel."""
import sys, os, time, math, argparse, importlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, numpy as np
from lib import bl, wheels
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
ap = argparse.ArgumentParser(); ap.add_argument('car'); ap.add_argument('--step', type=float, default=.011); ap.add_argument('--lo', action='store_true')
ap.add_argument('--blend'); ap.add_argument('--glb'); ap.add_argument('--wheels'); ap.add_argument('--ao', type=int, default=0); ap.add_argument('--shadow'); ap.add_argument('--maxtris', type=int, default=0); a = ap.parse_args(argv)


def box_uv(o, scale=10.0):
    if any(m.name.split('.')[0] in IMAGED for m in o.data.materials): return src_uv(o)
    """World-scale box projection (10 UV units per metre) so tiling weave/grain maps keep a real size."""
    me = o.data; n = len(me.loops)
    if not n: return
    co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    vi = np.empty(n, np.int32); me.loops.foreach_get('vertex_index', vi)
    ls = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get('loop_start', ls); lt = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get('loop_total', lt)
    nr = np.empty(len(me.polygons) * 3, np.float32); me.polygons.foreach_get('normal', nr); ax = np.abs(nr.reshape(-1, 3)).argmax(1)
    order = np.argsort(ls); la = np.repeat(ax[order], lt[order]); p = co[vi] * scale
    uv = np.where((la == 0)[:, None], p[:, [1, 2]], np.where((la == 1)[:, None], p[:, [0, 2]], p[:, [0, 1]]))
    for l in list(me.uv_layers): me.uv_layers.remove(l)
    lay = me.uv_layers.new(name='UVMap'); lay.data.foreach_set('uv', uv.astype(np.float32).ravel())


IMAGED = ('LampAtlas',)


def src_uv(o):
    """Parts with a textured material keep the source UV set."""
    me = o.data
    for l in list(me.uv_layers):
        if l.name != 'Src': me.uv_layers.remove(l)


def plain(o):
    """glTF export: procedural nodes stay in the .blend; the web build gets factor-only materials."""
    for m in o.data.materials:
        nt = m.node_tree; b = next((x for x in nt.nodes if x.type == 'BSDF_PRINCIPLED'), None)
        if m.name.split('.')[0] in IMAGED: continue
        for s in ('Base Color', 'Normal'):
            for l in list(b.inputs[s].links): nt.links.remove(l)
        out = next(x for x in nt.nodes if x.type == 'OUTPUT_MATERIAL')
        for l in list(out.inputs[0].links): nt.links.remove(l)
        nt.links.new(b.outputs[0], out.inputs[0]); m.use_backface_culling = False


def export(path, objs):
    for o in objs: box_uv(o); plain(o)
    for o in bpy.data.objects: o.select_set(o in objs)
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_apply=True, export_yup=True, export_tangents=False, export_materials='EXPORT', export_vertex_color='ACTIVE', export_all_vertex_colors=False, export_animations=False, export_extras=False)


t = time.time(); bl.reset(); C = importlib.import_module('cars.' + a.car)
PAINT = {'porsche_911_gt3rs': ('c4060c', 0), 'toyota_supra_mk4': ('1a3fc0', 0.35), 'nissan_gtr_r35': ('4a1f8a', 0.5), 'mercedes_amg_gt': ('0b0c0f', 0.5), 'audi_r8_v10': ('f5c400', 0.05), 'bmw_m4_g82': ('0f6b46', 0.4), 'bugatti_chiron': ('0a4fc0', 0.3)}  # launch colours: sRGB, metallic
if a.car in PAINT:
    h, me = PAINT[a.car]; rgb = tuple((int(h[i:i + 2], 16) / 255)**2.2 for i in (0, 2, 4))
    for n in ('Paint', 'PaintSecond'): bl.SPEC[n] = (rgb, me, *bl.SPEC[n][2:])
objs = C.car(a.step, not a.lo)
tris = sum(len(p.vertices) - 2 for o in objs.values() for p in o.data.polygons)
print(f'{a.car}: {len(objs)} parts, {tris} tris, {time.time() - t:.1f}s')
if a.blend:
    os.makedirs(os.path.dirname(a.blend), exist_ok=True); bl.studio(); bl.camera((-5.6, -4.3, 1.35), (1.0, 0, .55), 62)
    bpy.ops.wm.save_as_mainfile(filepath=a.blend, compress=True)
def bake_ao(objs, spp):
    """Ray-traced ambient occlusion into a vertex colour layer (read by the site as an AO term)."""
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = spp
    sc.world = sc.world or bpy.data.worlds.new('W'); sc.world.light_settings.distance = .55
    bpy.ops.mesh.primitive_plane_add(size=30, location=(1.2, 0, 0)); fl = bpy.context.object
    for o in objs.values():
        c = o.data.color_attributes.new('AO', 'BYTE_COLOR', 'POINT'); o.data.color_attributes.active_color = c; o.data.color_attributes.render_color_index = 0
    cab = [k for k in objs if k in ('Interior', 'Steering_Wheel')]
    for names, hide in ((cab, ['Body']), ([k for k in objs if k not in cab], [])):
        for k, o in objs.items(): o.hide_render = k in hide; o.select_set(k in names)
        fl.select_set(False); bpy.context.view_layer.objects.active = objs[names[0]]
        bpy.ops.object.bake(type='AO', target='VERTEX_COLORS')
    for o in objs.values(): o.hide_render = False; smooth_ao(o)
    bpy.data.objects.remove(fl)


def smooth_ao(o, it=4):
    """Laplacian filter over the mesh edges: removes the sampling noise that per-vertex baking leaves on large panels."""
    me = o.data; n = len(me.vertices); c = me.color_attributes['AO']; a = np.empty(n * 4, np.float32); c.data.foreach_get('color', a); a = a.reshape(-1, 4); e = np.empty(len(me.edges) * 2, np.int32); me.edges.foreach_get('vertices', e); e = e.reshape(-1, 2); v = a[:, 0].astype(np.float64); d = np.bincount(e.ravel(), minlength=n) + 1.
    for _ in range(it): v = (v + np.bincount(e[:, 0], v[e[:, 1]], n) + np.bincount(e[:, 1], v[e[:, 0]], n)) / d
    bright = {i for i, m in enumerate(me.materials) if m and m.name.split('.')[0] in ('Chrome', 'GrilleBar')}; hit = [k for p in me.polygons if p.material_index in bright for k in p.vertices]
    if hit: v[hit] = np.maximum(v[hit], .66)     # polished trim mirrors the room in front of it, a dark cavity behind must not kill that
    a[:, :3] = v[:, None]; c.data.foreach_set('color', a.ravel())


def bake_shadow(path, spp=96):
    """Contact shadow of the assembled car: AO + soft overhead occlusion baked onto the floor plane."""
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = spp; sc.world = sc.world or bpy.data.worlds.new('W'); sc.world.light_settings.distance = 1.6
    bpy.ops.mesh.primitive_plane_add(size=1, location=(C.WB / 2, 0, 0)); f = bpy.context.object; f.scale = (7, 4, 1)
    m = bpy.data.materials.new('S'); m.use_nodes = True; im = bpy.data.images.new('Shadow', 896, 512); n = m.node_tree.nodes.new('ShaderNodeTexImage'); n.image = im; m.node_tree.nodes.active = n; f.data.materials.append(m)
    for o in bpy.data.objects: o.select_set(o == f)
    bpy.context.view_layer.objects.active = f; bpy.ops.object.bake(type='AO', target='IMAGE_TEXTURES')
    px = np.array(im.pixels[:]).reshape(512, 896, 4)[::-1]; bpy.data.objects.remove(f)
    from PIL import Image
    v = np.clip(1 - px[..., 0], 0, 1)**1.15; yy, xx = np.mgrid[-1:1:512j, -1:1:896j]; v *= np.clip((1 - np.maximum(np.abs(xx), np.abs(yy))) / .12, 0, 1)
    out = np.zeros((512, 896, 4), np.uint8); out[..., 3] = (v * 255).astype(np.uint8); Image.fromarray(out, 'RGBA').save(path, lossless=False, quality=88)


if os.environ.get('VERBOSE'):
    for k, o in objs.items(): print('  ', k, sum(len(p.vertices) - 2 for p in o.data.polygons))
if a.ao: bake_ao(objs, a.ao); print('ao', f'{time.time() - t:.1f}s')
if a.shadow: bake_shadow(a.shadow); print('shadow', f'{time.time() - t:.1f}s')
if a.glb: export(a.glb, list(objs.values()))
if a.wheels:
    bl.reset(); L = []
    from mathutils import Matrix
    for st in C.WHEELS:
        for d, ax, f in ((C.FRONT, 'F', .055), (C.REAR, 'R', .075)):
            o = wheels.rim(st, d['rw'], d['W'] - .022, face=f); o.matrix_basis = Matrix.Rotation(math.pi / 2, 4, 'X'); bl.apply(o); o.name = f'{st}_{ax}'; L.append(o)
    export(a.wheels, L)
print('done', f'{time.time() - t:.1f}s')
