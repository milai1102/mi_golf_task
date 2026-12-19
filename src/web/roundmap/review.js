/* 成績 → 場次 → 一場的明細裡的「回顧」（使用者 2026-12-19：這一場輸在哪裡）。只有成績的場次頁（index.html）載入。由上到下三塊：
   ① 失誤清單：四類（罰桿、打壞、切不上、三推以上）每一筆一行，點一行打開桿弟的那一洞。筆數和場次卡片的「失誤 N」同一個數字（卡片用的 mistOf 和這裡都看 r.holes 每一桿的 bad 欄和每洞的推桿數）。
   ② 多花的桿數：每一桿的「打之前還要幾桿 − 打之後還要幾桿 − 1」加總成四類（開球、攻果嶺、短切、推桿）；表用桿弟同一套：自己的場次夠多（MIN_E）就用自己的，不然用一般球友的（REPORT.cc.cad.gen）。
      有位置才算：每一桿都要有離旗桿的距離、桿數對得上（少記了桿的洞不算）。
   ③ 各桿距離和平常比：只列這一場至少 2 球、和平常（之前全部）差 10% 以上的桿。 */
const RVW = (() => {
  const api = { last: null };
  const YD = 1.09361, MIN_E = 10, NEAR = 50, DIFF = 0.1, MIN_BALLS = 2, CATS = ["開球", "攻果嶺", "短切", "推桿"];
  const abOf = c => { const AB = REPORT.abbr || {}; return AB[c] || String(c).replace(/^(\d)鐵$/, "$1i").replace(/^(\d\d)度$/, "$1°"); };
  const interp = (t, d) => { if (d <= t[0][0]) return t[0][1]; if (d >= t[t.length - 1][0]) return t[t.length - 1][1]; for (let i = 0; i + 1 < t.length; i++) { const a = t[i], b = t[i + 1]; if (a[0] <= d && d <= b[0]) return a[1] + (b[1] - a[1]) * (d - a[0]) / (b[0] - a[0]); } return t[0][1]; };
  const cache = new WeakMap();
  const tables = D => { if (cache.has(D)) return cache.get(D); const K = (REPORT.cc && REPORT.cc.cad) || {}, g = K.gen || {}; let T = { E: g.E, bunker: g.bunker, green: g.green, own: false };
    try { if (LOCAL.nRounds(D) >= MIN_E) { const m = LOCAL.caddieModel(D, {}); if ("FRT".split("").every(x => m.E[x] && m.E[x].length)) T = { E: m.E, bunker: m.bunker, green: m.green, own: true }; } } catch (e) {}
    cache.set(D, T); return T; };
  const eOf = (T, lie, ds) => lie === "G" ? T.green : lie === "B" ? interp(T.E.R, ds) + T.bunker : interp(T.E[lie] || T.E.R, ds);
  const lieOf = x => ((REPORT.cc && REPORT.cc.cad && REPORT.cc.cad.lie) || {})[x] || "R";
  const roundOf = (D, r) => D.R.find(x => x.date === r.date && x.course_short === r.short) || null;
  /* 多花的桿數：回傳 { cat: [四類多花的桿], n: [四類的桿數], used, skip, strokes, exp, own } 或 null */
  const sg = (r, D) => { const R = D && roundOf(D, r); if (!R || !REPORT.cc || !REPORT.cc.cad || !REPORT.cc.cad.gen) return null;
    const T = tables(D), o = { cat: [0, 0, 0, 0], n: [0, 0, 0, 0], used: 0, skip: 0, strokes: 0, exp: 0, own: T.own, green: T.green };
    D.H.filter(h => h.round_id === R.round_id).sort((a, b) => a.seq - b.seq).forEach(h => { if (h.strokes == null) return;
      const ss = D.shots(R.round_id, h.seq).filter(s => s.shot_type !== "PUTT").sort((a, b) => a.shot_no - b.shot_no), pen = h.penalties || 0;
      if (!ss.length || h.putts == null || h.unrecorded || !ss.every(s => s.to_pin_start_m != null) || ss.length + pen + h.putts !== h.strokes || (pen && !ss.some(s => s.hazard))) { o.skip++; return; }
      const E = s => eOf(T, lieOf(s.start_lie), s.to_pin_start_m * YD), hz = ss.findIndex(s => s.hazard);
      ss.forEach((s, k) => { const before = E(s), after = k + 1 < ss.length ? E(ss[k + 1]) : h.putts > 0 ? T.green : 0, c = k === 0 && h.par >= 4 ? 0 : s.to_pin_start_m * YD <= NEAR ? 2 : 1;
        o.cat[c] += 1 + (k === hz ? pen : 0) + after - before; o.n[c]++; if (k === 0) o.exp += before; });
      if (h.putts > 0) { o.cat[3] += h.putts - T.green; o.n[3] += h.putts; }
      o.used++; o.strokes += h.strokes; });
    return o.used >= 3 ? o : null; };
  /* 失誤清單：[{ i（第幾洞，從 0）, hole（洞號）, tag, text }]，順序照洞、照桿 */
  const fails = (r, D) => { const R = D && roundOf(D, r), usual = {}; (r.clubs || []).forEach(([c, , b, d]) => { const u = d || b; if (u) usual[c] = u[0]; }); const out = [];
    r.holes.forEach(([hole, par, , shots, putts, , , , , ], i) => {
      shots.forEach(([c, d, , , hz, bad], k) => { if (!bad) return; const pre = k === 0 ? "開球" : `第 ${k + 1} 桿`, cl = abOf(c);
        if (bad === "pen") out.push({ i, hole, tag: "罰桿", text: `${pre} ${cl} ${hz === "OB" ? "OB" : "下水"}` });
        else if (bad === "mis") out.push({ i, hole, tag: "打壞", text: `${cl} 只打 ${Math.round(d)} 碼` + (usual[c] ? `（平常 ${Math.round(usual[c])} 碼）` : "") });
        else if (bad === "chip") out.push({ i, hole, tag: "切不上", text: `第 ${k + 1} 桿 ${cl} 切不上，還要再打一桿` }); });
      if (putts != null && putts >= 3) { const hh = R ? D.hole(R.round_id, i + 1) : null, st = hh && hh.first_putt_steps; out.push({ i, hole, tag: "三推", text: (["", "", "", "三推", "四推", "五推"][putts] || putts + " 推") + (st ? `（第一推 ${st} 步）` : "") }); } });
    return out; };
  const hrefOf = (r, D, i) => { const R = D && i != null && roundOf(D, r), hh = R && D.hole(R.round_id, i + 1); return "caddie.html#open=" + encodeURIComponent([r.date, r.short].concat(hh ? [hh.layout, hh.hole] : []).join("|")); };
  /* 各桿距離和平常比：[{ c, today, usual, n }]（差 10% 以上、這場至少 2 球） */
  const clubs = r => (r.clubs || []).map(([c, a, b, d]) => ({ c, a, u: d || b })).filter(x => x.a && x.u && x.a[1] >= MIN_BALLS && Math.abs(x.a[0] - x.u[0]) / x.u[0] >= DIFF).map(x => ({ c: x.c, today: x.a[0], usual: x.u[0], n: x.a[1] }));

  const draw = (r, p) => { const D = LOCAL.db(), box = h("div", "rv", p);
    const F = fails(r, D); h("div", "rvh", box, `失誤 ${F.length}`);
    if (!F.length) h("div", "rvnone", box, "這一場沒有失誤");
    F.forEach(f => { const a = h("a", "rvr", box); a.href = hrefOf(r, D, f.i); h("span", "rvt t" + CATS_TAG.indexOf(f.tag), a, f.tag); h("b", "", a, `第 ${f.hole} 洞`); h("span", "rvx", a, f.text); h("i", "", a, "›"); });
    const S = sg(r, D); api.last = S;
    if (S) { const tot = S.strokes - S.exp, who = S.own ? (typeof AV !== "undefined" && AV.on() ? "作者" : "你") + "的平均" : "一般球友"; h("div", "rvh", box, `多花的桿數（和${who}比，這場${tot < 0 ? "少" : "多"} ${Math.abs(tot).toFixed(1)} 桿）`); const mx = Math.max(1, ...S.cat.map(Math.abs)), bars = h("div", "rvb", box);
      S.cat.forEach((v, k) => { const row = h("div", "rvg", bars), neg = v < 0; h("span", "rvl", row, CATS[k]); const tr = h("div", "rvk", row), fill = h("i", neg ? "sv" : "ls", tr); fill.style.width = Math.min(100, Math.abs(v) / mx * 100) / 2 + "%"; fill.style[neg ? "right" : "left"] = "50%";
        const tx = h("div", "rvv", row); h("b", neg ? "sv" : "ls", tx, Math.abs(v) < 0.05 ? "持平" : (neg ? "少 " : "多 ") + Math.abs(v).toFixed(1) + " 桿"); h("small", "", tx, `${S.n[k]} 桿`); });
      if (S.skip) h("div", "rvnote", box, `有 ${S.skip} 洞少記了桿或沒有位置，沒有算`); }
    const C = clubs(r); if (r.clubs && r.clubs.length) { h("div", "rvh", box, "各桿距離和平常比"); if (!C.length) h("div", "rvnone", box, "各桿距離和平常差不多");
      C.forEach(x => { const d = Math.round(x.today - x.usual), row = h("div", "rvd", box); h("b", "", row, abOf(x.c)); h("span", "", row, `今天 ${Math.round(x.today)} 碼，平常 ${Math.round(x.usual)} 碼（${d < 0 ? "少" : "多"} ${Math.abs(d)} 碼，${x.n} 球）`); }); }
    return box; };
  const CATS_TAG = ["罰桿", "打壞", "切不上", "三推"];
  Object.assign(api, { draw, sg, fails, clubs, hrefOf });
  return api;
})();
