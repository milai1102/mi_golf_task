/* 新版：「球場」頁（rounds.section_courses）和桿弟「依紀錄」的模型（caddie.caddie_model），在瀏覽器裡用這台裝置上的資料算。
   和 Python 同名函式逐行翻譯，tests/local_node.js 逐數字比。左右偏差（lat、cov）要沿著每一洞的路線量，這一版還用匯入檔裡 Python 算好的（mi-hist 的 cad）。 */
(() => {
  const { U, reg, cfg, byDate } = LOCAL, { pround, sum } = U;

  /* ---- rounds.section_courses ---- */
  const section_courses = D => { const courses = new Map();
    byDate(D.R).forEach(r => { const g = r.x.gps; if (!g) return;
      const hrow = {}; D.H.filter(h => h.round_id === r.round_id).forEach(h => { hrow[h.seq] = [h.par, h.strokes, h.putts, h.length_yd]; });
      const cl = r.x.cl || {}, per = r.x.parts || null, pins = r.x.pins || [];
      if (!courses.has(r.course_short)) courses.set(r.course_short, { name: r.course, pins: [], short: r.course_short, layouts: new Map(), last: r.date, rounds: new Set() });
      const c = courses.get(r.course_short); c.last = r.date; c.rounds.add(r.round_id); c.pins.push(...pins);
      g.holes.forEach(H => { const [par, st, putts, yd] = hrow[H.n] || [H.par, null, null, null];
        if (!c.layouts.has(H.cid)) c.layouts.set(H.cid, { cid: H.cid, label: (per && H.n <= per.length ? per[H.n - 1] : "") || cl[H.cid] || "", holes: new Map() });
        const L = c.layouts.get(H.cid); if (!L.holes.has(H.h)) L.holes.set(H.h, { h: H.h, par, plays: [], yds: [] }); const hh = L.holes.get(H.h);
        if (yd) hh.yds.push(yd); hh.plays.push({ date: r.date, st, putts, pin: H.pin, shots: H.shots }); }); });
    const out = [];
    courses.forEach(c => c.layouts.forEach(L => L.holes.forEach(hh => { const y = hh.yds.sort((a, b) => a - b); delete hh.yds; hh.yd = y.length ? pround(y[Math.floor(y.length / 2)]) : null; })));
    [...courses.values()].sort((a, b) => a.last < b.last ? 1 : a.last > b.last ? -1 : 0).forEach(c => {
      const lays = [...c.layouts.values()].map(L => ({ cid: L.cid, label: L.label, holes: [...L.holes.keys()].sort((a, b) => a - b).map(k => L.holes.get(k)) }));
      const ll = c.pins.length ? [pround(sum(c.pins.map(p => p[0])) / c.pins.length, 4), pround(sum(c.pins.map(p => p[1])) / c.pins.length, 4)] : null, tw = !!ll && 21.5 < ll[0] && ll[0] < 25.6 && 119 < ll[1] && ll[1] < 122.5;
      out.push({ short: c.short, name: c.name, n: c.rounds.size, last: c.last, layouts: lays, ll, region: ll ? (tw ? (ll[0] > 24.5 ? "北台灣" : ll[0] > 23.6 ? "中台灣" : "南台灣") : (20 < ll[0] && ll[0] < 22 && 105 < ll[1] && ll[1] < 106.6 ? "越南河內" : 8 < ll[0] && ll[0] < 23.5 && 102 < ll[1] && ll[1] < 110 ? "越南" : "國外")) : "其他" }); });
    if (!out.length) throw new Error("no courses");
    return { id: "courses", title: "打過的球場", note: "每一洞把歷次的擊球路線疊在同一張圖上，最近一次最清楚，越早的越淡。紅＝一號木、橘＝鐵木桿、藍＝鐵桿、細白線＝切球桿。球場輪廓是依 Garmin 地圖重新描的示意圖。", kind: "courses", data: out, table: { head: [], rows: [] } }; };
  reg("courses", section_courses, D => D.R.some(r => r.x && r.x.gps) ? 0 : 1);

  /* ---- caddie.caddie_model：攻略引擎的「還要幾桿」表和各桿的樣本 ---- */
  const isotonic = pts => { const B = pts.map(([, y, w]) => [y, w, 1]); let i = 0;
    while (i < B.length - 1) { if (B[i][0] > B[i + 1][0] + 1e-9) { const a = B[i], b = B[i + 1], w = a[1] + b[1]; B.splice(i, 2, [(a[0] * a[1] + b[0] * b[1]) / w, w, a[2] + b[2]]); i = Math.max(i - 1, 0); } else i++; }
    const out = []; B.forEach(([y, , k]) => { for (let j = 0; j < k; j++) out.push(y); }); return out; };
  const wq = (pairs, f) => { const p = pairs.slice().sort((a, b) => a[0] - b[0] || a[1] - b[1]), tot = sum(p.map(x => x[1])); let acc = 0; for (const [v, w] of p) { acc += w; if (acc >= f * tot) return v; } return p[p.length - 1][0]; };
  const caddie_model = (D, o) => { const C = cfg(), K = (typeof REPORT !== "undefined" && REPORT.cc && REPORT.cc.cad) || {}, EDGES = K.edges || [], LIE = K.lie || {}, BAG = (o && o.bag) || K.bag || [], half = K.half == null ? 10 : K.half, lie = x => LIE[x] || "R";
    const rows = []; D.S.forEach(s => { const r = D.rid(s.round_id), h = D.hole(s.round_id, s.seq); if (r.category === "short_course" || s.to_pin_start_m == null || h.strokes == null) return; rows.push([s.club, s.start_lie, s.end_lie, s.to_pin_start_m * 1.09361, s.to_pin_end_m == null ? null : s.to_pin_end_m * 1.09361, s.shot_no, h.strokes, h.shots_recorded, r.date]); });
    const cell = new Map(); rows.forEach(([, sl, , ds, , no, st]) => { const g = lie(sl); for (let i = 0; i < EDGES.length - 1; i++) if (EDGES[i] <= ds && ds < EDGES[i + 1]) { const k = g + "|" + i; if (!cell.has(k)) cell.set(k, []); cell.get(k).push([ds, st - no + 1]); } });
    const E = {}; "FRT".split("").forEach(g => { const grp = [...cell].filter(([k, v]) => k.split("|")[0] === g && v.length >= 5).sort((a, b) => +a[0].split("|")[1] - +b[0].split("|")[1]).map(x => x[1]);
      const pts = grp.map(v => [sum(v.map(x => x[0])) / v.length, sum(v.map(x => x[1])) / v.length, v.length]), ses = grp.map((v, i) => Math.sqrt(sum(v.map(x => (x[1] - pts[i][1]) ** 2)) / (v.length - 1)) / Math.sqrt(v.length)), fit = isotonic(pts);
      E[g] = pts.map(([x, , n], i) => [pround(x, 1), pround(fit[i], 2), n, pround(ses[i], 2)]); });
    const interp = (t, d) => { if (d <= t[0][0]) return t[0][1]; if (d >= t[t.length - 1][0]) return t[t.length - 1][1]; for (let i = 0; i + 1 < t.length; i++) { const a = t[i], b = t[i + 1]; if (a[0] <= d && d <= b[0]) return a[1] + (b[1] - a[1]) * (d - a[0]) / (b[0] - a[0]); } };
    const bun = []; cell.forEach((v, k) => { if (k.split("|")[0] === "B") v.forEach(([d, r]) => bun.push(r - interp(E.R, d))); });
    const bunker = bun.length >= 10 ? pround(sum(bun) / bun.length, 2) : 0.2, pp = D.H.filter(h => D.rid(h.round_id).category !== "short_course" && h.putts != null).map(h => h.putts);
    const days = [...new Set(rows.map(r => r[8]))].sort(), dix = {}; days.forEach((d, i) => { dix[d] = i; }); const wt = d => half ? pround(Math.pow(0.5, (days.length - 1 - dix[d]) / half), 4) : 1;
    const clubs = new Map(), byday = new Map(); rows.forEach(([club, sl, el, ds, de, no, st, rec, day]) => { if (!BAG.includes(club)) return; const last = no === rec ? 1 : 0; if (!last && !de) return; const end = last ? 0 : de;
      if (!clubs.has(club)) { clubs.set(club, []); byday.set(club, []); } clubs.get(club).push([pround(ds), pround(ds - end), pround(end), last ? "G" : lie(el), last, st - no, lie(sl), wt(day)]); byday.get(club).push(day); });
    const out = {}; clubs.forEach((v, club) => { const med = wq(v.map(x => [x[1], x[7]]), 0.5); let full = v.filter(x => x[0] >= med * 1.2).map(x => [x[1], x[7]]); if (!full.length) full = v.map(x => [x[1], x[7]]);
      const fmed = wq(full, 0.5); let good = full.filter(([a]) => a >= fmed * C.MIS); if (!good.length) good = full;
      out[club] = { reach: pround(wq(full, 0.75)), med: pround(fmed), fm: pround(sum(good.map(([a, w]) => a * w)) / sum(good.map(([, w]) => w)), 1), n: v.length, s: v }; });
    /* _today_k：今天的收縮 k（同一天的變異 ÷ 不同天的變異），只算 full_clubs 裡 10 天以上、每天至少 2 桿好球的 */
    const today = {}; (K.full || C.full).forEach(c => { if (!(c in out)) return; const g = new Map(); clubs.get(c).forEach((x, i) => { const d = byday.get(c)[i]; if (x[0] >= out[c].med * 1.2 && !x[4] && x[1] >= out[c].med * C.MIS) { if (!g.has(d)) g.set(d, []); g.get(d).push(x[1]); } });
      const G = [...g.values()].filter(v => v.length >= 2); if (G.length < 10) return; const sw = sum(G.map(v => { const m = sum(v) / v.length; return sum(v.map(a => (a - m) ** 2)); })) / sum(G.map(v => v.length - 1));
      const ms = G.map(v => sum(v) / v.length), mm = sum(ms) / ms.length, nb = sum(G.map(v => v.length)) / G.length, tau = sum(ms.map(m => (m - mm) ** 2)) / (ms.length - 1) - sw / nb;
      today[c] = [tau > 0 ? pround(Math.min(30, Math.max(3, sw / tau)), 1) : 30, G.length, pround(Math.sqrt(sw), 1), pround(Math.sqrt(Math.max(tau, 0)), 1)]; });
    if (!pp.length) throw new Error("no putts");
    return { E, bunker, green: pround(sum(pp) / pp.length, 2), clubs: out, bag: BAG.filter(c => c in out), shots: rows.length, today, half, mishit: C.MIS }; };
  LOCAL.caddieModel = caddie_model;
  reg("caddie_model", caddie_model, D => Math.max(0, 1 - D.R.length));
})();
