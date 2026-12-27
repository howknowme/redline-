"""Runs inside Blender. Renders the listed frames; each PNG is written to .part and then moved, so a crash never leaves a broken frame.
blender -b 007_Final.blend --python render_worker.py -- <frames.json>"""
import bpy, json, os, sys, time
cfg = json.load(open(sys.argv[sys.argv.index('--') + 1], encoding='utf-8'))
sc = bpy.context.scene; r = sc.render; e = sc.eevee
r.resolution_x, r.resolution_y = cfg['size']; r.resolution_percentage = 100
if cfg['profile'] == 'lite':      # for a GPU that runs out of memory
    e.taa_render_samples = 48; e.use_raytracing = False; e.volumetric_tile_size = '16'; e.shadow_pool_size = '256'
if cfg['profile'] == 'cpu':       # software rendering on a machine without a GPU
    e.use_raytracing = False; e.volumetric_tile_size = '16'; e.volumetric_samples = 32; r.motion_blur_shutter = .25
if cfg.get('samples'): e.taa_render_samples = cfg['samples']
if cfg.get('draft'):              # quick look at motion and editing
    e.use_raytracing = False; r.use_motion_blur = False; e.volumetric_tile_size = '16'; e.volumetric_samples = 32
    e.use_shadows = False
missing = [i.filepath for i in bpy.data.images if i.source == 'FILE' and not i.packed_file and not os.path.exists(bpy.path.abspath(i.filepath))]
if missing: print('[WORKER] MISSING TEXTURES', missing, flush=True); os._exit(3)
part = os.path.join(cfg['out'], '.part'); os.makedirs(part, exist_ok=True)
try:
    import gpu
    if hasattr(gpu, 'init'): gpu.init()
    print('[WORKER] GPU', gpu.platform.renderer_get(), gpu.platform.version_get(), flush=True)
except Exception as x: print('[WORKER] GPU ?', x, flush=True)
for f in cfg['frames']:
    if cfg['profile'] == 'cpu' and 'fine_volume_from' in sc: k = f >= sc['fine_volume_from']; e.volumetric_tile_size = '8' if k else '16'; e.volumetric_samples = 112 if k else 32
    t = time.time(); sc.frame_set(f); tmp = os.path.join(part, f'frame_{f:04d}.png'); r.filepath = tmp
    bpy.ops.render.render(write_still=True)
    os.replace(tmp, os.path.join(cfg['out'], f'frame_{f:04d}.png')); print(f'[WORKER] frame {f} {time.time() - t:.2f}s', flush=True)
