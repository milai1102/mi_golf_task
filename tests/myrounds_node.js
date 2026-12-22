/* 「成績→我的」對照測試：同一份桿弟紀錄（data/raw/caddie/），網頁的 src/web/myrounds.js 和 Python 的正式流程（tests/myrounds_ref.py）逐洞比對。
   兩條路都比：① 直接拿 data/raw/caddie 的格式算卡片；② 先轉回手機上的格式（mi-caddie-days、補登、新格式的下水／OB），走 MYR.sync 存檔、再算卡片。
   用法：python3 tests/myrounds_ref.py > /tmp/ref.json && node tests/myrounds_node.js /tmp/ref.json */
const fs = require("fs"), path = require("path"), vm = require("vm");
const ROOT = path.join(__dirname, ".."), ref = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
const html = fs.readFileSync(path.join(ROOT, "reports/index.html"), "utf8"), REPORT = JSON.parse(/const REPORT = (\{.*?\});\n/s.exec(html)[1]);
/* 球道輪廓（算開球離中線幾碼用）：網站在沒有 data/raw/gps 的副本建的話，REPORT.geo 只有幾座球場。比對算法時缺的從 data/course_geo 補，並且印出來，不默默略過 */
const noGeo = new Set(), geoOf = cid => { const f = path.join(ROOT, "data/course_geo", cid + ".json"); return fs.existsSync(f) ? JSON.parse(fs.readFileSync(f, "utf8")).holes : null; };
REPORT.geo = REPORT.geo || {}; ref.forEach(R => R.holes && R.gps && R.gps.holes.forEach(h => { if (!REPORT.geo[h.cid]) { const g = geoOf(h.cid); if (g) { REPORT.geo[h.cid] = g; noGeo.add(R.short + " " + h.cid); } } }));
const mem = {}, localStorage = { getItem: k => k in mem ? mem[k] : null, setItem: (k, v) => { mem[k] = String(v); }, removeItem: k => { delete mem[k]; } };
const ctx = { REPORT, localStorage, console }; vm.createContext(ctx);
["myrounds.js", "local.js"].forEach(n => vm.runInContext(fs.readFileSync(path.join(ROOT, "src/web", n), "utf8"), ctx, { filename: n }));
vm.runInContext("this.MYR = MYR; this.LOCAL = LOCAL;", ctx);
const MYR = ctx.MYR, L = ctx.LOCAL, cc = REPORT.cc, myRounds = () => { L.reset(); return L.SECTIONS.rounds.f(L.makeDb(MYR.rowsAll())).data; };
const raws = fs.readdirSync(path.join(ROOT, "data/raw/caddie")).filter(f => f.endsWith(".json")).sort().map(f => JSON.parse(fs.readFileSync(path.join(ROOT, "data/raw/caddie", f), "utf8")));
if (process.env.MYR_EXTRA) fs.readdirSync(process.env.MYR_EXTRA).filter(f => f.endsWith(".json")).sort().forEach(f => raws.push(JSON.parse(fs.readFileSync(path.join(process.env.MYR_EXTRA, f), "utf8"))));
raws.sort((x, y) => (x.date + x.course_short) < (y.date + y.course_short) ? -1 : 1);
let bad = 0;
/* 資料庫的列：每一洞、每一桿（球桿、類型、起點和落點的球位、距離公尺／碼、離旗桿、罰桿）逐欄比 */
const HC = ["seq", "hole", "layout", "par", "strokes", "over_par", "putts", "putts_source", "unrecorded", "penalties", "fairway", "length_m", "length_yd", "shots_recorded", "strokes_to_green", "first_putt_steps"], SC = ["seq", "shot_no", "club", "shot_type", "start_lie", "end_lie", "distance_m", "distance_yd", "to_pin_start_m", "to_pin_end_m", "source", "watch_club", "hazard"];
const blank = v => v == null || v === "" ? null : v;   /* 沒有值：網頁是 null，資料庫有的欄位是空字串 */
const cmpRows = (tag, rows) => { let n = 0; ref.forEach(R => { const G = rows.find(x => x && x.key === R.date + "|" + R.short); if (!G) { console.log(tag, "少了", R.date, R.short); bad++; return; }
  [["h", HC, "洞"], ["s", SC, "桿"]].forEach(([t, C, nm]) => { const a = G[t], b = R.db[t]; if (a.length !== b.length) { console.log(tag, R.date, nm + "數不同", a.length, "Python", b.length); bad++; return; }
    b.forEach((y, i) => C.forEach((c, j) => { n++; if (blank(a[i][j]) !== blank(y[j])) { console.log(tag, R.date, R.short, nm, y[0], t === "s" ? y[1] : "", c, a[i][j], "Python", y[j]); bad++; } })); }); }); console.log(tag, "資料庫的洞和每一桿", n, "格都比過"); };
