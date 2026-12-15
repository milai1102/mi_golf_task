/* 切球「近的大球」「遠的小點」兩條路都跑的那些桿：最後用了哪一條、另一條白跑了多久。node scripts/traj/speed/both_paths.js 資料夾…
   （只統計，不改做法：要不要「近的配得上就不跑遠的」是算法的決定，會改變少數桿的結果） */
const { readShot, runShot } = require("./lib.js"), TJ = require("./fc_wasm.js").use("simd", { patches: Object.keys(require("./patches.js")) }); let n = 0, both = 0, nearWin = 0, farMsWasted = 0, nearMsWasted = 0, tot = 0;
for (const d of process.argv.slice(2)) { const s = readShot(d), x = runShot(TJ, s); if (x.bad) continue; const r = x.r; n++; tot += r.ms.all || 0; if (r.near && r.far) { both++; const m = r.phys && r.phys.method; if (m === "near") { nearWin++; farMsWasted += r.ms.far || 0; } else nearMsWasted += r.ms.near || 0; console.log(s.m.name.slice(-34).padEnd(34), "用", m || "沒有線", "| near", r.near.found ? "有" : "無", r.ms.near, "ms | far", r.far.found ? "有 t1=" + (r.far.t1 || 0).toFixed(2) : "無", r.ms.far, "ms"); } }
console.log(JSON.stringify({ 桿: n, 兩條都跑: both, 最後用近的: nearWin, 那幾桿遠的白跑ms: farMsWasted, 其他桿近的白跑ms: nearMsWasted, 全部計算ms: tot }));
