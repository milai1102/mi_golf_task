/* 月曆（使用者 2026-12-21：「② 哪一天？」用一張月曆，上場前規劃和補登一場共用；docs/2026-12/2026-12-21_打球行事曆.md）。
   RCAL.make(par, { min, max, sel, dot, onPick }) → { el, set }：min／max＝"YYYY-MM-DD" 可以選的範圍（含），sel＝選到的那一天（沒有就 null），dot(d)＝那一天下面要不要一個藍點，onPick(d) 點了一天。
   最上面「‹ 2027 年 1 月 ›」，日一二三四五六，一格一天：今天綠框、選到的整塊綠底白字、範圍外的淡淡的不能點。打開時顯示選到的那一個月，沒有選就是這個月（落在範圍外就移到範圍內）。只有桿弟頁帶（caddie/）。 */
const RCAL = (() => {
  const h = (t, c, p, x) => { const e = document.createElement(t); if (c) e.className = c; if (x != null) e.textContent = x; if (p) p.appendChild(e); return e; };
  const p2 = v => String(v).padStart(2, "0"), fmt = d => d.getFullYear() + "-" + p2(d.getMonth() + 1) + "-" + p2(d.getDate());
  const ym = s => +s.slice(0, 4) * 12 + (+s.slice(5, 7) - 1);
  const make = (par, o) => {
    const el = h("div", "rc", par); let sel = o.sel || null, cur = ym(sel || fmt(new Date()));
    if (o.min && cur < ym(o.min)) cur = ym(o.min); if (o.max && cur > ym(o.max)) cur = ym(o.max);
    const draw = () => { el.replaceChildren(); const Y = Math.floor(cur / 12), M = cur % 12, t = fmt(new Date());
      const hd = h("div", "rc-hd", el), pv = h("button", "rc-nv", hd, "‹"), tl = h("b", "rc-tl", hd, `${Y} 年 ${M + 1} 月`), nx = h("button", "rc-nv", hd, "›"); pv.type = nx.type = "button"; pv.setAttribute("aria-label", "上一個月"); nx.setAttribute("aria-label", "下一個月"); void tl;
      pv.disabled = !!o.min && cur <= ym(o.min); nx.disabled = !!o.max && cur >= ym(o.max);
      pv.addEventListener("click", () => { cur--; draw(); }); nx.addEventListener("click", () => { cur++; draw(); });
      const g = h("div", "rc-g", el); "日一二三四五六".split("").forEach(w => h("span", "rc-w", g, w));
      const first = new Date(Y, M, 1).getDay(), n = new Date(Y, M + 1, 0).getDate(); for (let k = 0; k < first; k++) h("span", "rc-e", g);
      for (let d = 1; d <= n; d++) { const ds = Y + "-" + p2(M + 1) + "-" + p2(d), off = (o.min && ds < o.min) || (o.max && ds > o.max), b = h("button", "rc-d" + (ds === t ? " td" : "") + (ds === sel ? " on" : ""), g); b.type = "button"; b.dataset.d = ds; h("b", "", b, String(d));
        if (off) b.disabled = true; else b.addEventListener("click", () => { sel = ds; draw(); if (o.onPick) o.onPick(ds); });
        if (o.dot && o.dot(ds)) h("i", "rc-dot", b); } };
    draw();
    return { el, set: d => { sel = d || null; if (sel) cur = ym(sel); draw(); } }; };
  return { make, fmt };
})();
