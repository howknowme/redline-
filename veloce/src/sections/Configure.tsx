import { rigFor, SLOTS } from '../data/rigs';
import { useState } from 'react';
import { byId } from '../data/cars';
import { defaults, encode, saveBuild, useStore, type Config, type Finish, type Studio, type Wheel } from '../store';
import { stage } from '../lib/stage';
import { Btn } from '../ui/bits';

const PAINTS: [string, string][] = [['#c4060c', 'Guards Red'], ['#f05a00', 'Lava Orange'], ['#f5c400', 'Racing Yellow'], ['#1c7a3e', 'Python Green'], ['#0b3fae', 'Shark Blue'], ['#3d1a6b', 'Ultraviolet'], ['#d9d9d6', 'Ice Grey'], ['#e9e8e4', 'White'], ['#5b6066', 'Arctic Grey'], ['#0c0d10', 'Jet Black']];
const RIMS: [string, string][] = [['#8d9095', 'Заводской'], ['#c3c6cb', 'Серебро'], ['#111214', 'Чёрный'], ['#a5803e', 'Neodyme'], ['#1f3f8f', 'Синий'], ['#b0141c', 'Красный']];
const CALS: [string, string][] = [['#c8102e', 'Красный'], ['#e2b007', 'Жёлтый · PCCB'], ['#0c0c0e', 'Чёрный'], ['#8fd32a', 'Acid Green'], ['#1b52c4', 'Синий']];
const CABS: [string, string][] = [['#16161a', 'Чёрный'], ['#5a1218', 'Bordeaux'], ['#6a4427', 'Cohiba'], ['#8c8a84', 'Crayon'], ['#1c2a44', 'Graphite Blue']];
const FIN: [Finish, string][] = [['gloss', 'Глянец'], ['metallic', 'Металлик'], ['matte', 'Матовый']];
const wheelsOf = (id: string): [Wheel, string][] => SLOTS.map((s, i) => [s, rigFor(id).wheels[i][1]]);
const ST: [Studio, string][] = [['softbox', 'Софтбоксы'], ['tunnel', 'Световой тоннель'], ['sunset', 'Закат'], ['night', 'Ночь']];

function Swatches({ list, value, onPick, label }: { list: [string, string][]; value: string; onPick: (c: string) => void; label: string }) {
  const cur = list.find(([c]) => c === value);
  return <fieldset><legend>{label}<b>{cur?.[1] ?? value.toUpperCase()}</b></legend><div className="sw">{list.map(([c, n]) => <button key={c} type="button" style={{ background: c }} className={c === value ? 'on' : ''} aria-pressed={c === value} aria-label={n} title={n} onClick={() => onPick(c)} />)}
    <label className="any" title="Свой цвет"><input type="color" value={value} aria-label={`${label}: свой цвет`} onChange={(e) => onPick(e.target.value)} /></label></div></fieldset>;
}
function Seg<T extends string>({ list, value, onPick, label }: { list: [T, string][]; value: T; onPick: (v: T) => void; label: string }) { return <fieldset><legend>{label}</legend><div className="seg">{list.map(([v, n]) => <button key={v} type="button" aria-pressed={v === value} className={v === value ? 'on' : ''} onClick={() => onPick(v)}>{n}</button>)}</div></fieldset>; }

