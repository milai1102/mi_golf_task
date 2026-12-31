DRAW.trend = (sec, host) => {
  const d = sec.data, o = Object.assign({ unit: " 推", step: 5, line: "近 5 場平均", dot: "每一場" }, sec.opts), tr = o.trend, n = d.length;
  const W = Math.max(host.clientWidth, 320), H = 370, m = { l: 46, r: 58, t: 34, b: 40 };
  if (o.lead) h("div", "trlead", host, o.lead); const read = h("div", "read", host); read.textContent = " ";
  const vals = d.map(p => p.v).concat(tr ? tr.band.flat() : []);
  const lo = Math.floor(Math.min(...vals) / o.step) * o.step, hi = Math.ceil(Math.max(...vals) / o.step) * o.step;
  const x = i => m.l + (W - m.l - m.r) * i / (n - 1), y = v => m.t + (H - m.t - m.b) * (1 - (v - lo) / (hi - lo));
  const svg = el("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": sec.title }, host);
  for (let v = lo; v <= hi; v += o.step) { el("line", { x1: m.l, x2: W - m.r, y1: y(v), y2: y(v), stroke: v === lo ? "var(--axis)" : "var(--grid)" }, svg);
    el("text", { x: m.l - 8, y: y(v) + 4, "text-anchor": "end", class: "tick" }, svg, v); }
  let lastX = -99, lastM = "";
  d.forEach((p, i) => { const mm = p.date.slice(0, 7); if (mm !== lastM && x(i) - lastX > 84) {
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

// 成對直方圖：每組兩根（過去、最近 10 場），可選一條目標線。簡單就好，不在柱子裡再切段。
DRAW.pair = (sec, host) => {
  const d = sec.data, over = d.mode === "over", W = Math.max(host.clientWidth, 320), H = 380, nar = host.clientWidth < 560, m = { l: nar ? 90 : 96, r: nar ? 6 : 16, t: 24, b: d.foot.length ? (nar ? 104 : 78) : 44 }, ph = H - m.t - m.b;
  const step = d.step, top = Math.ceil(Math.max(...d.groups.flatMap(g => [g.old, g.new])) * 1.18 / step) * step, y = v => m.t + ph * (1 - v / top);
  const band = (W - m.l - m.r) / d.groups.length, bw = nar ? Math.min(32, band * 0.36) : Math.min(72, band * 0.24), fmt = v => (over ? "+" + v.toFixed(2) : v.toFixed(1));
  const svg = el("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": sec.title }, host);
  for (let v = 0; v <= top + 1e-9; v += step) { el("line", { x1: m.l, x2: W - m.r, y1: y(v), y2: y(v), stroke: v ? "var(--grid)" : "var(--axis)" }, svg);
    const name = over ? { 0: "Par", 1: "Bogey +1", 2: "Double +2", 3: "Triple +3" }[v] : null;      // 整數刻度用高爾夫的講法
    el("text", { x: m.l - 8, y: y(v) + 4, "text-anchor": "end", class: name ? "xl" : "tick" }, svg, name || (over ? "+" + v.toFixed(1) : v + d.unit)); }
  d.foot.forEach(([t, dy]) => el("text", { x: m.l - 8, y: m.t + ph + dy + (nar ? 4 + (dy > 50 ? 5 : 0) : 0), "text-anchor": "end", class: "xn" }, svg, t));
  if (d.target != null) el("line", { x1: m.l, x2: W - m.r, y1: y(d.target), y2: y(d.target), stroke: "var(--ink)", "stroke-width": 1.75, "stroke-dasharray": "7 5" }, svg);
  const bar = (cx, v, recent) => { el("path", { d: `M${cx - bw / 2},${y(0)} V${y(v) + 4} q0,-4 4,-4 H${cx + bw / 2 - 4} q4,0 4,4 V${y(0)} z`, fill: "var(--series)", "fill-opacity": recent ? 1 : 0.42 }, svg);
    el("text", { x: cx, y: y(v) - 8, "text-anchor": "middle", class: "xl", "font-weight": recent ? 700 : 400, style: "font-size:" + (nar ? (recent ? 14 : 13) : (recent ? 17 : 13)) + "px" }, svg, fmt(v)); };
  d.groups.forEach((g, i) => { const mid = m.l + band * (i + 0.5);
    bar(mid - bw * 0.6, g.old, false); bar(mid + bw * 0.6, g.new, true);
    el("text", { x: mid, y: m.t + ph + 20, "text-anchor": "middle", class: "xl", "font-weight": 600 }, svg, g.label);
    (g.foot || []).forEach((t, k) => (nar ? t.split(/(?=→ )/) : [t]).forEach((q, j) => el("text", { x: mid, y: m.t + ph + d.foot[k][1] + (nar ? 4 + k * 5 : 0) + j * 21, "text-anchor": "middle", class: "xn" }, svg, q.trim().replace("→ ", "→")))); });
  const lg = h("div", "legend", null), sw = (o, t) => `<span><svg width="14" height="14"><rect x="1" y="1" width="12" height="12" rx="3" fill="var(--series)" fill-opacity="${o}"/></svg>${t}</span>`;
  lg.innerHTML = sw(0.42, "過去") + sw(1, "最近 10 場") + (d.target != null ? `<span><svg width="20" height="14"><line x1="1" y1="7" x2="19" y2="7" stroke="var(--ink)" stroke-width="1.75" stroke-dasharray="5 4"/></svg>${d.targetLabel}</span>` : "") + (d.legendNote ? `<span>${d.legendNote}</span>` : "");
  host.after(lg);
};

