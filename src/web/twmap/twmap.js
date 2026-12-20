/* 台灣地圖（自己畫的縣市界 REPORT.tw，離線，不載入任何外部圖磚）：桿弟選球場和成績「球場」頁共用的元件，只有這兩頁載入（src/web/twmap/）。
   TWM.make(host, o)：在 host 裡畫一張可以拖、兩指縮放、滾輪縮放的地圖，球場是小點（實心＝每一洞都有位置、半實心＝部分、空心＝只記 GPS），拉遠時照縣市、四大區域合成標籤。
   o：{ agg 拉遠時合成標籤, legend 要不要圖例, gps() 目前定位, onPin(簡稱), onAgg(kind, key), onAll() }；狀態在 m.st：{ pins:[{s, p:[x,y], lv, z 區域, co 縣市, on, lab 標籤, cls 另外加的 class}], sel, focus, reg, co, cardH }。
   地圖的視窗單位是公里（x 向東、y 向南，和 src/report/twmap.py 的投影一樣）。 */
const TWM = (() => {
  const NS = "http://www.w3.org/2000/svg", T = (typeof REPORT !== "undefined" && REPORT.tw) || { c: [], reg: {} };
  const hh = (t, c, p, x) => { const e = document.createElement(t); if (c) e.className = c; if (x != null) e.textContent = x; if (p) p.appendChild(e); return e; };
  const ss = (t, a, p) => { const e = document.createElementNS(NS, t); for (const k in a) e.setAttribute(k, a[k]); if (p) p.appendChild(e); return e; };
  const xy = (lat, lon) => [(lon - 119.25) * 101.9, (25.45 - lat) * 110.57], TWV = [0, 0, 290, 400], short = co => String(co || "").replace(/[市縣]$/, "");
  const kmBetween = (a, b) => Math.hypot((a.lat - b[0]) * 111.2, (a.lon - b[1]) * 111.2 * Math.cos(a.lat * Math.PI / 180));
  const make = (host, o) => {
    o = o || {}; host.classList.add("tw-map"); const st = { pins: [], sel: "", focus: false, reg: "", co: "", cardH: 0 }, m = { st, el: host, xy, short, TWV };
    const svg = ss("svg", { preserveAspectRatio: "xMidYMid meet" }, host), gL = ss("g", { class: "ld" }, svg), gC = ss("g", { class: "cl" }, svg), gD = ss("g", {}, svg), gM = ss("g", {}, svg), gMe = ss("g", { class: "me" }, svg);
    const tl = hh("div", "tw-tl", host), bAll = hh("button", "", tl, "⤢ 全台"); bAll.type = "button"; let bMe = null;
    const lg = o.legend ? hh("div", "tw-lg", host) : null; if (lg) lg.innerHTML = `<span><i class="k2"></i>有球洞圖</span><span><i class="k1"></i>部分</span><span><i class="k0"></i>只記 GPS</span>`;
    const paths = T.c.map(c => { const p = ss("path", { d: c.d }, gL); p.dataset.co = c.n; return [c, p]; });
    let V = TWV.slice(), anim = 0, dragged = false, tapT = -1e9; m.V = () => V;
    const size = () => { const r = host.getBoundingClientRect(); return [Math.max(1, r.width), Math.max(1, r.height)]; }; m.size = size;
    const kpx = () => { const [w, h] = size(); return Math.min(w / V[2], h / V[3]); }; m.kpx = kpx;
    let byUser = false, vT = 0; const notify = () => { clearTimeout(vT); vT = setTimeout(() => { const u = byUser; byUser = false; if (o.onView) o.onView(u); }, 250); };
    const setV = v => { const [w, h] = size(), a = w / h; let [x, y, vw, vh] = v; if (vw / vh > a) { const nh = vw / a; y -= (nh - vh) / 2; vh = nh; } else { const nw = vh * a; x -= (nw - vw) / 2; vw = nw; } V = [x, y, vw, vh]; svg.setAttribute("viewBox", V.join(" ")); notify(); }; m.setV = setV;
    m.fit = (pts, padPx = 40, minKm = 18) => { if (!pts.length) pts = [[0, 0], [290, 400]]; const x0 = Math.min(...pts.map(p => p[0])), x1 = Math.max(...pts.map(p => p[0])), y0 = Math.min(...pts.map(p => p[1])), y1 = Math.max(...pts.map(p => p[1])), cx = (x0 + x1) / 2, cy = (y0 + y1) / 2, w = Math.max(x1 - x0, minKm), h = Math.max(y1 - y0, minKm), [W, H] = size(), k = Math.min((W - 2 * padPx) / w, (H - 2 * padPx - st.cardH) / h), vw = W / k, vh = H / k; return [cx - vw / 2, cy - vh / 2 + st.cardH / 2 / k, vw, vh]; };
    m.go = (to, ms = 320) => { cancelAnimationFrame(anim); const from = V.slice(), t0 = performance.now(), rm = matchMedia("(prefers-reduced-motion: reduce)").matches; if (rm || ms === 0) { setV(to); m.draw(); return; } const step = t => { const u = Math.min(1, (t - t0) / ms), e = 1 - Math.pow(1 - u, 3); setV(from.map((a, i) => a + (to[i] - a) * e)); m.draw(); if (u < 1) anim = requestAnimationFrame(step); }; anim = requestAnimationFrame(step); };
    m.all = ms => m.go(m.fit([[26, 10], [312, 392]], 4), ms);
    m.near = () => { const g = o.gps && o.gps(); if (!g) return; const [x, y] = xy(g.lat, g.lon), near = st.pins.slice().sort((a, b) => kmBetween(g, a.ll) - kmBetween(g, b.ll)).slice(0, 4).map(c => c.p); m.go(m.fit([[x, y], ...near], 40, 20)); };
    m.draw = () => {
      const k = kpx(), P0 = st.pins.filter(c => c.p), focus = st.focus, lvlAgg = !o.agg || focus ? 0 : k < 1.15 ? 2 : k < 4.2 ? 1 : 0, g = o.gps && o.gps();
      paths.forEach(([c, p]) => { const hot = st.co ? c.n === st.co : st.reg && st.reg !== "國外" ? c.rg === st.reg : true; p.classList.toggle("dim", !hot); });
      gC.replaceChildren(); gD.replaceChildren(); gM.replaceChildren(); gMe.replaceChildren(); const hits = m.hits = [], ox = -V[0] * k, oy = -V[1] * k, S = Math.min(1.4, Math.max(1, 1 + (k - 3) / 20));
      if (!lvlAgg && o.counties !== false) T.c.forEach(c => { const t = ss("text", { x: 0, y: 0, "text-anchor": "middle", transform: `translate(${c.c[0]},${c.c[1]}) scale(${1 / k})` }, gC); t.textContent = c.n; });
      if (lvlAgg) {
        P0.forEach(c => ss("circle", { class: "dot", cx: c.p[0], cy: c.p[1], r: 2.2 / k }, gD));
        const keyOf = c => lvlAgg === 2 ? c.z : c.co, groups = {};
        P0.forEach(c => { if (st.reg && lvlAgg === 1 && c.z !== st.reg) return; (groups[keyOf(c)] = groups[keyOf(c)] || []).push(c); });
        const SEA = { 北部: [118, 40], 中部: [62, 175], 南部: [70, 300], 東部: [296, 215] };
        const G = Object.entries(groups).map(([key, cs]) => { const cx0 = cs.reduce((a, c) => a + c.p[0], 0) / cs.length, cy0 = cs.reduce((a, c) => a + c.p[1], 0) / cs.length, [x, y] = lvlAgg === 2 && SEA[key] ? SEA[key] : [cx0, cy0], lab = lvlAgg === 2 ? key : short(key); return { key, cs, x: x * k, y: y * k, w: lab.length * 15 + String(cs.length).length * 9 + 22, hh: 30, lab, ax: cx0 * k, ay: cy0 * k }; });
        for (let it = 0; it < 60; it++) for (let i = 0; i < G.length; i++) for (let j = i + 1; j < G.length; j++) { const a = G[i], b = G[j], dx = b.x - a.x, dy = b.y - a.y, ox = (a.w + b.w) / 2 + 4 - Math.abs(dx), oy = (a.hh + b.hh) / 2 + 4 - Math.abs(dy); if (ox > 0 && oy > 0) { if (oy < ox) { const mv = oy / 2 * (dy < 0 ? -1 : 1) || oy / 2; a.y -= mv; b.y += mv; } else { const mv = ox / 2 * (dx < 0 ? -1 : 1) || ox / 2; a.x -= mv; b.x += mv; } } }
        G.forEach(q => { if (Math.hypot(q.x - q.ax, q.y - q.ay) > 18) ss("line", { class: "ld2", x1: q.ax / k, y1: q.ay / k, x2: q.x / k, y2: q.y / k, "stroke-width": 1.5 / k }, gM); });
        G.forEach(q => { const ga = ss("g", { class: "ag", transform: `translate(${q.x / k},${q.y / k}) scale(${1 / k})` }, gM); ga.dataset.key = q.key; hits.push({ r: [q.x + ox - q.w / 2 - 6, q.y + oy - 22, q.w + 12, 44], f: () => o.onAgg && o.onAgg(lvlAgg === 2 ? "z" : "co", q.key) }); ss("rect", { x: -q.w / 2, y: -15, width: q.w, height: 30, rx: 8 }, ga); const t = ss("text", { x: 0, y: 5, "text-anchor": "middle" }, ga); t.innerHTML = `${q.lab} <tspan class="num">${q.cs.length}</tspan>`; ga.addEventListener("click", e => { e.stopPropagation(); if (dragged || performance.now() - tapT < 700) return; o.onAgg && o.onAgg(lvlAgg === 2 ? "z" : "co", q.key); }); });
      } else {
        const P = P0.map(c => ({ c, x: c.p[0] * k, y: c.p[1] * k, on: c.on })).filter(q => !focus || q.on || q.c.s === st.sel), pr = q => (q.c.s === st.sel ? 0 : 1) + (q.on ? 0 : 2) + (2 - q.c.lv) * 0.1;
        P.sort((a, b) => pr(b) - pr(a));
        const boxes = [], [W] = size(), vx = V[0] * k, put = (x, y, w, h) => { if (boxes.some(b => x < b[0] + b[2] && b[0] < x + w && y < b[1] + b[3] && b[1] < y + h)) return false; boxes.push([x, y, w, h]); return true; };
        P.forEach(q => boxes.push([q.x - 7 * S, q.y - 7 * S, 14 * S, 14 * S]));
        const labs = new Map(); P.slice().reverse().forEach(q => { if (!q.on && q.c.s !== st.sel) return; const sel = q.c.s === st.sel, fs = (sel ? 15 : 13) * S, w = (q.c.lab || q.c.s).length * fs * 0.92 + 4, h = fs + 4, d0 = 9 * S, right = q.x + d0 + w - vx < W - 4, c1 = right ? [q.x + d0, q.y - h / 2] : [q.x - d0 - w, q.y - h / 2], c2 = right ? [q.x - d0 - w, q.y - h / 2] : [q.x + d0, q.y - h / 2], c3 = [q.x - w / 2, q.y - d0 - h], pick = [c1, c2, c3].find(c => put(c[0], c[1], w, h)); if (pick || sel) labs.set(q.c.s, pick || c1); });
        P.forEach(q => { const c = q.c, sel = c.s === st.sel, gg = ss("g", { class: `pn l${c.lv}${c.cls ? " " + c.cls : ""}${sel ? " sel" : ""}${q.on ? "" : " mute"}`, transform: `translate(${c.p[0]},${c.p[1]}) scale(${S / k})` }, gM); gg.dataset.s = c.s; ss("circle", { class: "hit", r: 22 / S }, gg); const L = labs.get(c.s); hits.push({ c: [q.x + ox, q.y + oy, 22], r: L ? [L[0] + ox - 4, L[1] + oy - 6, (c.lab || c.s).length * (sel ? 15 : 13) * S * 0.92 + 12, (sel ? 15 : 13) * S + 16] : null, f: () => o.onPin && o.onPin(c.s) }); gg.addEventListener("click", e => { e.stopPropagation(); if (dragged || performance.now() - tapT < 700) return; o.onPin && o.onPin(c.s); }); ss("circle", { class: "o", r: sel ? 9 : c.lv === 2 ? 6 : 5.5 }, gg); if (c.lv === 1 && !sel) ss("path", { class: "hf", d: "M0,-5.5A5.5,5.5 0 0 1 0,5.5Z" }, gg); if (L) { const t = ss("text", { x: (L[0] - q.x) / S, y: (L[1] - q.y) / S + (sel ? 15 : 13) - 1 }, gg); t.textContent = c.lab || c.s; } });
      }
      if (g) { const [x, y] = xy(g.lat, g.lon), gm = ss("g", { transform: `translate(${x},${y}) scale(${1 / k})` }, gMe); ss("circle", { class: "h", r: 14 }, gm); ss("circle", { class: "c", r: 6 }, gm); }
      host.classList.toggle("tw-card", !!st.cardH); if (bMe) bMe.style.display = g ? "" : "none";
    };
    bMe = hh("button", "", tl, "◎ 我附近"); bMe.type = "button"; bMe.addEventListener("click", () => m.near());
    bAll.addEventListener("click", () => { if (o.onAll) o.onAll(); else m.all(); });
    /* 拖、兩指縮放（以兩指中點為中心，同時可平移）、滾輪、雙擊：每個 pointermove 都更新，畫面用 rAF 合併；縮放範圍 6 公里寬到全台整張 */
    const maxW = () => Math.max(400, m.fit([[26, 10], [312, 392]], 4)[2]), clampW = w => Math.min(maxW(), Math.max(6, w));
    const zoomAt = (px, py, nw) => { const r = host.getBoundingClientRect(), k = kpx(), wx = V[0] + (px - r.left) / k, wy = V[1] + (py - r.top) / k; nw = clampW(nw); const nh = V[3] * nw / V[2]; setV([wx - (px - r.left) * nw / r.width, wy - (py - r.top) * nh / r.height, nw, nh]); };
    let raf = 0; const redraw = () => { if (raf) return; raf = requestAnimationFrame(() => { raf = 0; m.draw(); }); };
    const pts = new Map(); let p0 = null;
    const cap = id => { try { host.setPointerCapture(id); } catch (er) {} };
    host.addEventListener("pointerdown", e => { if (e.target.closest(".cpk-card,.tw-tl")) return; cancelAnimationFrame(anim); if (e.isPrimary) pts.clear(); pts.set(e.pointerId, [e.clientX, e.clientY]); if (pts.size > 1) { dragged = true; pts.forEach((v, id) => cap(id)); } else dragged = false; p0 = { V: V.slice(), pts: new Map(pts) }; });
    host.addEventListener("pointermove", e => { if (!pts.has(e.pointerId)) return; pts.set(e.pointerId, [e.clientX, e.clientY]); const k = p0.V && Math.min(host.getBoundingClientRect().width / p0.V[2], host.getBoundingClientRect().height / p0.V[3]), A = [...p0.pts.values()], B = [...pts.values()]; if (A.length !== B.length) { p0 = { V: V.slice(), pts: new Map(pts) }; return; }
      if (B.length === 1) { const dx = B[0][0] - A[0][0], dy = B[0][1] - A[0][1]; if (!dragged && Math.hypot(dx, dy) < 6) return; if (!dragged) cap(e.pointerId); dragged = true; byUser = true; setV([p0.V[0] - dx / k, p0.V[1] - dy / k, p0.V[2], p0.V[3]]); redraw(); }
      else if (B.length === 2) { dragged = true; byUser = true; const da = Math.hypot(A[0][0] - A[1][0], A[0][1] - A[1][1]), db = Math.hypot(B[0][0] - B[1][0], B[0][1] - B[1][1]), f = da / Math.max(db, 1), r = host.getBoundingClientRect(), mx = (A[0][0] + A[1][0]) / 2 - r.left, my = (A[0][1] + A[1][1]) / 2 - r.top, wx = p0.V[0] + mx / k, wy = p0.V[1] + my / k, nw = clampW(p0.V[2] * f), nh = p0.V[3] * nw / p0.V[2], nx = (B[0][0] + B[1][0]) / 2 - r.left, ny = (B[0][1] + B[1][1]) / 2 - r.top; setV([wx - nx * nw / r.width, wy - ny * nh / r.height, nw, nh]); redraw(); } });
    const tap = (x, y) => { const r = host.getBoundingClientRect(), px = x - r.left, py = y - r.top, H = m.hits || [], inR = (q, b) => q && px >= q[0] && px <= q[0] + q[2] && py >= q[1] && py <= q[1] + q[3]; let best = null, bd = 1e9; H.forEach(h => { let d = 1e9; if (h.c) d = Math.hypot(px - h.c[0], py - h.c[1]) <= h.c[2] ? Math.hypot(px - h.c[0], py - h.c[1]) : 1e9; if (inR(h.r)) d = -1; if (d < bd) { bd = d; best = h; } }); tapT = performance.now(); if (best) best.f(); else if (o.onBlank) o.onBlank(); };
    svg.addEventListener("click", () => { if (!dragged && performance.now() - tapT > 700 && o.onBlank) o.onBlank(); });
    const up = e => { const one = pts.size === 1 && pts.has(e.pointerId) && !dragged && e.type === "pointerup"; pts.delete(e.pointerId); p0 = { V: V.slice(), pts: new Map(pts) }; if (one && e.target.closest && !e.target.closest(".cpk-card,.tw-tl")) tap(e.clientX, e.clientY); else if (dragged) m.draw(); setTimeout(() => { if (!pts.size) dragged = false; }, 0); };
    host.addEventListener("pointerup", up); host.addEventListener("pointercancel", up);
    ["gesturestart", "gesturechange", "gestureend"].forEach(t => host.addEventListener(t, e => e.preventDefault()));
    host.addEventListener("wheel", e => { e.preventDefault(); byUser = true; zoomAt(e.clientX, e.clientY, V[2] * Math.exp(e.deltaY * 0.0015)); redraw(); }, { passive: false });
    host.addEventListener("dblclick", e => { if (e.target.closest(".cpk-card,.tw-tl,.pn,.ag")) return; e.preventDefault(); byUser = true; const to = V.slice(), r = host.getBoundingClientRect(), k = kpx(), nw = clampW(V[2] / 2), nh = V[3] * nw / V[2], wx = V[0] + (e.clientX - r.left) / k, wy = V[1] + (e.clientY - r.top) / k; m.go([wx - (e.clientX - r.left) * nw / r.width, wy - (e.clientY - r.top) * nh / r.height, nw, nh], 220); });
    m.isDragged = () => dragged; m.zoomed = () => V[2] < m.fit([[26, 10], [312, 392]], 4)[2] * 0.8; m.o = o; setV(TWV);
    return m;
  };
  return { make, xy, short, kmBetween };
})();
