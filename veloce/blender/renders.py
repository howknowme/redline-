"""Site renders from the finished .blend: python renders.py <file.blend> <id> <out-dir> [kinds] [spp]"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector
from lib import bl
from soften import soften
from PIL import Image
src, ident, out = sys.argv[1:4]; kinds = (sys.argv[4] if len(sys.argv) > 4 else 'side,card,hero').split(','); spp = int(sys.argv[5]) if len(sys.argv) > 5 else 64
V = {  # camera position, target, lens, size, final crop height as share of width
    'side': ((1.23, -11.5, .75), (1.23, 0, .60), 72, (900, 340)),
    'card': ((-5.9, -5.2, 1.25), (1.12, 0, .56), 58, (1200, 620)),
    'hero': ((-5.6, -4.3, 1.15), (1.05, 0, .58), 56, (1600, 834)),
    'silhouette': ((1.23, -11.5, .75), (1.23, 0, .60), 72, (1400, 530)),
}
os.makedirs(out, exist_ok=True)
for k in kinds:
    bpy.ops.wm.open_mainfile(filepath=src); bl.COLL.clear(); bl.MATS.clear()
    for o in list(bpy.data.objects):
        if o.type in ('LIGHT', 'CAMERA') or o.name.startswith('Floor'): bpy.data.objects.remove(o)
    bl.studio()
    for o in bpy.data.objects:
        if o.type == 'LIGHT' and o.name != 'Key_Overhead': o.data.use_shadow = k == 'silhouette' or o.name not in ('Front_Fill', 'Rear_Rim')
    sc = bpy.context.scene; p, t, lens, (w, h) = V[k]
    xs = [(o.matrix_world @ Vector(c)).x for o in bpy.data.objects if o.type == 'MESH' and not o.name.startswith('Floor') for c in o.bound_box]; dx = (min(xs) + max(xs)) / 2 - 1.23; p, t = ((q[0] + dx, *q[1:]) for q in (p, t))
    lens *= min(1, 4.62 / (max(xs) - min(xs))); cam = bl.camera(p, t, lens); fl = bpy.data.objects['Floor']; fl.is_shadow_catcher = True
    if k == 'silhouette':  # dark studio, only a rim line along the roof
        for o in bpy.data.objects:
            if o.type == 'LIGHT': o.hide_render = o.name != 'Key_Overhead'
        sc.world.node_tree.nodes['Background'].inputs[1].default_value = .02; fl.hide_render = True
    f = os.path.join('/tmp', f'{ident}.{k}.png'); bl.render(f, w, h, spp // 2 if k == 'hero' else spp, transparent=True); im = Image.open(f).convert('RGBA') if k == 'silhouette' else soften(Image.open(f))
    im.save(os.path.join(out, 'silhouette.webp' if k == 'silhouette' else f'{ident}.{k}.webp'), quality=88, method=6); print(k, im.size, flush=True)
