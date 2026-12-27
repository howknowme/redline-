"""Studio previews of the vehicles:  studio_cars.py -- <outdir> [shots,comma] [width] [samples]"""
import sys, os, time; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import drone, cars
a = sys.argv[sys.argv.index('--') + 1:]; out = a[0]; W = int(a[2]) if len(a) > 2 else 960
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
t0 = time.time(); mats = {**drone.drone_materials(), **cars.car_materials()}; shots = a[1].split(',') if len(a) > 1 else []; only = ({dict(p='pickup', h='hauler').get(k[0], 'wagon') for k in shots} | ({'wagon'} if 'wheel' in shots else set())) or None; data = cars.make_cars(mats, only)
print('[CAR] build', round(time.time() - t0, 1), {k: {n: sum(len(p.vertices) - 2 for p in m.polygons) for n, m in d.items()} for k, d in data.items()})
col = collection('Cars')
for i, (k, x, c) in enumerate((('wagon', 0, (.50, .52, .53, 1)), ('pickup', 6, (.23, .20, .13, 1)), ('hauler', 13, (.62, .20, .035, 1)), ('wagon', -6, (.018, .019, .022, 1)))):
    if k in data: cars.spawn_car(i, k, data, col, c)['root'].location.x = x
m = MB(); m.rbox(200, 200, .1, 'g', T(0, 0, -.05), 0); add_obj('g', m.mesh('g', dict(g=material('g', lambda t: t.n('ShaderNodeBsdfPrincipled', {'Base Color': (.16, .12, .085, 1), 'Roughness': .8})))), col)
import env; env.sky(sc)
sun = bpy.data.lights.new('Sun', 'SUN'); sun.energy = 8; sun.color = (1, .60, .31); sun.angle = .016; so = add_obj('Sun', sun, col); so.rotation_euler = SUN.to_track_quat('Z', 'Y').to_euler()
for m in bpy.data.materials: m.use_transparent_shadow = False
sc.render.engine = 'BLENDER_EEVEE' if V5 else 'BLENDER_EEVEE_NEXT'; sc.eevee.taa_render_samples = int(a[3]) if len(a) > 3 else 8; sc.eevee.use_raytracing = False
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = .3
sc.render.resolution_x = W; sc.render.resolution_y = W * 9 // 16
cam = add_obj('c', bpy.data.cameras.new('c'), sc.collection); sc.camera = cam
V = dict(w_front=((-4.6, 6.4, 1.7), (0, 0, .9), 50), w_rear=((4.8, -6.4, 2.2), (0, 0, .95), 50), w_side=((3.4, .3, 1.35), (0, 0, .95), 24), w_nose=((-1.7, 4.3, 1.2), (0, 2, .85), 50), p_front=((2.0, 7.0, 2.4), (6, 0, .9), 50), p_rear=((9.6, -6.6, 2.9), (6, -.4, .9), 50),
         h_front=((5.4, 9.4, 2.4), (13, .4, 1.5), 45), h_rear=((20.5, -9.5, 3.0), (13, 0, 1.5), 45), wheel=((-2.6, 2.6, .6), (-.95, 1.42, .45), 60), black=((-10.0, 6.0, 1.3), (-6, 0, .9), 50))
for k in (a[1].split(',') if len(a) > 1 else V):
    p, tg, f = V[k]; cam.location = p; cam.data.lens = f; cam.rotation_euler = (Vector(tg) - Vector(p)).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = f'{out}/car_{k}.png'; bpy.ops.render.render(write_still=True)
