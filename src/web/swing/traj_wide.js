/* 軌跡：方向很偏的球（2026-12-30 礁溪，docs/2026-12/2026-12-30_礁溪_空揮與球座.md）。全揮桿，前面的做法都沒有線才算。
   前面的做法把方向限制在左右 13–17 度，出手 0.12 秒內的點也不看；打偏的球（往右 30 度、往左 20 度）開頭四到十格明明又亮又清楚，就是接不起來。
   球在畫面上從球座往外走，離相機越遠走得越慢：直線飛的時候，離球座多遠 r 和離開多久 τ 滿足 1/r = A + B/τ，兩點就能解出 A、B，再看後面每一格的位置上有沒有點。
   桿頭、球座、草皮不會照這個減速；對上的點有多少份量，看那附近平常有多少一樣亮的雜點。最後一樣要配得上飛行模型才算 */
(SWING.tjMods = SWING.tjMods || []).push(function () {
  const TJ = SWING.traj, WD = TJ.WD = { snr: 6.5, t1: 0.75, az: 45, n4: 4, per: 1.9, rms: 1.8, rms4: 0.8, slow: 0.6, first: 0.14, ang: 0.13 };
  const line2 = (r1, u1, r2, u2) => { const B = (1 / r1 - 1 / r2) / (1 / u1 - 1 / u2); return [1 / r1 - B / u1, B]; };
  TJ.wide = (a, env, f, out) => {
    const w = out.wd = { why: "沒有" }, ge = env.geo; if (!f || !f.candC || !ge) return null; const S = f.S || Math.max(a.W, a.H) / 1280, c0 = f.crop, h = a.h, b = ge.c || a.ball, tc = ge.t0[0];
    const F = []; let cur = null; for (const c of f.candC) { if (c[0] < tc + 0.02 || c[0] > WD.t1) continue; const x = c[1] + c0.x0 - b[0], y = c[2] + c0.y0 - b[1]; if (!cur || cur.t !== c[0]) F.push(cur = { t: c[0], c: [] }); if (c[4] >= WD.snr && y < 0.02 * h) cur.c.push([x, y, Math.hypot(x, y), Math.atan2(x, -y), c[4], c[3]]); }
    if (F.length < 4) return null; const nF = F.length, dts = F.slice(1).map((q, i) => q.t - F[i].t).sort((x, y) => x - y), fd = dts[dts.length >> 1], all = []; F.forEach(q => q.c.forEach(p => all.push(p)));
    /* 這附近平常有幾個一樣亮的點（每格、每平方像素） */ const lam = p => { if (p[6] != null) return p[6]; const R = 30 * S; let n = 0; for (const q of all) if (q !== p && Math.abs(q[0] - p[0]) < R && Math.abs(q[1] - p[1]) < R && q[4] >= 0.6 * p[4]) n++; return p[6] = n / (4 * R * R * nF); };
    const best = []; const kE = F.findIndex(q => q.t > tc + WD.first), k0 = kE < 0 ? nF : kE;
    /* 離開的時間看不清楚時（t0 的標準差大）多試早一點的 */ for (const dt of ge.t0[1] > 0.025 ? [-0.048, -0.036, -0.024, -0.012, 0, 0.012, 0.024] : [-0.012, 0, 0.012, 0.024]) for (let i = 0; i < k0; i++) for (let j = i + 1; j < Math.min(nF, i + 3); j++) { const u1 = F[i].t - tc - dt, u2 = F[j].t - tc - dt; if (u1 < 0.012) continue;
      for (const p of F[i].c) { if (p[2] < 0.12 * h) continue; for (const q of F[j].c) { if (q[2] < p[2] * 1.04 || Math.abs(q[3] - p[3]) > WD.ang || q[2] > p[2] * u2 / u1 * 1.02) continue; let [A, B] = line2(p[2], u1, q[2], u2); if (!(B > 0) || A < 0) continue;
          const L = [[F[i].t, p], [F[j].t, q]]; let sc = 0, miss = 0; for (let k = j + 1; k < nF && miss < 3; k++) { const u = F[k].t - tc - dt, r = 1 / (A + B / u), m = L.length, e = L[m - 1][1], d = L[Math.max(0, m - 3)][1], te = L[m - 1][0], td = L[Math.max(0, m - 3)][0], an = e[3] + (e[3] - d[3]) / (te - td) * (F[k].t - te), x = r * Math.sin(an), y = -r * Math.cos(an), tol = (m < 3 ? 4 : 2.5) * S + (m < 3 ? 0.03 : 0.012) * r * (1 + 0.5 * miss); let g = null, gd = tol; for (const c of F[k].c) { const D = Math.hypot(c[0] - x, c[1] - y); if (D < gd && c[2] > e[2] * 0.985) { gd = D; g = c; } }
            if (!g) { miss++; sc -= 0.7; continue; } miss = 0; L.push([F[k].t, g]); sc += Math.min(3.2, -Math.log(Math.min(1, lam(g) * Math.PI * tol * tol + 0.04)));
            /* 對上的全部一起重配 A、B（最小平方，1/τ 的一次式） */ let s0 = 0, s1 = 0, s2 = 0, y0 = 0, y1 = 0; for (const [t, c] of L) { const v = 1 / (t - tc - dt), W = c[2] * c[2], z = 1 / c[2]; s0 += W; s1 += W * v; s2 += W * v * v; y0 += W * z; y1 += W * v * z; } const de = s0 * s2 - s1 * s1; if (de > 0) { const B2 = (s0 * y1 - s1 * y0) / de, A2 = (y0 - B2 * s1) / s0; if (B2 > 0 && A2 >= 0) { A = A2; B = B2; } } }
          if (L.length >= WD.n4) best.push({ sc, L, n: L.length }); } } }
    best.sort((x, y) => y.sc - x.sc); w.n = best.length; if (!best.length) return null; w.s = [+best[0].sc.toFixed(1), best[0].n]; const seen = new Set(); let ans = null, tried = 0;
    for (const z of best) { if (tried >= 8 || ans) break; if (z.sc < WD.per * (z.n - 2) - 1) continue; const k4 = z.L.slice(0, 4).map(q => Math.round(q[1][0]) + "," + Math.round(q[1][1])); if (k4.filter(k => seen.has(k)).length >= 2) continue;
      /* 越飛越小：後半的大小要比前半小。飛起來的球座慢、一直在翻，不會變小 */ const sz = z.L.map(q => q[1][5]), m = sz.length >> 1, mean = v => v.reduce((s, x) => s + x, 0) / v.length; if (mean(sz.slice(m)) > 0.85 * mean(sz.slice(0, m))) { if (!w.big) w.big = z.n; continue; } k4.forEach(k => seen.add(k)); tried++;
/* 後面接到雜點就配不上：再用中間沒有斷過的前段、前五格各配一次 */ let g1 = 1; while (g1 < z.n && z.L[g1][0] - z.L[g1 - 1][0] < 1.6 * fd) g1++; const cut = Array.from(new Set([z.n, g1, Math.min(z.n, 5)])).filter(n => n >= WD.n4);
      for (const n of cut) { const pts = z.L.slice(0, n).map(([t, c]) => [t, c[0] + b[0], c[1] + b[1], c[4], 5]), g = Object.assign({}, f, { pts, S, sure: 1, g: f.g || { h, pxm: h / 1.55 } }), q = TJ.farPhys(g, Object.assign({}, env, { wideAz: WD.az, minN: WD.n4 })); if (!q || q.err || !q.found) { (w.rej = w.rej || []).push(["配不上", n, q && q.err]); continue; }
        const r = [q.nin, q.npts, +q.rms.toFixed(1), Math.round(q.azim), Math.round(q.elev), Math.round(q.speed), +q.tlast.toFixed(2)]; if (q.speed < WD.slow * env.prior.s[0] || q.rms > (q.nin < 5 ? WD.rms4 : WD.rms) * S || q.nin < Math.max(WD.n4, 0.75 * n)) { (w.rej = w.rej || []).push(r); continue; } q.wd = 1; q.gf = g; w.got = r; ans = q; break; } }
    if (ans) w.why = ""; return ans; };
});
SWING.tjMods[SWING.tjMods.length - 1]();
