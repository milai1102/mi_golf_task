/* 自己新增球場、改名、從名單拿掉（資料在 mycourses.js 的 MYC；使用者 2027-01-02）。只問兩樣：名字（空白也能開始，先叫「新球場 1月2日」，之後再改）、18 洞還是 9 洞。
   入口：在國外按「上場」（附近 60 公里沒有認得的球場）、選球場的「國外」最下面、搜尋找不到的時候。改名、拿掉在選球場名單那一列的「⋯」，打球中不放 */
const MINE = (() => {
  const h = (t, c, p, x) => { const e = document.createElement(t); if (c) e.className = c; if (x != null) e.textContent = x; if (p) p.appendChild(e); return e; }, FAR = 60;
  const field = (box, v) => { h("div", "lab l20", box, "球場名字"); const i = h("input", "mi-in", box); i.type = "text"; i.maxLength = 24; i.value = v || ""; i.placeholder = "可以之後再填"; i.setAttribute("aria-label", "球場名字"); i.setAttribute("enterkeyhint", "done"); i.addEventListener("keydown", e => { if (e.key === "Enter") i.blur(); }); return i; };
  const shell = (sheet, t) => { sheet.replaceChildren(); sheet.hidden = false; h("div", "bg", sheet); const box = h("div", "box mdbox", sheet); h("b", "", h("div", "hd", box), t); return box; };
  /* o＝{ name, ll, done(第幾座), back() } */
  const form = (sheet, o) => { const box = shell(sheet, "新增球場"), nm = field(box, o.name); let n = 18; h("div", "lab l20", box, "幾個洞"); const g = h("div", "mi-seg", box), bs = [18, 9].map(v => { const b = h("button", v === n ? "on" : "", g, v + " 洞"); b.type = "button"; b.addEventListener("click", () => { n = v; bs.forEach(z => z.classList.toggle("on", z === b)); }); return b; });
    const fb = h("div", "finbar", box), cx = h("button", "cxl", fb, "取消"), ok = h("button", "ok go", fb, o.ok || "開始打"); cx.addEventListener("click", o.back); ok.addEventListener("click", () => { const c = MYC.add(nm.value, n, o.ll); if (!c) { ASK("手機存不下了", { info: 1, ok: "知道了" }); return; } o.done(CD.addMy(CD.IDX.find(x => x.s === c.s)), c.s); }); };
  const edit = (sheet, s, o) => { const box = shell(sheet, "改名字"), nm = field(box, s); nm.placeholder = ""; const del = DELB(h("button", "dl delx", box.querySelector(".hd"))); del.type = "button"; del.setAttribute("aria-label", "從名單拿掉"); del.addEventListener("click", () => ASK(`把「${s}」從名單拿掉？`, { sub: "打過的成績還在", ok: "拿掉", del: 1, go: () => { MYC.hide(s); o.back(); } }));
    const fb = h("div", "finbar", box), cx = h("button", "cxl", fb, "取消"), ok = h("button", "ok go", fb, "完成"); cx.addEventListener("click", o.back); ok.addEventListener("click", () => { const t = MYC.rename(s, nm.value); if (t !== s) { location.reload(); return; } o.back(); }); };
  return { form, edit, FAR };
})();
