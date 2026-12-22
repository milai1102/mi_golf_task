/* frameCands 裡面每一段各花多久：把正式的原始碼在幾個註解的位置插入計時（只在記憶體裡改，不動檔案）。
   node archive/traj_speed/fc_phases.js 資料夾… */
const fs = require("fs"), path = require("path"), { readShot, runShot } = require("../../scripts/traj/wasm/lib.js");
global.SWING = {}; global.__ph = {}; global.__last = 0; global.__mark = k => { const t = Number(process.hrtime.bigint()) / 1e6; if (k) __ph[k] = (__ph[k] || 0) + t - __last; __last = t; };
let src = fs.readFileSync(path.join(__dirname, "../../src/web/swing/traj.js"), "utf8"); const ins = (mk, code) => { if (src.split(mk).length !== 2) throw new Error("標記不是唯一：" + mk); src = src.replace(mk, code + mk); };
ins("const n = W * y1; if (WS.n !== n)", "__mark(0); "); ins("let nMv = 0, nCh = 0, nZ = 0;", "__mark('準備'); "); ins("/* 模糊（σ 0.8", "__mark('差分'); "); ins("/* 連在一起的一團（8 方向） */", "__mark('模糊＋門檻'); "); ins("const zc = comps(zm, zl, nZ, 2);", "__mark(0); ");
ins("/* 動了一大塊的地方", "__mark('候選的連通'); "); ins("/* 和擊球前比變了一大塊的地方", "__mark('動的大塊'); "); ins("const k1 = Math.floor(41 * S) | 1, k2", "__mark('變的大塊'); "); ins("out.sort((p, q) => q[3] - p[3]); return out.slice(0, K || 150);", "__mark('量每個候選'); ");
eval(src); ["traj_phys.js", "traj_near.js"].forEach(f => eval(fs.readFileSync(path.join(__dirname, "../../src/web/swing", f), "utf8")));
const tot = {}; let n = 0;
for (const d of process.argv.slice(2)) { for (const k in __ph) delete __ph[k]; const s = readShot(d); runShot(SWING.traj, s); const sum = Object.values(__ph).reduce((a, b) => a + b, 0); if (!sum) continue; n++; console.log(s.m.name.slice(-34).padEnd(34), Object.entries(__ph).map(([k, v]) => k + " " + Math.round(v) + "(" + Math.round(100 * v / sum) + "%)").join("  ")); for (const k in __ph) tot[k] = (tot[k] || 0) + __ph[k]; }
const sum = Object.values(tot).reduce((a, b) => a + b, 0); console.log("合計", n, "桿：", Object.entries(tot).map(([k, v]) => k + " " + Math.round(100 * v / sum) + "%").join("  "));
