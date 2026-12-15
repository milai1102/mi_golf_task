/* 軌跡（SWING.traj）離線測試：node tests/traj_node.js 資料夾 [資料夾…]
   資料夾是 scripts/traj/dump_bin.py 倒出來的一桿（g.bin、bg.bin、meta.json）。印出每一步花多久、追到幾點、初速、起飛角、距離，
   和離線研究（scripts/traj/track.py、phys.py）對同一桿的結果比。加 --json 檔名 把結果存下來。 */
const fs = require("fs"), path = require("path");
global.SWING = {};
["traj.js", "traj_phys.js", "traj_near.js"].forEach(f => { const p = path.join(__dirname, "../src/web/swing", f); if (fs.existsSync(p)) eval(fs.readFileSync(p, "utf8")); });
if (process.env.TJ_PH) SWING.traj.PH = JSON.parse(process.env.TJ_PH);
const args = process.argv.slice(2), ai = args.indexOf("--auto"), auto = ai >= 0 ? !!args.splice(ai, 1) : false, ji = args.indexOf("--json"), jf = ji >= 0 ? args.splice(ji, 2)[1] : null, out = [];
for (const d of args) {
  const m = JSON.parse(fs.readFileSync(path.join(d, "meta.json"), "utf8")), buf = fs.readFileSync(path.join(d, "g.bin")), n = m.W * m.H, G = m.ts.map((t, i) => new Uint8Array(buf.buffer, buf.byteOffset + i * n, n));
  const bg = fs.existsSync(path.join(d, "bg.bin")) ? new Uint8Array(fs.readFileSync(path.join(d, "bg.bin"))) : null, t0 = Date.now();
  if (!m.ball && !(auto && m.guess)) { console.log(m.name.slice(-40), "沒有球位"); continue; }
  const r = SWING.traj.run ? SWING.traj.run({ G, ts: m.ts, W: m.W, H: m.H, ball: auto ? null : m.ball, guess: m.guess, alt: m.alt, h: m.h, feet: m.feet, pose: m.pose, bg, zoom: m.zoom }) : SWING.traj.far(G, m.ts, m.W, m.H, m.ball, m.h, m.pose);
  const f = r.far || r, q = r.phys; if (auto) console.log("  球位", r.tee ? r.tee.how : "-", r.ball ? Math.round(Math.hypot(r.ball[0] - (m.ball || [0, 0])[0], r.ball[1] - (m.ball || [0, 0])[1])) + "px 離答案" : "找不到", JSON.stringify(r.ms));
  console.log(m.name.slice(-40), "ms", Date.now() - t0, JSON.stringify(f.tm || {}), "cand", f.ncand, "fit", f.ok ? f.n : f.why, "pts", f.n2, "t", (f.t0 || 0).toFixed(2), (f.t1 || 0).toFixed(2), f.grade || "-", q ? `| ${q.method} ${q.trust} v ${q.speed.toFixed(1)} th ${q.elev.toFixed(1)} az ${q.azim.toFixed(1)} carry ${q.carry_yd.toFixed(0)}yd det ${q.det.toFixed(2)} n ${q.nin}/${q.npts} ms ${q.ms}` : "");
  out.push({ name: m.name, ms: Date.now() - t0, far: f.ok ? { n2: f.n2, t0: f.t0, t1: f.t1, grade: f.grade, found: f.found, pts: f.pts, tm: f.tm } : { ok: false, why: f.why }, phys: q ? Object.assign({}, q, { curve: undefined }) : null, near: r.near ? Object.assign({}, r.near, { strip: undefined }) : null, tee: r.tee, ball: r.ball, truth: m.ball, msAll: r.ms, club: m.club });
}
if (jf) fs.writeFileSync(jf, JSON.stringify(out));
