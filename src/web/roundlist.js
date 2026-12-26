DRAW.roundlist = (sec0, host) => {
  const sec = sec0;
  const WIDE = innerWidth >= 900, nineLab = (a, b) => a === 1 && b === 9 ? "OUT" : a === 10 && b === 18 ? "IN" : `${a}–${b}`;
  /* 這一場分成哪幾個九洞（2026-12-23：漏記第 5 洞的場次，後九第一洞補進前九，兩個九洞的桿數都錯）：看每一洞自己屬於哪一區、前九還是後九，不是數到第九個就換。
     回傳 [{ ix: 這九洞在 r.holes 的索引、cells: 九格（漏記的是 -1）、name }] */
  const ninesOf = r => { const G = {}; ((r.gps || {}).holes || []).forEach(x => { G[x.n] = x.cid; }); const out = []; let cur = null, last = 0; const both = {}, keyOf = i => (r.parts && r.parts[i]) || G[i + 1] || ""; r.holes.forEach((x, i) => { const k = keyOf(i); both[k] = (both[k] || 0) | (x[0] > 9 ? 2 : 1); });
    r.holes.forEach((x, i) => { const k = keyOf(i), half = x[0] > 9 ? 1 : 0; if (!cur || cur.k !== k || cur.half !== half || x[0] <= last) { cur = { k, half, ix: [], cells: new Array(9).fill(-1) }; out.push(cur); } cur.ix.push(i); cur.cells[(x[0] - 1) % 9] = i; last = x[0]; });
    out.forEach(o => { const a = r.holes[o.ix[0]][0], b = r.holes[o.ix[o.ix.length - 1]][0]; o.name = r.parts && r.parts[o.ix[0]] ? r.parts[o.ix[0]] : both[o.k] === 3 ? (o.half ? "IN" : "OUT") : nineLab(a, b); }); return out; };
  /* 一場的內容：一排膠囊鍵「回顧｜明細｜開球」＋內容，「桿弟 ›」在最右邊（獨立一顆：去另一頁，不是切換內容）。手機是插在被點的卡片正下面（卡片不動，使用者 2026-12-20：翻場次時前後連得起來），電腦是右欄；兩邊同一個函式 */
  const TABS = ["回顧", "明細", "開球"], DEF = () => "回顧";
  const detail = (r, tab0, onTab) => { const row = h("div", "rsegrow"), seg = h("div", "rseg", row), go = h("a", "rgo", row, "桿弟 ›"), panel = h("div", "panel"), bs = {}; let cur = null;
    const items = {}; items["回顧"] = p => RVW.draw(r, p, sec.data); items["明細"] = p => p.appendChild(shotsTable(r)); if (r.gps) items["開球"] = p => RMAP.drive(r, p, sec.data);
    const show = (label, user) => { cur = label; panel.replaceChildren(); Object.keys(bs).forEach(k => { bs[k].classList.toggle("on", k === label); bs[k].setAttribute("aria-selected", String(k === label)); }); items[label](panel); if (user && onTab) onTab(label); };
    TABS.filter(k => items[k]).forEach(k => { const b = h("button", "", seg, k); b.type = "button"; b.setAttribute("role", "tab"); bs[k] = b; b.addEventListener("click", () => { if (cur !== k) show(k, true); }); });
    go.href = RVW.hrefOf(r, null, null); RMAP.warm(r); show(items[tab0] ? tab0 : DEF(), false); return { row, panel, tab: () => cur }; };
  const mistOf = hs => { const c = { pen: 0, mis: 0, chip: 0 }; hs.forEach(x => x[3].forEach(y => { if (y[5]) c[y[5]] = (c[y[5]] || 0) + 1; })); const p3 = hs.filter(x => x[4] != null && x[4] >= 3).length, ps = [["罰桿", c.pen], ["打壞", c.mis], ["切不上", c.chip], ["三推", p3]].filter(q => q[1]); return { n: c.pen + c.mis + c.chip + p3, txt: ps.map(q => q[0] + " " + q[1]).join("・") }; };
  const shotsTable = r => { const box = document.createElement("div"), tb = h("table", "rt", box), hh = h("tr", "", tb);
    ["洞", "Par", "碼", "擊球", "ON", "推", "桿", "±"].forEach(x => h("th", "", hh, x));
    const AB = REPORT.abbr || {}, ab = c => AB[c] || String(c).replace(/^(\d)鐵$/, "$1i").replace(/^(\d\d)度$/, "$1°");
    const NN = ninesOf(r); r.holes.forEach(([hole, par, yd, shots, putts, est, st, pen, on, miss], i) => { const tr = h("tr", "", tb);
      h("td", "", tr, hole); h("td", "", tr, par); h("td", "", tr, yd || ""); const td = h("td", "shots", tr);
      shots.forEach(([c, dd, sr, wc, hz, bad]) => { const b = h("span", "chip" + (bad ? " bad" : ""), td); h("b", "", b, ab(c)); if (hz) h("i", "hz" + (hz === "OB" ? " ob" : ""), b, hz); b.title = c; });
      if (pen && !shots.some(x => x[4])) { const b = h("span", "chip pen", td); h("b", "", b, "罰"); h("span", "", b, " " + pen); }
      for (let k = 0; k < (miss || 0); k++) { const b = h("span", "chip miss", td); h("b", "", b, "?"); b.title = "手錶沒記到"; }
      const dv = st - par; if (dv >= 3) tr.className = "blowrow"; h("td", "", tr, on == null ? "" : on); h("td", putts >= 3 ? "bad" : "", tr, putts == null ? "" : putts); h("span", "m mk " + (SCM.mark(dv) || "par"), h("td", "", tr), st);
      h("td", dv >= 3 ? "bad" : dv === 2 ? "dbl2" : dv <= 0 ? "good" : "", tr, dv > 0 ? "+" + dv : dv === 0 ? "E" : dv);
      const N9 = NN.length > 1 && NN.find(o => o.ix[o.ix.length - 1] === i); if (N9) { const part = N9.ix.map(q => r.holes[q]), t2 = h("tr", "tot nine", tb), nm = h("td", "", t2, N9.name); nm.colSpan = 3; nm.style.textAlign = "left"; { const m = mistOf(part), mc = h("td", "shots", t2); if (m.n && r.site) h("b", "mist", mc, m.txt); }
        h("td", "", t2, part.every(x => x[8] != null) ? part.reduce((a, x) => a + x[8], 0) : ""); h("td", "", t2, part.every(x => x[4] != null) ? part.reduce((a, x) => a + x[4], 0) : ""); h("td", "", t2, part.reduce((a, x) => a + x[6], 0)); h("td", "", t2, ""); } });
    return box; };
  const T = sec.targets || {}, full = r => r.cat === "full";
  const FLAT = 2, FULL = sec.data.filter(full), F5 = FULL.slice(0, 5), AVG5 = F5.length ? F5.reduce((a, r) => a + r.strokes, 0) / F5.length : null;
  const blowOf = r => r.holes.filter(x => x[6] - x[1] >= 3).length, threeOf = r => r.holes.filter(x => x[4] >= 3).length;
    const cardEl = r => { const c = document.createElement("div"); c.className = "rcard"; c.tabIndex = 0;
    const top = h("div", "rc1", c), L = h("div", "rttl", top); h("span", "rdate", L, (r.date.slice(0, 4) !== String(new Date().getFullYear()) ? r.date.slice(2, 4) + "/" : "") + r.date.slice(5).replace("-", "/")); { const nm = h("span", "rname", L, r.short); if (r.area) h("span", "rarea", nm, " " + r.area); }
    [...new Set([r.cat === "partial" && r.tag === "未完成" ? "" : r.tag, r.n !== 18 ? r.n + " 洞" : ""])].filter(Boolean).forEach(x => h("span", "rtag", L, x));
    const stat = (box, k, v, ok, ic) => { const d = h("div", "", box); if (ic && ic !== "dot") h("i", ic, d); h("span", ic === "dot" ? "p3" : "", d, k + " "); h("b", ok ? "ok" : "", d, v == null ? "—" : v); };
    const R = h("div", "rtot", top); const dir = full(r) && AVG5 != null && Math.abs(r.strokes - AVG5) > FLAT ? (r.strokes < AVG5 ? "dn" : "up") : "";
    h("b", dir, R, r.strokes); h("i", dir, R, dir ? (dir === "dn" ? "▼" : "▲") : "");
    /* 一列九洞（使用者 2026-12-16：球友多半有點年紀，字要大；前九一列、後九一列，左邊寫是哪九洞、右邊是這九洞的桿數） */
    const NN = ninesOf(r), many = NN.length > 1; NN.forEach(o => { if (many) h("div", "rnl", c, o.name); const sc = h("div", "rsc rsc9", c), end = Math.max(...o.cells.map((q, k) => q >= 0 ? k : -1));
      o.cells.forEach((q, k) => { if (q >= 0) { const x = r.holes[q]; SCM.cell(sc, x[1], x[6], x[4]); } else { const e = h("div", "c", sc); if (k < end) { h("u", "", e, "\u00a0"); h("span", "m na", e, "–"); } } });
      const tt = h("div", "tt", sc); h("u", "", tt, "\u00a0"); h("b", "", tt, many ? o.ix.reduce((a, q) => a + r.holes[q][6], 0) : ""); });
    const ft = h("div", "rsum", c), two = false, sub = () => {};
    h("span", "rs", ft);
    const mid = h("span", "mid", ft); { const nb = r.holes.filter(x => x[6] < x[1]).length; if (nb) { const d = h("div", "", mid); h("b", "bd", d, "★"); h("b", "", d, " " + nb); } } stat(mid, "Par", r.holes.filter(x => x[6] === x[1]).length, false, "pd"); stat(mid, "爆桿", blowOf(r), full(r) && blowOf(r) <= T.blow, "sq"); if (r.site) stat(mid, "失誤", mistOf(r.holes).n, false, "mx"); if (r.putts != null) stat(mid, "推桿", r.putts, full(r) && r.putts <= T.putts);
    /* 直接進桿弟那一場（使用者 2026-12-23，和即將上場的「規劃 ›」同一個位置）；展開後那一排就不再放一顆 */ if (two) sub(9); else { const e = h("span", "rs", ft), go = h("a", "rcgo", e, "桿弟 ›"); go.href = RVW.hrefOf(r, null, null); go.addEventListener("click", ev => ev.stopPropagation()); go.addEventListener("keydown", ev => ev.stopPropagation()); }
    return c; };
  let sel = null, tabNow = "回顧", xEl = null, xR = null;
  const head = h("div", "rhd", host), bar2 = h("div", "filters", host), fbar = h("div", "rfilt", host), wrap = h("div", WIDE ? "r2" : "r1", host), list = h("div", "rlist", wrap), pane = WIDE ? h("div", "rpane", wrap) : null;
  if (!window.__backHook) { window.__backHook = 1; document.addEventListener("click", e => { const a = e.target.closest && e.target.closest('a[href^="caddie.html#open="]'); if (a) { try { sessionStorage.setItem("mi-back-from", location.pathname.split("/").pop() + location.hash); } catch (x) {} } }, true); }
  const keyOf = (r, tab) => "#r=" + encodeURIComponent([r.date, r.short].concat(tab && tab !== DEF() ? [tab] : []).join("|"));
  const fromHash = () => { let m = /^#r=(.+)$/.exec(location.hash); if (!m) return null; let a; try { a = decodeURIComponent(m[1]).split("|"); } catch (e) { return null; } const r = sec.data.find(x => x.date === a[0] && x.short === a[1]); return r ? { r, tab: a[2] || DEF() } : null; };
  /* 只看一座球場（成績→球場收集的「看成績 ›」帶 #c=簡稱）：列表最上面一行「只看揚昇 ✕」，點 ✕ 取消 */
  let filt = null; { const m = /^#c=(.+)$/.exec(location.hash); if (m) { try { filt = decodeURIComponent(m[1]); } catch (e) {} } }
  /* 今天正在打的那一場在最上面「進行中」（today.js），不在打過的裡面重複；隔天自動收進來 */ let live = []; const TD = typeof RTODAY !== "undefined" ? RTODAY.today() : "", rowsNow = () => (filt ? sec.data.filter(r => r.short === filt) : sec.data).filter(r => !(r.date === TD && live.includes(r.short)));
  const cardOf = r => [...list.querySelectorAll(".rcard")][rowsNow().indexOf(r)];
  const closeX = () => { if (xEl) { xEl.__c.classList.remove("on"); xEl.remove(); } xEl = null; xR = null; };
  const openX = (r, c, tab) => { closeX(); xR = r; c.classList.add("on"); const x = xEl = h("div", "rinl"); x.__c = c; const d = detail(r, tab, t => { history.replaceState(null, "", keyOf(r, t)); }); if (c.querySelector(".rcgo")) d.row.querySelector(".rgo").remove(); x.__d = d; x.append(d.row, d.panel); c.after(x); history.replaceState(null, "", keyOf(r, tab)); };
  const titleBar = r => { const top = h("div", "rpt rpt2"), ti = h("div", "rpti", top); h("span", "d", ti, r.date.slice(5).replace("-", "/")); { const nm = h("span", "n", ti, r.short); if (r.area) h("span", "rarea", nm, " " + r.area); } return top; };
  const draw = () => { list.replaceChildren(); if (pane) pane.replaceChildren(); fbar.replaceChildren(); fbar.hidden = !filt;
    if (filt) { h("span", "", fbar, "只看 " + filt); const x = h("button", "", fbar, "✕"); x.type = "button"; x.setAttribute("aria-label", "取消只看這座球場"); x.addEventListener("click", () => { filt = null; if (/^#c=/.test(location.hash)) history.replaceState(null, "", location.pathname + location.search); draw(); }); if (!rowsNow().length) h("div", "lneed", list, "這座球場還沒有場次"); }
    let grp = null; live = !filt && typeof RTODAY !== "undefined" ? RTODAY.section(list) : []; const rows = rowsNow(); let month = "", bares = []; if (typeof RTODAY !== "undefined") bares = RTODAY.bares().filter(b => !filt || b.short === filt); if (!filt && typeof RSCHED !== "undefined") RSCHED.section(list, rows.length + bares.length, live);
    const monthOf = d => { const m = d.slice(0, 7); if (m !== month) { grp = null; month = m; h("div", "rmonth", list, m.slice(0, 4) + " 年 " + (+m.slice(5)) + " 月"); } }, bareEl = b => { monthOf(b.date); grp = null; RTODAY.bareEl(list, b); };
    const pick = (r, c) => { if (WIDE) { list.querySelectorAll(".rcard.on").forEach(x => x.classList.remove("on")); c.classList.add("on"); sel = r; pane.replaceChildren(); const d = detail(r, tabNow, t => { tabNow = t; history.replaceState(null, "", keyOf(r, t)); }); pane.append(titleBar(r), d.row, d.panel); history.replaceState(null, "", keyOf(r, tabNow)); pane.scrollTop = 0; return; }
      if (xR === r) { closeX(); history.replaceState(null, "", location.pathname + location.search); return; } openX(r, c, DEF()); };
    const rowEl = r => { const c = document.createElement("div"); c.className = "rcard rrow"; c.tabIndex = 0; const dv = r.holes.length === 18 ? r.holes.reduce((a, x) => a + x[6] - x[1], 0) : null;
      h("span", "rdate", c, r.date.slice(5).replace("-", "/")); const nm = h("span", "rname", c, r.short); if (r.area) h("span", "rarea", nm, " " + r.area); const sb = [...new Set([r.cat === "partial" && r.tag === "未完成" ? "" : r.tag, r.n !== 18 ? r.n + " 洞" : ""])].filter(Boolean).join("・"); if (sb) h("span", "rtag", c, sb);
      if (dv != null && r.cat === "full") h("span", "rdv", c, dv > 0 ? "+" + dv : dv === 0 ? "E" : String(dv)); h("b", "rtt", c, r.strokes); return c; };
    rows.forEach((r, ri) => { while (bares.length && bares[0].date > r.date) bareEl(bares.shift()); monthOf(r.date);
      const c = ri >= 10 ? rowEl(r) : cardEl(r); if (ri >= 10) { if (!grp) grp = h("div", "rgrp", list); grp.appendChild(c); } else list.appendChild(c); c.addEventListener("click", () => pick(r, c));
      [5, 10, 20].forEach(n => { if (!filt && FULL.length >= n && r === FULL[n - 1]) { const g = FULL.slice(0, n), e5 = h("div", "r5", list), sp = h("span", "", e5); sp.append("最近 " + n + " 場　平均 "); h("b", "", sp, (g.reduce((a, x) => a + x.strokes, 0) / n).toFixed(1)); sp.append("　最好 "); h("b", "", sp, Math.min(...g.map(x => x.strokes))); } });
      c.addEventListener("keydown", e => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); pick(r, c); } const dir = e.key === "ArrowDown" ? 1 : e.key === "ArrowUp" ? -1 : 0; if (!dir) return; e.preventDefault(); const cs = [...list.querySelectorAll(".rcard")], t2 = cs[cs.indexOf(c) + dir]; if (t2) { t2.focus(); if (WIDE) t2.click(); } }); });
    bares.forEach(bareEl);
    if (WIDE && rows.length) { const hs = fromHash(), cs = [...list.querySelectorAll(".rcard")], i = Math.max(0, rows.indexOf(hs ? hs.r : sel)); if (hs) tabNow = hs.tab; pick(rows[i], cs[i]); }
    else if (!WIDE) { const hs = fromHash(); if (hs) { const c = cardOf(hs.r); if (c) { openX(hs.r, c, hs.tab); requestAnimationFrame(() => c.scrollIntoView({ block: "start" })); } } } };
  if (window.__rlhc) removeEventListener("hashchange", window.__rlhc);
  if (!WIDE) { window.__rlhc = () => { const hs = fromHash(); if (hs && !(hs.r === xR && xEl.__d.tab() === hs.tab)) { const c = cardOf(hs.r); if (c) { openX(hs.r, c, hs.tab); requestAnimationFrame(() => c.scrollIntoView({ block: "start" })); } } }; addEventListener("hashchange", window.__rlhc); }
  head.remove();
  /* 不再分「完整／小九洞／未完成」（使用者 2026-12-16：要不要再區分？那排膠囊和上面風格不一致）：全部照日期列，卡片上本來就寫「小九洞」「未完成」 */ bar2.remove();
  { const lg = h("div", "rlg", host); if (AVG5 != null && rowsNow().length > 1) { const s3 = h("span", "", lg); h("b", "dn", s3, "▼"); s3.append(" 比最近 " + F5.length + " 場平均少　"); h("b", "up", s3, "▲"); s3.append(" 多（差 " + FLAT + " 桿以內不標）"); } }
  draw();
};

