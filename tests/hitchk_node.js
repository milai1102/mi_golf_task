/* 切球「有沒有打到球」的純計算（src/web/swing/hitchk.js 的 SWING.hitJudge、SWING.tjOdd）用合成畫格測：
   打走（球在站姿時在、擊球後不見）→ 算；一直在（晃桿、擦臉）→ 不算；撥到旁邊（球移了幾十公分還在）→ 不算；被桿頭擋一下又出現 → 不算；
   切球的軌跡球速、距離超出範圍→ 不給答案。
   用法（repo 根目錄）：node tests/hitchk_node.js */
const fs = require("fs"), path = require("path");
const SWING = { CFG: {} };
eval(fs.readFileSync(path.join(__dirname, "../src/web/swing/hitchk.js"), "utf8"));
const W = 200, H = 200, hb = 500, gx = 100, gy = 110;
const frame = balls => { const g = new Uint8Array(W * H); for (let i = 0; i < g.length; i++) g[i] = 90 + ((i * 7919) % 11); for (const [bx, by] of balls) for (let y = by - 6; y <= by + 6; y++) for (let x = bx - 6; x <= bx + 6; x++) if (Math.hypot(x - bx, y - by) <= 5.5) g[y * W + x] = 230; return g; };
const run = fn => { const F = [], ts = []; for (let t = 9.9; t <= 11.9; t += 1 / 15) { F.push(frame(fn(t))); ts.push(t); } return SWING.hitJudge(F, ts, W, H, gx, gy, hb, { addr: 10, feet: [30, 170], last: true }); };
let bad = 0; const ok = (name, got, want) => { const pass = got === want; if (!pass) bad++; console.log((pass ? "OK  " : "NG  ") + name + "：" + got); };
ok("打走", run(t => (t < 10.6 ? [[105, 112]] : [])).ok, true);
ok("一直在（晃桿）", run(() => [[105, 112]]).ok, false);
ok("撥到旁邊", run(t => (t < 10.6 ? [[105, 112]] : [[135, 112]])).ok, false);
ok("被擋一下又出現", run(t => (t > 10.6 && t < 10.9 ? [] : [[105, 112]])).ok, false);
ok("沒有球", run(() => []).ok, false);
ok("站姿一開始就不見（站姿 0.03 秒）", run(t => (t < 10.03 ? [[105, 112]] : [])).ok, false);
const q = (v, yd, d) => ({ speed: v, carry_yd: yd, pts: [[0.05, 100 + d * 500, 100]], inl: [1] });
ok("軌跡：正常的切球", SWING.tjOdd(q(15, 25, 0.1), [100, 100], 500), null);
ok("軌跡：球速 68 m/s", !!SWING.tjOdd(q(68, 239, 0.1), [100, 100], 500), true);
ok("軌跡：90 碼", !!SWING.tjOdd(q(28, 90, 0.1), [100, 100], 500), true);
ok("軌跡：第一個點離球 0.8 個站姿高度（預設不用）", SWING.tjOdd(q(15, 25, 0.8), [100, 100], 500), null);
SWING.CFG.hitCfg = { chipD: 0.6 }; ok("軌跡：chipD 0.6 時第一個點離球 0.8", !!SWING.tjOdd(q(15, 25, 0.8), [100, 100], 500), true); SWING.CFG.hitCfg = null;
console.log(bad ? `${bad} 項不對` : "全部對");
process.exit(bad ? 1 : 0);
