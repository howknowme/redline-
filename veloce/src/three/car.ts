import * as THREE from 'three';
import type { Moves } from '../data/engineering';
import { SLOTS, type Rig } from '../data/rigs';
import type { Config } from '../store';
import { makeMaterial, partUniforms, screenTexture, type CarMaterial, type PartUniforms } from './materials';

interface Part { name: string; node: THREE.Object3D; home: THREE.Vector3; u: PartUniforms; dim: number; hi: number; mats: CarMaterial[]; ghost: boolean }

const V = new THREE.Vector3(); const Q = new THREE.Quaternion(); const E = new THREE.Euler(); const B = new THREE.Box3();
const CABIN = new Set(['Interior', 'Steering_Wheel', 'Dashboard', 'Seats']);
const BAY = new Set(['Hood', 'Trunk', 'Engine', 'Cooling', 'Ancillaries', 'Chassis']); // lit by the opened lids, baked with them closed
const SPIN = /^(Tyre|Rim|Disc)_/;
/** Outer skin: drawn first so the GPU can skip everything hidden behind it, and the only thing the floor mirrors. */
const SKIN = /^(Body|Door_|Hood|Trunk|Fenders|FrontBumper|RearBumper|RearWing|Headlights|Taillights|Tyre_|Rim_|Decals)/;
export const SKIN_LAYER = 1;
const ease = (x: number) => { const t = Math.min(1, Math.max(0, x)); return t * t * t * (t * (t * 6 - 15) + 10); };

/** Runtime wrapper around one GLB: named parts, material registry, exploded view, doors, lights, configuration. */
export class CarRig {
  root = new THREE.Group(); parts = new Map<string, Part>(); mats = new Map<string, CarMaterial[]>();
  glow: THREE.Sprite[] = []; beams: THREE.Mesh[] = []; spin = 0; lights = 0; private wheels: THREE.Group | null = null; private wheel = 'y5';
  center = new THREE.Vector3(); private rims: Record<string, THREE.Object3D[]> = {};
  private from = new Map<CarMaterial, THREE.Color>(); private paint = new THREE.Color(); private carbon = 0; private two: THREE.Color | null = null; private target = { color: new THREE.Color(), rough: .34, metal: 0, coat: 1, coatR: .03, flake: .25, carbon: 0 };

  moves: Moves; /** grows when the wheels are rebuilt */ wheelRev = 0; shadow: THREE.Mesh<THREE.PlaneGeometry, THREE.MeshBasicMaterial> | null = null;

  constructor(src: THREE.Group, public rig: Rig, private simple = false) {
    if (rig.second) this.two = new THREE.Color(rig.second);
    this.moves = rig.moves;
    const g = src.clone(true); this.root.add(g);
    const box = new THREE.Box3().setFromObject(g); this.center.set((box.min.x + box.max.x) / 2, 0, 0); g.position.x = -this.center.x;
    const named = new Set<THREE.Object3D>();
    g.traverse((o) => { if (o.name && !(o as THREE.Mesh).isMesh && this.known(o.name)) named.add(o); if ((o as THREE.Mesh).isMesh && this.known(o.name) && !(o.parent && this.known(o.parent.name))) named.add(o); });
    for (const o of named) {
      const u = partUniforms(); const p: Part = { name: o.name, node: o, home: o.position.clone(), u, dim: 0, hi: 0, mats: [], ghost: false }; this.parts.set(o.name, p);
      const local = new Map<string, CarMaterial>(); this.dress(o, u, local, SKIN.test(o.name)); p.mats = [...local.values()];
    }
    this.lamps();
  }
  private known(n: string) { return n in this.moves || ['Chassis', 'Suspension', 'Decals'].includes(n); }

  private dress(o: THREE.Object3D, u: PartUniforms, local: Map<string, CarMaterial>, skin: boolean) {
    o.traverse((c) => {
      const m = c as THREE.Mesh; if (!m.isMesh) return;
      const name = (m.material as THREE.Material).name; let mt = local.get(name);
      if (!mt) { mt = makeMaterial(name, u, this.simple); const tex = (m.material as THREE.MeshStandardMaterial).map; if (tex) { mt.map = mt.emissiveMap = tex; tex.anisotropy = 8; } local.set(name, mt); this.mats.set(name, [...(this.mats.get(name) ?? []), mt]); }
      m.material = mt; const geo = m.geometry;
      if (!geo.getAttribute('aAo')) {
        const col = geo.getAttribute('color'); if (col) { geo.setAttribute('aAo', col); geo.deleteAttribute('color'); }
        else geo.setAttribute('aAo', new THREE.BufferAttribute(new Uint8Array(geo.attributes.position.count * 3).fill(255), 3, true));
      }
      if (name === 'Screen') this.screen(m, mt);
      m.frustumCulled = true; m.renderOrder = mt.transparent ? (name === 'LampGlass' || name === 'GlassDark' ? 4 : 3) : skin ? 0 : 1; if (skin) m.layers.enable(SKIN_LAYER);
    });
  }

