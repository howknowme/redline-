"""BORDER - SILENT HORIZON: autonomous render manager (standard library only).
  render_manager.py render  --blender <exe>     render the missing/broken frames, then build and verify the MP4
  render_manager.py video   --blender <exe>     only build and verify the MP4
  render_manager.py check                       only report the state of the frames
Options: --profile normal|lite|cpu  --ranges 1-60,145-204  --first 1 --last 720 --step 1 --size 1920x1080 --samples N --draft --frames-dir DIR --output FILE"""
import argparse, datetime, glob, json, os, re, shutil, socket, struct, subprocess, sys, threading, time, zlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG, STATUS = os.path.join(ROOT, 'Logs', 'render_log.txt'), os.path.join(ROOT, 'Logs', 'render_status.json')
MAX_FAILS, STALL, FPS = 3, 45 * 60, 24
st = {}
for _s in (sys.stdout, sys.stderr):
    if _s: _s.reconfigure(errors='replace')


def log(*a):
    s = f"{datetime.datetime.now():%Y-%m-%d %H:%M:%S}  " + ' '.join(map(str, a)); print(s, flush=True)
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    with open(LOG, 'a', encoding='utf-8') as f: f.write(s + '\n')


def status(**kw):
    st.update(kw, updated=f'{datetime.datetime.now():%Y-%m-%d %H:%M:%S}', pid=os.getpid()); tmp = STATUS + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f: json.dump(st, f, indent=1, ensure_ascii=False)
    try: os.replace(tmp, STATUS)
    except OSError: pass          # the file is open in a viewer


def png_ok(path, size):
    """Full integrity check: signature, size, CRC of every chunk, IEND."""
    try:
        with open(path, 'rb') as f: d = f.read()
        if d[:8] != b'\x89PNG\r\n\x1a\n' or struct.unpack('>II', d[16:24]) != tuple(size): return False
        p = 8
        while p < len(d):
            n, = struct.unpack('>I', d[p:p + 4]); c, = struct.unpack('>I', d[p + 8 + n:p + 12 + n])
            if zlib.crc32(d[p + 4:p + 8 + n]) != c: return False
            if d[p + 4:p + 8] == b'IEND': return True
            p += 12 + n
    except (OSError, struct.error): pass
    return False


def frame(o, f): return os.path.join(o.frames_dir, f'frame_{f:04d}.png')
def missing(o, known=()): return [f for f in o.wanted if f not in known and not png_ok(frame(o, f), o.size)]


def blender_version(exe):
    m = re.search(r'Blender (\d+)\.(\d+)', subprocess.run([exe, '--version'], capture_output=True, text=True, errors='replace').stdout)
    return (int(m[1]), int(m[2])) if m else None


def scene_file(o):
    v = blender_version(o.blender); log('Blender', v, o.blender)
    if not v: sys.exit(log('ERROR: cannot read the Blender version') or 2)
    if v < (4, 2): sys.exit(log('ERROR: Blender 4.2 or newer is required (EEVEE Next); tested on 4.5 and 5.3') or 2)
    f = os.path.join(ROOT, 'Blender', '007_Final.blend')
    if v >= (4, 5) and os.path.exists(f): return f
    # an older Blender cannot read the supplied file, or it is absent: rebuild from the scripts into a separate folder
    alt = os.path.join(ROOT, 'Blender', f'rebuilt_{v[0]}_{v[1]}'); g = os.path.join(alt, 'Blender', '007_Final.blend')
    if not os.path.exists(g):
        os.makedirs(os.path.dirname(g), exist_ok=True); log('Building the scene with this Blender version')
        subprocess.run([o.blender, '-b', '--factory-startup', '--python', os.path.join(ROOT, 'Scripts', 'build_scene.py'), '--', alt])
    if not os.path.exists(g): sys.exit(log('ERROR: scene build failed') or 2)
    return g


def keep_awake():
    """Temporary request valid only while this process lives; power settings are not changed."""
    if os.name == 'nt':
        import ctypes; ctypes.windll.kernel32.SetThreadExecutionState(0x80000000 | 0x00000001)