const cmp = (tag, got) => {
  if (got.length !== ref.length) { console.log(tag, "場數不同", got.length, ref.length); bad++; return; }
  ref.forEach(R => { const G = got.find(g => g.date === R.date && g.short === R.short); if (!G) { console.log(tag, "少了", R.date, R.short); bad++; return; }
    const keys = ["course", "cat", "tag", "n", "strokes", "over", "putts", "parts", "combo", "clubs", "site", "gps"];   /* hcp 不比：這裡的 Python 只有這幾場，借不到同一區手錶計分卡的難度（網頁用的是 REPORT.cc.rate，另外對過） */
    keys.forEach(k => { if (JSON.stringify(G[k]) !== JSON.stringify(R[k])) { console.log(tag, R.date, k, JSON.stringify(G[k]), "Python", JSON.stringify(R[k])); bad++; } });
    if (JSON.stringify(G.len) !== JSON.stringify(R.len)) { console.log(tag, R.date, "len"); bad++; }
    R.holes.forEach((h, i) => { if (JSON.stringify(G.holes[i]) !== JSON.stringify(h)) { console.log(tag, R.date, "第", i + 1, "洞", JSON.stringify(G.holes[i]), "Python", JSON.stringify(h)); bad++; } });
    console.log(tag, R.date, R.short, "總桿", G.strokes, "/", R.strokes, "推桿", G.putts, "/", R.putts, G.holes.length, "洞"); });
};
/* 圖框（兩邊共用）對不對：① REPORT.cc 帶的那一個（第 6 格）要和桿弟頁從球場檔轉出來的一樣（旗桿、旗桿往北和往東 300 公尺三個點，差 1.5 像素以內）；② 每一桿的像素長度照圖框的比例尺換回碼，要和這一桿的碼數差 6 碼以內（碼數 0＝罰桿，跳過；記了「開始推桿」的洞，最後一桿的碼數量到推桿起點、線畫到旗桿，也跳過）；旗桿要在 730×730 的圖裡 */
const CDATA = JSON.parse(require("child_process").execFileSync("node", [path.join(ROOT, "src/course_model/caddie_dump.js"), path.join(ROOT, "reports/caddie.html")], { maxBuffer: 1 << 28 }).toString()).data;
const pxOf = (ll, q) => [ll[2] * (q[1] - ll[1]) + ll[3] * (q[0] - ll[0]) + ll[4], ll[5] * (q[1] - ll[1]) + ll[6] * (q[0] - ll[0]) + ll[7]]; let nf = 0;
raws.forEach(r => { const A = cc.courses.find(c => c.short === r.course_short), B = CDATA.find(c => c.short === r.course_short); A.layouts.forEach((l, i) => l.holes.forEach(H => { if (!r.holes[l.cid + "_" + H[0]] || !H[4] || !H[5]) return;
  const b = B.layouts[i].holes.find(x => x.h === H[0]), p = H[4]; nf++; [[0, 0], [300 / 111320, 0], [0, 300 / 101000]].forEach(d => { const q = [p[0] + d[0], p[1] + d[1]], u = pxOf(H[5], q), v = b && b.ll ? pxOf(b.ll, q) : [NaN, NaN], e = Math.hypot(u[0] - v[0], u[1] - v[1]);
    if (!(e <= 1.5)) { console.log("圖框和球場檔不一樣", r.course_short, H[0], e.toFixed(1), "像素"); bad++; } }); })); }); console.log("圖框", nf, "洞和球場檔比過");
const FR = {}; cc.courses.forEach(c => c.layouts.forEach(l => l.holes.forEach(H => { const ll = H[6] || H[5]; if (ll) FR[l.cid + "_" + H[0]] = Math.sqrt(110540 * 111320 * Math.cos(ll[0] * Math.PI / 180) / Math.abs(ll[2] * ll[6] - ll[3] * ll[5])) / 0.9144; })));
const PP = new Set(raws.flatMap(r => Object.entries(r.holes).filter(([, v]) => v.pp).map(([k]) => r.date + "|" + k)));
const frame = got => { let n = 0; got.forEach(G => { if (!G.gps) { console.log("沒有擊球路線", G.date, G.short); bad++; return; } G.gps.holes.forEach(h => { const k = FR[h.cid + "_" + h.h], p = h.pin;
  if (!k || !p || p[0] < 0 || p[1] < 0 || p[0] > 730 || p[1] > 730) { console.log("圖框不對：旗桿不在圖裡", G.date, G.short, h.n, JSON.stringify(p)); bad++; }
  h.shots.forEach((s, i) => { if (!s[6] || s[9] || (i === h.shots.length - 1 && PP.has(G.date + "|" + h.cid + "_" + h.h))) return; n++; const y = Math.hypot(s[4] - s[2], s[5] - s[3]) * k; if (Math.abs(y - s[6]) > 6) { console.log("圖上的長度和碼數對不起來", G.date, G.short, "第", h.n, "洞第", i + 1, "桿", y.toFixed(0), "碼 /", s[6]); bad++; } }); }); }); console.log("圖上的長度和碼數", n, "桿都檢查過"); };
const RAW = MYR.build(cc, raws); cmp("raw", RAW); cmpRows("raw", raws.map(r => MYR.rowsOf(cc, r))); frame(RAW);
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
cmp("phone", myRounds()); cmpRows("phone", MYR.rowsAll());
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
if (noGeo.size) console.log("注意：這份網站的 REPORT.geo 沒有這幾區的球道輪廓（在沒有 data/raw/gps 的副本建的），網頁上這幾區的「開球在不在球道」只看使用者記的球位：" + [...noGeo].join("、"));
console.log(bad ? `不一致 ${bad} 處` : "全部一致"); process.exit(bad ? 1 : 0);
