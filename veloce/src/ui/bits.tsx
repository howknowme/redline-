import { useEffect, useRef, useState, type ButtonHTMLAttributes, type ReactNode } from 'react';
import gsap from 'gsap';
import { useStore } from '../store';
import type { Theme } from '../data/cars';
import { onFrame } from '../lib/scroll';

/** Write text only when it changes: an identical write still costs the browser a layout. */
export const put = (e: Element | null, s: string) => { if (e && e.textContent !== s) e.textContent = s; };

/** Per-letter reveal; re-runs whenever `text` changes. */
export function Letters({ text, className = '', stagger = 34 }: { text: string; className?: string; stagger?: number }) {
  return <span className={`letters ${className}`} key={text} aria-label={text} role="text">{[...text].map((c, i) => <span className="lt" aria-hidden key={i}><i style={{ animationDelay: `${i * stagger}ms` }}>{c === ' ' ? '\u00a0' : c}</i></span>)}</span>;
}

/** Number that rolls to its new value. */
export function Counter({ value, digits = 0, live = true }: { value: number; digits?: number; live?: boolean }) {
  const el = useRef<HTMLSpanElement>(null); const cur = useRef(0); const reduced = useStore((s) => s.reduced);
  useEffect(() => { if (!live) return; const o = { v: cur.current }; const f = () => { cur.current = o.v; if (el.current) el.current.textContent = o.v.toLocaleString('ru-RU', { minimumFractionDigits: digits, maximumFractionDigits: digits }); }; const t = gsap.to(o, { v: value, duration: reduced ? 0 : 1.5, ease: 'power3.out', onUpdate: f, onComplete: f }); if (reduced) f(); return () => { t.kill(); }; }, [value, digits, live, reduced]);
  return <span ref={el} className="num">{live ? '' : '0'}</span>;
}

/** Magnetic pill button. */
export function Btn({ children, ghost, on, small, ...p }: { children: ReactNode; ghost?: boolean; on?: boolean; small?: boolean } & ButtonHTMLAttributes<HTMLButtonElement>) {
  const r = useRef<HTMLButtonElement>(null);
  useEffect(() => {
    const e = r.current; if (!e || matchMedia('(pointer: coarse), (prefers-reduced-motion: reduce)').matches) return; const x = gsap.quickTo(e, 'x', { duration: .5, ease: 'power3' }), y = gsap.quickTo(e, 'y', { duration: .5, ease: 'power3' });
    const mv = (v: PointerEvent) => { const b = e.getBoundingClientRect(); x((v.clientX - b.left - b.width / 2) * .22); y((v.clientY - b.top - b.height / 2) * .3); }; const lv = () => { x(0); y(0); };
    e.addEventListener('pointermove', mv); e.addEventListener('pointerleave', lv); return () => { e.removeEventListener('pointermove', mv); e.removeEventListener('pointerleave', lv); };
  }, []);
  return <button ref={r} type="button" data-ui className={`btn ${ghost ? 'ghost' : ''} ${on ? 'on' : ''} ${small ? 'small' : ''}`} aria-pressed={on} {...p}><span>{children}</span></button>;
}

/** Hairline slider whose position is read from the frame clock, not from React. */
export function Scrubber({ label, get, set, valueText, ticks = 0, onStart }: { label: string; get: () => number; set: (k: number) => void; valueText: () => string; ticks?: number; onStart?: () => void }) {
  const box = useRef<HTMLDivElement>(null);
  useEffect(() => { let last = NaN; return onFrame(() => { const b = box.current; if (!b) return; const k = get(); if (Math.abs(k - last) < 5e-5) return; last = k; b.style.setProperty('--k', k.toFixed(4)); b.setAttribute('aria-valuenow', String(Math.round(k * 100))); b.setAttribute('aria-valuetext', valueText()); }); }, [get, valueText]);
  const at = (e: React.PointerEvent) => { const b = (box.current as HTMLDivElement).getBoundingClientRect(); set((e.clientX - b.left) / b.width); };
  return (
    <div ref={box} className="scrub" data-ui data-cursor="drag" role="slider" tabIndex={0} aria-label={label} aria-valuemin={0} aria-valuemax={100}
      onPointerDown={(e) => { onStart?.(); e.currentTarget.setPointerCapture(e.pointerId); at(e); }} onPointerMove={(e) => { if (e.currentTarget.hasPointerCapture(e.pointerId)) at(e); }}
      onKeyDown={(e) => { const d = { ArrowRight: .04, ArrowUp: .04, ArrowLeft: -.04, ArrowDown: -.04 }[e.key]; if (d) { e.preventDefault(); e.stopPropagation(); onStart?.(); set(get() + d); } }}>
      <div className="ticks" aria-hidden>{Array.from({ length: ticks }, (_, i) => <i key={i} />)}</div><div className="fill" /><div className="knob" />
    </div>
  );
}

/** Coloured backdrop: the new colour fades in over the old one, so the page is painted once instead of on every frame. */
export function Tint({ theme, className }: { theme: Theme; className: string }) {
  const [l, setL] = useState([{ theme, n: 0 }]); if (l[l.length - 1].theme !== theme) setL([...l.slice(-2), { theme, n: l[l.length - 1].n + 1 }]);
  return <>{l.map((x, i) => <div key={x.n} className={`${className} ${x.n ? 'tint' : ''}`} style={{ ['--glow' as string]: x.theme.glow, ['--mid' as string]: x.theme.mid, ['--deep' as string]: x.theme.deep }} onAnimationEnd={() => i === l.length - 1 && setL((q) => q.slice(-1))} />)}</>;
}
