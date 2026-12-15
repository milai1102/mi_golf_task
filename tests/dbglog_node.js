/* 除錯紀錄的保存（MILOG）和寫進影片檔（MIlg）的測試：node tests/dbglog_node.js [影片.mp4]
   ① 限頻：高頻的同一類一分鐘只留 8 行＋一行省略，錯誤和重要的行不限 ② 上限：超過行數丟最舊的 ③ since：記號之後的、超過大小留最新的和錯誤的
   ④ 給了影片：mp4Cut 帶紀錄 → mp4Log 讀回來一致；沒有紀錄不寫 MIlg；再剪一次會接在後面；MIsw 照舊讀得到、帶不帶紀錄 mdat 的範圍都一樣 */
const fs = require("fs"), path = require("path"); let bad = 0; const ok = (c, m) => { console.log((c ? "ok  " : "FAIL ") + m); if (!c) bad++; };
const MILOG = require(path.join(__dirname, "../src/web/swing/dbglog.js"));
let T = 1e12; const L = MILOG.mk({ on: true, idb: null, now: () => T, max: 500 });
for (let i = 0; i < 100; i++) { T += 100; L.add("站位偵測", { i }); } ok(L.count() === 8, "限頻：100 行留 8 行（" + L.count() + "）");
T += 61000; L.add("站位偵測", { i: 999 }); ok(L.lines().some(s => /另外 92 行省略/.test(s)), "省略的行數寫一行");
for (let i = 0; i < 50; i++) { T += 10; L.add("軌跡", { i }); L.add("找球失敗", { i }); } ok(L.lines().filter(s => / 軌跡 /.test(s)).length === 50 && L.lines().filter(s => /找球失敗/.test(s)).length === 50, "重要的和錯誤的不限");
const mk0 = L.mark(); for (let i = 0; i < 1000; i++) { T += 1000; L.add("雜項" + (i % 200), "x".repeat(100)); } ok(L.count() === 500, "超過上限丟最舊的（" + L.count() + "）");
const L2 = MILOG.mk({ on: true, idb: null, now: () => T }); L2.add("==== 開頭"); L2.add("前面"); const m2 = L2.mark(); T += 5; L2.add("錄影", { a: 1 }); L2.add("出錯", "早的錯誤"); for (let i = 0; i < 3000; i++) { T += 70000; L2.add("步驟", "y".repeat(200)); }
const s1 = L2.since(m2, 1e9).split("\n"); ok(/====/.test(s1[0]) && !s1.includes("前面") && s1.length === 3003, "since：開頭那一行＋記號之後的（" + s1.length + "）");
const s2 = L2.since(m2, 20000); ok(Buffer.byteLength(s2) <= 20000 && /早的錯誤/.test(s2) && /省略/.test(s2) && s2.split("\n").pop() === s1[s1.length - 1], "since：超過大小留最新的＋錯誤（" + Buffer.byteLength(s2) + " B）");
ok(L2.since(L2.mark()) === "", "沒有新的紀錄＝空字串");
const t0 = Date.now(), L3 = MILOG.mk({ on: true, idb: null }); for (let i = 0; i < 30000; i++) L3.add("軌跡", { i, v: "abcdefghij" }); ok(Date.now() - t0 < 1500 && L3.count() === 10000, "寫 3 萬行 " + (Date.now() - t0) + " ms，留 1 萬行");
const L4 = MILOG.mk({ on: false, idb: null }); L4.add("錄影", 1); ok(L4.count() === 0 && L4.since(0) === "", "除錯模式關著：不記"); L4.on(true); L4.add("錄影", 2); ok(L4.count() === 1, "打開之後才記");
const src = process.argv[2];
if (src) { global.SWING = {}; eval(fs.readFileSync(path.join(__dirname, "../src/web/swing/clip.js"), "utf8"));
  const buf = fs.readFileSync(src), boxes = []; for (let p = 0; p + 8 <= buf.length;) { let sz = buf.readUInt32BE(p); const t = buf.toString("latin1", p + 4, p + 8); if (sz === 1) sz = Number(buf.readBigUInt64BE(p + 8)); else if (sz === 0) sz = buf.length - p; boxes.push({ t, p, sz }); p += sz; }
  const head = new Uint8Array(Buffer.concat(boxes.filter(b => b.t === "ftyp" || b.t === "moov").map(b => buf.subarray(b.p, b.p + b.sz)))), segs = [{ t0: 0, t1: 1e9 }], meta = () => ({ app: "t" });
  const log = "==== 2026-12-16 v0 測試\n08:00:01.0 錄影 {\"a\":1}\n08:00:09.5 軌跡 {\"yd\":120}";
  const a = SWING.mp4Cut(head, segs, meta), b = SWING.mp4Cut(head, segs, meta, log), c = SWING.mp4Cut(head, segs, meta, "");
  ok(!a.err && !b.err && SWING.mp4Log(a.head) === null && SWING.mp4Log(c.head) === null, "沒有紀錄不寫 MIlg"); ok(SWING.mp4Log(b.head) === log, "寫進去、讀回來一致");
  ok(SWING.mp4Info(b.head) && SWING.mp4Info(b.head).app === "t" && JSON.stringify(SWING.mp4Info(b.head)) === JSON.stringify(SWING.mp4Info(a.head)), "MIsw 照舊"); ok(JSON.stringify(a.ranges) === JSON.stringify(b.ranges) && b.head.length - a.head.length === 8 + Buffer.byteLength(log), "只多一個 MIlg 盒子，影像聲音的範圍一樣");
  const out = Buffer.concat([Buffer.from(b.head)].concat(b.ranges.map(([o, l]) => buf.subarray(o, o + l)))), bx = []; for (let p = 0; p + 8 <= out.length;) { const sz = out.readUInt32BE(p); bx.push({ t: out.toString("latin1", p + 4, p + 8), p, sz }); p += sz; }
  const h2 = new Uint8Array(Buffer.concat(bx.filter(x => x.t === "ftyp" || x.t === "moov").map(x => out.subarray(x.p, x.p + x.sz)))), d = SWING.mp4Cut(h2, segs, meta, "09:00:00.0 再存一次"), e = SWING.mp4Cut(h2, segs, meta), f = SWING.mp4Cut(h2, segs, meta, "z".repeat(50) + "\n" + "w".repeat(50), 80);
  ok(SWING.mp4Log(d.head) === log + "\n09:00:00.0 再存一次", "再剪一次：接在原本的後面"); ok(SWING.mp4Log(e.head) === log, "再剪一次沒有新紀錄：原本的留著"); ok(SWING.mp4Log(f.head) === "w".repeat(50), "超過上限留後面的整行");
  if (process.argv[3]) fs.writeFileSync(process.argv[3], out); }
console.log(bad ? "有 " + bad + " 項沒過" : "全部通過"); process.exit(bad ? 1 : 0);
