import models from './data/models.json';
import { create } from 'zustand';
import { CARS, byId } from './data/cars';

export type Finish = 'gloss' | 'matte' | 'metallic';
export type Wheel = 'y5' | 'mesh' | 'blade10';
/** Graphics level: model detail, pixel ratio, environment and mirror resolution. */
export type Quality = 'low' | 'medium' | 'high' | 'ultra';
/** `mp` caps the picture in megapixels, so a 4K monitor does not cost four times a laptop; `simple` drops micro-detail shaders. */
export const QUALITY: Record<Quality, { lite: boolean; simple: boolean; dpr: number; mp: number; env: number; mirror: number }> = {
  low: { lite: true, simple: true, dpr: 1, mp: .95, env: 256, mirror: 0 }, medium: { lite: true, simple: false, dpr: 1.5, mp: 2, env: 256, mirror: 512 },
  high: { lite: false, simple: false, dpr: 1.8, mp: 3.4, env: 512, mirror: 1024 }, ultra: { lite: false, simple: false, dpr: 2.5, mp: 8, env: 1024, mirror: 2048 },
};
export type Studio = 'softbox' | 'tunnel' | 'sunset' | 'night';
export interface Config {
  color: string; finish: Finish; wheel: Wheel; rim: string; caliper: string; carbon: boolean; cabin: string; tint: number; wing: boolean; studio: Studio;
}
export type Section = 'hero' | 'engineering' | 'configure' | 'performance' | 'map' | 'collection' | 'outro';

interface State {
  carId: string; /** requested car while it is being prepared */ pending: string | null; /** its download progress */ wait: number; loaded: number; ready: boolean; webgl: boolean; lite: boolean; quality: Quality; /** the visitor picked the level: never override it */ picked: boolean; reduced: boolean;
  section: Section; config: Config;
  doors: boolean; hood: boolean; lights: boolean; interior: boolean; inspect: boolean;
  hover: string | null; focus: string | null;
  favs: string[]; compare: string[]; compareOpen: boolean;
  set: (p: Partial<State>) => void;
  setConfig: (p: Partial<Config>) => void;
  setQuality: (q: Quality) => void;
  selectCar: (id: string) => void;
  toggleFav: (id: string) => void;
  toggleCompare: (id: string) => void;
}

const LS = 'veloce:v1';
const read = () => { try { return JSON.parse(localStorage.getItem(LS) ?? '{}'); } catch { return {}; } };
const write = (p: object) => { try { localStorage.setItem(LS, JSON.stringify({ ...read(), ...p })); } catch { /* storage may be blocked */ } };

export const defaults = (id: string): Config => {
  const c = byId(id);
  return { color: c.color, finish: c.metallic > .3 ? 'metallic' : 'gloss', wheel: 'y5', rim: '#8d9095', caliper: '#c8102e', carbon: false, cabin: '#16161a', tint: .35, wing: true, studio: 'softbox' };
};

const KEYS: (keyof Config)[] = ['color', 'finish', 'wheel', 'rim', 'caliper', 'carbon', 'cabin', 'tint', 'wing', 'studio'];
/** ?car=…&build=c4060c.gloss.y5… */
export const encode = (id: string, c: Config) => {
  const u = new URL(location.href); u.hash = ''; u.search = '';
  u.searchParams.set('car', id); u.searchParams.set('build', KEYS.map((k) => (typeof c[k] === 'boolean' ? (c[k] ? 1 : 0) : typeof c[k] === 'number' ? Math.round((c[k] as number) * 100) : String(c[k]).replace('#', ''))).join('.'));
  u.hash = 'configure'; return u.toString();
};
const HEX = /^[0-9a-f]{6}$/i;
const decode = (id: string, s: string): Config => {
  const d = defaults(id); const v = s.split('.'); if (v.length !== KEYS.length) return d;
  const pick = <T extends string>(x: string, o: readonly T[], f: T) => (o.includes(x as T) ? (x as T) : f);
  const hex = (x: string, f: string) => (HEX.test(x) ? `#${x}` : f);
  return { color: hex(v[0], d.color), finish: pick(v[1], ['gloss', 'matte', 'metallic'], d.finish), wheel: pick(v[2], ['y5', 'mesh', 'blade10'], d.wheel), rim: hex(v[3], d.rim), caliper: hex(v[4], d.caliper), carbon: v[5] === '1', cabin: hex(v[6], d.cabin), tint: Math.min(1, Math.max(0, (Number(v[7]) || 0) / 100)), wing: v[8] === '1', studio: pick(v[9], ['softbox', 'tunnel', 'sunset', 'night'], d.studio) };
};

const q = new URLSearchParams(location.search); const saved = read();
const startId = CARS.some((c) => c.id === q.get('car') && c.id in models) ? (q.get('car') as string) : CARS[0].id;
const gl = (() => { try { const g = document.createElement('canvas').getContext('webgl2'); if (!g || q.get('nogl') !== null) return null; const x = g.getExtension('WEBGL_debug_renderer_info'); const name = String(x ? g.getParameter(x.UNMASKED_RENDERER_WEBGL) : ''); g.getExtension('WEBGL_lose_context')?.loseContext(); return { name }; } catch { return null; } })();
/** The browser draws 3D on the processor: hardware acceleration is off or the driver is missing. */
export const SOFTWARE = !!gl && /swiftshader|llvmpipe|softpipe|software|basic render/i.test(gl.name);

const weak = matchMedia('(pointer: coarse)').matches || (navigator.hardwareConcurrency ?? 8) <= 4 && innerWidth < 1100;
const level: Quality = q.get('lite') !== null ? 'low' : (q.get('q') ?? '') in QUALITY ? (q.get('q') as Quality) : SOFTWARE ? 'low' : saved.quality in QUALITY ? saved.quality : weak ? 'medium' : 'high';

export const useStore = create<State>((set, get) => ({
  carId: startId, pending: null, wait: 0, loaded: 0, ready: false, webgl: !!gl, picked: saved.quality in QUALITY || q.get('q') !== null,
  lite: QUALITY[level].lite, quality: level,
  reduced: matchMedia('(prefers-reduced-motion: reduce)').matches,
  section: 'hero',
  config: q.get('build') ? decode(startId, q.get('build') as string) : { ...defaults(startId), ...(saved.builds?.[startId] ?? {}) },
  doors: false, hood: false, lights: true, interior: false, inspect: false, hover: null, focus: null,
  favs: saved.favs ?? [], compare: [], compareOpen: false,
  set: (p) => set(p),
  setQuality: (quality) => { write({ quality }); set({ quality, picked: true, lite: QUALITY[quality].lite }); },
  setConfig: (p) => set((s) => ({ config: { ...s.config, ...p } })),
  selectCar: (id) => { if (id === get().carId) set({ pending: null }); else if (id !== get().pending) set({ pending: id, wait: 0, focus: null, hover: null, interior: false, doors: false, hood: false }); },
  toggleFav: (id) => set((s) => { const favs = s.favs.includes(id) ? s.favs.filter((x) => x !== id) : [...s.favs, id]; write({ favs }); return { favs }; }),
  toggleCompare: (id) => set((s) => ({ compare: s.compare.includes(id) ? s.compare.filter((x) => x !== id) : [...s.compare.slice(-1), id] })),
}));

export const saveBuild = (id: string, c: Config) => write({ builds: { ...(read().builds ?? {}), [id]: c } });
export const savedBuild = (id: string): Config => ({ ...defaults(id), ...(read().builds?.[id] ?? {}) });
