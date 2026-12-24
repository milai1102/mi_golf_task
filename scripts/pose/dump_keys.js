/* 姿勢研究：把上一次整組跑的姿勢樣本（eval_set.py --samples）用 SWING.detect 重跑，倒出每一桿的關鍵時間（站姿、起桿、頂點、擊球、收桿）。
   node scripts/pose/dump_keys.js data/swing/eval/v511_full 輸出.json */
const fs = require("fs"), R = require("path").resolve(__dirname, "../..") + "/", src = ["core.js", "ball.js"].map(n => fs.readFileSync(R + "src/web/swing/" + n, "utf8")).join(""), i = src.indexOf("const SWING"), j = src.indexOf("})();", i);
global.localStorage = { getItem: () => null };
const SWING = eval("(" + src.slice(src.indexOf("(() =>", i), j + 4) + ")");
const dir = process.argv[2], out = [];
for (const f of fs.readdirSync(dir).filter(f => f.endsWith(".json")).sort()) {
  const d = JSON.parse(fs.readFileSync(dir + "/" + f)); if (!d.samples) continue;
  let D = SWING.detect(d.samples, d.dur, {}); if (!D.swings.length) continue;
  const kept = d.swings.map(s => s.hit);
  D.swings.forEach((s, k) => { if (!s.keys) return; const near = kept.some(h => Math.abs(h - s.keys.hit) < 1.2); out.push({ club: d.club, video: d.video, w: d.w, h: d.h, dur: d.dur, k, keys: s.keys, chip: !!s.chip, box: s.box || null, t0: s.t0, t1: s.t1, kept: near }); });
}
fs.writeFileSync(process.argv[3], JSON.stringify(out));
const c = {}; out.forEach(o => { const k = o.club + (o.kept ? "" : "(未收)"); c[k] = (c[k] || 0) + 1; }); console.log(out.length, c);
