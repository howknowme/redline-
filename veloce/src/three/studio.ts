import * as THREE from 'three';
import type { Studio } from '../store';
import type { Theme } from '../data/cars';

interface Panel { p: [number, number, number]; s: [number, number]; c: string; i: number }
/** Photographic light sets: long soft boxes that draw highlights along the body lines. */
const SETS: Record<Studio, (t: Theme) => { bg: string; bi: number; panels: Panel[] }> = {
  softbox: (t) => ({ bg: '#23252a', bi: .42, panels: [
    { p: [0, 7, 0], s: [2.4, 11], c: t.key, i: 4.4 }, { p: [-8, .7, 4.5], s: [7, 2.4], c: '#ffffff', i: .9 }, { p: [8, .7, 4.5], s: [7, 2.4], c: '#ffffff', i: .7 }, { p: [0, 3.0, 8.5], s: [13, 1.0], c: '#ffffff', i: 7.5 }, { p: [0, 3.0, -8.5], s: [13, 1.0], c: '#ffffff', i: 6 },
    { p: [-9, 2.4, 2], s: [5, 1.6], c: t.rim, i: 5 }, { p: [9, 3.2, -1], s: [6, 1.6], c: t.rim, i: 6 }, { p: [-6, .5, 7.5], s: [5, .18], c: '#ffffff', i: 5 }, { p: [0, 1.2, 9], s: [22, 2.6], c: t.mid, i: .55 } ] }),
  tunnel: () => ({ bg: '#08090b', bi: .3, panels: [-6, -4, -2, 0, 2, 4, 6].map((x) => ({ p: [x, 6, 0] as [number, number, number], s: [.32, 14] as [number, number], c: '#ffffff', i: 15 })).concat([{ p: [0, .4, 9], s: [20, .16], c: '#dfe9ff', i: 9 }, { p: [0, .4, -9], s: [20, .16], c: '#dfe9ff', i: 9 }]) }),
  sunset: () => ({ bg: '#3a2430', bi: .75, panels: [{ p: [-9, 1.7, 5], s: [10, 2.2], c: '#ff9a4d', i: 9 }, { p: [9, 2.6, -5], s: [10, 3], c: '#5470c8', i: 3.4 }, { p: [0, 8, 0], s: [9, 9], c: '#7a86c9', i: 1.6 }, { p: [-7, 1, 8], s: [7, .4], c: '#ffd9a8', i: 9 }] }),
  night: () => ({ bg: '#04060c', bi: .35, panels: [{ p: [0, 7, 2.4], s: [.4, 12], c: '#cfe0ff', i: 14 }, { p: [0, 7, -2.4], s: [.4, 12], c: '#cfe0ff', i: 14 }, { p: [-9, 1.2, 3], s: [4, .3], c: '#69a2ff', i: 12 }, { p: [9, 1.4, 1], s: [5, .3], c: '#ff5a4a', i: 9 }, { p: [0, 1.5, 9], s: [14, .22], c: '#9fc0ff', i: 7 }] }),
};

/** three filters the light set with 256 samples per texel: a visible freeze on integrated graphics. Soft boxes need far fewer; the mip bias makes up for it. */
const SAMPLES = 48;
function fewerSamples(pm: THREE.PMREMGenerator) {
  const g = (pm as unknown as { _cubeMapGenerator?: { render: (t: unknown, lod: number, m: THREE.ShaderMaterial) => void } })._cubeMapGenerator; if (!g?.render) return; const draw = g.render.bind(g); const full = '#define GGX_SAMPLES 256u';
  g.render = (t, lod, m) => { if (m.fragmentShader.includes(full)) { m.fragmentShader = m.fragmentShader.replace(full, `#define GGX_SAMPLES ${SAMPLES}u`); m.userData.few = true; m.needsUpdate = true; } if (m.userData.few && m.uniforms.lodBias?.value) m.uniforms.lodBias.value += .5 * Math.log2(256 / SAMPLES); draw(t, lod, m); };
}

export class StudioEnv {
  private pm: THREE.PMREMGenerator; private kept: THREE.Material[] | null = null; private cache = new Map<string, THREE.WebGLRenderTarget>();
  constructor(gl: THREE.WebGLRenderer) { this.pm = new THREE.PMREMGenerator(gl); fewerSamples(this.pm); }
  /** The last few light sets stay in memory: returning to a car costs nothing. */
  build(kind: Studio, theme: Theme, size = 256): THREE.Texture {
    const key = [kind, theme.key, theme.rim, theme.mid, theme.deep, size].join(); const hit = this.cache.get(key); if (hit) { this.cache.delete(key); this.cache.set(key, hit); return hit.texture; }
    const d = SETS[kind](theme); const s = new THREE.Scene(); const geo = new THREE.PlaneGeometry(1, 1); const mats: THREE.Material[] = [];
    const add = (o: THREE.Mesh) => { s.add(o); mats.push(o.material as THREE.Material); };
    // graded cyclorama: darker horizon, lighter ceiling
    const sky = new THREE.ShaderMaterial({ side: THREE.BackSide, uniforms: { a: { value: new THREE.Color(d.bg).multiplyScalar(d.bi * 2.4) }, b: { value: new THREE.Color(d.bg).multiplyScalar(d.bi * .5) }, f: { value: new THREE.Color(theme.deep).lerp(new THREE.Color('#0a0a0b'), .55).multiplyScalar(.6) } },
      vertexShader: 'varying vec3 v; void main(){ v = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }', fragmentShader: 'varying vec3 v; uniform vec3 a, b, f; void main(){ float y = normalize(v).y; gl_FragColor = vec4(y > 0. ? mix(b, a, smoothstep(0., .9, y)) : mix(b, f, smoothstep(0., -.25, y)), 1.); }' });
    add(new THREE.Mesh(new THREE.SphereGeometry(20, 32, 16), sky));
    for (const p of d.panels) {
      const m = new THREE.ShaderMaterial({ side: THREE.DoubleSide, transparent: true, uniforms: { c: { value: new THREE.Color(p.c).multiplyScalar(p.i) }, r: { value: new THREE.Vector2(p.s[0], p.s[1]) } },
        vertexShader: 'varying vec2 u; void main(){ u = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }',
        fragmentShader: 'varying vec2 u; uniform vec3 c; uniform vec2 r; void main(){ vec2 e = min(u, 1. - u) * r; float k = smoothstep(0., .14 * min(r.x, r.y), min(e.x, e.y)); gl_FragColor = vec4(c, k); }' });
      const o = new THREE.Mesh(geo, m); o.position.set(...p.p); o.scale.set(p.s[0], p.s[1], 1); o.lookAt(0, .5, 0); if (Math.abs(p.p[0]) < 8 && p.p[1] >= 6) { o.rotation.set(Math.PI / 2, 0, 0); if (p.s[1] > p.s[0]) { o.rotation.z = Math.PI / 2; } if (kind === 'tunnel') o.rotation.z = 0; } add(o);
    }
    const next = this.pm.fromScene(s, 0, .1, 60, { size }); this.cache.set(key, next); if (this.cache.size > 4) { const [k, rt] = this.cache.entries().next().value as [string, THREE.WebGLRenderTarget]; rt.dispose(); this.cache.delete(k); }
    if (this.kept) mats.forEach((m) => m.dispose()); else this.kept = mats; geo.dispose(); return next.texture; // the first set keeps its shaders compiled
  }
}
