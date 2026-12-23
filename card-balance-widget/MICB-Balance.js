// Баланс карты MICB: виджет для приложения Scriptable.
// Автоматизация «Сообщение» в «Командах» передаёт сюда текст SMS банка, скрипт берёт из него остаток.
// Хранится только число, валюта и время, только на этом iPhone. Текст SMS не сохраняется и никуда не отправляется.

const CARD_NAME = "Карта MICB";
const TONES = ["#E2CBFF", "#C89CFF", "#AC78F3", "#8A4FDB"], EMPTY = "#2F2240";
const INK = "#F3EAFF", GRAY = "#A9A0B8", GROUND = "#000000";
const GLYPH = ["1100000", "1100000", "1100000", "1100000", "1100000", "1100000", "1100000", "1111111", "1111111"];

const files = FileManager.local();
const PATH = files.joinPath(files.documentsDirectory(), "micb-balance.json");
const load = () => { try { return JSON.parse(files.readString(PATH)); } catch (e) { return null; } };
const save = (balance, currency) => {
  const old = load(), same = old && old.currency === currency;
  files.writeString(PATH, JSON.stringify({ balance, currency, top: Math.max(balance, same ? old.top : 0), at: Date.now() }));
};

// "1,234.56", "1.234,56", "1 234,56", "1234.5" -> число
function toNumber(raw) {
  const s = raw.replace(/[\s\u00a0\u202f']/g, "").replace("−", "-");
  const cents = s.match(/[.,](\d{1,2})$/);
  const whole = (cents ? s.slice(0, -cents[0].length) : s).replace(/[.,]/g, "");
  return Number(whole + (cents ? "." + cents[1] : ""));
}

// Остаток: число сразу после слова «остаток / sold / disponibil / balance ...»
function parseBalance(text) {
  const words = "disponibil[a-zăîâ]*|disp|dostupno|dost|sold(?:ul)?|balan[tțţ]a|balance|bal|ostatok|доступно|дост|остаток|баланс";
  const number = "[-−]?(?:\\d{1,3}(?:[ \\u00a0\\u202f',.]\\d{3})+(?:[.,]\\d{1,2})?|\\d+(?:[.,]\\d{1,2})?)(?!\\d)";
  const clean = String(text || "").replace(/\d*[*•xXхХ]+[*•.\s]*\d{2,4}(?!\d)/g, " ");   // убираем номер карты вида 5***1234
  const found = clean.match(new RegExp("(?:^|[^a-zа-яăâîșțşţ])(?:" + words + ")(?![a-zа-яăâîșțşţ])[^\\d\\n−-]{0,25}(" + number + ")\\s*(MDL|LEI|EUR|USD)?", "i"));
  if (!found) return null;
  const before = found[0].match(/\b(MDL|LEI|EUR|USD)\b/i), currency = (found[2] || (before && before[1]) || "MDL").toUpperCase();
  const balance = toNumber(found[1]);
  return Number.isFinite(balance) ? { balance, currency: currency === "LEI" ? "MDL" : currency } : null;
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
  const stamp = () => {
    if (!d) return "Жду первую SMS";
    const f = new DateFormatter(); f.locale = "ru_RU"; f.dateFormat = "d MMM, HH:mm";
    return f.string(new Date(d.at));
  };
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
  row.addSpacer(); const img = row.addImage(coin(share, !d || d.currency === "MDL")); img.imageSize = new Size(104, 104);
  return w;
}

async function main() {
  if (config.runsInWidget) { Script.setWidget(buildWidget(config.widgetFamily)); return; }
  const sms = args.shortcutParameter;
  if (sms !== null && sms !== undefined) {
    const found = parseBalance(typeof sms === "string" ? sms : sms.content || sms.body || "");
    if (found) save(found.balance, found.currency);
    Script.setShortcutOutput(found ? "Баланс обновлён" : "В этом сообщении нет остатка");
    return;
  }
  const a = new Alert();
  a.title = "Баланс карты"; a.message = "Введи сумму или вставь текст SMS банка, чтобы проверить, что остаток читается.";
  a.addTextField("Например 1250.40", ""); a.addAction("Сохранить"); a.addAction("Показать виджет"); a.addCancelAction("Закрыть");
  const choice = await a.presentAlert();
  if (choice === -1) return;
  if (choice === 0) {
    const typed = a.textFieldValue(0).trim(), plain = /^[-−]?[\d\s.,']+$/.test(typed) ? { balance: toNumber(typed), currency: (load() || {}).currency || "MDL" } : parseBalance(typed);
    if (!plain || !Number.isFinite(plain.balance)) { const e = new Alert(); e.title = "Остаток не найден"; e.message = "Пришли мне пример SMS без номера карты, и я поправлю скрипт."; e.addAction("Ок"); await e.presentAlert(); return; }
    save(plain.balance, plain.currency);
  }
  await buildWidget("medium").presentMedium();
}

await main();
Script.complete();
