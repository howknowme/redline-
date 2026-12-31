import * as THREE from 'three';

/** Per-part uniforms: baked AO strength, dimming and highlight for the component list. */
export interface PartUniforms { uAO: { value: number }; uDim: { value: number }; uHi: { value: number }; uHiColor: { value: THREE.Color } }
export const partUniforms = (): PartUniforms => ({ uAO: { value: 1 }, uDim: { value: 0 }, uHi: { value: 0 }, uHiColor: { value: new THREE.Color('#ffffff') } });

type Detail = 'none' | 'carbon' | 'grain' | 'flake' | 'suede' | 'brushed' | 'hex';
interface Def extends THREE.MeshPhysicalMaterialParameters { detail?: Detail; glass?: boolean; cabin?: boolean }
const D = (color: string, metalness: number, roughness: number, x: Def = {}): Def => ({ color, metalness, roughness, ...x });
const coat = { clearcoat: 1, clearcoatRoughness: .03 };

const DEFS: Record<string, Def> = {
  Paint: D('#c4060c', 0, .34, { ...coat, specularIntensity: .35, detail: 'flake' }),
  PaintSecond: D('#c4060c', 0, .34, { ...coat, specularIntensity: .35, detail: 'flake' }),
  Carbon: D('#0c0c0e', .25, .36, { ...coat, clearcoatRoughness: .06, detail: 'carbon' }),
  CarbonMatte: D('#0d0d0f', .2, .55, { detail: 'carbon' }),
  BlackPlastic: D('#0b0b0c', 0, .56, { envMapIntensity: .8, side: THREE.DoubleSide }),
  BlackGloss: D('#040405', 0, .14, coat),
  Underbody: D('#060606', 0, .85, { envMapIntensity: .35, side: THREE.DoubleSide }),
  Gap: D('#020202', 0, .95, { envMapIntensity: .15 }),
  Glass: D('#0a0d10', 0, .03, { glass: true, opacity: .34 }),
  GlassDark: D('#050506', 0, .04, { glass: true, opacity: .55 }),
  LampGlass: D('#dfe8f0', 0, .02, { glass: true, opacity: .05 }),
  TailGlass: D('#3a0306', 0, .06, { ...coat, glass: true, opacity: .85 }),
  Chrome: D('#d9dbdf', 1, .07), Reflector: D('#b9bec7', 1, .17), LampDark: D('#16181c', .7, .3),
  LedWhite: D('#dfe9ff', 0, .25, { emissive: '#dbe8ff', emissiveIntensity: 0 }),
  LedRed: D('#5a0206', 0, .25, { emissive: '#ff1018', emissiveIntensity: 0 }),
  LedAmber: D('#9a4304', 0, .3, { emissive: '#ff7a10', emissiveIntensity: .25 }),
  Grille: D('#0c0c0d', .35, .42, { detail: 'hex', side: THREE.DoubleSide }), HvOrange: D('#c43d00', 0, .42), CarbonDisc: D('#57585a', .1, .5, { detail: 'suede' }), RimDark: D('#26272a', .9, .30, { envMapIntensity: 1.3, side: THREE.DoubleSide }), TrimColour: D('#8a2a06', 0, .8, { detail: 'suede', cabin: true, sheen: .4, sheenRoughness: .6, sheenColor: '#7a3a18' }),
  GrilleBar: D('#c4c7cc', 1, .24, { envMapIntensity: 1.9 }),
  Rim: D('#8d9095', 1, .27, { envMapIntensity: 1.7 }), RimLip: D('#c0c2c6', 1, .16),
  Steel: D('#77797c', 1, .34, { detail: 'brushed' }), Disc: D('#5a5b5e', .9, .40, { detail: 'brushed' }), Aluminium: D('#a3a6aa', 1, .38), CastMetal: D('#5d6064', 1, .56, { detail: 'suede' }),
  Titanium: D('#75695d', 1, .32), ExhaustHot: D('#5d4a40', 1, .38), Caliper: D('#c8102e', 0, .3, coat),
  Rubber: D('#161617', 0, .80, { envMapIntensity: .8, detail: 'suede' }),
  Leather: D('#16161a', 0, .52, { detail: 'grain', cabin: true }), Alcantara: D('#19191c', 0, .96, { detail: 'suede', cabin: true, sheen: .5, sheenRoughness: .6, sheenColor: '#55555c' }),
  Stitch: D('#a5121c', 0, .7, { cabin: true }), Screen: D('#05070a', 0, .1, { emissive: '#ffffff', emissiveIntensity: .8 }),
  // second-generation cars: castings, plating, hoses, trim, printed instruments
  CastIron: D('#5e5a56', .85, .60, { detail: 'suede' }), CastAlu: D('#a9abad', 1, .48, { detail: 'suede' }), CamCover: D('#7c7e82', .75, .42, { detail: 'suede' }), Zinc: D('#c6c0b2', 1, .33), HeatShield: D('#bcbab6', 1, .42, { detail: 'suede' }),
  BlackSatin: D('#0e0e0f', 0, .42, { detail: 'grain', envMapIntensity: .7, side: THREE.DoubleSide }), Hose: D('#0c0c0d', 0, .50), Loom: D('#0a0a0b', 0, .56), Injector: D('#9f5d3a', 0, .4), FilterWhite: D('#d8d8d6', 0, .32, { clearcoat: .6 }), TankWhite: D('#cfcfc6', 0, .42), BatteryTop: D('#c2c4c8', 0, .45),
  BodyShade: D('#081c5a', .15, .38, { clearcoat: .6, clearcoatRoughness: .12, side: THREE.DoubleSide }), RubberMark: D('#2c2c2e', 0, .62), Frit: D('#050506', 0, .22), Seal: D('#0d0d0e', 0, .62), Mirror: D('#eef0f2', 1, .02), PlateWhite: D('#dcdcd8', 0, .38), PlateInk: D('#0c3020', 0, .42),
  Lens: D('#e8eef4', 0, .02, { glass: true, opacity: .05 }), LampAtlas: D('#ffffff', 0, .24, { ...coat, emissive: '#ffffff', emissiveIntensity: .08 }),
  LeatherSoft: D('#161617', 0, .58, { detail: 'grain', cabin: true }), LeatherWheel: D('#131314', 0, .46, { detail: 'grain', cabin: true }), SeatCloth: D('#222225', 0, .92, { detail: 'suede', cabin: true, sheen: .35, sheenRoughness: .6, sheenColor: '#4a4a50' }), Carpet: D('#17171a', 0, 1, { detail: 'suede', cabin: true }), Felt: D('#1c1c1e', 0, .96, { detail: 'suede' }),
  Headliner: D('#8b8a86', 0, .95, { detail: 'suede', cabin: true }), Belt: D('#1a1a1b', 0, .7, { cabin: true }), StitchGrey: D('#5a5a5e', 0, .7, { cabin: true }), GaugeFace: D('#080809', 0, .55, { cabin: true }),
  GaugeWhite: D('#e6e6e2', 0, .5, { emissive: '#fff6e0', emissiveIntensity: .3 }), GaugeRed: D('#e0301a', 0, .5, { emissive: '#ff3010', emissiveIntensity: .6 }), LcdAmber: D('#5a3000', 0, .2, { emissive: '#ffa033', emissiveIntensity: .6 }), LcdGreen: D('#003a28', 0, .2, { emissive: '#48f0b0', emissiveIntensity: .4 }),
  Mesh: D('#0c0c0d', .6, .45), Red: D('#a00812', 0, .45), Yellow: D('#d9a514', 0, .5), Gold: D('#c79a4a', 1, .3), White: D('#d8d8d8', 0, .4), Spring: D('#b01016', 0, .35, coat),
};

