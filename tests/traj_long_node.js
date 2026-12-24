/* 打很遠的一號木（2026-12-25）：node tests/traj_long_node.js。純計算、合成資料，約 10 秒。
   初速 72–80 m/s：看得到 1 秒以上就要寫碼數（原本超過常態 1.35 倍一律不寫），和飛行模型差一成以內；只看到 0.3 秒的不能標「量到的」；一般球友的一號木照舊 */
const fs = require("fs"), path = require("path"); global.SWING = {};
["traj.js", "traj_phys.js", "traj_near.js", "traj_launch.js"].forEach(f => eval(fs.readFileSync(path.join(__dirname, "../src/web/swing", f), "utf8")));
const TJ = SWING.traj, W = 1080, H = 1920, D = Math.PI / 180; let bad = 0; const ck = (n, ok, x) => { console.log(ok ? "OK " : "XX ", n, x === undefined ? "" : JSON.stringify(x)); if (!ok) bad++; };
let seed = 11; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647, gs = () => (rnd() + rnd() + rnd() + rnd() - 2) * 1.7;
const r = { W, H, zoom: 0.7, g: { h: 750, pxm: 750 / 1.55 }, S: 1.5, tee: [650, 1450], sky: 1015 }, prior = { s: [55, 6], th: [13, 4.5], kind: "full" }, C = TJ.cam(r, 0, -0.17);
const shot = (s, th, T) => { const q = TJ.sim(s, th * D, -2 * D, 0.0045, T + 0.1, false, 0), P = []; for (let t = 0.1; t < T; t += 1 / 30) { const i = Math.round((t - 0.03) / 0.01), Z = C.Z0 + q.Z[i]; P.push([0.03 + i * 0.01, C.cx + C.f * (C.X0 + q.X[i]) / Z + 0.6 * gs(), C.yh - C.f * (q.Y[i] - C.camH) / Z + 0.6 * gs()]); } return P; };
const fit = (P, pr) => { const q = TJ.fitPhys(r, P, { t0: [0.03, 0.01], prior: pr || prior, ks: [-0.15, 0.05], kl: 0.0045, hz: 0.02, late: 0.035 }); q.method = "far"; return TJ.trust(q, pr || prior, 1.5); };
for (const [s, th] of [[55, 13], [72, 12], [77, 12], [80, 12]]) { const z = TJ.sim(s, th * D, 0, 0.0045, 12, true, 0), y0 = z.Z[z.n - 1] * 1.09361;
  for (const T of [1.0, 1.6, 2.4]) { const q = fit(shot(s, th, T)); ck("初速 " + s + "、看到 " + T + " 秒", q.trust === "meas" && Math.abs(q.carry_yd / y0 - 1) < 0.1, [q.trust, Math.round(q.carry_yd), "真的", Math.round(y0)]); }
  const q = fit(shot(s, th, 0.3)); ck("　只看到 0.3 秒：不能說是量到的", q.trust !== "meas", [q.trust, Math.round(q.carry_yd)]); }
{ const mk = (yd, t, o) => TJ.trust(Object.assign({ speed: 80, sdV: 2, tlast: t, elev: 12, azim: 0, carry_yd: yd, rms: 0.5, nin: 30, npts: 30, method: "far", pts: [[0, 0, 0], [1, 1, 1]], inl: [true, true] }, o), prior, 1.5).trust, ty = TJ.typYd(prior); ck("只看到 0.6 秒、超過 1.35 倍：照舊不寫", mk(1.5 * ty, 0.6) === "none"); ck("常態兩倍以上：怎樣都不寫", mk(2.1 * ty, 2) === "none"); ck("看得久的 1.6 倍：寫", mk(1.6 * ty, 1.5) === "meas"); }
console.log(bad ? "有問題 " + bad : "全部通過"); process.exit(bad ? 1 : 0);
