import models from './data/models.json';
import { create } from 'zustand';
import { CARS, byId } from './data/cars';

export type Finish = 'gloss' | 'matte' | 'metallic';
export type Wheel = 'y5' | 'mesh' | 'blade10';
/** Graphics level: model detail, pixel ratio, environment and mirror resolution. */
export type Quality = 'low' | 'medium' | 'high' | 'ultra';
export const QUALITY: Record<Quality, { lite: boolean; dpr: number; env: number; mirror: number; aniso: number }> = {
  low: { lite: true, dpr: 1, env: 256, mirror: 0, aniso: 1 }, medium: { lite: true, dpr: 1.5, env: 256, mirror: 512, aniso: 4 },
  high: { lite: false, dpr: 1.8, env: 512, mirror: 1024, aniso: 8 }, ultra: { lite: false, dpr: 2.5, env: 1024, mirror: 2048, aniso: 16 },
};
export type Studio = 'softbox' | 'tunnel' | 'sunset' | 'night';
export interface Config {
  color: string; finish: Finish; wheel: Wheel; rim: string; caliper: string; carbon: boolean; cabin: string; tint: number; wing: boolean; studio: Studio;
}
export type Section = 'hero' | 'engineering' | 'configure' | 'performance' | 'map' | 'collection' | 'outro';

interface State {
  carId: string; pending: string | null; loaded: number; ready: boolean; webgl: boolean; lite: boolean; quality: Quality; reduced: boolean;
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
const gl = (() => { try { const c = document.createElement('canvas'); return !!c.getContext('webgl2') && q.get('nogl') === null; } catch { return false; } })();

const weak = matchMedia('(pointer: coarse)').matches || (navigator.hardwareConcurrency ?? 8) <= 4 && innerWidth < 1100;
const level: Quality = q.get('lite') !== null ? 'low' : (q.get('q') ?? '') in QUALITY ? (q.get('q') as Quality) : saved.quality in QUALITY ? saved.quality : weak ? 'medium' : 'high';

export const useStore = create<State>((set, get) => ({
  carId: startId, pending: null, loaded: 0, ready: false, webgl: gl,
  lite: QUALITY[level].lite, quality: level,
  reduced: matchMedia('(prefers-reduced-motion: reduce)').matches,
  section: 'hero',
  config: q.get('build') ? decode(startId, q.get('build') as string) : { ...defaults(startId), ...(saved.builds?.[startId] ?? {}) },
  doors: false, hood: false, lights: true, interior: false, inspect: false, hover: null, focus: null,
  favs: saved.favs ?? [], compare: [], compareOpen: false,
  set: (p) => set(p),
  setQuality: (quality) => { write({ quality }); set({ quality, lite: QUALITY[quality].lite }); },
  setConfig: (p) => set((s) => ({ config: { ...s.config, ...p } })),
  selectCar: (id) => { if (id !== get().carId && !get().pending) set({ pending: id, focus: null, hover: null, interior: false, doors: false, hood: false }); },
  toggleFav: (id) => set((s) => { const favs = s.favs.includes(id) ? s.favs.filter((x) => x !== id) : [...s.favs, id]; write({ favs }); return { favs }; }),
  toggleCompare: (id) => set((s) => ({ compare: s.compare.includes(id) ? s.compare.filter((x) => x !== id) : [...s.compare.slice(-1), id] })),
}));

export const saveBuild = (id: string, c: Config) => write({ builds: { ...(read().builds ?? {}), [id]: c } });
export const savedBuild = (id: string): Config => ({ ...defaults(id), ...(read().builds?.[id] ?? {}) });
