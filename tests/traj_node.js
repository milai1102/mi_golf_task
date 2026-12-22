/* 軌跡（SWING.traj）離線測試：node tests/traj_node.js 資料夾 [資料夾…]
   資料夾是 scripts/traj/dump_bin.py 倒出來的一桿（g.bin、bg.bin、meta.json）。印出每一步花多久、追到幾點、初速、起飛角、距離，
   和離線研究（scripts/traj/track.py、phys.py）對同一桿的結果比。加 --json 檔名 把結果存下來。 */
const fs = require("fs"), path = require("path");
global.SWING = {};
["traj.js", "traj_phys.js", "traj_near.js", "traj_launch.js"].forEach(f => { const p = path.join(process.env.TJ_SRC || path.join(__dirname, "../src/web/swing"), f); if (fs.existsSync(p)) eval(fs.readFileSync(p, "utf8")); });
/* 球桿常態（SWING.CFG.tjPri）照網頁用的那一份：從 core.js 取出 SWING 的設定 */ const PRI = (() => { try { const src = fs.readFileSync(path.join(process.env.TJ_SRC || path.join(__dirname, "../src/web/swing"), "core.js"), "utf8"), a = src.indexOf("const CFG = Object.assign({") + 26, b = src.indexOf("}, ((typeof REPORT", a); return eval("(" + src.slice(a, b + 1) + ")").tjPri || null; } catch (e) { return null; } })();
/* 手機仰角（地平線）：TJ_TILT＝JSON 檔 { 名稱: [仰角, 左右傾] }，沒有就看 meta.json 的 tilt */ const TILT = process.env.TJ_TILT ? JSON.parse(fs.readFileSync(process.env.TJ_TILT, "utf8")) : {};
if (process.env.TJ_PH) SWING.traj.PH = JSON.parse(process.env.TJ_PH);
const args = process.argv.slice(2), ai = args.indexOf("--auto"), auto = ai >= 0 ? !!args.splice(ai, 1) : false, ji = args.indexOf("--json"), jf = ji >= 0 ? args.splice(ji, 2)[1] : null, out = [];
for (const d of args) {
  const m = JSON.parse(fs.readFileSync(path.join(d, "meta.json"), "utf8")), buf = fs.readFileSync(path.join(d, "g.bin")), n = m.W * m.H, G = m.ts.map((t, i) => new Uint8Array(buf.buffer, buf.byteOffset + i * n, n));
  const bg = fs.existsSync(path.join(d, "bg.bin")) ? new Uint8Array(fs.readFileSync(path.join(d, "bg.bin"))) : null, t0 = Date.now();
  if (m.web) { /* 網頁實跑倒出來的輸入（scripts/traj/dump_web.py）：照網頁同一套流程 */
    const TJ = SWING.traj, G1 = G.slice(0, m.n1), ts1 = m.ts.slice(0, m.n1), o = TJ.shot1({ G: G1, ts: ts1, W: m.W, H: m.H, guess: m.guess, h: m.h, feet: m.feet, pose: m.pose, bg, zoom: m.zoom, chip: m.chip, aR: m.aR, camHfix: +process.env.CAMH || undefined, tilt: TILT[m.name] || m.tilt || null, dep: m.dep != null ? m.dep : null, db: m.db || null, pri: PRI, dbg: process.env.TJ_DBG });
    if (o.bad) { console.log(m.name.slice(-44), "X", o.bad); continue; } const r = o.r; if (o.go) { for (let i = m.n1; i < G.length; i++) { G1.push(G[i]); ts1.push(m.ts[i] - o.shift); } TJ.shot2(r, G1, ts1, m.W, m.H); }
    const q = r.phys, n = r.near, f = r.far; console.log(m.name.slice(-44), "ms", Date.now() - t0, "chip", m.chip ? 1 : 0, "shift", o.shift.toFixed(2), "ball", r.ball.map(Math.round).join(","), "prior", r.prior && r.prior.kind, "| near", n ? (n.found ? "n" + n.n2 + " w" + (n.w || 0).toFixed(0) + (n.ff ? " 自由飛行" + n.ff.k + "/" + n.ff.n + (n.ff.hit ? "碰" : "") + " t" + n.ff.at + " rms" + n.ff.rms : "") : n.why || "-") : "-", "| far", f ? (f.ok ? "n" + f.n2 + " t" + (f.t1 || 0).toFixed(2) + (f.found ? "" : " notfound") : f.why) : "-", "|", q ? `${q.method} ${q.trust} v ${q.speed.toFixed(1)} th ${q.elev.toFixed(1)} az ${q.azim.toFixed(1)} ${q.carry_yd.toFixed(1)}yd n ${q.nin} camH ${(q.camH || 0).toFixed(2)}` : "沒有線" + (r.cand ? "（配不上 " + r.cand.method + "）" : ""));
    out.push({ name: m.name, web: true, shift: o.shift, ball: r.ball, phys: q ? Object.assign({}, q, { curve: undefined }) : null, curve: q && q.curve, pts: q && q.pts, near: n ? { found: n.found, why: n.why, n2: n.n2, pts: n.pts } : null, far: f ? { ok: f.ok, why: f.why, found: f.found, n2: f.n2, pts: f.pts } : null }); continue; }
  if (!m.ball && !(auto && m.guess)) { console.log(m.name.slice(-40), "沒有球位"); continue; }
  const r = SWING.traj.run ? SWING.traj.run({ G, ts: m.ts, W: m.W, H: m.H, ball: auto ? null : m.ball, guess: m.guess, alt: m.alt, h: m.h, feet: m.feet, pose: m.pose, bg, zoom: m.zoom }) : SWING.traj.far(G, m.ts, m.W, m.H, m.ball, m.h, m.pose);
  const f = r.far || r, q = r.phys; if (auto) console.log("  球位", r.tee ? r.tee.how : "-", r.ball ? Math.round(Math.hypot(r.ball[0] - (m.ball || [0, 0])[0], r.ball[1] - (m.ball || [0, 0])[1])) + "px 離答案" : "找不到", JSON.stringify(r.ms));
  console.log(m.name.slice(-40), "ms", Date.now() - t0, JSON.stringify(f.tm || {}), "cand", f.ncand, "fit", f.ok ? f.n : f.why, "pts", f.n2, "t", (f.t0 || 0).toFixed(2), (f.t1 || 0).toFixed(2), f.grade || "-", q ? `| ${q.method} ${q.trust} v ${q.speed.toFixed(1)} th ${q.elev.toFixed(1)} az ${q.azim.toFixed(1)} carry ${q.carry_yd.toFixed(0)}yd det ${q.det.toFixed(2)} n ${q.nin}/${q.npts} ms ${q.ms}` : "");
  out.push({ name: m.name, ms: Date.now() - t0, far: f.ok ? { n2: f.n2, t0: f.t0, t1: f.t1, grade: f.grade, found: f.found, pts: f.pts, tm: f.tm } : { ok: false, why: f.why }, phys: q ? Object.assign({}, q, { curve: undefined }) : null, near: r.near ? Object.assign({}, r.near, { strip: undefined }) : null, tee: r.tee, ball: r.ball, truth: m.ball, msAll: r.ms, club: m.club });
}
if (jf) fs.writeFileSync(jf, JSON.stringify(out));
