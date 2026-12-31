import { useEffect, useRef, useState } from 'react';
import gsap from 'gsap';
import { byId, CARS } from '../data/cars';
import { QUALITY, SOFTWARE, useStore, type Quality, type Section } from '../store';
import { goTo, onFrame } from '../lib/scroll';
import { stage } from '../lib/stage';
import { img } from '../three/assets';
import { Letters, put, Tint } from './bits';

export function Background() {
  const carId = useStore((s) => s.carId), quality = useStore((s) => s.quality); const t = byId(carId).theme;
  useEffect(() => { document.documentElement.dataset.gfx = quality; }, [quality]);
  useEffect(() => { const s = document.documentElement.style; for (const [k, v] of Object.entries({ '--glow': t.glow, '--mid': t.mid, '--deep': t.deep, '--accent': t.accent, '--type': t.type })) s.setProperty(k, v); document.querySelector('meta[name=theme-color]')?.setAttribute('content', t.mid); }, [t]);
  return <div className="bg" aria-hidden><Tint className="bg-a" theme={t} /><div className="bg-lines"><i /><i /><i /><i /></div><div className="bg-grain" /></div>;
}

/** Giant word behind the car. Fits the viewport width, reacts to the section and the cursor. */
export function GiantType() {
  const { carId, section, ready, interior } = useStore(); const car = byId(carId); const box = useRef<HTMLDivElement>(null); const word = useRef<HTMLDivElement>(null); const speed = useRef<HTMLDivElement>(null);
  const text = section === 'configure' ? car.paint : section === 'outro' ? 'VELOCE' : car.word;
  useEffect(() => { const fit = () => { const w = word.current; if (!w) return; w.style.fontSize = '100px'; const side = section === 'configure' && innerWidth > 899; w.style.left = side ? `${(innerWidth - 390) / 2}px` : ''; const k = ((side ? innerWidth - 390 : innerWidth) * (innerWidth < 700 ? (section === 'configure' ? .86 : .94) : side ? .88 : .945)) / Math.max(1, w.scrollWidth); w.style.fontSize = `${Math.min(100 * k, innerHeight * .60)}px`; }; fit(); document.fonts.ready.then(fit); addEventListener('resize', fit); return () => removeEventListener('resize', fit); }, [text, section]);
  useEffect(() => { let last = ''; return onFrame(() => { const b = box.current; if (!b) return; const t = `translate3d(${(-stage.px * 14).toFixed(1)}px, ${(-stage.py * 8 - stage.explode * 60).toFixed(1)}px, 0)`; if (t !== last) b.style.transform = last = t; if (useStore.getState().section === 'performance') put(speed.current, String(Math.round(stage.speed))); }); }, []);
  const show = ready && !interior && (section === 'hero' || section === 'configure' || section === 'outro');
  return (
    <div className={`giant s-${section}`} ref={box} aria-hidden>
      <div ref={word} className={`word ${show ? 'show' : ''} ${section === 'configure' ? 'italic' : ''}`}>{show ? <Letters text={text} stagger={46} /> : text}</div>
      <div ref={speed} className={`speed ${section === 'performance' ? 'show' : ''}`}>0</div>
    </div>
  );
}

const NAV: [Section, string][] = [['collection', 'Collection'], ['engineering', 'Engineering'], ['configure', 'Configure'], ['map', 'Explore']];
export function Nav() {
  const { section, lights, set, ready, quality, setQuality, webgl } = useStore(); const levels = Object.keys(QUALITY) as Quality[]; const [open, setOpen] = useState(false);
  return (
    <header className={`nav ${ready ? 'in' : ''}`} data-ui>
      <button className="logo" onClick={() => goTo('hero')} aria-label="VELOCE — в начало">VELOCE<sup>®</sup></button>
      <div className="nav-r">
        {webgl && <button className="gfx" title="Качество графики" aria-label={`Качество графики: ${quality}`} onClick={() => setQuality(levels[(levels.indexOf(quality) + 1) % levels.length])}><span>{levels.map((l, i) => <i key={l} className={i <= levels.indexOf(quality) ? 'on' : ''} />)}</span>{quality}</button>}
        <button className={`lamp ${lights ? 'on' : ''}`} aria-pressed={lights} onClick={() => set({ lights: !lights })} title="Фары"><svg viewBox="0 0 24 24" aria-hidden><path d="M12 5.5c-4.6 0-8 2.9-8 6.5s3.4 6.5 8 6.5zM15 7.5h6M15 12h6M15 16.5h6" /></svg><span className="vh">Фары</span></button>
        <nav className={`caps ${open ? 'open' : ''}`} aria-label="Разделы">{NAV.map(([id, t]) => <button key={id} className={section === id ? 'on' : ''} onClick={() => { goTo(id); setOpen(false); }}>{t}</button>)}</nav>
        <button className="burger" aria-expanded={open} aria-label="Меню" onClick={() => setOpen(!open)}><i /><i /></button>
      </div>
    </header>
  );
}

