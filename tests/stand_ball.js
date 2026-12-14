// 錄影前找球（stand.js 的 ballPick）和離線版（scripts/ball_model/stand_ball_eval.py 的 web_pick）逐張比對。
// 先跑 scripts/ball_model/stand_ball_dump.py 產生 data/swing/eval/stand_ball_crops/，再 node tests/stand_ball.js
const fs = require("fs"), path = require("path");
const src = fs.readFileSync(path.join(__dirname, "../src/web/swing/stand.js"), "utf8");
const core = src.slice(src.indexOf("/*BALLPICK*/"), src.indexOf("/*BALLPICK_END*/"));
const ballPick = new Function(core + "\nreturn ballPick;")();
const dir = process.argv[2] || path.join(__dirname, "../data/swing/eval/stand_ball_crops");
const { P, items } = JSON.parse(fs.readFileSync(path.join(dir, "index.json"), "utf8"));
let same = 0, near = 0, ms = 0; const bad = [];
for (const it of items) {
  const px = new Uint8ClampedArray(fs.readFileSync(path.join(dir, it.i + ".rgba"))), pm = new Uint8Array(fs.readFileSync(path.join(dir, it.i + ".pm")));
  const t = Date.now(), r = ballPick(px, it.w, it.h, pm, it.pX, it.pY, it.Hk, P); ms += Date.now() - t;
  const d = Math.hypot(r.bx - it.py[0], r.by - it.py[1]), ok = (r.bw >= P.wmin) === (it.py[2] >= P.wmin);
  if (d === 0 && ok) same++; if (d <= 3 && ok) near++; else bad.push({ i: it.i, js: [r.bx, r.by, +r.bw.toFixed(3)], py: [it.py[0], it.py[1], +it.py[2].toFixed(3)] });
}
console.log(`${items.length} 桿：位置完全一樣 ${same}、差 3 像素以內 ${near}（球約 12 像素）；每桿平均 ${(ms / items.length).toFixed(1)} ms`);
if (bad.length) console.log("不一樣的：", JSON.stringify(bad.slice(0, 10)));
process.exit(near >= items.length * 0.95 ? 0 : 1);
