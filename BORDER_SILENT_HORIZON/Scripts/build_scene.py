"""BORDER - SILENT HORIZON. Builds the whole project from scratch.
blender -b --factory-startup --python build_scene.py -- <project dir>"""
import sys, os, time; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import drone, env

PROJ = os.path.abspath(sys.argv[sys.argv.index('--') + 1]) if '--' in sys.argv else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
T0 = time.time()
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; sc.name = 'BSH'
sc.render.fps = 24; sc.frame_start, sc.frame_end = 1, 720
bpy.context.preferences.filepaths.save_version = 0


def save(name):
    p = os.path.join(PROJ, 'Blender', name); bpy.ops.wm.save_as_mainfile(filepath=p, compress=True); print(f'[BSH] {name} {time.time() - T0:.0f}s', flush=True)


# --- lens / shot data --------------------------------------------------------
# shot: first, last, formation keys [(frame, y, z)], camera local to formation?, lens, fstop, camera keys, target keys, focus keys
SHOTS = [
    ('S1_Reveal', 1, 120, [(1, 11, 6.6), (120, 24, 7.6)], False, 26, 4.0, [(1, (4.9, -11.6, .52)), (55, (4.8, -10.9, 1.0)), (120, (4.3, -8.6, 3.3))], [(1, (-1.2, 14, 4.6)), (120, (-2.2, 22, 6.1))], [(1, (3.4, -5, .5)), (30, (3.4, -5, .6)), (75, (0, 19, 7)), (120, (0, 22, 7.5))]),
    ('S2_Detail', 121, 240, [(121, 8, 7.0), (240, 24, 7.3)], True, 85, 5.6, [(121, (-4.35, 7.10, -.14)), (180, (-5.20, 6.60, .06)), (240, (-6.05, 5.35, .62))], [(121, (-3.02, 4.90, -.14)), (175, (-3.08, 4.70, -.06)), (240, (-3.0, 4.45, 0.0))], [(121, (-3.03, 4.93, -.14)), (175, (-3.2, 4.90, -.08)), (240, (-3.35, 4.65, .05))]),
    ('S3_TopView', 241, 384, [(241, 24, 8.0), (384, 47, 8.0)], True, 24, 8.0, [(241, (-9.0, -13.5, 2.4)), (295, (-4.6, -8.8, 12.2)), (335, (-.7, -2.4, 17.0)), (384, (0, -1.4, 17.8))], [(241, (0, .5, -.4)), (295, (0, .2, 0)), (384, (0, 0, 0))], [(241, (0, 0, 0)), (384, (0, 0, 0))]),
    ('S4_LowPass', 385, 504, [(385, 9.5, 4.7), (504, 47, 5.3)], False, 24, 5.6, [(385, (7.5, 20.4, .62)), (504, (7.2, 21.0, .85))], [(385, (.6, 27.5, 3.3)), (450, (-.2, 31, 3.5)), (504, (-1.0, 36, 3.7))], [(385, (1, 25, 4)), (440, (0, 29, 4.7)), (504, (0, 40, 5))]),
    ('S5_Tracking', 505, 624, [(505, 10, 7.6), (624, 40, 8.0)], True, 35, 4.0, [(505, (-11.0, -7.5, .5)), (565, (-11.3, .5, 1.3)), (624, (-10.2, 9.5, 2.6))], [(505, (0, .4, -.5)), (565, (0, .2, -.6)), (624, (0, -.3, -.7))], [(505, (-3, -.5, 0)), (565, (-4, 0, 0)), (624, (-3.5, 2.5, 0))]),
    ('S6_Farewell', 625, 720, [(625, 9, 7.0), (720, 44, 10.4)], False, 32, 8.0, [(625, (7.6, -5.0, 4.2)), (680, (7.6, -3.3, 5.1)), (720, (7.6, -2.9, 5.35))], [(625, (-2.6, 28, 6.2)), (720, (-5.4, 44, 8.6))], [(625, (0, 15, 7)), (720, (0, 62, 9.5))]),
]

# 001 ---------------------------------------------------------------------------
emats = env.env_materials(); dmats = drone.drone_materials()
root = collection('ENVIRONMENT'); protos = collection('Prototypes'); fl = collection('DRONES'); cams = collection('CAMERAS'); lights = collection('LIGHTING')
bpy.context.view_layer.layer_collection.children['Prototypes'].exclude = True
env.terrain(root, emats)
form = add_obj('FORMATION_CTRL', None, fl); form.empty_display_type = 'CIRCLE'; form.empty_display_size = 7
save('001_Blockout.blend')

