/* 我的球袋（bag.html，使用者 2026-12-20）：像 Garmin 手錶設定球桿。清單一支桿一列（桿名＋小字分類、右邊距離），點一列就在那一列正下面展開編輯區（和成績頁點場次卡片同一種：再點收起、點另一列換過去，一次只開一支）：
   在不在袋子裡、分類、距離、範圍。原地展開沒有面板可以取消，所以改了馬上存在這台裝置（mi-caddie-ref，bagcore.js 的 MYBAG），收起來的那一列馬上顯示新的值。
   桿弟、成績的統計頁都讀這一份；桿弟自己沒有球桿設定。上面「距離依據」：有足夠紀錄的人可以選「我的紀錄」或「我設定的距離」。 */
DRAW.bag = (sec, host) => {
  const wrap = h("div", "mb-wrap", host), ABR = REPORT.abbr || {};
  let rec = null; try { rec = LOCAL.recClubs(); } catch (e) {}
  const hasRec = !!rec, med = {}; if (rec) Object.keys(rec.clubs).forEach(n => { med[n] = rec.clubs[n].med; });
  const st = MYBAG.read({ med, bag: rec ? rec.bag : [], hasRec }), dr = { cur: "", use: st.use, c: JSON.parse(JSON.stringify(st.c)), ed: st.ed, open: false };
  const from = /from=caddie/.test(location.hash), back = from ? "caddie.html" : "about.html", RL = Object.fromEntries(MYBAG.ROLES);
  const save = () => { dr.ed = 1; return MYBAG.save({ use: hasRec ? dr.use : "set", c: dr.c, ed: 1 }); };
  const head = h("div", "mb-head", wrap); h("h2", "mb-ttl", head, "我的球袋");
  const seg = h("div", "mb-seg", wrap), list = h("div", "mb-list", wrap);
  const bar = h("div", "mb-bar", wrap), bk = h("a", "mb-back", bar, from ? "‹ 回桿弟" : "‹ 返回"); bk.href = back;
  bk.addEventListener("click", () => { if (!dr.ed) save(); });
  const nIn = () => MYBAG.cat().filter(z => dr.c[z[0]][2]).length;
  const nm = n => ABR[n] || (MYBAG.cat().find(z => z[0] === n) || [])[1] || n;
  const dist = n => dr.use === "rec" && rec && rec.clubs[n] ? Math.round(rec.clubs[n].med) : dr.c[n][0];
  const msgAt = (box, t) => { let m = box.querySelector(".mb-msg"); if (!m) m = h("div", "mb-msg", box); m.textContent = t; };
  /* 展開區：直接改 dr.c[n] 並存起來 */
  const edit = (n, host) => { const v = dr.c[n], box = h("div", "mb-ed", host), again = () => { if (!save()) msgAt(box, "存不進這台裝置，空間可能滿了"); paint0(); };
    const sec2 = lab => { const s = h("div", "mb-sec", box); h("span", "mb-sl", s, lab); return s; };
    const r1 = sec2("在袋子裡"), sw = h("button", "mb-sw" + (v[2] ? " on" : ""), r1); sw.type = "button"; sw.setAttribute("role", "switch"); sw.setAttribute("aria-checked", v[2] ? "true" : "false"); sw.setAttribute("aria-label", nm(n) + "在袋子裡"); h("i", "", sw);
    sw.addEventListener("click", () => { if (v[2] && nIn() <= 1) { msgAt(box, "袋子裡至少要留一支桿"); return; } v[2] = v[2] ? 0 : 1; if (!v[2]) dr.open = true; again(); });
    const r2 = sec2("分類"), g2 = h("div", "mb-sg", r2); MYBAG.ROLES.forEach(([k, t]) => { const b = h("button", v[3] === k ? "on" : "", g2, t); b.type = "button"; b.addEventListener("click", () => { v[3] = k; again(); }); });
    const r3 = sec2("距離");
    if (dr.use === "set") { const sp = h("div", "mb-step", r3), mi = h("button", "mb-pm", sp, "−"), vv = h("b", "mb-v", sp, v[0] + " 碼"), pl = h("button", "mb-pm", sp, "+"); mi.type = pl.type = "button"; mi.setAttribute("aria-label", "少 5 碼"); pl.setAttribute("aria-label", "多 5 碼");
      const step = k => { v[0] = Math.max(5, Math.min(400, v[0] + 5 * k)); again(); }; mi.addEventListener("click", () => step(-1)); pl.addEventListener("click", () => step(1));
      const r4 = sec2("範圍"), g4 = h("div", "mb-sg two", r4); [[0, "一般"], [1, "範圍大"]].forEach(([k, t]) => { const b = h("button", v[1] === k ? "on" : "", g4, t); b.type = "button"; b.addEventListener("click", () => { v[1] = k; again(); }); }); }
    else h("span", "mb-ro", r3, rec && rec.clubs[n] ? "照你的紀錄 " + Math.round(rec.clubs[n].med) + " 碼" : "沒有紀錄"); };
  const row = (n, parent) => { const v = dr.c[n], on = dr.cur === n, it = h("div", "mb-item" + (on ? " open" : ""), parent), b = h("button", "mb-row" + (v[2] ? "" : " off"), it); b.type = "button"; b.setAttribute("aria-expanded", on ? "true" : "false");
    const l = h("span", "mb-lt", b); h("b", "", l, nm(n)); h("small", "", l, RL[v[3]] + (dr.use === "set" && v[1] ? "・範圍大" : ""));
    const r = h("span", "mb-rt", b); h("b", "", r, dist(n) + " 碼"); if (rec && rec.clubs[n] && dr.use === "set") h("small", "", r, "紀錄 " + Math.round(rec.clubs[n].med));
    h("i", "mb-go", b, on ? "⌄" : "›"); b.addEventListener("click", () => { dr.cur = on ? "" : n; paint0(); }); if (on) edit(n, it); };
  const paint0 = () => { seg.replaceChildren(); list.replaceChildren();
    if (hasRec) { [["rec", "我的紀錄"], ["set", "我設定的距離"]].forEach(([k, t]) => { const b = h("button", dr.use === k ? "on" : "", seg, t); b.type = "button"; b.addEventListener("click", () => { if (dr.use === k) return; dr.use = k; save(); paint0(); }); }); seg.hidden = false; } else seg.hidden = true;
    const names = MYBAG.cat().map(z => z[0]), byD = (a, b) => dist(b) - dist(a);
    names.filter(n => dr.c[n][2]).sort(byD).forEach(n => row(n, list));
    const offs = names.filter(n => !dr.c[n][2]).sort(byD);
    if (offs.length) { const f = h("button", "mb-fold" + (dr.open ? " open" : ""), list); f.type = "button"; h("span", "", f, "不在袋子裡：" + offs.map(nm).join("・")); h("i", "", f, dr.open ? "▾" : "▸"); f.addEventListener("click", () => { dr.open = !dr.open; paint0(); }); if (dr.open) offs.forEach(n => row(n, list)); } };
  paint0();
};