def render(o):
    os.makedirs(o.frames_dir, exist_ok=True); blend = scene_file(o); todo = missing(o); total = len(o.wanted); good = set(o.wanted) - set(todo); start_done = len(good)
    need = max(len(todo) * o.size[0] * o.size[1] * 3 * .75, 5e8); free = shutil.disk_usage(o.frames_dir).free
    log(f'Frames ready {total - len(todo)}/{total}, to render {len(todo)}, free disk {free / 1e9:.1f} GB, needed about {need / 1e9:.1f} GB')
    if free < need: status(state='error', error='not enough disk space'); log('ERROR: not enough disk space'); return False
    fails, times = 0, []
    while todo:
        status(state='rendering', done=total - len(todo), total=total, profile=o.profile, blend=blend, frames=o.frames_dir, log=LOG, output=o.output)
        cfg = os.path.join(ROOT, 'Logs', 'job.json')
        with open(cfg, 'w', encoding='utf-8') as f: json.dump(dict(frames=todo, out=o.frames_dir, size=o.size, profile=o.profile, samples=o.samples, draft=o.draft), f)
        p = subprocess.Popen([o.blender, '-b', blend, '--python-exit-code', '4', '--python', os.path.join(ROOT, 'Scripts', 'render_worker.py'), '--', cfg], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors='replace')
        status(blender_pid=p.pid); log('Blender started, pid', p.pid); beat = [time.time()]; tail = []; progress = 0
        def watch():
            while p.poll() is None:
                if time.time() - beat[0] > STALL: log(f'No frame for {STALL // 60} min, restarting Blender'); p.kill()
                time.sleep(5)
        threading.Thread(target=watch, daemon=True).start()
        for line in p.stdout:
            line = line.rstrip(); m = re.match(r'\[WORKER\] frame (\d+) ([\d.]+)s', line)
            if m:
                f = int(m[1]); beat[0] = time.time()
                if png_ok(frame(o, f), o.size):
                    good.add(f); progress += 1; times.append(float(m[2])); avg = sum(times[-20:]) / len(times[-20:]); left = total - len(good)
                    status(done=len(good), last_frame=f, sec_per_frame=round(avg, 2), eta=str(datetime.timedelta(seconds=int(avg * left)))); log(f'frame {f} {m[2]}s  {len(good)}/{total}  ETA {st["eta"]}')
                else: log('Frame', f, 'is damaged, it will be rendered again')
            elif line and not line.startswith('Fra:'):
                tail = (tail + [line])[-25:]
                if '[WORKER]' in line or 'rror' in line: log('blender:', line)
        p.wait(); todo = missing(o, good)
        if not todo: break
        fails = 0 if progress else fails + 1
        log(f'Blender stopped with code {p.returncode}, {len(todo)} frames left; failures without progress: {fails}/{MAX_FAILS}'); [log('  |', l) for l in tail[-10:]]
        if fails >= MAX_FAILS:
            oom = any(re.search(r'out of memory|alloc', l, re.I) for l in tail); hint = 'GPU memory: close other GPU programs or run with --profile lite' if oom else 'see the log above'
            status(state='error', error=hint, done=total - len(todo)); log('ERROR: stopped after repeated failures;', hint); return False
        time.sleep(10)
    log(f'All {total} frames are ready ({total - start_done} rendered in this run)'); status(state='frames_ready', done=total); return True


def find_ffmpeg():
    c = [shutil.which('ffmpeg')] + glob.glob(os.path.join(ROOT, 'Assets', 'ffmpeg*', '**', 'ffmpeg.exe'), recursive=True)
    la = os.environ.get('LOCALAPPDATA')
    if la: c += [os.path.join(la, 'Microsoft', 'WinGet', 'Links', 'ffmpeg.exe')] + glob.glob(os.path.join(la, 'Microsoft', 'WinGet', 'Packages', '*FFmpeg*', '**', 'ffmpeg.exe'), recursive=True)
    for x in c:
        if x and os.path.exists(x) and 'libx264' in subprocess.run([x, '-hide_banner', '-encoders'], capture_output=True, text=True, errors='replace').stdout: return x


def video(o):
    bad = missing(o)
    if bad: log(f'ERROR: {len(bad)} frames missing or damaged, first: {bad[:10]}. Run RESUME_RENDER.bat'); status(state='error', error='frames missing'); return False
    os.makedirs(os.path.dirname(o.output), exist_ok=True); ff = find_ffmpeg(); n = len(o.wanted); tmp = o.output[:-4] + '.part.mp4'
    status(state='encoding', output=o.output)
    if ff:
        lst = os.path.join(ROOT, 'Logs', 'frames.txt')
        with open(lst, 'w', encoding='utf-8') as f:
            for k in o.wanted: f.write("file '" + frame(o, k).replace('\\', '/').replace("'", "'\\''") + f"'\nduration {o.step / FPS:.8f}\n")
            f.write("file '" + frame(o, o.wanted[-1]).replace('\\', '/').replace("'", "'\\''") + "'\n")      # concat needs the last file twice to keep its duration
        # finishing touches: soft vignette and fine film grain
        fade = f'fade=t=out:st={n / FPS - 1:.3f}:d=0.95,' if o.ranges and o.wanted[-1] <= 690 else ''
        vf = f'fps={FPS},vignette=angle=PI/7.5,noise=c0s={2 if o.ranges else 5}:c0f=t+u,{fade}scale=out_color_matrix=bt709:out_range=tv,format=yuv420p'
        r = subprocess.run([ff, '-y', '-hide_banner', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', lst, '-vf', vf, '-frames:v', str(n * o.step), '-c:v', 'libx264', '-preset', 'slow', '-crf', '18', '-profile:v', 'high', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-movflags', '+faststart', tmp], capture_output=True, text=True, errors='replace')
        if r.returncode: log('FFmpeg failed:', r.stderr[-1500:]); ff = None
    if not ff:
        if o.step != 1 or o.ranges: log('ERROR: a stepped draft or an edit list needs FFmpeg'); return False
        log('FFmpeg with libx264 not found, using the encoder built into Blender (no grain / vignette)')
        subprocess.run([o.blender, '-b', '--factory-startup', '--python', os.path.join(ROOT, 'Scripts', 'video_fallback.py'), '--', o.frames_dir, tmp, str(o.first), str(o.last)])
    if not os.path.exists(tmp): log('ERROR: the video was not created'); status(state='error', error='video not created'); return False
    os.replace(tmp, o.output); log('Video:', o.output, f'{os.path.getsize(o.output) / 1e6:.1f} MB'); return verify(o, find_ffmpeg())


