/* 算快一點的兩個地方，結果要和原本的寫法一模一樣：node tests/traj_fast_node.js
   1. 近的球串線（traj_near.js 的 ransac）：上萬個候選點時只看每一格預測位置附近的點、配對只看上下對得上的那一段（swing_cfg.tjNearFast）
   2. 遠的小點（traj.js 的 frameCands）：候選點旁邊有沒有一大塊在動的東西，只看它周圍（swing_cfg.tjFastCand）
   合成的資料：一顆真的球（自由飛行）加上很多雜點；每一組開、關各跑一次，回傳的東西逐字比。點沒有一格一格排好時要自己退回原本的寫法 */
const fs = require("fs"), path = require("path"); global.SWING = {};
["traj.js", "traj_near.js"].forEach(f => eval(fs.readFileSync(path.join(process.env.TJ_SRC || path.join(__dirname, "../src/web/swing"), f), "utf8")));
const TJ = SWING.traj; let bad = 0; const say = (ok, s) => { console.log((ok ? "ok   " : "FAIL ") + s); if (!ok) bad++; };
const mk = seed => { let s = seed >>> 0; return () => { s = (s * 1664525 + 1013904223) >>> 0; return s / 4294967296; }; };
/* 近的球：B＝[格, t, U, Y, 面積, 長寬比, 峰值]，座標相對球座（往上是負的） */
const cloud = (seed, nNoise, frames, o) => { const R = mk(seed), fd = o.fd, e = o.e, B = [], p = [o.a, o.b, o.c]; for (let f = 0; f < frames; f++) { const t = f * fd, tt = t + 0.4 * fd, den = 1 + p[2] * tt, L = []; if (o.ball && f > 0) L.push([f, t, p[0] * tt / den + (R() - 0.5), (p[1] * tt + e * tt * tt) / den + (R() - 0.5), Math.PI * Math.pow(o.r / den, 2), 1.1, 60]);
    for (let i = 0; i < nNoise; i++) L.push([f, t, (R() - 0.5) * 900, -R() * 1300 + 60, 4 + R() * 120, 1 + R() * 1.6, 10 + R() * 90]); if (o.shuffle) L.sort(() => R() - 0.5); L.forEach(b => B.push(b)); } if (o.mix) B.sort(() => R() - 0.5); return B; };
const runR = (B, o, slow, late) => { TJ.nearSlow = slow; const t0 = Date.now(), q = TJ.nearRansac(B.map(b => b.slice()), o.e, o.fd, o.r, 700, mk(99), late); return [JSON.stringify(q && { p: q.p, dt: q.dt, sel: q.sel, w: q.w }), Date.now() - t0, q]; };
[["一顆球＋每格 40 個雜點（30 格／秒）", 1, 40, 22, { fd: 1 / 30, e: 900, a: 60, b: -1500, c: 1.2, r: 9, ball: 1 }, true],
 ["一顆球＋每格 400 個雜點（草地）", 2, 400, 22, { fd: 1 / 30, e: 900, a: -120, b: -1900, c: 2.5, r: 9, ball: 1 }, true],
 ["同一格裡的點沒有照順序", 3, 300, 22, { fd: 1 / 30, e: 900, a: 200, b: -1700, c: 0.8, r: 9, ball: 1, shuffle: 1 }, false],
 ["只有雜點", 4, 300, 13, { fd: 1 / 30, e: 900, a: 0, b: 0, c: 0, r: 9 }, true],
 ["每秒 60 格", 5, 150, 40, { fd: 1 / 60, e: 900, a: 40, b: -1200, c: 1.8, r: 9, ball: 1 }, false],
 ["點沒有一格一格排好（要退回原本的寫法）", 6, 60, 22, { fd: 1 / 30, e: 900, a: 60, b: -1500, c: 1.2, r: 9, ball: 1, mix: 1 }, true]].forEach(([name, seed, nN, fr, o, late]) => {
  const B = cloud(seed, nN, fr, o), a = runR(B, o, true, late), b = runR(B, o, false, late); say(a[0] === b[0], "近的球：" + name + "（" + B.length + " 點，" + (a[2] ? "串到 " + a[2].sel.length + " 格" : "沒有串到") + "；" + a[1] + " → " + b[1] + " 毫秒）"); if (o.ball && !o.mix && name.indexOf("60") < 0) say(!!a[2] && a[2].sel.length >= 8, "　　真的球有串到"); });
TJ.nearSlow = false;
/* 遠的小點：灰底＋雜訊，一大塊在動的東西（人）、幾個小亮點，有的貼著那一大塊 */
{ const W = 360, H = 480, y1 = 400, NF = 16, R = mk(11), G = []; for (let k = 0; k < NF; k++) { const g = new Uint8Array(W * H); for (let i = 0; i < W * H; i++) g[i] = 120 + ((R() * 5) | 0); const bx = 60 + 9 * k; for (let y = 150; y < 330; y++) for (let x = bx; x < bx + 50; x++) g[y * W + x] = 30 + ((x * 7 + y * 3) % 40); const put = (cx, cy, A) => { for (let y = cy - 2; y <= cy + 2; y++) for (let x = cx - 2; x <= cx + 2; x++) g[y * W + x] = Math.min(255, g[y * W + x] + A * Math.exp(-((x - cx) * (x - cx) + (y - cy) * (y - cy)) / 2)); }; put(300 - 4 * k, 80 + 6 * k, 90); put(bx + 58, 200 + k, 80); put(bx - 9, 250 - k, 80); put(200, 380 - 20 * k < 5 ? 5 : 380 - 20 * k, 70); G.push(g); }
  const ts = G.map((g, k) => (k - 4) / 30), pi = [0, 1, 2, 3], run = slow => { TJ.slowBig = slow; const bg = TJ.background(G, pi, W, y1), o = []; for (let i = 5; i < NF - 1; i++) o.push(TJ.frameCands(G, i, bg.pre, bg.N, W, y1, H, [180, 395], 150, 1)); return o; };
  const a = run(true), b = run(false), na = a.reduce((s, c) => s + c.length, 0); say(JSON.stringify(a) === JSON.stringify(b), "遠的小點：有一大塊在動時，候選點一樣（" + na + " 個）"); say(na > 5, "　　有找到候選點");
  TJ.slowBig = false; const c = run(false); say(JSON.stringify(c) === JSON.stringify(b), "　　連跑兩次一樣（記號有清乾淨）"); }
console.log(bad ? "有 " + bad + " 項不過" : "全部通過"); process.exit(bad ? 1 : 0);
