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
    text: 'Большое неподвижное антикрыло, жабры над передними колёсами и воздуховоды NACA на капоте: они охлаждают тормоза, не добавляя сопротивления.', facts: [['Антикрыло', 'регулируемый угол'], ['Капот', 'воздуховоды NACA'], ['Крылья', 'жабры над колёсами']] },
  { id: 'engine', title: 'Engine', ru: 'Двигатель', parts: ['Engine', 'Exhaust'], anchor: 'Engine', view: { az: 52, el: 16, r: 3.0 },
    text: 'Атмосферная оппозитная «шестёрка» с сухим картером и жёстким приводом клапанов без гидрокомпенсаторов.', facts: [['Рабочий объём', '3996 см³'], ['Мощность', '520 PS при 8250'], ['Отсечка', '9000 об/мин']] },
  { id: 'transmission', title: 'Transmission', ru: 'Трансмиссия', parts: ['Transmission'], anchor: 'Transmission', view: { az: 16, el: 24, r: 3.0 },
    text: 'Семиступенчатая PDK с короткими передачами и мгновенным переключением стоит перед двигателем, у задней оси.', facts: [['Тип', '7-ст. PDK'], ['Привод', 'задний'], ['Дифференциал', 'PTV Plus, электронный']] },
  { id: 'suspension', title: 'Suspension', ru: 'Подвеска', parts: ['Suspension'], anchor: 'Suspension', offset: [-1.2, .1, .5], view: { az: -34, el: 12, r: 3.2 },
    text: 'Все шарниры подвески — шаровые, без резины, как на гоночном 911 GT3 Cup. Задние колёса подруливают.', facts: [['Спереди', 'McPherson'], ['Сзади', 'многорычажная'], ['Задняя ось', 'подруливающая']] },
  { id: 'brakes', title: 'Braking System', ru: 'Тормозная система', parts: brakes, anchor: 'Disc_FL', view: { az: -24, el: 6, r: 2.7 },
    text: 'Вентилируемые перфорированные диски и моноблочные суппорты: шесть поршней спереди, четыре сзади.', facts: [['Диски спереди', '380 мм'], ['Диски сзади', '380 мм'], ['Опция', 'карбон-керамика PCCB']] },
  { id: 'chassis', title: 'Chassis', ru: 'Шасси', parts: ['Chassis'], anchor: 'Chassis', offset: [.1, -.1, .7], view: { az: -28, el: 26, r: 4.8 },
    text: 'У 911 нет карбонового монокока: силовая структура — алюминиево-стальной кузов. Крыша из магния снижает центр тяжести.', facts: [['Структура', 'алюминий и сталь'], ['Колёсная база', '2456 мм'], ['Масса (DIN)', '1430 кг']] },
  { id: 'interior', title: 'Interior', ru: 'Интерьер', parts: ['Interior', 'Steering_Wheel', 'Dashboard', 'Seats'], anchor: 'Dashboard', offset: [-.1, .2, 0], view: { az: 28, el: 30, r: 3.4 },
    text: 'Карбоновые ковши, алькантара и каркас безопасности. Салон на 3D-модели выполнен по мотивам, а не один в один.', facts: [['Сиденья', 'карбоновые ковши'], ['Каркас', 'Clubsport'], ['Тахометр', 'аналоговый, в центре']] },
];

