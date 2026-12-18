DRAW.roundlist = (sec0, host) => {
  const sec = sec0;
  // 計分卡：一眼看出每一洞的結果。框的畫法照一般計分卡：圓圈 Birdie、單框 Bogey、雙框 Double、+3 以上塗滿；下面的點是推桿數
  const mark = dv => dv <= -2 ? "eagle" : dv === -1 ? "birdie" : dv === 0 ? "" : dv === 1 ? "bogey" : dv === 2 ? "dbl" : "blow";
  const nineLab = (a, b) => a === 1 && b === 9 ? "OUT" : a === 10 && b === 18 ? "IN" : `${a}–${b}`;
  const card = r => { const box = document.createElement("div"); box.className = "sc";
    for (let i = 0; i < r.holes.length; i += 9) { const part = r.holes.slice(i, i + 9), g = h("div", "scg", box), pad = cls => { for (let k = part.length; k < 9; k++) h("div", cls, g, ""); };
      const sum = f => part.reduce((a, x) => a + f(x), 0);
      part.forEach(x => h("div", "hn", g, x[0])); pad("hn"); h("div", "hn", g, r.parts && r.parts[i] ? r.parts[i] : r.holes.length > 9 ? (part[0] ? nineLab(part[0][0], part[part.length - 1][0]) : "") : "合計");
      part.forEach(x => h("div", "pr", g, x[1])); pad("pr"); h("div", "pr", g, sum(x => x[1]));
      part.forEach(x => { const c = h("div", "s", g); h("span", "m " + mark(x[6] - x[1]), c, x[6]); h("div", "dots" + (x[4] >= 3 ? " three" : ""), c, x[4] == null ? "" : "•".repeat(x[4])); }); pad("s");
      const t = h("div", "s", g); h("span", "m tot", t, sum(x => x[6])); h("div", "dots", t, part.every(x => x[4] != null) ? sum(x => x[4]) + " 推" : ""); }
    const lg = h("div", "sclg", box);
    [["birdie", "Birdie"], ["bogey", "Bogey"], ["dbl", "Double"], ["blow", "+3 以上"]].forEach(([c, t]) => { const sp = h("span", "", lg); h("i", "m " + c, sp, ""); sp.append(t); });
    h("span", "", lg, "• 推桿數"); { const sp = h("span", "", lg); h("b", "three", sp, "•••"); sp.append("三推以上"); }
    return box; };
  // 點開一場：計分卡在上，下面一排按鈕選要看的細節
  const detail = r => { const box = document.createElement("div"); h("div", "scname", box, r.course + (WIDE_R() ? "　" + r.date : "")); box.appendChild(card(r));
    if (!(typeof AV !== "undefined" && AV.on())) { const ro = h("a", "ropen", box, "在桿弟看這一場 ›"); ro.href = "caddie.html#open=" + encodeURIComponent(r.date + "|" + r.short); }
    const tabs = h("div", "tabs dtabs", box), panel = h("div", "panel", box); let open = null;
    const items = [["明細", p => p.appendChild(shotsTable(r))]];
    if (r.clubs && r.clubs.length) items.push(["距離", p => clubPanel(r, p)]);
    if (r.gps) { items.push(["開球", p => RMAP.drive(r, p)]); items.push(["揮桿圖", p => RMAP.map(r, p)]); }
    items.forEach(([label, fill]) => { const b = h("button", "fchip", tabs, label);
      b.addEventListener("click", () => { const was = open === label; open = was ? null : label; panel.replaceChildren(); [...tabs.children].forEach(c => c.classList.toggle("on", !was && c === b)); if (!was) fill(panel); }); });
    return box; };
  const clubPanel = (r, p) => { const tb = h("table", "ptab", p), hr = h("tr", "", tb); ["球桿", "這一場", "之前 " + REPORT.recent_n + " 場", "之前全部"].forEach(x => h("th", "", hr, x));
    const cell = (tr, v, strong) => { const td = h("td", strong ? "strong" : "", tr); if (!v) { td.textContent = "—"; return; } td.textContent = v[0]; const sm = h("span", "", td, " (" + v[1] + ")"); sm.style.cssText = "font-size:11px;font-weight:400;color:var(--muted)"; };
    r.clubs.forEach(([c, a, b, d]) => { const tr = h("tr", "", tb); h("td", "", tr, c); cell(tr, a, 1); cell(tr, b); cell(tr, d); });
    h("div", "cap", p, "常態距離（中位數，碼），括號是球數"); };
  const mistOf = hs => { const c = { pen: 0, mis: 0, chip: 0 }; hs.forEach(x => x[3].forEach(y => { if (y[5]) c[y[5]] = (c[y[5]] || 0) + 1; })); const p3 = hs.filter(x => x[4] != null && x[4] >= 3).length, ps = [["罰桿", c.pen], ["打壞", c.mis], ["切不上", c.chip], ["三推", p3]].filter(q => q[1]); return { n: c.pen + c.mis + c.chip + p3, txt: ps.map(q => q[0] + " " + q[1]).join("・") }; };
  const shotsTable = r => { const box = document.createElement("div"), tb = h("table", "rt", box), hh = h("tr", "", tb);
    ["洞", "Par", "碼", "擊球", "ON", "推", "桿", "±"].forEach(x => h("th", "", hh, x));
    const AB = REPORT.abbr || {}, ab = c => AB[c] || String(c).replace(/^(\d)鐵$/, "$1i").replace(/^(\d\d)度$/, "$1°");
    r.holes.forEach(([hole, par, yd, shots, putts, est, st, pen, on, miss], i) => { const tr = h("tr", "", tb);
      h("td", "", tr, hole); h("td", "", tr, par); h("td", "", tr, yd || ""); const td = h("td", "shots", tr);
      shots.forEach(([c, dd, sr, wc, hz, bad]) => { const b = h("span", "chip" + (bad ? " bad" : ""), td); h("b", "", b, ab(c)); if (hz) h("i", "hz" + (hz === "OB" ? " ob" : ""), b, hz); b.title = c; });
      if (pen && !shots.some(x => x[4])) { const b = h("span", "chip pen", td); h("b", "", b, "罰"); h("span", "", b, " " + pen); }
      for (let k = 0; k < (miss || 0); k++) { const b = h("span", "chip miss", td); h("b", "", b, "?"); b.title = "手錶沒記到"; }
      const dv = st - par; if (dv >= 3) tr.className = "blowrow"; h("td", "", tr, on == null ? "" : on); h("td", putts >= 3 ? "bad" : "", tr, putts == null ? "" : putts); h("span", "m mk " + (mark(dv) || "par"), h("td", "", tr), st);
      h("td", dv >= 3 ? "bad" : dv === 2 ? "dbl2" : dv <= 0 ? "good" : "", tr, dv > 0 ? "+" + dv : dv === 0 ? "E" : dv);
      if (r.holes.length > 9 && (i % 9 === 8 || i === r.holes.length - 1)) { const k = i - i % 9, part = r.holes.slice(k, i + 1), t2 = h("tr", "tot nine", tb), nm = h("td", "", t2, r.parts && r.parts[k] ? r.parts[k] : part[0] ? nineLab(part[0][0], part[part.length - 1][0]) : ""); nm.colSpan = 3; nm.style.textAlign = "left"; { const m = mistOf(part), mc = h("td", "shots", t2); if (m.n && r.site) h("b", "mist", mc, m.txt); }
        h("td", "", t2, part.every(x => x[8] != null) ? part.reduce((a, x) => a + x[8], 0) : ""); h("td", "", t2, part.every(x => x[4] != null) ? part.reduce((a, x) => a + x[4], 0) : ""); h("td", "", t2, part.reduce((a, x) => a + x[6], 0)); h("td", "", t2, ""); } });
    h("p", "note", box, "桿數的記號和上面的計分卡一樣：圓圈＝Birdie、黃框＝Bogey、紅雙框＝Double、紅底＝+3 以上（整列淡紅）；推桿紅字＝三推以上　紅框＝失誤：罰桿（下水、OB）、打壞（一號木不到常態七成；鐵桿、鐵木桿不到正常距離的九成）、切不上（切了還要再打一桿）；三推以上另外算　？＝沒記到的一桿　ON＝幾桿上果嶺　每一桿的距離看揮桿圖");
    return box; };
  const T = sec.targets || {}, full = r => r.cat === "full";
  const FLAT = 2, FULL = sec.data.filter(full), F5 = FULL.slice(0, 5), AVG5 = F5.length ? F5.reduce((a, r) => a + r.strokes, 0) / F5.length : null;
  const blowOf = r => r.holes.filter(x => x[6] - x[1] >= 3).length, threeOf = r => r.holes.filter(x => x[4] >= 3).length;
  const lvl = dv => dv <= -1 ? "b" : dv === 0 ? "p" : dv === 1 ? "g" : dv === 2 ? "d" : "x";
  const cardEl = r => { const c = document.createElement("div"); c.className = "rcard"; c.tabIndex = 0;
    const top = h("div", "rc1", c), L = h("div", "rttl", top); h("span", "rdate", L, (r.date.slice(0, 4) !== String(new Date().getFullYear()) ? r.date.slice(2, 4) + "/" : "") + r.date.slice(5).replace("-", "/")); h("span", "rname", L, r.short);
    [r.tag, r.n !== 18 ? r.n + " 洞" : ""].filter(Boolean).forEach(x => h("span", "rsub", L, x));
    const stat = (box, k, v, ok, ic) => { const d = h("div", "", box); if (ic && ic !== "dot") h("i", ic, d); h("span", ic === "dot" ? "p3" : "", d, k + " "); h("b", ok ? "ok" : "", d, v == null ? "—" : v); };
    const s2 = h("div", "rstk", top); stat(s2, "推桿", r.putts, full(r) && r.putts != null && r.putts <= T.putts);
    const R = h("div", "rtot", top); const dir = full(r) && AVG5 != null && Math.abs(r.strokes - AVG5) > FLAT ? (r.strokes < AVG5 ? "dn" : "up") : "";
    h("b", dir, R, r.strokes); h("i", dir, R, dir ? (dir === "dn" ? "▼" : "▲") : "");
    /* 一列九洞（使用者 2026-12-16：球友多半有點年紀，字要大；前九一列、後九一列，左邊寫是哪九洞、右邊是這九洞的桿數） */
    const nineOf = i => { const part = r.holes.slice(i, i + 9); return r.parts && r.parts[i] ? r.parts[i] : (part[0] ? nineLab(part[0][0], part[part.length - 1][0]) : ""); };
    for (let i0 = 0; i0 < r.holes.length; i0 += 9) { const part = r.holes.slice(i0, i0 + 9), sc = h("div", "rsc rsc9", c), many = r.holes.length > 9; { const lb = h("div", "lb", sc); h("u", "", lb, many ? nineOf(i0) : "\u00a0"); h("b", "", lb, "+"); }
      part.forEach(x => { const dv = x[6] - x[1], cell = h("div", "c", sc); h("u", "", cell, x[1]); h("b", lvl(dv) + (dv <= -2 ? " e2" : ""), cell, dv > 0 ? dv : dv === 0 ? "●" : "−" + (-dv)); h("i", x[4] >= 3 ? "t" : "", cell, x[4] == null ? "" : "•".repeat(Math.min(x[4], 4))); });
      for (let k = part.length; k < 9; k++) h("div", "c", sc); const tt = h("div", "tt", sc); h("u", "", tt, "\u00a0"); h("b", "", tt, many ? part.reduce((a, x) => a + x[6], 0) : ""); }
    const ft = h("div", "rsum", c), two = false, sub = () => {};
    h("span", "rs", ft);
    const mid = h("span", "mid", ft); { const nb = r.holes.filter(x => x[6] < x[1]).length; if (nb) { const d = h("div", "", mid); h("b", "bd", d, "★"); h("b", "", d, " " + nb); } } stat(mid, "Par", r.holes.filter(x => x[6] === x[1]).length, false, "pd"); stat(mid, "爆桿", blowOf(r), full(r) && blowOf(r) <= T.blow, "sq"); if (r.site) stat(mid, "失誤", mistOf(r.holes).n, false, "mx");
    if (two) sub(9); else h("span", "rs", ft);
    return c; };
  const WIDE = innerWidth >= 900; let sel = null;
  const head = h("div", "rhd", host), bar2 = h("div", "filters", host), wrap = h("div", WIDE ? "r2" : "r1", host), list = h("div", "rlist", wrap), pane = WIDE ? h("div", "rpane", wrap) : null;
  const draw = () => { list.replaceChildren(); if (pane) pane.replaceChildren();
    const rows = sec.data; let month = "";
    const pick = (r, c) => { if (WIDE) { list.querySelectorAll(".rcard.on").forEach(x => x.classList.remove("on")); c.classList.add("on"); sel = r; pane.replaceChildren(); pane.appendChild(detail(r)); pane.scrollTop = 0; return; }
      const nx = c.nextSibling, was = nx && nx.classList.contains("rdet"); const top0 = c.getBoundingClientRect().top;
      list.querySelectorAll(".rdet").forEach(d => d.remove()); list.querySelectorAll(".rcard.on").forEach(x => x.classList.remove("on"));
      if (!was) { const d = document.createElement("div"); d.className = "rdet"; const hd = h("div", "rdh", d); h("b", "", hd, r.short + "　" + r.date.slice(5).replace("-", "/") + "　" + r.strokes + " 桿"); h("span", "", hd, "收合 ▴"); hd.addEventListener("click", () => pick(r, c)); d.appendChild(detail(r)); c.after(d); c.classList.add("on"); }
      scrollBy(0, c.getBoundingClientRect().top - top0); };
    rows.forEach(r => { const m = r.date.slice(0, 7); if (m !== month) { month = m; h("div", "rmonth", list, m.slice(0, 4) + " 年 " + (+m.slice(5)) + " 月"); }
      const c = cardEl(r); list.appendChild(c); c.addEventListener("click", () => pick(r, c));
      [5, 10, 20].forEach(n => { if (FULL.length >= n && r === FULL[n - 1]) { const g = FULL.slice(0, n), e5 = h("div", "r5", list), sp = h("span", "", e5); sp.append("最近 " + n + " 場　平均 "); h("b", "", sp, (g.reduce((a, x) => a + x.strokes, 0) / n).toFixed(1)); sp.append("　最好 "); h("b", "", sp, Math.min(...g.map(x => x.strokes))); } });
      c.addEventListener("keydown", e => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); pick(r, c); } const dir = e.key === "ArrowDown" ? 1 : e.key === "ArrowUp" ? -1 : 0; if (!dir) return; e.preventDefault(); const cs = [...list.querySelectorAll(".rcard")], t2 = cs[cs.indexOf(c) + dir]; if (t2) { t2.focus(); if (WIDE) t2.click(); } }); });
    if (WIDE && rows.length) { const cs = [...list.querySelectorAll(".rcard")], i = Math.max(0, rows.indexOf(sel)); pick(rows[i], cs[i]); } };
  head.remove();
  /* 不再分「完整／小九洞／未完成」（使用者 2026-12-16：要不要再區分？那排膠囊和上面風格不一致）：全部照日期列，卡片上本來就寫「小九洞」「未完成」 */ bar2.remove();
  { const lg = h("div", "rlg", host); [["b", "Birdie", "−1"], ["p", "Par", "●"], ["g", "Bogey", "1"], ["d", "Double", "2"], ["x", "爆桿（+3 以上）", "3"]].forEach(([k, t, n]) => { const sp = h("span", "", lg); h("span", "k " + k, sp, n); sp.append(t); }); h("span", "", lg, "上面的小字是標準桿，＋ 那一列是超出標準桿幾桿　• 推桿數（紅色＝三推以上）"); if (AVG5 != null) { const s3 = h("span", "", lg); h("b", "dn", s3, "▼"); s3.append(" 比最近 " + F5.length + " 場平均少　"); h("b", "up", s3, "▲"); s3.append(" 多（差 " + FLAT + " 桿以內不標）"); } }
  draw();
};

