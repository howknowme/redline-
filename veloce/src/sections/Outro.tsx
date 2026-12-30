import { Fragment } from 'react';
import { CREDITS, LICENCE, LICENCE_SA } from '../data/credits';
import { byId } from '../data/cars';
import { useStore } from '../store';
import { goTo } from '../lib/scroll';
import { Btn } from '../ui/bits';

export function Outro() {
  const { carId } = useStore(); const c = byId(carId);
  return (
    <section id="outro" className="outro" aria-label="Финал">
      <div className="ou-l" data-ui><p className="eyebrow">Engineering in Motion</p><h2>{c.brand} <em>{c.model}</em></h2><p>{c.note}</p><div className="row"><Btn onClick={() => goTo('configure')}>Собрать свою <em>↗</em></Btn><Btn ghost onClick={() => goTo('hero')}>В начало</Btn></div></div>
      <footer data-ui><span>VELOCE — независимый концепт-проект. Не связан с производителями автомобилей; названия и товарные знаки принадлежат их владельцам.</span><details><summary>Авторы 3D-моделей и лицензии</summary><p>Кузова на основе моделей: {CREDITS.map((x, i) => <Fragment key={x.car}>{i > 0 && ', '}<a href={x.url} target="_blank" rel="noreferrer">«{x.title}»</a> — {x.author}{x.sa && <> (<a href={LICENCE_SA} target="_blank" rel="noreferrer">CC BY-SA 4.0</a>)</>}</Fragment>)}. Лицензия остальных — <a href={LICENCE} target="_blank" rel="noreferrer">CC BY 4.0</a>, модели переработаны.</p></details><span>3D: Blender 5.2 · WebGL: three.js</span></footer>
    </section>
  );
}
