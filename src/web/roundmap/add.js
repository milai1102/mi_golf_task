/* 成績 → 場次列表最上面「＋ 補記一場」（使用者 2026-12-19：日期是在哪裡打，要挑到前面；原本放在桿弟的「球場和日期」面板裡，點進去出現日期選項感覺多餘）：
   小面板選日期（昨天起最近 7 天的快捷鍵＋其他日期，樣式沿用桿弟原本的 md-d）和球場（沿用桿弟的選球場 CPK），確認＝到 caddie.html#open=日期|球場簡稱，
   桿弟那邊 reopen.js 打開成補記的一場（沒有紀錄的日子是空白的一場）。只有場次頁帶（roundmap/）。 */
const RADD = (() => {
  const h = (t, c, p, x) => { const e = document.createElement(t); if (c) e.className = c; if (x != null) e.textContent = x; if (p) p.appendChild(e); return e; };
  const p2 = v => String(v).padStart(2, "0"), fmt = d => d.getFullYear() + "-" + p2(d.getMonth() + 1) + "-" + p2(d.getDate());
  const dAdd = n => { const x = new Date(); x.setDate(x.getDate() + n); return fmt(x); }, mdy = d => (+d.slice(5, 7)) + "/" + (+d.slice(8));
  const ready = () => typeof CPK !== "undefined" && typeof CD !== "undefined" && CD.IDX && CD.IDX.length > 0;
  const open = rows => {
    const sheet = h("div", "cad-sheet", document.body), bg = h("div", "bg", sheet), box = h("div", "box mdbox", sheet), close = () => sheet.remove();
    const last = {}; rows.forEach(r => { if (!last[r.short] || r.date > last[r.short]) last[r.short] = r.date; });
    const recent = Object.keys(last).sort((a, b) => last[a] < last[b] ? 1 : -1).map(s => [s, mdy(last[s])]);
    let short = null; try { const sv = JSON.parse(localStorage.getItem("mi-caddie") || "null"); if (Array.isArray(sv) && sv[2]) short = sv[2]; } catch (e) {}
    if (!short && recent[0]) short = recent[0][0]; if (short && !CD.IDX.some(c => c.s === short)) short = null;
    const yest = dAdd(-1); let sel = yest;
    const main = () => { box.classList.remove("pk"); box.replaceChildren(); const hd = h("div", "hd", box); h("b", "", hd, "補記一場");
      const pb = h("div", "md-post", box); h("b", "", pb, "日期"); const r = h("div", "md-days", pb), mark = () => box.querySelectorAll(".md-d").forEach(b => b.classList.toggle("on", b.dataset.d === sel));
      for (let k = 1; k <= 7; k++) { const d = dAdd(-k), b = h("button", "md-d" + (d === sel ? " on" : ""), r, k === 1 ? "昨天" : mdy(d)); b.dataset.d = d; b.addEventListener("click", () => { sel = d; mark(); inp.value = ""; }); }
      h("span", "md-o", r, "其他日期"); const inp = h("input", "md-in", r); inp.type = "date"; inp.max = yest; inp.title = "其他日期"; inp.addEventListener("change", () => { const v = inp.value; if (/^\d{4}-\d\d-\d\d$/.test(v) && v <= yest) { sel = v; mark(); } });
      const cr = h("div", "md-course", box); h("b", "", cr, short || "選球場"); const cb = h("button", "rr-ed", cr, short ? "換球場 ›" : "選球場 ›"); cb.addEventListener("click", pick);
      const fb = h("div", "finbar", box), ok = h("button", "ok go need" + (short ? "" : " wait"), fb, "確認"), cx = h("button", "cxl", fb, "取消");
      ok.addEventListener("click", () => { if (!short) { cb.focus(); return; } location.href = "caddie.html#open=" + encodeURIComponent(sel + "|" + short); }); cx.addEventListener("click", close); };
    const pick = () => { box.replaceChildren(); const hd = h("div", "hd", box), bk = h("button", "bk", hd, "‹"); bk.addEventListener("click", main); h("b", "", hd, "選球場");
      CPK.render(box, { cur: short, recent, gps: () => null, onChoose: s => { short = s; main(); } }); };
    main(); };
  return { open, ready };
})();