const DETAIL: Record<Detail, string> = {
  none: '',
  carbon: `{ vec3 q = vDet * 170.; vec2 w = an.x > an.y && an.x > an.z ? q.yz : an.y > an.z ? q.xz : q.xy;
    float fw = max(fwidth(w.x), fwidth(w.y)); float k = 1. - smoothstep(.25, .9, fw);
    vec2 c = floor(w), f = fract(w) - .5; float warp = step(mod(c.x + c.y + 4000., 4.), 1.5);
    float bump = warp > .5 ? f.x : f.y; weave = vec2(warp > .5 ? bump : 0., warp > .5 ? 0. : bump) * k;
    diffuseColor.rgb *= mix(1.6, mix(.55, 2.9, warp) * (1. - 1.1 * bump * bump * 2.), k); }`,
  grain: `{ vec3 q = vDet * 820.; float fw = fwidth(q.x) + fwidth(q.y) + fwidth(q.z); float k = 1. - smoothstep(.5, 2.2, fw); weave = (vec2(vn(q), vn(q + 19.)) - .5) * .30 * k; }`,
  suede: `{ vec3 q = vDet * 1100.; float fw = fwidth(q.x) + fwidth(q.y) + fwidth(q.z); float k = 1. - smoothstep(.5, 2., fw); weave = (vec2(vn(q), vn(q + 31.)) - .5) * .26 * k; }`,
  flake: `{ vec3 q = vDet * 1500.; float fw = fwidth(q.x) + fwidth(q.y) + fwidth(q.z); float k = uFlake * (1. - smoothstep(1., 5., fw)); weave = (vec2(h3(floor(q)), h3(floor(q) + 7.)) - .5) * .42 * k; }`,
  hex: `{ vec2 q = (an.z >= an.x && an.z >= an.y ? vDet.xy : an.y > an.x ? vDet.xz : vDet.zy) / vec2(.0115, .019919); float fw = max(fwidth(q.x), fwidth(q.y)); float e = 1.;
    for (int i = 0; i < 2; i++) { vec2 p = abs(fract(q + float(i) * .5) - .5); p.y *= 1.7320508; e = min(e, max(p.x, p.x * .5 + p.y * .8660254)); }
    float open = 1. - smoothstep(.415 - fw * .7, .415 + fw * .7, e); if (open > .5 && fw < .55) discard; diffuseColor.rgb *= 1. - .6 * smoothstep(.3, .9, fw); }`,
  brushed: `{ vec3 q = vDet * vec3(60., 900., 60.); float fw = fwidth(q.y); weave = vec2(vn(q) - .5, 0.) * .10 * (1. - smoothstep(.6, 2., fw)); }`,
};

