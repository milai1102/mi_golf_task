/* 只重配飛行模型（不重新找球）：拿 traj_node.js --json 的結果裡追到的點，照同樣的相機、常態再配，量幾件「不用答案也看得出對不對」的事（2026-12-24 軌跡再研究）
   用法：TJ_SRC=程式的資料夾 node refit.js all.json [--json 輸出] [--cut 0.6]
   1. 前段預測後段：只用離開後 cut 秒內的點配，看後面真的追到的點離這條線多遠（像素；最後一點、後段的中位數），距離差多少
   2. 少一半的畫格（只用單數格／雙數格）距離差多少
   3. 地平線上下挪畫面高 1%、球的大小（球離相機多遠）差 5%，距離差多少 */
const fs = require("fs"), path = require("path"); global.SWING = {};
const SRC = process.env.TJ_SRC || path.join(__dirname, "../../../src/web/swing"); ["traj.js", "traj_phys.js", "traj_near.js", "traj_launch.js"].forEach(f => { const p = path.join(SRC, f); if (fs.existsSync(p)) eval(fs.readFileSync(p, "utf8")); });
const TJ = SWING.traj, args = process.argv.slice(2), ji = args.indexOf("--json"), jf = ji >= 0 ? args.splice(ji, 2)[1] : null, ci = args.indexOf("--cut"), CUT = ci >= 0 ? +args.splice(ci, 2)[1] : 0.6;
const A = JSON.parse(fs.readFileSync(args[0], "utf8")), out = [], med = L => { const v = L.filter(x => isFinite(x)).sort((a, b) => a - b); return v.length ? v[v.length >> 1] : NaN; };
const at = (q, t) => { const C = q.curve, u = (t - q.t0) / 0.01, i = Math.floor(u); if (i < 0 || i >= C.length - 1) return null; const w = u - i; return [C[i][1] + (C[i + 1][1] - C[i][1]) * w, C[i][2] + (C[i + 1][2] - C[i][2]) * w]; };
for (const r of A) {
  const q = r.phys; if (!q || q.method !== "far" || q.launch || q.hunt || !r.pts || !r.geo) continue; const pr = r.prior, S = Math.max(r.H, r.W) / 1280, hzK = r.hz ? (r.hz.how === "grass" ? 0.03 : 0.02) : null;
  const mk = (dSky, dKs) => ({ R: { W: r.W, H: r.H, zoom: r.zoom, g: { h: r.h, pxm: r.h / 1.55 }, S, tee: r.geo.c || r.ball, sky: r.sky == null ? r.sky : r.sky + dSky * r.H, hzK }, o: { t0: r.geo.t0, prior: pr, ks: [r.geo.ks[0] + dKs, r.geo.ks[1]], kl: pr && pr.kl, hz: hzK || (r.sky ? 0.02 : 0.05), late: r.geo.late } });
  const P = r.pts.filter((p, i) => q.inl[i]), fit = (pts, dSky, dKs) => { const e = mk(dSky || 0, dKs || 0); try { return TJ.fitPhys(e.R, pts, e.o); } catch (x) { return null; } };
  const t0 = Date.now(), f0 = fit(P), ms = Date.now() - t0, o = { name: r.name, club: r.club, chip: r.chip, kind: pr && pr.kind, n: P.length, tlast: q.tlast, yd: q.carry_yd, yd0: f0 && f0.carry_yd, v: q.speed, side: q.side, kl: q.kl, rms0: f0 && f0.rms, med0: f0 && f0.med, sdV: q.sdV, ms, trust: q.trust, apex: f0 && f0.apex_m, tflight: f0 && f0.tflight, sdC: f0 && f0.sdC, cm: f0 && f0.carry_m };
  /* 1 */ const E = P.filter(p => p[0] - q.t0 <= CUT), L = P.filter(p => p[0] - q.t0 > CUT + 0.1); if (E.length >= 6 && L.length >= 3 && P[P.length - 1][0] - q.t0 >= CUT + 0.3) { const f = fit(E); if (f) { const d = L.map(p => { const m = at(f, p[0]); return m ? [p[1] - m[0], p[2] - m[1]] : [NaN, NaN]; }), l = d[d.length - 1]; o.pre = { nE: E.length, nL: L.length, last: Math.hypot(l[0], l[1]), lastx: l[0], lasty: l[1], med: med(d.map(v => Math.hypot(v[0], v[1]))), tl: L[L.length - 1][0] - q.t0, yd: f.carry_yd, ra: f0 ? f.carry_yd / f0.carry_yd : NaN, v: f.speed, sdV: f.sdV, sdC: f.sdC, cm: f.carry_m, far: Math.hypot(L[L.length - 1][1] - r.ball[0], L[L.length - 1][2] - r.ball[1]) }; } }
  /* 2 */ if (P.length >= 12 && f0) { const a = fit(P.filter((p, i) => i % 2 === 0)), b = fit(P.filter((p, i) => i % 2 === 1)); if (a && b) o.half = [a.carry_yd / f0.carry_yd, b.carry_yd / f0.carry_yd]; }
  /* 3 */ if (f0) { const s = [fit(P, 0.01), fit(P, -0.01), fit(P, 0, 0.05), fit(P, 0, -0.05)].map(f => (f ? f.carry_yd / f0.carry_yd : NaN)); o.hz = [s[0], s[1]]; o.ks = [s[2], s[3]]; }
  out.push(o);
}
const grp = o => (o.chip || o.kind === "chip" ? "切球" : o.club === "driver" ? "一號木" : o.club === "hybrid" ? "鐵木桿" : o.club === "iron" ? "鐵桿" : o.club), G = {}; out.forEach(o => { (G[grp(o)] = G[grp(o)] || []).push(o); }); G["合計"] = out;
const pc = v => (isFinite(v) ? (100 * v).toFixed(1) + "%" : "-"), f1 = v => (isFinite(v) ? v.toFixed(1) : "-");
console.log("前 " + CUT + " 秒預測後段｜類別 桿數｜重配 rms 中位｜可預測的桿｜最後一點差 px（中位／第 90 百分位）｜後段中位差｜距離比 |前段÷全部−1| 中位／第 90｜少一半畫格 |差| 中位／最大｜地平線 ±1%｜球大小 ±5%");
for (const k of Object.keys(G)) { const L = G[k], P = L.filter(o => o.pre), q9 = (v, p) => { const s = v.filter(isFinite).sort((a, b) => a - b); return s.length ? s[Math.min(s.length - 1, Math.floor(p * s.length))] : NaN; }, H = L.filter(o => o.half).flatMap(o => o.half.map(v => Math.abs(v - 1)));
  console.log(k.padEnd(4), String(L.length).padStart(3), "｜", f1(med(L.map(o => o.rms0))), "｜", String(P.length).padStart(3), "｜", f1(med(P.map(o => o.pre.last))), "/", f1(q9(P.map(o => o.pre.last), 0.9)), "｜", f1(med(P.map(o => o.pre.med))), "｜", pc(med(P.map(o => Math.abs(o.pre.ra - 1)))), "/", pc(q9(P.map(o => Math.abs(o.pre.ra - 1)), 0.9)), "偏", pc(med(P.map(o => o.pre.ra - 1))), "｜", pc(med(H)), "/", pc(q9(H, 1)), "｜", pc(med(L.filter(o => o.hz).flatMap(o => o.hz.map(v => Math.abs(v - 1))))), "｜", pc(med(L.filter(o => o.ks).flatMap(o => o.ks.map(v => Math.abs(v - 1)))))); }
{ const Z = out.filter(o => o.pre && o.pre.sdC < 90 && o.sdC < 90).map(o => (o.pre.cm - o.cm) / Math.sqrt(Math.max(1e-6, o.pre.sdC * o.pre.sdC - o.sdC * o.sdC))); if (Z.length) console.log("距離的不確定準不準（前段配的距離 − 全部配的）÷ 估的標準差：" + Z.length + " 桿，|z|<1 " + Z.filter(z => Math.abs(z) < 1).length + "、<2 " + Z.filter(z => Math.abs(z) < 2).length + "、最大 " + Math.max(...Z.map(Math.abs)).toFixed(1) + "；全部點配的相對標準差 中位 " + pc(med(out.filter(o => o.sdC < 90).map(o => o.sdC / o.cm)))); }
if (jf) fs.writeFileSync(jf, JSON.stringify(out));
