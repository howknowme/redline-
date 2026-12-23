// Баланс карты MICB: виджет для приложения Scriptable.
// Автоматизация «Сообщение» в «Командах» передаёт сюда текст SMS банка, скрипт берёт из него остаток и операцию.
// Если остатка в SMS нет, он считает сам: баланс минус трата или плюс поступление.
// Хранятся только баланс, суммы операций и время, только на этом iPhone. Текст SMS не сохраняется и никуда не отправляется.

const CARD_NAME = "Карта MICB";
const TONES = ["#E2CBFF", "#C89CFF", "#AC78F3", "#8A4FDB"], EMPTY = "#2F2240";
const INK = "#F3EAFF", GRAY = "#A9A0B8", GROUND = "#000000";
const GLYPH = ["1100000", "1100000", "1100000", "1100000", "1100000", "1100000", "1100000", "1111111", "1111111"];

const files = FileManager.local();
const PATH = files.joinPath(files.documentsDirectory(), "micb-balance.json");
const load = () => { try { return JSON.parse(files.readString(PATH)); } catch (e) { return null; } };
const write = data => files.writeString(PATH, JSON.stringify(data));
const round2 = v => Math.round(v * 100) / 100;
// by: сумма операции со знаком или null, seen: отпечаток SMS (сам текст не хранится)
function save(balance, currency, by = null, seen = null) {
  const old = load(), same = old && old.currency === currency, now = Date.now();
  const ops = (same && old.ops) || [];
  write({ balance, currency, top: Math.max(balance, same ? old.top : 0), at: now, seen, ops: (by ? [...ops, [by, now]] : ops).slice(-100) });
}

