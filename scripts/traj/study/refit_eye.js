/* 把離線另外找到的球（eyeball.py，程式沒追到的後段）加進去重配：距離會差多少？＝「追久一點」值多少（2026-12-24 軌跡再研究）
   用法：TJ_SRC=程式的資料夾 node refit_eye.js all.json eye.json [--json 輸出] */
const fs = require("fs"), path = require("path"); global.SWING = {};
const SRC = process.env.TJ_SRC || path.join(__dirname, "../../../src/web/swing"); ["traj.js", "traj_phys.js", "traj_near.js", "traj_launch.js"].forEach(f => { const p = path.join(SRC, f); if (fs.existsSync(p)) eval(fs.readFileSync(p, "utf8")); });
const TJ = SWING.traj, args = process.argv.slice(2), ji = args.indexOf("--json"), jf = ji >= 0 ? args.splice(ji, 2)[1] : null, A = JSON.parse(fs.readFileSync(args[0], "utf8")), E = JSON.parse(fs.readFileSync(args[1], "utf8")), out = [];
const at = (q, t) => { const C = q.curve, u = (t - q.t0) / 0.01, i = Math.floor(u); if (i < 0 || i >= C.length - 1) return null; const w = u - i; return [C[i][1] + (C[i + 1][1] - C[i][1]) * w, C[i][2] + (C[i + 1][2] - C[i][2]) * w]; };
for (const r of A) {
  const q = r.phys, e = E[r.name]; if (!q || q.method !== "far" || !r.pts || !r.geo || !e || !e.pts) continue; const pr = r.prior, S = Math.max(r.H, r.W) / 1280, hzK = r.hz ? (r.hz.how === "grass" ? 0.03 : 0.02) : null;
  const R = { W: r.W, H: r.H, zoom: r.zoom, g: { h: r.h, pxm: r.h / 1.55 }, S, tee: r.geo.c || r.ball, sky: r.sky, hzK }, o = { t0: r.geo.t0, prior: pr, ks: r.geo.ks, kl: pr && pr.kl, hz: hzK || (r.sky ? 0.02 : 0.05), late: r.geo.late };
  const P = r.pts.filter((p, i) => q.inl[i]), tl = P[P.length - 1][0], X = e.pts.filter(p => p[0] + e.t0abs > tl + 0.05).map(p => [p[0] + e.t0abs, p[1], p[2], p[3], 4]); if (X.length < 4) continue;
  let f0 = null, f1 = null; try { f0 = TJ.fitPhys(R, P, o); f1 = TJ.fitPhys(R, P.concat(X), o); } catch (x) {} if (!f0 || !f1) continue;
  const d = X.map(p => { const m = at(f1, p[0]); return m ? Math.hypot(p[1] - m[0], p[2] - m[1]) : NaN; }).filter(isFinite).sort((a, b) => a - b), d0 = X.map(p => { const m = at(f0, p[0]); return m ? Math.hypot(p[1] - m[0], p[2] - m[1]) : NaN; }).filter(isFinite).sort((a, b) => a - b);
  out.push({ name: r.name, club: r.club, kind: pr && pr.kind, n: P.length, nx: X.length, tl: tl - q.t0, te: X[X.length - 1][0] - q.t0, gap: X[0][0] - tl, yd0: f0.carry_yd, yd1: f1.carry_yd, v0: f0.speed, v1: f1.speed, side0: f0.side, side1: f1.side, sdV0: f0.sdV / f0.speed, sdV1: f1.sdV / f1.speed, rms1: f1.rms, dmed0: d0[d0.length >> 1], dmed1: d[d.length >> 1], dmax1: d[d.length - 1] });
}
out.sort((a, b) => Math.abs(Math.log(b.yd1 / b.yd0)) - Math.abs(Math.log(a.yd1 / a.yd0)));
for (const o of out) console.log((o.club + "/" + o.kind).padEnd(12), o.name.slice(-26), "追到", o.tl.toFixed(2), "→", o.te.toFixed(2), "秒（空 " + o.gap.toFixed(2) + "）＋" + o.nx + " 點｜", o.yd0.toFixed(0), "→", o.yd1.toFixed(0), "碼", ((o.yd1 / o.yd0 - 1) * 100).toFixed(0) + "%｜側旋", (o.side0 * 57.3).toFixed(0), "→", (o.side1 * 57.3).toFixed(0), "｜初速不確定", (100 * o.sdV0).toFixed(0) + "% →", (100 * o.sdV1).toFixed(0) + "%｜加的點離新線 中位", o.dmed1.toFixed(1), "最遠", o.dmax1.toFixed(1), "（離舊線", o.dmed0.toFixed(1) + "）");
const ch = out.map(o => Math.abs(o.yd1 / o.yd0 - 1)).sort((a, b) => a - b); console.log(out.length + " 桿可以多追：距離改變 中位 " + (100 * ch[ch.length >> 1]).toFixed(1) + "%、超過 10% 的 " + ch.filter(v => v > 0.1).length + " 桿、超過 20% 的 " + ch.filter(v => v > 0.2).length + " 桿");
if (jf) fs.writeFileSync(jf, JSON.stringify(out));
