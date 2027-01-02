/* 出手只看得到兩三格、就飛到自己身體後面的球（src/web/swing/traj_few.js）的合成測試，不用影片、十幾秒：node tests/traj_few_node.js
   1. 球哪一格離開球座（TJ.depart）：桿身前一格剛好從球前面掃過、球打走之後球座還留著，都要認得出是哪一格
   2. 球架在球座上（一號木、鐵桿都一樣），只露出三格就飛到身體後面：要有線、落在真的球上、畫到落地（guess）、不寫數字；hid＝1（人在球的左邊），左右相反的畫面 hid＝-1
   3. 隔壁的人打的球，一秒後從身體右邊飛出來、落地：不能接到它
   4. 沒有球（空揮）：不能有線，hid＝0
   5. 沒有人擋住、球一直看得到：hid＝0
   6. 推估的位置差很遠、那裡剛好有影子（擊球後移走）、鞋子是白的也會動：還是要找到球座上那顆白球（TJ.teeBall） */
const fs = require("fs"), path = require("path"); global.SWING = {}; ["traj.js", "traj_phys.js", "traj_near.js", "traj_launch.js", "traj_seek.js", "traj_wide.js", "traj_few.js"].forEach(f => eval(fs.readFileSync(path.join(__dirname, "../src/web/swing", f), "utf8")));
const TJ = SWING.traj, W = 1080, H = 1920, h = 720, fd = 1 / 30, F = TJ.FOC * 0.7 * H, D = Math.PI / 180, sky = 1100; let bad = 0; const ck = (n, ok, x) => { console.log(ok ? "OK " : "XX ", n, x == null ? "" : x); if (!ok) bad++; };
/* o：ball 有沒有球、az 方向（度）、th 起飛角、v 初速、body 身體右緣（離球座幾像素，球的左邊）、stub 球座留著、nb 隔壁的球、flip 左右相反 */
const make = o => {
  const rnd = (s => () => { s = (s * 1103515245 + 12345) & 0x7fffffff; return s / 0x7fffffff; })(11), ball = [640, 1450], Z0 = 2.35, d0 = 0.0427 * F / Z0, N = 75, dep = 0.02, still = new Float32Array(W * H), G = [], ts = [], tr = [];
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) still[y * W + x] = (y < sky ? 200 : y < 1300 ? 165 : 75) + (y > sky ? 8 : 2) * (rnd() - 0.5) * 2;
  const disc = (g, x, y, r, v) => { for (let yy = Math.floor(y - r - 1); yy <= y + r + 1; yy++) for (let xx = Math.floor(x - r - 1); xx <= x + r + 1; xx++) { if (xx < 0 || yy < 0 || xx >= W || yy >= H) continue; const a = Math.max(0, Math.min(1, r + 0.5 - Math.hypot(xx - x, yy - y))); if (a > 0) g[yy * W + xx] = g[yy * W + xx] * (1 - a) + v * a; } };
  const camH = (ball[1] - sky) * Z0 / F, X0 = (ball[0] - W / 2) * Z0 / F, S = TJ.sim(o.v || 50, (o.th || 15) * D, (o.az || 0) * D, 0.2, 3, false, 0), at = t => { const k = t / 0.01, i = Math.floor(k), u = k - i, q = a => a[i] + (a[i + 1] - a[i]) * u, z = Z0 + q(S.Z); return [W / 2 + F * (X0 + q(S.X)) / z, sky + F * (camH - q(S.Y)) / z, d0 * Z0 / z / 2]; };
  for (let i = 0; i < N; i++) { const t = (i - 18) * fd, g = new Uint8Array(W * H); ts.push(t); for (let p = 0; p < g.length; p++) g[p] = still[p] + 2.5 * (rnd() - 0.5);
    if (o.stub) for (let y = 0; y < 16; y++) for (let x = -3; x <= 3; x++) g[(ball[1] + 8 + y) * W + ball[0] + x] = 20;
    if (o.ball && t <= dep) disc(g, ball[0], ball[1], d0 / 2, 215); if (!o.ball && o.stay) disc(g, ball[0], ball[1], d0 / 2, 215);
    if (o.ball && t > dep) { /* 曝光六分之一格的拖影 */ for (let e = -0.08; e <= 0.081; e += 0.02) { const u = t - dep + e * fd; if (u > 0 && u < 2.9) { const q = at(u); disc(g, q[0], q[1], q[2], 235); } } const q = at(t - dep); tr.push([t, q[0], q[1]]); }
    /* 推估的位置有一塊影子，擊球後移走；腳邊一塊白鞋，擊球後抬起來 */ if (o.far) { const sx = ball[0] - 150 + (t > 0.05 ? 90 : 0), sy = ball[1] + 90; for (let y = -9; y <= 9; y++) for (let x = -40; x <= 40; x++) g[(sy + y) * W + sx + x] = 35; const k = t > 0.04 ? 60 : 0; for (let y = -12; y <= 12; y++) for (let x = -30; x <= 30; x++) g[(1490 - k + y) * W + ball[0] - (o.body || 200) - 20 + x] = 225; }
    /* 隔壁的球：0.2 秒從左邊飛進來、0.85 秒從身體右邊出來、1.35 秒落地再彈 */ if (o.nb && t > 0.15) { const u = t - 0.15, x = 10 + 400 * u, y = u < 1.2 ? 1000 - 40 * u + 190 * u * u : 1225 - 90 * Math.abs(Math.sin((u - 1.2) * 4)); disc(g, x, y, 2.2, 250); }
    /* 身體（從球座左邊到 body）：打之前就在，擊球後往右轉一點點；桿身前一格從球前面掃過去 */ const bx = ball[0] - (o.body || 200) + 25 * Math.max(0, Math.min(1, t / 0.15)); for (let y = 820; y < 1500; y++) for (let x = Math.max(0, Math.floor(bx - 190)); x < bx; x++) g[y * W + x] = 28 + 5 * (((x + y) >> 5) & 1);
    if (Math.abs(t - 0) < 0.01) for (let k = 0; k < 420; k++) { const x = Math.round(ball[0] - 160 + k * 0.55), y = Math.round(ball[1] - 250 + k * 0.86); for (let q = -3; q <= 3; q++) if (y < H) g[y * W + x + q] = 200; }
    G.push(g); }
  const bx = ball[0] - (o.body || 200), lm = Array.from({ length: 33 }, () => [0, 0, 0]); [[0, bx - 60, 800], [7, bx - 75, 800], [8, bx - 45, 800], [11, bx - 150, 870], [12, bx - 30, 870], [23, bx - 140, 1180], [24, bx - 40, 1180], [25, bx - 140, 1340], [26, bx - 40, 1340], [27, bx - 140, 1490], [28, bx - 40, 1490]].forEach(q => { lm[q[0]] = [q[1], q[2], 1]; }); let feet = [bx - 90, 1490], b = ball.slice(), pose = [-0.3, 0.12, 0.4, 0.8].map(t => ({ t, lm }));
  if (o.flip) { G.forEach(g => { for (let y = 0; y < H; y++) g.subarray(y * W, y * W + W).reverse(); }); const m = x => W - 1 - x; feet[0] = m(feet[0]); b[0] = m(b[0]); tr.forEach(p => { p[1] = m(p[1]); }); pose.forEach((q, i) => { if (i === 0) q.lm.forEach(p => { if (p[2]) p[0] = m(p[0]); }); }); }
  return { a: { G, ts, W, H, guess: o.far ? [b[0] - 150, b[1] + 85] : [b[0] + 8, b[1] - 6], h, feet: [feet[0] - 50, feet[0] + 50].map(x => [x, feet[1]]), pose, zoom: 0.7, chip: false, aR: -1, tilt: [Math.atan((sky - H / 2) / F) / D, 0, 0.5] }, tr, dep, b }; };