/** Lacquer: pigment deepens towards grazing angles, the clear coat keeps a faint orange peel close up. */
const DEEP = 'float fz = 1. - abs(dot(normal, normalize(vViewPosition))); diffuseColor.rgb *= mix(1.12, .38, fz * fz);';
const PEEL = `#include <clearcoat_normal_fragment_maps>
  { vec3 op = vDet * 190.; float ow = fwidth(op.x) + fwidth(op.y) + fwidth(op.z); float ok = .006 * (1. - smoothstep(.6, 2.4, ow)); vec3 cx = normalize(cross(clearcoatNormal, vec3(.31, .93, .17))); clearcoatNormal = normalize(clearcoatNormal + cx * (vn(op) - .5) * ok + cross(clearcoatNormal, cx) * (vn(op + 23.) - .5) * ok); }`;

/** Glass-like surfaces mirror the studio and take no baked occlusion. */
const CLEAR = new Set(['Mirror', 'Glass']);
export type CarMaterial = THREE.MeshPhysicalMaterial & { userData: { kind: string; flake: { value: number } } };

/** `simple` keeps shape and colour but skips procedural noise, sheen and the second reflection of a clear coat. */
export function makeMaterial(name: string, u: PartUniforms, simple = false): CarMaterial {
  const { detail: full = 'none', glass, cabin, ...def } = DEFS[name] ?? D('#888888', 0, .5); const lacquer = full === 'flake'; const detail: Detail = simple && full !== 'carbon' && full !== 'hex' ? 'none' : full;
  if (simple) { delete def.sheen; delete def.sheenRoughness; delete def.sheenColor; delete def.clearcoat; delete def.clearcoatRoughness; delete def.specularIntensity; }
  const m = new THREE.MeshPhysicalMaterial(def) as CarMaterial; m.name = name;
  if (glass) { m.transparent = true; m.depthWrite = false; m.side = THREE.FrontSide; }
  if (cabin) { m.envMapIntensity = .55; m.side = THREE.DoubleSide; }
  const flake = { value: .25 }; m.userData = { kind: name, flake };
  m.onBeforeCompile = (s) => {
    Object.assign(s.uniforms, u, { uFlake: flake }, CLEAR.has(name) ? { uAO: { value: 0 } } : {});
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute vec3 aAo; varying float vAo; varying vec3 vDet; varying vec3 vObjN;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvAo = aAo.r; vDet = position * length(modelMatrix[0].xyz); vObjN = normal;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>
      varying float vAo; varying vec3 vDet; varying vec3 vObjN; uniform float uAO, uDim, uHi, uFlake; uniform vec3 uHiColor; vec2 weave = vec2(0.);
      float h3(vec3 p) { p = fract(p * .1031); p += dot(p, p.zyx + 31.32); return fract((p.x + p.y) * p.z); }
      float vn(vec3 p) { vec3 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f); return mix(mix(mix(h3(i), h3(i + vec3(1,0,0)), f.x), mix(h3(i + vec3(0,1,0)), h3(i + vec3(1,1,0)), f.x), f.y), mix(mix(h3(i + vec3(0,0,1)), h3(i + vec3(1,0,1)), f.x), mix(h3(i + vec3(0,1,1)), h3(i + vec3(1,1,1)), f.x), f.y), f.z); }`)
      .replace('#include <color_fragment>', `#include <color_fragment>\n vec3 an = abs(vObjN);\n ${DETAIL[detail]}`)
      .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>\n { vec3 tx = normalize(cross(normal, vec3(.31, .93, .17))); vec3 ty = cross(normal, tx); normal = normalize(normal + tx * weave.x + ty * weave.y); ${lacquer ? DEEP : ''} }`)
      .replace('#include <clearcoat_normal_fragment_maps>', detail === 'flake' ? PEEL : '#include <clearcoat_normal_fragment_maps>')
      .replace('#include <aomap_fragment>', `#include <aomap_fragment>
        float ao = mix(1., vAo, uAO); float aos = mix(1., smoothstep(0., .75, vAo), uAO);
        reflectedLight.indirectDiffuse *= ao; reflectedLight.indirectSpecular *= aos; reflectedLight.directDiffuse *= mix(1., ao, .7); reflectedLight.directSpecular *= aos;
        #ifdef USE_CLEARCOAT
          clearcoatSpecularIndirect *= aos; clearcoatSpecularDirect *= aos;
        #endif`)
      .replace('#include <opaque_fragment>', `${glass ? 'float spk = max(max(outgoingLight.r, outgoingLight.g), outgoingLight.b); diffuseColor.a = clamp(diffuseColor.a + spk * .9, 0., 1.);' : ''}
        #include <opaque_fragment>
        gl_FragColor.rgb = mix(gl_FragColor.rgb, vec3(dot(gl_FragColor.rgb, vec3(.3, .6, .1))) * .16, uDim * .94);
        gl_FragColor.rgb += uHiColor * uHi * (.012 + .30 * pow(1. - abs(dot(normalize(normal), normalize(vViewPosition))), 3.));`);
  };
  m.customProgramCacheKey = () => `veloce-${detail}-${glass ? 1 : 0}-${lacquer ? 1 : 0}`;
  return m;
}

