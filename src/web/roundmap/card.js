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
  const hero = (r, open) => { const N = nines(r), c = h("div", "rcard rz-hero" + (open ? " on" : "")), t = top(c, r.short, tagOf(r)); h("div", "rz-dt rdate", t, dLong(r.date));
    const w = h("div", "rz-rw", t); num("rz-big rtt" + (r.strokes > 99 ? " w" : ""), w, r.strokes); const f = h("div", "rz-f9", w);
    if (r.n === 18 && N.length === 2) ["前", "後"].forEach((x, i) => { const s = h("span", "", f, x); num("", s, N[i].sum); }); else { h("span", "", f, "打了"); const s = h("span", "", f); num("z", s, r.n); s.append("洞"); }
    return { el: c, top: t }; };
  /* 計分卡：一列九格，上面小字標準桿、下面的點是推桿；混區、超過兩個九洞、從第 10 洞開打時，那一列上面寫是哪一區 */
  const score = (c, r) => { const w = h("div", "rz-wp", c), N = nines(r), lab = N.map(o => o.name).join() !== "OUT,IN" && !(N.length === 1 && N[0].name === "OUT");
    N.forEach(o => { if (lab) h("div", "rz-lb", w, o.name); const sc = h("div", "rz-sc", w), end = Math.max(...o.cells.map((q, k) => q >= 0 ? k : -1));
      o.cells.forEach((q, k) => { if (q >= 0) { const x = r.holes[q]; SCM.cell(sc, x[1], x[6], x[4]); } else { const e = h("div", "c", sc); if (k < end) { h("u", "", e, " "); h("span", "m na", e, "–"); } } }); }); return w; };
  /* 清單的一行 */
  const row = (r, avg) => { const c = h("div", "rcard rz-li"), a = h("div", "rz-a", c), n = h("div", "rz-ln", a); h("span", "rname", n, r.short); const tg = tagOf(r); if (tg) h("small", "rarea", n, tg);
    const s = h("div", "rz-sb", a); h("span", "rdate", s, dShort(r.date)); h("span", "", s, holesTxt(r, nines(r))); num("rz-pt rtt" + (!isFull(r) ? " part" : avg != null && avg - r.strokes >= 2 ? " good" : ""), c, r.strokes); return c; };

  /* ---- 明細 ---- */
  const mist = hs => { const c = { pen: 0, mis: 0, chip: 0 }; hs.forEach(x => x[3].forEach(y => { if (y[5]) c[y[5]] = (c[y[5]] || 0) + 1; })); const p3 = hs.filter(x => x[4] != null && x[4] >= 3).length, ps = [["罰桿", c.pen], ["打壞", c.mis], ["切不上", c.chip], ["三推", p3]].filter(q => q[1]); return { n: c.pen + c.mis + c.chip + p3, txt: ps.map(q => q[0] + " " + q[1]).join("・") }; };
  const ab = c => (REPORT.abbr || {})[c] || String(c).replace(/^(\d)鐵$/, "$1i").replace(/^(\d\d)度$/, "$1°");
  const shots = r => { const box = h("div", "rz-ds"), T = REPORT.targets || {}, cnt = f => r.holes.filter(f).length;
    { const s = h("div", "rz-tot", box), one = (k, v, ok) => { const d = h("span", "", s, k + " "); h("b", ok ? "ok" : "", d, v); }, bd = cnt(x => x[6] < x[1]), bl = cnt(x => x[6] - x[1] >= 3); if (bd) one("Birdie", bd); one("Par", cnt(x => x[6] === x[1])); one("爆桿", bl, isFull(r) && bl <= T.blow); if (r.putts != null) one("推桿", r.putts, isFull(r) && r.putts <= T.putts); }
    nines(r).forEach((o, k, N) => { const part = o.ix.map(q => r.holes[q]), sh = h("div", "rz-sheet rz-d9", box); if (N.length > 1) { const hd = h("div", "rz-dh", sh), m = mist(part), pt = part.every(x => x[4] != null) ? part.reduce((a, x) => a + x[4], 0) : null; h("b", "", hd, o.name); h("span", "", hd, o.sum + " 桿" + (pt != null ? "・" + pt + " 推" : "")); if (m.n && r.site) h("i", "", hd, m.txt); }
      part.forEach(([hole, par, yd, list, putts, est, st, pen, on, miss]) => { const e = h("div", "rz-dr", sh), dv = st - par; h("b", "rz-dn", e, hole); const m = h("div", "rz-dm", e); h("span", "rz-dp", m, "Par " + par + (yd ? "・" + yd + " 碼" : "")); const td = h("div", "rz-dc", m);
        list.forEach(([c, , , , hz, bad]) => { const b = h("span", bad ? "bad" : "", td, ab(c)); b.title = c; if (hz) h("i", "", b, hz); }); if (pen && !list.some(x => x[4])) h("span", "bad", td, "罰 " + pen); for (let q = 0; q < (miss || 0); q++) h("span", "miss", td, "?").title = "手錶沒記到";
        const p = h("span", "rz-dq", e, on != null ? on + " ON " : ""); if (putts != null) h("em", putts >= 3 ? "bad" : "", p, putts + " 推"); h("span", "m " + SCM.mark(dv), e, st); }); }); return box; };
  return { nines, hero, top, score, row, shots, mist, dShort, isFull };
})();