  private screen(m: THREE.Mesh, mt: CarMaterial) {
    const p = m.geometry.attributes.position; const uv = new Float32Array(p.count * 2); m.geometry.computeBoundingBox(); const b = m.geometry.boundingBox as THREE.Box3; const s = b.getSize(V.clone());
    for (let i = 0; i < p.count; i++) { uv[i * 2] = 1 - (p.getZ(i) - b.min.z) / s.z; uv[i * 2 + 1] = (p.getY(i) - b.min.y) / s.y; }
    m.geometry.setAttribute('uv', new THREE.BufferAttribute(uv, 2)); mt.emissiveMap = screenTexture(); mt.side = THREE.DoubleSide;
  }

  /** Halo sprites + light cones: a selective glow that keeps the canvas transparent over the giant type. */
  private lamps() {
    const c = document.createElement('canvas'); c.width = c.height = 128; const g = c.getContext('2d') as CanvasRenderingContext2D; const r = g.createRadialGradient(64, 64, 0, 64, 64, 64);
    r.addColorStop(0, 'rgba(255,255,255,1)'); r.addColorStop(.12, 'rgba(255,255,255,.55)'); r.addColorStop(.4, 'rgba(255,255,255,.12)'); r.addColorStop(1, 'rgba(255,255,255,0)'); g.fillStyle = r; g.fillRect(0, 0, 128, 128);
    const tex = new THREE.CanvasTexture(c);
    const add = (part: string, color: string, size: number, front: boolean) => {
      const p = this.parts.get(part); if (!p) return; this.root.updateMatrixWorld(true);
      // centroid of the emitting faces on the left side; the right lamp mirrors it
      const c0 = new THREE.Vector3(); let n = 0; p.node.traverse((o) => { const m = o as THREE.Mesh; if (!m.isMesh || !p.mats.some((x) => x === m.material && x.name === (front ? 'LedWhite' : 'LedRed'))) return; const a = m.geometry.attributes.position; for (let i = 0; i < a.count; i += 2) { V.fromBufferAttribute(a, i).applyMatrix4(m.matrixWorld); if (V.z > (front ? .1 : .42) && (!front || V.y > .55)) { c0.add(V); n++; } } });
      if (!n) B.setFromObject(p.node).getCenter(c0).setZ(.65); else c0.divideScalar(n);
      for (const s of [1, -1]) {
        const sp = new THREE.Sprite(new THREE.SpriteMaterial({ map: tex, color, blending: THREE.AdditiveBlending, depthWrite: false, transparent: true, opacity: 0, toneMapped: false, depthTest: false }));
        sp.position.set(c0.x + (front ? -.10 : .06), c0.y + .02, s * c0.z); sp.scale.setScalar(size); sp.renderOrder = 6; sp.userData.front = front; p.node.parent?.add(sp); sp.position.x += this.center.x; this.glow.push(sp);
      }
    };
    add('Headlights', '#dfeaff', 1.15, true); add('Taillights', '#ff1a1a', .9, false);
  }

  setLights(on: number, view: THREE.Vector3) {
    this.lights = on; const f = 1 - Math.min(1, this.explodeT * 4); const facing = -view.x / Math.max(.01, view.length());
    for (const m of this.mats.get('LedWhite') ?? []) m.emissiveIntensity = on * 5.5; for (const m of this.mats.get('LampAtlas') ?? []) m.emissiveIntensity = .06 + on * .55; for (const m of this.mats.get('LedRed') ?? []) m.emissiveIntensity = .15 + on * 2.6;
    for (const s of this.glow) { const v = s.userData.front ? facing : -facing; const near = Math.sign(s.position.z) === Math.sign(view.z) ? 1 : Math.min(1, Math.max(0, v * 3 - 1.2)); s.material.opacity = on * f * near * Math.min(1, Math.max(0, v * 1.7)) * (s.userData.front ? .85 : .5); s.visible = s.material.opacity > .01; }
  }