const supra: Component[] = [
  { id: 'aero', title: 'Aerodynamics', ru: 'Аэродинамика', parts: ['RearWing', 'FrontBumper', 'RearBumper', 'Trunk', 'Hood', 'Fenders'], anchor: 'RearWing', view: { az: 42, el: 14, r: 4.6 },
    text: 'Гладкий кузов без резких граней и высокое заднее антикрыло: силуэт, который узнают с первого взгляда.', facts: [['Антикрыло', 'высокое, на боковых стойках'], ['Стоп-сигнал', 'в кромке крыла'], ['Длина', '4514 мм']] },
  { id: 'engine', title: 'Engine', ru: 'Двигатель', parts: ['Engine', 'Exhaust', 'Cooling', 'Ancillaries'], anchor: 'Engine', view: { az: -46, el: 20, r: 3.0 },
    text: '2JZ-GTE: рядная шестёрка с чугунным блоком и двумя последовательными турбинами. Первая работает с низких оборотов, вторая подключается примерно к 4000 об/мин.', facts: [['Рабочий объём', '2997 см³'], ['Мощность', '330 PS (экспорт)'], ['Наддув', '2 турбины, последовательно']] },
  { id: 'transmission', title: 'Transmission', ru: 'Трансмиссия', parts: ['Transmission'], anchor: 'Transmission', view: { az: -28, el: 24, r: 3.0 },
    text: 'Шестиступенчатая механическая Getrag V160 и самоблокирующийся дифференциал Torsen на задней оси.', facts: [['Тип', '6-ст. механика V160'], ['Привод', 'задний'], ['Дифференциал', 'Torsen']] },
  { id: 'suspension', title: 'Suspension', ru: 'Подвеска', parts: ['Suspension'], anchor: 'Suspension', offset: [-1.2, .1, .5], view: { az: -34, el: 12, r: 3.2 },
    text: 'Двойные поперечные рычаги на всех четырёх колёсах. Многие детали — из алюминия.', facts: [['Спереди', 'двойные поперечные рычаги'], ['Сзади', 'двойные поперечные рычаги'], ['Привод колёс', 'задний']] },
  { id: 'brakes', title: 'Braking System', ru: 'Тормозная система', parts: brakes, anchor: 'Disc_FL', view: { az: -24, el: 6, r: 2.7 },
    text: 'Вентилируемые диски на обеих осях и четырёхпоршневые суппорты спереди.', facts: [['Диски спереди', '323 мм'], ['Диски сзади', '324 мм'], ['Суппорты', '4 / 2 поршня']] },
  { id: 'chassis', title: 'Chassis', ru: 'Шасси', parts: ['Chassis'], anchor: 'Chassis', offset: [.1, -.1, .7], view: { az: -28, el: 26, r: 4.8 },
    text: 'Укороченная база и мотор, сдвинутый к салону. Капот и часть деталей подвески алюминиевые.', facts: [['Структура', 'стальной несущий кузов'], ['Колёсная база', '2550 мм'], ['Масса', 'около 1550 кг']] },
  { id: 'interior', title: 'Interior', ru: 'Интерьер', parts: ['Interior', 'Steering_Wheel', 'Dashboard', 'Seats'], anchor: 'Dashboard', offset: [-.1, .2, 0], view: { az: 28, el: 30, r: 3.4 },
    text: 'Кокпит развёрнут к водителю дугой: приборы, климат и рычаг коробки собраны под левой рукой.', facts: [['Посадка', '2 + 2'], ['Приборы', 'аналоговые'], ['Консоль', 'развёрнута к водителю']] },
];

const gtr: Component[] = [
  { id: 'aero', title: 'Aerodynamics', ru: 'Аэродинамика', parts: ['RearWing', 'FrontBumper', 'RearBumper', 'Trunk', 'Hood', 'Fenders'], anchor: 'RearWing', view: { az: 42, el: 14, r: 4.6 },
    text: 'Карбоновое крыло, расширенный бампер и канал для воздуха вдоль колёс. Прижимной силы на 100 кг больше, чем у обычной GT-R, на 300 км/ч.', facts: [['Прижимная сила', '+100 кг при 300 км/ч'], ['Антикрыло', 'карбон, фиксированное'], ['Днище', 'закрытое, с диффузором']] },
  { id: 'engine', title: 'Engine', ru: 'Двигатель', parts: ['Engine', 'Exhaust'], anchor: 'Engine', view: { az: -46, el: 20, r: 3.0 },
    text: 'VR38DETT собирает вручную один мастер-такуми, его имя выбито на табличке. Для Nismo взяли крупные турбины гоночной GT-R GT3 и свои карты зажигания.', facts: [['Рабочий объём', '3799 см³'], ['Мощность', '600 PS при 6800'], ['Крутящий момент', '652 Нм']] },
  { id: 'transmission', title: 'Transmission', ru: 'Трансмиссия', parts: ['Transmission'], anchor: 'Transmission', view: { az: -28, el: 24, r: 3.0 },
    text: 'Коробка с двумя сцеплениями стоит сзади, в блоке с дифференциалом. Момент вперёд возвращает второй карданный вал.', facts: [['Тип', '6-ст. DCT, трансэксл'], ['Привод', 'полный ATTESA E-TS'], ['Валы', 'два карданных']] },
  { id: 'suspension', title: 'Suspension', ru: 'Подвеска', parts: ['Suspension'], anchor: 'Suspension', offset: [-1.2, .1, .5], view: { az: -34, el: 12, r: 3.2 },
    text: 'Адаптивные амортизаторы Bilstein DampTronic с тремя режимами. Подрамники крепятся к кузову в шести точках.', facts: [['Спереди', 'двойные поперечные рычаги'], ['Сзади', 'многорычажная'], ['Амортизаторы', 'Bilstein DampTronic']] },
  { id: 'brakes', title: 'Braking System', ru: 'Тормозная система', parts: brakes, anchor: 'Disc_FL', view: { az: -24, el: 6, r: 2.7 },
    text: 'Плавающие диски Brembo и моноблочные суппорты: шесть поршней спереди, четыре сзади.', facts: [['Диски спереди', '390 мм'], ['Диски сзади', '380 мм'], ['Суппорты', '6 / 4 поршня']] },
  { id: 'chassis', title: 'Chassis', ru: 'Шасси', parts: ['Chassis'], anchor: 'Chassis', offset: [.1, -.1, .7], view: { az: -28, el: 26, r: 4.8 },
    text: 'Платформа Premium Midship: мотор сдвинут за переднюю ось, коробка уравновешивает его сзади.', facts: [['Структура', 'сталь, алюминий, карбон'], ['Колёсная база', '2780 мм'], ['Масса', '1720 кг']] },
  { id: 'interior', title: 'Interior', ru: 'Интерьер', parts: ['Interior', 'Steering_Wheel', 'Dashboard', 'Seats'], anchor: 'Dashboard', offset: [-.1, .2, 0], view: { az: 28, el: 30, r: 3.4 },
    text: 'Карбоновые ковши и руль в алькантаре с красной меткой нуля. Панель на 3D-модели упрощена.', facts: [['Посадка', '2 + 2'], ['Сиденья', 'карбоновые ковши'], ['Руль', 'алькантара, метка «12 часов»']] },
];

