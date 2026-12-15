/* 同一批倒出來的桿，用幾種做法各跑一次，比時間和結果（結果的指紋要逐字相同）：
   node scripts/traj/speed/cmp.js js,wasm,simd 資料夾…
   做法：js（正式的）、js2（整理過的 JS）、wasm（純量）、simd；後面可以加「+patch名」（patches.js），例如 js+nearmemo+tee、simd+all */
const { readShot, runShot, sig } = require("./lib.js"), { use } = require("./fc_wasm.js"), vs = process.argv[2].split(","), dirs = process.argv.slice(3), now = () => Number(process.hrtime.bigint()) / 1e6, tot = {}; let diff = 0;
for (const d of dirs) { const s = readShot(d), line = [s.m.name.slice(-30).padEnd(30)]; let ref = null;
  for (const v of vs) { const vp = v.split("+"), TJ = use(vp[0], { patches: vp.slice(1).flatMap(k => k === "all" ? Object.keys(require("./patches.js")) : [k]) }), fc = TJ.frameCands; let tfc = 0; TJ.frameCands = function () { const t = now(); try { return fc.apply(this, arguments); } finally { tfc += now() - t; } }; const t0 = now(), x = runShot(TJ, s), ms = now() - t0, g = sig(x); if (ref == null) ref = g; else if (g !== ref) { diff++; line.push("✗結果不同:" + g); } tot[v] = tot[v] || [0, 0]; tot[v][0] += ms; tot[v][1] += tfc;
    line.push(v + " " + Math.round(ms) + "(候選 " + Math.round(tfc) + (global.__fc ? "＝核心 " + Math.round(__fc.st.kernMs) + "＋抄 " + Math.round(__fc.st.copyMs) + "，退回 " + __fc.st.fallback : "") + ")"); }
  console.log(line.join("  ")); }
console.log("合計", Object.entries(tot).map(([k, v]) => k + " 全部 " + Math.round(v[0]) + " ms、找候選點 " + Math.round(v[1]) + " ms").join("；"), "｜結果不同", diff, "桿");
