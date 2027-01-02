/* 成績 → 場次 → 一場的明細裡的「回顧」（使用者 2026-12-19：這一場打壞了幾個、平常幾個，就知道壞在哪裡）。只有成績的場次頁（index.html）載入。三層：
   ① 一排四格＝四種失誤的次數（打壞、切不上、三推、罰桿；加起來＝場次卡片的「失誤 N」），每格下面小字「平常 N」＝這場以前同類型（同樣洞數）每場平均。
   ② 失誤照規律分組，每組一行，照次數排，最多五行（同一支桿＋同一種失誤一組；超過五組的併成「其他 N 次」）。
   ③ 細節收起來：點一組才出現洞號方塊（只寫數字），點洞號打開桿弟的那一洞。 */
const RVW = (() => {
  const api = { last: null };
  const MAXROW = 5, KINDS = ["打壞", "切不上", "三推", "罰桿"];
  const abOf = c => MYBAG.nm(String(c));
  const roundOf = (D, r) => D.R.find(x => x.date === r.date && x.course_short === r.short) || null;
  /* 四種失誤各幾次：[打壞, 切不上, 三推, 罰桿]；定義和場次卡片的「失誤 N」同一套（罰桿＝下水、OB 的那一桿） */
  const counts = r => { const c = [0, 0, 0, 0]; r.holes.forEach(x => { x[3].forEach(y => { if (y[5] === "mis") c[0]++; else if (y[5] === "chip") c[1]++; else if (y[5] === "pen") c[3]++; }); /* 記成績時只填了罰幾桿，不知道是哪一桿 */ if (!x[3].some(y => y[5] === "pen")) c[3] += x[7] || 0; if (x[4] != null && x[4] >= 3) c[2]++; }); return c; };
  /* 沒選球桿的幾桿（「＋」按一下就記好，球桿事後補）：不知道是哪一支，打壞、切不上都算不到。有這種桿的場次：這兩格不上色、也不拿去算別場的「平常」，清單最上面一行寫還有幾桿，點了到桿弟補 */
  const blanks = r => r.holes.reduce((a, x) => a + x[3].filter(y => !y[0] || y[0] === "?").length, 0), FEW = 2;
  /* 平常：這場以前、同類型同洞數、有擊球紀錄的每一場平均；沒有以前的場次回傳 null */
  const usual = (r, all) => { const P = (all || []).filter(x => x.site && x.cat === r.cat && x.n === r.n && x.date < r.date); if (!P.length) return null; const C = P.map(counts), B = P.map(blanks), u = [0, 1, 2, 3].map(k => { const v = C.filter((c, i) => k > 1 || B[i] <= FEW).map(c => c[k]); return v.length ? v.reduce((a, b) => a + b, 0) / v.length : null; }); return { u, n: P.length }; };
  const fmtU = v => v < 1 ? (Math.round(v * 10) / 10).toString() : String(Math.round(v));
  /* 失誤清單：[{ i（第幾洞，從 0）, hole（洞號）, kind（下水／OB／罰桿＝不知道哪一桿／打壞／切不上／三推）, club, d（碼）, steps }]，順序照洞、照桿 */
  const fails = (r, D) => { const R = D && roundOf(D, r), out = [];
    r.holes.forEach(([hole, par, , shots, putts, , , pen], i) => {
      shots.forEach(([c, d, , , hz, bad]) => { if (!bad) return; out.push({ i, hole, club: c, d, kind: bad === "pen" ? (hz === "OB" ? "OB" : "下水") : bad === "mis" ? "打壞" : "切不上" }); });
      if (!shots.some(y => y[5] === "pen")) for (let q = 0; q < (pen || 0); q++) out.push({ i, hole, kind: "罰桿" });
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
  const hrefOf = (r, D, i) => { const R = D && i != null && roundOf(D, r), hh = R && D.hole(R.round_id, i + 1); return "caddie.html#open=" + encodeURIComponent([r.date, r.short].concat(hh ? [hh.layout, hh.hole] : []).join("|")); };
  const draw = (r, p, all) => { const D = LOCAL.db(), box = h("div", "rv", p), F = fails(r, D), gs = groups(F, r), c = counts(r), U = usual(r, all), nb = blanks(r); api.last = { counts: c, usual: U && U.u, n: U && U.n };
    { const bars = h("div", "rvb", box);
      c.forEach((v, k) => { const row = h("div", "rvg", bars), has = !!U && U.u[k] != null, d = has && (k > 1 || nb <= FEW) ? v - U.u[k] : 0; h("b", "rz-n" + (d >= 1 ? " ls" : d <= -1 ? " sv" : ""), row, v); h("span", "rvl", row, KINDS[k]); h("small", "", row, has ? "平常 " + fmtU(U.u[k]) : "").hidden = !has; }); }
    if (gs.length || nb) { const sh = h("div", "rz-sheet rvs", box); if (nb) { const row = h("div", "rvq", sh), a = h("a", "rvr2", row), tx = h("span", "rvx2", a); a.href = hrefOf(r, D, r.holes.findIndex(x => x[3].some(y => !y[0] || y[0] === "?"))); h("b", "", tx, `還有 ${nb} 桿沒選球桿`); h("small", "", tx, "打壞、切不上沒算進去"); h("i", "", a, "›"); } if (gs.length) h("div", "rvh", sh, `失誤 ${F.length} 次`);
      gs.forEach(g => { const row = h("div", "rvq", sh), hd = h("button", "rvr2", row); hd.setAttribute("aria-expanded", "false"); const tx = h("span", "rvx2", hd); h("b", "", tx, g.title); if (g.sub) h("small", "", tx, g.sub); h("i", "", hd, "›");
        const det = h("div", "rvhs", row); det.hidden = true; g.holes.forEach(x => { const a = h("a", "rvc", det, String(x.hole)); a.setAttribute("aria-label", `第 ${x.hole} 洞`); a.href = hrefOf(r, D, x.i); });
        hd.addEventListener("click", () => { det.hidden = !det.hidden; hd.setAttribute("aria-expanded", String(!det.hidden)); row.classList.toggle("on", !det.hidden); }); }); }
    return box; };
  Object.assign(api, { draw, counts, usual, blanks, fmtU, KINDS, fails, groups, hrefOf });
  return api;
})();