const amg: Component[] = [
  { id: 'aero', title: 'Aerodynamics', ru: 'Аэродинамика', parts: ['RearWing', 'FrontBumper', 'RearBumper', 'Trunk', 'Hood', 'Fenders'], anchor: 'RearWing', view: { az: 42, el: 14, r: 4.6 },
    text: 'Активные жалюзи за решёткой открываются, только когда нужно охлаждение. Сзади — неподвижное антикрыло с регулируемой плоскостью.', facts: [['Решётка', 'Panamericana, вертикальная'], ['Антикрыло', 'неподвижное, регулируемое'], ['Жалюзи', 'AIRPANEL, активные']] },
  { id: 'engine', title: 'Engine', ru: 'Двигатель', parts: ['Engine', 'Exhaust'], anchor: 'Engine', view: { az: -46, el: 20, r: 3.0 },
    text: 'M178: V8 с турбинами внутри развала блока. Короткий путь газов ускоряет отклик, а сухой картер позволил опустить мотор.', facts: [['Рабочий объём', '3982 см³'], ['Мощность', '585 PS'], ['Крутящий момент', '700 Нм']] },
  { id: 'transmission', title: 'Transmission', ru: 'Трансмиссия', parts: ['Transmission'], anchor: 'Transmission', view: { az: -28, el: 24, r: 3.0 },
    text: 'Коробка с двумя сцеплениями вынесена на заднюю ось и связана с двигателем карбоновым валом в алюминиевой трубе.', facts: [['Тип', '7-ст. DCT, трансэксл'], ['Привод', 'задний'], ['Дифференциал', 'электронный']] },
  { id: 'suspension', title: 'Suspension', ru: 'Подвеска', parts: ['Suspension'], anchor: 'Suspension', offset: [-1.2, .1, .5], view: { az: -34, el: 12, r: 3.2 },
    text: 'Кованые алюминиевые рычаги на обеих осях. В версии R задние колёса подруливают.', facts: [['Спереди', 'двойные поперечные рычаги'], ['Сзади', 'двойные поперечные рычаги'], ['Задняя ось', 'управляемая']] },
  { id: 'brakes', title: 'Braking System', ru: 'Тормозная система', parts: brakes, anchor: 'Disc_FL', view: { az: -24, el: 6, r: 2.7 },
    text: 'Составные перфорированные диски; карбон-керамика доступна как опция.', facts: [['Диски спереди', '390 мм'], ['Диски сзади', '360 мм'], ['Опция', 'карбон-керамика']] },
  { id: 'chassis', title: 'Chassis', ru: 'Шасси', parts: ['Chassis'], anchor: 'Chassis', offset: [.1, -.1, .7], view: { az: -28, el: 26, r: 4.8 },
    text: 'Алюминиевая пространственная рама. Мотор за передней осью и коробка сзади смещают вес к ведущим колёсам.', facts: [['Структура', 'алюминиевая рама'], ['Колёсная база', '2630 мм'], ['Развесовка', '47 / 53']] },
  { id: 'interior', title: 'Interior', ru: 'Интерьер', parts: ['Interior', 'Steering_Wheel'], anchor: 'Interior', offset: [-.1, .2, 0], view: { az: 28, el: 30, r: 3.4 },
    text: 'Низкая посадка почти на задней оси и широкая консоль, где регуляторы расставлены как цилиндры V8.', facts: [['Посадка', '2'], ['Консоль', 'в форме V8'], ['Приборы', 'цифровые']] },
];

