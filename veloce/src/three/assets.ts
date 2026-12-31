import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import manifest from '../data/models.json';

type Entry = { glb: number; lod1: number; wheels: number };
export const MODELS = manifest as Record<string, Entry>;
export const hasModel = (id: string) => id in MODELS;

MeshoptDecoder.useWorkers?.(2); // unpack geometry off the main thread
const loader = new GLTFLoader(); loader.setMeshoptDecoder(MeshoptDecoder);
const url = (p: string) => `${import.meta.env.BASE_URL}${p}`;

/** Byte-accurate progress: known file sizes come from the build manifest. */
async function bytes(path: string, size: number, on?: (n: number) => void) {
  const res = await fetch(url(path)); if (!res.ok || !res.body) throw new Error(`${path}: ${res.status}`);
  const rd = res.body.getReader(); const out: Uint8Array[] = []; let n = 0;
  for (;;) { const { done, value } = await rd.read(); if (done) break; out.push(value); n += value.length; on?.(Math.min(1, n / size)); }
  const buf = new Uint8Array(n); let o = 0; for (const c of out) { buf.set(c, o); o += c.length; } on?.(1); return buf.buffer;
}
const parse = async (b: ArrayBuffer) => (await loader.parseAsync(b, '')).scene as THREE.Group;

const cache = new Map<string, Promise<THREE.Group>>();
export function loadCar(id: string, lite: boolean, on?: (p: number) => void) {
  const key = `${id}|${lite}`; let p = cache.get(key);
  if (!p) { const m = MODELS[id]; p = bytes(`models/${id}${lite ? '.lod1' : ''}.glb`, lite ? m.lod1 : m.glb, on).then(parse); p.catch(() => cache.delete(key)); cache.set(key, p); }
  else { cache.delete(key); cache.set(key, p); p.then(() => on?.(1), () => {}); }
  return p;
}
export function loadWheels(id: string) {
  const key = `${id}|wheels`; let p = cache.get(key);
  if (!p) { p = bytes(`models/${id}.wheels.glb`, MODELS[id].wheels).then(parse); p.catch(() => cache.delete(key)); cache.set(key, p); }
  return p;
}
/** Free the memory of the cars used longest ago; the listed ones always stay. */
export function evict(keep: string[], max = 4) {
  const ids = [...new Set([...cache.keys()].reverse().map((k) => k.split('|')[0]))]; const drop = ids.filter((id) => !keep.includes(id)).slice(Math.max(0, max - keep.length));
  for (const [k, p] of cache) if (drop.includes(k.split('|')[0])) {
    cache.delete(k); p.then((g) => g.traverse((o) => { if ((o as THREE.Mesh).isMesh) (o as THREE.Mesh).geometry.dispose(); }), () => {});
  }
}
const tl = new THREE.TextureLoader();
const shadows = new Map<string, Promise<THREE.Texture>>();
export function loadShadow(id: string) { let p = shadows.get(id); if (!p) { p = tl.loadAsync(url(`tex/${id}.shadow.webp`)); p.catch(() => shadows.delete(id)); shadows.set(id, p); } return p; }
export const img = (id: string, kind: 'card' | 'side' | 'hero') => url(`renders/${id}.${kind}.webp`);
