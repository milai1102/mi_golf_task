/* 成績 → 場次 → 一場的明細裡的「回顧」（使用者 2026-12-19：這一場打壞了幾個、平常幾個，就知道壞在哪裡）。只有成績的場次頁（index.html）載入。三層：
   ① 一句結論＋一排四格＝四種失誤的次數（打壞、切不上、三推、罰桿；加起來＝場次卡片的「失誤 N」），每格下面小字「平常 N」＝這場以前同類型（同樣洞數）每場平均。
   ② 失誤照規律分組，每組一行，照次數排，最多五行（同一支桿＋同一種失誤一組；超過五組的併成「其他 N 次」）。
   ③ 細節收起來：點一組才出現洞號方塊（只寫數字），點洞號打開桿弟的那一洞。 */
const RVW = (() => {
  const api = { last: null };
  const MAXROW = 5, KINDS = ["打壞", "切不上", "三推", "罰桿"];
  const abOf = c => { const AB = REPORT.abbr || {}; return AB[c] || String(c).replace(/^(\d)鐵$/, "$1i").replace(/^(\d\d)度$/, "$1°"); };
  const roundOf = (D, r) => D.R.find(x => x.date === r.date && x.course_short === r.short) || null;
  /* 四種失誤各幾次：[打壞, 切不上, 三推, 罰桿]；定義和場次卡片的「失誤 N」同一套（罰桿＝下水、OB 的那一桿） */
  const counts = r => { const c = [0, 0, 0, 0]; r.holes.forEach(x => { x[3].forEach(y => { if (y[5] === "mis") c[0]++; else if (y[5] === "chip") c[1]++; else if (y[5] === "pen") c[3]++; }); if (x[4] != null && x[4] >= 3) c[2]++; }); return c; };
  /* 平常：這場以前、同類型同洞數、有擊球紀錄的每一場平均；沒有以前的場次回傳 null */
  const usual = (r, all) => { const P = (all || []).filter(x => x.site && x.cat === r.cat && x.n === r.n && x.date < r.date); if (!P.length) return null; const u = [0, 0, 0, 0]; P.forEach(x => counts(x).forEach((v, k) => { u[k] += v / P.length; })); return { u, n: P.length }; };
  const fmtU = v => v < 1 ? (Math.round(v * 10) / 10).toString() : String(Math.round(v));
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
  /* 結論一句：失誤幾次、和平常比、多最多的是哪一類 */
  const verdict = (c, U, F, gs) => { const tot = F.length; if (!tot) return "這一場沒有失誤。"; if (!U) return `這場失誤 ${tot} 次，最多的是${gs[0].title.replace(/ \d+ 次$/, "")}。`;
    const ut = U.u.reduce((a, b) => a + b, 0), d = tot - ut, ex = c.map((v, i) => v - U.u[i]), k = ex.reduce((m, v, i, a) => v > a[m] ? i : m, 0);
    if (d >= 1) return `失誤 ${tot} 次，比平常多 ${Math.round(d)} 次，主要多在${KINDS[k]}（${c[k]} 次，平常 ${fmtU(U.u[k])} 次）。`;
    const head = Math.abs(d) < 1 ? `失誤 ${tot} 次，和平常差不多` : `失誤 ${tot} 次，比平常少 ${Math.round(-d)} 次`;
    if (ex[k] < 2) return head + "。";
    const dbl = U.u[k] > 0 && Math.abs(c[k] / U.u[k] - 2) < 0.1, shown = c[k] - (U.u[k] < 1 ? U.u[k] : Math.round(U.u[k]));
    return `${head}，但${KINDS[k]}多了${dbl ? "一倍" : " " + Math.round(shown) + " 次"}（${c[k]} 次，平常 ${fmtU(U.u[k])} 次）。`; };
  const hrefOf = (r, D, i) => { const R = D && i != null && roundOf(D, r), hh = R && D.hole(R.round_id, i + 1); return "caddie.html#open=" + encodeURIComponent([r.date, r.short].concat(hh ? [hh.layout, hh.hole] : []).join("|")); };
  const draw = (r, p, all) => { const D = LOCAL.db(), box = h("div", "rv", p), F = fails(r, D), gs = groups(F, r), c = counts(r), U = usual(r, all); api.last = { counts: c, usual: U && U.u, n: U && U.n };
    h("div", "rvsum", box, verdict(c, U, F, gs));
    { const bars = h("div", "rvb", box);
      c.forEach((v, k) => { const row = h("div", "rvg", bars), d = U ? v - U.u[k] : 0; h("span", "rvl", row, KINDS[k]); h("b", d >= 1 ? "ls" : d <= -1 ? "sv" : "", row, v); h("small", "", row, U ? "平常 " + fmtU(U.u[k]) : "\u00a0"); }); }
    if (gs.length) { h("div", "rvh", box, `失誤 ${F.length} 次`);
      gs.forEach(g => { const row = h("div", "rvq", box), hd = h("button", "rvr2", row); hd.setAttribute("aria-expanded", "false"); const tx = h("span", "rvx2", hd); h("b", "", tx, g.title); if (g.sub) h("small", "", tx, g.sub); h("i", "", hd, "›");
        const det = h("div", "rvhs", row); det.hidden = true; g.holes.forEach(x => { const a = h("a", "rvc", det, String(x.hole)); a.setAttribute("aria-label", `第 ${x.hole} 洞`); a.href = hrefOf(r, D, x.i); });
        hd.addEventListener("click", () => { det.hidden = !det.hidden; hd.setAttribute("aria-expanded", String(!det.hidden)); row.classList.toggle("on", !det.hidden); }); }); }
    return box; };
  Object.assign(api, { draw, counts, usual, fails, groups, hrefOf });
  return api;
})();