const r8: Component[] = [
  { id: 'aero', title: 'Aerodynamics', ru: 'Аэродинамика', parts: ['RearWing', 'FrontBumper', 'RearBumper', 'Trunk', 'Hood', 'Fenders'], anchor: 'RearWing', view: { az: 42, el: 14, r: 4.6 },
    text: 'Широкая рамка Singleframe кормит радиаторы, боковые лопасти за дверями — двигатель. Спойлер сам выезжает на скорости, диффузор прижимает заднюю ось.', facts: [['Спойлер', 'выдвижной'], ['Боковые лопасти', 'воздухозаборники мотора'], ['Диффузор', 'двойной, за осью']] },
  { id: 'engine', title: 'Engine', ru: 'Двигатель', parts: ['Engine', 'Exhaust'], anchor: 'Engine', view: { az: 48, el: 18, r: 3.1 },
    text: 'Атмосферный V10 с сухим картером и непосредственным впрыском. Ни турбин, ни гибрида: тяга растёт вместе с оборотами.', facts: [['Рабочий объём', '5204 см³'], ['Мощность', '525 PS при 8000'], ['Отсечка', '8700 об/мин']] },
  { id: 'transmission', title: 'Transmission', ru: 'Трансмиссия', parts: ['Transmission'], anchor: 'Transmission', view: { az: -28, el: 24, r: 3.0 },
    text: 'Шестиступенчатая R tronic стоит за двигателем. Вал к передней оси проходит вдоль блока, муфта передаёт вперёд ровно столько момента, сколько нужно.', facts: [['Тип', '6-ст. R tronic'], ['Привод', 'полный quattro'], ['Дифференциал', 'самоблокирующийся, сзади']] },
  { id: 'suspension', title: 'Suspension', ru: 'Подвеска', parts: ['Suspension'], anchor: 'Suspension', offset: [-1.2, .1, .5], view: { az: -34, el: 12, r: 3.2 },
    text: 'Двойные поперечные рычаги из алюминия на обеих осях, как у гоночного R8 LMS.', facts: [['Спереди', 'двойные поперечные рычаги'], ['Сзади', 'двойные поперечные рычаги'], ['Материал', 'алюминий']] },
  { id: 'brakes', title: 'Braking System', ru: 'Тормозная система', parts: brakes, anchor: 'Disc_FL', view: { az: -24, el: 6, r: 2.7 },
    text: 'Волнообразная кромка дисков экономит массу: восемь поршней спереди, четыре сзади.', facts: [['Диски спереди', '380 мм'], ['Диски сзади', '356 мм'], ['Опция', 'карбон-керамика']] },
  { id: 'chassis', title: 'Chassis', ru: 'Шасси', parts: ['Chassis'], anchor: 'Chassis', offset: [.1, -.1, .7], view: { az: -28, el: 26, r: 4.8 },
    text: 'Audi Space Frame: алюминиевый каркас весом 210 кг, сваренный почти целиком вручную.', facts: [['Структура', 'алюминий, рама двигателя из магния'], ['Колёсная база', '2650 мм'], ['Масса каркаса', '210 кг']] },
  { id: 'interior', title: 'Interior', ru: 'Интерьер', parts: ['Interior', 'Steering_Wheel', 'Dashboard', 'Seats'], anchor: 'Dashboard', offset: [-.1, .2, 0], view: { az: 28, el: 30, r: 3.4 },
    text: '«Монопост»: дуга вокруг водителя объединяет приборы и центральную панель. Салон на 3D-модели упрощён.', facts: [['Посадка', '2'], ['Приборы', 'аналоговые'], ['Руль', 'со срезанным низом']] },
];

