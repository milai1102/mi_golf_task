/* 一桿的時間拆到函式：node archive/traj_speed/prof.js 資料夾… [--json 檔] [--variant simd+all]（做法和 cmp.js 一樣）
   把 SWING.traj 上的函式包一層計時（自己的時間＝包含的時間減掉裡面叫的），另外數 frameCands 處理了幾格、幾個像素。 */
const { load, readShot, runShot, sig } = require("../../scripts/traj/wasm/lib.js"), fs = require("fs");
const args = process.argv.slice(2), ji = args.indexOf("--json"), jf = ji >= 0 ? args.splice(ji, 2)[1] : null, vi = args.indexOf("--variant"), vr = vi >= 0 ? args.splice(vi, 2)[1].split("+") : null, TJ = vr ? require("../../scripts/traj/wasm/fc_wasm.js").use(vr[0], { patches: vr.slice(1).flatMap(k => k === "all" ? Object.keys(require("../../scripts/traj/wasm/patches.js")) : [k]) }) : load(), now = () => Number(process.hrtime.bigint()) / 1e6;
const self = {}, cnt = {}, stack = []; let px = 0, fr = 0;
for (const k of Object.keys(TJ)) { const f = TJ[k]; if (typeof f !== "function" || ["sim", "predict", "lstsq", "patch", "tee", "moving", "priorOf", "typYd", "trust", "shot1", "shot2", "run"].includes(k)) continue;
  TJ[k] = function () { const t0 = now(); stack.push(0); if (k === "frameCands") { fr++; px += arguments[4] * arguments[5]; } try { return f.apply(this, arguments); } finally { const dt = now() - t0, ch = stack.pop(); self[k] = (self[k] || 0) + dt - ch; cnt[k] = (cnt[k] || 0) + 1; if (stack.length) stack[stack.length - 1] += dt; } }; }
const rows = [];
for (const d of args) { for (const k in self) delete self[k]; for (const k in cnt) delete cnt[k]; px = 0; fr = 0; const s = readShot(d), t0 = now(), x = runShot(TJ, s), all = now() - t0; let sum = 0; for (const k in self) sum += self[k];
  const row = { name: s.m.name, W: s.m.W, H: s.m.H, frames: s.m.ts.length, all: Math.round(all), other: Math.round(all - sum), fcFrames: fr, fcMpx: +(px / 1e6).toFixed(1), self: Object.fromEntries(Object.entries(self).map(([k, v]) => [k, Math.round(v)])), cnt: Object.assign({}, cnt), sig: sig(x) }; rows.push(row);
  console.log(row.name.slice(-36).padEnd(36), "全部", String(row.all).padStart(5), "ms |", Object.entries(row.self).sort((a, b) => b[1] - a[1]).filter(e => e[1] >= 20).map(e => e[0] + " " + e[1]).join("  "), "| 其他", row.other, "| frameCands", fr, "格", row.fcMpx, "Mpx"); }
if (jf) fs.writeFileSync(jf, JSON.stringify(rows));
