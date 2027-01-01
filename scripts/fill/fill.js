/* 漏記的桿猜位置：fill.py 逐行照抄的 JavaScript（沒有用到任何套件），確認手機上算得動。check_js.py 核對兩邊一樣並量時間。 */
const FILL = PRM => {
  const REACH = 1.15, STEP = 4, hyp = Math.hypot, lg = z => 1 / (1 + Math.exp(-Math.max(-60, Math.min(60, z))));
  const mkPath = p => { const cum = [0]; for (let i = 1; i < p.length; i++) cum.push(cum[i - 1] + hyp(p[i][0] - p[i - 1][0], p[i][1] - p[i - 1][1])); return { p, cum, total: cum[cum.length - 1] }; };
  const seg = (P, i) => { const a = P.p[i], b = P.p[i + 1], L = P.cum[i + 1] - P.cum[i] || 1; return [a[0], a[1], (b[0] - a[0]) / L, (b[1] - a[1]) / L, L]; };
  const project = (P, q) => { let best = null; const n = P.p.length - 1; for (let i = 0; i < n; i++) { const [ax, ay, ux, uy, L] = seg(P, i), t = (q[0] - ax) * ux + (q[1] - ay) * uy, c = Math.min(Math.max(t, i === 0 ? -40 : 0), i === n - 1 ? L + 40 : L), d = hyp(q[0] - ax - c * ux, q[1] - ay - c * uy), w = (q[0] - ax) * uy - (q[1] - ay) * ux; if (!best || d < best[0]) best = [d, P.cum[i] + c, w < 0 ? -d : d]; } return [best[1], best[2]]; };
  const point = (P, s, w) => { const n = P.p.length - 1; let i = 0; while (i < n - 1 && s > P.cum[i + 1]) i++; const [ax, ay, ux, uy] = seg(P, i), t = s - P.cum[i]; return [ax + t * ux + w * uy, ay + t * uy - w * ux]; };
  const reach = (rem, D) => { const r = PRM.reach; return lg(-(r[0] + r[1] * rem + r[2] * Math.max(0, rem / D - 0.95))); };
  const leg = (rem, D, kind) => { const nr = rem <= REACH * D, q = nr ? PRM.near : PRM[kind], a = Math.max(5, nr ? Math.min(rem, D) : D), sg = Math.sqrt((q.s1 * a) ** 2 + q.s0 ** 2), pm = Math.max(q.pm, 0.03), c = 0.75 * a, k = 1 - reach(rem, D); /* 同一個起點只算一次的先算好 */
    return f => ((1 - pm) * Math.exp(-0.5 * ((f - q.mu * a) / sg) ** 2) / (sg * 2.5066) + pm * lg(f / 4) * lg((c - f) / 4) / (c + 8)) * k + 1e-9; };
  const segment = (a, Da, kind, b, c, total, Dl) => { const rem = s => Math.max(3, total - s), la = leg(rem(a), Da, kind); if (!c) return [Math.log(b != null ? la(b - a) : reach(rem(a), Da) + 1e-9), [], []];
    const e = b == null ? total : b, lo = Math.min(a, e) - 12, hi = Math.max(a, e) + 12, n = Math.floor((hi - lo) / STEP) + 1, G = Array.from({ length: n }, (_, i) => lo + i * STEP), U = G.map(g => leg(rem(g), Dl, "unk")), M = c > 1 ? G.map((x, i) => G.map(y => U[i](y - x) * STEP)) : null;
    const F = [G.map(g => la(g - a) * STEP)], R = [G.map((g, i) => b != null ? U[i](b - g) : reach(rem(g), Dl))];
    for (let t = 1; t < c; t++) { const p = F[F.length - 1], q = R[0]; F.push(G.map((_, j) => { let s = 0; for (let i = 0; i < n; i++) s += p[i] * M[i][j]; return s; })); R.unshift(G.map((_, i) => { let s = 0; for (let j = 0; j < n; j++) s += M[i][j] * q[j]; return s; })); }
    const W = F.map((f, i) => f.map((x, j) => x * R[i][j])), sum = w => w.reduce((x, y) => x + y, 0); return [Math.log(Math.max(sum(W[c - 1]), 1e-300)), W.map(w => { const s = sum(w) || 1e-300; return w.map(x => x / s); }), G]; };
  const median = (G, w) => { let c = 0; for (let i = 0; i < G.length; i++) { c += w[i]; if (c >= 0.5) return G[i] + STEP * (0.5 - (w[i] ? (c - 0.5) / w[i] : 0)); } return G[G.length - 1]; };
  const splits = (n, k) => { if (k === 1) return [[n]]; const o = []; for (let i = 0; i <= n; i++) splits(n - i, k - 1).forEach(r => o.push([i, ...r])); return o; };
  return (hole, clubs, force) => { const S = hole.shots, n = hole.on - S.length - (hole.pen || 0), m = S.length; if (n <= 0) return null;
    const tee = hole.tee, pin = hole.pin, P = mkPath([tee, ...hole.path.slice(1, -1), pin]), tot = P.total, X = S.map(s => project(P, s.p)), Dl = clubs.long, Dt = hole.par === 3 && tot < REACH * Dl ? Dl : clubs.drive, T = hole.time ? S.map(s => s.t).concat([hole.ppt]) : null, tab = [];
    for (let g = 0; g <= m; g++) { tab.push([]); const b = g < m ? X[g][0] : null; for (let c = 0; c <= n; c++) { let z, W = [], G = [];
      if (!g) { const d = m ? hyp(S[0].p[0] - tee[0], S[0].p[1] - tee[1]) : 0, drv = m && S[0].c === clubs.driver;
        if (!c) z = m ? Math.log(0.9 * Math.exp(-0.5 * (d / 11) ** 2) / 11 + 0.1 * Math.exp(-0.5 * (d / 40) ** 2) / 40 + 1e-9) + Math.log(drv ? 0.97 : 0.3) : -60; else { [z, W, G] = segment(0, Dt, "tee", b, c - 1, tot, Dl); z += m ? Math.log(drv ? 0.01 : 0.7) : 0; W = [null, ...W]; } }
      else { const s = S[g - 1], Ds = clubs[s.c]; [z, W, G] = segment(X[g - 1][0], Ds || Dl, Ds ? "full" : "unk", b, c, tot, Dl); if (T && T[g - 1] && T[g] && T[g] - T[g - 1] > 8) { const e = g < m ? S[g].p : pin, mu = Math.log(hole.time[0] * (c + 1) + hole.time[1] * hyp(s.p[0] - e[0], s.p[1] - e[1])); z += -0.5 * ((Math.log(T[g] - T[g - 1]) - mu) / hole.time[2]) ** 2; } }
      tab[g].push([z, W, G]); } }
    const al = (force ? [force] : splits(n, m + 1)).map(a => [a.reduce((z, c, g) => z + tab[g][c][0], 0), a]).sort((x, y) => y[0] - x[0]), w = al.map(z => Math.exp(z[0] - al[0][0])), tw = w.reduce((x, y) => x + y, 0), pts = [];
    al[0][1].forEach((c, g) => { const [, W, G] = tab[g][c], a = g ? X[g - 1] : [0, 0], b = g < m ? X[g] : [tot, 0]; W.forEach(q => { if (!q) { pts.push({ seg: g, p: tee.slice(), r50: 9, r80: 16, tee: 1 }); return; }
      const s = median(G, q), f = Math.min(1, Math.max(0, (s - a[0]) / (b[0] - a[0] || 1))), dev = G.map((x, i) => [Math.abs(x - s), q[i]]).sort((x, y) => x[0] - y[0]), r = []; let cu = 0; dev.forEach(([d, x]) => { cu += x; while (r.length < 2 && cu >= [0.5, 0.8][r.length]) r.push(d); });
      pts.push({ seg: g, p: point(P, s, a[1] + (b[1] - a[1]) * f), r50: hyp(r[0], 15), r80: hyp(r[1], 16), tee: 0 }); }); });
    return { alloc: al[0][1], p: w[0] / tw, pts, alts: al.slice(0, 4).map((z, i) => [z[1], w[i] / tw]) }; };
};
if (typeof module !== "undefined") module.exports = FILL;
