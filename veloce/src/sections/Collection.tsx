import { useEffect, useRef } from 'react';
import gsap from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';
import { byId, CARS, fmt, type Car } from '../data/cars';
import { useStore } from '../store';
import { hasModel, img } from '../three/assets';
import { goTo } from '../lib/scroll';
import { Btn } from '../ui/bits';

function Card({ c, i }: { c: Car; i: number }) {
  const { favs, toggleFav, compare, toggleCompare, selectCar } = useStore(); const el = useRef<HTMLElement>(null); const ok = hasModel(c.id); const fav = favs.includes(c.id), cmp = compare.includes(c.id);
  const tilt = (e: React.PointerEvent) => { if (e.pointerType !== 'mouse') return; const b = (el.current as HTMLElement).getBoundingClientRect(); const x = (e.clientX - b.left) / b.width - .5, y = (e.clientY - b.top) / b.height - .5; const s = (el.current as HTMLElement).style; s.setProperty('--rx', `${-y * 9}deg`); s.setProperty('--ry', `${x * 11}deg`); s.setProperty('--mx', `${x * 100 + 50}%`); s.setProperty('--my', `${y * 100 + 50}%`); };
  const open = () => {
    if (!ok) return; const a = el.current as HTMLElement; const b = a.getBoundingClientRect(); const g = document.createElement('div'); g.className = 'expand'; g.style.cssText = `left:${b.left}px;top:${b.top}px;width:${b.width}px;height:${b.height}px;--glow:${c.theme.glow};--mid:${c.theme.mid};--deep:${c.theme.deep}`; const im = new Image(); im.src = img(c.id, 'card'); g.append(im); document.body.append(g);
    const red = useStore.getState().reduced; gsap.to(g, { left: 0, top: 0, width: innerWidth, height: innerHeight, borderRadius: 0, duration: red ? .01 : .95, ease: 'expo.inOut', onComplete: () => { goTo('hero', true); selectCar(c.id); gsap.to(g, { opacity: 0, duration: .8, delay: .35, onComplete: () => g.remove() }); } });
  };
  return (
    <article ref={el} className="ccard" style={{ ['--glow' as string]: c.theme.glow, ['--mid' as string]: c.theme.mid, ['--deep' as string]: c.theme.deep }} onPointerMove={tilt} onPointerLeave={() => { const s = (el.current as HTMLElement).style; s.setProperty('--rx', '0deg'); s.setProperty('--ry', '0deg'); }}>
      <button className="open" data-cursor={ok ? 'open' : undefined} onClick={open} disabled={!ok} aria-label={`Открыть ${c.brand} ${c.model} в 3D`} /><span className="idx">{String(i + 1).padStart(2, '0')}</span><span className="wm" aria-hidden>{c.brand}</span>
      {ok ? <img src={img(c.id, 'card')} alt={`${c.brand} ${c.model}`} loading="lazy" draggable={false} /> : <span className="soon">3D-модель в работе</span>}
      <div className="ct"><p>{c.brand} · {c.year}</p><h3>{c.model}</h3><dl><div><dt>Мощность</dt><dd>{fmt(c.ps)} PS</dd></div><div><dt>Макс. скорость</dt><dd>{c.vmax} км/ч{c.estimated ? '*' : ''}</dd></div></dl></div>
      <div className="acts"><button className={fav ? 'on' : ''} aria-pressed={fav} aria-label="В избранное" onClick={() => toggleFav(c.id)}>{fav ? '♥' : '♡'}</button><button className={cmp ? 'on' : ''} aria-pressed={cmp} aria-label="Сравнить" title="Сравнить" onClick={() => toggleCompare(c.id)}>⇄</button></div>
    </article>
  );
}
function Compare() {
  const { compare, compareOpen, set } = useStore(); const d = useRef<HTMLDialogElement>(null); const [a, b] = compare.map(byId);
  useEffect(() => { const e = d.current as HTMLDialogElement; if (compareOpen && !e.open) e.showModal(); if (!compareOpen && e.open) e.close(); }, [compareOpen]);
  const rows: [string, (c: Car) => number, string, boolean][] = [['Мощность', (c) => c.ps, 'PS', true], ['Крутящий момент', (c) => c.nm, 'Нм', true], ['0–100 км/ч', (c) => c.t100, 'с', false], ['Макс. скорость', (c) => c.vmax, 'км/ч', true], ['Масса', (c) => c.kg, 'кг', false], ['Удельная мощность', (c) => Math.round((c.ps / c.kg) * 1000), 'PS/т', true]];
  return <dialog ref={d} className="cmp" data-ui data-lenis-prevent onClose={() => set({ compareOpen: false })} onClick={(e) => e.target === e.currentTarget && set({ compareOpen: false })}>{a && b && <div className="in"><button className="x" onClick={() => set({ compareOpen: false })} aria-label="Закрыть">×</button><h2>Face <em>to face</em></h2>
    <div className="duo">{[a, b].map((c) => <figure key={c.id} style={{ ['--glow' as string]: c.theme.glow, ['--mid' as string]: c.theme.mid, ['--deep' as string]: c.theme.deep }}>{hasModel(c.id) && <img src={img(c.id, 'card')} alt="" />}<figcaption>{c.brand}<b>{c.model}</b></figcaption></figure>)}</div>
    <table><tbody>{rows.map(([n, f, u, hi]) => { const x = f(a), y = f(b), m = Math.max(x, y); const w = x === y ? 0 : (x > y) === hi ? 1 : 2; return <tr key={n}><td className={w === 1 ? 'win' : ''}><i style={{ width: `${(x / m) * 100}%`, background: a.theme.glow }} />{fmt(x)} {u}</td><th scope="row">{n}</th><td className={w === 2 ? 'win' : ''}><i style={{ width: `${(y / m) * 100}%`, background: b.theme.glow }} />{fmt(y)} {u}</td></tr>; })}<tr><td>{a.engine}</td><th scope="row">Двигатель</th><td>{b.engine}</td></tr><tr><td>{a.drive}, {a.gearbox}</td><th scope="row">Привод и коробка</th><td>{b.drive}, {b.gearbox}</td></tr></tbody></table></div>}</dialog>;
}
export function Collection() {
  const sec = useRef<HTMLElement>(null); const track = useRef<HTMLDivElement>(null); const { compare, set, favs } = useStore();
  useEffect(() => {
    const mm = gsap.matchMedia(); mm.add('(min-width: 900px) and (pointer: fine)', () => { const t = track.current as HTMLDivElement; const len = () => Math.max(0, t.scrollWidth - innerWidth); const size = () => { (sec.current as HTMLElement).style.height = `${innerHeight + len()}px`; }; size(); addEventListener('resize', size);
      const st = gsap.to(t, { x: () => -len(), ease: 'none', scrollTrigger: { trigger: sec.current, start: 'top top', end: 'bottom bottom', scrub: true, invalidateOnRefresh: true } }); ScrollTrigger.refresh(); return () => { removeEventListener('resize', size); st.scrollTrigger?.kill(); st.kill(); (sec.current as HTMLElement).style.height = ''; t.style.transform = ''; }; }); return () => mm.revert();
  }, []);
  return (
    <section id="collection" ref={sec} className="col" aria-label="Коллекция"><div className="pin"><header data-ui><h2>The <em>Collection</em></h2><p>{CARS.length} автомобилей{favs.length ? ` · в избранном ${favs.length}` : ''}</p><Btn small ghost disabled={compare.length < 2} onClick={() => set({ compareOpen: true })}>{compare.length < 2 ? `Сравнить: выбрано ${compare.length} из 2` : 'Сравнить ⇄'}</Btn></header><div className="track" ref={track} data-ui data-lenis-prevent-touch>{CARS.map((c, i) => <Card key={c.id} c={c} i={i} />)}</div></div><Compare /></section>
  );
}
