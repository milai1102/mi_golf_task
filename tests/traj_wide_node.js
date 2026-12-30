/* 方向很偏的球（TJ.wide，src/web/swing/traj_wide.js）和太晚才看到的線（TJ.oddLine）的合成測試，不用影片、幾秒：node tests/traj_wide_node.js
   1. 往右 28 度、往左 22 度、往左 8 度但只看得到五格的球，旁邊同時有飛起來的球座和一堆雜點：找得到，線離球 6 像素以內
   2. 只有球座和雜點：找不到
   3. 同一條線，第一次看到的時間在擊球 1.7 秒後：整條不要；0.3 秒：照留 */
const fs = require("fs"), path = require("path"); global.SWING = {}; ["traj.js", "traj_phys.js", "traj_near.js", "traj_launch.js", "traj_seek.js", "traj_wide.js"].forEach(f => eval(fs.readFileSync(path.join(__dirname, "../src/web/swing", f), "utf8")));
const TJ = SWING.traj, W = 1080, H = 1920, h = 600, D = Math.PI / 180; let bad = 0, sd = 11; const rnd = () => { sd = (sd * 1103515245 + 12345) & 0x7fffffff; return sd / 0x7fffffff; }, ck = (n, c, x) => { console.log(c ? "OK " : "XX ", n, x == null ? "" : x); if (!c) bad++; };
const ball = [600, 1450], ks = -0.2, prior = { kind: "full", s: [53, 6], th: [14, 4.5], kl: 0.15 }, sky = 1080, ts = Array.from({ length: 64 }, (_, i) => -0.6 + i / 30), geo = { ks: [ks, 0.05], t0: [0.01, 0.01], late: 0.035, c: ball }, C = TJ.cam({ H, W, zoom: 0.7, sky, g: { h }, tee: ball }, 0, ks);
const still = () => { const m = new Map(ts.map((t, i) => [i, [0, 0, 0]])); m.c = [W / 2, H / 2]; return m; }, blank = ts.map(() => new Uint8Array(W * H).fill(90));
const flyOf = (az, th, v) => { const F = TJ.sim(v, th * D, az * D, 0.15, 2, false, 0); const pr = i => { const z = C.Z0 + F.Z[i]; return [C.cx + C.f * (C.X0 + F.X[i]) / z, C.yh - C.f * (F.Y[i] - C.camH) / z]; }; return t => { const u = Math.max(0, (t - 0.01) / 0.01), i = Math.floor(u), a = pr(i), b = pr(i + 1); return [a[0] + (b[0] - a[0]) * (u - i), a[1] + (b[1] - a[1]) * (u - i)]; }; };
const run = (at, t1) => { const cand = []; ts.forEach(t => { if (t < 0.03 || t > 0.9) return; for (let k = 0; k < 12; k++) cand.push([t, 40 + 1000 * rnd(), 300 + 1100 * rnd(), 8 + 40 * rnd(), 4 + 12 * rnd()]);
    /* 球座：慢慢往上飄，一直在翻、不會變小 */ cand.push([t, 612 + 25 * t, 1400 - 420 * t + 300 * t * t, 25 + 25 * rnd(), 8 + 10 * rnd()]);
    if (at && t < t1) { const p = at(t); if (p[0] > 0 && p[0] < W) cand.push([t, p[0] + rnd() - 0.5, p[1] + rnd() - 0.5, 12 + 6 / (t + 0.02), 14 + 8 * rnd()]); } });
  const env = { W, H, G: blank, ts, zoom: 0.7, ball, sky, hzK: 0.02, prior, geo, shk: still() }, f = { candC: cand, crop: { x0: 0, y0: 0, x1: W, y1: H }, g: { h, pxm: h / 1.55 }, S: 1.5 }, out = {}; return [TJ.wide({ W, H, h, zoom: 0.7, ball }, env, f, out), out.wd]; };
for (const [nm, az, th, v, t1] of [["往右 28 度", 28, 8, 48, 0.36], ["往左 22 度", -22, 10, 50, 0.36], ["往左 8 度、只有五格", -8, 12, 55, 0.2]]) { const at = flyOf(az, th, v), [q, w] = run(at, t1), e = []; if (q) for (let t = 0.07; t < t1 - 0.02; t += 0.03) { const m = q.curve[Math.max(0, Math.round((t - q.t0) / 0.01))], p = at(t); e.push(Math.hypot(m[1] - p[0], m[2] - p[1])); } ck(nm + "找得到", q && Math.max(...e) < 6, q ? "最多離 " + Math.max(...e).toFixed(1) + " 像素、" + q.nin + " 點、方向 " + q.azim.toFixed(0) : JSON.stringify(w)); }
{ let n = 0; for (let k = 0; k < 8; k++) if (run(null, 0)[0]) n++; ck("只有球座和雜點，找不到（八次）", !n, n); }
{ const L = t => ({ method: "far", pts: [[t, 1, 1], [t + 0.03, 2, 2]], inl: [false, true], t0: 0.01, speed: 50, elev: 14, azim: 0, trust: "meas", tlast: 2 }); ck("1.7 秒後才看到：不要", TJ.oddLine(L(1.7), prior) === "太晚才看到"); ck("0.3 秒看到：照留", TJ.oddLine(L(0.3), prior) !== "太晚才看到"); }
console.log(bad ? "有問題 " + bad : "全部通過"); process.exit(bad ? 1 : 0);
