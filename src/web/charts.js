DRAW.heat = (sec, host) => {
  const d = sec.data, W = wide(host, 560, 640), rh = 50, m = { l: 118, r: 16, t: 34, b: 62 }, H = m.t + rh * d.rows.length + m.b;
  const cw = (W - m.l - m.r) / d.cols.length, peak = Math.max(...d.cols.flatMap(c => c.p));
  const svg = el("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": sec.title }, host);
  d.rows.forEach((r, j) => el("text", { x: m.l - 10, y: m.t + rh * (j + 0.5) + 5, "text-anchor": "end", class: "xl" }, svg, r));
  d.cols.forEach((c, i) => { const x = m.l + cw * i;
    el("text", { x: x + cw / 2, y: m.t - 12, "text-anchor": "middle", class: "xn" }, svg, c.n ? c.top : "");
    c.p.forEach((v, j) => { const t = v / peak, mid = t > 0.3 && t < 0.72;
      el("rect", { x: x + 1.5, y: m.t + rh * j + 1.5, width: cw - 3, height: rh - 3, rx: 4, fill: c.n ? heat(t) : "var(--grid)" }, svg);
      if (c.n) el("text", { x: x + cw / 2, y: m.t + rh * (j + 0.5) + 6, "text-anchor": "middle", "font-size": 16, "font-weight": 600,
        fill: mid ? (DARK ? "#fff" : "#0b0b0b") : "#fff", style: "font-variant-numeric:tabular-nums" }, svg, d.unit === "" ? v.toFixed(1) : Math.round(v) + "%"); });
    el("text", { x: x + cw / 2, y: H - m.b + 20, "text-anchor": "middle", class: "xl" }, svg, c.label);
    el("text", { x: x + cw / 2, y: H - m.b + 38, "text-anchor": "middle", class: "xn" }, svg, c.sub); });
  el("text", { x: m.l + (W - m.l - m.r) / 2, y: H - 6, "text-anchor": "middle", class: "xn" }, svg, d.xlabel);
};

