/* 姿勢（src/web/swing/pose.js）純計算的部分用合成資料測：
   POSE.edge：人形遮罩 → 臀部最後面的點、頭頂；POSE.shift：鏡頭動了多少（背景平移、背景沒紋路、背景亂動）；
   POSE.path：雙手的路徑下桿比上桿靠外多少；POSE.pick／words：一桿只講最該看的一件事、沒有就說沒有、上一桿的數字並排。
   用法（repo 根目錄）：node tests/pose_node.js */
const fs = require("fs"), path = require("path");
const SWING = { CFG: {} }, ST = { items: [] }, dlog = () => {}, HUSH = { job: () => {} }, make = () => Promise.reject(new Error("no")), decodeEach = async () => false;
const document = { createElement: () => ({ getContext: () => ({}) }) };
eval(fs.readFileSync(path.join(__dirname, "../src/web/swing/pose.js"), "utf8").replace("const POSE =", "var POSE ="));
let bad = 0; const ok = (name, pass, got) => { if (!pass) bad++; console.log((pass ? "OK  " : "NG  ") + name + (got !== undefined ? "：" + (typeof got === "object" ? JSON.stringify(got) : got) : "")); };
/* edge：一個往右邊（球那邊）彎腰的人，臀部在左邊 */
{ const mw = 200, mh = 300, m = new Float32Array(mw * mh), box = (x0, x1, y0, y1) => { for (let y = y0; y < y1; y++) for (let x = x0; x < x1; x++) m[y * mw + x] = 1; };
  box(100, 130, 40, 70); box(80, 125, 70, 150); box(62, 110, 150, 190); box(80, 105, 190, 290); box(150, 160, 120, 135);
  const lm = []; for (let i = 0; i < 33; i++) lm.push({ x: 0.5, y: 0.5, visibility: 1 }); const set = (i, x, y) => { lm[i] = { x: x / mw, y: y / mh, visibility: 1 }; };
  set(0, 120, 55); set(7, 110, 55); set(8, 110, 55); set(11, 105, 80); set(12, 105, 80); set(23, 90, 165); set(24, 90, 165); set(15, 140, 170); set(16, 140, 170); set(27, 92, 285); set(28, 92, 285);
  const e = POSE.edge(lm, m, mw, mh, 0); ok("edge：球在右邊、臀部最後面＝62、頭頂＝40", e && e.sg === 1 && Math.abs(e.ext * mw - 62) <= 1 && Math.abs(e.top * mh - 40) <= 1, e);
  set(15, 40, 170); set(16, 40, 170); const m2 = new Float32Array(mw * mh); for (let y = 0; y < mh; y++) for (let x = 0; x < mw; x++) m2[y * mw + (mw - 1 - x)] = m[y * mw + x]; const lm2 = lm.map(p => ({ x: 1 - p.x, y: p.y, visibility: 1 })); lm2[15] = lm2[16] = { x: 1 - 140 / mw, y: 170 / mh, visibility: 1 };
  const e2 = POSE.edge(lm2, m2, mw, mh, 0); ok("edge：左右翻過來", e2 && e2.sg === -1 && Math.abs(e2.ext * mw - (mw - 62)) <= 1, e2);
  ok("edge：遮罩是空的 → 沒有", POSE.edge(lm, new Float32Array(mw * mh), mw, mh, 0) === null); }
