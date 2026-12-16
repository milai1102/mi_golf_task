DRAW.roundlist = (sec0, host) => {
  /* 讀誰的資料（使用者 2026-12-16，docs/guide/open_use.md 第二步）：我的＝這支手機上桿弟記的每一場（myrounds.js）、範例＝網站上作者的；只換讀的來源，不刪資料 */
  const SRC = typeof MYR !== "undefined" && REPORT.cc ? MYR.src() : "demo", MINE = SRC === "mine" ? MYR.rounds() : null;
  if (typeof MYR !== "undefined" && REPORT.cc) { const sw = h("div", "srcsw", host); sw.setAttribute("role", "tablist");
    [["mine", "我的"], ["demo", "範例"]].forEach(([k, t]) => { const b = h("button", k === SRC ? "on" : "", sw, t); b.type = "button"; b.setAttribute("role", "tab"); b.setAttribute("aria-selected", k === SRC ? "true" : "false"); b.addEventListener("click", () => { if (k === SRC) return; MYR.setSrc(k); render(); }); }); }
  if (MINE && !MINE.length) { const e = h("div", "srcempty", host); h("b", "", e, "用桿弟記完一場、按「儲存這一場」，這裡就會出現"); const a = h("a", "", e, "打開桿弟 ›"); a.href = "caddie.html"; return; }
  const sec = MINE ? Object.assign({}, sec0, { data: MINE }) : sec0;
  const cats = [["full", "完整", true], ["short", "小九洞", false], ["partial", "未完成", false]];
  const on = Object.fromEntries(cats.map(c => [c[0], c[2] || !!MINE])); let all = false;   /* 我的：記的每一場都列出來（九洞、沒打完的也要馬上看得到） */

  // 計分卡：一眼看出每一洞的結果。框的畫法照一般計分卡：圓圈 Birdie、單框 Bogey、雙框 Double、+3 以上塗滿；下面的點是推桿數
  const mark = dv => dv <= -2 ? "eagle" : dv === -1 ? "birdie" : dv === 0 ? "" : dv === 1 ? "bogey" : dv === 2 ? "dbl" : "blow";
  const nineLab = (a, b) => a === 1 && b === 9 ? "OUT" : a === 10 && b === 18 ? "IN" : `${a}–${b}`;
  const card = r => { const box = document.createElement("div"); box.className = "sc";
    for (let i = 0; i < r.holes.length; i += 9) { const part = r.holes.slice(i, i + 9), g = h("div", "scg", box), pad = cls => { for (let k = part.length; k < 9; k++) h("div", cls, g, ""); };
      const sum = f => part.reduce((a, x) => a + f(x), 0);
      part.forEach(x => h("div", "hn", g, x[0])); pad("hn"); h("div", "hn", g, r.parts && r.parts[i] ? r.parts[i] : r.holes.length > 9 ? (part[0] ? nineLab(part[0][0], part[part.length - 1][0]) : "") : "合計");
      part.forEach(x => h("div", "pr", g, x[1])); pad("pr"); h("div", "pr", g, sum(x => x[1]));
      part.forEach(x => { const c = h("div", "s", g); h("span", "m " + mark(x[6] - x[1]), c, x[6]); h("div", "dots" + (x[4] >= 3 ? " three" : ""), c, x[4] == null ? "" : "•".repeat(x[4])); }); pad("s");
      const t = h("div", "s", g); h("span", "m tot", t, sum(x => x[6])); h("div", "dots", t, part.every(x => x[4] != null) ? sum(x => x[4]) + " 推" : ""); }
    const lg = h("div", "sclg", box);
    [["birdie", "Birdie"], ["bogey", "Bogey"], ["dbl", "Double"], ["blow", "+3 以上"]].forEach(([c, t]) => { const sp = h("span", "", lg); h("i", "m " + c, sp, ""); sp.append(t); });
    h("span", "", lg, "• 推桿數"); { const sp = h("span", "", lg); h("b", "three", sp, "•••"); sp.append("三推以上"); }
    return box; };
  // ----- 一號木開球：落點離球道中線幾碼 -----
  const drivePanel = (r, host) => { const all = r.gps.drive, d = all.filter(p => p.off != null), n = d.length; if (!all.length) { h("p", "note", host, "這一場沒有一號木開球的座標。"); return; }
    if (n < all.length) {      // 這個球場還沒有球道輪廓：只能畫開球距離，顏色是 Garmin 判定在不在球道
      const W0 = Math.max(host.clientWidth, 320), H0 = 96, m0 = { l: 16, r: 16, t: 26, b: 30 }, lo = Math.floor((Math.min(...all.map(p => p.yd)) - 5) / 20) * 20, hi = Math.ceil((Math.max(...all.map(p => p.yd)) + 5) / 20) * 20;
      const X0 = v => m0.l + (W0 - m0.l - m0.r) * (v - lo) / (hi - lo), s0 = el("svg", { viewBox: `0 0 ${W0} ${H0}`, role: "img", "aria-label": "一號木開球距離" }, host);
      el("line", { x1: m0.l, x2: W0 - m0.r, y1: H0 - m0.b, y2: H0 - m0.b, stroke: "var(--axis)" }, s0);
      for (let v = lo; v <= hi; v += 20) el("text", { x: X0(v), y: H0 - m0.b + 18, "text-anchor": "middle", class: "tick" }, s0, v);
      all.forEach((p, i) => { el("circle", { cx: X0(p.yd), cy: H0 - m0.b - 12, r: 7, fill: p.fw ? "var(--series)" : "var(--down)", stroke: "var(--surface)", "stroke-width": 2, "fill-opacity": 0.9 }, s0);
        el("text", { x: X0(p.yd), y: H0 - m0.b - 26 - (i % 2) * 11, "text-anchor": "middle", class: "xn" }, s0, p.hole); });
      const lg0 = h("div", "legend", host), dot0 = (c, t) => `<span><svg width="14" height="14"><circle cx="7" cy="7" r="5" fill="${c}"/></svg>${t}</span>`, f0 = all.filter(p => p.fw).length;
      lg0.innerHTML = dot0("var(--series)", `在球道 ${f0}`) + dot0("var(--down)", `不在球道 ${all.length - f0}`) + `<span>橫軸＝開球距離（碼）</span><span>數字＝洞號</span>`; if (!n) return; }
    const W = Math.max(host.clientWidth, 320), nar = W < 560, rh = 30, m = { l: nar ? 64 : 74, r: nar ? 50 : 64, t: 8, b: 30 }, H = m.t + rh * n + m.b;
    const lim = Math.max(40, Math.ceil(Math.max(...d.map(p => Math.max(Math.abs(p.off), p.width / 2))) / 10) * 10 + 5), x = v => m.l + (W - m.l - m.r) * (v + lim) / (2 * lim);
    const svg = el("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": "一號木開球落點" }, host);
    for (let v = -Math.floor(lim / 10) * 10; v <= lim; v += 10) { el("line", { x1: x(v), x2: x(v), y1: m.t, y2: H - m.b, stroke: v ? "var(--grid)" : "var(--axis)" }, svg);
      if (!nar || v % 20 === 0) el("text", { x: x(v), y: H - m.b + 18, "text-anchor": "middle", class: "tick" }, svg, v === 0 ? "中線" : (v < 0 ? "左 " : "右 ") + Math.abs(v)); }
    d.forEach((p, i) => { const y = m.t + rh * (i + 0.5);
      el("rect", { x: x(-p.width / 2), y: y - 9, width: x(p.width / 2) - x(-p.width / 2), height: 18, rx: 3, fill: "#4f9a48", "fill-opacity": 0.55 }, svg);
      el("circle", { cx: x(p.off), cy: y, r: 7, fill: p.fw ? "var(--series)" : "var(--down)", stroke: "var(--surface)", "stroke-width": 2 }, svg);
      el("text", { x: m.l - 8, y: y + 4, "text-anchor": "end", class: "xl" }, svg, `第 ${p.hole} 洞`); el("text", { x: W - m.r + 8, y: y + 4, class: "tick" }, svg, `${p.yd} 碼`); });
    el("line", { x1: x(0), x2: x(0), y1: m.t, y2: H - m.b, stroke: "var(--ink)", "stroke-dasharray": "4 4", "stroke-opacity": 0.6 }, svg);
    const inF = d.filter(p => p.fw).length, R = d.filter(p => !p.fw && p.off > 0).length, L = d.filter(p => !p.fw && p.off <= 0).length, avg = d.reduce((a, p) => a + p.off, 0) / n;
    const lg = h("div", "legend", host), dot = (c, t) => `<span><svg width="14" height="14"><circle cx="7" cy="7" r="5" fill="${c}"/></svg>${t}</span>`;
    lg.innerHTML = `<span><svg width="20" height="14"><rect x="1" y="3" width="18" height="8" rx="2" fill="#4f9a48" fill-opacity=".55"/></svg>落點處的球道寬度</span>` + dot("var(--series)", `在球道 ${inF}`) + dot("var(--down)", `不在球道：偏右 ${R}、偏左 ${L}`) +
      `<span>${n} 球平均：中線${avg >= 0 ? "右" : "左"} ${Math.abs(avg).toFixed(0)} 碼</span>`;
    // 散布圖：橫軸是偏離中線幾碼，縱軸是開球距離；每個點是一洞，旁邊標洞號
    const H2 = nar ? 340 : 400, m2 = { l: 52, r: 16, t: 22, b: 34 }, aw = d.reduce((a, p) => a + p.width, 0) / n;
    const ylo = Math.floor((Math.min(...d.map(p => p.yd)) - 8) / 20) * 20, yhi = Math.ceil((Math.max(...d.map(p => p.yd)) + 8) / 20) * 20;
    const X = v => m2.l + (W - m2.l - m2.r) * (v + lim) / (2 * lim), Y = v => m2.t + (H2 - m2.t - m2.b) * (1 - (v - ylo) / (yhi - ylo));
    const s2 = el("svg", { viewBox: `0 0 ${W} ${H2}`, role: "img", "aria-label": "一號木開球散布圖", style: "margin-top:18px" }, host);
    el("rect", { x: X(-aw / 2), y: m2.t, width: X(aw / 2) - X(-aw / 2), height: H2 - m2.t - m2.b, fill: "#4f9a48", "fill-opacity": 0.22 }, s2);
    for (let v = ylo; v <= yhi; v += 20) { el("line", { x1: m2.l, x2: W - m2.r, y1: Y(v), y2: Y(v), stroke: v === ylo ? "var(--axis)" : "var(--grid)" }, s2); el("text", { x: m2.l - 8, y: Y(v) + 4, "text-anchor": "end", class: "tick" }, s2, v); }
    for (let v = -Math.floor(lim / 10) * 10; v <= lim; v += 10) if (!nar || v % 20 === 0) el("text", { x: X(v), y: H2 - m2.b + 18, "text-anchor": "middle", class: "tick" }, s2, v === 0 ? "中線" : (v < 0 ? "左 " : "右 ") + Math.abs(v));
    el("line", { x1: X(0), x2: X(0), y1: m2.t, y2: H2 - m2.b, stroke: "var(--ink)", "stroke-dasharray": "4 4", "stroke-opacity": 0.6 }, s2);
    el("text", { x: m2.l - 8, y: m2.t - 8, "text-anchor": "end", class: "tick" }, s2, "碼");
    d.forEach(p => { el("circle", { cx: X(p.off), cy: Y(p.yd), r: 7, fill: p.fw ? "var(--series)" : "var(--down)", stroke: "var(--surface)", "stroke-width": 2 }, s2);
      el("text", { x: X(p.off) + 11, y: Y(p.yd) + 4, class: "xn" }, s2, p.hole); });
    const lg2 = h("div", "legend", host);
    lg2.innerHTML = `<span><svg width="20" height="14"><rect x="1" y="1" width="18" height="12" fill="#4f9a48" fill-opacity=".3"/></svg>球道平均寬度 ${aw.toFixed(0)} 碼</span><span>數字＝洞號</span><span>縱軸＝開球距離</span>`; };
  // ----- 球道圖：一次看幾洞，用 Garmin 地圖描出來的輪廓加上每一桿的路線 -----
  const MAPC = { outline: "#2f5d2a", tree: "#1c3a1e", fairway: "#58963f", water: "#3c6edc", sand: "#e1cdaa", green: "#8ccd6e" }, SHOTC = { d: "#ff5a5a", w: "#ffa51f", i: "#5aa9ff", c: "#ffffff" };
  const holeMap = (r, H, hpx, brief) => { const geo = (REPORT.geo[H.cid] || {})[H.h] || {}, fig = document.createElement("figure"), st = (r.holes[H.n - 1] || [])[6];
    const par = H.par || (r.holes[H.n - 1] || [])[1], zone = r.parts && r.parts[H.n - 1] ? `　${r.parts[H.n - 1]} ${H.h}` : ""; h("figcaption", "", fig, brief ? `${H.n}　P${par}` + (st ? `　${st}` : "") : (zone && NARROW() ? `${H.n}${zone}　P${par}` : `第 ${H.n} 洞${zone}　Par ${par}`) + (r.len && r.len[H.n] ? `　${r.len[H.n]} 碼` : "") + (st ? `　${st} 桿` : ""));
    const pts = [].concat(...(geo.outline || []), ...H.shots.map(s => [[s[2], s[3]], [s[4], s[5]]]), H.pin ? [H.pin] : []), xs = pts.map(p => p[0]), ys = pts.map(p => p[1]);
    if (!pts.length) return fig;
    const pad = geo.outline ? 10 : 40, x0 = Math.min(...xs) - pad, y0 = Math.min(...ys) - pad, w = Math.max(...xs) - x0 + pad, hh = Math.max(...ys) - y0 + pad, k = Math.max(w, hh) / 300;
    const svg = el("svg", { viewBox: `${x0} ${y0} ${w} ${hh}`, style: `height:${hpx}px`, preserveAspectRatio: "xMidYMid meet" }, fig);
    drawCourse(svg, geo);
    H.shots.forEach(s => { const c = SHOTC[s[1]], thin = s[1] === "c";
      el("line", { x1: s[2], y1: s[3], x2: s[4], y2: s[5], stroke: c, "stroke-width": (thin ? 1.2 : 2.4) * k, "stroke-opacity": thin ? 0.7 : 1, "stroke-linecap": "round" }, svg);
      if (!thin) { el("circle", { cx: s[4], cy: s[5], r: 4.2 * k, fill: c, stroke: "#111", "stroke-width": 1 * k }, svg).appendChild(el("title", {}, null, `${s[0]} ${s[6]} 碼`)); } });
    if (H.pin) { const [px, py] = H.pin; el("line", { x1: px, y1: py, x2: px, y2: py - 16 * k, stroke: "#fff", "stroke-width": 1.5 * k }, svg); el("polygon", { points: `${px},${py - 16 * k} ${px + 9 * k},${py - 12.5 * k} ${px},${py - 9 * k}`, fill: "#ff3b3b" }, svg); }
    return fig; };
  const holeMap1 = (r, H, hpx) => { const geo = (REPORT.geo[H.cid] || {})[H.h] || {}, fig = document.createElement("figure"), row = r.holes[H.n - 1] || [], st = row[6], putts = row[4];
    const par = H.par || row[1], zone = (r.short || "") + (r.parts && r.parts[H.n - 1] ? ` ${r.parts[H.n - 1]}${H.h}` : ` 第 ${H.h} 洞`), len = r.len && r.len[H.n];
    const pts = [].concat(...(geo.outline || []), ...H.shots.map(s => [[s[2], s[3]], [s[4], s[5]]]), H.pin ? [H.pin] : []), xs = pts.map(p => p[0]), ys = pts.map(p => p[1]);
    if (!pts.length) return fig;
    const pad = geo.outline ? 10 : 40, x0 = Math.min(...xs) - pad, y0 = Math.min(...ys) - pad, w = Math.max(...xs) - x0 + pad, hh = Math.max(...ys) - y0 + pad, k = Math.max(w, hh) / 300;
    const svg = el("svg", { viewBox: `${x0} ${y0} ${w} ${hh}`, style: `height:${hpx}px`, preserveAspectRatio: "xMidYMid meet" }, fig);
    drawCourse(svg, geo);
    H.shots.forEach((s, i) => { const c = SHOTC[s[1]], thin = s[1] === "c";
      el("line", { x1: s[2], y1: s[3], x2: s[4], y2: s[5], stroke: c, "stroke-width": (thin ? 1.2 : 2.4) * k, "stroke-opacity": thin ? 0.7 : 1, "stroke-linecap": "round" }, svg);
      if (!thin) el("circle", { cx: s[4], cy: s[5], r: 4.2 * k, fill: c, stroke: "#111", "stroke-width": 1 * k }, svg); });
    if (H.pin) { const [px, py] = H.pin; el("line", { x1: px, y1: py, x2: px, y2: py - 16 * k, stroke: "#fff", "stroke-width": 1.5 * k }, svg); el("polygon", { points: `${px},${py - 16 * k} ${px + 9 * k},${py - 12.5 * k} ${px},${py - 9 * k}`, fill: "#ff3b3b" }, svg); }
    const tl = h("div", "mtl", fig); h("span", "z", tl, zone); h("b", "", tl, len ? `${len} 碼` : `Par ${par}`); if (len) h("span", "", tl, `Par ${par}`);
    const AB = REPORT.abbr || {}, ab = c => AB[c] || String(c).replace(/^(\d)鐵$/, "$1i").replace(/^(\d\d)度$/, "$1°"), NUMS = "①②③④⑤⑥⑦⑧⑨⑩", br = h("div", "mbr", fig);
    if (st) { const dv = st - par, hd = h("div", "hd", br); h("b", "", hd, `${st} 桿（${dv > 0 ? "+" + dv : dv === 0 ? "Par" : "−" + (-dv)}）`); if (putts != null) h("span", "", hd, row[8] != null ? `${row[8]} ON ${putts} 推` : `${putts} 推`); }
    H.shots.forEach((s, i) => { const rr = h("div", "r", br); h("i", "", rr, NUMS[i] || i + 1); const cb = h("b", "", rr, ab(s[0])); cb.style.color = SHOTC[s[1]] === undefined ? "" : SHOTC[s[1]]; h("span", "", rr, s[9] ? "" : String(s[6])); if (s[9]) h("em", "hz" + (s[9] === "OB" ? " ob" : ""), rr, s[9]); });
    if (row[7] && !H.shots.some(s => s[9])) { const rr = h("div", "r", br); h("i", "", rr, "罰"); h("b", "", rr, row[7] + " 桿"); }
    if (row[9]) { const rr = h("div", "r miss", br); h("i", "", rr, "?"); h("b", "", rr, `漏記 ${row[9]} 桿`); }
    return fig; };
  const mapPanel = (r, host) => { const HS = r.gps.holes, narrow = NARROW(), s2 = h("div", "sub", host), grid = h("div", "maps strip" + (narrow ? "" : " big"), host), lg = h("div", "legend", host);
    grid.style.setProperty("--per", 1);
    lg.innerHTML = [["d", "一號木"], ["w", "鐵木桿"], ["i", "鐵桿"]].map(([c, t]) => `<span><svg width="20" height="14"><line x1="1" y1="7" x2="13" y2="7" stroke="${SHOTC[c]}" stroke-width="2.4"/><circle cx="15" cy="7" r="3.6" fill="${SHOTC[c]}"/></svg>${t}</span>`).join("") +
      `<span><svg width="20" height="14"><line x1="1" y1="7" x2="19" y2="7" stroke="var(--ink2)" stroke-width="1.2"/></svg>切球桿</span>`;
    const figs = HS.map(H => grid.appendChild(holeMap1(r, H, narrow ? 520 : 600)));
    if (narrow) h("span", "", s2, "↔ 左右滑動看下一洞");
    else { const bs = HS.map((H, i) => { const b = h("button", "fchip" + (i ? "" : " on"), s2, String(H.n)); b.addEventListener("click", () => grid.scrollTo({ left: figs[i].offsetLeft - grid.offsetLeft, behavior: "smooth" })); return b; });
      grid.addEventListener("scroll", () => { const i = Math.round(grid.scrollLeft / Math.max(1, grid.clientWidth)); bs.forEach((b, k) => b.classList.toggle("on", k === i)); }); }
    grid.scrollLeft = 0; };
  // 點開一場：計分卡在上，下面一排按鈕選要看的細節
  const detail = r => { const box = document.createElement("div"); h("div", "scname", box, r.course + (WIDE_R() ? "　" + r.date : "")); box.appendChild(card(r));
    const tabs = h("div", "tabs dtabs", box), panel = h("div", "panel", box); let open = null;
    const items = [["明細", p => p.appendChild(shotsTable(r))]];
    if (r.clubs && r.clubs.length) items.push(["距離", p => clubPanel(r, p)]);
    if (r.gps) { items.push(["開球", p => drivePanel(r, p)]); items.push(["揮桿圖", p => mapPanel(r, p)]); }
    items.forEach(([label, fill]) => { const b = h("button", "fchip", tabs, label);
      b.addEventListener("click", () => { const was = open === label; open = was ? null : label; panel.replaceChildren(); [...tabs.children].forEach(c => c.classList.toggle("on", !was && c === b)); if (!was) fill(panel); }); });
    return box; };
  const clubPanel = (r, p) => { const tb = h("table", "ptab", p), hr = h("tr", "", tb); ["球桿", "這一場", "之前 " + REPORT.recent_n + " 場", "之前全部"].forEach(x => h("th", "", hr, x));
    const cell = (tr, v, strong) => { const td = h("td", strong ? "strong" : "", tr); if (!v) { td.textContent = "—"; return; } td.textContent = v[0]; const sm = h("span", "", td, " (" + v[1] + ")"); sm.style.cssText = "font-size:11px;font-weight:400;color:var(--muted)"; };
    r.clubs.forEach(([c, a, b, d]) => { const tr = h("tr", "", tb); h("td", "", tr, c); cell(tr, a, 1); cell(tr, b); cell(tr, d); });
    h("div", "cap", p, "常態距離（中位數，碼），括號是球數"); };
  const mistOf = hs => { const c = { pen: 0, mis: 0, chip: 0 }; hs.forEach(x => x[3].forEach(y => { if (y[5]) c[y[5]] = (c[y[5]] || 0) + 1; })); const p3 = hs.filter(x => x[4] != null && x[4] >= 3).length, ps = [["罰桿", c.pen], ["打壞", c.mis], ["切不上", c.chip], ["三推", p3]].filter(q => q[1]); return { n: c.pen + c.mis + c.chip + p3, txt: ps.map(q => q[0] + " " + q[1]).join("・") }; };
  const shotsTable = r => { const box = document.createElement("div"), tb = h("table", "rt", box), hh = h("tr", "", tb);
    ["洞", "Par", "碼", "擊球", "ON", "推", "桿", "±"].forEach(x => h("th", "", hh, x));
    const AB = REPORT.abbr || {}, ab = c => AB[c] || String(c).replace(/^(\d)鐵$/, "$1i").replace(/^(\d\d)度$/, "$1°");
    r.holes.forEach(([hole, par, yd, shots, putts, est, st, pen, on, miss], i) => { const tr = h("tr", "", tb);
      h("td", "", tr, hole); h("td", "", tr, par); h("td", "", tr, yd || ""); const td = h("td", "shots", tr);
      shots.forEach(([c, dd, sr, wc, hz, bad]) => { const b = h("span", "chip" + (bad ? " bad" : ""), td); h("b", "", b, ab(c)); if (hz) h("i", "hz" + (hz === "OB" ? " ob" : ""), b, hz); b.title = c; });
      if (pen && !shots.some(x => x[4])) { const b = h("span", "chip pen", td); h("b", "", b, "罰"); h("span", "", b, " " + pen); }
      for (let k = 0; k < (miss || 0); k++) { const b = h("span", "chip miss", td); h("b", "", b, "?"); b.title = "手錶沒記到"; }
      const dv = st - par; if (dv >= 3) tr.className = "blowrow"; h("td", "", tr, on == null ? "" : on); h("td", putts >= 3 ? "bad" : "", tr, putts == null ? "" : putts); h("span", "m mk " + (mark(dv) || "par"), h("td", "", tr), st);
      h("td", dv >= 3 ? "bad" : dv === 2 ? "dbl2" : dv <= 0 ? "good" : "", tr, dv > 0 ? "+" + dv : dv === 0 ? "E" : dv);
      if (r.holes.length > 9 && (i % 9 === 8 || i === r.holes.length - 1)) { const k = i - i % 9, part = r.holes.slice(k, i + 1), t2 = h("tr", "tot nine", tb), nm = h("td", "", t2, r.parts && r.parts[k] ? r.parts[k] : part[0] ? nineLab(part[0][0], part[part.length - 1][0]) : ""); nm.colSpan = 3; nm.style.textAlign = "left"; { const m = mistOf(part), mc = h("td", "shots", t2); if (m.n && r.site) h("b", "mist", mc, m.txt); }
        h("td", "", t2, part.every(x => x[8] != null) ? part.reduce((a, x) => a + x[8], 0) : ""); h("td", "", t2, part.every(x => x[4] != null) ? part.reduce((a, x) => a + x[4], 0) : ""); h("td", "", t2, part.reduce((a, x) => a + x[6], 0)); h("td", "", t2, ""); } });
    h("p", "note", box, "桿數的記號和上面的計分卡一樣：圓圈＝Birdie、黃框＝Bogey、紅雙框＝Double、紅底＝+3 以上（整列淡紅）；推桿紅字＝三推以上　紅框＝失誤：罰桿（下水、OB）、打壞（一號木不到常態七成；鐵桿、鐵木桿不到正常距離的九成）、切不上（切了還要再打一桿）；三推以上另外算　？＝沒記到的一桿　ON＝幾桿上果嶺　每一桿的距離看揮桿圖");
    return box; };
  const T = sec.targets || {}, full = r => r.cat === "full";
  const FLAT = 2, FULL = sec.data.filter(full), F5 = FULL.slice(0, 5), AVG5 = F5.length ? F5.reduce((a, r) => a + r.strokes, 0) / F5.length : null;
  const blowOf = r => r.holes.filter(x => x[6] - x[1] >= 3).length, threeOf = r => r.holes.filter(x => x[4] >= 3).length;
  const lvl = dv => dv <= -1 ? "b" : dv === 0 ? "p" : dv === 1 ? "g" : dv === 2 ? "d" : "x";
  const cardEl = r => { const c = document.createElement("div"); c.className = "rcard"; c.tabIndex = 0;
    const top = h("div", "rc1", c), L = h("div", "rttl", top); h("span", "rdate", L, (r.date.slice(0, 4) !== String(new Date().getFullYear()) ? r.date.slice(2, 4) + "/" : "") + r.date.slice(5).replace("-", "/")); h("span", "rname", L, r.short);
    [r.tag, r.n !== 18 ? r.n + " 洞" : ""].filter(Boolean).forEach(x => h("span", "rsub", L, x));
    const stat = (box, k, v, ok, ic) => { const d = h("div", "", box); if (ic && ic !== "dot") h("i", ic, d); h("span", ic === "dot" ? "p3" : "", d, k + " "); h("b", ok ? "ok" : "", d, v == null ? "—" : v); };
    const s2 = h("div", "rstk", top); stat(s2, "推桿", r.putts, full(r) && r.putts != null && r.putts <= T.putts);
    const R = h("div", "rtot", top); const dir = full(r) && AVG5 != null && Math.abs(r.strokes - AVG5) > FLAT ? (r.strokes < AVG5 ? "dn" : "up") : "";
    h("b", dir, R, r.strokes); h("i", dir, R, dir ? (dir === "dn" ? "▼" : "▲") : "");
    const sc = h("div", "rsc", c); { const lb = h("div", "lb", sc); h("u", "", lb, "\u00a0"); h("b", "", lb, "+"); }
    r.holes.forEach((x, i) => { const dv = x[6] - x[1], cell = h("div", "c" + (i && i % 9 === 0 ? " gap" : ""), sc); h("u", "", cell, x[1]); h("b", lvl(dv), cell, dv > 0 ? dv : dv === 0 ? "●" : "−" + (-dv)); h("i", x[4] >= 3 ? "t" : "", cell, x[4] == null ? "" : "•".repeat(Math.min(x[4], 4))); });
    const ft = h("div", "rsum", c), two = r.holes.length > 9 && r.holes.length <= 18, sub = i => { const part = r.holes.slice(i, i + 9), sp = h("span", "rs", ft, (r.parts && r.parts[i] ? r.parts[i] : (part[0] ? nineLab(part[0][0], part[part.length - 1][0]) : "")) + " "); h("b", "", sp, part.reduce((a, x) => a + x[6], 0)); };
    if (two) sub(0); else h("span", "rs", ft);
    const mid = h("span", "mid", ft); { const nb = r.holes.filter(x => x[6] < x[1]).length; if (nb) { const d = h("div", "", mid); h("b", "bd", d, "★"); h("b", "", d, " " + nb); } } stat(mid, "Par", r.holes.filter(x => x[6] === x[1]).length, false, "pd"); stat(mid, "爆桿", blowOf(r), full(r) && blowOf(r) <= T.blow, "sq"); if (r.site) stat(mid, "失誤", mistOf(r.holes).n, false, "mx");
    if (two) sub(9); else h("span", "rs", ft);
    return c; };
  const WIDE = innerWidth >= 900; let sel = null;
  const head = h("div", "rhd", host), bar2 = h("div", "filters", host), wrap = h("div", WIDE ? "r2" : "r1", host), list = h("div", "rlist", wrap), pane = WIDE ? h("div", "rpane", wrap) : null;
  const draw = () => { list.replaceChildren(); if (pane) pane.replaceChildren();
    const rows = sec.data.filter(r => on[r.cat]); let month = "";
    const pick = (r, c) => { if (WIDE) { list.querySelectorAll(".rcard.on").forEach(x => x.classList.remove("on")); c.classList.add("on"); sel = r; pane.replaceChildren(); pane.appendChild(detail(r)); pane.scrollTop = 0; return; }
      const nx = c.nextSibling, was = nx && nx.classList.contains("rdet"); const top0 = c.getBoundingClientRect().top;
      list.querySelectorAll(".rdet").forEach(d => d.remove()); list.querySelectorAll(".rcard.on").forEach(x => x.classList.remove("on"));
      if (!was) { const d = document.createElement("div"); d.className = "rdet"; const hd = h("div", "rdh", d); h("b", "", hd, r.short + "　" + r.date.slice(5).replace("-", "/") + "　" + r.strokes + " 桿"); h("span", "", hd, "收合 ▴"); hd.addEventListener("click", () => pick(r, c)); d.appendChild(detail(r)); c.after(d); c.classList.add("on"); }
      scrollBy(0, c.getBoundingClientRect().top - top0); };
    rows.forEach(r => { const m = r.date.slice(0, 7); if (m !== month) { month = m; h("div", "rmonth", list, m.slice(0, 4) + " 年 " + (+m.slice(5)) + " 月"); }
      const c = cardEl(r); list.appendChild(c); c.addEventListener("click", () => pick(r, c));
      [5, 10, 20].forEach(n => { if (FULL.length >= n && r === FULL[n - 1]) { const g = FULL.slice(0, n), e5 = h("div", "r5", list), sp = h("span", "", e5); sp.append("最近 " + n + " 場　平均 "); h("b", "", sp, (g.reduce((a, x) => a + x.strokes, 0) / n).toFixed(1)); sp.append("　最好 "); h("b", "", sp, Math.min(...g.map(x => x.strokes))); } });
      c.addEventListener("keydown", e => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); pick(r, c); } const dir = e.key === "ArrowDown" ? 1 : e.key === "ArrowUp" ? -1 : 0; if (!dir) return; e.preventDefault(); const cs = [...list.querySelectorAll(".rcard")], t2 = cs[cs.indexOf(c) + dir]; if (t2) { t2.focus(); if (WIDE) t2.click(); } }); });
    if (WIDE && rows.length) { const cs = [...list.querySelectorAll(".rcard")], i = Math.max(0, rows.indexOf(sel)); pick(rows[i], cs[i]); } };
  head.remove();
  cats.forEach(([key, label]) => { const n = sec.data.filter(r => r.cat === key).length; if (MINE && !n) return; const b = h("button", "fchip" + (on[key] ? " on" : ""), bar2, `${label} ${n}`);
    b.addEventListener("click", () => { on[key] = !on[key]; b.classList.toggle("on", on[key]); draw(); }); });
  { const lg = h("div", "rlg", host); [["b", "Birdie", "−1"], ["p", "Par", "●"], ["g", "Bogey", "1"], ["d", "Double", "2"], ["x", "爆桿（+3 以上）", "3"]].forEach(([k, t, n]) => { const sp = h("span", "", lg); h("span", "k " + k, sp, n); sp.append(t); }); h("span", "", lg, "上面的小字是標準桿，＋ 那一列是超出標準桿幾桿　• 推桿數（紅色＝三推以上）"); if (AVG5 != null) { const s3 = h("span", "", lg); h("b", "dn", s3, "▼"); s3.append(" 比最近 " + F5.length + " 場平均少　"); h("b", "up", s3, "▲"); s3.append(" 多（差 " + FLAT + " 桿以內不標）"); } }
  draw();
};