DRAW.trend = (sec, host) => {
  const d = sec.data, o = Object.assign({ unit: " 推", step: 5, line: "近 5 場平均", dot: "每一場" }, sec.opts), tr = o.trend, n = d.length;
  const W = Math.max(host.clientWidth, 320), H = 370, m = { l: 44, r: 52, t: 34, b: 40 };
  const read = h("div", "read", host); read.textContent = " ";
  const vals = d.map(p => p.v).concat(tr ? tr.band.flat() : []);
  const lo = Math.floor(Math.min(...vals) / o.step) * o.step, hi = Math.ceil(Math.max(...vals) / o.step) * o.step;
  const x = i => m.l + (W - m.l - m.r) * i / (n - 1), y = v => m.t + (H - m.t - m.b) * (1 - (v - lo) / (hi - lo));
  const svg = el("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": sec.title }, host);
  for (let v = lo; v <= hi; v += o.step) { el("line", { x1: m.l, x2: W - m.r, y1: y(v), y2: y(v), stroke: v === lo ? "var(--axis)" : "var(--grid)" }, svg);
    el("text", { x: m.l - 8, y: y(v) + 4, "text-anchor": "end", class: "tick" }, svg, v); }
  let lastX = -99, lastM = "";
  d.forEach((p, i) => { const mm = p.date.slice(0, 7); if (mm !== lastM && x(i) - lastX > 64) {
    el("text", { x: x(i), y: H - m.b + 20, "text-anchor": "middle", class: "tick" }, svg, `${+mm.slice(0, 4)}/${+mm.slice(5)}`); lastX = x(i); } lastM = mm; });
  if (tr) { el("path", { d: "M" + tr.band.map((b, i) => x(i).toFixed(1) + "," + y(b[1]).toFixed(1)).join("L") + "L" + tr.band.map((b, i) => x(i).toFixed(1) + "," + y(b[0]).toFixed(1)).reverse().join("L") + "Z", fill: "var(--trend)", "fill-opacity": 0.14 }, svg);
    el("line", { x1: x(0), y1: y(tr.y0), x2: x(n - 1), y2: y(tr.y1), stroke: "var(--trend)", "stroke-width": 1.75, "stroke-linecap": "round", "stroke-dasharray": "6 5" }, svg);
    el("text", { x: m.l, y: m.t - 14, class: "xl", "font-weight": 600 }, svg, `趨勢：每 10 場 ${tr.per10 > 0 ? "+" : ""}${tr.per10}${tr.unit}` + (tr.sig ? "" : "（未達統計顯著）")); }
  const pts = d.map((p, i) => [x(i), p.avg]).filter(p => p[1] != null);
  el("path", { d: "M" + pts.map(p => p[0].toFixed(1) + "," + y(p[1]).toFixed(1)).join("L"), fill: "none", stroke: "var(--series)", "stroke-width": 2, "stroke-linejoin": "round", "stroke-linecap": "round" }, svg);
  const L = pts[pts.length - 1]; el("text", { x: L[0] + 10, y: y(L[1]) + 5, class: "xl", "font-weight": 600 }, svg, L[1].toFixed(1));
  const say = p => `${p.date}　${p.course}　${p.v}${o.unit}` + (o.plain ? (p.extra ? `（${p.extra}）` : "") : `（${p.measured ? "實際" : "估算"}）`) + (p.avg ? `　${o.line} ${p.avg}` : "");
  d.forEach((p, i) => { const solid = o.plain || p.measured;
    const c = el("circle", { cx: x(i), cy: y(p.v), r: 5, fill: solid ? "var(--ink)" : "var(--surface)", stroke: "var(--ink)", "stroke-width": 1.5, "stroke-opacity": solid ? 1 : 0.55 }, svg);
    const hit = el("circle", { cx: x(i), cy: y(p.v), r: 13, fill: "transparent" }, svg);
    hit.addEventListener("mouseenter", () => { read.textContent = say(p); c.setAttribute("r", 7); });
    hit.addEventListener("mouseleave", () => { read.textContent = " "; c.setAttribute("r", 5); }); });
  const lg = h("div", "legend", null), dot = (f, t) => `<span><svg width="14" height="14"><circle cx="7" cy="7" r="4.5" fill="${f}" stroke="var(--ink2)" stroke-width="1.5"/></svg>${t}</span>`;
  lg.innerHTML = (o.plain ? dot("var(--ink)", o.dot) : dot("var(--ink)", "實際紀錄") + dot("none", "估算")) +
    '<span><svg width="18" height="14"><line x1="1" y1="7" x2="17" y2="7" stroke="var(--series)" stroke-width="2"/></svg>' + o.line + '</span>' +
    (tr ? '<span><svg width="22" height="14"><rect x="1" y="2" width="20" height="10" rx="2" fill="var(--trend)" fill-opacity=".18"/><line x1="1" y1="7" x2="21" y2="7" stroke="var(--trend)" stroke-width="1.75" stroke-dasharray="5 4"/></svg>趨勢線與 95% 信賴帶</span>' : "");
  host.after(lg);
};

