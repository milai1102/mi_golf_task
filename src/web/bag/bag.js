/* 我的球袋（bag.html，使用者 2026-12-20）：像 Garmin 手錶設定球桿——每支桿在不在袋子裡、分類、平常距離、範圍。
   改了馬上存在這台裝置（mi-caddie-ref，bagcore.js 的 MYBAG），沒有「確認」：離開頁面前不會有沒存的東西，和關於頁的其他設定一樣。
   桿弟、成績的統計頁都讀這一份；桿弟自己沒有球桿設定。上面「距離依據」：有足夠紀錄的人可以選「我的紀錄」或「我設定的距離」。 */
DRAW.bag = (sec, host) => {
  const wrap = h("div", "mb-wrap", host), ABR = REPORT.abbr || {};
  let rec = null; try { rec = LOCAL.recClubs(); } catch (e) {}
  const hasRec = !!rec, med = {}; if (rec) Object.keys(rec.clubs).forEach(n => { med[n] = rec.clubs[n].med; });
  const st = MYBAG.read({ med, bag: rec ? rec.bag : [], hasRec }), dr = { use: st.use, c: JSON.parse(JSON.stringify(st.c)), ed: st.ed, open: false };
  const from = /from=caddie/.test(location.hash), back = from ? "caddie.html" : "about.html";
  const save = () => { dr.ed = 1; if (!MYBAG.save({ use: hasRec ? dr.use : "set", c: dr.c, ed: 1 })) say("存不進這台裝置，空間可能滿了"); };
  let msg; const say = t => { msg.textContent = t; msg.hidden = !t; };
  const head = h("div", "mb-head", wrap); h("h2", "mb-ttl", head, "我的球袋");
  const seg = h("div", "mb-seg", wrap), list = h("div", "mb-list", wrap); msg = h("div", "mb-msg", wrap); msg.hidden = true;
  const bar = h("div", "mb-bar", wrap), bk = h("a", "mb-back", bar, from ? "‹ 回桿弟" : "‹ 返回"); bk.href = back;
  bk.addEventListener("click", () => { if (!dr.ed) save(); });
  const nIn = () => MYBAG.cat().filter(z => dr.c[z[0]][2]).length;
  const nm = n => ABR[n] || (MYBAG.cat().find(z => z[0] === n) || [])[1] || n;
  const row = (z, parent) => { const n = z[0], v = dr.c[n], on = !!v[2], r = h("div", "mb-row" + (on ? "" : " off"), parent), l1 = h("div", "mb-l1", r), l2 = h("div", "mb-l2", r);
    const t = h("div", "mb-nm", l1); h("b", "", t, nm(n)); if (rec && rec.clubs[n]) h("small", "", t, "紀錄 " + Math.round(rec.clubs[n].med) + " 碼・" + rec.clubs[n].n + " 球");
    if (on && dr.use === "set") { const g = h("button", "mb-rng" + (v[1] ? " on" : ""), l1, v[1] ? "範圍大" : "一般"); g.type = "button"; g.setAttribute("aria-label", "落點範圍：" + (v[1] ? "範圍大" : "一般")); g.addEventListener("click", () => { v[1] = v[1] ? 0 : 1; save(); paint(); }); }
    const sw = h("button", "mb-sw" + (on ? " on" : ""), l1); sw.type = "button"; sw.setAttribute("role", "switch"); sw.setAttribute("aria-checked", on ? "true" : "false"); sw.setAttribute("aria-label", nm(n) + "在袋子裡"); h("i", "", sw);
    sw.addEventListener("click", () => { if (on && nIn() <= 1) { r.classList.remove("shake"); void r.offsetWidth; r.classList.add("shake"); say("袋子裡至少要留一支桿"); return; } say(""); v[2] = on ? 0 : 1; save(); paint(); });
    const sel = h("select", "mb-role", l2); sel.setAttribute("aria-label", nm(n) + "的分類"); MYBAG.ROLES.forEach(([k, lab]) => { const o = h("option", "", sel, lab); o.value = k; }); sel.value = v[3]; sel.addEventListener("change", () => { v[3] = sel.value; save(); });
    if (on && dr.use === "set") { const sp = h("div", "mb-step", l2), mi = h("button", "mb-pm", sp, "−"), vv = h("b", "mb-v", sp, v[0] + " 碼"), pl = h("button", "mb-pm", sp, "+"); mi.type = pl.type = "button"; mi.setAttribute("aria-label", "少 5 碼"); pl.setAttribute("aria-label", "多 5 碼");
      const step = k => { v[0] = Math.max(5, Math.min(400, v[0] + 5 * k)); save(); paint(); }; mi.addEventListener("click", () => step(-1)); pl.addEventListener("click", () => step(1)); }
    else if (on) h("span", "mb-ro", l2, rec && rec.clubs[n] ? "照紀錄" : "沒有紀錄"); };
  const paint = () => { seg.replaceChildren(); list.replaceChildren();
    if (hasRec) { [["rec", "我的紀錄"], ["set", "我設定的距離"]].forEach(([k, t]) => { const b = h("button", dr.use === k ? "on" : "", seg, t); b.type = "button"; b.addEventListener("click", () => { if (dr.use === k) return; dr.use = k; save(); paint(); }); }); seg.hidden = false; } else { seg.hidden = true; }
    MYBAG.cat().filter(z => dr.c[z[0]][2]).forEach(z => row(z, list));
    const offs = MYBAG.cat().filter(z => !dr.c[z[0]][2]);
    if (offs.length) { const f = h("button", "mb-fold" + (dr.open ? " open" : ""), list); f.type = "button"; h("span", "", f, "不在袋子裡：" + offs.map(z => nm(z[0])).join("・")); h("i", "", f, dr.open ? "▾" : "▸"); f.addEventListener("click", () => { dr.open = !dr.open; paint(); }); if (dr.open) offs.forEach(z => row(z, list)); } };
  paint();
};
