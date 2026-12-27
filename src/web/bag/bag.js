/* 我的球袋（bag.html，使用者 2026-12-20）：像 Garmin 手錶設定球桿。清單一支桿一列（桿名＋小字種類、右邊距離），點一列就在那一列正下面展開編輯區（和成績頁點場次卡片同一種：再點收起、點另一列換過去，一次只開一支）：
   在不在袋子裡、切球用（只有挖起桿和 7 到 9 號鐵）、距離、穩定度（使用者 2026-12-28：分類改成木桿、鐵木桿、鐵桿、挖起桿，照桿名就知道、不用選；「範圍」改叫「穩定度」）。原地展開沒有面板可以取消，所以改了馬上存在這台裝置（mi-caddie-ref，bagcore.js 的 MYBAG），收起來的那一列馬上顯示新的值。
   桿弟、成績的統計頁都讀這一份；桿弟自己沒有球桿設定。沒有「我的紀錄｜我設定的距離」的切換（使用者 2026-12-20：距離下面已經寫了紀錄）：每支桿的距離一律可以改，有紀錄的在碼數下面淡淡寫「紀錄 N」；改過任何一支就是依設定。 */
DRAW.bag = (sec, host) => {
  const wrap = h("div", "mb-wrap", host), ABR = REPORT.abbr || {};
  let rec = null; try { rec = LOCAL.recClubs(); } catch (e) {}
  const hasRec = !!rec, med = {}; if (rec) Object.keys(rec.clubs).forEach(n => { med[n] = rec.clubs[n].med; });
  const st = MYBAG.read({ med, bag: rec ? rec.bag : [], hasRec }), dr = { cur: "", c: JSON.parse(JSON.stringify(st.c)), ed: st.ed, open: false };
  const from = /from=caddie/.test(location.hash), back = from ? "caddie.html" : "about.html" /* 設定 */;
  const save = () => { dr.ed = 1; return MYBAG.save({ c: dr.c, ed: 1 }); };
  const head = h("div", "mb-head", wrap); h("h2", "mb-ttl", head, "我的球袋");
  const list = h("div", "mb-list", wrap);
  const bar = h("div", "bksq-pad", wrap), bk = h("a", "bksq", wrap); h("b", "", bk, "‹"); h("span", "", bk, "返回"); bk.href = back; bk.setAttribute("aria-label", from ? "回桿弟" : "返回");
  bk.addEventListener("click", () => { if (!dr.ed) save(); });
  const nIn = () => MYBAG.cat().filter(z => dr.c[z[0]][2]).length;
  const nm = n => ABR[n] || (MYBAG.cat().find(z => z[0] === n) || [])[1] || n;
  const dist = n => dr.c[n][0];
  const msgAt = (box, t) => { let m = box.querySelector(".mb-msg"); if (!m) m = MSG(h("div", "mb-msg", box)); m.textContent = t; };
  /* 切球用的最多兩支（使用者 2026-12-27，MYBAG.two）：袋子裡別支已經有幾支；提示寫在「切球用」和開關中間（下面會被「返回」蓋到） */
  const chips = n => MYBAG.cat().filter(z => z[0] !== n && dr.c[z[0]][2] && dr.c[z[0]][3] === "chip").length, tip = t => { const g = list.querySelector(".mb-ed .mb-chip .mb-sw"); if (!g) return; let m = list.querySelector(".mb-tip"); if (!m) { m = MSG(h("div", "mb-msg mb-tip"), t); g.before(m); } else MSG(m, t); };
  /* 展開區：直接改 dr.c[n] 並存起來 */
  const edit = (n, host) => { const v = dr.c[n], box = h("div", "mb-ed", host), again = () => { if (!save()) msgAt(box, "存不進這台裝置，空間可能滿了"); paint0(); };
    const sec2 = lab => { const s = h("div", "mb-sec", box); h("span", "mb-sl", s, lab); return s; };
    const swi = (lab, on, fn) => { const s = sec2(lab), b = h("button", "mb-sw" + (on ? " on" : ""), s); b.type = "button"; b.setAttribute("role", "switch"); b.setAttribute("aria-checked", on ? "true" : "false"); b.setAttribute("aria-label", nm(n) + lab); h("i", "", b); b.addEventListener("click", fn); return s; };
    swi("在袋子裡", v[2], () => { if (v[2] && nIn() <= 1) { msgAt(box, "袋子裡至少要留一支桿"); return; } v[2] = v[2] ? 0 : 1; if (!v[2]) dr.open = true; const full = v[2] && v[3] === "chip" && chips(n) >= MYBAG.MAXC; if (full) v[3] = "full"; again(); if (full) tip("最多兩支，這支先關掉"); }).classList.add("mb-in");
    if (MYBAG.canChip(n) || v[3] === "chip") swi("切球用", v[3] === "chip", () => { if (v[3] !== "chip" && v[2] && chips(n) >= MYBAG.MAXC) { tip("最多兩支，先關掉一支"); return; } v[3] = v[3] === "chip" ? "full" : "chip"; again(); }).classList.add("mb-chip");
    const r3 = sec2("距離");
    { const sp = h("div", "mb-step", r3), mi = h("button", "mb-pm", sp, "−"), vv = h("b", "mb-v", sp, v[0] + " 碼"), pl = h("button", "mb-pm", sp, "+"); mi.type = pl.type = "button"; mi.setAttribute("aria-label", "少 5 碼"); pl.setAttribute("aria-label", "多 5 碼");
      const step = k => { v[0] = Math.max(5, Math.min(400, v[0] + 5 * k)); again(); }; mi.addEventListener("click", () => step(-1)); pl.addEventListener("click", () => step(1));
      const r4 = sec2("穩定度"), g4 = h("div", "mb-sg two", r4); [[0, "一般"], [1, "不穩定"]].forEach(([k, t]) => { const b = h("button", v[1] === k ? "on" : "", g4, t); b.type = "button"; b.addEventListener("click", () => { v[1] = k; again(); }); }); }  };
  const row = (n, parent) => { const v = dr.c[n], on = dr.cur === n, it = h("div", "mb-item" + (on ? " open" : ""), parent), b = h("button", "mb-row" + (v[2] ? "" : " off"), it); b.type = "button"; b.setAttribute("aria-expanded", on ? "true" : "false");
    const l = h("span", "mb-lt", b); h("b", "", l, nm(n)); h("small", "", l, [LOCAL.TYPES[MYBAG.typeOf(n)], v[3] === "chip" && "切球用", v[1] && "不穩定"].filter(Boolean).join("・"));
    const r = h("span", "mb-rt", b); h("b", "", r, dist(n) + " 碼"); if (rec && rec.clubs[n]) h("small", "", r, "紀錄 " + Math.round(rec.clubs[n].med));
    h("i", "mb-go", b, on ? "⌄" : "›"); b.addEventListener("click", () => { dr.cur = on ? "" : n; paint0(); }); if (on) edit(n, it); };
  const paint0 = () => { list.replaceChildren();
    const names = MYBAG.cat().map(z => z[0]), byD = (a, b) => dist(b) - dist(a);
    names.filter(n => dr.c[n][2]).sort(byD).forEach(n => row(n, list));
    const offs = names.filter(n => !dr.c[n][2]).sort(byD);
    if (offs.length) { const f = h("button", "mb-fold" + (dr.open ? " open" : ""), list); f.type = "button"; h("span", "", f, "不在袋子裡：" + offs.map(nm).join("・")); h("i", "", f, dr.open ? "▾" : "▸"); f.addEventListener("click", () => { dr.open = !dr.open; paint0(); }); if (dr.open) offs.forEach(n => row(n, list)); } };
  paint0();
};
