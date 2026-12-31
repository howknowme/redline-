import { byId, CARS } from '../data/cars';
import { useStore } from '../store';
import { goTo } from '../lib/scroll';
import { hasModel, img, loadCar } from '../three/assets';
import { stage } from '../lib/stage';
import { Btn, Counter, Letters } from '../ui/bits';

export function Hero() {
  const { carId, pending, wait, lite, ready, selectCar, inspect, set } = useStore(); const id = carId; const c = byId(id); const n = CARS.findIndex((x) => x.id === id) + 1;
  return (
    <section id="hero" className={`hero ${ready ? 'in' : ''} ${inspect ? 'inspecting' : ''}`} aria-label="Главный экран">
      <div className="hero-in">
      <div className="hero-side" aria-hidden><span>{String(n).padStart(2, '0')}</span><i /><span>{CARS.length}</span></div>
      <div className="hero-l" data-ui>
        <p className="eyebrow">{c.paint} · {c.year}</p>
        <h1><Letters text={`${c.brand} ${c.model}`} stagger={16} /></h1>
        <p className="engine">{c.engine}</p>
        <dl className="stats">
          <div><dt>Мощность</dt><dd><Counter value={c.ps} live={ready} /><small>PS</small></dd></div>
          <div><dt>0–100 км/ч</dt><dd><Counter value={c.t100} digits={1} live={ready} /><small>SEC{c.estimated ? '*' : ''}</small></dd></div>
          <div><dt>Макс. скорость</dt><dd><Counter value={c.vmax} live={ready} /><small>KM/H{c.estimated ? '*' : ''}</small></dd></div>
        </dl>
        <div className="row"><Btn onClick={() => goTo('engineering')}>Explore Model <em>↗</em></Btn><Btn ghost onClick={() => goTo('configure')}>Configure</Btn></div>
      </div>
      <div className="hero-r" data-ui>
        <button className={`inspect ${inspect ? 'on' : ''}`} aria-pressed={inspect} onClick={() => { stage.zoom = inspect ? 0 : .35; set({ inspect: !inspect }); }}>{inspect ? 'Завершить осмотр ×' : 'Режим осмотра +'}</button>
        <div className="grid" role="listbox" aria-label="Выбор автомобиля">{CARS.map((x) => {
          const ok = hasModel(x.id);
          return <button key={x.id} role="option" aria-selected={x.id === id} aria-busy={x.id === pending} disabled={!ok} className={x.id === pending ? 'on wait' : x.id === id ? `on ${pending ? 'was' : ''}` : ''} onPointerEnter={(e) => { if (ok && e.pointerType === 'mouse') loadCar(x.id, lite).catch(() => {}); }} style={{ ['--w' as string]: x.id === pending ? wait : 0, ['--c' as string]: x.theme.mid, ['--g' as string]: x.theme.glow }} onClick={() => selectCar(x.id)} title={`${x.brand} ${x.model}`}>{ok ? <img src={img(x.id, 'side')} alt={`${x.brand} ${x.model}`} loading="lazy" /> : <span>{x.brand}</span>}</button>;
        })}</div>
      </div>
      <div className="hint" aria-hidden><i />Листайте</div>
      </div>
    </section>
  );
}
