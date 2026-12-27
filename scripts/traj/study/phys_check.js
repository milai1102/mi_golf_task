/* 飛行模型對公開的 TrackMan 平均：2026-12-27 起網頁的模型（TJ.sim）就是「照轉速」的（Cd、Cl 是轉速比的函數，kl＝剛打出去的轉速比）；
   A＝轉速比用網頁的球桿常態、B＝照每一列的轉速。以前固定係數的模型差 5.0% 距離、16% 最高點、9.8° 落地角 */
const fs = require("fs"), path = require("path"); global.SWING = {};
["traj.js", "traj_phys.js"].forEach(f => eval(fs.readFileSync(path.join(process.env.TJ_SRC || path.join(__dirname, "../../../src/web/swing"), f), "utf8")));
const TJ = SWING.traj, T = require("./tm_table.js"), rad = d => d * Math.PI / 180, YD = 1.09361;
const stat = S => { let ap = 0, i = S.n - 1; for (let k = 0; k < S.n; k++) ap = Math.max(ap, S.Y[k]); const land = Math.atan2(-(S.Y[i] - S.Y[i - 1]), Math.hypot(S.Z[i] - S.Z[i - 1], S.X[i] - S.X[i - 1])) * 180 / Math.PI; return { carry: Math.hypot(S.X[i], S.Z[i]) * YD, apex: ap * YD, land, tof: S.T[i] }; };
/* 照轉速的模型：K=ρA/2m=0.0191；S=rω/v；Cd=cd0+cd1·S；Cl=cl1·S^p；轉速每秒掉 dec */
const simB = (v0, th, w0, P, tmax, ground) => { const K = 0.0191, r = 0.02135, dt = 0.005; let vy = v0 * Math.sin(th), vz = v0 * Math.cos(th), y = 0, z = 0, t = 0, w = w0; const o = { n: 0, T: [], X: [], Y: [], Z: [] }; const push = () => { o.T.push(t); o.X.push(0); o.Y.push(y); o.Z.push(z); o.n++; }; push();
  while (t < tmax) { for (let q = 0; q < 2; q++) { const h = dt / 2, v = Math.hypot(vy, vz), S = r * w / v, cd = P.cd0 + P.cd1 * S, cl = Math.min(P.clmax || 9, P.cl1 * Math.pow(S, P.p)), ay = -9.81 - K * cd * v * vy + K * cl * v * vz, az = -K * cd * v * vz - K * cl * v * vy; vy += ay * h; vz += az * h; y += vy * h; z += vz * h; w *= Math.exp(-P.dec * h); } t += dt; push(); if (ground && y < 0 && t > 0.05) break; } return o; };
module.exports = { simB, stat, T };
if (require.main === module) {
  let eA = [0, 0, 0], eA2 = [0, 0, 0], eB = [0, 0, 0];
  const PB = JSON.parse(process.env.PB || '{"cd0":0.229,"cd1":0.3117,"cl1":0.5056,"p":0.4097,"dec":0.0942}');
  console.log("球桿        答案 碼/高/落地角 | A（kl 固定常態）| A（kl 配到距離對）kl  高 落地角 | B（照轉速）");
  for (const [nm, mph, la, rpm, hy, ld, cy] of T) { const v = mph * 0.44704, th = rad(la), klp = v > 60 ? 0.12 : v < 50 ? 0.33 : 0.12 + (0.33 - 0.12) * (60 - v) / 10, a = stat(TJ.sim(v, th, 0, klp, 12, true, 0));
    let lo = 0.03, hi = 0.8; for (let i = 0; i < 40; i++) { const m = (lo + hi) / 2; if (stat(TJ.sim(v, th, 0, m, 14, true, 0)).carry < cy) lo = m; else hi = m; } const kl = (lo + hi) / 2, a2 = stat(TJ.sim(v, th, 0, kl, 14, true, 0)), b = stat(simB(v, th, rpm * 2 * Math.PI / 60, PB, 14, true));
    eA[0] += Math.abs(a.carry / cy - 1); eA[1] += Math.abs(a.apex / hy - 1); eA[2] += Math.abs(a.land - ld); eA2[1] += Math.abs(a2.apex / hy - 1); eA2[2] += Math.abs(a2.land - ld); eB[0] += Math.abs(b.carry / cy - 1); eB[1] += Math.abs(b.apex / hy - 1); eB[2] += Math.abs(b.land - ld);
    console.log(nm.padEnd(8), String(cy).padStart(4), hy, ld, "|", a.carry.toFixed(0).padStart(4), a.apex.toFixed(0), a.land.toFixed(0), "|", kl.toFixed(2), a2.apex.toFixed(0), a2.land.toFixed(0), "|", b.carry.toFixed(0).padStart(4), b.apex.toFixed(0), b.land.toFixed(0)); }
  const n = T.length, f = e => (100 * e[0] / n).toFixed(1) + "% 距離、" + (100 * e[1] / n).toFixed(1) + "% 最高點、" + (e[2] / n).toFixed(1) + "° 落地角";
  console.log("平均差　A 固定 kl：" + f(eA) + "　A 配距離：" + f(eA2) + "　B：" + f(eB));
}