/* shift */
{ const W = 135, H = 240, rnd = (() => { let s = 7; return () => (s = (s * 1103515245 + 12345) & 0x7fffffff) / 0x7fffffff; })(), big = new Uint8Array((W + 40) * (H + 40)); for (let y = 0; y < H + 40; y += 4) for (let x = 0; x < W + 40; x += 4) { const v = 40 + Math.floor(rnd() * 180); for (let a = 0; a < 4; a++) for (let b = 0; b < 4; b++) big[(y + a) * (W + 40) + x + b] = v; }
  const cut = (ox, oy) => { const g = new Uint8Array(W * H); for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) g[y * W + x] = big[(y + 20 - oy) * (W + 40) + x + 20 - ox]; return g; }, box = [0.35, 0.65, 0.3, 0.9];
  const s0 = POSE.shift(cut(0, 0), cut(0, 0), W, H, box); ok("shift：沒動 → 0", s0.ok && Math.abs(s0.dx) < 1e-3 && Math.abs(s0.dy) < 1e-3, s0);
  const s1 = POSE.shift(cut(0, 0), cut(5, -3), W, H, box); ok("shift：背景往右 5、往上 3 格", s1.ok && Math.abs(s1.dx * W - 5) < 0.6 && Math.abs(s1.dy * H + 3) < 0.6, s1);
  const flat = new Uint8Array(W * H).fill(120), s2 = POSE.shift(flat, flat, W, H, box); ok("shift：背景沒有紋路 → 當成沒動", s2.ok && s2.dx === 0 && s2.n === 0, s2);
  const b3 = cut(0, 0); for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) { const q = Math.floor(y / 30) % 4; b3[y * W + x] = big[(y + 20 - (q - 1) * 3) * (W + 40) + x + 20 - (q - 2) * 4]; } const s3 = POSE.shift(cut(0, 0), b3, W, H, box); ok("shift：每一塊動的方向都不一樣 → 不能用", !s3.ok, s3); }
/* path：上桿沿一條線上去，下桿往球那邊偏 0.1 個站姿高度 */
{ const K = { take: 1, top: 2, hit: 2.3 }, hip = [0.5, 0.6], SH = 0.5, asp = 0.5625, mk = (t, x, y) => ({ t, j: { lw: [x, y, 1], rw: [x, y, 1] } }), trk = [];
  for (let i = 0; i <= 15; i++) { const u = i / 15; trk.push(mk(1 + u, 0.56 - 0.1 * u, 0.62 - 0.3 * u)); } for (let i = 1; i <= 9; i++) { const u = i / 9, off = 0.1 * SH / asp * Math.sin(Math.PI * u); trk.push(mk(2 + 0.3 * u, 0.46 + 0.1 * u + off, 0.32 + 0.3 * u)); }
  const p = POSE.path(trk, K, hip, 1, SH, asp); ok("path：下桿靠外，數字是正的", p && p.ott > 0.05 && p.ott < 0.11, p && +p.ott.toFixed(3));
  const p2 = POSE.path(trk, K, hip, -1, SH, asp); ok("path：球在另一邊，同一條路徑變成靠內", p2 && p2.ott < -0.05, p2 && +p2.ott.toFixed(3));
  ok("path：上桿太短（切球）→ 不算", POSE.path(trk.map(q => mk(q.t, q.j.lw[0], 0.6 + (q.j.lw[1] - 0.6) * 0.1)), K, hip, 1, SH, asp) === null); }
/* pick、words */
{ const c = POSE.C(); ok("pick：都沒超過 → 沒有", POSE.pick({ ee: 0.03, up: 0.01, ott: 0.05 }, c) === null);
  const f = POSE.pick({ ee: 0.06, up: 0.02, ott: 0.2 }, Object.assign({}, c, { ott: 0.09 })); ok("pick：雙手那一項打開時，只講超過最多的一項", f && f.k === "ott" && f.cm === 26, f); const f0 = POSE.pick({ ee: 0.06, up: 0.02, ott: 0.2 }, c); ok("pick：雙手那一項預設關著", f0 && f0.k === "ee", f0);
  const f2 = POSE.pick({ ee: 0.08, up: 0.02, ott: null }, c); ok("pick：起身 0.08 → 10 公分", f2 && f2.k === "ee" && f2.cm === 10, f2);
  ok("words：還沒算", POSE.words({})[0] === POSE.TXT.busy[0]); ok("words：鏡頭在動", POSE.words({ po: { ok: false, why: "cam" } })[0] === POSE.TXT.cam[0]);
  const w = POSE.words({ po: { ok: true, ee: 0.08, find: f2 } }, { po: { ok: true, ee: 0.1 } }); ok("words：上一桿的數字並排", /^臀部往前 10 公分，上一桿 13$/.test(w[0]) && w[1].indexOf("練習") === 0, w);
  ok("words：切球只畫線", POSE.words({ po: { ok: true, chip: 1, ee: 0.09, find: null } })[0] === POSE.TXT.chip[0]); ok("words：沒有問題", POSE.words({ po: { ok: true, ee: 0.01, find: null } })[0] === POSE.TXT.ok[0]); }
console.log(bad ? bad + " 項沒過" : "全部通過"); process.exit(bad ? 1 : 0);
