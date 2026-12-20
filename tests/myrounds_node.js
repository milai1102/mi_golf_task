/* 「成績→我的」對照測試：同一份桿弟紀錄（data/raw/caddie/），網頁的 src/web/myrounds.js 和 Python 的正式流程（tests/myrounds_ref.py）逐洞比對。
   兩條路都比：① 直接拿 data/raw/caddie 的格式算卡片；② 先轉回手機上的格式（mi-caddie-days、補登、新格式的下水／OB），走 MYR.sync 存檔、再算卡片。
   用法：python3 tests/myrounds_ref.py > /tmp/ref.json && node tests/myrounds_node.js /tmp/ref.json */
const fs = require("fs"), path = require("path"), vm = require("vm");
const ROOT = path.join(__dirname, ".."), ref = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
const html = fs.readFileSync(path.join(ROOT, "reports/index.html"), "utf8"), REPORT = JSON.parse(/const REPORT = (\{.*?\});\n/s.exec(html)[1]);
const mem = {}, localStorage = { getItem: k => k in mem ? mem[k] : null, setItem: (k, v) => { mem[k] = String(v); }, removeItem: k => { delete mem[k]; } };
const ctx = { REPORT, localStorage, console }; vm.createContext(ctx);
["myrounds.js", "local.js"].forEach(n => vm.runInContext(fs.readFileSync(path.join(ROOT, "src/web", n), "utf8"), ctx, { filename: n }));
vm.runInContext("this.MYR = MYR; this.LOCAL = LOCAL;", ctx);
const MYR = ctx.MYR, L = ctx.LOCAL, cc = REPORT.cc, myRounds = () => { L.reset(); return L.SECTIONS.rounds.f(L.makeDb(MYR.rowsAll())).data; };
const raws = fs.readdirSync(path.join(ROOT, "data/raw/caddie")).filter(f => f.endsWith(".json")).sort().map(f => JSON.parse(fs.readFileSync(path.join(ROOT, "data/raw/caddie", f), "utf8")));
if (process.env.MYR_EXTRA) fs.readdirSync(process.env.MYR_EXTRA).filter(f => f.endsWith(".json")).sort().forEach(f => raws.push(JSON.parse(fs.readFileSync(path.join(process.env.MYR_EXTRA, f), "utf8"))));
raws.sort((x, y) => (x.date + x.course_short) < (y.date + y.course_short) ? -1 : 1);
let bad = 0;
const cmp = (tag, got) => {
  if (got.length !== ref.length) { console.log(tag, "場數不同", got.length, ref.length); bad++; return; }
  ref.forEach(R => { const G = got.find(g => g.date === R.date && g.short === R.short); if (!G) { console.log(tag, "少了", R.date, R.short); bad++; return; }
    const keys = ["course", "cat", "tag", "n", "strokes", "over", "putts", "parts", "combo", "clubs", "site", "gps"];   /* hcp 不比：這裡的 Python 只有這幾場，借不到同一區手錶計分卡的難度（網頁用的是 REPORT.cc.rate，另外對過） */
    keys.forEach(k => { if (JSON.stringify(G[k]) !== JSON.stringify(R[k])) { console.log(tag, R.date, k, JSON.stringify(G[k]), "Python", JSON.stringify(R[k])); bad++; } });
    if (JSON.stringify(G.len) !== JSON.stringify(R.len)) { console.log(tag, R.date, "len"); bad++; }
    R.holes.forEach((h, i) => { if (JSON.stringify(G.holes[i]) !== JSON.stringify(h)) { console.log(tag, R.date, "第", i + 1, "洞", JSON.stringify(G.holes[i]), "Python", JSON.stringify(h)); bad++; } });
    console.log(tag, R.date, R.short, "總桿", G.strokes, "/", R.strokes, "推桿", G.putts, "/", R.putts, G.holes.length, "洞"); });
};
cmp("raw", MYR.build(cc, raws));
/* ② 手機上的格式：第一場放 mi-caddie-shots（今天）、其他放 mi-caddie-days；最後一場的後九改成補登；下水／OB 改成新格式（記在打出去的那一桿） */
const toPhone = r => { const holes = {}, C = cc.courses.find(c => c.short === r.course_short);
  Object.entries(r.holes).forEach(([ck, v]) => { const [cid, h] = ck.split("_"), li = C.layouts.findIndex(L => L.cid === cid);
    const s = v.shots.map(x => { const o = { c: x.club, t: x.t, p: [0, 0] }; if (x.drag) o.f = [x.drag[0], x.drag[1], 5, 1]; else if (x.lat != null) o.f = [x.lat, x.lon, x.acc == null ? 5 : x.acc, 1];   /* 圖上拖過的位置：手機上是圖上的點＋圖框，這裡直接當成那一點的 GPS */ if (x.lie) o.l = x.lie; if (x.pen) o.pen = x.pen; if (x.est) o.est = 1; if (x.ins) o.ins = 1; if (x.auto) o.auto = 1; return o; });
    s.forEach((o, i) => { const nx = s[i + 1]; if (nx && ["W", "O1", "O2"].includes(nx.l)) { o.hz = nx.l; o.pen = nx.pen || 1; delete nx.l; delete nx.pen; } });
    holes[`${r.course_short}|${li}|${h}`] = Object.assign({ on: v.on, putts: v.putts, s }, v.steps != null ? { steps: v.steps } : {}, v.st ? { st: v.st } : {}, v.pp ? { pp: { p: [0, 0], f: [v.pp.lat, v.pp.lon, 5, 1], t: v.pp.t } } : {}); });
  return { day: r.date, holes }; };
