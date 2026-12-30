import Lenis from 'lenis';
import gsap from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';
import { POSES, accel, clamp, mixPose, smooth, stage, type Pose } from './stage';
import { useStore, type Section } from '../store';
import { byId } from '../data/cars';

gsap.registerPlugin(ScrollTrigger);
let lenis: Lenis | null = null;
const $ = (id: string) => document.getElementById(id) as HTMLElement;
type Range = { top: number; end: number; h: number };
let R: Record<Section, Range> | null = null; let keys: { y: number; p: Pose }[] = [];
export const ORDER: Section[] = ['hero', 'engineering', 'configure', 'performance', 'map', 'collection', 'outro'];

function measure() {
  const vh = innerHeight; const r = {} as Record<Section, Range>;
  for (const id of ORDER) { const e = $(id); if (!e) return; const top = e.getBoundingClientRect().top + scrollY; r[id] = { top, h: e.offsetHeight, end: top + Math.max(0, e.offsetHeight - vh) }; }
  // portrait: the car sits in the gap between the big word and the text block
  const l = document.querySelector<HTMLElement>('.hero-l'); if (l) POSES.hero.my = .5 - (vh * .29 + l.offsetTop) / 2 / vh;
  R = r; const e = r.engineering, at = (k: number) => e.top + (e.end - e.top) * k;
  keys = [
    { y: 0, p: POSES.hero }, { y: vh * .08, p: POSES.hero }, { y: e.top, p: POSES.engIn }, { y: at(.45), p: POSES.engMid }, { y: at(.95), p: POSES.engOut },
    { y: r.configure.top, p: POSES.configure }, { y: r.configure.end, p: POSES.configure }, { y: r.performance.top, p: POSES.perfIn }, { y: r.performance.end, p: POSES.perfOut },
    { y: r.map.top - vh * .15, p: POSES.gone }, { y: r.outro.top - vh * .8, p: { ...POSES.gone, az: 205, sx: .95 } }, { y: r.outro.top, p: POSES.outro },
  ];
}
function update(y: number) {
  if (!R) return; const hero = document.querySelector<HTMLElement>('.hero-in');
  // portrait: the hero text stays in place and dissolves, so it never slides over the car
  if (hero) { const o = innerWidth < 900 ? 1 - smooth((y / innerHeight - .10) / .24) : 1; hero.style.opacity = o < 1 ? o.toFixed(3) : ''; hero.style.visibility = o < .02 ? 'hidden' : ''; }
  let i = 0; while (i < keys.length - 2 && y > keys[i + 1].y) i++;
  const a = keys[i], b = keys[i + 1]; stage.pose = mixPose(a.p, b.p, smooth((y - a.y) / Math.max(1, b.y - a.y)));
  if (y > R.map.top - innerHeight * .15 && y < R.outro.top - innerHeight * .8) stage.pose.vis = 0; else stage.pose.vis = clamp(stage.pose.vis * 1.6);
  const e = R.engineering, E = e.end - e.top; stage.explode = y < e.end ? clamp((y - e.top - E * .06) / (E * .74)) : 1 - clamp((y - e.end) / (R.configure.top - e.end) * 1.25);
  const p = R.performance, k = clamp((y - p.top - (p.end - p.top) * .06) / ((p.end - p.top) * .88)); stage.perf = k; const c = byId(useStore.getState().carId); const m = accel(c.t100, c.t200, c.vmax);
  const out = y > p.end ? 1 - clamp((y - p.end) / (innerHeight * .6)) : 1; stage.time = m.total * k ** 1.35; stage.speed = m.v(stage.time) * out;
  const mid = y + innerHeight * .5; let s: Section = 'hero'; for (const id of ORDER) if (mid >= R[id].top) s = id;
  const st = useStore.getState(); if (st.section !== s) st.set({ section: s, ...(s !== 'engineering' ? { focus: null, hover: null } : {}), ...(s !== 'configure' && s !== 'hero' ? { interior: false, inspect: false, doors: false, hood: false } : {}) });
}
export function startScroll() {
  const reduced = useStore.getState().reduced; if ('scrollRestoration' in history) history.scrollRestoration = 'manual';
  lenis = new Lenis({ lerp: reduced ? 1 : .085, wheelMultiplier: .95, smoothWheel: !reduced, anchors: false });
  const L = lenis; L.on('scroll', () => { ScrollTrigger.update(); update(L.scroll); }); const tick = (t: number) => L.raf(t * 1000); gsap.ticker.add(tick); gsap.ticker.lagSmoothing(0);
  const re = () => { measure(); update(L.scroll); }; measure(); const ro = new ResizeObserver(() => { ScrollTrigger.refresh(); re(); }); ro.observe(document.body); addEventListener('resize', re); ScrollTrigger.addEventListener('refresh', re);
  return () => { gsap.ticker.remove(tick); ro.disconnect(); removeEventListener('resize', re); ScrollTrigger.removeEventListener('refresh', re); L.destroy(); lenis = null; };
}
export const lockScroll = (on: boolean) => (on ? lenis?.stop() : lenis?.start());
export function goTo(id: Section, immediate = false) { if (R) lenis?.scrollTo(R[id].top + (id === 'engineering' ? 2 : 0), { immediate: immediate || useStore.getState().reduced, duration: 1.8, force: true, easing: (t) => 1 - (1 - t) ** 4 }); }
/** Sliders own no state: dragging them scrubs the page, so scrolling and dragging can never disagree. */
export function scrubExplode(k: number) { if (!R) return; const e = R.engineering, E = e.end - e.top; lenis?.scrollTo(e.top + E * (.06 + .74 * clamp(k)), { immediate: true, force: true }); }
export function scrubPerf(k: number) { if (!R) return; const p = R.performance; lenis?.scrollTo(p.top + (p.end - p.top) * (.06 + .88 * clamp(k)), { immediate: true, force: true }); }
export function animateExplode(to: number) { const o = { k: stage.explode }; gsap.to(o, { k: to, duration: useStore.getState().reduced ? .01 : 2.6, ease: 'power2.inOut', onUpdate: () => scrubExplode(o.k) }); }
export function playPerf() { const o = { k: stage.perf > .97 ? 0 : stage.perf }; const c = byId(useStore.getState().carId); const T = accel(c.t100, c.t200, c.vmax).total; const tw = gsap.to(o, { k: 1, duration: Math.min(16, T * .55) * (1 - o.k), ease: 'none', onUpdate: () => scrubPerf(o.k) }); const stop = () => { tw.kill(); removeEventListener('wheel', stop); removeEventListener('touchstart', stop); }; addEventListener('wheel', stop, { passive: true }); addEventListener('touchstart', stop, { passive: true }); return stop; }
/** Subscribe to the shared frame clock. */
export const onFrame = (f: () => void) => { gsap.ticker.add(f); return () => gsap.ticker.remove(f); };
