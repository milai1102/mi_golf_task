DRAW.roundlist = (sec0, host) => {
  const sec = sec0;
  const nineLab = (a, b) => a === 1 && b === 9 ? "OUT" : a === 10 && b === 18 ? "IN" : `${a}–${b}`;
  /* 一場的內容：分段切換「回顧｜明細｜開球」＋內容。手機是這一場自己的一頁（標題列在最上面，切換列 sticky），「桿弟 ›」在切換列最右邊（獨立一顆鍵：去另一頁，不是切換內容）；電腦是右欄，右欄最上面另外寫日期和球場；兩邊同一個函式（使用者 2026-12-19：展開還是換一頁，換一頁功能選單就可以放到最上面） */
  const TABS = ["回顧", "明細", "開球"];
  const detail = (r, tab0, onTab) => { const row = h("div", "rsegrow"), seg = h("div", "rseg", row), go = h("a", "rgo", row, "桿弟 ›"), panel = h("div", "panel"), bs = {}; let cur = null;
    const items = { 回顧: p => RVW.draw(r, p, sec.data), 明細: p => p.appendChild(shotsTable(r)) }; if (r.gps) items["開球"] = p => RMAP.drive(r, p);
    const show = (label, user) => { cur = label; panel.replaceChildren(); Object.keys(bs).forEach(k => { bs[k].classList.toggle("on", k === label); bs[k].setAttribute("aria-selected", String(k === label)); }); items[label](panel); if (user && onTab) onTab(label); };
    TABS.filter(k => items[k]).forEach(k => { const b = h("button", "", seg, k); b.type = "button"; b.setAttribute("role", "tab"); bs[k] = b; b.addEventListener("click", () => { if (cur !== k) show(k, true); }); });
    go.href = RVW.hrefOf(r, null, null); show(items[tab0] ? tab0 : "回顧", false); return { row, panel, tab: () => cur }; };
  const mistOf = hs => { const c = { pen: 0, mis: 0, chip: 0 }; hs.forEach(x => x[3].forEach(y => { if (y[5]) c[y[5]] = (c[y[5]] || 0) + 1; })); const p3 = hs.filter(x => x[4] != null && x[4] >= 3).length, ps = [["罰桿", c.pen], ["打壞", c.mis], ["切不上", c.chip], ["三推", p3]].filter(q => q[1]); return { n: c.pen + c.mis + c.chip + p3, txt: ps.map(q => q[0] + " " + q[1]).join("・") }; };
  const shotsTable = r => { const box = document.createElement("div"), tb = h("table", "rt", box), hh = h("tr", "", tb);
    ["洞", "Par", "碼", "擊球", "ON", "推", "桿", "±"].forEach(x => h("th", "", hh, x));
    const AB = REPORT.abbr || {}, ab = c => AB[c] || String(c).replace(/^(\d)鐵$/, "$1i").replace(/^(\d\d)度$/, "$1°");
    r.holes.forEach(([hole, par, yd, shots, putts, est, st, pen, on, miss], i) => { const tr = h("tr", "", tb);
      h("td", "", tr, hole); h("td", "", tr, par); h("td", "", tr, yd || ""); const td = h("td", "shots", tr);
      shots.forEach(([c, dd, sr, wc, hz, bad]) => { const b = h("span", "chip" + (bad ? " bad" : ""), td); h("b", "", b, ab(c)); if (hz) h("i", "hz" + (hz === "OB" ? " ob" : ""), b, hz); b.title = c; });
      if (pen && !shots.some(x => x[4])) { const b = h("span", "chip pen", td); h("b", "", b, "罰"); h("span", "", b, " " + pen); }
      for (let k = 0; k < (miss || 0); k++) { const b = h("span", "chip miss", td); h("b", "", b, "?"); b.title = "手錶沒記到"; }
      const dv = st - par; if (dv >= 3) tr.className = "blowrow"; h("td", "", tr, on == null ? "" : on); h("td", putts >= 3 ? "bad" : "", tr, putts == null ? "" : putts); h("span", "m mk " + (SCM.mark(dv) || "par"), h("td", "", tr), st);
      h("td", dv >= 3 ? "bad" : dv === 2 ? "dbl2" : dv <= 0 ? "good" : "", tr, dv > 0 ? "+" + dv : dv === 0 ? "E" : dv);
      if (r.holes.length > 9 && (i % 9 === 8 || i === r.holes.length - 1)) { const k = i - i % 9, part = r.holes.slice(k, i + 1), t2 = h("tr", "tot nine", tb), nm = h("td", "", t2, r.parts && r.parts[k] ? r.parts[k] : part[0] ? nineLab(part[0][0], part[part.length - 1][0]) : ""); nm.colSpan = 3; nm.style.textAlign = "left"; { const m = mistOf(part), mc = h("td", "shots", t2); if (m.n && r.site) h("b", "mist", mc, m.txt); }
        h("td", "", t2, part.every(x => x[8] != null) ? part.reduce((a, x) => a + x[8], 0) : ""); h("td", "", t2, part.every(x => x[4] != null) ? part.reduce((a, x) => a + x[4], 0) : ""); h("td", "", t2, part.reduce((a, x) => a + x[6], 0)); h("td", "", t2, ""); } });
    return box; };
  const T = sec.targets || {}, full = r => r.cat === "full";
  const FLAT = 2, FULL = sec.data.filter(full), F5 = FULL.slice(0, 5), AVG5 = F5.length ? F5.reduce((a, r) => a + r.strokes, 0) / F5.length : null;
  const blowOf = r => r.holes.filter(x => x[6] - x[1] >= 3).length, threeOf = r => r.holes.filter(x => x[4] >= 3).length;
    const cardEl = (r, back) => { const c = document.createElement("div"); c.className = "rcard"; c.tabIndex = 0;
    const top = h("div", "rc1", c), L = h("div", "rttl", top); if (back) { const bk = h("button", "rcb", L, "‹"); bk.type = "button"; bk.setAttribute("aria-label", "回場次列表"); bk.addEventListener("click", e => { e.stopPropagation(); goBack(r); }); } h("span", "rdate", L, (r.date.slice(0, 4) !== String(new Date().getFullYear()) ? r.date.slice(2, 4) + "/" : "") + r.date.slice(5).replace("-", "/")); { const nm = h("span", "rname", L, r.short); if (r.area) h("span", "rarea", nm, " " + r.area); }
    [r.tag, r.n !== 18 ? r.n + " 洞" : ""].filter(Boolean).forEach(x => h("span", "rtag", L, x));
    const stat = (box, k, v, ok, ic) => { const d = h("div", "", box); if (ic && ic !== "dot") h("i", ic, d); h("span", ic === "dot" ? "p3" : "", d, k + " "); h("b", ok ? "ok" : "", d, v == null ? "—" : v); };
    const s2 = h("div", "rstk", top); stat(s2, "推桿", r.putts, full(r) && r.putts != null && r.putts <= T.putts);
    const R = h("div", "rtot", top); const dir = full(r) && AVG5 != null && Math.abs(r.strokes - AVG5) > FLAT ? (r.strokes < AVG5 ? "dn" : "up") : "";
    h("b", dir, R, r.strokes); h("i", dir, R, dir ? (dir === "dn" ? "▼" : "▲") : "");
    /* 一列九洞（使用者 2026-12-16：球友多半有點年紀，字要大；前九一列、後九一列，左邊寫是哪九洞、右邊是這九洞的桿數） */
    const nineOf = i => { const part = r.holes.slice(i, i + 9); return r.parts && r.parts[i] ? r.parts[i] : (part[0] ? nineLab(part[0][0], part[part.length - 1][0]) : ""); };
    for (let i0 = 0; i0 < r.holes.length; i0 += 9) { const part = r.holes.slice(i0, i0 + 9), many = r.holes.length > 9; if (many) h("div", "rnl", c, nineOf(i0)); const sc = h("div", "rsc rsc9", c);
      part.forEach(x => SCM.cell(sc, x[1], x[6], x[4]));
      for (let k = part.length; k < 9; k++) h("div", "c", sc); const tt = h("div", "tt", sc); h("u", "", tt, "\u00a0"); h("b", "", tt, many ? part.reduce((a, x) => a + x[6], 0) : ""); }
    const ft = h("div", "rsum", c), two = false, sub = () => {};
    h("span", "rs", ft);
    const mid = h("span", "mid", ft); { const nb = r.holes.filter(x => x[6] < x[1]).length; if (nb) { const d = h("div", "", mid); h("b", "bd", d, "★"); h("b", "", d, " " + nb); } } stat(mid, "Par", r.holes.filter(x => x[6] === x[1]).length, false, "pd"); stat(mid, "爆桿", blowOf(r), full(r) && blowOf(r) <= T.blow, "sq"); if (r.site) stat(mid, "失誤", mistOf(r.holes).n, false, "mx");
    if (two) sub(9); else h("span", "rs", ft);
    return c; };
  const WIDE = innerWidth >= 900; let sel = null, tabNow = "回顧", pageEl = null;
  const head = h("div", "rhd", host), bar2 = h("div", "filters", host), fbar = h("div", "rfilt", host), wrap = h("div", WIDE ? "r2" : "r1", host), list = h("div", "rlist", wrap), pane = WIDE ? h("div", "rpane", wrap) : null;
  const keyOf = (r, tab) => "#r=" + encodeURIComponent([r.date, r.short].concat(tab && tab !== "回顧" ? [tab] : []).join("|"));
  const fromHash = () => { let m = /^#r=(.+)$/.exec(location.hash); if (!m) return null; let a; try { a = decodeURIComponent(m[1]).split("|"); } catch (e) { return null; } const r = sec.data.find(x => x.date === a[0] && x.short === a[1]); return r ? { r, tab: a[2] || "回顧" } : null; };
  /* 只看一座球場（成績→球場收集的「看成績 ›」帶 #c=簡稱）：列表最上面一行「只看揚昇 ✕」，點 ✕ 取消 */
  let filt = null; { const m = /^#c=(.+)$/.exec(location.hash); if (m) { try { filt = decodeURIComponent(m[1]); } catch (e) {} } }
  const rowsNow = () => filt ? sec.data.filter(r => r.short === filt) : sec.data;
  const cardOf = r => [...list.querySelectorAll(".rcard")][rowsNow().indexOf(r)];
  const sel0 = () => pageEl && pageEl.__r;
  const closePage = () => { if (pageEl) pageEl.remove(); pageEl = null; document.body.classList.remove("rpg"); };
  /* 手機：換到這一場自己的一頁（網址 #r=日期|球場簡稱[|頁籤]，用 pushState：返回、從左邊滑回來都回到列表） */
  const goBack = r => { if (history.state && history.state.rp) history.back(); else { history.replaceState(null, "", location.pathname + location.search); closePage(); const c = cardOf(r); if (c) c.scrollIntoView({ block: "center" }); } };
  const titleBar = r => { const top = h("div", "rpt rpt2"), ti = h("div", "rpti", top); h("span", "d", ti, r.date.slice(5).replace("-", "/")); { const nm = h("span", "n", ti, r.short); if (r.area) h("span", "rarea", nm, " " + r.area); } return top; };
  const sheet = r => { const c = cardEl(r, true); c.classList.add("rpc"); c.removeAttribute("tabindex"); return c; };
  const showPage = (r, tab) => { closePage(); document.body.classList.add("rpg"); const pg = pageEl = h("div", "rpage", host), c = sheet(r);
    const d = detail(r, tab, t => { const stuck = d.row.getBoundingClientRect().top <= (parseFloat(getComputedStyle(document.body).getPropertyValue("--tabh")) || 0) + 1; history.replaceState(history.state, "", keyOf(r, t));
      if (stuck) scrollTo(0, c.getBoundingClientRect().bottom + scrollY + (parseFloat(getComputedStyle(c).marginBottom) || 0) - (parseFloat(getComputedStyle(document.body).getPropertyValue("--tabh")) || 0)); });
    pg.__r = r; pg.append(c, d.row, d.panel); };
  const avOnNow = () => { try { return typeof AV !== "undefined" && AV.on(); } catch (e) { return false; } };
  const draw = () => { list.replaceChildren(); if (pane) pane.replaceChildren(); fbar.replaceChildren(); fbar.hidden = !filt;
    if (filt) { h("span", "", fbar, "只看 " + filt); const x = h("button", "", fbar, "✕"); x.type = "button"; x.setAttribute("aria-label", "取消只看這座球場"); x.addEventListener("click", () => { filt = null; if (/^#c=/.test(location.hash)) history.replaceState(null, "", location.pathname + location.search); draw(); }); if (!rowsNow().length) h("div", "lneed", list, "這座球場還沒有場次"); }
    const rows = rowsNow(); let month = "";
    const pick = (r, c) => { if (WIDE) { list.querySelectorAll(".rcard.on").forEach(x => x.classList.remove("on")); c.classList.add("on"); sel = r; pane.replaceChildren(); const d = detail(r, tabNow, t => { tabNow = t; history.replaceState(null, "", keyOf(r, t)); }); pane.append(titleBar(r), d.row, d.panel); history.replaceState(null, "", keyOf(r, tabNow)); pane.scrollTop = 0; return; }
      history.replaceState({ y: scrollY }, "", location.pathname + location.search); history.pushState({ rp: 1 }, "", keyOf(r)); showPage(r, "回顧"); scrollTo(0, 0); };
    let grp = null; const rowEl = r => { const c = document.createElement("div"); c.className = "rcard rrow"; c.tabIndex = 0; const dv = r.holes.length === 18 ? r.holes.reduce((a, x) => a + x[6] - x[1], 0) : null;
      h("span", "rdate", c, r.date.slice(5).replace("-", "/")); const nm = h("span", "rname", c, r.short); if (r.area) h("span", "rarea", nm, " " + r.area); const sb = [r.tag, r.n !== 18 ? r.n + " 洞" : ""].filter(Boolean).join("・"); if (sb) h("span", "rtag", c, sb);
      if (dv != null && r.cat === "full") h("span", "rdv", c, dv > 0 ? "+" + dv : dv === 0 ? "E" : String(dv)); h("b", "rtt", c, r.strokes); return c; };
    rows.forEach((r, ri) => { const m = r.date.slice(0, 7); if (m !== month) { grp = null; const first = !month; month = m; const mh = h("div", "rmonth", list, m.slice(0, 4) + " 年 " + (+m.slice(5)) + " 月"); if (first && !avOnNow() && typeof RADD !== "undefined" && RADD.ready()) { const bt = h("button", "radd", mh, "＋ 補記"); bt.type = "button"; bt.setAttribute("aria-label", "補記一場"); bt.addEventListener("click", () => RADD.open(sec.data)); } }
      const c = ri >= 10 ? rowEl(r) : cardEl(r); if (ri >= 10) { if (!grp) grp = h("div", "rgrp", list); grp.appendChild(c); } else list.appendChild(c); c.addEventListener("click", () => pick(r, c));
      [5, 10, 20].forEach(n => { if (!filt && FULL.length >= n && r === FULL[n - 1]) { const g = FULL.slice(0, n), e5 = h("div", "r5", list), sp = h("span", "", e5); sp.append("最近 " + n + " 場　平均 "); h("b", "", sp, (g.reduce((a, x) => a + x.strokes, 0) / n).toFixed(1)); sp.append("　最好 "); h("b", "", sp, Math.min(...g.map(x => x.strokes))); } });
      c.addEventListener("keydown", e => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); pick(r, c); } const dir = e.key === "ArrowDown" ? 1 : e.key === "ArrowUp" ? -1 : 0; if (!dir) return; e.preventDefault(); const cs = [...list.querySelectorAll(".rcard")], t2 = cs[cs.indexOf(c) + dir]; if (t2) { t2.focus(); if (WIDE) t2.click(); } }); });
    if (WIDE && rows.length) { const hs = fromHash(), cs = [...list.querySelectorAll(".rcard")], i = Math.max(0, rows.indexOf(hs ? hs.r : sel)); if (hs) tabNow = hs.tab; pick(rows[i], cs[i]); }
    else if (!WIDE) { const hs = fromHash(); if (hs) showPage(hs.r, hs.tab); else closePage(); } };
  if (window.__rlpop) removeEventListener("popstate", window.__rlpop);
  if (!WIDE) { try { history.scrollRestoration = "manual"; } catch (e) {} window.__rlpop = () => { const hs = fromHash(); if (hs) { showPage(hs.r, hs.tab); scrollTo(0, 0); } else { closePage(); const y = (history.state && history.state.y) || 0; scrollTo(0, y); requestAnimationFrame(() => scrollTo(0, y)); } }; addEventListener("popstate", window.__rlpop); }
  { const sw = document.querySelector(".rsub a.on"); if (sw && !WIDE) sw.addEventListener("click", e => { if (pageEl) { e.preventDefault(); goBack(sel0()); } }); }
  head.remove();
  /* 不再分「完整／小九洞／未完成」（使用者 2026-12-16：要不要再區分？那排膠囊和上面風格不一致）：全部照日期列，卡片上本來就寫「小九洞」「未完成」 */ bar2.remove();
  { const lg = h("div", "rlg", host); if (AVG5 != null) { const s3 = h("span", "", lg); h("b", "dn", s3, "▼"); s3.append(" 比最近 " + F5.length + " 場平均少　"); h("b", "up", s3, "▲"); s3.append(" 多（差 " + FLAT + " 桿以內不標）"); } }
  draw();
};