// 堆疊直方圖：每一欄是一根 100% 的柱子，由下到上依序是各種結果（好的在下、壞的在上，藍到紅）
DRAW.stack = (sec, host) => {
  const d = sec.data, k = d.rows.length, W = wide(host, 560, 640), H = 400, m = { l: 44, r: 16, t: 34, b: d.xlabel ? 74 : 58 };
  const band = (W - m.l - m.r) / d.cols.length, bw = Math.min(84, band * 0.62), ph = H - m.t - m.b, t = j => (k === 1 ? 1 : j / (k - 1));
  const svg = el("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": sec.title }, host);
  [0, 25, 50, 75, 100].forEach(v => { const yy = m.t + ph * (1 - v / 100);
    el("line", { x1: m.l, x2: W - m.r, y1: yy, y2: yy, stroke: v ? "var(--grid)" : "var(--axis)" }, svg);
    el("text", { x: m.l - 8, y: yy + 4, "text-anchor": "end", class: "tick" }, svg, v + "%"); });
  d.cols.forEach((c, i) => { const cx = m.l + band * (i + 0.5); let acc = 0;
    c.p.forEach((v, j) => { const hh = ph * v / 100, y1 = m.t + ph * (1 - acc / 100) - hh; acc += v; if (hh < 1) return;
      el("rect", { x: cx - bw / 2, y: y1 + 1, width: bw, height: Math.max(hh - 2, 1), rx: 3, fill: heat(t(j)) }, svg);
      if (hh >= 20) el("text", { x: cx, y: y1 + hh / 2 + 5, "text-anchor": "middle", "font-size": 14, "font-weight": 600,
        fill: t(j) > 0.3 && t(j) < 0.72 ? (DARK ? "#fff" : "#0b0b0b") : "#fff", style: "font-variant-numeric:tabular-nums" }, svg, Math.round(v) + "%"); });
    el("text", { x: cx, y: m.t - 12, "text-anchor": "middle", class: "xl", "font-weight": 600 }, svg, c.top);
    el("text", { x: cx, y: m.t + ph + 20, "text-anchor": "middle", class: "xl" }, svg, c.label);
    el("text", { x: cx, y: m.t + ph + 38, "text-anchor": "middle", class: "xn" }, svg, c.sub); });
  if (d.xlabel) el("text", { x: m.l + (W - m.l - m.r) / 2, y: H - 8, "text-anchor": "middle", class: "xn" }, svg, d.xlabel);
  const lg = h("div", "legend", null);
  lg.innerHTML = d.rows.map((r, j) => `<span><svg width="14" height="14"><rect x="1" y="1" width="12" height="12" rx="3" fill="${heat(t(j))}"/></svg>${r}</span>`).reverse().join("");
  host.after(lg);
};

// 比率直方圖：每一欄一根柱子，附 95% 信賴區間
DRAW.rate = (sec, host) => {
  const d = sec.data, W = wide(host, 560, 640), H = 340, m = { l: 44, r: 16, t: 34, b: 58 }, ph = H - m.t - m.b;
  const band = (W - m.l - m.r) / d.cols.length, bw = Math.min(84, band * 0.4), y = v => m.t + ph * (1 - v / 100);
  const svg = el("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": sec.title }, host);
  [0, 25, 50, 75, 100].forEach(v => { el("line", { x1: m.l, x2: W - m.r, y1: y(v), y2: y(v), stroke: v ? "var(--grid)" : "var(--axis)" }, svg);
    el("text", { x: m.l - 8, y: y(v) + 4, "text-anchor": "end", class: "tick" }, svg, v + "%"); });
  el("text", { x: m.l, y: m.t - 14, class: "xl", "font-weight": 600 }, svg, d.verdict);
  d.cols.forEach((c, i) => { const cx = m.l + band * (i + 0.5);
    el("path", { d: `M${cx - bw / 2},${y(0)} V${y(c.v) + 4} q0,-4 4,-4 H${cx + bw / 2 - 4} q4,0 4,4 V${y(0)} z`, fill: "var(--series)" }, svg);
    el("line", { x1: cx, x2: cx, y1: y(c.hi), y2: y(c.lo), stroke: "var(--ink)", "stroke-width": 2 }, svg);
    [c.lo, c.hi].forEach(v => el("line", { x1: cx - 9, x2: cx + 9, y1: y(v), y2: y(v), stroke: "var(--ink)", "stroke-width": 2 }, svg));
    el("text", { x: cx + bw / 2 + 10, y: y(c.v) + 5, class: "xl", "font-weight": 700, "font-size": 16 }, svg, Math.round(c.v) + "%");
    el("text", { x: cx, y: m.t + ph + 20, "text-anchor": "middle", class: "xl" }, svg, c.label);
    el("text", { x: cx, y: m.t + ph + 38, "text-anchor": "middle", class: "xn" }, svg, c.sub); });
  const lg = h("div", "legend", null);
  lg.innerHTML = '<span><svg width="14" height="14"><line x1="7" y1="1" x2="7" y2="13" stroke="var(--ink)" stroke-width="2"/><line x1="2" y1="1" x2="12" y2="1" stroke="var(--ink)" stroke-width="2"/><line x1="2" y1="13" x2="12" y2="13" stroke="var(--ink)" stroke-width="2"/></svg>95% 信賴區間</span>';
  host.after(lg);
};

