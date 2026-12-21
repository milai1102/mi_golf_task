/* 桿弟左上角「這一場要做什麼？」面板裡「補登一場」的日期（使用者 2026-12-19：補登一場才需要問補登哪一天；正式上場記錄就是當天的比賽）：
   「① 球場」下面「② 哪一天？」：月曆（cal.js），昨天往前一年可以選，預設昨天（使用者 2026-12-21：拿掉快捷鍵和系統的日期輸入）。球場是面板裡「① 球場」選的那一座。
   確認之後由 caddie.js 帶 caddie.html#open=日期|球場簡稱|||add，reopen.js 打開成補記的一場（沒有紀錄的日子是空白的一場）；「|||add」＝從桿弟自己補記（桿弟上沒有「‹ 成績」，從哪裡來畫面都一樣）。只有桿弟頁帶（caddie/）。 */
const RADD = (() => {
  const h = (t, c, p, x) => { const e = document.createElement(t); if (c) e.className = c; if (x != null) e.textContent = x; if (p) p.appendChild(e); return e; };
  const p2 = v => String(v).padStart(2, "0"), fmt = d => d.getFullYear() + "-" + p2(d.getMonth() + 1) + "-" + p2(d.getDate());
  const dAdd = n => { const x = new Date(); x.setDate(x.getDate() + n); return fmt(x); }, mdy = d => (+d.slice(5, 7)) + "/" + (+d.slice(8));
  const days = (par, sel0, onPick, no) => {
    const yest = dAdd(-1), sel = sel0 && sel0 <= yest ? sel0 : yest, pb = h("div", "md-post", par); h("b", "md-st", pb, `${no || "②"} 哪一天？`);
    RCAL.make(pb, { min: sel < dAdd(-365) ? sel : dAdd(-365), max: yest, sel, onPick }); onPick(sel); return pb; };
  /* nn＝「③ 打哪兩區？」選的兩區（"組:第一洞,組:第一洞"，nines.js），reopen.js 用它決定從哪一區開始、寫進 mi-caddie-nine */
  const href = (d, short, nn) => "caddie.html#open=" + encodeURIComponent(d + "|" + short + "|||add" + (nn ? "|" + nn : ""));
  return { days, href, mdy };
})();
