import { useEffect, useRef } from 'react';
import { componentsFor } from '../data/engineering';
import { byId } from '../data/cars';
import { useStore } from '../store';
import { animateExplode, onFrame, scrubExplode } from '../lib/scroll';
import { stage } from '../lib/stage';
import { Scrubber } from '../ui/bits';

const get = () => stage.explode; const txt = () => `Разобран на ${Math.round(stage.explode * 100)} %`;

export function Engineering() {
  const { carId, hover, focus, set, section } = useStore(); const list = componentsFor(carId); const act = hover ?? focus; const line = useRef<SVGPathElement>(null); const dot = useRef<SVGGElement>(null); const pct = useRef<HTMLSpanElement>(null); const items = useRef<Record<string, HTMLLIElement | null>>({});
  useEffect(() => onFrame(() => {
    if (pct.current) pct.current.textContent = String(Math.round(stage.explode * 100)).padStart(3, '0');
    const l = line.current, d = dot.current; if (!l || !d) return; const el = act ? items.current[act] : null; const on = !!el && stage.anchor.on; l.style.opacity = d.style.opacity = on ? '1' : '0'; if (!on || !el) return;
    const b = el.getBoundingClientRect(); const x1 = b.left - 14, y1 = b.top + 24, { x, y } = stage.anchor; const mx = Math.max(x + 40, x1 - 90); l.setAttribute('d', `M${x1} ${y1} H${mx} L${x} ${y}`); d.setAttribute('transform', `translate(${x} ${y})`);
  }), [act]);
  return (
    <section id="engineering" className="eng" aria-label="Интерактивная разборка"><div className="pin">
      <svg className="leader" aria-hidden><path ref={line} key={act ?? '-'} pathLength={1} /><g ref={dot}><circle r="3.5" /><circle className="ping" r="12" /></g></svg>
      <div className="eng-r" data-ui>
        <p className="eyebrow">{byId(carId).brand} {byId(carId).model}</p>
        <h2>Engineering <br /><em>Take It Apart</em></h2>
        <ol onPointerLeave={() => set({ hover: null })}>{list.map((c, i) => (
          <li key={c.id} ref={(e) => { items.current[c.id] = e; }} className={`${act === c.id ? 'on' : ''} ${focus === c.id ? 'open' : ''} ${act && act !== c.id ? 'off' : ''}`}>
            <button aria-expanded={focus === c.id} onPointerEnter={(e) => e.pointerType === 'mouse' && set({ hover: c.id })} onFocus={(e) => e.currentTarget.matches(':focus-visible') && set({ hover: c.id })} onBlur={() => set({ hover: null })}
              onClick={() => { if (focus !== c.id && stage.explode < .75) animateExplode(1); set({ focus: focus === c.id ? null : c.id, hover: null }); }}><span>{String(i + 1).padStart(2, '0')}</span><b>{c.title}</b><i>{c.ru}</i></button>
            <div className="more"><div><p>{c.text}</p><dl>{c.facts.map(([a, b]) => <div key={a}><dt>{a}</dt><dd>{b}</dd></div>)}</dl><button className="lnk" tabIndex={focus === c.id ? 0 : -1} onClick={() => set({ focus: null })}>← Весь автомобиль</button></div></div>
          </li>))}</ol>
      </div>
      <div className={`eng-b ${section === 'engineering' ? 'in' : ''}`} data-ui><button className="lnk" onClick={() => animateExplode(0)}>Assembled</button><Scrubber label="Степень разборки" get={get} set={scrubExplode} valueText={txt} ticks={41} onStart={() => set({ focus: null })} /><button className="lnk" onClick={() => animateExplode(1)}>Exploded</button><span className="mono"><span ref={pct}>000</span> %</span></div>
    </div></section>
  );
}