DRAW.compare = (sec, host) => {
  const d = sec.data, W = wide(host, 560, 1000), H = 500, m = { l: 48, r: 20, t: 12, b: 84 };
  const top = Math.ceil(Math.max(...d.flatMap(c => [c.old.p90, c.new.p90])) * 1.08 / 50) * 50;
  const y = v => m.t + (H - m.t - m.b) * (1 - v / top), band = (W - m.l - m.r) / d.length, bw = Math.min(34, band * 0.16);
  const svg = el("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": sec.title }, host);
  for (let v = 0; v <= top; v += 50) { el("line", { x1: m.l, x2: W - m.r, y1: y(v), y2: y(v), stroke: v ? "var(--grid)" : "var(--axis)" }, svg);
    el("text", { x: m.l - 8, y: y(v) + 4, "text-anchor": "end", class: "tick" }, svg, v); }
  el("text", { x: m.l - 8, y: H - m.b + 38, "text-anchor": "end", class: "xn" }, svg, "眾數");
  const groups = []; d.forEach((c, i) => { const g = groups[groups.length - 1]; if (g && g.name === c.group) g.to = i; else groups.push({ name: c.group, from: i, to: i }); });
  groups.forEach((g, gi) => { const x1 = m.l + band * g.from + 8, x2 = m.l + band * (g.to + 1) - 8, yy = H - m.b + 54;
    el("line", { x1, x2, y1: yy, y2: yy, stroke: "var(--axis)", "stroke-width": 1.5 }, svg);
    el("text", { x: (x1 + x2) / 2, y: yy + 18, "text-anchor": "middle", class: "xl", "font-weight": 600 }, svg, g.name);
    if (gi) el("line", { x1: x1 - 8, x2: x1 - 8, y1: m.t, y2: H - m.b, stroke: "var(--axis)", "stroke-dasharray": "3 4" }, svg); });
  // 過去：窄而淡；最近 10 場：寬而實。不畫外框。
  const strip = (side, cx, w, recent) => { const bins = {}; side.pts.forEach(v => { const k = Math.floor(v / BIN); bins[k] = (bins[k] || 0) + 1; });
    const peak = Math.max(...Object.values(bins));
    for (const k in bins) { const lo = Math.max(k * BIN, side.p10), hi = Math.min(k * BIN + BIN, side.p90); if (hi - lo < 1) continue;
      el("rect", { x: cx - w / 2, y: y(hi) + 0.5, width: w, height: Math.max(y(lo) - y(hi) - 1, 1), rx: 2, fill: heat(bins[k] / peak), "fill-opacity": recent ? 1 : 0.6 }, svg); }
    const ym = y(side.mode);
    if (recent) { el("path", { d: `M${cx + w / 2 + 3},${ym} l8,-5 v10 z`, fill: "var(--ink)" }, svg);
      el("text", { x: cx + w / 2 + 14, y: ym + 5, class: "xl", "font-weight": 700, "font-size": 14 }, svg, side.mode); }
    else el("path", { d: `M${cx - w / 2 - 3},${ym} l-7,-4 v8 z`, fill: "var(--muted)" }, svg); };
  d.forEach((c, i) => { const mid = m.l + band * (i + 0.5);
    strip(c.old, mid - bw * 0.8, bw * 0.6, false); strip(c.new, mid + bw * 0.25, bw, true);
    el("text", { x: mid, y: H - m.b + 20, "text-anchor": "middle", class: "xl" }, svg, c.club);
    el("text", { x: mid, y: H - m.b + 38, "text-anchor": "middle", class: "xn" }, svg, `${c.old.mode} → ${c.new.mode}`); });
  const lg = h("div", "legend", null);
  lg.innerHTML = '<span><svg width="12" height="16"><rect x="3" y="1" width="6" height="14" rx="2" fill="var(--muted)" fill-opacity=".6"/></svg>過去（窄）</span><span><svg width="14" height="16"><rect x="1" y="1" width="12" height="14" rx="2" fill="var(--muted)"/></svg>最近 10 場（寬）</span><span><svg width="12" height="14"><path d="M1,7 l9,-5 v10 z" fill="var(--ink)"/></svg>眾數</span><span>色條涵蓋 90% 的球</span>';
  host.after(lg);
};