const run = o => { const m = make(o); m.a.feet = [m.a.feet.reduce((s, v) => s + v[0], 0) / 2, m.a.feet[0][1]]; const z = TJ.shot1(m.a); return Object.assign(m, { z, q: z.r && z.r.phys, r: z.r }); };
const say = m => JSON.stringify({ why: m.r && m.r.few && m.r.few.why, dep: m.r && m.r.few && m.r.few.dep, n: m.q && m.q.nin, v: m.q && Math.round(m.q.speed), trust: m.q && m.q.trust, hid: m.r && m.r.hid }), off = m => { const P = m.q.pts.filter((p, i) => m.q.inl[i]); return Math.max(...P.map(p => { const t = m.tr.reduce((s, x) => (Math.abs(x[0] - p[0]) < Math.abs(s[0] - p[0]) ? x : s)); return Math.hypot(t[1] - p[1], t[2] - p[2]); })); };
const few = { ball: 1, stub: 1, az: -10, th: 15, v: 50, body: 220 };
{ const m = make(Object.assign({}, few)), D2 = TJ.depart(m.a.G, m.a.ts, W, H, m.b, h); ck("桿身掃過、球座留著：離開的那一格", D2 && Math.abs(D2.t[0]) < 0.01 && Math.abs(D2.t[1] - fd) < 0.01, D2 && D2.t.map(v => +v.toFixed(3)).join()); }
{ const m = run(few); ck("只露出兩三格：有線、不寫數字", m.q && m.q.trust === "none", say(m)); ck("線在球上（差 5 像素以內）", m.q && off(m) < 5, m.q && off(m).toFixed(1)); ck("人在球的左邊 → hid 1", m.r.hid === 1, m.r.hid);
  /* 接到落地（q.guess）：後面看不到的照飛行模型畫完，1 秒後離真的位置不能差太多 */ ck("接到落地、還是不寫數字", m.q && m.q.guess === 1 && m.q.trust === "none", say(m)); { const C = m.q && m.q.curve, w = m.tr.reduce((s, x) => (Math.abs(x[0] - 1) < Math.abs(s[0] - 1) ? x : s)), p = C && C[Math.min(C.length - 1, Math.round((w[0] - m.q.t0) / 0.01))], d = p && Math.hypot(p[1] - w[1], p[2] - w[2]); ck("1 秒後離真的球不到 70 像素（時間 " + w[0].toFixed(2) + "）", d < 70, d); ck("一路畫到落地（2 秒以上）", C && C[C.length - 1][0] > 2, C && C[C.length - 1][0]); } }
{ const m = run(Object.assign({ flip: 1 }, few)); ck("左右相反：有線、hid -1", m.q && m.q.trust === "none" && off(m) < 5 && m.r.hid === -1, say(m)); }
{ const m = run(Object.assign({ nb: 1 }, few)), P = m.q ? m.q.pts.filter((p, i) => m.q.inl[i]) : []; ck("隔壁的球不接", m.q && P.every(p => p[0] < 0.35) && off(m) < 5, say(m) + " 最後 " + (P.length ? P[P.length - 1][0].toFixed(2) : "-")); }
{ const m = run({ stub: 1, body: 190, nb: 1, stay: 1 }); ck("空揮：沒有線、hid 0", !m.q && !m.r.hid, say(m)); }
{ const m = run({ ball: 1, stub: 1, az: 4, th: 16, v: 50, body: 190 }); ck("沒有人擋住：看得久、hid 0", m.q && m.q.nin >= 7 && !m.r.hid, say(m)); ck("沒有人擋住：不用猜（guess 沒有）", m.q && !m.q.guess, say(m)); }
{ const m = run({ ball: 1, stub: 1, az: 3, th: 16, v: 50, body: 260, far: 1 }); ck("推估差很遠、有影子和白鞋：找到真的球", m.r && Math.hypot(m.r.ball[0] - m.b[0], m.r.ball[1] - m.b[1]) < 4 && m.q && m.q.trust === "meas", m.r && m.r.ball.map(Math.round).join() + " 球在 " + m.b.join() + " " + say(m)); }
console.log(bad ? "有問題 " + bad : "全部通過"); process.exit(bad ? 1 : 0);