/** Infotainment graphics drawn once into a canvas texture. */
let screenTex: THREE.CanvasTexture | null = null;
export function screenTexture() {
  if (screenTex) return screenTex;
  const c = document.createElement('canvas'); c.width = 512; c.height = 256; const g = c.getContext('2d') as CanvasRenderingContext2D;
  const bg = g.createLinearGradient(0, 0, 512, 256); bg.addColorStop(0, '#0a1018'); bg.addColorStop(1, '#141c28'); g.fillStyle = bg; g.fillRect(0, 0, 512, 256);
  g.strokeStyle = '#29405c'; g.lineWidth = 1; for (let i = 0; i < 16; i++) { g.beginPath(); g.moveTo(0, i * 22); g.bezierCurveTo(160, i * 22 - 40, 300, i * 22 + 50, 512, i * 18); g.stroke(); }
  g.strokeStyle = '#ff4a3a'; g.lineWidth = 5; g.beginPath(); g.moveTo(40, 220); g.bezierCurveTo(140, 130, 210, 210, 300, 120); g.bezierCurveTo(350, 70, 420, 110, 470, 40); g.stroke();
  g.fillStyle = '#fff'; g.font = '600 26px sans-serif'; g.fillText('VELOCE', 24, 42); g.font = '400 15px sans-serif'; g.fillStyle = '#9fb4cc'; g.fillText('TRACK  ·  20 832 m', 24, 66);
  screenTex = new THREE.CanvasTexture(c); screenTex.colorSpace = THREE.SRGBColorSpace; screenTex.flipY = true; return screenTex;
}
