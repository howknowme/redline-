import { useEffect, useMemo, useRef } from 'react';
import { Canvas, useFrame, useThree } from '@react-three/fiber';
import { PerformanceMonitor } from '@react-three/drei';
import * as THREE from 'three';
import gsap from 'gsap';
import { byId, CARS } from '../data/cars';
import { componentsFor } from '../data/engineering';
import { rigFor } from '../data/rigs';
import { QUALITY, savedBuild, useStore } from '../store';
import { POSES, clamp, lerp, stage } from '../lib/stage';
import { evict, hasModel, loadCar, loadWheels } from './assets';
import { CarRig } from './car';
import { Floor } from './Floor';
import { StudioEnv } from './studio';

// software-rendered test runs draw a few frames a second: let them keep real time
const MAX_DT = new URLSearchParams(location.search).has('debug') ? .3 : .05;
const EXPOSURE = 1.12;
const damp = (k: number, dt: number) => 1 - Math.exp(-k * dt);

function Director() {
  const { gl, scene, camera, size, setDpr } = useThree(); const cam = camera as THREE.PerspectiveCamera;
  const rig = useRef<CarRig | null>(null); const holder = useRef<THREE.Group>(null);
  const env = useMemo(() => new StudioEnv(gl), [gl]);
  const live = useRef({ doors: 0, hood: 0, lights: 0, inside: 0, spin: 0, focus: 0 });
  const tmp = useMemo(() => ({ a: new THREE.Vector3(), b: new THREE.Vector3(), eye: new THREE.Vector3(), q: new THREE.Quaternion(), q2: new THREE.Quaternion(), m: new THREE.Matrix4(), c: new THREE.Color(), e: new THREE.Euler(0, 0, 0, 'YXZ'), focus: new THREE.Vector3() }), []);
  const { carId, pending, config, lite, quality } = useStore(); const Q = QUALITY[quality];

  useEffect(() => { gl.toneMapping = THREE.ACESFilmicToneMapping; gl.toneMappingExposure = EXPOSURE; }, [gl]);
  useEffect(() => { scene.environment = env.build(config.studio, byId(carId).theme, Q.env); }, [scene, env, config.studio, carId, Q.env]);

  // initial model
  useEffect(() => {
    let dead = false; const { carId: id, lite: l, set } = useStore.getState();
    loadCar(id, l, (p) => set({ loaded: p * .96 })).then((g) => {
      if (dead) return; const r = new CarRig(g, rigFor(useStore.getState().carId)); r.configure(useStore.getState().config, true); r.snap(); rig.current = r; holder.current?.add(r.root);
      gl.compile(scene, cam); set({ loaded: 1 }); loadWheels(id).then((w) => rig.current === r && r.attachWheels(w), () => {});
    }, (e) => { console.error(e); set({ webgl: false, loaded: 1, ready: true }); });
    return () => { dead = true; };
  }, [gl, scene, cam]);

  // graphics level changed: same car, other level of detail, no choreography
  const detail = useRef(lite);
  useEffect(() => {
    if (detail.current === lite) return; detail.current = lite; let dead = false; const id = useStore.getState().carId;
    loadCar(id, lite).then((g) => { if (dead || useStore.getState().carId !== id) return; rig.current?.dispose(); const r = new CarRig(g, rigFor(id)); r.configure(useStore.getState().config, true); r.snap(); rig.current = r; holder.current?.add(r.root); loadWheels(id).then((w) => rig.current === r && r.attachWheels(w), () => {}); }, () => {});
    return () => { dead = true; };
  }, [lite]);

  // car change: exit -> swap -> entrance, one continuous shot
  useEffect(() => {
    if (!pending) return; const { set } = useStore.getState(); const dir = CARS.findIndex((c) => c.id === pending) >= CARS.findIndex((c) => c.id === carId) ? 1 : -1; let dead = false;
    const ready = hasModel(pending) ? loadCar(pending, lite) : Promise.reject(new Error('model')); const out = new Promise<void>((ok) => { gsap.to(stage, { swap: dir, duration: useStore.getState().reduced ? .01 : .85, ease: 'power3.in', onComplete: () => ok() }); });
    Promise.all([ready, out]).then(([g]) => {
      if (dead) return; rig.current?.dispose(); const cfg = savedBuild(pending); const r = new CarRig(g, rigFor(pending)); r.configure(cfg, true); r.snap(); rig.current = r; holder.current?.add(r.root); stage.yaw = stage.pitch = 0; stage.swap = -dir;
      set({ carId: pending, pending: null, config: cfg }); loadWheels(pending).then((w) => rig.current === r && r.attachWheels(w), () => {});
      gsap.to(stage, { swap: 0, duration: useStore.getState().reduced ? .01 : 1.5, ease: 'expo.out' });
      const next = CARS.filter((c) => hasModel(c.id)); const n = next[(next.findIndex((c) => c.id === pending) + 1) % next.length]; evict([pending, carId, n.id]); setTimeout(() => { loadCar(n.id, lite).catch(() => {}); }, 2500);
    }, () => { if (!dead) { set({ pending: null }); gsap.to(stage, { swap: 0, duration: .8 }); } });
    return () => { dead = true; };
  }, [pending, carId, lite]);
  useEffect(() => { rig.current?.configure(config, true); }, [config]);
  // idle preload of the neighbour
  useEffect(() => { const next = CARS.filter((c) => hasModel(c.id)); if (next.length < 2) return; const t = setTimeout(() => { const n = next[(next.findIndex((c) => c.id === carId) + 1) % next.length]; loadCar(n.id, lite).catch(() => {}); }, 6000); return () => clearTimeout(t); }, [carId, lite]);

  useEffect(() => { stage.shot = (done) => { gl.render(scene, cam); done(gl.domElement); }; return () => { stage.shot = null; }; }, [gl, scene, cam]);

  useFrame((_, raw) => {
    const dt = Math.min(raw, MAX_DT); const s = useStore.getState(); const L = live.current; const r = rig.current; const p = stage.pose; if (!r) return;
    gl.domElement.style.visibility = p.vis < .01 ? 'hidden' : 'visible';
    // inertia of the user's rotation
    if (!stage.drag) { stage.yaw += stage.vyaw * dt; stage.pitch += stage.vpitch * dt; stage.vyaw *= Math.exp(-dt * 2.6); stage.vpitch *= Math.exp(-dt * 4); }
    stage.pitch = clamp(stage.pitch, -6, 38); stage.idle += dt; if (stage.idle > 5 && !s.reduced && !s.interior && !s.focus && (s.section === 'hero' || s.section === 'configure')) stage.yaw += dt * 4.2 * clamp((stage.idle - 5) / 2);
    if (s.section !== 'hero' && s.section !== 'configure' && !stage.drag && s.section !== 'engineering') { stage.yaw += (Math.round(stage.yaw / 360) * 360 - stage.yaw) * damp(1.6, dt); stage.pitch *= 1 - damp(1.6, dt); }
    const go = (k: 'doors' | 'hood' | 'inside' | 'lights' | 'focus', on: number, sp: number) => { L[k] += (on - L[k]) * damp(sp, dt); if (Math.abs(on - L[k]) < .0005) L[k] = on; };
    go('doors', s.doors && !s.interior ? 1 : 0, 3); go('hood', s.hood ? 1 : 0, 3); go('lights', s.lights ? 1 : 0, 6); go('inside', s.interior ? 1 : 0, 2.6); go('focus', s.focus ? 1 : 0, 3.4);
    L.spin += (stage.speed / 3.6 / r.rig.tyre) * dt; r.pose(stage.explode, L.doors, L.hood, L.spin, L.inside); gl.toneMappingExposure = EXPOSURE + L.inside * 1.3; r.setLights(L.lights * (s.ready ? 1 : 0), cam.position); r.chase(dt);
    const comps = componentsFor(s.carId); const act = s.section === 'engineering' ? comps.find((c) => c.id === (s.hover ?? s.focus)) ?? null : null;
    tmp.c.set(byId(s.carId).theme.accent); r.focus(act ? act.parts : null, !!s.focus && act?.id === s.focus, dt, tmp.c);
    // swap choreography
    const h = holder.current as THREE.Group; const k = stage.swap; h.position.set(-k * 11, 0, -Math.abs(k) * 2.5); h.rotation.y = k * 1.1 + (1 - stage.intro) * -.7;
    // orbit pose
    const portrait = clamp(1.72 / cam.aspect, 1, 2.35); const foc = s.focus ? comps.find((c) => c.id === s.focus) : null;
    if (foc && r.anchor(foc.anchor, foc.offset, tmp.a)) tmp.focus.lerp(tmp.a, L.focus < .05 ? 1 : damp(6, dt));
    const v = foc?.view ?? { az: p.az, el: p.el, r: p.r }; const f = L.focus;
    const px = s.reduced ? 0 : stage.px, py = s.reduced ? 0 : stage.py;
    const az = THREE.MathUtils.degToRad(lerp(p.az, v.az, f) - stage.yaw + px * 3.2); const el = THREE.MathUtils.degToRad(clamp(lerp(p.el, v.el, f) + stage.pitch + py * 1.6, 1.2, 70)); const rad = lerp(p.r * portrait, v.r * Math.sqrt(portrait), f) * (1 - stage.zoom * .42) * (1 + (1 - stage.intro) * .35);
    tmp.b.set(lerp(p.tx, tmp.focus.x, f), lerp(p.ty, tmp.focus.y, f), lerp(0, tmp.focus.z, f));
    tmp.a.set(Math.sin(az) * Math.cos(el) * rad, Math.sin(el) * rad, Math.cos(az) * Math.cos(el) * rad).add(tmp.b);
    tmp.m.lookAt(tmp.a, tmp.b, THREE.Object3D.DEFAULT_UP); tmp.q.setFromRotationMatrix(tmp.m); const inside = L.inside * L.inside * (3 - 2 * L.inside);
    if (inside > 0) {
      // driver's eye; the path first swings to the side window, then slides in
      const c = -r.center.x; tmp.eye.set(r.rig.eye[0] + c, r.rig.eye[1], r.rig.eye[2]); tmp.e.set(THREE.MathUtils.degToRad(-13 + stage.look.pitch), THREE.MathUtils.degToRad(90 + stage.look.yaw), 0); tmp.q2.setFromEuler(tmp.e);
      const mid = tmp.focus.set(r.rig.eye[0] - .16 + c, 1.35, 2.6); const t = inside; tmp.a.multiplyScalar((1 - t) * (1 - t)).addScaledVector(mid, 2 * t * (1 - t)).addScaledVector(tmp.eye, t * t); tmp.q.slerp(tmp.q2, clamp(t * 1.15));
    }
    cam.position.copy(tmp.a); cam.quaternion.copy(tmp.q); const kick = stage.speed > 1 && !s.reduced ? stage.speed / 420 : 0; const fov = lerp(p.fov + kick * 5, 62, inside) * (cam.aspect < 1 ? 1.0 : 1);
    if (kick) { cam.position.y += Math.sin(performance.now() * .031) * .004 * kick; }
    cam.fov = fov; cam.near = inside > .5 ? .03 : .1; cam.far = 80; const sh = (1 - inside) * (1 - f * .25); const mobile = cam.aspect < 1; cam.setViewOffset(size.width, size.height, -(mobile ? (Math.abs(p.sx) > .5 ? p.sx : 0) : p.sx) * size.width * sh, (p.sy + (mobile && p.sx > -.5 && p.sx < 0 ? .17 : 0)) * size.height * sh, size.width, size.height); cam.updateProjectionMatrix();
    scene.environmentRotation.y = (1 - stage.intro) * 2.4 + px * .12;
    if (act && r.anchor(act.anchor, act.offset, tmp.a)) { h.localToWorld(tmp.a.sub(h.position)); tmp.a.project(cam); stage.anchor.x = (tmp.a.x * .5 + .5) * size.width; stage.anchor.y = (-tmp.a.y * .5 + .5) * size.height; stage.anchor.on = true; } else stage.anchor.on = false;
  });

  return (
    <>
      <PerformanceMonitor flipflops={3} onChange={({ factor }) => setDpr(lerp(Math.min(.85, Q.dpr), Math.min(devicePixelRatio * (quality === 'ultra' ? 1.4 : 1), Q.dpr), factor))} />
      <group ref={holder} />
      <Floor />
    </>
  );
}

export default function Stage() {
  const Q = QUALITY[useStore((s) => s.quality)];
  void POSES;
  return (
    <Canvas className="stage" dpr={[Math.min(.85, Q.dpr), Q.dpr]} gl={{ antialias: true, alpha: true, powerPreference: 'high-performance', preserveDrawingBuffer: false }} camera={{ fov: 30, near: .1, far: 80, position: [-6, 2, 7] }} style={{ position: 'fixed', inset: 0, pointerEvents: 'none', zIndex: 2 }}
      onCreated={({ gl }) => { gl.domElement.addEventListener('webglcontextlost', (e) => { e.preventDefault(); useStore.getState().set({ webgl: false }); }); }}>
      <Director />
    </Canvas>
  );
}