export function Cursor() {
  const r = useRef<HTMLDivElement>(null); const [mode, setMode] = useState('');
  useEffect(() => {
    if (matchMedia('(pointer: coarse)').matches) return; const e = r.current as HTMLDivElement; document.documentElement.classList.add('has-cursor'); const x = gsap.quickTo(e, 'x', { duration: .28, ease: 'power3' }), y = gsap.quickTo(e, 'y', { duration: .28, ease: 'power3' });
    const mv = (v: PointerEvent) => { x(v.clientX); y(v.clientY); e.style.opacity = '1'; const t = v.target as HTMLElement; const c = t.closest?.('[data-cursor]')?.getAttribute('data-cursor'); setMode(c ?? (t.closest?.('button, a, input, select, [role=slider]') ? 'link' : t.closest?.('[data-ui]') ? '' : ['hero', 'configure', 'engineering', 'outro'].includes(useStore.getState().section) ? (useStore.getState().interior ? 'look' : 'rotate') : '')); }; const lv = () => { e.style.opacity = '0'; };
    addEventListener('pointermove', mv, { passive: true }); document.addEventListener('pointerleave', lv); return () => { removeEventListener('pointermove', mv); document.removeEventListener('pointerleave', lv); };
  }, []);
  const label = { rotate: 'вращать', look: 'осмотр', drag: '↔', open: 'открыть' }[mode] ?? '';
  return <div ref={r} className={`cursor m-${mode || 'none'}`} aria-hidden><b>{label}</b></div>;
}

export function Loader() {
  const { loaded, ready, set, webgl, carId, reduced } = useStore(); const num = useRef<HTMLSpanElement>(null); const root = useRef<HTMLDivElement>(null); const shown = useRef(0);
  useEffect(() => { const o = { v: shown.current }; const t = gsap.to(o, { v: loaded * 100, duration: .7, ease: 'power2.out', onUpdate: () => { shown.current = o.v; if (num.current) num.current.textContent = String(Math.round(o.v)).padStart(2, '0'); root.current?.style.setProperty('--p', `${o.v}%`); }, onComplete: () => {
    if (loaded < 1) return; set({ ready: true }); gsap.to(stage, { intro: 1, duration: reduced ? .01 : 2.8, ease: 'expo.out' }); } }); return () => { t.kill(); }; }, [loaded, set, reduced]);
  useEffect(() => { if (!webgl) set({ loaded: 1 }); }, [webgl, set]);
  return (
    <div ref={root} className={`loader ${ready ? 'done' : ''}`} role="status" aria-label="Загрузка">
      <div className="ld-top"><span>VELOCE</span><span>Engineering in Motion</span></div>
      <div className="ld-car"><img src={`${import.meta.env.BASE_URL}renders/silhouette.webp`} alt="" /><img className="ld-lit" src={`${import.meta.env.BASE_URL}renders/silhouette.webp`} alt="" /></div>
      <div className="ld-bot"><span>{byId(carId).brand} {byId(carId).model}</span><span className="ld-n"><span ref={num}>00</span><small>%</small></span></div><div className="ld-bar" />
    </div>
  );
}

/** Hardware acceleration is off: every 3D page crawls, and only the visitor can switch it on. */
export function SlowNotice() {
  const [open, setOpen] = useState(() => { try { return SOFTWARE && !sessionStorage.getItem('veloce:soft') && !/[?&]debug/.test(location.search); } catch { return false; } }); const ready = useStore((s) => s.ready);
  const hero = useStore((s) => s.section === 'hero'); if (!open || !ready || !hero) return null;
  return <div className="slow" role="status" data-ui><p><b>3D рисует процессор, а не видеокарта</b>В браузере выключено аппаратное ускорение, поэтому сайт тормозит. Включите его: Настройки → Система → «Использовать аппаратное ускорение» и перезапустите браузер.</p><button aria-label="Закрыть" onClick={() => { setOpen(false); try { sessionStorage.setItem('veloce:soft', '1'); } catch { /* storage may be blocked */ } }}>×</button></div>;
}

/** Static Blender render for devices without WebGL. */
export function Fallback() { const { carId, section } = useStore(); return <div className={`fallback ${['hero', 'engineering', 'configure', 'performance', 'outro'].includes(section) ? 'on' : ''}`}><img src={img(carId, 'hero')} alt={`${byId(carId).brand} ${byId(carId).model}`} /></div>; }
export { CARS };
