/* 成績 → 場次的卡片（使用者 2026-12-26，改版方案一）：綠色大卡片（最近一場、點開的那一場、正在打的那一場）、白紙清單的一行、卡片裡的計分卡、「明細」。只有 index.html 帶；要展開哪一場、網址、鍵盤在 roundlist.js。
   大卡片右邊是球場在哪裡：完整的台灣剪影（REPORT.twz 四大區域），那一區比較亮、黃點是球場真正的位置；越南是國旗，其他國家是地球＋國名，找不到的球場畫一支旗子 */
const RCARD = (() => {
  const nineLab = (a, b) => a === 1 && b === 9 ? "OUT" : a === 10 && b === 18 ? "IN" : `${a}–${b}`;
  /* 這一場分成哪幾個九洞（2026-12-23：漏記第 5 洞的場次，後九第一洞補進前九，兩個九洞的桿數都錯）：看每一洞自己屬於哪一區、前九還是後九，不是數到第九個就換。
     回傳 [{ ix: 這九洞在 r.holes 的索引、cells: 九格（漏記的是 -1）、name }] */
  const nines = r => { const G = {}; ((r.gps || {}).holes || []).forEach(x => { G[x.n] = x.cid; }); const out = []; let cur = null, last = 0; const both = {}, keyOf = i => (r.parts && r.parts[i]) || G[i + 1] || ""; r.holes.forEach((x, i) => { const k = keyOf(i); both[k] = (both[k] || 0) | (x[0] > 9 ? 2 : 1); });
    r.holes.forEach((x, i) => { const k = keyOf(i), half = x[0] > 9 ? 1 : 0; if (!cur || cur.k !== k || cur.half !== half || x[0] <= last) { cur = { k, half, ix: [], cells: new Array(9).fill(-1) }; out.push(cur); } cur.ix.push(i); cur.cells[(x[0] - 1) % 9] = i; last = x[0]; });
    out.forEach(o => { const a = r.holes[o.ix[0]][0], b = r.holes[o.ix[o.ix.length - 1]][0]; o.name = r.parts && r.parts[o.ix[0]] ? r.parts[o.ix[0]] : both[o.k] === 3 ? (o.half ? "IN" : "OUT") : nineLab(a, b); o.sum = o.ix.reduce((s, q) => s + r.holes[q][6], 0); }); return out; };
  const isFull = r => r.cat === "full", num = (cls, p, v) => h("b", "rz-n " + cls, p, v);
  /* 日期：今年的只寫月日，其他年份帶年 */
  const thisY = d => d.slice(0, 4) === String(new Date().getFullYear()), dShort = d => (thisY(d) ? "" : d.slice(0, 4) + "/") + (+d.slice(5, 7)) + "/" + (+d.slice(8, 10)), dLong = d => (thisY(d) ? "" : d.slice(0, 4) + " 年 ") + (+d.slice(5, 7)) + " 月 " + (+d.slice(8, 10)) + " 日";
  /* 完整的 18 洞寫前後九；不是的寫打了幾洞。小九洞、分區放在球場名後面 */
  const holesTxt = (r, N) => r.n === 18 && N.length === 2 ? N[0].sum + "＋" + N[1].sum : r.n === 18 ? "18 洞" : `打了 ${r.n} 洞`;
  const tagOf = r => [r.area, r.cat === "short" ? r.tag : ""].filter(Boolean).join("・");

  /* ---- 球場在哪裡 ---- */
  const NSV = (t, a, p) => { const e = document.createElementNS("http://www.w3.org/2000/svg", t); Object.keys(a).forEach(k => e.setAttribute(k, a[k])); if (p) p.appendChild(e); return e; };
  const where = (par, short) => { const c = (REPORT.cm || []).find(x => x.s === short), Z = REPORT.twz || {};
    if (c && c.z !== "國外" && Z["北部"]) { const s = NSV("svg", { viewBox: "78 12 208 384", class: "rz-tw", "aria-hidden": "true" }, par); Object.keys(Z).forEach(k => NSV("path", { d: Z[k], class: k === c.z ? "on" : "" }, s)); if (c.c) NSV("circle", { cx: ((c.c[1] - 119.25) * 101.9).toFixed(1), cy: ((25.45 - c.c[0]) * 110.57).toFixed(1), r: 17 }, s); return; }
    const rg = (c && c.rg) || "", box = h("div", "rz-ab", par); box.setAttribute("aria-hidden", "true");
    if (c && /^越南/.test(rg)) { const s = NSV("svg", { viewBox: "0 0 60 40", class: "rz-fl" }, box); NSV("rect", { width: 60, height: 40, rx: 5, fill: "#da251d" }, s); NSV("path", { d: "M30 8l2.9 8.9h9.4l-7.6 5.5 2.9 8.9-7.6-5.5-7.6 5.5 2.9-8.9-7.6-5.5h9.4z", fill: "#ffde00" }, s); return; }
    const s = NSV("svg", { viewBox: "0 0 48 48", class: "rz-gl" }, box); if (c) { NSV("path", { d: "M24 4a20 20 0 1 0 0 40a20 20 0 1 0 0-40M4 24h40M24 4c-14 12-14 28 0 40M24 4c14 12 14 28 0 40M8 13c9 6 23 6 32 0M8 35c9-6 23-6 32 0" }, s); if (rg) h("span", "", box, rg.slice(0, 4)); } else NSV("path", { d: "M17 43V6l19 8-19 8M9 43h17" }, s); };

  /* ---- 大卡片的上半部（top 整塊可以點） ---- */
  const top = (c, short, tag) => { const t = h("div", "rz-top", c); where(t, short); const nm = h("div", "rz-nm", t); h("span", "rname", nm, short); if (tag) h("small", "rarea", nm, tag); return t; };
  /* 兩個九洞的名字：短的（A、OUT、青山）寫在綠色那一塊、和自己的桿數放在一起（「青山 49」），下面的計分卡就不再寫；OUT、IN 一律寫「前、後」＝先打的、後打的九洞（從第 10 洞開打時，下面的計分卡每一列寫 IN、OUT，順序一樣）；兩個同名、名字長的（帕瑪 OUT）才寫在計分卡每一列上面（使用者 2026-12-26 晚上：寫在最前面，中文兩個字的怎麼辦） */
  const topNm = (r, N) => { const n = N.map(o => o.name); return r.n === 18 && n.length === 2 && n[0] !== n[1] && !["OUT,IN", "IN,OUT"].includes(n.join()) && n.every(x => /^[A-Z]{1,3}$|^[\u4e00-\u9fff]{1,2}$/.test(x)) ? n : null; };
  /* 大卡最下面一行：推桿合計，和比平常多最多的那一種失誤（多 1 以上，和「回顧」變紅的標準一樣；都沒有就只寫推桿、罰桿） */
  const keyTxt = (r, all) => { const pt = putts(r), a = pt != null ? [pt + " 推"] : [], c = RVW.counts(r), U = RVW.usual(r, all), pn = pens(r); let m = -1; if (U && U.n >= 5) c.forEach((v, k) => { const d = v - U.u[k]; if (d >= 1 && (m < 0 || d > c[m] - U.u[m])) m = k; }); if (m >= 0) a.push(`${RVW.KINDS[m]} ${c[m]}（平常 ${RVW.fmtU(U.u[m])}）`); else if (pn) a.push(pn + " 罰桿"); return a.join("・"); };
  const hero = (r, open, all) => { const N = nines(r), c = h("div", "rcard rz-hero" + (open ? " on" : "")), t = top(c, r.short, tagOf(r)); h("div", "rz-dt rdate", t, dLong(r.date));
    const w = h("div", "rz-rw", t); num("rz-big rtt" + (r.strokes > 99 ? " w" : ""), w, r.strokes); const f = h("div", "rz-f9", w);
    if (r.n === 18 && N.length === 2) (topNm(r, N) || ["前", "後"]).forEach((x, i) => { const s = h("span", "", f, x); num("", s, N[i].sum); }); else { h("span", "", f, "打了"); const s = h("span", "", f); num("z", s, r.n); s.append("洞"); }
    { const k = keyTxt(r, all); if (k) { t.classList.add("k"); h("div", "rz-ky", t, k); } } return { el: c, top: t }; };
  /* 計分卡：一列九格，上面小字標準桿、下面的點是推桿；混區、超過兩個九洞、從第 10 洞開打時，那一列上面寫是哪一區 */
  const score = (c, r) => { const w = h("div", "rz-wp", c), N = nines(r), lab = !topNm(r, N) && N.map(o => o.name).join() !== "OUT,IN" && !(N.length === 1 && N[0].name === "OUT");
    N.forEach(o => { if (lab) h("div", "rz-lb", w, o.name); const sc = h("div", "rz-sc", w), end = Math.max(...o.cells.map((q, k) => q >= 0 ? k : -1));
      o.cells.forEach((q, k) => { if (q >= 0) { const x = r.holes[q]; SCM.cell(sc, x[1], x[6], x[4]); } else { const e = h("div", "c", sc); if (k < end) { h("u", "", e, " "); h("span", "m na", e, "–"); } } }); }); return w; };
  /* 推桿、罰桿的合計；有一洞沒有推桿就不寫推桿 */
  const putts = r => r.holes.every(x => x[4] != null) ? r.holes.reduce((a, x) => a + x[4], 0) : null, pens = r => r.holes.reduce((a, x) => a + (x[7] || 0), 0);
  /* 和平常差幾桿：這場以前最近 10 場完整 18 洞的平均，不到 5 場不比；差 DIFF 桿以上才標（每場本來就上下差 5 桿左右，差 3 桿就標會有一半的場次有顏色，2026-12-31） */
  const DIFF = 5, diffOf = (r, full) => { if (!isFull(r)) return null; const P = full.filter(x => x.date < r.date).slice(0, 10); if (P.length < 5) return null; const d = r.strokes - P.reduce((a, x) => a + x.strokes, 0) / P.length; return Math.abs(d) >= DIFF ? Math.round(d) : null; };
  /* 其他場：一場一列的卡片（使用者 2026-12-31）。最左邊日期一欄，接著球場、前後九，右邊總桿靠右對齊、推桿、罰桿 */
  const row = (r, full) => { const N = nines(r), c = h("div", "rcard rz-mini"), dt = h("span", "rdate rz-md", c), w = h("div", "rz-w", c), a = h("div", "rz-r1", w), b = h("div", "rz-r2", w), n = h("div", "rz-ln", a); h("span", "rname", n, r.short); const tg = tagOf(r); if (tg) h("small", "rarea", n, tg); /* 日期自己一欄、每張卡同一個位置，不接在球場名後面（名字長短不一會左右跳，使用者 2026-12-31） */ if (!thisY(r.date)) h("small", "", dt, r.date.slice(0, 4)); dt.append(+r.date.slice(5, 7) + "/" + +r.date.slice(8, 10));
    const d = diffOf(r, full || []); if (d) h("em", "rz-df " + (d < 0 ? "g" : "b"), a, (d < 0 ? "−" : "+") + Math.abs(d)).setAttribute("aria-label", `比平常${d < 0 ? "少" : "多"} ${Math.abs(d)} 桿`); num("rz-pt rtt", a, r.strokes);
    const f = h("span", "rz-mf", b); if (r.n === 18 && N.length === 2) (topNm(r, N) || ["前", "後"]).forEach((x, i) => { const s = h("span", "", f, x); h("b", "", s, N[i].sum); }); else { const s = h("span", "", f, "打了"); h("b", "z", s, r.n); s.append("洞"); }
    const g = h("span", "rz-mf r", b), pt = putts(r), pn = pens(r); if (pt != null) { const s = h("span", "", g); h("b", "", s, pt); s.append("推"); } if (pn) { const s = h("span", "", g); h("b", "", s, pn); s.append("罰桿"); } return c; };

  /* ---- 明細 ---- */
  const mist = hs => { const c = { pen: 0, mis: 0, chip: 0 }; hs.forEach(x => x[3].forEach(y => { if (y[5]) c[y[5]] = (c[y[5]] || 0) + 1; })); const p3 = hs.filter(x => x[4] != null && x[4] >= 3).length, ps = [["罰桿", c.pen], ["打壞", c.mis], ["切不上", c.chip], ["三推", p3]].filter(q => q[1]); return { n: c.pen + c.mis + c.chip + p3, txt: ps.map(q => q[0] + " " + q[1]).join("・") }; };
  const ab = c => (REPORT.abbr || {})[c] || String(c).replace(/^(\d)鐵$/, "$1i").replace(/^(\d\d)度$/, "$1°");
  /* 使用者 2026-12-26 晚上：改版時換成一洞一塊，「為什麼不用原本的格式？」→ 照原本的表格 */ const shots = r => { const box = h("div", "rz-sheet rz-tb"), tb = h("table", "rt", box), hh = h("tr", "", tb);
    ["洞", "Par", "碼", "擊球", "ON", "推", "桿", "±"].forEach(x => h("th", "", hh, x));
        const NN = nines(r); r.holes.forEach(([hole, par, yd, list, putts, est, st, pen, on, miss], i) => { const tr = h("tr", "", tb);
      h("td", "", tr, hole); h("td", "", tr, par); h("td", "", tr, yd || ""); const td = h("td", "shots", tr);
      list.forEach(([c, dd, sr, wc, hz, bad]) => { const b = h("span", "chip" + (bad ? " bad" : ""), td); h("b", "", b, ab(c)); if (hz) h("i", "hz" + (hz === "OB" ? " ob" : ""), b, hz); b.title = c; });
      if (pen && !list.some(x => x[4])) { const b = h("span", "chip pen", td); h("b", "", b, "罰"); h("span", "", b, " " + pen); }
      for (let k = 0; k < (miss || 0); k++) { const b = h("span", "chip miss", td); h("b", "", b, "?"); b.title = "手錶沒記到"; }
      const dv = st - par; if (dv >= 3) tr.className = "blowrow"; h("td", "", tr, on == null ? "" : on); h("td", putts >= 3 ? "bad" : "", tr, putts == null ? "" : putts); h("span", "m mk " + (SCM.mark(dv) || "par"), h("td", "", tr), st);
      h("td", dv >= 3 ? "bad" : dv === 2 ? "dbl2" : dv <= 0 ? "good" : "", tr, dv > 0 ? "+" + dv : dv === 0 ? "E" : dv);
      const N9 = NN.length > 1 && NN.find(o => o.ix[o.ix.length - 1] === i); if (N9) { const part = N9.ix.map(q => r.holes[q]), t2 = h("tr", "tot nine", tb), nm = h("td", "", t2, N9.name); nm.colSpan = 3; nm.style.textAlign = "left"; { const m = mist(part), mc = h("td", "shots", t2); if (m.n && r.site) h("b", "mist", mc, m.txt); }
        h("td", "", t2, part.every(x => x[8] != null) ? part.reduce((a, x) => a + x[8], 0) : ""); h("td", "", t2, part.every(x => x[4] != null) ? part.reduce((a, x) => a + x[4], 0) : ""); h("td", "", t2, part.reduce((a, x) => a + x[6], 0)); h("td", "", t2, ""); } });
    return box; };
  return { nines, hero, top, score, row, shots, mist, dShort, isFull };
})();