// 成對直方圖：每組兩根（過去、最近 10 場），可選一條目標線。簡單就好，不在柱子裡再切段。
DRAW.pair = (sec, host) => {
  const d = sec.data, over = d.mode === "over", W = Math.max(host.clientWidth, 320), H = 380, nar = host.clientWidth < 560, m = { l: nar ? 76 : 96, r: nar ? 6 : 16, t: 24, b: d.foot.length ? 78 : 44 }, ph = H - m.t - m.b;
  const step = d.step, top = Math.ceil(Math.max(...d.groups.flatMap(g => [g.old, g.new])) * 1.18 / step) * step, y = v => m.t + ph * (1 - v / top);
  const band = (W - m.l - m.r) / d.groups.length, bw = nar ? Math.min(32, band * 0.36) : Math.min(72, band * 0.24), fmt = v => (over ? "+" + v.toFixed(2) : v.toFixed(1));
  const svg = el("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": sec.title }, host);
  for (let v = 0; v <= top + 1e-9; v += step) { el("line", { x1: m.l, x2: W - m.r, y1: y(v), y2: y(v), stroke: v ? "var(--grid)" : "var(--axis)" }, svg);
    const name = over ? { 0: "Par", 1: "Bogey +1", 2: "Double +2", 3: "Triple +3" }[v] : null;      // 整數刻度用高爾夫的講法
    el("text", { x: m.l - 8, y: y(v) + 4, "text-anchor": "end", class: name ? "xl" : "tick" }, svg, name || (over ? "+" + v.toFixed(1) : v + d.unit)); }
  d.foot.forEach(([t, dy]) => el("text", { x: m.l - 8, y: m.t + ph + dy, "text-anchor": "end", class: "xn" }, svg, t));
  if (d.target != null) el("line", { x1: m.l, x2: W - m.r, y1: y(d.target), y2: y(d.target), stroke: "var(--ink)", "stroke-width": 1.75, "stroke-dasharray": "7 5" }, svg);
  const bar = (cx, v, recent) => { el("path", { d: `M${cx - bw / 2},${y(0)} V${y(v) + 4} q0,-4 4,-4 H${cx + bw / 2 - 4} q4,0 4,4 V${y(0)} z`, fill: "var(--series)", "fill-opacity": recent ? 1 : 0.42 }, svg);
    el("text", { x: cx, y: y(v) - 8, "text-anchor": "middle", class: "xl", "font-weight": recent ? 700 : 400, "font-size": nar ? (recent ? 13 : 11) : (recent ? 17 : 13) }, svg, fmt(v)); };
  d.groups.forEach((g, i) => { const mid = m.l + band * (i + 0.5);
    bar(mid - bw * 0.6, g.old, false); bar(mid + bw * 0.6, g.new, true);
    el("text", { x: mid, y: m.t + ph + 20, "text-anchor": "middle", class: "xl", "font-weight": 600 }, svg, g.label);
    (g.foot || []).forEach((t, k) => el("text", Object.assign({ x: mid, y: m.t + ph + d.foot[k][1], "text-anchor": "middle", class: "xn" }, nar ? { "font-size": 11 } : {}), svg, nar ? t.replace(/ → /, "→") : t)); });
  const lg = h("div", "legend", null), sw = (o, t) => `<span><svg width="14" height="14"><rect x="1" y="1" width="12" height="12" rx="3" fill="var(--series)" fill-opacity="${o}"/></svg>${t}</span>`;
  lg.innerHTML = sw(0.42, "過去") + sw(1, "最近 10 場") + (d.target != null ? `<span><svg width="20" height="14"><line x1="1" y1="7" x2="19" y2="7" stroke="var(--ink)" stroke-width="1.75" stroke-dasharray="5 4"/></svg>${d.targetLabel}</span>` : "") + (d.legendNote ? `<span>${d.legendNote}</span>` : "");
  host.after(lg);
};

