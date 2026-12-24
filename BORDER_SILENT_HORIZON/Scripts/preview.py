"""Test frames from 007_Final.blend:  preview.py -- <blend> <outdir> <frames,comma> [width] [samples] [flags: novol,nort,nomb,nodof]"""
import bpy, sys, time
a = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.open_mainfile(filepath=a[0]); sc = bpy.context.scene
W = int(a[3]) if len(a) > 3 else 960; S = int(a[4]) if len(a) > 4 else 16; fl = a[5].split(',') if len(a) > 5 else []
sc.render.resolution_x = W; sc.render.resolution_y = W * 9 // 16; sc.render.resolution_percentage = 100; sc.eevee.taa_render_samples = S
if 'novol' in fl: bpy.data.objects['MistDomain'].hide_render = True
if 'nort' in fl: sc.eevee.use_raytracing = False
if 'nomb' in fl: sc.render.use_motion_blur = False
if 'lowvol' in fl: sc.eevee.volumetric_tile_size = '16'; sc.eevee.volumetric_samples = 32
if 'noveg' in fl:
    for n in ('Vegetation',): bpy.data.collections[n].hide_render = True
if 'noshadow' in fl: sc.eevee.use_shadows = False
for f in a[2].split(','):
    f = int(f); t = time.time(); sc.frame_set(f); sc.render.filepath = f'{a[1]}/t_{f:04d}.png'; bpy.ops.render.render(write_still=True)
    print(f'[BSH] frame {f} cam {sc.camera.name} {time.time() - t:.1f}s', flush=True)
try:
    print('[BSH] peak RSS', [l for l in open('/proc/self/status') if 'VmHWM' in l][0].split()[1:], flush=True)
except OSError: pass