const ph = raws.map(toPhone), last = ph[ph.length - 1], days = {}, post = {};
ph.slice(0, -1).forEach(d => { days[d.day] = d; });
const ks = Object.keys(last.holes), back = ks.slice(9), front = {}, pb = {}; ks.forEach(k => (back.includes(k) ? pb : front)[k] = last.holes[k]);
mem["mi-caddie-shots"] = JSON.stringify({ day: last.day, holes: front }); mem["mi-caddie-post"] = JSON.stringify({ [last.day]: { day: last.day, holes: pb } }); mem["mi-caddie-days"] = JSON.stringify(days);
mem["mi-caddie-view"] = JSON.stringify({ day: "2026-12-14", holes: { "南寶|0|1": { on: 2, putts: 2, s: [] } } });
MYR.sync(); const A = JSON.parse(mem[MYR.AK]); console.log("存檔", Object.keys(A).join(" "));
if (!myRounds().length) { console.log("每洞都記完卻沒有自動列出來"); bad++; }
Object.keys(A).forEach(k => { const [d, sh] = k.split("|"); if (!MYR.ready(d, sh)) { console.log("每一洞都記了卻不算完成", k); bad++; } });
cmp("phone", myRounds());
/* 同一場匯入的歷史（mi-hist）和桿弟兩邊都有：用新的那一份（使用者 2026-12-18）。匯入的看檔案匯出的時間，桿弟的看最後一次改的時間（每一洞的 ed） */
{ const iso = ms => new Date(ms).toISOString(), D0 = Object.keys(days)[0], cad = MYR.rowsAll().find(R => R.key.startsWith(D0 + "|")), e0 = MYR.edOf(JSON.parse(mem[MYR.AK])[cad.key]);
  const strokesOf = () => { L.reset(); const R = L.allRounds().find(x => x.key === cad.key); return R.r[6]; }, real = cad.r[6];
  const imp = t => { const R = JSON.parse(JSON.stringify(cad)); R.r[6] = 999; R.t = iso(t); delete R.ed; mem["mi-hist"] = JSON.stringify({ v: 1, at: iso(t), rounds: { [cad.key]: R }, cad: null }); };
  const chk = (what, want) => { const g = strokesOf(); if (g !== want) { console.log("新的為準：" + what + "，該用", want === 999 ? "匯入的" : "桿弟的", "卻是", g); bad++; } else console.log("新的為準：" + what + " → " + (want === 999 ? "匯入的" : "桿弟的")); };
  if (!(e0 > 0)) { console.log("桿弟的場次沒有改的時間"); bad++; }
  imp(e0 + 60000); chk("先記桿弟、之後匯出的檔", 999);
  const t1 = e0 + 120000, dy = JSON.parse(mem["mi-caddie-days"]), hk = Object.keys(dy[D0].holes)[0]; dy[D0].holes[hk].ed = t1; mem["mi-caddie-days"] = JSON.stringify(dy); MYR.sync();
  chk("匯入之後在桿弟改", real);
  imp(t1 + 60000); chk("改完之後又匯入更新的檔", 999);
  imp(e0 - 60000); const dy2 = JSON.parse(mem["mi-caddie-days"]); delete dy2[D0].holes[hk].ed; mem["mi-caddie-days"] = JSON.stringify(dy2); MYR.sync(); chk("沒有 ed 的舊紀錄、比記錄時間舊的檔（逐洞：沒有 ed 的洞看記錄的時間）", real);
  imp(e0 + 1); chk("沒有 ed 的舊紀錄、之後匯出的檔", 999);
  delete mem["mi-hist"]; L.reset(); }
/* 桿弟只留 14 天：手機上的紀錄清掉之後，存檔裡的還在 */
mem["mi-caddie-days"] = "{}"; MYR.sync(); if (myRounds().length !== ref.length) { console.log("清掉之後場次不見了"); bad++; } else console.log("桿弟的紀錄過期清掉之後，存檔的", ref.length, "場還在");
console.log(bad ? `不一致 ${bad} 處` : "全部一致"); process.exit(bad ? 1 : 0);
