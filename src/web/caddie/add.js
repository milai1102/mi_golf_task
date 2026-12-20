/* 桿弟左上角「這一場要做什麼？」面板裡「補登一場」的日期（使用者 2026-12-19：補登一場才需要問補登哪一天；正式上場記錄就是當天的比賽）：
   昨天起最近 7 天的快捷鍵＋其他日期，樣式沿用 md-post／md-d。球場就是現在選的那一座（換球場在「球場▾」）。
   確認之後由 caddie.js 帶 caddie.html#open=日期|球場簡稱|||add，reopen.js 打開成補記的一場（沒有紀錄的日子是空白的一場）；「|||add」＝從桿弟自己補記（桿弟上沒有「‹ 成績」，從哪裡來畫面都一樣）。只有桿弟頁帶（caddie/）。 */
const RADD = (() => {
  const h = (t, c, p, x) => { const e = document.createElement(t); if (c) e.className = c; if (x != null) e.textContent = x; if (p) p.appendChild(e); return e; };
  const p2 = v => String(v).padStart(2, "0"), fmt = d => d.getFullYear() + "-" + p2(d.getMonth() + 1) + "-" + p2(d.getDate());
  const dAdd = n => { const x = new Date(); x.setDate(x.getDate() + n); return fmt(x); }, mdy = d => (+d.slice(5, 7)) + "/" + (+d.slice(8));
  const days = (par, sel0, onPick) => {
    const yest = dAdd(-1); let sel = sel0 && sel0 <= yest ? sel0 : yest;
    const pb = h("div", "md-post", par); h("b", "", pb, "補登哪一天"); const r = h("div", "md-days", pb), mark = () => pb.querySelectorAll(".md-d").forEach(b => b.classList.toggle("on", b.dataset.d === sel));
    const quick = []; let inp = null; for (let k = 1; k <= 7; k++) { const d = dAdd(-k); quick.push(d); const b = h("button", "md-d", r, k === 1 ? "昨天" : mdy(d)); b.type = "button"; b.dataset.d = d; b.addEventListener("click", () => { sel = d; mark(); inp.value = ""; onPick(sel); }); }
    h("span", "md-o", r, "其他日期"); inp = h("input", "md-in", r); inp.type = "date"; inp.max = yest; inp.title = "其他日期"; if (!quick.includes(sel)) inp.value = sel;
    inp.addEventListener("change", () => { const v = inp.value; if (/^\d{4}-\d\d-\d\d$/.test(v) && v <= yest) { sel = v; mark(); onPick(sel); } });
    mark(); onPick(sel); return pb; };
  const href = (d, short) => "caddie.html#open=" + encodeURIComponent(d + "|" + short + "|||add");
  return { days, href, mdy };
})();
