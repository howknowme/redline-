/** Exploded-view choreography and component descriptions. Vectors: x — к корме, y — вверх, z — влево. */
export interface Move { t: [number, number, number]; r?: [number, number, number]; a: number; b: number }
export type Moves = Record<string, Move>;

export const MOVES: Moves = {
  Hood: { t: [-.55, .95, 0], r: [0, 0, .22], a: 0, b: .42 },
  Door_Left: { t: [-.12, .02, 1.15], r: [0, -.95, 0], a: .04, b: .50 },
  Door_Right: { t: [-.12, .02, -1.15], r: [0, .95, 0], a: .04, b: .50 },
  RearWing: { t: [.62, 1.35, 0], a: .06, b: .52 },
  Trunk: { t: [.52, .98, 0], r: [0, 0, -.16], a: .12, b: .58 },
  Headlights: { t: [-1.25, .42, 0], a: .16, b: .60 },
  Taillights: { t: [1.45, .46, 0], a: .16, b: .60 },
  FrontBumper: { t: [-1.0, 0, 0], a: .14, b: .62 },
  RearBumper: { t: [1.55, 0, 0], a: .14, b: .62 },
  Fenders: { t: [-.42, .78, 0], a: .24, b: .72 },
  Body: { t: [0, 1.38, 0], a: .34, b: .88 },
  Engine: { t: [.62, .30, 0], a: .52, b: 1 },
  Transmission: { t: [.10, .02, 0], a: .52, b: 1 },
  Exhaust: { t: [1.02, -.02, 0], a: .46, b: .95 },
  Interior: { t: [0, .52, 0], a: .48, b: .98 },
  Steering_Wheel: { t: [.04, .66, 0], a: .48, b: .98 },
};
for (const [c, s] of [['L', 1], ['R', -1]] as const)
  for (const ax of ['F', 'R']) {
    MOVES[`Tyre_${ax}${c}`] = { t: [0, 0, 1.12 * s], a: .08, b: .55 };
    MOVES[`Rim_${ax}${c}`] = { t: [0, 0, .86 * s], a: .08, b: .55 };
    MOVES[`Disc_${ax}${c}`] = { t: [0, 0, .46 * s], a: .20, b: .66 };
    MOVES[`Caliper_${ax}${c}`] = { t: [0, 0, .28 * s], a: .24, b: .70 };
  }

export interface Component {
  id: string; title: string; ru: string; parts: string[]; anchor: string; offset?: [number, number, number];
  text: string; facts: [string, string][]; view: { az: number; el: number; r: number };
}

const brakes = ['Disc_FL', 'Disc_FR', 'Disc_RL', 'Disc_RR', 'Caliper_FL', 'Caliper_FR', 'Caliper_RL', 'Caliper_RR'];

const porsche: Component[] = [
  { id: 'aero', title: 'Aerodynamics', ru: 'Аэродинамика', parts: ['RearWing', 'FrontBumper', 'RearBumper', 'Trunk', 'Hood', 'Fenders'], anchor: 'RearWing', view: { az: 42, el: 14, r: 4.6 },
    text: 'Активное антикрыло на «лебединых шеях» с системой DRS и подвижные элементы в переднем диффузоре. Верхняя кромка крыла впервые выше крыши серийного Porsche.', facts: [['Прижимная сила, 285 км/ч', '860 кг'], ['на 200 км/ч', '409 кг'], ['DRS', 'гидропривод']] },
  { id: 'engine', title: 'Engine', ru: 'Двигатель', parts: ['Engine', 'Exhaust'], anchor: 'Engine', view: { az: 52, el: 16, r: 3.0 },
    text: 'Атмосферная оппозитная «шестёрка» с шестью индивидуальными дросселями, сухим картером и распредвалами с агрессивным профилем кулачков.', facts: [['Рабочий объём', '3996 см³'], ['Мощность', '525 PS при 8500'], ['Отсечка', '9000 об/мин']] },
  { id: 'transmission', title: 'Transmission', ru: 'Трансмиссия', parts: ['Transmission'], anchor: 'Transmission', view: { az: 16, el: 24, r: 3.0 },
    text: 'Семиступенчатая PDK с укороченной главной парой. Воздухозаборники в днище охлаждают её на треке.', facts: [['Тип', '7-ст. PDK'], ['Привод', 'задний'], ['Дифференциал', 'PTV Plus, электронный']] },
  { id: 'suspension', title: 'Suspension', ru: 'Подвеска', parts: ['Suspension'], anchor: 'Suspension', offset: [-1.2, .1, .5], view: { az: -34, el: 12, r: 3.2 },
    text: 'Двухрычажная передняя ось с каплевидными в сечении рычагами: они создают до 40 кг прижимной силы. Отбой и сжатие настраиваются с руля.', facts: [['Спереди', 'двойные поперечные рычаги'], ['Сзади', 'многорычажная'], ['Регулировка', 'отбой / сжатие, с руля']] },
  { id: 'brakes', title: 'Braking System', ru: 'Тормозная система', parts: brakes, anchor: 'Disc_FL', view: { az: -24, el: 6, r: 2.7 },
    text: 'Вентилируемые перфорированные диски и моноблочные суппорты: шесть поршней спереди, четыре сзади.', facts: [['Диски спереди', '408 мм'], ['Диски сзади', '380 мм'], ['Опция', 'карбон-керамика PCCB']] },
  { id: 'chassis', title: 'Chassis', ru: 'Шасси', parts: ['Chassis'], anchor: 'Chassis', offset: [.1, -.1, .7], view: { az: -28, el: 26, r: 4.8 },
    text: 'У 911 нет карбонового монокока: силовая структура — алюминиево-стальной кузов. Большой центральный радиатор вместо трёх освободил место для активной аэродинамики.', facts: [['Структура', 'алюминий и сталь'], ['Колёсная база', '2457 мм'], ['Масса (DIN)', '1450 кг']] },
  { id: 'interior', title: 'Interior', ru: 'Интерьер', parts: ['Interior', 'Steering_Wheel'], anchor: 'Interior', offset: [-.1, .2, 0], view: { az: 28, el: 30, r: 3.4 },
    text: 'Карбоновые ковши, алькантара и руль с четырьмя вращающимися переключателями: шасси, ESC, дифференциал, режим.', facts: [['Сиденья', 'карбоновые ковши'], ['Каркас', 'Clubsport'], ['Тахометр', 'аналоговый, в центре']] },
];

export const COMPONENTS: Record<string, Component[]> = { 'porsche-911-gt3-rs': porsche };
export const componentsFor = (id: string) => COMPONENTS[id] ?? porsche;