const m4: Component[] = [
  { id: 'aero', title: 'Aerodynamics', ru: 'Аэродинамика', parts: ['RearWing', 'FrontBumper', 'RearBumper', 'Trunk', 'Hood', 'Fenders'], anchor: 'RearWing', view: { az: 42, el: 14, r: 4.6 },
    text: 'Вертикальные ноздри открывают путь воздуху к радиаторам. Карбоновые крыша, сплиттер и кромка крышки багажника снижают массу и подъёмную силу.', facts: [['Крыша', 'карбон'], ['Спойлер', 'кромка на крышке багажника'], ['Решётка', 'горизонтальные ламели']] },
  { id: 'engine', title: 'Engine', ru: 'Двигатель', parts: ['Engine', 'Exhaust'], anchor: 'Engine', view: { az: -46, el: 20, r: 3.0 },
    text: 'S58: рядная шестёрка с закрытым блоком, коваными деталями и двумя монотурбинами. Сердечник головки напечатан на 3D-принтере.', facts: [['Рабочий объём', '2993 см³'], ['Мощность', '510 PS при 6250'], ['Крутящий момент', '650 Нм']] },
  { id: 'transmission', title: 'Transmission', ru: 'Трансмиссия', parts: ['Transmission'], anchor: 'Transmission', view: { az: -28, el: 24, r: 3.0 },
    text: 'Восьмиступенчатый автомат M Steptronic с тремя программами переключений и активный M-дифференциал сзади.', facts: [['Тип', '8-ст. M Steptronic'], ['Привод', 'задний'], ['Дифференциал', 'активный M']] },
  { id: 'suspension', title: 'Suspension', ru: 'Подвеска', parts: ['Suspension'], anchor: 'Suspension', offset: [-1.2, .1, .5], view: { az: -34, el: 12, r: 3.2 },
    text: 'Двухшарнирные стойки спереди, пятирычажная схема сзади и адаптивные амортизаторы.', facts: [['Спереди', 'двухшарнирные стойки'], ['Сзади', 'пятирычажная'], ['Амортизаторы', 'адаптивные M']] },
  { id: 'brakes', title: 'Braking System', ru: 'Тормозная система', parts: brakes, anchor: 'Disc_FL', view: { az: -24, el: 6, r: 2.7 },
    text: 'Отклик педали настраивается: давление создаёт электроника, а не вакуумный усилитель.', facts: [['Диски спереди', '380 мм'], ['Диски сзади', '370 мм'], ['Опция', 'карбон-керамика']] },
  { id: 'chassis', title: 'Chassis', ru: 'Шасси', parts: ['Chassis'], anchor: 'Chassis', offset: [.1, -.1, .7], view: { az: -28, el: 26, r: 4.8 },
    text: 'Усиленный кузов: поперечины в моторном отсеке, жёсткий задний подрамник, крепёж без резиновых втулок.', facts: [['Структура', 'сталь и алюминий'], ['Колёсная база', '2857 мм'], ['Масса (DIN)', '1725 кг']] },
  { id: 'interior', title: 'Interior', ru: 'Интерьер', parts: ['Interior', 'Steering_Wheel', 'Dashboard', 'Seats'], anchor: 'Dashboard', offset: [-.1, .2, 0], view: { az: 28, el: 30, r: 3.4 },
    text: 'Красные кнопки M1 и M2 на руле вызывают две сохранённые настройки мотора, шасси и коробки.', facts: [['Посадка', '4'], ['Опция', 'карбоновые ковши'], ['Кнопки', 'M1 и M2']] },
];

