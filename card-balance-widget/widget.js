// The balance is typed by the person (Edit Widget, "Number") and moved by the keys. No bank login, no bank data.
const settingsOf = ctx => ctx.settings ?? Object.fromEntries(Object.entries(widget.settings).map(([key, s]) => [key, s.default]));
const FULL = { maxWidth: "infinity", maxHeight: "infinity" }, LEFT = { maxWidth: "infinity", frameAlign: "leading" };
const GROUND = "#000000", INK = "#F3EAFF", GRAY = "#F3EAFFB3", LILAC = "#B884F7";
const TILE = { linear: ["#38254F", "#1F142C"], from: "top", to: "bottom" }, RIM = { color: "#B884F766", width: 1 };
const TONES = ["#E2CBFF", "#C89CFF", "#AC78F3", "#8A4FDB"], EMPTY = "#B884F738";
const MONEY = { "MDL": { short: "L", steps: [50, 100, 500], more: [20, 50, 100, 200, 500, 1000], plus: [100, 500, 1000] }, "EUR": { short: "€", steps: [5, 10, 50], more: [1, 5, 10, 20, 50, 100], plus: [10, 50, 100] }, "USD": { short: "$", steps: [5, 10, 50], more: [1, 5, 10, 20, 50, 100], plus: [10, 50, 100] } };
const GLYPH = {
  "MDL": ["1100000", "1100000", "1100000", "1100000", "1100000", "1100000", "1100000", "1111111", "1111111"],
  "EUR": ["0011111", "0111111", "0110000", "1111110", "0110000", "1111110", "0110000", "0111111", "0011111"],
  "USD": ["0001000", "0111111", "1101000", "1101000", "0111110", "0001011", "0001011", "1111110", "0001000"],
};

// from start.js, as they are
const DAY = 86400000;
const dayAt = (year, month, day) => Date.UTC(year, month - 1, day) / DAY;
const FORMATS = new Map(), formatOf = (locale, options) => { const key = locale + JSON.stringify(options); if (!FORMATS.has(key)) FORMATS.set(key, new Intl.DateTimeFormat(locale, options)); return FORMATS.get(key); };
const dayOf = (when, zone) => {
  if (typeof when === "string" && /^\d{4}-\d{2}-\d{2}([T ][\d:.]+)?$/.test(when)) return dayAt(+when.slice(0, 4), +when.slice(5, 7), +when.slice(8, 10));
  if (typeof when === "number" && Math.abs(when) < 1e7) return when;
  const date = new Date(typeof when === "number" && when >= 1e9 && when < 4e9 ? when * 1000 : when ?? NaN), p = {};
  if (isNaN(date)) return NaN;
  for (const { type, value } of formatOf("en-US", { timeZone: zone, year: "numeric", month: "numeric", day: "numeric" }).formatToParts(date)) p[type] = +value;
  return dayAt(p.year, p.month, p.day);
};
const midnights = (now, n = 3) => Array.from({ length: n }, (_, i) => { const d = new Date(now); return { at: new Date(d.getFullYear(), d.getMonth(), d.getDate() + i + 1).getTime() + 1000, state: {} }; });

// 1 book for each typed balance: sum of the taps, the highest balance, the last taps for undo, the money spent by day.
const bookKey = ctx => { const { number, option } = settingsOf(ctx); return number + "|" + option; };
const bookOf = ctx => ctx.state.books?.[bookKey(ctx)] ?? { sum: 0, top: 0, log: [], days: {} };
const round2 = v => Math.round(v * 100) / 100;
const save = (ctx, book) => {
  const key = bookKey(ctx), { [key]: _, ...rest } = ctx.state.books ?? {};
  ctx.state.books = Object.fromEntries([...Object.entries(rest).slice(-3), [key, book]]);
};
const spend = (book, day, by) => {
  const days = { ...book.days };
  if (by < 0) days[day] = Math.max(0, round2((days[day] ?? 0) - by));
  return Object.fromEntries(Object.entries(days).filter(([d]) => +d > day - 8));
};

