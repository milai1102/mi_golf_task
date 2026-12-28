DRAW.boxH = (sec, host) => {
  const d = sec.data, W = Math.max(host.clientWidth, 300), RH = 52, GH = 30, AX = 30, mL = 72, mR = 68;
  const all = d.flatMap(x => x.pts).sort((p, q) => p - q), top = Math.ceil(all[Math.floor(all.length * 0.997)] * 1.02 / 50) * 50;
  const x = v => mL + (W - mL - mR) * v / top;
  const rows = []; let yy = AX; d.forEach((c, i) => { const prev = d[i - 1]; if (!prev || prev.group !== c.group) { rows.push({ g: c.group, c, y: yy }); yy += GH; } rows.push({ c, i, y: yy }); yy += RH; });
  const H = yy + 4, svg = el("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": sec.title }, host), tip = h("div", "tip", host);
  const T = (xx, y, t, o, p) => el("text", Object.assign({ x: xx, y, "font-size": 16, fill: "var(--muted)" }, o || {}), p || svg, t);
  const arrow = (tx, now, base, good) => { if (now != null && Math.abs(now - base) >= 3) { const up = now > base, sp = el("tspan", { dx: 2, fill: good ? (up ? "var(--up)" : "var(--down)") : "var(--muted)" }, tx); sp.textContent = up ? "▲" : "▼"; } };
  for (let v = 0; v <= top; v += 50) { el("line", { x1: x(v), x2: x(v), y1: AX - 4, y2: H - 4, stroke: v ? "var(--grid)" : "var(--axis)", "stroke-width": 1 }, svg); T(x(v), 17, v, { "text-anchor": v === 0 ? "start" : "middle" }); }
  T(W - 2, 17, "成功率", { "text-anchor": "end" });
  rows.forEach(r => {
    const c = r.c;
    if (r.g) { T(4, r.y + 19, r.g, { "font-size": 17, "font-weight": 700, fill: "var(--ink)" }); el("line", { x1: 4, x2: W - 4, y1: r.y + 27, y2: r.y + 27, stroke: "var(--axis)", "stroke-width": 1 }, svg);
      const gc = d.find(x => x.group === r.g && x.grouped); if (gc) { const c = gc /* 切球用的桿共用一個「切上果嶺」的比例，寫在這一種的標題右邊（挖起桿裡沒有拿來切球的 P 照樣有自己的成功率） */, tx = T(W - 2, r.y + 19, "切上果嶺 " + c.success + "%", { "text-anchor": "end", "font-size": 16, "font-weight": 700, fill: "var(--ink)" }); arrow(tx, c.success10, c.success, true); } return; }
    const g = el("g", {}, svg), cy = r.y + RH / 2 - 2, bh = 10;
    const bins = {}; c.pts.forEach(v => { const k = Math.floor(v / BIN); bins[k] = (bins[k] || 0) + 1; });
    const peak = Math.max(...Object.values(bins));
    c.pts.forEach((v, k) => { if (v > top) return; const rr = Math.sin(k * 12.9898 + r.i * 78.233) * 43758.5453, j = rr - Math.floor(rr), inside = v >= OK * c.mode;
      el("circle", { cx: x(v), cy: cy - 17 + j * 34, r: 2, fill: inside ? prob(bins[Math.floor(v / BIN)] / peak) : "var(--ink2)", "fill-opacity": inside ? 0.7 : 0.25 }, g); });
    let xe = x(Math.min(c.p95, top));
    for (const k in bins) { const lo = Math.max(k * BIN, OK * c.mode), hi = Math.min(k * BIN + BIN, c.p95); if (hi - lo < 1) continue;
      el("rect", { x: x(lo) + 0.5, y: cy - bh / 2, width: Math.max(x(hi) - x(lo) - 1, 1), height: bh, rx: 2, fill: prob(bins[k] / peak) }, g); }
    el("line", { x1: x(c.med), x2: x(c.med), y1: cy - bh / 2 - 4, y2: cy + bh / 2 + 4, stroke: "var(--ink)", "stroke-width": 2 }, g);
    const lab = el("text", { x: 0, y: cy + 5, "font-size": 16, "font-weight": 800, fill: "var(--ink)" }, g), t1 = el("tspan", {}, lab); t1.textContent = c.mode;
    const lw = 38, right = xe + 6 + lw <= W - mR + 6;
    if (right) lab.setAttribute("x", xe + 6); else { lab.setAttribute("x", x(OK * c.mode) - 6); lab.setAttribute("text-anchor", "end"); }
    T(4, r.y + 20, c.club, { "font-size": 16, "font-weight": 700, fill: "var(--ink)" }, g); T(4, r.y + 40, c.share + "%使用", {}, g);
    if (!c.grouped) { const tx = T(W - 2, r.y + 20, c.success + "%", { "text-anchor": "end", "font-size": 16, "font-weight": 700, fill: "var(--ink)" }, g); arrow(tx, c.success10, c.success, true); }
    T(W - 2, r.y + 40, c.n + " 桿", { "text-anchor": "end" }, g);
    const hit = el("rect", { x: 0, y: r.y, width: W, height: RH, fill: "transparent" }, svg);
    hit.addEventListener("click", () => { tip.replaceChildren(); h("b", "", tip, `${c.club}（${c.n} 桿）`);
      [["眾數（最常打出）", c.mode + " 碼"], ["中位數", c.med + " 碼"], ["平均", c.mean + " 碼"], ["5%～95%", c.p5 + "～" + c.p95 + " 碼"], [c.grouped ? "一次上果嶺（整組）" : "成功率", c.success + "%"]].forEach(([k, v]) => { const q = h("div", "", tip); h("span", "", q, k); h("span", "", q, v); });
      tip.style.display = "block"; tip.style.left = Math.max(4, W - tip.offsetWidth - 8) + "px"; tip.style.top = (r.y + RH) + "px"; clearTimeout(tip._t); tip._t = setTimeout(() => (tip.style.display = "none"), 3500); });
  });
  boxLegend(host); const lg = host.nextSibling; if (lg && lg.classList.contains("legend")) lg.firstChild.nextSibling && (lg.innerHTML = lg.innerHTML.replace("中位數（小字）", "中位數（點一列看全部數字）"));
};