export function Configure() {
  const { config: c, setConfig, carId, doors, hood, lights, interior, set, webgl } = useStore(); const car = byId(carId); const [tab, setTab] = useState<'body' | 'wheels' | 'cabin' | 'studio'>('body'); const [msg, setMsg] = useState(''); const say = (t: string) => { setMsg(t); setTimeout(() => setMsg(''), 2200); };
  const up = (p: Partial<Config>) => setConfig(p);
  const paints: [string, string][] = PAINTS.some(([x]) => x === car.color) ? PAINTS : [[car.color, car.paint], ...PAINTS.slice(0, 9)];
  const share = async () => { const u = encode(carId, c); history.replaceState(null, '', u); try { await navigator.clipboard.writeText(u); say('Ссылка скопирована'); } catch { say('Ссылка — в адресной строке'); } };
  const shot = () => stage.shot?.((src) => {
    const k = document.createElement('canvas'); k.width = src.width; k.height = src.height; const g = k.getContext('2d') as CanvasRenderingContext2D; const { width: w, height: h } = k; const r = g.createRadialGradient(w * .5, h * .42, 0, w * .5, h * .5, Math.max(w, h) * .72); r.addColorStop(0, car.theme.glow); r.addColorStop(.45, car.theme.mid); r.addColorStop(1, car.theme.deep); g.fillStyle = r; g.fillRect(0, 0, w, h);
    g.fillStyle = 'rgba(255,255,255,.16)'; g.textAlign = 'center'; let fs = h * .4; g.font = `400 ${fs}px "Bodoni Moda Variable"`; fs *= Math.min(1, (w * .94) / g.measureText(car.word).width); g.font = `400 ${fs}px "Bodoni Moda Variable"`; g.fillText(car.word, w / 2, h * .46); g.drawImage(src, 0, 0);
    g.textAlign = 'left'; g.fillStyle = '#fff'; g.font = `500 ${h * .022}px "Manrope Variable"`; g.fillText(`VELOCE  —  ${car.brand} ${car.model}`, w * .035, h * .95);
    k.toBlob((b) => { if (!b) return; const a = document.createElement('a'); a.href = URL.createObjectURL(b); a.download = `veloce-${carId}.png`; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 4000); say('Снимок сохранён'); }, 'image/png');
  });
  const reset = () => { stage.yaw = stage.pitch = stage.vyaw = stage.vpitch = stage.zoom = 0; stage.look = { yaw: 0, pitch: 0 }; set({ interior: false, doors: false, hood: false }); };
  return (
    <section id="configure" className={`cfg ${interior ? 'inside' : ''}`} aria-label="Конфигуратор"><div className="pin">
      <div className="cfg-p glass" data-ui data-lenis-prevent>
        <header><p className="eyebrow">Конфигуратор</p><h2>Make it <em>yours</em></h2></header>
        <div className="tabs" role="tablist">{([['body', 'Кузов'], ['wheels', 'Колёса'], ['cabin', 'Салон'], ['studio', 'Студия']] as const).map(([k, n]) => <button key={k} role="tab" aria-selected={tab === k} className={tab === k ? 'on' : ''} onClick={() => { setTab(k); if (k === 'wheels') { stage.yaw = -26; stage.vyaw = 0; } }}>{n}</button>)}</div>
        <div className="body" key={tab}>
          {tab === 'body' && <><Swatches label="Цвет кузова" list={paints} value={c.color} onPick={(color) => up({ color })} /><Seg label="Покрытие" list={FIN} value={c.finish} onPick={(finish) => up({ finish })} />
            <label className="tg"><input type="checkbox" checked={c.carbon} onChange={(e) => up({ carbon: e.target.checked })} /><i />Карбоновая крыша, зеркала и крыло</label><label className="tg"><input type="checkbox" checked={c.wing} onChange={(e) => up({ wing: e.target.checked })} /><i />Заднее антикрыло</label></>}
          {tab === 'wheels' && <><Seg label="Диски" list={wheelsOf(carId)} value={c.wheel} onPick={(wheel) => up({ wheel })} /><Swatches label="Цвет дисков" list={RIMS} value={c.rim} onPick={(rim) => up({ rim })} /><Swatches label="Суппорты" list={CALS} value={c.caliper} onPick={(caliper) => up({ caliper })} /></>}
          {tab === 'cabin' && <><Swatches label="Кожа салона" list={CABS} value={c.cabin} onPick={(cabin) => up({ cabin })} /><fieldset><legend>Тонировка<b>{Math.round(c.tint * 100)} %</b></legend><input type="range" min={0} max={1} step={.01} value={c.tint} aria-label="Тонировка стёкол" onChange={(e) => up({ tint: +e.target.value })} style={{ ['--k' as string]: c.tint }} /></fieldset><Btn small ghost onClick={() => set({ interior: !interior, doors: false, hood: false })}>{interior ? 'Exterior View' : 'Interior View'}</Btn></>}
          {tab === 'studio' && <Seg label="Освещение" list={ST} value={c.studio} onPick={(studio) => up({ studio })} />}
        </div>
        <footer><button className="lnk" onClick={() => { saveBuild(carId, c); say('Конфигурация сохранена'); }}>Сохранить</button><button className="lnk" onClick={share}>Поделиться</button><button className="lnk" onClick={shot} disabled={!webgl}>Скриншот</button><button className="lnk" onClick={() => up(defaults(carId))}>Сброс</button></footer>
        <p className={`toast ${msg ? 'on' : ''}`} role="status">{msg}</p>
      </div>
      <div className="cfg-b" data-ui>
        <Btn small ghost on={doors} disabled={interior} onClick={() => set({ doors: !doors })}>{doors ? 'Close Doors' : 'Open Doors'}</Btn><Btn small ghost on={hood} onClick={() => set({ hood: !hood })}>{hood ? 'Close Hood' : 'Open Hood'}</Btn><Btn small ghost on={lights} onClick={() => set({ lights: !lights })}>{lights ? 'Lights Off' : 'Lights On'}</Btn>
        <Btn small ghost on={interior} onClick={() => { stage.look = { yaw: 0, pitch: 0 }; set({ interior: true, doors: false, hood: false }); }}>Interior View</Btn><Btn small ghost on={!interior} onClick={() => set({ interior: false })}>Exterior View</Btn><Btn small ghost onClick={reset}>Reset Camera</Btn>
      </div>
    </div></section>
  );
}