# 002 ---------------------------------------------------------------------------
data = drone.make_master(dmats)
slot, _ = drone.spawn(1, data, dmats, collection('Drone_01', fl), form); save('002_MasterDrone.blend')

# 003 ---------------------------------------------------------------------------
env.vegetation(collection('Vegetation', root), emats); env.structures(collection('Structures', root), emats); env.dust(collection('Atmosphere', root), emats)
save('003_Environment.blend')

# 004: 4 rows x 3, every row shifted by half an interval ---------------------------
n = 0
for j in range(4):
    for i in (0, 1, 2):
        n += 1; loc = ((i - 1) * 4.0 + (1 if j % 2 == 0 else -1), (1.5 - j) * 3.0, 0)
        if n == 1: slot.location = loc
        else: drone.spawn(n, data, dmats, collection(f'Drone_{n:02d}', fl), form, loc)
save('004_Formation.blend')


# 005 ---------------------------------------------------------------------------
def key(o, path, f, v): setattr(o, path, v); o.keyframe_insert(path, frame=f)


def style(o, interp='BEZIER'):
    for fc in fcurves(o):
        for k in fc.keyframe_points:
            k.interpolation = interp
            if interp == 'BEZIER': k.handle_left_type = k.handle_right_type = 'AUTO_CLAMPED'
        fc.update()


sc.timeline_markers.clear()
for name, a, b, fk, local, lens, fst, ck, tk, ok in SHOTS:
    (f0, y0, z0), (f1, y1, z1) = fk; y2 = y1 + (y1 - y0) / (f1 - f0) * .95
    key(form, 'location', f0, (0, y0, z0)); key(form, 'location', f1 + .95, (0, y2, z1))   # hard cut between .95 and 1.0; shutter closes at .5
    cd = bpy.data.cameras.new(name); cam = add_obj('CAM_' + name, cd, cams, form if local else None)
    tg = add_obj('TGT_' + name, None, cams, form if local else None); fo = add_obj('FOCUS_' + name, None, cams, form if local else None)
    for o, ks in ((cam, ck), (tg, tk), (fo, ok)):
        o.empty_display_size = .3
        for f, v in ks: key(o, 'location', f, v)
        style(o)
    # subtle operator noise on the camera
    for i, fc in enumerate(fcurves(cam)):
        nm = fc.modifiers.new('NOISE'); nm.scale = 46 + 9 * i; nm.strength = .012 if name == 'S2_Detail' else .05; nm.phase = 11 * i + a
    con = cam.constraints.new('TRACK_TO'); con.target = tg; con.track_axis = 'TRACK_NEGATIVE_Z'; con.up_axis = 'UP_Y'
    cd.lens = lens; cd.sensor_width = 36; cd.clip_start = .05; cd.clip_end = 2000
    cd.dof.use_dof = True; cd.dof.focus_object = fo; cd.dof.aperture_fstop = fst; cd.dof.aperture_blades = 7
    mk = sc.timeline_markers.new(name, frame=a); mk.camera = cam
style(form, 'LINEAR')
sc.camera = bpy.data.objects['CAM_S1_Reveal']
save('005_Animation.blend')

# 006 ---------------------------------------------------------------------------
env.sky(sc)
sun = bpy.data.lights.new('Sun', 'SUN'); sun.energy = 8.0; sun.color = (1., .60, .31); sun.angle = math.radians(.9)
so = add_obj('Sun', sun, lights); so.rotation_euler = SUN.to_track_quat('Z', 'Y').to_euler()
vm = bpy.data.materials.new('BSH_MistVolume'); vm.use_nodes = True; t = NT(vm.node_tree)
p = t.n('ShaderNodeNewGeometry').outputs['Position']
den = t.math('MULTIPLY', t.math('EXPONENT', t.math('MULTIPLY', t.math('MAXIMUM', t.xyz(p)[2], 0.), -.16)), t.math('MULTIPLY', t.smooth(t.noise(p, .05, 2), .25, .8), .0016))
t.n('ShaderNodeOutputMaterial', {'Volume': t.n('ShaderNodeVolumePrincipled', {'Color': (1, .93, .86, 1), 'Density': den, 'Anisotropy': .62})})
m = MB(); m.rbox(110, 210, 26, 'v', T(0, 60, 10), 0); vb = add_obj('MistDomain', m.mesh('MistDomain', {'v': vm}, smooth=False), lights); vb.display_type = 'WIRE'; vb.visible_shadow = False

