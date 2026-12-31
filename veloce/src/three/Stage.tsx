import { useEffect, useMemo, useRef } from 'react';
import { Canvas, useFrame, useThree } from '@react-three/fiber';
import * as THREE from 'three';
import { byId, CARS } from '../data/cars';
import { componentsFor } from '../data/engineering';
import { rigFor } from '../data/rigs';
import { QUALITY, savedBuild, useStore } from '../store';
import { clamp, lerp, stage } from '../lib/stage';
import { evict, hasModel, loadCar, loadShadow, loadWheels } from './assets';
import { CarRig } from './car';
import { Floor } from './Floor';
import { StudioEnv } from './studio';
import { Governor } from './governor';

// software-rendered test runs draw a few frames a second: let them keep real time
const MAX_DT = new URLSearchParams(location.search).has('debug') ? .3 : .05;
const EXPOSURE = 1.12;
const DEBUG = new URLSearchParams(location.search).has('debug');
/** Skin before internals, near before far: hidden surfaces are rejected before their shaders run. */
const FRONT_FIRST = (a: THREE.RenderItem, b: THREE.RenderItem) => a.groupOrder - b.groupOrder || a.renderOrder - b.renderOrder || a.z - b.z || a.id - b.id;
const damp = (k: number, dt: number) => 1 - Math.exp(-k * dt);

/** Two cars trade places: one pulls away past the camera, the next rolls in behind it and brakes. Metres and seconds. */
const LEAVE = { t: .72, x: 10.5 }, ARRIVE = { from: .22, t: 1.25, x: 15 };
const TRADE = ARRIVE.from + ARRIVE.t;
interface Trade { t: number; rate: number; out: CarRig; in: CarRig; x0: number; x1: number; done: () => void }

const nearby = (id: string) => { const l = CARS.filter((c) => hasModel(c.id)); const i = l.findIndex((c) => c.id === id); return [l[(i + 1) % l.length].id, l[(i - 1 + l.length) % l.length].id]; };

