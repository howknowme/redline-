export type EngineKind = 'Атмосферный' | 'Турбо' | 'Гибрид';
export type Drive = 'Задний' | 'Полный';
export type CarClass = 'Трек' | 'Суперкар' | 'Гиперкар' | 'Гран-туризмо' | 'Классика';

export interface Theme {
  glow: string; mid: string; deep: string; ink: string; accent: string; type: string;
  key: string; rim: string;
}
export interface Car {
  id: string; brand: string; word: string; model: string; year: number; paint: string; color: string; metallic: number;
  engine: string; kind: EngineKind; drive: Drive; cls: CarClass; gearbox: string;
  ps: number; nm: number; rpm: number; t100: number; t200: number; vmax: number; kg: number;
  /** speed at redline in every gear — approximation used by the acceleration model */
  gears: number[];
  map: [number, number];
  theme: Theme; note: string; estimated?: string;
}

const T = (glow: string, mid: string, deep: string, accent: string, type = 'rgba(255,255,255,.92)', key = '#ffffff', rim = '#ffe9dc'): Theme => ({ glow, mid, deep, ink: '#ffffff', accent, type, key, rim });

export const CARS: Car[] = [
  { id: 'porsche-911-gt3-rs', brand: 'Porsche', word: 'PORSCHE', model: '911 GT3 RS', year: 2022, paint: 'Guards Red', color: '#c4060c', metallic: 0,
    engine: '4.0L Naturally Aspirated Flat-Six', kind: 'Атмосферный', drive: 'Задний', cls: 'Трек', gearbox: '7-ст. PDK',
    ps: 525, nm: 465, rpm: 9000, t100: 3.2, t200: 10.6, vmax: 296, kg: 1450, gears: [68, 112, 150, 189, 228, 264, 296], map: [.84, .40],
    theme: T('#f0342c', '#b80d14', '#4d0206', '#ffb199'), note: 'Гоночный автомобиль с номерами: 860 кг прижимной силы на 285 км/ч и мотор, который живёт до 9000 об/мин.' },
  { id: 'lamborghini-revuelto', brand: 'Lamborghini', word: 'REVUELTO', model: 'Revuelto', year: 2023, paint: 'Arancio', color: '#f05a00', metallic: .15,
    engine: '6.5L V12 Hybrid', kind: 'Гибрид', drive: 'Полный', cls: 'Суперкар', gearbox: '8-ст. DCT',
    ps: 1015, nm: 725, rpm: 9500, t100: 2.5, t200: 7.0, vmax: 350, kg: 1772, gears: [82, 125, 170, 215, 258, 300, 330, 350], map: [.63, .83],
    theme: T('#ff8a1f', '#d94e00', '#5a1800', '#ffd9a8'), note: 'Атмосферный V12 и три электромотора: первый гибридный флагман из Сант-Агаты.' },
  { id: 'ferrari-sf90-stradale', brand: 'Ferrari', word: 'FERRARI', model: 'SF90 Stradale', year: 2019, paint: 'Rosso Corsa', color: '#d00a0a', metallic: .05,
    engine: '4.0L V8 Biturbo Hybrid', kind: 'Гибрид', drive: 'Полный', cls: 'Суперкар', gearbox: '8-ст. DCT',
    ps: 1000, nm: 800, rpm: 8000, t100: 2.5, t200: 6.7, vmax: 340, kg: 1570, gears: [75, 115, 158, 202, 246, 290, 322, 340], map: [.72, .72],
    theme: T('#ff4b32', '#a80a12', '#2f0207', '#ffd36b'), note: 'Тысяча сил, три электромотора и 390 кг прижимной силы на 250 км/ч.' },
  { id: 'bmw-m4-competition', brand: 'BMW', word: 'BMW M4', model: 'M4 Competition', year: 2021, paint: 'Isle of Man Green', color: '#0f6b46', metallic: .6,
    engine: '3.0L Biturbo Inline-Six', kind: 'Турбо', drive: 'Задний', cls: 'Гран-туризмо', gearbox: '8-ст. автомат',
    ps: 510, nm: 650, rpm: 7200, t100: 3.9, t200: 12.6, vmax: 290, kg: 1725, gears: [55, 88, 132, 172, 214, 258, 290], map: [.36, .56],
    theme: T('#27a06f', '#0c5a3d', '#03211a', '#b9f0d4'), note: 'Рядная шестёрка S58 с двумя турбинами. 290 км/ч — с пакетом M Driver’s Package.' },
  { id: 'nissan-gt-r-r35', brand: 'Nissan', word: 'GODZILLA', model: 'GT-R R35 Nismo', year: 2015, paint: 'Midnight Purple', color: '#4a1f8a', metallic: .75,
    engine: '3.8L Twin-Turbo V6', kind: 'Турбо', drive: 'Полный', cls: 'Гран-туризмо', gearbox: '6-ст. DCT',
    ps: 600, nm: 652, rpm: 7000, t100: 2.7, t200: 9.8, vmax: 315, kg: 1720, gears: [63, 104, 150, 197, 254, 315], map: [.48, .36],
    theme: T('#8c4de0', '#43188a', '#150433', '#e3c8ff'), estimated: 'Разгон — оценка независимых тестов: Nissan публикует его не для всех рынков.', note: 'VR38DETT с турбинами от гоночной GT3 и карбоновым крылом. Мотор собирает вручную один мастер-такуми.' },
  { id: 'mclaren-720s', brand: 'McLaren', word: 'McLAREN', model: '720S', year: 2017, paint: 'Papaya Orange', color: '#ff7a00', metallic: .1,
    engine: '4.0L Twin-Turbo V8', kind: 'Турбо', drive: 'Задний', cls: 'Суперкар', gearbox: '7-ст. SSG',
    ps: 720, nm: 770, rpm: 8100, t100: 2.9, t200: 7.8, vmax: 341, kg: 1419, gears: [72, 112, 156, 205, 256, 305, 341], map: [.80, .66],
    theme: T('#ffa23a', '#e06a00', '#5c2500', '#fff0d2'), note: 'Карбоновый монокок Monocage II и кузов, спрятавший воздухозаборники в дверях.' },
  { id: 'mercedes-amg-gt', brand: 'Mercedes-AMG', word: 'AMG GT', model: 'GT C', year: 2019, paint: 'Obsidian Black', color: '#0b0c0f', metallic: .7,
    engine: '4.0L V8 Biturbo', kind: 'Турбо', drive: 'Задний', cls: 'Гран-туризмо', gearbox: '7-ст. DCT',
    ps: 557, nm: 680, rpm: 7000, t100: 3.7, t200: 11.6, vmax: 317, kg: 1625, gears: [66, 103, 146, 192, 238, 280, 317], map: [.24, .50],
    theme: T('#8d949e', '#3b4048', '#0c0e12', '#e9edf2'), estimated: '0–200 км/ч — оценка по независимым тестам.', note: 'Длинный капот, V8 с турбинами в развале и коробка на задней оси: гран-туризмо из Аффальтербаха.' },
  { id: 'audi-r8-v10', brand: 'Audi', word: 'AUDI R8', model: 'R8 V10 performance', year: 2019, paint: 'Vegas Yellow', color: '#f5c400', metallic: .05,
    engine: '5.2L Naturally Aspirated V10', kind: 'Атмосферный', drive: 'Полный', cls: 'Суперкар', gearbox: '7-ст. S tronic',
    ps: 620, nm: 580, rpm: 8700, t100: 3.1, t200: 10.1, vmax: 331, kg: 1670, gears: [78, 118, 160, 206, 250, 294, 331], map: [.54, .58],
    theme: T('#ffd83d', '#d99f00', '#573a00', '#fff6cf'), note: 'Последний атмосферный V10 из Неккарзульма.' },
  { id: 'bugatti-chiron', brand: 'Bugatti', word: 'BUGATTI', model: 'Chiron', year: 2016, paint: 'French Racing Blue', color: '#0a4fc0', metallic: .4,
    engine: '8.0L Quad-Turbo W16', kind: 'Турбо', drive: 'Полный', cls: 'Гиперкар', gearbox: '7-ст. DSG',
    ps: 1500, nm: 1600, rpm: 6700, t100: 2.4, t200: 6.1, vmax: 420, kg: 1996, gears: [102, 150, 205, 262, 322, 380, 420], map: [.40, .74],
    theme: T('#3f8cff', '#0c3f9e', '#03102f', '#cfe2ff'), note: 'Шестнадцать цилиндров, четыре турбины, 420 км/ч с электронным ограничителем.' },
  { id: 'koenigsegg-jesko', brand: 'Koenigsegg', word: 'JESKO', model: 'Jesko', year: 2021, paint: 'Pearl White', color: '#e6e4de', metallic: .2,
    engine: '5.0L Twin-Turbo V8', kind: 'Турбо', drive: 'Задний', cls: 'Гиперкар', gearbox: '9-ст. LST',
    ps: 1280, nm: 1000, rpm: 8500, t100: 2.5, t200: 5.8, vmax: 480, kg: 1420, gears: [92, 132, 176, 222, 272, 326, 380, 432, 480], map: [.92, .90],
    theme: T('#dcd8cf', '#9b968c', '#36332e', '#ffffff', 'rgba(255,255,255,.95)'), estimated: '0–100 км/ч и максимальная скорость — оценка: официальных цифр Koenigsegg не публикует.', note: '1280 л.с. на бензине и 1600 — на E85. Коробка LST переключается через любую передачу.' },
  { id: 'toyota-supra-mk4', brand: 'Toyota', word: 'SUPRA', model: 'Supra MK4', year: 1993, paint: 'Royal Blue', color: '#1a3fc0', metallic: .5,
    engine: '3.0L Twin-Turbo Inline-Six', kind: 'Турбо', drive: 'Задний', cls: 'Классика', gearbox: '6-ст. механика',
    ps: 330, nm: 440, rpm: 6800, t100: 5.1, t200: 18.5, vmax: 250, kg: 1550, gears: [60, 98, 142, 190, 250], map: [.30, .12],
    theme: T('#4c74f0', '#1b3190', '#070e33', '#cdd8ff'), note: '2JZ-GTE: чугунный блок, ставший легендой тюнинга.' },
  { id: 'pagani-huayra', brand: 'Pagani', word: 'PAGANI', model: 'Huayra', year: 2011, paint: 'Carbon Silver', color: '#8b9096', metallic: .85,
    engine: '6.0L Twin-Turbo V12', kind: 'Турбо', drive: 'Задний', cls: 'Гиперкар', gearbox: '7-ст. AMT',
    ps: 730, nm: 1000, rpm: 6500, t100: 3.0, t200: 9.2, vmax: 383, kg: 1350, gears: [78, 122, 172, 226, 280, 332, 383], map: [.60, .90],
    theme: T('#b9bfc6', '#6d747d', '#20242a', '#ffffff'), estimated: 'Время разгона — оценка независимых тестов.', note: 'Карбо-титановый монокок и активная аэродинамика из четырёх подвижных элементов.' },
];

export const byId = (id: string) => CARS.find((c) => c.id === id) ?? CARS[0];
export const fmt = (n: number) => n.toLocaleString('ru-RU');