r = sc.render; r.engine = 'BLENDER_EEVEE' if V5 else 'BLENDER_EEVEE_NEXT'
r.resolution_x, r.resolution_y, r.resolution_percentage = 1920, 1080, 100
r.image_settings.file_format = 'PNG'; r.image_settings.color_mode = 'RGB'; r.image_settings.color_depth = '8'; r.image_settings.compression = 15
r.filepath = '//../Render/Frames/frame_####'; r.use_file_extension = True
r.use_motion_blur = True; r.motion_blur_shutter = .5; r.motion_blur_position = 'START'
e = sc.eevee
for k, v in dict(taa_render_samples=64, use_raytracing=True, use_shadows=True, shadow_ray_count=1, shadow_step_count=6, shadow_pool_size='512', volumetric_start=.5, volumetric_end=170, volumetric_tile_size='8', volumetric_samples=64, volumetric_sample_distribution=.85,
                 motion_blur_steps=1, use_volumetric_shadows=False, clamp_surface_indirect=8., clamp_volume_indirect=4., gi_diffuse_bounces=1, use_overscan=True, overscan_size=3., bokeh_max_size=60).items():
    try: setattr(e, k, v)
    except Exception as x: print('[BSH] skip', k, x)
try: e.ray_tracing_options.resolution_scale = '2'; e.ray_tracing_options.trace_max_roughness = .35
except Exception as x: print('[BSH] skip rt', x)
vs = sc.view_settings; vs.view_transform = 'AgX'; vs.look = 'AgX - Medium High Contrast'; vs.gamma = 1.
for f, v in ((1, -7.), (14, .3), (690, .3), (708, -2.6), (720, -9.)):     # fade in / fade out through exposure
    vs.exposure = v; vs.keyframe_insert('exposure', frame=f)
save('006_Lighting.blend')

# 007 compositor -----------------------------------------------------------------
if V5:
    ng = bpy.data.node_groups.new('BSH_Grade', 'CompositorNodeTree'); sc.compositing_node_group = ng
    ng.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
else:
    sc.use_nodes = True; ng = sc.node_tree
r.use_compositing = True
t = NT(ng); img = t.n('CompositorNodeRLayers').outputs['Image']


def put(nd, **kw):
    """inputs in new versions, properties in old ones"""
    for k, v in kw.items():
        lab = k.replace('_', ' ')
        s = nd.inputs.get(lab)
        try:
            if s is not None: s.default_value = v
            else: setattr(nd, k.lower(), v)
        except Exception as x: print('[BSH] comp skip', nd.name, k, x)


g = t.n('CompositorNodeGlare', {0: img})
if 'Type' in g.inputs: put(g, Type='Bloom', Quality='Medium')
else: g.glare_type = 'BLOOM'; g.quality = 'MEDIUM'
put(g, Threshold=1.4, Smoothness=.4, Strength=.16, Size=.55, Saturation=.9); img = g.outputs[0]
h = t.n('CompositorNodeHueSat'); put(h, Saturation=1.05); t.set(h, 'Image', img); img = h.outputs[0]
# split toning: cool lift, warm gain
cb = t.n('CompositorNodeColorBalance')
cb_inputs = [s for s in cb.inputs if s.type == 'RGBA' and s.name in ('Lift', 'Gamma', 'Gain', 'Color Lift', 'Color Gamma', 'Color Gain')]
for nm, v in (('Lift', (.992, .998, 1.012, 1)), ('Gamma', (1.0, 1.0, 1.0, 1)), ('Gain', (1.035, 1.0, .955, 1))):
    s = next((s for s in cb_inputs if nm in s.name), None)
    if s: s.default_value = v
    else: setattr(cb, nm.lower(), v[:3])
t.set(cb, next(s.name for s in cb.inputs if s.name == 'Image' or s.name == 'Color'), img); img = cb.outputs[0]
if V5: t.n('NodeGroupOutput', {0: img})
else: t.n('CompositorNodeComposite', {0: img}); t.n('CompositorNodeViewer', {0: img})
for m in bpy.data.materials: m.use_transparent_shadow = False     # every caster is solid geometry; the transparent path makes shadows about 3x slower
sc.frame_set(1)
save('007_Final.blend')
