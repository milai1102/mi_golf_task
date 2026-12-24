/* 合成的球（知道答案）：用「照轉速」的飛行模型（對過公開的 TrackMan 平均）飛一顆球，照相機投影到畫面、加雜訊，只給前面看得到的那幾秒，
   再用程式的 fitPhys 配回來，看距離差多少、估的不確定準不準。真的影片沒有距離的答案，這是唯一知道「真的差多少」的地方。
   用法：node synth.js <真相用的程式資料夾（照轉速的）> <要測的程式資料夾> [每種幾顆=40] */
const fs = require("fs"), path = require("path"), load = d => { global.SWING = {}; ["traj.js", "traj_phys.js"].forEach(f => eval(fs.readFileSync(path.join(d, f), "utf8"))); return SWING.traj; };
const TT = load(process.argv[2]), TF = load(process.argv[3]), N = +(process.argv[4] || 40), rad = d => d * Math.PI / 180;
let seed = 12345; const rnd = () => { seed = (seed * 1664525 + 1013904223) >>> 0; return seed / 4294967296; }, gs = () => { let u = 0; for (let i = 0; i < 12; i++) u += rnd(); return u - 6; };
const PRI = (() => { const src = fs.readFileSync(path.join(process.argv[3], "core.js"), "utf8"), a = src.indexOf("const CFG = Object.assign({") + 26, b = src.indexOf("}, ((typeof REPORT", a); return eval("(" + src.slice(a, b + 1) + ")").tjPri; })();
/* 一般球友：球桿、rho（站姿）、初速 m/s、起飛角、轉速 rpm */ const CLUBS = [["一號木", 0.63, 58, 13, 3000], ["鐵木桿", 0.5, 50, 15, 4500], ["七號鐵", 0.43, 43, 19, 6200], ["P 桿", 0.41, 36, 25, 8000]];
const med = L => { const v = L.slice().sort((a, b) => a - b); return v[v.length >> 1]; }, q9 = L => { const v = L.slice().sort((a, b) => a - b); return v[Math.floor(0.9 * v.length)]; };
console.log("球桿｜看得到幾秒｜距離差 |配的÷真的−1| 中位／第 90 百分位｜偏｜估的標準差（中位）｜真的差在 1、2 個標準差內的比例");
for (const [nm, rho, v0, th0, rpm] of CLUBS) for (const seen of [0.4, 0.7, 1.0, 1.5]) {
  const E = [], Zs = [], SD = [];
  for (let k = 0; k < N; k++) {
    const v = v0 * (1 + 0.12 * gs()), th = rad(th0 + 4 * gs()), ph = rad(4 * gs()), w = rpm * 2 * Math.PI / 60 * Math.exp(0.25 * gs()), side = rad(15 * gs()), ksT = -0.15 + 0.05 * gs(), t0T = 0.03 + 0.008 * gs();
    const r = { W: 1080, H: 1920, zoom: 0.7, g: { h: 770, pxm: 770 / 1.55 }, S: 1.5, tee: [620 + 30 * gs(), 1445], sky: 1020 + 20 * gs(), hzK: 0.02 }, C = TT.cam(r, 0, ksT), T = TT.sim(v, th, ph, w / 1e5, 12, true, side), carry = Math.hypot(T.X[T.n - 1], T.Z[T.n - 1]);
    const pts = []; for (let t = 0.07 + 0.033 * rnd(); t <= seen; t += 1 / 30) { if (rnd() < 0.15) continue; const i = Math.min(T.n - 2, Math.floor(t / 0.01)), u = t / 0.01 - i, X = T.X[i] + (T.X[i + 1] - T.X[i]) * u, Y = T.Y[i] + (T.Y[i + 1] - T.Y[i]) * u, Z = C.Z0 + T.Z[i] + (T.Z[i + 1] - T.Z[i]) * u; pts.push([t + t0T, C.cx + C.f * (C.X0 + X) / Z + 0.7 * gs(), C.yh - C.f * (Y - C.camH) / Z + 0.7 * gs()]); }
    if (pts.length < 6) continue; const pr = TF.priorOf(rho, PRI), q = TF.fitPhys(r, pts, { t0: [t0T + 0.005 * gs(), 0.01], prior: pr, ks: [ksT + 0.05 * gs(), 0.05], kl: pr.kl, hz: 0.02, late: 0.035 });
    E.push(q.carry_m / carry - 1); if (q.sdC && q.sdC < 90) { Zs.push((q.carry_m - carry) / q.sdC); SD.push(q.sdC / q.carry_m); }
  }
  const pc = x => (100 * x).toFixed(1) + "%"; console.log(nm.padEnd(4), seen.toFixed(1), "｜", pc(med(E.map(Math.abs))), "/", pc(q9(E.map(Math.abs))), "｜", pc(med(E)), "｜", SD.length ? pc(med(SD)) : "-", "｜", Zs.length ? pc(Zs.filter(z => Math.abs(z) < 1).length / Zs.length) + " " + pc(Zs.filter(z => Math.abs(z) < 2).length / Zs.length) : "-");
}
