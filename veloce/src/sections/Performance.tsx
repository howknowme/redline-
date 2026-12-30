import { useEffect, useMemo, useRef } from 'react';
import { byId } from '../data/cars';
import { useStore } from '../store';
import { onFrame, playPerf, scrubPerf } from '../lib/scroll';
import { accel, stage } from '../lib/stage';
import { Btn, Counter, Scrubber } from '../ui/bits';

const get = () => stage.perf; const txt = () => `${stage.time.toFixed(1)} секунды, ${Math.round(stage.speed)} километров в час`;
const ARC = 2 * Math.PI * 88 * .75;

export function Performance() {
  const { carId, section } = useStore(); const c = byId(carId); const m = useMemo(() => accel(c.t100, c.t200, c.vmax), [c]); const r = { t: useRef<HTMLSpanElement>(null), g: useRef<HTMLSpanElement>(null), rpm: useRef<HTMLSpanElement>(null), arc: useRef<SVGCircleElement>(null), nd: useRef<SVGLineElement>(null) }; const seen = section === 'performance';
  const path = useMemo(() => { const n = 120; let d = ''; for (let i = 0; i <= n; i++) { const k = i / n; d += `${i ? 'L' : 'M'}${(k * 1000).toFixed(1)} ${(100 - (m.v(m.total * k ** 1.35) / c.vmax) * 96).toFixed(1)}`; } return d; }, [m, c]);
  const marks = useMemo(() => [100, 200, 300, 400].filter((v) => v < c.vmax).map((v) => { let a = 0, b = m.total; for (let i = 0; i < 40; i++) { const x = (a + b) / 2; if (m.v(x) < v) a = x; else b = x; } return { v, t: a, k: (a / m.total) ** (1 / 1.35) }; }), [m, c]);
  const gear = useRef(1);
  useEffect(() => onFrame(() => {
    if (!r.t.current || useStore.getState().section !== 'performance') return; const v = stage.speed; let i = c.gears.findIndex((g) => v < g - .5); if (i < 0) i = c.gears.length - 1; const lo = i ? c.gears[i - 1] : 0; const idle = 900; const rpm = v < .5 ? idle : Math.min(c.rpm, i ? c.rpm * (v / c.gears[i]) : Math.max(c.rpm * .42, c.rpm * (v / c.gears[0]))); void lo;
    r.t.current.textContent = stage.time.toFixed(2).replace('.', ','); const g = r.g.current as HTMLSpanElement; if (gear.current !== i + 1) { gear.current = i + 1; g.classList.remove('sh'); void g.offsetWidth; g.classList.add('sh'); } g.textContent = v < .5 ? 'N' : String(i + 1);
    const k = rpm / (c.rpm * 1.08); (r.rpm.current as HTMLSpanElement).textContent = (Math.round(rpm / 50) * 50).toLocaleString('ru-RU'); (r.arc.current as SVGCircleElement).style.strokeDashoffset = String(ARC * (1 - k)); (r.nd.current as SVGLineElement).style.transform = `rotate(${-135 + 270 * k}deg)`;
  }), [c]);
  const N = Math.round(c.rpm / 1000);
  return (
    <section id="performance" className="perf" aria-label="Динамика"><div className="pin">
      <header data-ui><p className="eyebrow">Performance</p><h2>Zero to <em>{c.vmax}</em></h2></header>
      <dl className="big" data-ui><div><dt>Мощность</dt><dd><Counter value={c.ps} live={seen} /> <small>PS</small></dd></div><div><dt>Крутящий момент</dt><dd><Counter value={c.nm} live={seen} /> <small>Нм</small></dd></div><div><dt>0–100 км/ч</dt><dd><Counter value={c.t100} digits={1} live={seen} /> <small>с</small></dd></div><div><dt>Макс. скорость</dt><dd><Counter value={c.vmax} live={seen} /> <small>км/ч</small></dd></div></dl>
      <div className="tacho" aria-hidden><svg viewBox="0 0 200 200"><circle className="tr" cx="100" cy="100" r="88" strokeDasharray={`${ARC} 999`} transform="rotate(135 100 100)" /><circle ref={r.arc} className="ar" cx="100" cy="100" r="88" strokeDasharray={`${ARC} 999`} strokeDashoffset={ARC} transform="rotate(135 100 100)" />
        {Array.from({ length: N + 1 }, (_, i) => { const a = ((135 + (270 * i) / (N * 1.08)) * Math.PI) / 180; return <text key={i} x={100 + 70 * Math.cos(a)} y={103.5 + 70 * Math.sin(a)} className={i >= N ? 'red' : ''}>{i}</text>; })}<line ref={r.nd} x1="100" y1="112" x2="100" y2="24" /><circle cx="100" cy="100" r="33" className="hubc" /></svg><span className="gear" ref={r.g}>N</span><p><span ref={r.rpm}>900</span> об/мин</p></div>
      <div className="line" data-ui>
        <div className="lh"><span className="mono"><span ref={r.t}>0,00</span> с</span><Btn small ghost onClick={() => playPerf()}>Запустить разгон ▸</Btn></div>
        <svg className="curve" viewBox="0 0 1000 100" preserveAspectRatio="none" aria-hidden><path d={`${path}L1000 100L0 100Z`} className="ar2" /><path d={path} /></svg>
        <div className="marks" aria-hidden>{marks.map((k) => <span key={k.v} style={{ left: `${k.k * 100}%` }}><b>{k.v}</b>{k.t.toFixed(1).replace('.', ',')} с</span>)}</div>
        <Scrubber label="Шкала разгона" get={get} set={scrubPerf} valueText={txt} ticks={61} />
        <p className="note">Паспортные величины: 0–100, 0–200 и максимальная скорость. Промежуточная кривая, обороты и моменты переключения рассчитаны приближённо.{c.estimated ? ` ${c.estimated}` : ''}</p>
      </div>
    </div></section>
  );
}