const chiron: Component[] = [
  { id: 'aero', title: 'Aerodynamics', ru: 'Аэродинамика', parts: ['RearWing', 'FrontBumper', 'RearBumper', 'Trunk', 'Hood', 'Fenders'], anchor: 'RearWing', view: { az: 42, el: 14, r: 4.6 },
    text: 'Заднее крыло меняет угол и высоту, а при торможении встаёт поперёк потока и работает воздушным тормозом.', facts: [['Крыло', 'активное, воздушный тормоз'], ['Боковая линия', 'C-line, забор воздуха'], ['Режимы', '5, включая Top Speed']] },
  { id: 'engine', title: 'Engine', ru: 'Двигатель', parts: ['Engine', 'Exhaust'], anchor: 'Engine', view: { az: 48, el: 18, r: 3.1 },
    text: 'W16 с четырьмя турбинами. На низких оборотах работают две, вторая пара подключается выше, поэтому полка момента тянется от 2000 до 6000 об/мин.', facts: [['Рабочий объём', '7993 см³'], ['Мощность', '1500 PS при 6700'], ['Крутящий момент', '1600 Нм']] },
  { id: 'transmission', title: 'Transmission', ru: 'Трансмиссия', parts: ['Transmission'], anchor: 'Transmission', view: { az: -28, el: 24, r: 3.0 },
    text: 'Коробка с двумя сцеплениями стоит перед двигателем, в тоннеле между сиденьями, и передаёт момент на все колёса.', facts: [['Тип', '7-ст. DSG'], ['Привод', 'полный'], ['Момент', 'до 1600 Нм']] },
  { id: 'suspension', title: 'Suspension', ru: 'Подвеска', parts: ['Suspension'], anchor: 'Suspension', offset: [-1.2, .1, .5], view: { az: -34, el: 12, r: 3.2 },
    text: 'Адаптивная подвеска меняет клиренс и жёсткость вместе с режимом движения.', facts: [['Спереди', 'двойные поперечные рычаги'], ['Сзади', 'двойные поперечные рычаги'], ['Амортизаторы', 'адаптивные']] },
  { id: 'brakes', title: 'Braking System', ru: 'Тормозная система', parts: brakes, anchor: 'Disc_FL', view: { az: -24, el: 6, r: 2.7 },
    text: 'Карбон-керамика и титановые поршни: восемь спереди, шесть сзади.', facts: [['Диски спереди', '420 мм'], ['Диски сзади', '400 мм'], ['Поршни', '8 / 6, титан']] },
  { id: 'chassis', title: 'Chassis', ru: 'Шасси', parts: ['Chassis'], anchor: 'Chassis', offset: [.1, -.1, .7], view: { az: -28, el: 26, r: 4.8 },
    text: 'Карбоновый монокок с жёсткостью на кручение уровня прототипов LMP1.', facts: [['Монокок', 'карбон'], ['Жёсткость', '50 000 Нм/°'], ['Колёсная база', '2711 мм']] },
  { id: 'interior', title: 'Interior', ru: 'Интерьер', parts: ['Interior', 'Steering_Wheel', 'Dashboard', 'Seats'], anchor: 'Interior', offset: [-.1, .2, 0], view: { az: 28, el: 30, r: 3.4 },
    text: 'Световая дуга делит салон пополам и повторяет C-линию кузова. Спидометр аналоговый, со шкалой до 500 км/ч.', facts: [['Посадка', '2'], ['Спидометр', 'аналоговый, до 500'], ['Материалы', 'кожа и алюминий']] },
];

const sf90: Component[] = [
  { id: 'aero', title: 'Aerodynamics', ru: 'Аэродинамика', parts: ['RearWing', 'FrontBumper', 'RearBumper', 'Trunk', 'Hood', 'Fenders'], anchor: 'Trunk', view: { az: 42, el: 14, r: 4.6 },
    text: 'Прижимную силу регулирует подвижная секция на корме: на скорости она опускается и закрывает верхний поток.', facts: [['Прижимная сила', '390 кг при 250 км/ч'], ['Корма', 'активная, shut-off Gurney'], ['Диффузор', 'спереди и сзади']] },
  { id: 'engine', title: 'Engine', ru: 'Двигатель', parts: ['Engine', 'Exhaust'], anchor: 'Engine', view: { az: 48, el: 18, r: 3.1 },
    text: 'V8 с двумя турбинами из семейства F154 и три электромотора. Батарея одна тянет машину до 25 км.', facts: [['Рабочий объём', '3990 см³'], ['ДВС', '780 л.с.'], ['Электромоторы', '220 л.с.'], ['Всего', '1000 л.с.']] },
  { id: 'transmission', title: 'Transmission', ru: 'Трансмиссия', parts: ['Transmission', 'Ancillaries'], anchor: 'Transmission', view: { az: -28, el: 24, r: 3.4 },
    text: 'Коробка с двумя сцеплениями обходится без задней передачи: назад машина едет на электротяге. Два мотора спереди раздают момент по колёсам.', facts: [['Тип', '8-ст. DCT'], ['Привод', 'полный, передняя ось электрическая'], ['Батарея', '7,9 кВт·ч']] },
  { id: 'suspension', title: 'Suspension', ru: 'Подвеска', parts: ['Suspension'], anchor: 'Suspension', offset: [-1.2, .1, .5], view: { az: -34, el: 12, r: 3.2 },
    text: 'Адаптивные амортизаторы. Передние электромоторы помогают повороту, меняя тягу каждого колеса.', facts: [['Спереди', 'двойные поперечные рычаги'], ['Сзади', 'многорычажная'], ['Векторизация тяги', 'передняя ось']] },
  { id: 'brakes', title: 'Braking System', ru: 'Тормозная система', parts: brakes, anchor: 'Disc_FL', view: { az: -24, el: 6, r: 2.7 },
    text: 'Электронное управление делит торможение между карбон-керамикой и рекуперацией.', facts: [['Диски спереди', '398 мм'], ['Диски сзади', '360 мм'], ['Материал', 'карбон-керамика']] },
  { id: 'chassis', title: 'Chassis', ru: 'Шасси', parts: ['Chassis'], anchor: 'Chassis', offset: [.1, -.1, .7], view: { az: -28, el: 26, r: 4.8 },
    text: 'Алюминиевая структура с карбоновой перегородкой между салоном и мотором.', facts: [['Структура', 'алюминий и карбон'], ['Колёсная база', '2650 мм'], ['Сухая масса', '1570 кг']] },
  { id: 'interior', title: 'Interior', ru: 'Интерьер', parts: ['Interior', 'Steering_Wheel', 'Dashboard', 'Seats'], anchor: 'Dashboard', offset: [-.1, .2, 0], view: { az: 28, el: 30, r: 3.4 },
    text: 'Вместо приборов изогнутый экран, почти всё управление собрано на руле.', facts: [['Посадка', '2'], ['Приборы', 'экран 16 дюймов'], ['Управление', 'сенсоры на руле']] },
];

