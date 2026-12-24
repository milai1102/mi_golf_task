/* 沿線疊加（SWING.traj.stackWin）的合成測試：node tests/traj_stack_node.js
   畫面＝雜訊（標準差 2）；球＝一小團，每格走幾個像素，淡到一格一格找不到（約 2 倍雜訊）。
   要找到的：淡的球（亮、暗）、球旁邊 5 像素有一根慢慢移動的球桿。不能找到的：只有雜訊、只有球桿、一直都在的亮點、一大片變亮。 */
const fs = require("fs"), path = require("path"); global.SWING = {};
["traj.js"].forEach(f => eval(fs.readFileSync(path.join(process.env.TJ_SRC || path.join(__dirname, "../src/web/swing"), f), "utf8")));
const TJ = SWING.traj, W = 320, H = 320, NF = 60; let seed = 7; const rnd = () => { seed = (seed * 1664525 + 1013904223) >>> 0; return seed / 4294967296; }, gauss = () => { let u = 0; for (let i = 0; i < 6; i++) u += rnd(); return (u - 3) * 1.414; };
const make = o => { const G = []; for (let k = 0; k < NF; k++) { const g = new Uint8Array(W * H); for (let i = 0; i < W * H; i++) { let v = 150 + 2 * gauss(); g[i] = v < 0 ? 0 : v > 255 ? 255 : Math.round(v); }
    const put = (cx, cy, A, sg) => { for (let y = Math.floor(cy) - 4; y <= cy + 4; y++) for (let x = Math.floor(cx) - 4; x <= cx + 4; x++) { const v = g[y * W + x] + A * Math.exp(-((x - cx) * (x - cx) + (y - cy) * (y - cy)) / (2 * sg * sg)); g[y * W + x] = v < 0 ? 0 : v > 255 ? 255 : Math.round(v); } };
    if (o.ball) { const p = o.path(k); put(p[0], p[1], o.ball, 0.8); } if (o.still) put(160, 150, 30, 0.8);
    if (o.shaft) { const y0 = 170 + 0.15 * k; for (let x = 0; x < W; x++) { const yl = y0 + 0.1 * (x - 160); for (let y = Math.floor(yl) - 4; y <= yl + 4; y++) { const c = Math.max(0, Math.min(1, 2.5 - Math.abs(y - yl))); g[y * W + x] = Math.round(g[y * W + x] * (1 - c) + 60 * c); } } }
    if (o.flash && k > 28 && k < 34) for (let y = 120; y < 200; y++) for (let x = 120; x < 200; x++) g[y * W + x] = Math.min(255, g[y * W + x] + 12);
    G.push(g); } return G; };
const truePath = k => [160 + 0.4 * (k - 20), 190 - 2.2 * (k - 20) + 0.03 * (k - 20) * (k - 20)], /* 預測的路故意偏掉：終點差 5 像素 */ pred = k => { const p = truePath(k), u = (k - 20) / 14; return [p[0] - 4 * u, p[1] + 3 * u]; };
const frames = () => { const fr = []; for (let i = 1; i <= 14; i++) { const k = 20 + i, p = pred(k); fr.push({ k, x: p[0], y: p[1], u: i / 14, refs: [k - 5, k - 2, k + 2, k + 5], sh: [[0, 0], [0, 0], [0, 0], [0, 0]] }); } return fr; };
let bad = 0; const check = (name, o, want) => { const G = make(o), r = TJ.stackWin(G, W, H, frames(), 12, 1), ok = !!(r && r.ok); let dev = 0; if (ok) r.pts.forEach(p => { const t = truePath(20 + 1 + p[0]); dev = Math.max(dev, Math.hypot(p[1] - t[0], p[2] - t[1])); });
  const pass = ok === want && (!ok || (dev < 2 && r.pts.length >= 7)); if (!pass) bad++; console.log(pass ? "ok  " : "FAIL", name, r ? `g ${r.g} sc ${r.sc} dmax ${r.dmax} hit ${r.hit}/${r.n} pts ${r.pts.length} dev ${dev.toFixed(2)}` : "null"); };
check("淡的亮球（一格約 2.5 倍雜訊）", { ball: 9, path: truePath }, true);
check("淡的暗球", { ball: -9, path: truePath }, true);
check("球旁邊有慢慢移動的球桿", { ball: -14, path: truePath, shaft: 1 }, true);
check("只有雜訊", {}, false);
check("只有球桿", { shaft: 1 }, false);
check("一直都在的亮點", { still: 1 }, false);
check("一大片變亮", { flash: 1 }, false);
const t0 = Date.now(), G = make({ ball: 9, path: truePath }); for (let i = 0; i < 5; i++) { TJ.stackWin(G, W, H, frames(), 12, 1, 1); } const tq = (Date.now() - t0) / 5, t1 = Date.now(); for (let i = 0; i < 5; i++) TJ.stackWin(G, W, H, frames(), 12, 1); console.log("一段 14 格：先看 " + tq.toFixed(0) + " ms、完整 " + ((Date.now() - t1) / 5).toFixed(0) + " ms");
if (bad) { console.log(bad + " 項不過"); process.exit(1); } console.log("全部通過");