  private explodeT = 0;
  /** Every part flies along its own vector inside its own time window; doors and hood keep their hinges. */
  pose(explode: number, doors: number, hood: number, spin: number, inside = 0) {
    this.explodeT = explode;
    for (const p of this.parts.values()) {
      const m = this.moves[p.name]; const k = m ? ease((explode - m.a) / (m.b - m.a)) : 0; p.node.position.copy(p.home); E.set(0, 0, 0);
      if (m) { p.node.position.add(V.set(m.t[0] * k, m.t[1] * k, m.t[2] * k)); if (m.r) E.set(m.r[0] * k, m.r[1] * k, m.r[2] * k); }
      if (doors > 0 && p.name.startsWith('Door_')) { const s = p.name === 'Door_Left' ? 1 : -1; E.y -= s * 1.12 * doors * (1 - k); E.x -= s * .05 * doors * (1 - k); }
      if (hood > 0 && p.name === 'Hood') E.z -= .92 * hood * (1 - k);
      if (hood > 0 && p.name === 'Trunk') { E.z += .72 * hood * (1 - k); }
      if (hood > 0 && p.name === 'RearWing') { const t = this.parts.get('Trunk'); if (t) { const a = .72 * hood * (1 - k); V.copy(p.home).sub(t.home).applyAxisAngle(AXZ, a); p.node.position.add(V.add(t.home).sub(p.home)); E.z += a; } }
      if (SPIN.test(p.name)) E.z += spin;
      p.node.quaternion.setFromEuler(E); p.u.uAO.value = (p.name.startsWith('Rim_') ? .45 : 1) * (1 - .8 * Math.max(k, explode * .85, CABIN.has(p.name) ? doors * .5 : 0, BAY.has(p.name) ? hood * .9 : 0, inside * .9));
    }
  }

  focus(active: string[] | null, ghost: boolean, dt: number, accent: THREE.Color) {
    const a = 1 - Math.exp(-dt * 7);
    for (const p of this.parts.values()) { const on = !active || active.includes(p.name); p.dim += ((on ? 0 : 1) - p.dim) * a; p.hi += ((active && on ? 1 : 0) - p.hi) * a; this.fade(p, ghost && !on); p.u.uDim.value = p.dim; p.u.uHi.value = p.hi; p.u.uHiColor.value.copy(accent); }
  }

  /** Selected component: everything else turns into a faint x-ray so nothing blocks the camera. */
  private fade(p: Part, on: boolean) {
    if (p.ghost !== on) { p.ghost = on; for (const m of p.mats) { m.userData.solid ??= { t: m.transparent, d: m.depthWrite, o: m.opacity }; if (on) { m.transparent = true; m.depthWrite = false; m.needsUpdate = true; } } }
    for (const m of p.mats) { const s = m.userData.solid as { t: boolean; d: boolean; o: number } | undefined; if (!s) continue; if (on) m.opacity += (.045 - m.opacity) * .14; else if (!s.t && m.transparent) { m.opacity += (1 - m.opacity) * .16; if (m.opacity > .985) { m.opacity = 1; m.transparent = false; m.depthWrite = s.d; m.needsUpdate = true; } } else if (s.t && m.name !== 'Glass') { m.opacity += (s.o - m.opacity) * .16; m.depthWrite = s.d; } }
  }

