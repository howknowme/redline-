import { useEffect, useMemo, useRef, useState } from 'react';
import { byId, CARS, fmt, type Car } from '../data/cars';
import { useStore } from '../store';
import { hasModel, img } from '../three/assets';
import { goTo } from '../lib/scroll';
import { Btn } from '../ui/bits';

const F0 = { brand: '', kind: '', drive: '', cls: '', ps: 0 };
/** Topographic contours of a height field whose peaks are the cars themselves. */
function topo(cv: HTMLCanvasElement) {
  const w = (cv.width = cv.offsetWidth * Math.min(2, devicePixelRatio)), h = (cv.height = cv.offsetHeight * Math.min(2, devicePixelRatio)); if (!w || !h) return; const g = cv.getContext('2d') as CanvasRenderingContext2D; const N = 120, M = Math.max(40, Math.round((N * h) / w)); const f = new Float32Array((N + 1) * (M + 1));
  for (let j = 0; j <= M; j++) for (let i = 0; i <= N; i++) { const x = i / N, y = 1 - j / M; let v = .32 * Math.sin(x * 5.1 + 1.3) * Math.cos(y * 4.3) + .16 * Math.sin(x * 11 + y * 7); for (const c of CARS) { const dx = (x - .06 - c.map[0] * .88) * (w / h), dy = y - .05 - c.map[1] * .86; v += .75 * Math.exp(-(dx * dx + dy * dy) * 16); } f[j * (N + 1) + i] = v; }
  g.clearRect(0, 0, w, h); g.lineWidth = Math.max(1, devicePixelRatio * .7);
  for (let L = -4; L < 16; L++) { const t = L * .1; g.strokeStyle = `rgba(255,255,255,${L % 4 === 0 ? .30 : .13})`; g.beginPath();
    for (let j = 0; j < M; j++) for (let i = 0; i < N; i++) { const q = [f[j * (N + 1) + i], f[j * (N + 1) + i + 1], f[(j + 1) * (N + 1) + i + 1], f[(j + 1) * (N + 1) + i]]; const P: number[] = []; const e = (a: number, b: number, x0: number, y0: number, x1: number, y1: number) => { if ((q[a] < t) !== (q[b] < t)) { const s = (t - q[a]) / (q[b] - q[a]); P.push((x0 + (x1 - x0) * s) * (w / N), (y0 + (y1 - y0) * s) * (h / M)); } };
      e(0, 1, i, j, i + 1, j); e(1, 2, i + 1, j, i + 1, j + 1); e(2, 3, i + 1, j + 1, i, j + 1); e(3, 0, i, j + 1, i, j); for (let k = 0; k + 3 < P.length; k += 4) { g.moveTo(P[k], P[k + 1]); g.lineTo(P[k + 2], P[k + 3]); } } g.stroke(); }
}
export function MapSection() {
  const { selectCar, carId, favs, toggleFav } = useStore(); const [f, setF] = useState(F0); const [hov, setHov] = useState<string | null>(null); const [sel, setSel] = useState<string | null>(null); const cv = useRef<HTMLCanvasElement>(null);
  useEffect(() => { const c = cv.current as HTMLCanvasElement; let raf = 0; const ro = new ResizeObserver(() => { cancelAnimationFrame(raf); raf = requestAnimationFrame(() => topo(c)); }); ro.observe(c); return () => { ro.disconnect(); cancelAnimationFrame(raf); }; }, []);
  const ok = (c: Car) => (!f.brand || c.brand === f.brand) && (!f.kind || c.kind === f.kind) && (!f.drive || c.drive === f.drive) && (!f.cls || c.cls === f.cls) && c.ps >= f.ps; const n = CARS.filter(ok).length; const t = byId(hov ?? sel ?? carId).theme; const s = sel ? byId(sel) : null;
  const opt = useMemo(() => ({ brand: [...new Set(CARS.map((c) => c.brand))], kind: [...new Set(CARS.map((c) => c.kind))], drive: [...new Set(CARS.map((c) => c.drive))], cls: [...new Set(CARS.map((c) => c.cls))] }), []); const active = f.brand || f.kind || f.drive || f.cls || f.ps;
  const Sel = ({ k, l }: { k: 'brand' | 'kind' | 'drive' | 'cls'; l: string }) => <label className={f[k] ? 'on' : ''}><span className="vh">{l}</span><select value={f[k]} onChange={(e) => setF({ ...f, [k]: e.target.value })}><option value="">{l}</option>{opt[k].map((o) => <option key={o}>{o}</option>)}</select></label>;
  return (
    <section id="map" className={`map ${s ? 'side' : ''}`} style={{ ['--glow' as string]: t.glow, ['--mid' as string]: t.mid, ['--deep' as string]: t.deep }} aria-label="Карта автомобилей"><div className="map-bg" aria-hidden />
      <header data-ui><h2>Find Your <em>Machine</em></h2><div className="filters"><Sel k="brand" l="Бренд" /><Sel k="kind" l="Двигатель" /><Sel k="drive" l="Привод" /><Sel k="cls" l="Класс" /><label className={`pw ${f.ps ? 'on' : ''}`}>от {fmt(f.ps)} PS<input type="range" min={0} max={1000} step={50} value={f.ps} aria-label="Минимальная мощность" style={{ ['--k' as string]: f.ps / 1000 }} onChange={(e) => setF({ ...f, ps: +e.target.value })} /></label>{active ? <button className="lnk" onClick={() => setF(F0)}>Сбросить · {n}</button> : null}</div></header>
      <div className="field" data-ui><canvas ref={cv} aria-hidden /><span className="ax l">Comfort</span><span className="ax r">Track</span><span className="ax b">Classic</span><span className="ax t">Futuristic</span><i className="cx" /><i className="cy" />
        {CARS.map((c) => <button key={c.id} className={`pt ${ok(c) ? '' : 'out'} ${sel === c.id ? 'on' : ''} ${c.map[0] > .72 ? 'lft' : ''}`} tabIndex={ok(c) ? 0 : -1} style={{ left: `${6 + c.map[0] * 88}%`, bottom: `${5 + c.map[1] * 86}%`, ['--c' as string]: c.theme.glow }} data-cursor="open" onPointerEnter={() => setHov(c.id)} onPointerLeave={() => setHov(null)} onFocus={() => setHov(c.id)} onBlur={() => setHov(null)} onClick={() => setSel(sel === c.id ? null : c.id)} aria-label={`${c.brand} ${c.model}, ${c.ps} PS`}>
          {hasModel(c.id) ? <img src={img(c.id, 'side')} alt="" loading="lazy" /> : <b className="nomodel" />}<span className="tip"><b>{c.brand} {c.model}</b>{c.ps} PS · {String(c.t100).replace('.', ',')} с · {c.vmax} км/ч</span></button>)}</div>
      <aside className="card-side glass" data-ui aria-hidden={!s}>{s && <div key={s.id}><button className="x" onClick={() => setSel(null)} aria-label="Закрыть">×</button>{hasModel(s.id) && <img src={img(s.id, 'card')} alt={`${s.brand} ${s.model}`} />}<p className="eyebrow">{s.brand} · {s.year}</p><h3>{s.model}</h3><p>{s.note}</p>
        <dl><div><dt>Двигатель</dt><dd>{s.engine}</dd></div><div><dt>Мощность</dt><dd>{fmt(s.ps)} PS</dd></div><div><dt>Момент</dt><dd>{fmt(s.nm)} Нм</dd></div><div><dt>0–100 км/ч</dt><dd>{String(s.t100).replace('.', ',')} с{s.estimated ? '*' : ''}</dd></div><div><dt>Макс. скорость</dt><dd>{s.vmax} км/ч{s.estimated ? '*' : ''}</dd></div><div><dt>Привод</dt><dd>{s.drive}, {s.gearbox}</dd></div></dl>{s.estimated && <p className="note">* {s.estimated}</p>}
        <div className="row">{hasModel(s.id) ? <Btn onClick={() => { selectCar(s.id); goTo('hero'); }}>Explore <em>↗</em></Btn> : <span className="soon">3D-модель в работе</span>}<Btn ghost on={favs.includes(s.id)} onClick={() => toggleFav(s.id)}>{favs.includes(s.id) ? '♥' : '♡'}<span className="vh">В избранное</span></Btn></div></div>}</aside>
    </section>
  );
}
