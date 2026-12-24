"""Runs inside Blender when FFmpeg is absent: PNG sequence -> MP4 with the encoder built into Blender (no grain / vignette).
blender -b --factory-startup --python video_fallback.py -- <frames dir> <out.mp4> <first> <last>"""
import bpy, os, sys
src, out, a, b = sys.argv[sys.argv.index('--') + 1:][:4]; a, b = int(a), int(b)
sc = bpy.context.scene; r = sc.render; se = sc.sequence_editor_create(); strips = se.strips if hasattr(se, 'strips') else se.sequences
s = strips.new_image('f', os.path.join(src, f'frame_{a:04d}.png'), 1, 1)
for f in range(a + 1, b + 1): s.elements.append(f'frame_{f:04d}.png')
s.frame_final_duration = b - a + 1; sc.frame_start, sc.frame_end = 1, b - a + 1
r.resolution_x, r.resolution_y = s.elements[0].orig_width or 1920, s.elements[0].orig_height or 1080
r.resolution_percentage = 100; r.fps = 24; sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'
if hasattr(r.image_settings, 'media_type'): r.image_settings.media_type = 'VIDEO'
r.image_settings.file_format = 'FFMPEG'; r.ffmpeg.format = 'MPEG4'; r.ffmpeg.codec = 'H264'; r.ffmpeg.constant_rate_factor = 'PERC_LOSSLESS'; r.ffmpeg.ffmpeg_preset = 'GOOD'; r.ffmpeg.audio_codec = 'NONE'
r.use_file_extension = False; r.filepath = out; bpy.ops.render.render(animation=True)