const revuelto: Component[] = [
  { id: 'aero', title: 'Aerodynamics', ru: 'Аэродинамика', parts: ['RearWing', 'FrontBumper', 'RearBumper', 'Trunk', 'Hood', 'Fenders'], anchor: 'Trunk', view: { az: 42, el: 14, r: 4.6 },
    text: 'Воздух идёт сквозь кузов: через каналы у фар, за дверями и над мотором. Заднее крыло меняет положение.', facts: [['Крыло', 'активное, три положения'], ['Свет', 'Y-образные огни'], ['Диффузор', 'крупный, с наклоном']] },
  { id: 'engine', title: 'Engine', ru: 'Двигатель', parts: ['Engine', 'Exhaust'], anchor: 'Engine', view: { az: 48, el: 18, r: 3.1 },
    text: 'Атмосферный V12 развёрнут на 180° относительно Aventador: коробка теперь сзади, место в тоннеле занимает батарея.', facts: [['Рабочий объём', '6498 см³'], ['ДВС', '825 л.с. при 9250 об/мин'], ['Электромоторы', '3'], ['Всего', '1015 л.с.']] },
  { id: 'transmission', title: 'Transmission', ru: 'Трансмиссия', parts: ['Transmission', 'Ancillaries'], anchor: 'Transmission', view: { az: -28, el: 24, r: 3.4 },
    text: 'Поперечная коробка с двумя сцеплениями стоит за двигателем. Два электромотора крутят передние колёса, третий встроен в коробку.', facts: [['Тип', '8-ст. DCT, поперечная'], ['Привод', 'полный, передняя ось электрическая'], ['Батарея', '3,8 кВт·ч']] },
  { id: 'suspension', title: 'Suspension', ru: 'Подвеска', parts: ['Suspension'], anchor: 'Suspension', offset: [-1.2, .1, .5], view: { az: -34, el: 12, r: 3.2 },
    text: 'Полуактивные амортизаторы и подруливающие задние колёса.', facts: [['Спереди', 'двойные поперечные рычаги'], ['Сзади', 'двойные поперечные рычаги'], ['Подруливание', 'задняя ось']] },
  { id: 'brakes', title: 'Braking System', ru: 'Тормозная система', parts: brakes, anchor: 'Disc_FL', view: { az: -24, el: 6, r: 2.7 },
    text: 'Карбон-керамика с десятипоршневыми суппортами спереди; часть замедления берут на себя электромоторы.', facts: [['Диски спереди', '410 мм'], ['Диски сзади', '390 мм'], ['Суппорты', '10 / 4 поршня']] },
  { id: 'chassis', title: 'Chassis', ru: 'Шасси', parts: ['Chassis'], anchor: 'Chassis', offset: [.1, -.1, .7], view: { az: -28, el: 26, r: 4.8 },
    text: 'Монофюзеляж: монокок и передний силовой каркас из карбона, сзади алюминиевый подрамник.', facts: [['Структура', 'карбон и алюминий'], ['Колёсная база', '2779 мм'], ['Сухая масса', '1772 кг']] },
  { id: 'interior', title: 'Interior', ru: 'Интерьер', parts: ['Interior', 'Steering_Wheel', 'Dashboard', 'Seats'], anchor: 'Dashboard', offset: [-.1, .2, 0], view: { az: 28, el: 30, r: 3.4 },
    text: 'Три экрана, шестиугольные дефлекторы и кнопка старта под красной крышкой.', facts: [['Посадка', '2'], ['Экраны', '12,3 / 8,4 / 9,1 дюйма'], ['Режимы', '13']] },
];

