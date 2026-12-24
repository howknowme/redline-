"""Studio previews of the Master Drone:  studio.py -- <outdir> [views,comma] [width]"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import drone
a = sys.argv[sys.argv.index('--') + 1:]
out = a[0]; W = int(a[2]) if len(a) > 2 else 960
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
mats = drone.drone_materials(); data = drone.make_master(mats)
print('TRIS', {k: sum(len(p.vertices) - 2 for p in m.polygons) for k, m in data.items()})
drone.spawn(1, data, mats, collection('Drone'))
w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True; t = NT(w.node_tree)
z = t.xyz(t.n('ShaderNodeTexCoord').outputs['Generated'])[2]
t.n('ShaderNodeOutputWorld', {0: t.n('ShaderNodeBackground', {0: t.ramp(t.math('ADD', t.math('MULTIPLY', z, .5), .5), [(0, (.10, .09, .085)), (.48, (.30, .27, .25)), (.56, (.75, .66, .58)), (1, (.25, .34, .5))]), 1: .8})})
for loc, e, s, c in (((3, 4, 2.5), 260, 1.6, (1, .78, .55)), ((-4, 1, 2), 120, 2.5, (.6, .75, 1)), ((-1, -4, 3), 220, 1.2, (1, .85, .7)), ((0, 1, -4), 60, 3, (.8, .85, 1))):
    l = bpy.data.lights.new('a', 'AREA'); l.energy = e; l.size = s; l.color = c
    o = add_obj('a', l, sc.collection); o.location = loc; o.rotation_euler = (-Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
sc.render.engine = 'BLENDER_EEVEE' if V5 else 'BLENDER_EEVEE_NEXT'
sc.eevee.taa_render_samples = 24; sc.eevee.use_raytracing = False
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
sc.render.resolution_x = W; sc.render.resolution_y = W * 9 // 16
cam = add_obj('c', bpy.data.cameras.new('c'), sc.collection); sc.camera = cam
V = dict(front=((0, 5, .1), (0, 0, -.03), 85), side=((5, 0, .1), (0, 0, -.03), 85), top=((0, -.01, 5), (0, 0, 0), 80), bottom=((0, -.01, -5), (0, 0, 0), 80),
         hero=((2.3, 3.0, 1.1), (.04, .02, -.04), 70), lens=((.42, 1.12, -.08), (.02, .40, -.13), 85), rear=((-1.5, -2.2, 1.0), (0, 0, 0), 70), macro=((.95, .85, .45), (.42, .40, .06), 60))
for k in (a[1].split(',') if len(a) > 1 else V):
    p, tg, f = V[k]; cam.location = p; cam.data.lens = f; cam.data.clip_start = .02
    cam.rotation_euler = (Vector(tg) - Vector(p)).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = f'{out}/drone_{k}.png'; bpy.ops.render.render(write_still=True)
