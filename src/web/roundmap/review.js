/* 成績 → 場次 → 一場的明細裡的「回顧」（使用者 2026-12-19：這一場輸在哪裡）。只有成績的場次頁（index.html）載入。三層：
   ① 最上面一句結論＋四條橫條：多花的桿數（每一桿的「打之前還要幾桿 − 打之後還要幾桿 − 1」加總成開球、攻果嶺、短切、推桿；表用桿弟同一套：自己的場次夠多（MIN_E）就用自己的，不然用一般球友的 REPORT.cc.cad.gen；有位置才算：每一桿都要有離旗桿的距離、桿數對得上）。
   ② 失誤照規律分組，每組一行，照次數排，最多五行（同一支桿＋同一種失誤一組；超過五組的併成「其他 N 次」）。筆數加總＝場次卡片的「失誤 N」。
   ③ 細節收起來：點一組才出現洞號，點洞號打開桿弟的那一洞。 */
const RVW = (() => {
  const api = { last: null };
  const YD = 1.09361, MIN_E = 10, NEAR = 50, MAXROW = 5, CATS = ["開球", "攻果嶺", "短切", "推桿"];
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
  /* 失誤清單：[{ i（第幾洞，從 0）, hole（洞號）, kind（下水／OB／打壞／切不上／三推）, club, d（碼）, steps }]，順序照洞、照桿 */
  const fails = (r, D) => { const R = D && roundOf(D, r), out = [];
    r.holes.forEach(([hole, par, , shots, putts], i) => {
      shots.forEach(([c, d, , , hz, bad]) => { if (!bad) return; out.push({ i, hole, club: c, d, kind: bad === "pen" ? (hz === "OB" ? "OB" : "下水") : bad === "mis" ? "打壞" : "切不上" }); });
      if (putts != null && putts >= 3) { const hh = R ? D.hole(R.round_id, i + 1) : null; out.push({ i, hole, kind: "三推", steps: hh && hh.first_putt_steps }); } });
    return out; };
  /* 分組：同一種失誤、同一支桿一行（下水、OB、三推不分桿）；照次數排，最多 MAXROW 行，其餘併成「其他」。每組 { title, sub, holes: [{ i, hole }], n } */
  const groups = (F, r) => { const usual = {}; (r.clubs || []).forEach(([c, , b, d]) => { const u = d || b; if (u) usual[c] = u[0]; }); const m = new Map();
    F.forEach(f => { const k = f.kind + "|" + (f.kind === "打壞" || f.kind === "切不上" ? f.club : ""); if (!m.has(k)) m.set(k, []); m.get(k).push(f); });
    const gs = [...m.values()].map(L => { const f0 = L[0], k = f0.kind, cl = f0.kind === "打壞" || f0.kind === "切不上" ? abOf(f0.club) : "", n = L.length, hs = [], seen = new Set(); L.forEach(f => { if (!seen.has(f.i)) { seen.add(f.i); hs.push({ i: f.i, hole: f.hole }); } }); let sub = "";
      if (k === "打壞") { const mean = L.reduce((a, f) => a + f.d, 0) / n; sub = (usual[f0.club] ? `平常 ${Math.round(usual[f0.club])} 碼，` : "") + `打壞平均 ${Math.round(mean)} 碼`; }
      else if (k === "切不上") { const c2 = hs.filter(x => L.filter(f => f.i === x.i).length >= 2).length; sub = c2 ? `有 ${c2} 洞連續兩次` : ""; }
      else if (k === "下水" || k === "OB") sub = L.map(f => `第 ${f.hole} 洞 ${abOf(f.club)}`).join("、");
      else if (k === "三推") { const st = L.map(f => f.steps).filter(Boolean); sub = st.length ? "第一推 " + st.map(x => x + " 步").join("、") : ""; }
      return { title: (cl ? cl + " " : "") + k + " " + n + " 次", sub, holes: hs, n, k }; });
    gs.sort((a, b) => b.n - a.n); if (gs.length <= MAXROW) return gs;
    const top = gs.slice(0, MAXROW - 1), rest = gs.slice(MAXROW - 1), hs = [], seen = new Set(); rest.forEach(g => g.holes.forEach(x => { if (!seen.has(x.i)) { seen.add(x.i); hs.push(x); } }));
    top.push({ title: "其他 " + rest.reduce((a, g) => a + g.n, 0) + " 次", sub: rest.map(g => g.title.replace(/ \d+ 次$/, "")).join("、"), holes: hs.sort((a, b) => a.i - b.i), n: rest.reduce((a, g) => a + g.n, 0), k: "其他" }); return top; };
  /* 結論一句：好的類別列出來、輸最多的一兩類寫出來 */
  const verdict = (S, F, gs) => { if (S) { const tot = S.strokes - S.exp, who = S.own ? "平常" : "一般球友", cs = S.cat.map((v, k) => ({ k, v })), good = cs.filter(x => x.v < -0.3).sort((a, b) => a.v - b.v), bad = cs.filter(x => x.v > 0.3).sort((a, b) => b.v - a.v).slice(0, 2), nm = L => L.map(x => CATS[x.k]).join("和");
      const head = Math.abs(tot) < 0.05 ? `這場和${who}差不多` : `這場比${who}${tot < 0 ? "少" : "多"} ${Math.abs(tot).toFixed(1)} 桿`;
      return head + "：" + (good.length ? nm(good) + "比" + who + "好" : "") + (good.length && bad.length ? "，" : "") + (bad.length ? "輸在" + bad.map(x => `${CATS[x.k]}（多 ${x.v.toFixed(1)} 桿）`).join("和") : "") + (!good.length && !bad.length ? "每一類都差不多" : "") + "。"; }
    return F.length ? `這場失誤 ${F.length} 次，最多的是${gs[0].title.replace(/ \d+ 次$/, "")}。` : "這一場沒有失誤。"; };
  const hrefOf = (r, D, i) => { const R = D && i != null && roundOf(D, r), hh = R && D.hole(R.round_id, i + 1); return "caddie.html#open=" + encodeURIComponent([r.date, r.short].concat(hh ? [hh.layout, hh.hole] : []).join("|")); };
  const draw = (r, p) => { const D = LOCAL.db(), box = h("div", "rv", p), F = fails(r, D), gs = groups(F, r), S = sg(r, D); api.last = S;
    h("div", "rvsum", box, verdict(S, F, gs));
    if (S) { const mx = Math.max(1, ...S.cat.map(Math.abs)), bars = h("div", "rvb", box);
      S.cat.forEach((v, k) => { const row = h("div", "rvg", bars), neg = v < 0; h("span", "rvl", row, CATS[k]); const tr = h("div", "rvk", row), fill = h("i", neg ? "sv" : "ls", tr); fill.style.width = Math.min(100, Math.abs(v) / mx * 100) / 2 + "%"; fill.style[neg ? "right" : "left"] = "50%";
        const tx = h("div", "rvv", row); h("b", neg ? "sv" : "ls", tx, Math.abs(v) < 0.05 ? "持平" : (neg ? "少 " : "多 ") + Math.abs(v).toFixed(1) + " 桿"); h("small", "", tx, `${S.n[k]} 桿`); });
      if (S.skip) h("div", "rvnote", box, `有 ${S.skip} 洞少記了桿或沒有位置，沒有算`); }
    if (gs.length) { h("div", "rvh", box, `失誤 ${F.length} 次`);
      gs.forEach(g => { const row = h("div", "rvq", box), hd = h("button", "rvr2", row); hd.setAttribute("aria-expanded", "false"); const tx = h("span", "rvx2", hd); h("b", "", tx, g.title); if (g.sub) h("small", "", tx, g.sub); h("i", "", hd, "›");
        const det = h("div", "rvhs", row); det.hidden = true; g.holes.forEach(x => { const a = h("a", "rvc", det, `第 ${x.hole} 洞`); a.href = hrefOf(r, D, x.i); });
        hd.addEventListener("click", () => { det.hidden = !det.hidden; hd.setAttribute("aria-expanded", String(!det.hidden)); row.classList.toggle("on", !det.hidden); }); }); }
    return box; };
  Object.assign(api, { draw, sg, fails, groups, hrefOf });
  return api;
})();
