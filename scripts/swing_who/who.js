/* 分人的計算在 src/web/swing/who.js（網頁用的那一份，只有這一份）；這裡讀進來，另外加上比較用的幾種做法和還沒上線的前九後九。說明在 docs/2026-12/2026-12-27_選人輸出.md */
const SWING = {}; eval(require("fs").readFileSync(require("path").join(__dirname, "../../src/web/swing/who.js"), "utf8"));
const WHO = SWING.WHO, { CFG, link, cluster } = WHO;
/* 只拿一桿當樣本找他的（不先分群）：grow＝false 只和這一桿比；true＝最像的一段先收，收進來的也當樣本，同一段裡沒被選到的當成「不是他」 */
const like = (S, i0, cfg, o) => { o = Object.assign({ ctx: true, grow: true, M: null }, o); const C = Object.assign({}, CFG, cfg), n = S.length, M = o.M || S.map((_, i) => S.map((_, j) => i === j ? 0 : link(S[i], S[j], C, o.ctx))), key = i => S[i].day + S[i].clip, me = [i0], no = [], done = new Set();
  if (!o.grow) return S.map((_, j) => j).filter(j => j === i0 || M[i0][j] > 0);
  const top = (j, A) => { if (!A.length) return -9; const q = A.map(k => M[j][k]).sort((x, y) => y - x).slice(0, C.top); return q.reduce((x, y) => x + y, 0) / q.length; }, take = k => { done.add(k); for (let j = 0; j < n; j++) if (key(j) === k && !me.includes(j)) { if (me.some(q => key(q) === k && M[q][j] > 0)) me.push(j); else no.push(j); } };
  take(key(i0)); for (;;) { let bv = 0, b = -1; for (let j = 0; j < n; j++) { if (done.has(key(j))) continue; const v = top(j, me), w = top(j, no); if (v <= 0 || w >= v) continue; const s = v - Math.max(0, w); if (s > bv) { bv = s; b = j; } } if (b < 0) break; me.push(b); take(key(b)); } return me.sort((x, y) => x - y); };
const group = (S, cfg, ctx = true) => { const C = Object.assign({}, CFG, cfg), n = S.length, M = S.map(() => new Array(n).fill(0)); for (let i = 0; i < n; i++) for (let j = 0; j < i; j++) M[i][j] = M[j][i] = link(S[i], S[j], C, ctx);
  const G = cluster(M, n).sort((a, b) => b.length - a.length), g = new Array(n); G.forEach((q, k) => q.forEach(i => { g[i] = k; }));
  /* 有沒有把握：和自己這一群的平均把握，比第二像的那一群高多少 */ const sure = S.map((_, i) => { const v = G.map(q => { const o = q.filter(j => j !== i); return o.length ? o.reduce((s, j) => s + M[i][j], 0) / o.length : 0; }); const own = v[g[i]], alt = Math.max(-9, ...v.filter((_, k) => k !== g[i])); return +(own - alt).toFixed(2); });
  return { g, sure, n: G.length, M }; };
/* 選好的一個人 → 前九、後九各一支。shots 照打的先後：[{ hole: "5", area: "B" 或 "", secs }]（沒有洞號 hole 是 null）。
   1–9 和 10–18 分開（九洞組合的球場照區），先打的那一邊在前面；沒有洞號的跟著前後的桿；整天都沒有洞號就在中間（照秒數對半）切；只打一邊、或全部不到 short 秒就一支。
   回傳 [{ name, i: [第幾個…], secs, mbps, mb }]；mbps＝整支不超過 maxMB 的位元率（最多 top） */
const halves = (S, o) => { o = Object.assign({ short: 75, maxMB: 140, top: 16, low: 5 }, o); const n = S.length, tot = S.reduce((a, s) => a + s.secs, 0), key = S.map(s => s.hole == null ? null : (s.area || "") + (+s.hole > 9 ? "2" : "1")), K = [...new Set(key.filter(Boolean))]; let h;
  if (n < 2 || tot <= o.short) h = S.map(() => 0); else if (!K.length) { let a = 0; h = S.map(s => { const r = a + s.secs / 2 > tot / 2 ? 1 : 0; a += s.secs; return r; }); } else { let last = K.length ? key.find(Boolean) : null; h = key.map(k => { if (k) last = k; return Math.min(1, K.indexOf(last)); }); }
  const out = [0, 1].map(k => S.map((_, i) => i).filter(i => h[i] === k)).filter(g => g.length); return out.map((g, k) => { const secs = g.reduce((a, i) => a + S[i].secs, 0), mbps = Math.max(o.low, Math.min(o.top, Math.floor(o.maxMB * 8 / secs * 2) / 2)); return { name: out.length < 2 ? "" : ["前九", "後九"][k], i: g, secs: +secs.toFixed(1), mbps, mb: Math.round(secs * (mbps + 0.16) / 8) }; }); };
module.exports = Object.assign(WHO, { like, group, halves });
