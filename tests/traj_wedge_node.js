/* 短切被當成鐵桿（2026-12-24，docs/2026-12/2026-12-24_短切被當成鐵桿.md）：node tests/traj_wedge_node.js。純計算、合成資料，約 3 秒：
   離球近的站姿、只看到 0.6 秒的慢球（24 m/s、38°，約 55 碼）不能停在鐵桿的常態（44 m/s、約 140 碼）；全揮的鐵桿照樣配得回來；
   鐵木桿、一號木的站姿不放寬；初速定不出來就不寫距離；球往旁邊飛出「球附近那一塊」時會加寬 */
const fs = require("fs"), path = require("path"); global.SWING = {};
["traj.js", "traj_phys.js", "traj_near.js", "traj_launch.js"].forEach(f => eval(fs.readFileSync(path.join(process.env.TJ_SRC || path.join(__dirname, "../src/web/swing"), f), "utf8")));
const TJ = SWING.traj, W = 1080, H = 1920, D = Math.PI / 180; let bad = 0; const ck = (n, ok, x) => { console.log(ok ? "OK " : "XX ", n, x === undefined ? "" : JSON.stringify(x)); if (!ok) bad++; };
let seed = 5; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647, gs = () => (rnd() + rnd() + rnd() + rnd() - 2) * 1.7;
const PRI = { rho: [0.37, 0.42, 0.49, 0.61, 0.70], v: [38, 44, 47, 55, 60], th: [26, 21, 17, 13, 12], sv: 6, sth: 4.5 };
const r = { W, H, zoom: 0.7, g: { h: 640, pxm: 640 / 1.55 }, S: 1.5, tee: [600, 1465], sky: 1138 }, C0 = TJ.cam(r, 0, 0), /* 相機的估計不會剛好：球大 7%、地平線低半格 */ C1 = TJ.cam(r, -0.005, 0.07);
const shot = (s, th, kl, t0, t1, noise, C) => { C = C || C0; const q = TJ.sim(s, th * D, -1 * D, kl, t1 + 0.1, false, 0), P = []; for (let t = t0; t < t1; t += 1 / 30) { const i = Math.round(t / 0.01), Z = C.Z0 + q.Z[i]; P.push([0.01 + i * 0.01, C.cx + C.f * (C.X0 + q.X[i]) / Z + noise * gs(), C.yh - C.f * (q.Y[i] - C.camH) / Z + noise * gs()]); } return P; };
const fit = (P, rho) => { const pr = TJ.priorOf(rho, PRI), q = TJ.fitPhys(r, P, { t0: [0.01, 0.02], prior: pr, ks: [0, 0.05], kl: pr.kl, hz: 0.02, late: 0.035, multi: 1 }); q.method = "far"; if (q.sdV > 0.1 * q.speed) q.vfix = pr.s[0]; TJ.trust(q, pr, 1.5); return q; }, S = q => ({ v: +q.speed.toFixed(1), th: +q.elev.toFixed(1), 碼: Math.round(q.carry_yd), rms: +q.rms.toFixed(1), trust: q.trust });
{ const L = []; for (let k = 0; k < 6; k++) L.push(fit(shot(24, 38, 0.0045, 0.25, 0.62, 0.5, C1), 0.48)); ck("50 碼的小揮、鐵桿的站姿、看到 0.65 秒：不寫一百多碼", L.every(q => q.trust === "none" || q.carry_yd < 85) && L.filter(q => q.carry_yd < 80).length >= 5, L.map(S)); }
{ const L = []; for (let k = 0; k < 6; k++) L.push(fit(shot(44, 21, 0.0048, 0.12, 0.8, 0.4), 0.44)); ck("全揮的鐵桿照樣配得回來", L.every(q => Math.abs(q.speed - 44) < 6 && q.trust !== "none"), L.map(S)); }
{ const q = fit(shot(24, 38, 0.0045, 0.25, 0.4, 1.2), 0.46); ck("只看到 0.15 秒：初速定不出來就不寫距離", q.trust === "none", S(q)); }
{ const a = TJ.priorOf(0.44, PRI), b = TJ.priorOf(0.58, PRI); ck("放寬只在離球近的站姿", a.lo > 12 && a.sl < 0 && b.lo === undefined && b.sl === undefined, [a.lo, b.lo]); }
{ const N = 30, ts = Array.from({ length: N }, (_, i) => (i - 12) / 30), G = ts.map(() => new Uint8Array(W * H).fill(90)), c = { x0: 200, y0: 100, w: 500, h: 1400 }, f = { S: 1.5, crop: c, y1: 1400, Gc: [], ptsC: [[0.1, 50, 60]], candC: [[0.1, 50, 60, 4]], ballc: [250, 1300] };
  const cv = (x1, n) => ({ t0: 0, curve: Array.from({ length: n }, (_, i) => [i * 0.01, 450 + (x1 - 450) * i / n, 1300 - 5 * i]) }), no = TJ.widen(f, G, ts, W, cv(600, 60)), yes = TJ.widen(f, G, ts, W, cv(900, 57)); ck("曲線在裡面就不動、往右出去就加寬", !no && yes && f.crop.x0 === 200 && f.crop.x0 + f.crop.w > 900 && f.Gc.length === N && f.Gc[0].length === f.crop.w * f.crop.h, f.crop);
  const l = TJ.widen(f, G, ts, W, cv(120, 57)); ck("往左出去：座標跟著改", l && f.crop.x0 < 120 && f.ptsC[0][1] === 50 + 200 - f.crop.x0 && f.ballc[0] === 450 - f.crop.x0 && f.ptsC[0][2] === 60, [f.crop.x0, f.ptsC[0][1]]); }
console.log(bad ? "有問題 " + bad : "全部通過"); process.exit(bad ? 1 : 0);
