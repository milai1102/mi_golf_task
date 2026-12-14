/* 離線重跑找揮桿（SWING.detect），不用開瀏覽器，幾秒鐘：改了找揮桿的門檻或規則時先用這個比。
   要有樣本：eval_set.py 加 --samples 跑出來的結果。
   用法（repo 根目錄）：node scripts/ball_model/redetect.js data/swing/eval/<次> ['{"門檻":值}'] [-v] */
const fs = require("fs"), R = require("path").resolve(__dirname, "../..") + "/", src = ["core.js", "ball.js"].map(n => fs.readFileSync(R + "src/web/swing/" + n, "utf8")).join(""), i = src.indexOf("const SWING"), j = src.indexOf("})();", i);
global.localStorage = { getItem: () => null };
const SWING = eval("(" + src.slice(src.indexOf("(() =>", i), j + 4) + ")");
const dir = process.argv[2], cfg = JSON.parse(process.argv[3] && process.argv[3] !== "-v" ? process.argv[3] : "{}"), T = JSON.parse(fs.readFileSync(R + "data/swing/truth/swings.json")), C = JSON.parse(fs.readFileSync(R + "data/swing/truth/counts.json"));
let tot = 0, got = 0, fp = 0, rows = [];
for (const f of fs.readdirSync(dir).filter(f => f.endsWith(".json")).sort()) {
  const d = JSON.parse(fs.readFileSync(dir + "/" + f)); if (!d.samples) continue; const key = d.club + "/" + d.video.replace(/\.[^.]+$/, ""); const c = C[key]; if (!c || c.drop) continue; const tr = T[key] || { hits: [], practice: [] };
  let D = SWING.detect(d.samples, d.dur, cfg); if (!D.swings.length) { const D2 = SWING.detect(d.samples, d.dur, Object.assign({ relax: true }, cfg)); if (D2.swings.length) D = D2; }
  const hits = D.swings.map(s => s.keys ? s.keys.hit : s.hit), ref = tr.hits.concat(tr.practice || []), used = new Set(); let m = 0, f1 = 0;
  for (const h of hits) { let k = -1, bd = 1.2; ref.forEach((r, ix) => { if (!used.has(ix) && Math.abs(r - h) < bd) { bd = Math.abs(r - h); k = ix; } }); if (k >= 0) { used.add(k); if (k < tr.hits.length) m++; } else f1++; }
  const n = c.n, cut = Math.min(n, m + Math.max(0, (n - tr.hits.length) > 0 ? Math.min(f1, n - tr.hits.length) : 0)); tot += n; got += cut; fp += Math.max(0, hits.length - n);
  rows.push(`${key.slice(0, 60).padEnd(60)} ${String(n).padStart(3)} ${String(hits.length).padStart(4)} ${String(m).padStart(4)} ${String(f1).padStart(4)}  ${hits.map(x => x.toFixed(1)).join(",")}`);
}
if (process.argv.includes("-v")) console.log("影片  答案 切到 對上 多的\n" + rows.join("\n"));
console.log(`對上答案 ${got}/${tot} = ${(100 * got / tot).toFixed(1)}%   超過答案的桿數 ${fp}`);
