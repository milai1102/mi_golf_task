/* 選球場：搜尋＋四大區域／縣市＋台灣地圖＋名單，同一個畫面互相連動（使用者 2026-12-19，docs/2026-12/2026-12-19_選球場地圖.md）。
   只有桿弟頁載入。地圖是共用元件（src/web/twmap/twmap.js 的 TWM）；球場資料是索引 REPORT.cm（CD.IDX：簡稱 s、全名 nm、別名 al、縣市 co、鄉鎮 tn、四大區域 z、中心 c、分區 L）。
   CPK.render(box, { cur 使用中的簡稱, curG 使用中的那一組, groups(簡稱) → [[組, 名字]]（一個地方好幾組 18 洞，例如第一＝阿諾、帕瑪）或 null, recent [[簡稱, 日期]], gps() 目前定位, onChoose(簡稱, 組) })：點名單的一列直接選；點地圖上的球場先出小卡，按「選這座」才選。
   好幾組 18 洞的地方（使用者 2026-12-21：選 18 洞的球場是選球場的一部分）：名單裡每一組一列「第一 阿諾」「第一 帕瑪」，地圖上還是一個點，小卡每一組一顆「選阿諾」「選帕瑪」。 */
const CPK = (() => {
  const h = (t, c, p, x) => { const e = document.createElement(t); if (c) e.className = c; if (x != null) e.textContent = x; if (p) p.appendChild(e); return e; };
  const T = (typeof REPORT !== "undefined" && REPORT.tw) || { c: [], reg: {} }, REG = T.reg, RG = Object.keys(REG), RANK = {}; RG.forEach(r => REG[r].forEach((c, i) => { RANK[c] = RG.indexOf(r) * 10 + i; }));
  const norm = x => String(x || "").toLowerCase().replace(/[\s・·\-（）()]/g, "").replace(/台/g, "臺");
  const kmTxt = k => k == null ? "" : k < 10 ? k.toFixed(1) : String(Math.round(k));
  const LV = ["還沒有圖資", "部分有圖", "有球洞圖"], LVL = ["還沒有圖資：只記 GPS，不給建議", "部分洞有位置：那幾洞給建議", "每一洞都有位置：給選桿建議"];
  const holesTxt = c => { const nL = c.L.length, nh = c.L.reduce((a, L) => a + L.h.length, 0); return nL > 1 && nh / nL <= 9 ? `${nh} 洞・${nL} 區` : nL > 1 ? `${nL} 組 18 洞` : `${nh} 洞`; };
  const lvOf = c => { const hs = c.L.flatMap(L => L.h), ok = hs.filter(z => z[3] === 2).length; return ok === hs.length ? 2 : ok ? 1 : 0; };

  const render = (box, o) => {
    box.classList.add("pk"); const IDX = (typeof CD !== "undefined" && CD.IDX) || [], BY = Object.fromEntries(IDX.map(c => [c.s, c]));
    const st = { reg: "", co: "", q: "", sel: "", rng: false }, root = h("div", "cpk", box), top = h("div", "cpk-top", root), q = h("input", "cd-q cpk-q", top);
    q.type = "search"; q.placeholder = "搜尋：球場名稱、縣市、鄉鎮"; q.setAttribute("aria-label", "搜尋球場");
    const seg = h("div", "cpk-seg", top), cos = h("div", "cpk-cos", top), body = h("div", "cpk-body", root), mp = h("div", "cpk-map", body), list = h("div", "cpk-list", body);
    const hint = h("div", "cpk-hint", mp), card = h("div", "cpk-card", mp); card.hidden = true;
    const gps = () => (o.gps && o.gps()) || null, km = c => { const g = gps(); return g && c.c ? TWM.kmBetween(g, c.c) : null; };
    const pins = IDX.map(c => ({ s: c.s, ll: c.c, p: c.c && c.z !== "國外" ? TWM.xy(c.c[0], c.c[1]) : null, lv: lvOf(c), z: c.z, co: c.co, on: true }));
    const PB = Object.fromEntries(pins.map(p => [p.s, p]));
    const M = TWM.make(mp, { agg: true, legend: true, gps, onPin: s => pinTap(s), onAgg: (kind, key) => kind === "z" ? setReg(key) : setCo(key), onAll: () => setReg(""), onView: u => { if (!u) return; st.rng = true; fillList(); list.scrollTop = 0; }, onBlank: () => { if (!card.hidden) closeCard(); } });
    M.st.pins = pins;

    /* 篩選 */
    const matchQ = c => !st.q || CD.match(c.s, st.q) || norm(c.co).includes(norm(st.q)) || norm(c.tn).includes(norm(st.q));
    const inF = c => st.q ? matchQ(c) : st.co ? c.co === st.co : st.reg ? c.z === st.reg : true;
    const shown = () => IDX.filter(inF);
    const order = arr => arr.slice().sort((a, b) => { const ka = km(a), kb = km(b); if (ka != null && kb != null) return ka - kb; if (gps() && (ka != null || kb != null)) return ka != null ? -1 : 1; return (RANK[a.co] ?? 99) - (RANK[b.co] ?? 99) || (a.c && b.c ? b.c[0] - a.c[0] : 0); });
    const qCounty = () => { const t = norm(st.q); if (t.length < 2) return null; return T.c.find(c => norm(c.n).startsWith(t) || norm(TWM.short(c.n)) === t) || null; };
    const sync = () => { const on = new Set(shown().map(c => c.s)); pins.forEach(p => { p.on = on.has(p.s); }); Object.assign(M.st, { sel: st.sel, focus: !!(st.q || st.co), reg: st.reg, co: st.co }); };

    /* 名單 */
    const grpsOf = c => (o.groups && o.groups(c.s)) || null;
    const row = (c, extra) => { const gs = grpsOf(c); if (gs) { let r0 = null; gs.forEach(([j, nm]) => { const r = row1(c, extra, j, nm); r0 = r0 || r; }); return r0; } return row1(c, extra); };
    const row1 = (c, extra, gj, gnm) => {
      const r = h("div", "cr tap cpk-row" + (c.s === o.cur && (gj == null || o.curG == null || gj === o.curG) ? " cur" : "") + (c.s === st.sel ? " hl" : ""), list); r.dataset.s = c.s; if (gj != null) r.dataset.g = gj; const n = h("span", "n", r, gnm ? `${c.s} ${gnm}` : c.s), k = km(c), g = gps();
      if (g && CD.inCourse(c.s, g.lat, g.lon)) h("span", "here", n, "你在這裡"); h("small", "", n, c.nm);
      const sx = h("div", "s", r); sx.append((c.co ? c.co + (c.tn || "") : "國外") + "・" + (gj != null ? `${(c.L[gj] || c.L[0]).h.length} 洞` : holesTxt(c))); const lv = lvOf(c); if (lv < 2) h("span", "cpk-tag", sx, LV[lv]); if (extra) h("i", "", sx, "・" + extra);
      const d = h("div", "d", r); if (k != null) { d.append(kmTxt(k)); h("small", "", d, "公里"); }
      r.addEventListener("click", () => o.onChoose(c.s, gj)); return r;
    };
    const fillList = () => {
      list.replaceChildren(); let on = order(shown());
      if (st.rng && M.zoomed()) {
        const V = M.V(), inV = c => { const p = PB[c.s].p; return p && p[0] >= V[0] && p[0] <= V[0] + V[2] && p[1] >= V[1] && p[1] <= V[1] + V[3]; };
        on = on.filter(inV); h("h4", "", list, `地圖範圍內・${on.length} 座`);
        if (!on.length) { h("div", "note", list, "這個範圍沒有球場"); const b = h("button", "cpk-all", list, "看全台"); b.type = "button"; b.addEventListener("click", () => setReg("")); return; }
        on.forEach(c => row(c)); return;
      }
      if (st.q) {
        const cty = qCounty();
        if (!on.length && cty) { const [cx, cy] = cty.c, d = c => Math.hypot(PB[c.s].p[0] - cx, PB[c.s].p[1] - cy); h("h4", "", list, `${cty.n}沒有球場・離它最近的`); IDX.filter(c => PB[c.s].p).sort((a, b) => d(a) - d(b)).slice(0, 8).forEach(c => row(c)); return; }
        h("h4", "", list, on.length ? `找到 ${on.length} 座` : ""); if (!on.length) h("div", "note", list, `找不到「${st.q}」。試試縣市（桃園）、鄉鎮（林口）或舊名。`);
        on.forEach(c => row(c)); return;
      }
      if (!st.reg) {
        const rc = (o.recent || []).filter(([x]) => BY[x]).slice(0, 3); if (rc.length) { h("h4", "", list, "最近用過"); rc.forEach(([x, d]) => row(BY[x], d ? "上次 " + d : "")); }
        h("h4", "", list, gps() ? "離你最近" : "全部・北到南"); on.forEach(c => row(c)); return;
      }
      h("h4", "", list, `${st.co || st.reg}・${on.length} 座`); on.forEach(c => row(c));
    };

    /* 地區、縣市 */
    const fillSeg = () => {
      seg.replaceChildren(); ["", ...RG, "國外"].forEach(r => { const b = h("button", r === st.reg && !st.q ? "on" : "", seg, r || "全部"); b.type = "button"; b.dataset.r = r; b.addEventListener("click", () => setReg(r)); });
      cos.replaceChildren(); if (!st.reg || st.reg === "國外" || st.q) return; const n = {}; IDX.forEach(c => { if (c.z === st.reg) n[c.co] = (n[c.co] || 0) + 1; });
      REG[st.reg].filter(c => n[c]).forEach(co => { const b = h("button", co === st.co ? "on" : "", cos, co); b.type = "button"; h("small", "", b, n[co]); b.addEventListener("click", () => setCo(co === st.co ? "" : co)); });
    };
    const view = ms => {
      const on = shown().map(c => PB[c.s].p).filter(Boolean);
      if (st.q) { const cty = qCounty(); if (!on.length && cty) return M.go(M.fit([cty.c], 40, 60), ms); return M.go(on.length ? M.fit(on, 46, 14) : TWM_ALL(), ms); }
      if (st.co) return M.go(M.fit(on, 46, 14), ms);
      if (st.reg && st.reg !== "國外") return M.go(M.fit(T.c.filter(c => c.rg === st.reg).map(c => c.c).concat(on), 30, 30), ms);
      return M.all(ms);
    };
    const TWM_ALL = () => M.fit([[26, 10], [312, 392]], 4);
    const refresh = ms => { sync(); fillSeg(); fillList(); hint.textContent = st.reg === "國外" && !st.q ? "國外的球場不在地圖上，請從下面選" : ""; view(ms); };
    const setReg = r => { st.rng = false; st.reg = r; st.co = ""; st.q = ""; q.value = ""; st.sel = ""; closeCard(true); refresh(); };
    const setCo = co => { st.rng = false; st.co = co; if (co) st.reg = RG.find(r => REG[r].includes(co)) || st.reg; st.sel = ""; closeCard(true); refresh(); };
    q.addEventListener("input", () => { st.rng = false; st.q = q.value.trim(); st.sel = ""; closeCard(true); refresh(250); });

    /* 地圖上的球場：小卡 */
    function closeCard(quiet) { card.hidden = true; M.st.cardH = 0; if (quiet) return; st.sel = ""; sync(); fillList(); M.draw(); }
    function pinTap(s) {
      st.sel = s; const c = BY[s], k = km(c), lv = lvOf(c); card.replaceChildren(); card.hidden = false;
      const t = h("div", "cc-t", card, c.s); h("small", "", t, c.nm);
      h("div", "cc-m", card, `${c.co ? c.co + (c.tn || "") : "國外"}・${holesTxt(c)}${k != null ? `・離你 ${kmTxt(k)} 公里` : ""}`);
      h("div", "cc-lv", card, LVL[lv]);
      const gs = grpsOf(c); if (gs) { const bw = h("div", "cc-gs", card); gs.forEach(([j, nm]) => { const b = h("button", "cc-go", bw, `選${nm}`); b.type = "button"; b.dataset.g = j; b.addEventListener("click", () => o.onChoose(s, j)); }); }
      else { const b = h("button", "cc-go", card, "選這座"); b.type = "button"; b.addEventListener("click", () => o.onChoose(s)); }
      const x = h("button", "cc-x", card, "✕"); x.type = "button"; x.setAttribute("aria-label", "關閉"); x.addEventListener("click", e => { e.stopPropagation(); closeCard(); });
      sync(); fillList(); const r = list.querySelector(`.cpk-row[data-s="${CSS.escape(s)}"]`); if (r) r.scrollIntoView({ block: "nearest" });
      M.st.cardH = card.getBoundingClientRect().height + 16; const p = PB[s].p; if (!p) { M.draw(); return; }
      const kk = M.kpx();
      if (kk < 4.2) M.go(M.fit([p], 40, 40));
      else { const [W, H] = M.size(), V = M.V(), sx = (p[0] - V[0]) * kk, sy = (p[1] - V[1]) * kk; if (sx > 30 && sx < W - 30 && sy > 30 && sy < H - M.st.cardH - 10) { M.draw(); return; } M.go([p[0] - V[2] / 2, p[1] - (H - M.st.cardH) / 2 / kk, V[2], V[3]]); }
    }
    const onResize = () => { if (!root.isConnected) { removeEventListener("resize", onResize); return; } view(0); };
    addEventListener("resize", onResize);
    requestAnimationFrame(() => { refresh(0); });
    return { st, setReg, setCo, pinTap, root, map: M };
  };
  return { render };
})();
