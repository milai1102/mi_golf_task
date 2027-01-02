/* 軌跡的畫法（使用者 2026-12-28：像丟一顆火球到天上，飛過一段時間，前面的軌跡慢慢不見）：回看、比較、存出去的影片同一個。只看時間 t，停住、拖滾輪都畫得出那一刻 */
SWING.traceCfg = { w: 1, taper: 0.55, life: 0.6, lifeMin: 0.8, lifeCut: 1.8, lifeMax: 3.2, keep: 0.25, head: 0.4, glow: 1.5, glowA: 0.5 };
SWING.tracePaint = (g, B0, t, x, y, W, H, ref) => {
  if (!B0 || !B0.pts || B0.pts.length < 2) return 0;
  const C = SWING.traceCfg, B = SWING.traj.sway(B0, t), P0 = B.pts, cl = v => Math.max(0, Math.min(1, v)), sm = v => { v = cl(v); return v * v * (3 - 2 * v); }, mix = (a, b, u) => a.map((v, i) => Math.round(v + (b[i] - v) * u));
  const f0 = Math.max(0.03, (P0[P0.length - 1].t - P0[0].t) / (P0.length - 1) || 0.033), P = (B.o ? [{ t: P0[0].t - f0, x: B.o.x, y: B.o.y }] : []).concat(P0);
  if (t < P[0].t) return 0;
  const Q = []; { const ad = q => Q.push({ t: q.t, x: x + q.x * W, y: y + q.y * H }); ad(P[0]); for (let i = 1; i < P.length - 1; i++) { const a = Q[Q.length - 1], c = { t: P[i].t, x: x + P[i].x * W, y: y + P[i].y * H }, m = { t: (P[i].t + P[i + 1].t) / 2, x: x + (P[i].x + P[i + 1].x) / 2 * W, y: y + (P[i].y + P[i + 1].y) / 2 * H }; for (let k = 1; k <= 4; k++) { const u = k / 4, v = 1 - u; Q.push({ t: a.t * v * v + 2 * c.t * u * v + m.t * u * u, x: a.x * v * v + 2 * c.x * u * v + m.x * u * u, y: a.y * v * v + 2 * c.y * u * v + m.y * u * u }); } } ad(P[P.length - 1]); }
  let tot = 0; Q.forEach((q, i) => { if (i) tot += Math.hypot(q.x - Q[i - 1].x, q.y - Q[i - 1].y); q.s = tot; }); tot = tot || 1;
  const t0 = Q[0].t, tL = Q[Q.length - 1].t, cutE = B.tj && !B.gnd && !B.full /* 沒有圈、可是要走到落地的（飛到自己身體後面、落點被人擋住） */, lw = Math.max(4, (ref || W) / 48), life = Math.max(cutE ? C.lifeCut : C.lifeMin, Math.min(C.lifeMax, C.life * (tL - t0)));
  /* 飛到打球的人身後去：往下掉的時候慢慢淡掉 */ const fd = s => B.fade ? 1 - sm(((s - t0) / ((tL - t0) || 1) - B.fade[0]) / Math.max(0.05, B.fade[1] - B.fade[0])) : 1;
  const A = []; for (const q of Q) { if (q.t <= t) A.push(q); else { const a = A[A.length - 1], k = (t - a.t) / ((q.t - a.t) || 1); A.push({ t, x: a.x + (q.x - a.x) * k, y: a.y + (q.y - a.y) * k, s: a.s + (q.s - a.s) * k }); break; } }
  if (A.length < 2) return 0;
  /* 每一點：過了多久 → 多淡、多細、什麼顏色（剛飛過是橘的，涼掉變紅，再慢慢不見） */
  A.forEach(q => { const u = (t - q.t) / life, l = q.s / tot; q.a = (1 - sm((u - C.keep) / (1 - C.keep))) * sm(0.15 + l / 0.1) * (cutE ? cl((1 - l) / 0.3 + (t < tL ? 0.35 : 0)) : 1); if (B.fade) q.a *= fd(q.t); q.w = lw * C.w * (1 - C.taper * l) * (1 - 0.3 * cl(u)); q.c = mix([255, 150, 40], [255, 52, 36], sm(u / 0.3)); });
  const T = A.filter((q, i) => q.a > 0.004 || (A[i + 1] && A[i + 1].a > 0.004));
  g.save(); g.lineCap = "butt"; g.lineJoin = "round";
  /* 一段＝方向轉不到 50 度的一截，畫成一整塊、沿著線漸層：半透明的小段一截一截畫，接縫會看得到 */
  const runs = []; { let a = 0; const dir = i => Math.atan2(T[i + 1].y - T[i].y, T[i + 1].x - T[i].x); while (a < T.length - 1) { let b = a + 1; const d0 = dir(a); while (b < T.length - 1) { let d = Math.abs(dir(b) - d0); if (d > Math.PI) d = 2 * Math.PI - d; if (d > 0.87) break; b++; } runs.push(T.slice(a, b + 1)); a = b; } }
  const band = (R, wf, cf) => { const n = R.length, a = R[0], b = R[n - 1], dx = b.x - a.x, dy = b.y - a.y, D = dx * dx + dy * dy; if (D < 0.01) return; const G = g.createLinearGradient(a.x, a.y, b.x, b.y); let last = 0; R.forEach((q, i) => { last = Math.max(last, cl(((q.x - a.x) * dx + (q.y - a.y) * dy) / D)); if (i % 3 === 0 || i === n - 1) G.addColorStop(last, cf(q)); }); const N = R.map((q, i) => { const p = R[Math.max(0, i - 1)], r = R[Math.min(n - 1, i + 1)], L = Math.hypot(r.x - p.x, r.y - p.y) || 1, w = wf(q) / 2; return [-(r.y - p.y) / L * w, (r.x - p.x) / L * w]; }); g.fillStyle = G; g.beginPath(); R.forEach((q, i) => i ? g.lineTo(q.x + N[i][0], q.y + N[i][1]) : g.moveTo(q.x + N[i][0], q.y + N[i][1])); for (let i = n - 1; i >= 0; i--) g.lineTo(R[i].x - N[i][0], R[i].y - N[i][1]); g.closePath(); g.fill(); };
  const rgba = (c, a) => "rgba(" + c[0] + "," + c[1] + "," + c[2] + "," + a.toFixed(3) + ")";
  runs.forEach(R => band(R, q => q.w + Math.max(1.5, lw * 0.14), q => rgba([40, 0, 0], 0.22 * q.a * q.a)));
  runs.forEach(R => band(R, q => q.w, q => rgba(q.c, q.a)));
  /* 火球：小小一顆，外面一圈淡淡的光；落地 0.35 秒內收掉 */
  const h = A[A.length - 1], out = t <= tL ? 1 : 1 - (t - tL) / 0.35, k = 1 - 0.45 * cl((t - t0) / ((tL - t0) || 1)), hf = cutE ? 1 - sm(((t - t0) / ((tL - t0) || 1) - 0.7) / 0.3) : fd(t);
  if (out > 0 && hf > 0) { g.globalAlpha = out * hf; const r = lw * C.glow * k, G = g.createRadialGradient(h.x, h.y, 0, h.x, h.y, r); G.addColorStop(0, "rgba(255,140,40," + C.glowA + ")"); G.addColorStop(0.45, "rgba(255,90,30," + C.glowA * 0.5 + ")"); G.addColorStop(1, "rgba(255,70,24,0)"); g.fillStyle = G; g.beginPath(); g.arc(h.x, h.y, r, 0, 7); g.fill(); g.fillStyle = "rgb(255,214,140)"; g.beginPath(); g.arc(h.x, h.y, Math.max(1.5, lw * C.head * k), 0, 7); g.fill(); }
  /* 落點：白色扁圈，落地時張開一下、之後留著 */
  if (B.gnd && t >= tL) { const e = Q[Q.length - 1], u = cl((t - tL) / 0.35), rx = Math.max(4, lw * 0.55) * (0.6 + 0.4 * sm(u) + 0.35 * Math.sin(Math.PI * u)), ry = rx * 0.45; g.globalAlpha = 0.9 * sm(u * 2); g.lineWidth = Math.max(3, lw * 0.28); g.strokeStyle = "rgba(0,0,0,.35)"; g.beginPath(); g.ellipse(e.x, e.y, rx, ry, 0, 0, 7); g.stroke(); g.lineWidth = Math.max(2, lw * 0.17); g.strokeStyle = "#fff"; g.beginPath(); g.ellipse(e.x, e.y, rx, ry, 0, 0, 7); g.stroke(); }
  g.restore(); return A.length;
};
