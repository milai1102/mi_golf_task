/* 「開球上不上球道」：網頁（roundmap.js 的 driveData／onFairway）和 Python（tests/fairway_ref.py）逐球比，三種情況：
   ① 記下來的全部拿掉、只靠球場檔判斷：每一球和 Python 一樣，沒有描過球道的洞是「沒有判斷」（kind na）而不是沒上；
   ② 有記的（使用者的球位、手錶、匯入檔）一定照記的，球場檔說什麼都不改；只有一種例外：那一洞沒有描過球道、桿弟記的「長草」是自動選的，寫沒有判斷（2026-12-31）；③ 球場檔讀不到（沒網路、沒存過）：沒記的是沒有判斷，有記的照舊。
   也看球場檔的判斷和手錶記的球位一致幾成（低於 85% 就是球場檔或判斷壞了）。
   用法：python3 tests/fairway_ref.py > /tmp/fw.json && node tests/fairway_node.js /tmp/fw.json */
const fs = require("fs"), path = require("path"), vm = require("vm"), ROOT = path.join(__dirname, ".."), ref = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
const html = fs.readFileSync(path.join(ROOT, "reports/index.html"), "utf8"), REPORT = JSON.parse(/const REPORT = (\{.*?\});\n/s.exec(html)[1]);
const mem = {}, localStorage = { getItem: k => k in mem ? mem[k] : null, setItem: (k, v) => { mem[k] = String(v); }, removeItem: k => { delete mem[k]; } }, ctx = { REPORT, localStorage, console }; vm.createContext(ctx);
["myrounds.js", "local.js", "caddie/coursedata.js", "roundmap/roundmap.js"].forEach(n => vm.runInContext(fs.readFileSync(path.join(ROOT, "src/web", n), "utf8"), ctx, { filename: n }));
vm.runInContext("this.LOCAL = LOCAL; this.RMAP = RMAP; this.CD = CD;", ctx);
const L = ctx.LOCAL; mem[L.HK] = JSON.stringify(L.fromFile(JSON.parse(fs.readFileSync(path.join(ROOT, "reports/author_data.json"), "utf8")))); L.reset();
const data = L.SECTIONS.rounds.f(L.db()).data, MD = {}, model = s => MD[s] || (MD[s] = ctx.CD.toCaddie(ctx.CD.parse(fs.readFileSync(path.join(ROOT, "data/course_model", s + ".txt"), "utf8"))));
let bad = 0, au = 0, n = 0, na = 0, ok = 0, g = 0; const B = (...a) => { bad++; console.log("BAD", ...a); }, K = v => v === null ? "na" : v ? "fw" : "miss", kd = d => d.kind === "L" || d.kind === "R" ? "miss" : d.kind;
if (REPORT.geo && Object.keys(REPORT.geo).length) B("成績頁又帶了 REPORT.geo");
ref.forEach(x => { const r = data.find(q => q.date + "|" + q.short === x.key); if (!r) return B("少了", x.key);
  const strip = Object.assign({}, r, { gps: { holes: r.gps.holes, drive: [] } }), at = (q, m) => { const d = ctx.RMAP.driveData(q, m).find(z => z.n === x.n); return d && kd(d); };
  const a = at(strip, model(x.short)); if (a === undefined) return; n++; if (a === "pen") return;
  if (a !== K(x.fw)) B("和 Python 不一樣", x.key, x.n, a, "Python", K(x.fw)); if (a === "na") na++;
  if (x.garmin && x.rec !== undefined && x.rec !== null && x.fw !== null) { g++; if (x.rec === x.fw) ok++; }
  if (x.rec === true || x.rec === false) { const b = at(r, model(x.short)), c = at(r, null), auto = !x.garmin && x.rec === false && x.fw === null; if (auto) au++; if ((auto ? b !== "na" && b !== "miss" : b !== K(x.rec)) || c !== K(x.rec)) B("記下來的被改掉", x.key, x.n, b, c, "記的", x.rec); }
  if (at(strip, null) !== "na") B("球場檔讀不到卻有判斷", x.key, x.n); });
console.log(`開球 ${n} 球和 Python 比過，沒有判斷 ${na} 球；和手錶記的球位一致 ${ok}/${g}（${(100 * ok / g).toFixed(1)}%）；沒描過球道、自動選長草的 ${au} 球沒有判斷`);
if (n < 400) B("比到的球太少", n); if (ok / g < 0.85) B("和手錶的一致率太低");
/* 沒有描過球道的球場：一律沒有判斷 */
["台北", "揚昇"].forEach(s => { const m = model(s); m.course.layouts.forEach(l => l.holes.forEach(H => { const v = ctx.RMAP.onFairway(H, m.geo[l.cid][String(H.h)], H.path[Math.floor(H.path.length / 2)]); if (v !== null) B(s, H.h, "沒有描過球道卻有判斷", v); })); });
console.log(bad ? `不對 ${bad} 處` : "全部通過"); process.exit(bad ? 1 : 0);
