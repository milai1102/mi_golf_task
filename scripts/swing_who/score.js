/* 分人的成績：群數、對幾桿、錯放、拆開、併錯。用法：node score.js 影像資料夾 答案資料夾 日期,… [--cfg JSON] [-v] [--noctx]
   一群的主人＝裡面最多桿的那個人；不是主人的＝錯放（別人的球進了你的影片）。拆開＝同一個人多出來的群數；併錯＝沒有自己的群的人數 */
const WHO = require("./who.js"), load = require("./load.js"), fs = require("fs"), arg = k => { const i = process.argv.indexOf(k); return i > 0 ? process.argv[i + 1] : null; };
const score = (S, r) => { const G = {}; S.forEach((s, i) => { if (s.who === "?") return; (G[r.g[i]] = G[r.g[i]] || []).push(i); }); const own = {}, bad = []; Object.keys(G).forEach(k => { const c = {}; G[k].forEach(i => c[S[i].who] = (c[S[i].who] || 0) + 1); const o = Object.keys(c).sort((a, b) => c[b] - c[a])[0]; own[k] = o; G[k].forEach(i => { if (S[i].who !== o) bad.push(i); }); });
  const people = [...new Set(S.map(s => s.who).filter(w => w !== "?"))], big = {}; Object.keys(G).forEach(k => { const c = G[k].filter(i => S[i].who === own[k]).length; if (!big[own[k]] || c > big[own[k]]) big[own[k]] = c; });
  return { n: S.length, people: people.length, groups: Object.keys(G).length, ok: Object.values(big).reduce((a, b) => a + b, 0), bad, split: Object.values(own).length - new Set(Object.values(own)).size, merged: people.filter(p => !Object.values(own).includes(p)).length, own }; };
module.exports = { score };
if (require.main === module) { const [dir, tr, days] = process.argv.slice(2), V = process.argv.includes("-v"), cfg = JSON.parse(arg("--cfg") || "{}");
  for (const day of days.split(",")) { const S = load(WHO, dir, day, tr); if (!S.length) continue; for (const [nm, c, x] of [["外觀", { ...cfg, flat: true }, false], ["＋同一段", cfg, false], ["＋洞號", cfg, true]]) { const t0 = performance.now(), r = WHO.group(S, c, x), q = score(S, r);
      console.log(day, nm.padEnd(5, "　"), `${q.n} 桿 ${q.people} 人 → ${q.groups} 群｜對 ${q.ok}｜錯放 ${q.bad.length}｜拆開 ${q.split}｜併掉 ${q.merged}｜${Math.round(performance.now() - t0)} ms`, V && q.bad.length ? q.bad.map(i => S[i].id + S[i].who + "→" + q.own[r.g[i]] + "(" + r.sure[i] + ")").join(" ") : "");
      if (V && x) { const L = {}; S.forEach((s, i) => (L[r.g[i]] = L[r.g[i]] || []).push(s.who)); console.log("   ", Object.values(L).map(a => a.join("")).join(" | ")); } } } }