def verify(o, ff):
    if not ff: log('Video created; automatic check skipped: no FFmpeg'); status(state='done', verified=False); return True
    r = subprocess.run([ff, '-hide_banner', '-i', o.output, '-vf', 'blackdetect=d=0.04:pic_th=0.99:pix_th=0.04', '-f', 'null', '-'], capture_output=True, text=True, errors='replace').stderr
    n = int(re.findall(r'frame=\s*(\d+)', r)[-1]); size = tuple(map(int, re.search(r'Video:.*?(\d{3,5})x(\d{3,5})', r).groups())); want = len(o.wanted) * o.step; dur = want / FPS
    black = [(float(a), float(b)) for a, b in re.findall(r'black_start:([\d.]+) black_end:([\d.]+)', r)]; odd = [b for b in black if b[0] > .7 and b[1] < dur - 1.0]
    probs = [m for c, m in ((n != want, f'{n} frames instead of {want}'), (size != tuple(o.size), f'size {size}'), ('h264' not in r, 'codec'), ('yuv420p' not in r, 'pixel format'), (bool(odd), f'unexpected black at {odd}'), ('error' in r.lower(), 'decoder errors')) if c]
    log('Video check:', 'OK' if not probs else probs, f'| {n} frames, {n / FPS:.2f} s, {size[0]}x{size[1]}, fades {black}'); status(state='done' if not probs else 'error', verified=not probs, error='; '.join(probs) or None); return not probs


def main():
    a = argparse.ArgumentParser(); a.add_argument('mode', choices=['render', 'video', 'check']); a.add_argument('--blender', default='blender'); a.add_argument('--profile', default='normal', choices=['normal', 'lite', 'cpu']); a.add_argument('--ranges', help='edit list such as 1-60,145-204')
    a.add_argument('--first', type=int, default=1); a.add_argument('--last', type=int, default=720); a.add_argument('--step', type=int, default=1); a.add_argument('--size', default='1920x1080'); a.add_argument('--samples', type=int); a.add_argument('--draft', action='store_true')
    a.add_argument('--frames-dir', default=os.path.join(ROOT, 'Render', 'Frames')); a.add_argument('--output', default=os.path.join(ROOT, 'Final', 'BORDER_SILENT_HORIZON_FINAL.mp4')); a.add_argument('--no-video', action='store_true')
    o = a.parse_args(); o.size = [int(x) for x in o.size.split('x')]; o.wanted = [f for p in o.ranges.split(',') for f in range(int(p.split('-')[0]), int(p.split('-')[1]) + 1)] if o.ranges else list(range(o.first, o.last + 1, o.step)); o.frames_dir, o.output = os.path.abspath(o.frames_dir), os.path.abspath(o.output)
    if o.mode == 'check': m = missing(o); print(f'{len(o.wanted) - len(m)}/{len(o.wanted)} frames are good; missing or damaged: {m[:20]}'); return 0
    lock = socket.socket()
    try: lock.bind(('127.0.0.1', 47315))
    except OSError: print('Another render manager is already running. See Logs/render_status.json'); return 1
    keep_awake()
    try:
        ok = True
        if o.mode == 'render': ok = render(o)
        if ok and not o.no_video: ok = video(o)
        return 0 if ok else 1
    except SystemExit: raise
    except BaseException as x: log('ERROR:', type(x).__name__, x); status(state='interrupted' if isinstance(x, KeyboardInterrupt) else 'error', error=str(x)); raise


if __name__ == '__main__': sys.exit(main())