// 推桿：每個月三根柱子，18 洞裡一推、兩推、三推以上各幾洞
DRAW.putts = (sec, host) => {
  const d = sec.data, mo = d.months, n = mo.length, W = wide(host, 560, 1000), H = 400, m = { l: 48, r: 16, t: 62, b: 58 }, ph = H - m.t - m.b;
  const top = Math.ceil(Math.max(...mo.flatMap(p => p.c)) / 3) * 3, y = v => m.t + ph * (1 - v / top);
  const band = (W - m.l - m.r) / n, bw = Math.min(22, band * 0.24), col = [heat(0), heat(0.5), heat(1)];
  const read = h("div", "read", host); read.textContent = " ";
  const svg = el("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": sec.title }, host);
  for (let v = 0; v <= top; v += 3) { el("line", { x1: m.l, x2: W - m.r, y1: y(v), y2: y(v), stroke: v ? "var(--grid)" : "var(--axis)" }, svg);
    el("text", { x: m.l - 8, y: y(v) + 4, "text-anchor": "end", class: "tick" }, svg, v + " 洞"); }
  mo.forEach((p, i) => { const mid = m.l + band * (i + 0.5), g = el("g", {}, svg);
    p.c.forEach((v, j) => { const cx = mid + (j - 1) * (bw + 3);
      el("path", { d: `M${cx - bw / 2},${y(0)} V${y(v) + 3} q0,-3 3,-3 H${cx + bw / 2 - 3} q3,0 3,3 V${y(0)} z`, fill: col[j] }, g);
      el("text", { x: cx, y: y(v) - 5, "text-anchor": "middle", class: "xn" }, g, Math.round(v)); });
    el("text", { x: mid, y: m.t + ph + 20, "text-anchor": "middle", class: "xl" }, svg, p.label);
    el("text", { x: mid, y: m.t + ph + 38, "text-anchor": "middle", class: "xn" }, svg, `每洞 ${p.avg.toFixed(2)}`);
    const hit = el("rect", { x: mid - band / 2, y: m.t, width: band, height: ph, fill: "transparent" }, svg);
    hit.addEventListener("mouseenter", () => { g.setAttribute("opacity", 0.8); read.textContent = `${p.label}（${p.rounds} 場）　一推 ${p.c[0]} 洞・兩推 ${p.c[1]} 洞・三推以上 ${p.c[2]} 洞　每洞平均 ${p.avg.toFixed(2)} 推`; });
    hit.addEventListener("mouseleave", () => { g.removeAttribute("opacity"); read.textContent = " "; }); });
  const tr = d.trend;
  el("text", { x: m.l, y: 20, class: "xl", "font-weight": 600 }, svg, `三推以上：每 10 場 ${tr.per10 > 0 ? "+" : ""}${tr.per10} 洞` + (tr.sig ? "" : "（未達統計顯著）"));
  el("text", { x: W - m.r, y: 30, "text-anchor": "end", "font-size": 28, "font-weight": 700, fill: "var(--ink)", style: "font-variant-numeric:tabular-nums" }, svg, d.recent.toFixed(2));
  el("text", { x: W - m.r - 78, y: 18, "text-anchor": "end", class: "xn" }, svg, "最近 10 場每洞平均推桿");
  el("text", { x: W - m.r - 78, y: 35, "text-anchor": "end", class: "xn" }, svg, `目標 ${d.target.toFixed(1)} 以下，還差 ${(d.recent - d.target).toFixed(2)}`);
  const lg = h("div", "legend", null), sw = (c, t) => `<span><svg width="14" height="14"><rect x="1" y="1" width="12" height="12" rx="3" fill="${c}"/></svg>${t}</span>`;
  lg.innerHTML = sw(col[0], "一推") + sw(col[1], "兩推") + sw(col[2], "三推以上") + "<span>柱子高度：換算成 18 洞裡有幾洞</span>";
  host.after(lg);
};

