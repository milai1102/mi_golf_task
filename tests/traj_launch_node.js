/* 軌跡「出手的那幾格」（src/web/swing/traj_launch.js）的合成測試：node tests/traj_launch_node.js
   草地雜訊＋淡淡的拖影（一格 20–70 像素、只露出 5 格就被頭擋住）要找得到、方向差 1° 以內；同樣的畫面沒有球、只有會動的條紋身體和球桿，不能找到東西。 */
const fs = require("fs"), path = require("path"); global.SWING = {};
["traj.js", "traj_phys.js", "traj_near.js", "traj_launch.js"].forEach(f => eval(fs.readFileSync(path.join(__dirname, "../src/web/swing", f), "utf8")));
const TJ = SWING.traj, W = 1080, H = 1920, h = 730, fd = 1 / 30, ball = [660, 1480], N = 40, i0 = 20; let bad = 0;
const rnd = (s => () => { s = (s * 1103515245 + 12345) & 0x7fffffff; return s / 0x7fffffff; })(7);
const make = o => { const G = [], ts = [], still = new Float32Array(W * H).map(() => 105 + 12 * rnd());
  for (let i = 0; i < N; i++) { const g = new Uint8Array(W * H), t = (i - i0) * fd; ts.push(t); for (let p = 0; p < g.length; p++) g[p] = still[p] + 5 * (rnd() - 0.5);
    /* 條紋的身體（左邊）往右轉、球桿掃上去 */ const bx = 200 + 6 * i; for (let y = 830; y < 1500; y++) for (let x = bx - 90; x < bx + 60; x++) g[y * W + x] = 40 + 60 * (((x + 2 * y + 9 * i) >> 4) & 1);
    for (let k = 0; k < 400; k++) { const a = -1.2 + 0.25 * (i - i0), x = Math.round(bx + 40 + k * Math.cos(a)), y = Math.round(1100 - k * Math.sin(a)); if (x > 3 && x < W - 3 && y > 0 && y < H) for (let d = -2; d <= 2; d++) g[y * W + x + d] = 190; }
    if (o.ball) { const ph = o.phi * Math.PI / 180, r = u => 0.95 * h * 20 * u / (1 + 20 * u), tb = t + 0.6 * fd, a = Math.max(0, tb - 0.25 * fd), b = tb + 0.25 * fd; if (tb > 0 && i < i0 + 5) { const L = r(b) - r(a); for (let u = r(a); u <= r(b); u += 0.5) for (let v = -1.5; v <= 1.5; v += 0.5) { const x = Math.round(ball[0] + Math.sin(ph) * u + Math.cos(ph) * v), y = Math.round(ball[1] - Math.cos(ph) * u + Math.sin(ph) * v); g[y * W + x] = Math.min(255, still[y * W + x] + Math.max(14, 700 / L)); } } }
    G.push(g); } return { G, ts }; };
const pose = [-0.3, 0.15, 0.4].map(t => { const lm = Array.from({ length: 33 }, () => [0, 0, 0]), bx = 200 + 6 * (i0 + t / fd); [[11, bx - 60, 860], [12, bx + 40, 870], [23, bx - 50, 1180], [24, bx + 30, 1190]].forEach(q => { lm[q[0]] = [q[1], q[2], 1]; }); return { t, lm }; });
const run = o => { const { G, ts } = make(o); return TJ.launch({ G, ts, W, H, ball, h, teeQ: { i0 }, pose }, { G, ts, W, H, zoom: 0.7, ball, sky: 1045, hzK: 0.02, prior: { kind: "full", s: [53, 9], th: [14, 5] }, pri: null }); };
const ck = (n, ok, x) => { console.log(ok ? "OK " : "XX ", n, x); if (!ok) bad++; };
for (const phi of [-25, -12, 6]) { const r = run({ ball: 1, phi }); ck("有球，方向 " + phi + "°", r.ok && r.phys && r.phys.found && Math.abs(r.phi - phi) <= 1 && r.phys.elev > 3 && r.phys.elev < 25, JSON.stringify({ s: r.s, n: r.n, phi: r.phi, why: r.why, th: r.phys && +r.phys.elev.toFixed(1), az: r.phys && +r.phys.azim.toFixed(1) })); }
const r0 = run({}); ck("沒有球", !r0.ok, JSON.stringify({ s: r0.s, n: r0.n, why: r0.why })); /* 一看就知道跟錯東西的線（TJ.oddLine，2026-12-22）：數字取自測試集 */
{ const pr = { kind: "full", s: [47, 6], th: [17, 4.5] }, q = o => Object.assign({ method: "far", vfix: 47, speed: 47, vfree: 45, elev: 17, azim: 0, tlast: 0.4 }, o), T = (n, x, w) => ck(n, (TJ.oddLine(x, pr) !== "") === w, TJ.oddLine(x, pr)); T("偏左 27°、起飛 37.5°、只追到 0.36 秒 → 不要", q({ elev: 37.5, azim: -26.9 }), true); T("自己配的初速不到常態一半 → 不要", q({ vfree: 13.8 }), true); T("偏右 22° 但起飛角正常 → 留著", q({ elev: 10.7, azim: 22.1, vfree: 38 }), false); T("追得很久的高球 → 留著", q({ elev: 29, azim: 16, tlast: 1.0 }), false); T("量得到初速的不管", q({ vfix: 0, elev: 40, azim: -26 }), false); }
console.log(bad ? "有問題 " + bad : "全部通過"); process.exit(bad ? 1 : 0);