const p720: Component[] = [
  { id: 'aero', title: 'Aerodynamics', ru: 'Аэродинамика', parts: ['RearWing', 'FrontBumper', 'RearBumper', 'Trunk', 'Hood', 'Fenders'], anchor: 'Trunk', view: { az: 42, el: 14, r: 4.6 },
    text: 'Активная карбоновая корма: на торможении крыло встаёт щитом. Воздух к радиаторам идёт сквозь двойную обшивку дверей.', facts: [['Крыло', 'активное, воздушный тормоз'], ['Воздухозаборники', 'скрыты в дверях'], ['Фары', 'в «глазницах» с каналом для воздуха']] },
  { id: 'engine', title: 'Engine', ru: 'Двигатель', parts: ['Engine', 'Exhaust'], anchor: 'Engine', view: { az: 48, el: 18, r: 3.1 },
    text: 'M840T: V8 с плоским коленвалом и двумя турбинами twin-scroll. Его видно сквозь заднее стекло.', facts: [['Рабочий объём', '3994 см³'], ['Мощность', '720 л.с. при 7500 об/мин'], ['Момент', '770 Нм'], ['Турбины', '2, twin-scroll']] },
  { id: 'transmission', title: 'Transmission', ru: 'Трансмиссия', parts: ['Transmission'], anchor: 'Transmission', view: { az: -28, el: 24, r: 3.4 },
    text: 'Семиступенчатая коробка SSG с двумя сцеплениями. Блокировки дифференциала нет: её роль берут на себя тормоза.', facts: [['Тип', '7-ст. SSG'], ['Привод', 'задний'], ['Дифференциал', 'открытый, с Brake Steer']] },
  { id: 'suspension', title: 'Suspension', ru: 'Подвеска', parts: ['Suspension'], anchor: 'Suspension', offset: [-1.2, .1, .5], view: { az: -34, el: 12, r: 3.2 },
    text: 'Proactive Chassis Control II: гидравлические контуры амортизаторов связаны между собой, поэтому обычные стабилизаторы не нужны.', facts: [['Спереди', 'двойные поперечные рычаги'], ['Сзади', 'двойные поперечные рычаги'], ['Стабилизаторы', 'нет, гидравлика PCC II']] },
  { id: 'brakes', title: 'Braking System', ru: 'Тормозная система', parts: brakes, anchor: 'Disc_FL', view: { az: -24, el: 6, r: 2.7 },
    text: 'Карбон-керамика на обеих осях; на торможении помогает поднятое крыло.', facts: [['Диски спереди', '390 мм'], ['Диски сзади', '380 мм'], ['Материал', 'карбон-керамика']] },
  { id: 'chassis', title: 'Chassis', ru: 'Шасси', parts: ['Chassis'], anchor: 'Chassis', offset: [.1, -.1, .7], view: { az: -28, el: 26, r: 4.8 },
    text: 'Monocage II: карбоновый монокок вместе с дугой крыши. Он позволил сделать тонкие стойки и низкий порог.', facts: [['Структура', 'карбоновый монокок'], ['Колёсная база', '2670 мм'], ['Сухая масса', '1283 кг']] },
  { id: 'interior', title: 'Interior', ru: 'Интерьер', parts: ['Interior', 'Steering_Wheel', 'Dashboard', 'Seats'], anchor: 'Dashboard', offset: [-.1, .2, 0], view: { az: 28, el: 30, r: 3.4 },
    text: 'Складная приборная панель: на треке она поворачивается ребром и оставляет только передачу, обороты и скорость.', facts: [['Посадка', '2'], ['Приборы', 'складной экран'], ['Центральный экран', '8 дюймов']] },
];

export const COMPONENTS: Record<string, Component[]> = { 'porsche-911-gt3-rs': porsche, 'toyota-supra-mk4': supra, 'nissan-gt-r-r35': gtr, 'mercedes-amg-gt': amg, 'audi-r8-v10': r8, 'bmw-m4-competition': m4, 'bugatti-chiron': chiron, 'ferrari-sf90-stradale': sf90, 'lamborghini-revuelto': revuelto, 'mclaren-720s': p720 };
export const componentsFor = (id: string) => COMPONENTS[id] ?? porsche;