function Director() {
  const { gl, scene, camera, size } = useThree(); const cam = camera as THREE.PerspectiveCamera;
  const rig = useRef<CarRig | null>(null); const holder = useRef<THREE.Group>(null); const trade = useRef<Trade | null>(null);
  const env = useMemo(() => new StudioEnv(gl), [gl]); const jobs = useRef<(() => void)[]>([]);
  const live = useRef({ doors: 0, hood: 0, lights: 0, inside: 0, spin: 0, focus: 0 });
  const tmp = useMemo(() => ({ a: new THREE.Vector3(), b: new THREE.Vector3(), eye: new THREE.Vector3(), q: new THREE.Quaternion(), q2: new THREE.Quaternion(), m: new THREE.Matrix4(), c: new THREE.Color(), e: new THREE.Euler(0, 0, 0, 'YXZ'), focus: new THREE.Vector3() }), []);
  const carId = useStore((s) => s.carId), pending = useStore((s) => s.pending), config = useStore((s) => s.config), quality = useStore((s) => s.quality); const Q = QUALITY[quality]; const { lite, simple } = Q;
  const gov = useMemo(() => new Governor(), []); const hot = useRef({ until: 0, sig: [] as unknown[] });

  useEffect(() => { if (DEBUG) Object.assign(window, { __gl: gl, __scene: scene }); }, [gl, scene]);
  useEffect(() => { gl.toneMapping = THREE.ACESFilmicToneMapping; gl.toneMappingExposure = EXPOSURE; gl.setOpaqueSort(FRONT_FIRST); }, [gl]);
  useEffect(() => { scene.environment = env.build(config.studio, byId(carId).theme, Q.env); }, [scene, env, config.studio, carId, Q.env]);

  /** Everything slow about a new car happens here, spread over many frames while the current car is still on stage. */
  const prepare = useMemo(() => {
    const frame = <T,>(f: () => T) => new Promise<T>((ok, no) => { jobs.current.push(() => { try { ok(f()); } catch (e) { no(e as Error); } }); });
    const warm = new THREE.Scene(); const eye = new THREE.PerspectiveCamera(30, 1, .1, 80); eye.position.set(-6, 2, 7); eye.lookAt(0, .5, 0); eye.layers.set(30); const view = new THREE.Vector4(); const pinned = new Set<unknown>();
    return async (id: string, dead: () => boolean, on?: (p: number) => void): Promise<CarRig | null> => {
      const q = QUALITY[useStore.getState().quality]; const [src, shadow] = await Promise.all([loadCar(id, q.lite, on), loadShadow(id).catch(() => null)]); if (dead()) return null;
      const r = await frame(() => new CarRig(src, rigFor(id), q.simple)); const drop = () => { r.dispose(); return null; };
      const s = useStore.getState(); const cfg = s.carId === id ? s.config : savedBuild(id); r.configure(cfg, true); r.snap(); if (shadow) { r.ground(shadow); gl.initTexture(shadow); }
      await frame(() => env.build(cfg.studio, byId(id).theme, q.env)); if (dead()) return drop();
      await gl.compileAsync(r.root, eye, scene);
      // shaders are shared by all cars: hold on to them, or they would be rebuilt on every change
      for (const p of (gl.info.programs ?? []) as { usedTimes: number }[]) if (!pinned.has(p)) { pinned.add(p); p.usedTimes++; }
      if (dead()) return drop();
      // send the geometry to the GPU in slices, one per frame, by drawing it into a single pixel
      const list: THREE.Mesh[] = []; r.root.traverse((o) => { if ((o as THREE.Mesh).geometry) list.push(o as THREE.Mesh); }); warm.add(r.root);
      while (list.length) {
        const part: THREE.Mesh[] = []; let n = 0; while (list.length && n < 26000) { const m = list.pop() as THREE.Mesh; part.push(m); n += m.geometry.attributes.position.count; }
        await frame(() => { warm.environment = scene.environment; for (const m of part) { m.layers.enable(30); m.frustumCulled = false; } gl.getViewport(view); gl.setViewport(0, 0, 1, 1); gl.render(warm, eye); gl.setViewport(view); for (const m of part) { m.layers.disable(30); m.frustumCulled = true; } });
        if (dead()) return drop();
      }
      r.root.removeFromParent(); return r;
    };
  }, [gl, scene, env]);
  const seat = useMemo(() => (r: CarRig, id: string) => { rig.current = r; holder.current?.add(r.root); loadWheels(id).then((w) => rig.current === r && r.attachWheels(w), () => {}); }, []);

  // first car, and later the same car at another level of detail: no choreography
  useEffect(() => {
    let dead = false; const { carId: id, set } = useStore.getState(); const first = !rig.current;
    prepare(id, () => dead, first ? (p) => set({ loaded: p * .96 }) : undefined).then((r) => {
      if (!r) return; if (useStore.getState().carId !== id) { r.dispose(); return; } r.configure(useStore.getState().config, true); r.snap(); rig.current?.dispose(); seat(r, id); if (first) set({ loaded: 1 });
    }, (e) => { if (dead) return; console.error(e); if (first) set({ webgl: false, loaded: 1, ready: true }); });
    return () => { dead = true; };
  }, [prepare, seat, lite, simple]);

  // car change: the current car stays until the next one is completely ready
  useEffect(() => {
    if (!pending) return; const id = pending; let dead = false; const { set } = useStore.getState();
    if (trade.current) trade.current.rate = 2.2; // asked for another one mid-way: finish sooner
    const moved = new Promise<void>((ok) => { const t = trade.current; if (t) { const d = t.done; t.done = () => { d(); ok(); }; } else ok(); });
    Promise.all([hasModel(id) ? prepare(id, () => dead, (p) => { if (!dead) set({ wait: p }); }) : Promise.reject(new Error('model')), moved]).then(([r]) => {
      if (!r) return; if (dead || !rig.current) { r.dispose(); return; }
      const out = rig.current; const cfg = savedBuild(id); seat(r, id); stage.vyaw = stage.vpitch = 0;
      const end = () => { trade.current = null; stage.swap = 0; out.dispose(); r.root.position.x = 0; evict([id, ...nearby(id)], QUALITY[useStore.getState().quality].lite ? 5 : 4); };
      set({ carId: id, pending: null, wait: 0, config: cfg });
      if (useStore.getState().reduced || stage.pose.vis < .01) { end(); return; }
      r.root.position.x = ARRIVE.x; trade.current = { t: 0, rate: 1, out, in: r, x0: 0, x1: ARRIVE.x, done: end }; stage.swap = 1;
    }, (e) => { console.error(e); if (!dead) set({ pending: null, wait: 0 }); });
    return () => { dead = true; };
  }, [pending, prepare, seat]);
  useEffect(() => { rig.current?.configure(config, true); }, [config]);
  // idle preload of both neighbours, one after the other
  useEffect(() => { let dead = false; const t = setTimeout(() => { const [a, b] = nearby(carId); loadCar(a, lite).then(() => { if (!dead) return loadCar(b, lite); }).catch(() => {}); }, 3500); return () => { dead = true; clearTimeout(t); }; }, [carId, lite]);
  useEffect(() => { gov.reset(); }, [gov, quality, size.width, size.height]);

  useEffect(() => { stage.shot = (done) => { gl.render(scene, cam); done(gl.domElement); }; return () => { stage.shot = null; }; }, [gl, scene, cam]);

  useFrame((_, raw) => {
    const dt = Math.min(raw, MAX_DT); const s = useStore.getState(); const L = live.current; const p = stage.pose; const now = performance.now();
    const job = jobs.current.shift(); if (job) { job(); hot.current.until = Math.max(hot.current.until, now + 200); }
    const r = rig.current; if (!r) return; const seen = p.vis >= .01; const vis = seen ? 'visible' : 'hidden'; if (gl.domElement.style.visibility !== vis) gl.domElement.style.visibility = vis;
    // inertia of the user's rotation
    if (!stage.drag) { stage.yaw += stage.vyaw * dt; stage.pitch += stage.vpitch * dt; stage.vyaw *= Math.exp(-dt * 2.6); stage.vpitch *= Math.exp(-dt * 4); }
    stage.pitch = clamp(stage.pitch, -6, 38); stage.idle += dt; if (stage.idle > 5 && !Q.simple && !s.reduced && !s.interior && !s.focus && (s.section === 'hero' || s.section === 'configure')) stage.yaw += dt * 4.2 * clamp((stage.idle - 5) / 2);
    if (s.section !== 'hero' && s.section !== 'configure' && !stage.drag && s.section !== 'engineering') { stage.yaw += (Math.round(stage.yaw / 360) * 360 - stage.yaw) * damp(1.6, dt); stage.pitch *= 1 - damp(1.6, dt); }
    const go = (k: 'doors' | 'hood' | 'inside' | 'lights' | 'focus', on: number, sp: number) => { L[k] += (on - L[k]) * damp(sp, dt); if (Math.abs(on - L[k]) < .0005) L[k] = on; };
    go('doors', s.doors && !s.interior ? 1 : 0, 3); go('hood', s.hood ? 1 : 0, 3); go('lights', s.lights ? 1 : 0, 6); go('inside', s.interior ? 1 : 0, 2.6); go('focus', s.focus ? 1 : 0, 3.4);
    L.spin = (L.spin + (stage.speed / 3.6 / r.rig.tyre) * dt) % (Math.PI * 2);
    // cars trading places
    const T = trade.current;
    if (T) {
      T.t = Math.min(TRADE, T.t + dt * T.rate); const u = clamp(T.t / LEAVE.t), v = clamp((T.t - ARRIVE.from) / ARRIVE.t); const x0 = -LEAVE.x * u * u, x1 = ARRIVE.x * (1 - v) ** 4;
      T.out.spin += (T.x0 - x0) / T.out.rig.tyre; L.spin += (T.x1 - x1) / r.rig.tyre; T.x0 = x0; T.x1 = x1; T.out.root.position.x = x0; r.root.position.x = x1; T.out.root.visible = u < 1; stage.zoom *= 1 - damp(3, dt);
      stage.yaw += (Math.round(stage.yaw / 360) * 360 - stage.yaw) * damp(7, dt); stage.pitch *= 1 - damp(5, dt);
      if (T.out.root.visible) { T.out.pose(stage.explode, L.doors, L.hood, T.out.spin, 0); T.out.setLights(L.lights * (1 - u), cam.position); T.out.chase(dt); if (T.out.shadow) T.out.shadow.material.opacity = .92; }
      if (T.t >= TRADE) T.done();
    }
    if (r.shadow) { const v = p.vis * (1 - stage.explode * .55); r.shadow.material.opacity = .92 * v; r.shadow.visible = v > .01; }
    r.pose(stage.explode, L.doors, L.hood, L.spin, L.inside); gl.toneMappingExposure = EXPOSURE + L.inside * 1.3; r.setLights(L.lights * (s.ready ? 1 : 0), cam.position); r.chase(dt);
    const comps = componentsFor(s.carId); const act = s.section === 'engineering' ? comps.find((c) => c.id === (s.hover ?? s.focus)) ?? null : null;
    tmp.c.set(byId(s.carId).theme.accent); r.focus(act ? act.parts : null, !!s.focus && act?.id === s.focus, dt, tmp.c);
    (holder.current as THREE.Group).rotation.y = (1 - stage.intro) * -.7;
    // orbit pose
    const portrait = clamp(1.72 / cam.aspect, 1, 2.35); const foc = s.focus ? comps.find((c) => c.id === s.focus) : null;
    if (foc && r.anchor(foc.anchor, foc.offset, tmp.a)) tmp.focus.lerp(tmp.a, L.focus < .05 ? 1 : damp(6, dt));
    const v = foc?.view ?? { az: p.az, el: p.el, r: p.r }; const f = L.focus;
    const px = s.reduced ? 0 : stage.px, py = s.reduced ? 0 : stage.py;
    const az = THREE.MathUtils.degToRad(lerp(p.az, v.az, f) - stage.yaw + px * 3.2); const el = THREE.MathUtils.degToRad(clamp(lerp(p.el, v.el, f) + stage.pitch + py * 1.6, 1.2, 70)); const rad = lerp(p.r * portrait, v.r * Math.sqrt(portrait), f) * (1 - stage.zoom * .42) * (1 + (1 - stage.intro) * .35) * (T ? 1 + .05 * Math.sin(Math.PI * T.t / TRADE) : 1);
    tmp.b.set(lerp(p.tx, tmp.focus.x, f), lerp(p.ty, tmp.focus.y, f), lerp(0, tmp.focus.z, f));
    tmp.a.set(Math.sin(az) * Math.cos(el) * rad, Math.sin(el) * rad, Math.cos(az) * Math.cos(el) * rad).add(tmp.b);
    tmp.m.lookAt(tmp.a, tmp.b, THREE.Object3D.DEFAULT_UP); tmp.q.setFromRotationMatrix(tmp.m); const inside = L.inside * L.inside * (3 - 2 * L.inside);
    if (inside > 0) {
      // driver's eye; the path first swings to the side window, then slides in
      const c = -r.center.x; tmp.eye.set(r.rig.eye[0] + c, r.rig.eye[1], r.rig.eye[2]); tmp.e.set(THREE.MathUtils.degToRad(-13 + stage.look.pitch), THREE.MathUtils.degToRad(90 + stage.look.yaw), 0); tmp.q2.setFromEuler(tmp.e);
      const mid = tmp.focus.set(r.rig.eye[0] - .16 + c, 1.35, 2.6); const t = inside; tmp.a.multiplyScalar((1 - t) * (1 - t)).addScaledVector(mid, 2 * t * (1 - t)).addScaledVector(tmp.eye, t * t); tmp.q.slerp(tmp.q2, clamp(t * 1.15));
    }
    cam.position.copy(tmp.a); cam.quaternion.copy(tmp.q); const kick = stage.speed > 1 && !s.reduced ? stage.speed / 420 : 0; const mobile = cam.aspect < 1; const fov = lerp(p.fov + kick * 5, mobile ? 76 : 62, inside);
    if (kick) { cam.position.y += Math.sin(performance.now() * .031) * .004 * kick; }
    cam.fov = fov; cam.near = inside > .5 ? .03 : .1; cam.far = 80; const sh = (1 - inside) * (1 - f * .25); cam.setViewOffset(size.width, size.height, -(mobile ? (Math.abs(p.sx) > .5 ? p.sx : 0) : p.sx) * size.width * sh, ((mobile ? p.my : p.sy) * sh + (mobile ? .20 * inside : 0)) * size.height, size.width, size.height); cam.updateProjectionMatrix();
    scene.environmentRotation.y = (1 - stage.intro) * 2.4 + px * .12;
    if (act && r.anchor(act.anchor, act.offset, tmp.a)) { tmp.a.project(cam); stage.anchor.x = (tmp.a.x * .5 + .5) * size.width; stage.anchor.y = (-tmp.a.y * .5 + .5) * size.height; stage.anchor.on = true; } else stage.anchor.on = false;

    // draw only when something on stage has changed, and never while the canvas is off screen
    const o = cam.view; const H = hot.current;
    const sig = [r, r.wheelRev, s.config, s.quality, act, s.focus, scene.environment, stage.explode, stage.speed, L.doors, L.hood, L.lights, L.inside, L.focus, T?.t, p.vis, o?.offsetX, o?.offsetY, size.width, size.height, cam.fov, cam.position.x, cam.position.y, cam.position.z, cam.quaternion.x, cam.quaternion.y, cam.quaternion.z, gl.getPixelRatio(), scene.environmentRotation.y];
    if (sig.some((v, i) => { const w = H.sig[i]; return typeof v === 'number' && typeof w === 'number' ? Math.abs(v - w) > 1e-5 : v !== w; })) { H.until = now + 1500; H.sig = sig; }
    if (!seen || now > H.until) { gov.pause(); return; }
    const top = Math.min(Q.dpr, devicePixelRatio * (quality === 'ultra' ? 1.4 : 1), Math.sqrt((Q.mp * 1e6) / (size.width * size.height)));
    const step = gov.tick(raw * 1000, !!job || !!T || !s.ready); if (step === 'drop' && !s.picked && quality !== 'low') { s.set({ quality: quality === 'ultra' ? 'high' : quality === 'high' ? 'medium' : 'low', lite: true }); gov.reset(); }
    const ratio = Math.round(top * gov.scale * 100) / 100; if (Math.abs(ratio - gl.getPixelRatio()) > .005) { gl.setPixelRatio(ratio); H.until = now + 1500; } // not through fiber: it restores its own value whenever the page scrolls
    gl.render(scene, cam);
  }, 1);

  return (
    <>
      <group ref={holder} />
      <Floor />
    </>
  );
}

export default function Stage() {
  return (
    <Canvas className="stage" dpr={1} resize={{ scroll: false }} gl={{ antialias: true, alpha: true, powerPreference: 'high-performance', preserveDrawingBuffer: false }} camera={{ fov: 30, near: .1, far: 80, position: [-6, 2, 7] }} style={{ position: 'fixed', inset: 0, pointerEvents: 'none', zIndex: 2 }}
      onCreated={({ gl }) => { gl.domElement.addEventListener('webglcontextlost', (e) => { e.preventDefault(); useStore.getState().set({ webgl: false }); }); }}>
      <Director />
    </Canvas>
  );
}
