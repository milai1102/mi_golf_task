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
/* 鏡頭在動（env.shk）：q.pts、曲線是扣掉晃動的座標，畫格裡的球跟著鏡頭偏了十幾個像素；TJ.stack 要照畫格上的位置找（2026-12-25：原本把兩種座標混在一起比，手拿著錄的整段找錯地方） */
{ eval(fs.readFileSync(path.join(process.env.TJ_SRC || path.join(__dirname, "../src/web/swing"), "traj_phys.js"), "utf8")); const sp = k => [160 + 0.4 * (k - 20), 250 - 2.2 * (k - 20)], cam = k => [-0.45 * k, 0.1 * k], ts = [], shk = new Map(); shk.c = [160, 160]; for (let k = 0; k < NF; k++) { ts.push(k / 30); shk.set(k, [cam(k)[0], cam(k)[1], 0]); }
  const G = make({ ball: 9, path: k => [sp(k)[0] + cam(k)[0], sp(k)[1] + cam(k)[1]] }), curve = []; for (let i = 0; i <= 200; i++) { const p = sp(i * 0.3); curve.push([i * 0.01, p[0], p[1]]); }
  const mk = P => ({ found: true, curve, t0: 0, pts: P, inl: P.map(() => 1), nin: P.length, npts: P.length, frac: 1, rms: 0.3, tlast: P[P.length - 1][0] }), P0 = []; for (let k = 8; k <= 22; k++) P0.push([ts[k], sp(k)[0], sp(k)[1], 9, 4]);
  const f = { Gc: G, S: 1.5, crop: { x0: 0, y0: 0, w: W, h: H }, pts: P0.map(p => { const k = Math.round(p[0] * 30); return [p[0], p[1] + cam(k)[0], p[2] + cam(k)[1], 9, 4]; }) }, env = { ts, shk }, phys = g => mk(g.pts.map(p => { const k = Math.round(p[0] * 30); return [p[0], p[1] - cam(k)[0], p[2] - cam(k)[1], p[3], p[4]]; }));
  const q = TJ.stack(f, mk(P0), env, phys), n = q.stack && q.stack.n || 0; let dev = 0; q.pts.forEach(p => { const k = Math.round(p[0] * 30), t = sp(k); dev = Math.max(dev, Math.hypot(p[1] - t[0], p[2] - t[1])); }); const pass = n >= 8 && dev < 2; if (!pass) bad++; console.log(pass ? "ok  " : "FAIL", "鏡頭在動（偏 10 像素以上）也找得到", JSON.stringify(q.stack), "dev " + dev.toFixed(2)); }
if (bad) { console.log(bad + " 項不過"); process.exit(1); } console.log("全部通過");
