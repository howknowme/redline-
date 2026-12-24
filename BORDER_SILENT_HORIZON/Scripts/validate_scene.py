"""Numeric checks over all 720 frames:  blender -b 007_Final.blend --python validate_scene.py"""
import bpy, math, sys
from mathutils import Vector
from mathutils.bvhtree import BVHTree
if bpy.app.background is False or not bpy.data.filepath:
    bpy.ops.wm.open_mainfile(filepath=sys.argv[sys.argv.index('--') + 1])
sc = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get()
R = .56 + .32 + .02; bad = []; O = bpy.data.objects
ctrl = [O[f'Drone_{i:02d}_Ctrl'] for i in range(1, 13)]; props = [O[f'Drone_{i:02d}_Prop{k}'] for i in range(1, 13) for k in range(1, 5)]
static = []                      # solid scenery as world-space BVHs
for o in O:
    if o.type == 'MESH' and any(o.name.startswith(p) for p in ('Fence', 'PowerPole', 'PowerLines', 'Lamp_', 'Tower_', 'TechB', 'RoadSign', 'Terrain')):
        me = o.data; M = o.matrix_world; vs = [M @ v.co for v in me.vertices]; static.append((o.name, BVHTree.FromPolygons(vs, [p.vertices[:] for p in me.polygons])))
grp = {}
mn, sc_min, cam_min, spin, step = 9, 9, 9, 0, 0; prev = None; markers = {m.frame for m in sc.timeline_markers}
for f in range(1, 721):
    sc.frame_set(f); pos = [c.matrix_world.translation.copy() for c in ctrl]; cam = sc.camera; cp = cam.matrix_world.translation.copy()
    for i in range(12):
        for j in range(i): mn = min(mn, (pos[i] - pos[j]).length)
    if f % 4 == 1:
        for n, b in static:
            for p in pos:
                h = b.find_nearest(p, 2.0)
                if h[0]:
                    d = h[3]
                    if d < sc_min: sc_min, who = d, (n, f)
            h = b.find_nearest(cp, 3.0)
            if h[0] and h[3] < cam_min: cam_min, cwho = h[3], (n, f)
    dmin = min((cp - p).length for p in pos)
    if dmin < 1.3: bad.append(f'camera {dmin:.2f} m from a drone at {f}')
    rot = [p.rotation_euler.z for p in props]; q = cam.matrix_world.to_quaternion()
    if prev:
        spin = max(spin, max(abs(math.degrees(a - b)) for a, b in zip(rot, prev[0])))
        if f not in markers:
            rel = (cp - prev[1]).length; ang = math.degrees(q.rotation_difference(prev[2]).angle); ang = min(ang, 360 - ang); step = max(step, ang)
            if ang > 2.5 or rel > .5: bad.append(f'camera jump at {f}: {rel:.2f} m, {ang:.2f} deg')
    if f in markers: print(f'[CHECK] cut {f}: {cam.name}, lens {cam.data.lens:.0f} mm')
    prev = (rot, cp, q)
if mn < 2 * R: bad.append('drones overlap')
if sc_min < 1.0: bad.append('drone too close to scenery')
if cam_min < .25: bad.append('camera too close to scenery')
if spin >= 60: bad.append('prop aliasing')
print(f'[CHECK] min centre distance {mn:.2f} m (contact {2 * R:.2f}); drone-scenery {f"{sc_min:.2f} m {who}" if sc_min < 9 else "over 2 m"}; camera-scenery {cam_min:.2f} m {cwho if cam_min < 9 else ""}; prop step {spin:.1f} deg (<60); camera turn max {step:.2f} deg/frame')
print('[CHECK] textures from files:', [i.name for i in bpy.data.images if i.source == 'FILE'], '| materials without nodes:', [m.name for m in bpy.data.materials if m.users and not m.node_tree], '| broken drivers:', [o.name for o in O if o.animation_data for d in o.animation_data.drivers if not d.driver.is_valid])
print('[CHECK]', 'PASS' if not bad else ('FAIL', bad[:12]))