// "1,234.56", "1.234,56", "1 234,56", "1234.5" -> число
function toNumber(raw) {
  const s = raw.replace(/[+\s\u00a0\u202f']/g, "").replace("−", "-");
  const cents = s.match(/[.,](\d{1,2})$/);
  const whole = (cents ? s.slice(0, -cents[0].length) : s).replace(/[.,]/g, "");
  return Number(whole + (cents ? "." + cents[1] : ""));
}

const NUMBER = "[-−+]?(?:\\d{1,3}(?:[ \\u00a0\\u202f',.]\\d{3})+(?:[.,]\\d{1,2})?|\\d+(?:[.,]\\d{1,2})?)(?![\\d])";
const word = list => new RegExp("(?:^|[^a-zа-я])(?:" + list + ")(?![a-zа-я])", "i");
const BALANCE = "disponibil[a-z]*|disp|dostupno|dost|sold(?:ul)?|balanta|balance|bal|ostatok|доступно|дост|остаток|баланс";
const PLUS = word("alimentare[a-z]*|alimentat|suplinire[a-z]*|suplinit|creditare[a-z]*|creditat|incasare[a-z]*|intrare|intrari|primit|rambursare|returnare|retur|popolneni[a-z]*|zachisleni[a-z]*|vozvrat|пополнени[а-я]*|зачислен[а-я]*|поступлени[а-я]*|возврат|начислен[а-я]*|refund|top-?up|deposit|received|credited");
const MINUS = word("plata|plati|achitare[a-z]*|achitat|cumparare|cumparatura|cumparaturi|procurare|retragere[a-z]*|retras|debitare[a-z]*|debitat|comision|oplata|pokupka|spisani[a-z]*|snyati[a-z]*|tovary|оплата|покупка|списан[а-я]*|сняти[а-я]*|комиссия|payment|purchase|withdrawal|debited");
const REFUSED = word("refuzat[a-z]*|respins[a-z]*|esuat[a-z]*|insuficient[a-z]*|otkaz[a-z]*|otklonen[a-z]*|отказ[а-я]*|отклонен[а-я]*|недостаточно|declined|rejected|failed|insufficient");
const CODE = word("otp|parola|password|пароль|код|cod(?! autoriz)|code");
const currencyOf = c => { const u = (c || "").toUpperCase(); return u === "LEI" || u === "ЛЕЙ" || u === "ЛЕЕВ" ? "MDL" : u || null; };

// Читает SMS: { balance, amount, currency, sign, refused, dated }. Чего в тексте нет, то null
function readSms(raw) {
  const plain = String(raw || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "");   // ț -> t, й -> и
  const masked = /\d*[*•xXхХ]+[*•.\s]*\d{2,4}(?!\d)/g, dates = /\d{1,4}[./-]\d{1,2}[./-]\d{2,4}|\d{1,2}:\d{2}(?::\d{2})?/g;
  const dated = plain.search(masked) >= 0 || plain.search(dates) >= 0;
  const text = plain.replace(masked, " ; ").replace(dates, " ; "), cur = "(MDL|LEI|EUR|USD|леи|леев)";
  const left = text.match(new RegExp("(?:^|[^a-zа-я])(?:" + BALANCE + ")(?![a-zа-я])[^\\d\\n+−-]{0,25}(" + NUMBER + ")\\s*" + cur + "?", "i"));
  const rest = left ? text.replace(left[0], " ; ") : text;
  const after = rest.match(new RegExp("(" + NUMBER + ")\\s*" + cur + "(?![a-zа-я])", "i"));
  const before = rest.match(new RegExp("(?:^|[^a-zа-я])" + cur + "\\s*(" + NUMBER + ")", "i"));
  const named = rest.match(new RegExp("(?:^|[^a-zа-я])(?:suma|summa|сумма|amount)[^\\d\\n+−-]{0,10}(" + NUMBER + ")", "i"));
  const sum = after ? after[1] : before ? before[2] : named ? named[1] : null;
  const code = currencyOf(after ? after[2] : before ? before[1] : null);
  const inner = left && left[0].match(/(MDL|LEI|EUR|USD)/i), plus = PLUS.test(rest), minus = MINUS.test(rest);
  const sign = sum && /^[-−]/.test(sum) ? -1 : sum && /^\+/.test(sum) ? 1 : plus !== minus ? (plus ? 1 : -1) : 0;
  return { balance: left ? toNumber(left[1]) : null, balanceCurrency: left ? currencyOf(left[2] || (inner && inner[1])) : null,
    amount: sum ? Math.abs(toNumber(sum)) : null, currency: code, sign, refused: REFUSED.test(rest), code: CODE.test(rest), dated };
}
const printOf = text => { let h = 7; for (const c of text) h = (h * 31 + c.codePointAt(0)) % 2147483647; return h; };

// Одна SMS = одна операция. Остаток от банка всегда важнее собственного счёта
function applySms(text) {
  const r = readSms(text), old = load(), seen = printOf(text);
  if (old && old.seen === seen && Date.now() - old.at < 60000) return "Эта SMS уже учтена";
  if (r.balance !== null) {
    const currency = r.balanceCurrency || (old && old.currency) || "MDL", known = old && old.currency === currency;
    const change = known ? round2(r.balance - old.balance) : 0;
    const own = !r.refused && r.amount && (!r.currency || r.currency === currency), sign = r.sign || Math.sign(change);
    save(r.balance, currency, r.refused ? null : own && sign ? sign * r.amount : change || null, seen);
    return "Баланс обновлён";
  }
  if (r.refused || r.code || !r.amount || !r.dated) return "Это не операция по карте";
  if (!old) return "Сначала запусти скрипт и введи баланс";
  if (!r.sign || (r.currency && r.currency !== old.currency)) return "Не удалось посчитать, проверь баланс";
  save(round2(old.balance + r.sign * r.amount), old.currency, r.sign * r.amount, seen);
  return "Баланс посчитан";
}

const money = (v, digits) => (v < 0 ? "−" : "") + Math.abs(digits ? v : Math.trunc(v)).toLocaleString("ru-RU", { minimumFractionDigits: digits && !Number.isInteger(v) ? 2 : 0, maximumFractionDigits: digits });

// Пиксельная монета: заполнена снизу на долю остатка от самого большого баланса
function coin(share, withGlyph) {
  const N = 17, cell = 12, ctx = new DrawContext();
  ctx.size = new Size(N * cell, N * cell); ctx.opaque = false; ctx.respectScreenScale = true;
  const cells = [];
  for (let y = N - 1; y >= 0; y--) for (let x = 0; x < N; x++)
    if (Math.hypot(x - 8, y - 8) <= 8.4 && !(withGlyph && GLYPH[y - 4] && GLYPH[y - 4][x - 5] === "1")) cells.push([x, y]);
  const lit = share > 0 ? Math.max(1, Math.round(share * cells.length)) : 0;
  cells.forEach(([x, y], i) => {
    ctx.setFillColor(new Color(i < lit ? TONES[Math.min(3, Math.floor(y / N * 4))] : EMPTY));
    ctx.fillRect(new Rect(x * cell + 1, y * cell + 1, cell - 2, cell - 2));
  });
  return ctx.getImage();
}

function buildWidget(family) {
  const d = load(), w = new ListWidget(), small = family === "small", lock = String(family).startsWith("accessory");
  const share = d && d.top > 0 ? Math.min(1, Math.max(0, d.balance / d.top)) : 0;
  const amount = d ? money(d.balance, small || lock ? 0 : 2) + " " + (small && d.currency === "MDL" ? "L" : d.currency) : "—";
  const text = (box, s, font, color) => { const t = box.addText(s); t.font = font; if (!lock) t.textColor = new Color(color); t.lineLimit = 1; t.minimumScaleFactor = 0.6; return t; };
  const ops = (d && d.ops) || [], last = ops[ops.length - 1], midnight = new Date().setHours(0, 0, 0, 0);
  const signed = v => (v < 0 ? "−" : "+") + money(Math.abs(v), 2);
  const total = sign => ops.filter(([v, at]) => at >= midnight && v * sign > 0).reduce((sum, [v]) => sum + v, 0);
  const when = ms => { const f = new DateFormatter(); f.locale = "ru_RU"; f.dateFormat = ms >= midnight ? "HH:mm" : "d MMM"; return f.string(new Date(ms)); };
  const stamp = () => !d ? "Жду первую SMS" : last ? signed(last[0]) + " · " + when(last[1]) : "Обновлён " + when(d.at);
  const today = () => { const out = total(-1), into = total(1); return "Сегодня " + (out || into ? [out && signed(out), into && signed(into)].filter(Boolean).join("  ") : "без операций"); };
  w.refreshAfterDate = new Date(Date.now() + 5 * 60 * 1000);   // просьба к iOS, точное время выбирает она
  if (lock) {
    if (family !== "accessoryInline") text(w, "Карта", Font.semiboldSystemFont(13), INK);
    text(w, family === "accessoryInline" ? "Карта " + amount : amount, Font.boldSystemFont(16), INK);
    return w;
  }
  w.backgroundColor = new Color(GROUND);
  w.setPadding(18, 18, 18, 18);
  if (small) {
    const top = w.addStack(); top.topAlignContent();
    const name = top.addStack(); name.layoutVertically();
    text(name, "Карта", Font.semiboldRoundedSystemFont(15), INK); text(name, "MICB", Font.regularRoundedSystemFont(13), GRAY);
    top.addSpacer(); const img = top.addImage(coin(share, !d || d.currency === "MDL")); img.imageSize = new Size(48, 48);
    w.addSpacer(); text(w, amount, Font.boldRoundedSystemFont(28), INK); w.addSpacer(4);
    text(w, stamp(), Font.regularRoundedSystemFont(13), GRAY);
    return w;
  }
  const row = w.addStack(); row.centerAlignContent();
  const left = row.addStack(); left.layoutVertically();
  text(left, CARD_NAME, Font.regularRoundedSystemFont(15), GRAY); left.addSpacer(4);
  text(left, amount, Font.boldRoundedSystemFont(34), INK); left.addSpacer(6);
  text(left, stamp(), Font.regularRoundedSystemFont(15), GRAY);
  if (d) { left.addSpacer(4); text(left, today(), Font.regularRoundedSystemFont(13), GRAY); }
  row.addSpacer(); const img = row.addImage(coin(share, !d || d.currency === "MDL")); img.imageSize = new Size(104, 104);
  return w;
}

async function main() {
  if (config.runsInWidget) { Script.setWidget(buildWidget(config.widgetFamily)); return; }
  const sms = args.shortcutParameter;
  if (sms !== null && sms !== undefined) {
    const result = applySms(typeof sms === "string" ? sms : sms.content || sms.body || "");
    if (/^(Не удалось|Сначала)/.test(result)) { const n = new Notification(); n.title = "Баланс карты"; n.body = result; await n.schedule(); }
    Script.setShortcutOutput(result);
    return;
  }
  const a = new Alert();
  a.title = "Баланс карты"; a.message = "Введи баланс сейчас или вставь текст SMS банка для проверки.";
  a.addTextField("Например 1250.40", ""); a.addAction("Сохранить"); a.addAction("Показать виджет"); a.addCancelAction("Закрыть");
  const choice = await a.presentAlert();
  if (choice === -1) return;
  if (choice === 0) {
    const typed = a.textFieldValue(0).trim(), sum = /^[-−]?[\d\s.,']+$/.test(typed) ? toNumber(typed) : NaN;
    if (Number.isFinite(sum)) save(sum, (load() || {}).currency || "MDL");
    else { const e = new Alert(); e.title = applySms(typed); e.message = "Сверь сумму на виджете с банком."; e.addAction("Ок"); await e.presentAlert(); }
  }
  await buildWidget("medium").presentMedium();
}

await main();
Script.complete();