const view = ctx => {
  const { number, option } = settingsOf(ctx), base = +number || 0, book = bookOf(ctx), money = MONEY[option] ?? MONEY.MDL, code = MONEY[option] ? option : "MDL";
  const balance = round2(base + book.sum), top = Math.max(base, book.top, balance), today = dayOf(ctx.now, ctx.timeZone);
  const say = (v, digits = 0) => { const n = digits ? v : Math.trunc(v); return (n < 0 ? "−" : "") + new Intl.NumberFormat(ctx.locale, { minimumFractionDigits: Number.isInteger(n) ? 0 : digits, maximumFractionDigits: digits }).format(Math.abs(n)); };
  const share = top > 0 ? Math.min(1, Math.max(0, balance / top)) : 0, percent = share >= 1 ? 100 : share <= 0 ? 0 : Math.min(99, Math.max(1, Math.round(share * 100)));
  const last = book.log[book.log.length - 1], blank = !base && !book.log.length;
  const status = blank ? "Баланс не внесён" : balance < 0 ? "Перерасход" : balance === 0 ? "Карта пуста" : balance < top ? percent + "% из " + say(top) : "Осталось 100%";
  const week = Object.entries(book.days).reduce((sum, [d, v]) => sum + (+d > today - 7 && +d <= today ? v : 0), 0);
  const when = last && formatOf(ctx.locale, dayOf(last[1], ctx.timeZone) === today ? { hour: "numeric", minute: "2-digit", timeZone: ctx.timeZone } : { day: "numeric", month: "short", timeZone: ctx.timeZone }).format(new Date(last[1]));
  return { balance, share, percent, last, blank, status, when, money, code, say, week, spent: book.days[today] ?? 0 };
};
const signed = (v, by) => (by < 0 ? "−" : "+") + v.say(Math.abs(by));

const t = (s, font, weight = "regular", o = {}) => Text(String(s), { font, weight, color: INK, lineLimit: 1, ...o });
const second = (s, font = 13, o = {}) => t(s, font, "regular", { color: GRAY, ...o });

// The coin of square pixels: it fills from the bottom with the share of the money that is left. The sign of the currency is cut out.
const N = 17;
const coin = (v, size) => {
  const cells = [], data = Array(N * N).fill(null), glyph = GLYPH[v.code];
  for (let y = N - 1; y >= 0; y--) for (let x = 0; x < N; x++)
    if (Math.hypot(x - 8, y - 8) <= 8.4 && glyph[y - 4]?.[x - 5] !== "1") cells.push([x, y]);
  const lit = v.share > 0 ? Math.max(1, Math.round(v.share * cells.length)) : 0;
  cells.forEach(([x, y], i) => { data[y * N + x] = i < lit ? TONES[Math.min(3, Math.floor(y / N * 4))] : EMPTY; });
  return Dots({ data, columns: N, gap: 0.14, shape: "square", empty: "clear", width: size, height: size, privacy: true, accentable: true, label: "Доля денег на карте" });
};
const key = (v, by, height, main) => Button({ action: "add", args: { by }, label: (by < 0 ? "Списать " : "Добавить ") + Math.abs(by), maxWidth: "infinity" },
  t(signed(v, by), 15, "semibold", { color: main ? "#1A0B2E" : by > 0 ? INK : LILAC, height, maxWidth: "infinity", background: main ? LILAC : TILE, cornerRadius: 14, border: main ? { color: LILAC, width: 1 } : RIM }));
const undo = (v, height, width) => Button({ action: "undo", hidden: !v.last },
  Icon("arrow-bend-up-left", { label: "Отменить", font: 17, weight: "semibold", color: INK, height, width, background: TILE, cornerRadius: 14, border: RIM }));
const amount = (v, font, unit, digits) => t(v.say(v.balance, digits) + " " + unit, font, "bold", { minScale: 0.6, contentTransition: "numericText", accentable: true, privacy: true, ...LEFT });
const hero = (v, small) => VStack({ align: "leading", spacing: 2, ...LEFT }, second("Карта MICB, вручную", 15), amount(v, 34, v.code, 2), second(v.status, 15, { privacy: true, margin: { top: small ? 0 : 4 } }));
const rowAt = (bottom, ...kids) => HStack({ spacing: 8, margin: { horizontal: -4, bottom } }, kids);
const row = (...kids) => rowAt(0, kids);
const keypad = v => VStack({ spacing: 8 },
  row(v.money.more.slice(0, 3).map(n => key(v, -n, 40, n === v.money.steps[1]))), row(v.money.more.slice(3).map(n => key(v, -n, 40))), row(v.money.plus.map(n => key(v, n, 40))));
const lastLine = v => HStack({ spacing: 8, height: 36 },
  v.last ? HStack({ spacing: 6, ...LEFT }, t(signed(v, v.last[0]) + " " + v.code, 15, "semibold", { privacy: true }), second(v.when, 15)) : second("Операций пока нет", 15, LEFT),
  HStack({ margin: { trailing: -4 } }, undo(v, 36, 48)));
const fact = (name, value) => VStack({ align: "leading", spacing: 2, ...LEFT }, second(name, 13), t(value, 17, "semibold", { minScale: 0.7, privacy: true }));
const facts = v => VStack({ align: "leading", spacing: 16, ...LEFT }, fact("Сегодня", v.say(-v.spent) + " " + v.money.short), fact("За 7 дней", v.say(-v.week) + " " + v.money.short));

