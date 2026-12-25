/* 暫停再繼續的錄影，聲音對回畫面（2026-12-25，docs/2026-12/2026-12-25_暫停後的聲音.md）：ball.js 的 SWING.pauseGaps、defragPlan。
   用法：node tests/avpause_node.js                                    合成的，不用影片，不到 1 秒
         node tests/avpause_node.js 分段的錄影.mp4 [輸出.mp4]           真的檔：印出丟了哪幾個封包、寫出重排後的檔 */
const fs = require("fs"), W = __dirname + "/../src/web/swing/"; global.localStorage = { getItem: () => null };
const src = ["core.js", "ball.js"].map(n => fs.readFileSync(W + n, "utf8")).join(""), i0 = src.indexOf("const SWING"), j0 = src.indexOf("})();", i0), SWING = eval("(" + src.slice(src.indexOf("(() =>", i0), j0 + 4) + ")");
const [f, o] = process.argv.slice(2);
const topOf = u => { const r = [], U = p => ((u[p] << 24) | (u[p + 1] << 16) | (u[p + 2] << 8) | u[p + 3]) >>> 0; let p = 0; while (p + 8 <= u.length) { let z = U(p); const t = String.fromCharCode(...u.subarray(p + 4, p + 8)); if (z === 1) z = U(p + 8) * 4294967296 + U(p + 12); else if (z === 0) z = u.length - p; if (z < 8 || p + z > u.length) break; r.push({ t, p, e: p + z, b: t === "moov" || t === "moof" ? u.subarray(p, p + z) : null }); p += z; } return r; };
if (f) { const u = new Uint8Array(fs.readFileSync(f)), P = SWING.defragPlan(topOf(u), u.length); if (!P) { console.log("不是分段的 MP4"); process.exit(1); } console.log(JSON.stringify(P.av)); if (o) { const w = fs.openSync(o, "w"); fs.writeSync(w, P.head); P.ranges.forEach(([a, l]) => fs.writeSync(w, u.subarray(a, a + l))); fs.closeSync(w); } process.exit(0); }
let bad = 0; const ok = (n, got, want) => { const p = JSON.stringify(got) === JSON.stringify(want); if (!p) bad++; console.log((p ? "OK  " : "NG  ") + n + "：" + JSON.stringify(got) + (p ? "" : "（要 " + JSON.stringify(want) + "）")); };
/* 合成：48 kHz，聲音每一段 400 個封包；影像照 WebKit：每一格的時間落在聲音封包的格子上，每次暫停聲音多 3 個封包、影像多走 lost 個封包 */
const pk = 1024 / 48000, mk = (lost, six, noGrid) => { const A = [], V = [], K = []; let v0 = 2112 / 48000; lost.concat([0]).forEach((L, s) => { for (let i = 0; i < 400; i++) A.push({ z: 380 + (i * 37) % 60 }); for (let i = 0; i < 270; i++) { const t = v0 + Math.round(i / 30 / pk) * pk + (noGrid ? ((i * 7919) % 100) / 100 * pk : ((i % 3) - 1) * 0.0006); V.push(t); if (i % 30 === 0) K.push(t); } if (s < lost.length) { for (let i = 0; i < six; i++) A.push({ z: 6 }); A.push({ z: 150 }); v0 += (400 + L) * pk; } }); return [A, 48000, V, K, 0]; };
const show = a => SWING.pauseGaps(...a).map(g => [g.n, g.lag]);
ok("兩次暫停（iPhone：第一次影像多走 1.86 個封包）→ 丟 1 個、3 個", show(mk([1.86, 0], 2)), [[1, 1.14], [3, 3]]);
ok("只有 1 個 6 位元組封包也認得", show(mk([1.86, 0], 1)), [[1, 1.14], [3, 3]]);
ok("四次暫停", show(mk([1.86, 0, 0, 0], 2)).map(x => x[0]), [1, 3, 3, 3]);
ok("沒有暫停 → 不動", show(mk([], 2)), []); ok("影像的時間不在格子上 → 看不出來、不動", show(mk([1.86, 0], 2, true)), []);
ok("連續很多無聲封包（麥克風沒聲音）→ 不動", show(mk([1.86, 0], 9)), []);
{ const a = mk([1.86], 2); a[3] = a[3].filter(k => Math.abs(k - 401 * pk) > 0.4); ok("旁邊沒有影像的關鍵格 → 不動", show(a), []); }
{ const a = mk([0], 2), g = SWING.pauseGaps(...a)[0]; ok("丟 3 個：兩個無聲＋前面一個，後面的前導留著", [g.from, g.n, a[0][g.from + g.n].z], [399, 3, 150]); }
console.log(bad ? `${bad} 項不對` : "全部對"); process.exit(bad ? 1 : 0);