  /** Immediate parts of the configuration; colours are chased in `chase`. */
  configure(c: Config, second: boolean) {
    const t = this.target; t.color.set(c.color); t.rough = c.finish === 'matte' ? .56 : c.finish === 'metallic' ? .30 : .36; t.metal = c.finish === 'metallic' ? .42 : 0; t.coat = c.finish === 'matte' ? .18 : 1; t.coatR = c.finish === 'matte' ? .5 : .03; t.flake = c.finish === 'metallic' ? 1 : c.finish === 'matte' ? .15 : .12; t.carbon = c.carbon ? 1 : 0;
    if (this.simple) { t.rough = c.finish === 'matte' ? .5 : .08; t.metal *= .4; t.coat = 0; } // one glossy layer instead of two
    const set = (n: string, f: (m: CarMaterial) => void) => { for (const m of this.mats.get(n) ?? []) f(m); };
    const under = new THREE.Color(c.color).multiplyScalar(.42); set('BodyShade', (m) => this.from.set(m, under)); const cab = new THREE.Color(c.cabin); set('Leather', (m) => this.from.set(m, cab)); set('Rim', (m) => this.from.set(m, new THREE.Color(c.rim))); set('RimDark', (m) => this.from.set(m, new THREE.Color(c.rim === '#8d9095' ? '#26272a' : c.rim))); set('Caliper', (m) => this.from.set(m, new THREE.Color(c.caliper)));
    set('Glass', (m) => { m.userData.tint = .10 + c.tint * .72; });
    const w = this.parts.get('RearWing'); if (w && second) w.node.visible = c.wing;
    if (c.wheel !== this.wheel) { this.wheel = c.wheel; this.applyWheel(); }
  }
  attachWheels(g: THREE.Group) { this.wheels = g; this.applyWheel(); }
  private applyWheel() {
    if (!this.wheels) return; this.wheelRev++;
    for (const id of ['FL', 'FR', 'RL', 'RR']) {
      const p = this.parts.get(`Rim_${id}`); if (!p) continue;
      for (const o of this.rims[id] ?? []) o.removeFromParent(); this.rims[id] = [];
      const slot = SLOTS.indexOf(this.wheel as typeof SLOTS[number]); const base = slot <= 0; const style = this.rig.wheels[Math.max(0, slot)][0]; for (const c of p.node.children) c.visible = base; if ((p.node as THREE.Mesh).isMesh) (p.node as THREE.Mesh).visible = base;
      if (base) continue;
      const src = this.wheels.getObjectByName(`${style}_${id[0]}`); if (!src) continue;
      const o = src.clone(true); o.position.set(0, 0, 0); if (id[1] === 'L') o.rotation.y = Math.PI; const h = new THREE.Group(); h.add(o); this.dress(h, p.u, new Map(), true); p.node.add(h); this.rims[id].push(h);
    }
    for (const m of this.mats.get('Rim') ?? []) if (!this.from.has(m)) { const f = this.mats.get('Rim')?.[0]; if (f) { this.from.set(m, (this.from.get(f) ?? f.color).clone()); m.color.copy(f.color); } }
  }
  /** Smoothly move every material towards the configured state. */
  chase(dt: number) {
    const a = 1 - Math.exp(-dt * 4.5); const t = this.target; this.paint.lerp(t.color, a); this.carbon += (t.carbon - this.carbon) * a;
    for (const n of ['Paint', 'PaintSecond'] as const) for (const m of this.mats.get(n) ?? []) {
      const k = n === 'PaintSecond' ? this.carbon : 0; m.color.lerp(k > .5 ? CARBON : n === 'PaintSecond' && this.two ? this.two : t.color, a); m.roughness += (t.rough - m.roughness) * a; m.metalness += (t.metal - m.metalness) * a; m.clearcoat += (t.coat - m.clearcoat) * a; m.clearcoatRoughness += (t.coatR - m.clearcoatRoughness) * a; m.userData.flake.value += (t.flake - m.userData.flake.value) * a;
    }
    for (const [m, c] of this.from) m.color.lerp(c, a);
    for (const m of this.mats.get('Glass') ?? []) if (!this.parts.get('Body')?.ghost) m.opacity += ((m.userData.tint ?? .35) - m.opacity) * a;
  }
  snap() { this.chase(10); }
  /** Baked contact shadow travels with its car. */
  ground(map: THREE.Texture) { const s = new THREE.Mesh(new THREE.PlaneGeometry(7, 4), new THREE.MeshBasicMaterial({ map, transparent: true, depthWrite: false, color: '#000', toneMapped: false })); s.rotation.x = -Math.PI / 2; s.position.y = .004; s.renderOrder = -1; this.root.add(s); this.shadow = s; }
  anchor(name: string, off: [number, number, number] | undefined, out: THREE.Vector3) {
    const p = this.parts.get(name); if (!p) return false; B.setFromObject(p.node); B.getCenter(out); if (off) out.add(V.set(off[0], off[1], off[2])); return true;
  }
  dispose() { for (const l of this.mats.values()) for (const m of l) m.dispose(); for (const s of this.glow) s.material.dispose(); this.glow[0]?.material.map?.dispose(); this.shadow?.geometry.dispose(); this.shadow?.material.dispose(); this.root.removeFromParent(); void Q; }
}
const AXZ = new THREE.Vector3(0, 0, 1); const CARBON = new THREE.Color('#0b0b0d');