widget = {
  layout: 2,
  settings: {
    number: { title: "Баланс карты", type: "number", min: 0, max: 1000000, step: 0.01, default: 0 },
    option: { title: "Валюта карты", type: "list", choices: ["MDL", "EUR", "USD"], default: "MDL" },
  },
  initialState: { books: {} }, refreshMinutes: 720,
  timeline(ctx) { return midnights(ctx.now); },
  actions: {
    add(ctx, args) {
      const by = +args?.by || 0, book = bookOf(ctx), base = +settingsOf(ctx).number || 0, sum = round2(book.sum + by);
      save(ctx, { sum, top: Math.max(book.top, base + sum, base), log: [...book.log, [by, ctx.now, book.top]].slice(-20), days: spend(book, dayOf(ctx.now, ctx.timeZone), by) });
    },
    undo(ctx) {
      const book = bookOf(ctx), last = book.log[book.log.length - 1];
      if (!last) return;
      const day = dayOf(last[1], ctx.timeZone), days = { ...book.days };
      if (last[0] < 0 && days[day] !== undefined) days[day] = Math.max(0, round2(days[day] + last[0]));
      save(ctx, { sum: round2(book.sum - last[0]), top: last[2] ?? book.top, log: book.log.slice(0, -1), days });
    },
  },
  render(ctx) {
    const v = view(ctx), f = ctx.family, [a, b, c] = v.money.steps;
    const root = { containerBackground: { linear: [GROUND, GROUND] }, tint: LILAC, color: INK, design: "rounded", padding: 4, align: "leading", spacing: 0, ...FULL };
    if (f === "small") return VStack(root,
      HStack({ align: "top", spacing: 8 }, VStack({ align: "leading", spacing: 5, ...LEFT }, t("Карта", 15, "semibold"), second("MICB")), coin(v, 40)),
      Spacer({ minLength: 0 }), amount(v, 28, v.money.short, 0), Spacer({ minLength: 8 }),
      rowAt(-4, key(v, -b, 36, true), undo(v, 36, 40)));
    if (f === "medium") return VStack(root,
      HStack({ align: "top", spacing: 12 }, hero(v, true), coin(v, 76)), Spacer({ minLength: 0 }),
      rowAt(-4, key(v, -a, 36), key(v, -b, 36, true), key(v, -c, 36), key(v, c, 36), undo(v, 36, 48)));
    if (f === "extraLarge") return VStack(root,
      HStack({ spacing: 20, maxWidth: "infinity" }, coin(v, 196), v.last ? facts(v) : null), Spacer({ minLength: 0 }),
      hero(v), Spacer({ minLength: 0 }), keypad(v), Spacer({ minLength: 0 }), lastLine(v));
    if (f === "extraWide") return HStack({ ...root, spacing: 32 },
      VStack({ align: "leading", spacing: 0, ...FULL }, hero(v), Spacer({ minLength: 0 }), HStack({ spacing: 20, maxWidth: "infinity" }, coin(v, 204), v.last ? facts(v) : null)),
      VStack({ spacing: 0, ...FULL }, VStack({ spacing: 8, margin: { top: -4 } },
        row(v.money.more.slice(0, 3).map(n => key(v, -n, 80, n === b))), row(v.money.more.slice(3).map(n => key(v, -n, 80))), row(v.money.plus.map(n => key(v, n, 80)))), Spacer({ minLength: 0 }), lastLine(v)));
    return VStack(root, HStack({ align: "top", spacing: 12 }, hero(v), coin(v, 104)), Spacer({ minLength: 0 }), keypad(v), Spacer({ minLength: 0 }), lastLine(v));
  },
  extraWide: ctx => widget.render(ctx),
  lockScreen: {
    circular: ctx => { const v = view(ctx); return Gauge({ value: v.share, max: 1, valueLabel: v.percent + "%", label: "Карта", style: "circularCapacity", privacy: true }); },
    rectangular: ctx => { const v = view(ctx); return VStack({ align: "leading", spacing: 0, ...LEFT },
      Text("Карта MICB", { font: 15, weight: "semibold", lineLimit: 1 }), Text(v.say(v.balance) + " " + v.code, { font: 15, lineLimit: 1, minScale: 0.6, privacy: true }), Progress({ value: v.share, total: 1, privacy: true })); },
    inline: ctx => { const v = view(ctx); return Text("Карта " + v.say(v.balance) + " " + v.code, { lineLimit: 1, privacy: true }); },
  },
};
