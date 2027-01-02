/* 成績 → 球場：球場收集的挑戰（使用者 2026-12-19：明年的目標是打過全台幾座球場；打過最多場次的也很有趣）。
   分母＝REPORT.cm（全台每一座，建置時帶進來）裡在台灣的球場，九洞、十八洞都算；分子＝這台裝置的成績（看作者的資料時就是作者的）裡打過的台灣球場。
   sec.data 是每座打過的球場 { short, name, n 場, first, last, best }（src/web/local_geo.js 的 section_collect，Python 的 rounds.section_collect 同一個定義）。
   地圖用共用的台灣地圖元件（src/web/twmap/twmap.js），縣市照「打過幾座／共幾座」塗綠。 */
DRAW.courses = (sec, host) => {
  const CM = REPORT.cm || [], TW = CM.filter(c => c.z !== "國外"), N = TW.length, G = {}; sec.data.forEach(c => { G[c.short] = c; });
  const got = TW.filter(c => G[c.s]), K = got.length, abroad = CM.filter(c => c.z === "國外" && G[c.s]), played = sec.data.filter(c => CM.some(x => x.s === c.short)), pct = N ? Math.round(100 * K / N) : 0;
  const MS = [[1, "第一座"], [5, "五座"], [10, "十座球場"], [20, "二十座"], [30, "三十座"]].filter(m => m[0] < N).concat([[N, "全台制霸"]]), nxt = MS.find(m => m[0] > K);
  const md = d => d ? (+d.slice(5, 7)) + "/" + (+d.slice(8, 10)) : "";
  sec.note = `全台球場＝MI 球場簡圖收錄的台灣球場 ${N} 座（九洞、十八洞都算，國外不算）。打過＝這台裝置的成績裡有那座球場的場次（同一天同一座合併成一場）。縣市顏色：打過的座數 ÷ 那個縣市的球場數，全部打過最深；足跡＝打過任何一座的縣市數。最好＝那座球場同類場次（十八洞優先）的最低總桿。`;
  const box = h("div", "clx", host), hero = h("div", "cl-hero", box), mapw = h("div", "cl-mapw", box), rank = h("div", "cl-rank", box);

  /* 計數：進度環、解鎖提示、里程碑徽章 */
  const C = 2 * Math.PI * 84, ring = h("div", "cl-ring", hero);
  ring.innerHTML = `<svg viewBox="0 0 200 200" aria-hidden="true"><circle class="tr" cx="100" cy="100" r="84"/><circle class="pg" cx="100" cy="100" r="84" stroke-dasharray="${C.toFixed(1)}" stroke-dashoffset="${(C * (1 - (N ? K / N : 0))).toFixed(1)}" transform="rotate(-90 100 100)"/></svg>`;
  const num = h("div", "cl-num", ring); h("b", "", num, K); h("span", "", num, "/ " + N);
  { const p = h("div", "cl-pct", hero); p.append("全台球場制霸 "); h("b", "", p, pct + "%"); }
  h("div", "cl-next", hero, !played.length && !abroad.length ? "打完第一場，這裡就開始收集" : nxt ? `再 ${nxt[0] - K} 座 → 解鎖「${nxt[1]}」` : "全台球場都打過了");
  const bd = h("div", "cl-badges", hero); MS.forEach(([v, t]) => { const b = h("div", "cl-b" + (K >= v ? " on" : ""), bd); h("i", "", b, v); h("span", "", b, v === 10 ? "十座" : v === N ? "制霸" : t); });
  [["國外", abroad.filter(c => !c.tw)], ["自己新增", abroad.filter(c => c.tw)]].forEach(([t, A]) => { if (A.length) h("div", "cl-abroad", hero, `${t} ${A.length} 座：${A.map(c => c.s).join("、")}`); });

  /* 縣市地圖 */
  const mapEl = h("div", "cl-map", mapw), cty = h("div", "cl-cty", mapw), card = h("div", "cl-card", mapEl); card.hidden = true;
  const T = REPORT.tw || { c: [] }, byCo = {}; TW.forEach(c => { (byCo[c.co] = byCo[c.co] || []).push(c); });
  const cnt = co => { const a = byCo[co] || []; return [a.filter(c => G[c.s]).length, a.length]; };
  const withC = T.c.filter(c => cnt(c.n)[1]), foot = withC.filter(c => cnt(c.n)[0] > 0);
  { const p = h("div", "", cty); p.append("足跡 "); h("b", "", p, foot.length); p.append(` / ${withC.length} 個縣市`); }
  let M = null, sel = "";
  const closeCard = () => { card.hidden = true; if (M) { M.st.cardH = 0; M.st.sel = ""; M.draw(); } };
  const tap = s => { const c = TW.find(x => x.s === s), g = G[s]; if (!c || !M) return; sel = s; M.st.sel = s; card.replaceChildren(); card.hidden = false;
    const t = h("div", "cc-t", card, c.s); h("small", "", t, c.nm);
    h("div", "cc-m", card, g ? `打過 ${g.n} 次${g.best != null ? "・最好 " + g.best : ""}・最近 ${md(g.last)}` : `${c.co}${c.tn || ""}・還沒打過`);
    const a = h("a", "cc-go", card, g ? "看成績 ›" : "在桿弟規劃 ›"); a.href = g ? "index.html#c=" + encodeURIComponent(s) : "caddie.html#course=" + encodeURIComponent(s);
    const x = h("button", "cc-x", card, "✕"); x.type = "button"; x.setAttribute("aria-label", "關閉"); x.addEventListener("click", e => { e.stopPropagation(); closeCard(); });
    M.st.cardH = card.getBoundingClientRect().height + 16; const p = M.st.pins.find(q => q.s === s).p; if (!p) { M.draw(); return; }
    const kk = M.kpx();
    if (kk < 4.2) M.go(M.fit([p], 40, 90)); else { const [W, H] = M.size(), V = M.V(), sx = (p[0] - V[0]) * kk, sy = (p[1] - V[1]) * kk; if (sx > 30 && sx < W - 30 && sy > 30 && sy < H - M.st.cardH - 10) M.draw(); else M.go([p[0] - V[2] / 2, p[1] - (H - M.st.cardH) / 2 / kk, V[2], V[3]]); } };
  const showAll = ms => { const ps = M.st.pins.filter(q => q.p).map(q => q.p); M.go(M.fit(ps.concat([[40, 20], [300, 385]]), 34, 18), ms === undefined ? 0 : ms); M.draw(); };
  const initMap = () => { if (typeof TWM === "undefined" || !T.c.length) { mapw.style.display = "none"; return; }
    M = TWM.make(mapEl, { agg: false, legend: false, counties: false, onPin: tap, onBlank: closeCard, onAll: () => { closeCard(); showAll(320); } });
    M.st.pins = TW.map(c => { const g = G[c.s]; return { s: c.s, ll: c.c, p: c.c ? TWM.xy(c.c[0], c.c[1]) : null, lv: g ? 2 : 0, cls: g ? "got" : "", lab: g ? c.s + " " + g.n : c.s, z: c.z, co: c.co, on: true }; });
    mapEl.querySelectorAll(".ld path").forEach(p => { const [a, b] = cnt(p.dataset.co); p.dataset.lv = !b ? "x" : !a ? "0" : a === b ? "3" : a / b < 0.5 ? "1" : "2"; });
    showAll(); let w0 = 0, h0 = 0; if (window.ResizeObserver) new ResizeObserver(() => { const w = mapEl.clientWidth, hh = mapEl.clientHeight; if (w && hh && (Math.abs(w - w0) > 2 || Math.abs(hh - h0) > 2)) { w0 = w; h0 = hh; if (card.hidden) showAll(); } }).observe(mapEl); };
  requestAnimationFrame(initMap);

  /* 最常打的球場：前三名（含國外），點了到場次頁只看那座 */
  if (sec.data.length) {
    const top = sec.data.slice().sort((a, b) => b.n - a.n || (a.best == null) - (b.best == null) || a.best - b.best || (a.last < b.last ? 1 : -1)).slice(0, 3);
    h("h3", "", rank, "最常打的球場");
    top.forEach((c, i) => { const a = h("a", "cl-row", rank); a.href = "index.html#c=" + encodeURIComponent(c.short); h("span", "md", a, ["🥇", "🥈", "🥉"][i]); h("b", "nm", a, c.short); h("span", "n", a, c.n + " 場"); h("span", "bs", a, c.best != null ? "最好 " + c.best : ""); h("i", "", a, "›"); });
    const yr = String(new Date().getFullYear()), nw = sec.data.filter(c => (c.first || "").slice(0, 4) === yr).sort((a, b) => a.first < b.first ? -1 : 1);
    if (nw.length) h("div", "cl-new", rank, `今年新打 ${nw.length} 座：${nw.slice(0, 5).map(c => c.short).join("、")}${nw.length > 5 ? "等" : ""}`);
  }
};
