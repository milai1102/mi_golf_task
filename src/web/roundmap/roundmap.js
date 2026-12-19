/* 成績 → 場次 → 一場的明細裡的「揮桿圖」和「開球」（使用者 2026-12-19：揮桿圖還是舊版地圖，要和桿弟同一種球洞圖；開球改成一張散布圖）。
   只有成績的場次頁（index.html）載入。球場資料和桿弟同一份：data/course_model/<簡稱>.txt（選到的那一座才讀），
   用 CD.parse／CD.toCaddie 轉成球洞的圖框和多邊形，用 TERR3.draw 畫單洞插畫（一座島、一種綠、種上去的樹、島外安靜的底色）。
   場次裡每一桿的座標是舊的圖框（Garmin 的圖框或桿弟的圖框，兩種都可能），所以先換成經緯度、再換進新的圖框；沒有球場資料的洞退回示意洞或只畫底色。
   揮桿圖：每一洞一張，左右滑；打過的桿畫法和桿弟一樣（白線＋深色外框、綠色圈圈裡寫第幾桿）。
   開球：這一場所有 Par 4、5 的一號木桿開球放在同一張扇形散布圖上（發球台在下方中心，往上是距離，左右是偏離路線）。 */
const RMAP = (() => {
  const YD = 1.09361, MLAT = 110540, mlon = lat => 111320 * Math.cos(lat * Math.PI / 180), MODELS = {};
  const MIN_W = 320;

  /* ---------- 球場資料（和桿弟同一份檔，一座只讀一次） ---------- */
  const loadModel = short => MODELS[short] || (MODELS[short] = (async () => {
    try { if (typeof CD === "undefined") return null; const res = await fetch("../data/course_model/" + encodeURIComponent(short) + ".txt"); if (!res.ok) return null; return CD.toCaddie(CD.parse(await res.text())); } catch (e) { return null; }
  })());
  const courseOf = r => { const cs = (REPORT.cc && REPORT.cc.courses) || []; return cs.find(c => c.short === r.short) || cs.find(c => c.name === r.course) || null; };
  const ccHole = (C, cid, n) => { if (!C) return null; for (let i = 0; i < C.layouts.length; i++) { const L = C.layouts[i]; if (L.cid !== cid) continue; const H = L.holes.find(x => x[0] === n); if (H) return { H, li: i }; } return null; };

  /* ---------- 圖框的換算 ---------- */
  const toLl = (ll, p) => { const [lat0, lon0, a, b, c, d, e, f] = ll, det = a * e - b * d, X = p[0] - c, Y = p[1] - f; return [lat0 + (a * Y - d * X) / det, lon0 + (X * e - b * Y) / det]; };
  const distM = (a, b) => Math.hypot((a[0] - b[0]) * MLAT, (a[1] - b[1]) * mlon(a[0]));
  const kOf = (ll, lat) => { const det = Math.abs(ll[2] * ll[6] - ll[3] * ll[5]) || 1; return Math.sqrt(MLAT * mlon(lat) / det) / 0.9144; };
  /* 這一洞的座標是哪一個舊圖框：旗桿換成經緯度和計分卡的旗桿最接近的那一個 */
  const oldLL = (cch, pin) => {
    const cands = [cch[6], cch[5]].filter(Boolean); if (cands.length < 2 || !pin || !cch[4]) return cands[0] || null;
    let best = cands[0], bd = 1e9; cands.forEach(ll => { const d = distM(toLl(ll, pin), cch[4]); if (d < bd) { bd = d; best = ll; } }); return best;
  };
  /* 一洞的新圖框：{ H, geo, conv(舊圖框的點) → 新圖框的點 }；球場資料讀不到時 H 只有圖框，沒有 geo */
  const frameOf = (model, C, cur) => {
    const hit = ccHole(C, cur.cid, cur.h), cch = hit && hit.H; if (!cch) return null;
    const ll0 = oldLL(cch, cur.pin); if (!ll0) return null;
    const tee0 = cur.shots[0] ? toLl(ll0, [cur.shots[0][2], cur.shots[0][3]]) : null;
    let H = null, geo = null;
    if (model) { const ML = model.course.layouts.find(L => L.cid === cur.cid) || model.course.layouts[hit.li]; if (ML) { const m = ML.holes.find(x => x.h === cur.h); if (m) { H = Object.assign({}, m); geo = (model.geo[ML.cid] || {})[String(cur.h)] || null; } } }
    if (H && H.sch) { const pl = cch[4]; if (tee0 && pl) { const k = Math.max(0.3, distM(tee0, pl) / 0.9144 / 540); H.ll = CD.aimLL(tee0, pl, +k.toFixed(4)); } }
    if (!H) { const k = kOf(ll0, cch[4][0]), a = cur.shots[0] ? [cur.shots[0][2], cur.shots[0][3]] : null, b = cur.pin; H = { h: cur.h, par: cur.par, k, ll: ll0, tee: a || b, pin: b || a, path: a && b ? [a, b] : null }; }
    const conv = p => CD.px(H.ll, ...toLl(ll0, p));
    return { H, geo, conv, ll0 };
  };

  /* ---------- 一洞放在小地圖裡的資料 ---------- */
  const holeData = (model, C, cur) => {
    const F = frameOf(model, C, cur); if (!F) return null;
    const pts = cur.shots.map(s => F.conv([s[2], s[3]])), ends = cur.shots.map(s => F.conv([s[4], s[5]])), last = ends.length ? ends[ends.length - 1] : null;
    return Object.assign(F, { pts, ends, last, pin: cur.pin ? F.conv(cur.pin) : (F.H.pin || null) });
  };

  /* ---------- 揮桿圖 ---------- */
  const NUMS = "①②③④⑤⑥⑦⑧⑨⑩";
  const drawOne = f => { try { if (!f.geo || f.H.nopos || typeof TERR3 === "undefined" || !f.svg.isConnected) return; TERR3.draw(f.box, f.svg, f.H, f.geo, [f.cid, f.h, f.H.k, "rd"].join("_"), null); } catch (e) {} };
  const build = (f, r, cur, hpx) => {
    const D = f.D, H = D.H, W = Math.max(f.fig.clientWidth || 0, MIN_W), bgc = typeof TERR3 !== "undefined" ? TERR3.PAL[(document.documentElement.dataset.theme === "dark" || (!document.documentElement.dataset.theme && matchMedia("(prefers-color-scheme: dark)").matches)) ? "dark" : "light"].bg : "#dde5d5";
    f.box.style.background = bgc; f.box.replaceChildren();
    let ring = null; try { ring = D.geo && typeof TERR3 !== "undefined" ? TERR3.island(H, D.geo) : null; } catch (e) {}
    const all = [].concat(ring || [], D.pts, D.ends, D.pin ? [D.pin] : [], H.tee ? [H.tee] : []);
    let x0 = Math.min(...all.map(q => q[0])), x1 = Math.max(...all.map(q => q[0])), y0 = Math.min(...all.map(q => q[1])), y1 = Math.max(...all.map(q => q[1]));
    const pad = Math.max(x1 - x0, y1 - y0) * 0.06 + 6; x0 -= pad; y0 -= pad; x1 += pad; y1 += pad;
    let vw = x1 - x0, vh = y1 - y0; const ar = W / hpx; if (vw / vh < ar) { const nw = vh * ar; x0 -= (nw - vw) / 2; vw = nw; } else { const nh = vw / ar; y0 -= (nh - vh) / 2; vh = nh; }
    const u = vw / W, svg = el("svg", { viewBox: `${x0} ${y0} ${vw} ${vh}`, style: `height:${hpx}px`, preserveAspectRatio: "xMidYMid meet" }, f.box); f.svg = svg;
    if (D.pin) { const [px, py] = D.pin; el("circle", { cx: px, cy: py, r: 3 * u, fill: "#fff", stroke: "#000", "stroke-width": 0.8 * u }, svg); el("line", { x1: px, y1: py, x2: px, y2: py - 24 * u, stroke: "#fff", "stroke-width": 1.8 * u, "stroke-linecap": "round" }, svg); el("polygon", { points: `${px},${py - 24 * u} ${px + 14 * u},${py - 19 * u} ${px},${py - 14 * u}`, fill: "#ff2d2d", stroke: "#7a0000", "stroke-width": 0.6 * u }, svg); }
    const tp = D.pts.concat(D.last && cur.shots.length ? [D.last] : []);
    if (tp.length > 1) { const pl = tp.map(q => q[0].toFixed(1) + "," + q[1].toFixed(1)).join(" "); el("polyline", { points: pl, fill: "none", stroke: "#06210c", "stroke-width": 5 * u, "stroke-linejoin": "round", "stroke-linecap": "round", "stroke-opacity": 0.7 }, svg); el("polyline", { points: pl, fill: "none", stroke: "#fff", "stroke-width": 2.3 * u, "stroke-linejoin": "round", "stroke-linecap": "round" }, svg); }
    const gs = { "font-size": 12 * u, "font-weight": 800, fill: "#b6ff9c", stroke: "#000", "stroke-width": 3 * u, "paint-order": "stroke", "stroke-linejoin": "round" };
    cur.shots.forEach((s, i) => { const a = D.pts[i], b = i + 1 < cur.shots.length ? D.pts[i + 1] : D.last; if (!a || !b || !s[6] || s[9] || i + 1 === cur.shots.length) return; const dx = b[0] - a[0], dy = b[1] - a[1], L = Math.hypot(dx, dy) || 1, side = dx >= 0 ? 1 : -1;
      el("text", Object.assign({}, gs, { x: (a[0] + b[0]) / 2 - dy / L * 12 * u * side, y: (a[1] + b[1]) / 2 + dx / L * 12 * u * side + 4 * u, "text-anchor": side > 0 ? "end" : "start" }), svg).textContent = s[6] + " 碼"; });
    cur.shots.forEach((s, i) => { const p = D.pts[i]; if (!p) return; const hz = !!s[9];
      el("circle", { cx: p[0], cy: p[1], r: 8.5 * u, fill: hz ? "#ffd23f" : "#b6ff9c", stroke: hz ? "#d03b3b" : "#111", "stroke-width": (hz ? 2 : 0.9) * u }, svg);
      el("text", { x: p[0], y: p[1] + 3.8 * u, "text-anchor": "middle", "font-size": 11 * u, "font-weight": 900, fill: "#111" }, svg).textContent = String(i + 1); });
    drawOne(f);
  };
  const figure = (r, cur, hpx, C, model) => {
    const fig = document.createElement("figure"), box = h("div", "rmbox", fig), row = r.holes[cur.n - 1] || [], st = row[6], putts = row[4], par = cur.par || row[1];
    const zone = (r.short || "") + (r.parts && r.parts[cur.n - 1] ? ` ${r.parts[cur.n - 1]}${cur.h}` : ` 第 ${cur.h} 洞`), len = r.len && r.len[cur.n];
    const f = { fig, box, cid: cur.cid, h: cur.h, svg: null, D: null, geo: null, H: null };
    f.D = holeData(model, C, cur); fig.__f = f;
    const tl = h("div", "mtl", fig); h("span", "z", tl, zone); h("b", "", tl, len ? `${len} 碼` : `Par ${par}`); if (len) h("span", "", tl, `Par ${par}`);
    const AB = REPORT.abbr || {}, ab = c => AB[c] || String(c).replace(/^(\d)鐵$/, "$1i").replace(/^(\d\d)度$/, "$1°"), br = h("div", "mbr", fig);
    if (st) { const dv = st - par, hd = h("div", "hd", br); h("b", "", hd, `${st} 桿（${dv > 0 ? "+" + dv : dv === 0 ? "Par" : "−" + (-dv)}）`); if (putts != null) h("span", "", hd, row[8] != null ? `${row[8]} ON ${putts} 推` : `${putts} 推`); }
    cur.shots.forEach((s, i) => { const rr = h("div", "r", br); h("i", "", rr, NUMS[i] || i + 1); h("b", "", rr, ab(s[0])); h("span", "", rr, s[9] ? "" : String(s[6])); if (s[9]) h("em", "hz" + (s[9] === "OB" ? " ob" : ""), rr, s[9]); });
    if (row[7] && !cur.shots.some(s => s[9])) { const rr = h("div", "r", br); h("i", "", rr, "罰"); h("b", "", rr, row[7] + " 桿"); }
    if (row[9]) { const rr = h("div", "r miss", br); h("i", "", rr, "?"); h("b", "", rr, `漏記 ${row[9]} 桿`); }
    f.hpx = hpx; f.cur = cur; box.style.height = hpx + "px";
    if (f.D) { f.geo = f.D.geo; f.H = f.D.H; } else h("div", "rmnone", box, "這一洞沒有位置資料");
    if (cur.shots.some(s => s[9])) h("div", "legend rmpen", fig).innerHTML = '<span><svg width="16" height="16"><circle cx="8" cy="8" r="6" fill="#ffd23f" stroke="#d03b3b" stroke-width="2"/></svg>罰桿</span>';
    return fig;
  };
  const mapPanel = (r, host) => {
    const HS = r.gps.holes, narrow = NARROW(), C = courseOf(r), s2 = h("div", "sub", host), grid = h("div", "maps strip rm" + (narrow ? "" : " big"), host), hpx = narrow ? 520 : 600;
    grid.style.setProperty("--per", 1);
    const note = h("div", "rmload", grid, "讀取球場…"); let figs = [], io = null;
    const redrawVis = () => figs.forEach(f => { if (f.on && f.svg) drawOne(f); });
    const go = model => {
      note.remove(); figs = HS.map(cur => { const fig = grid.appendChild(figure(r, cur, hpx, C, model)); return fig.__f; });
      figs.forEach(f => { if (f.D) build(f, r, f.cur, hpx); });
      if (typeof IntersectionObserver !== "undefined") { io = new IntersectionObserver(es => es.forEach(e => { const f = e.target.__f; f.on = e.isIntersecting; if (f.on && f.svg) drawOne(f); }), { root: grid, threshold: 0.35 }); figs.forEach(f => io.observe(f.fig)); }
      else figs.forEach(f => { f.on = true; requestAnimationFrame(() => drawOne(f)); });
      if (narrow) h("span", "", s2, "↔ 左右滑動看下一洞");
      else { const bs = figs.map((f, i) => { const b = h("button", "fchip" + (i ? "" : " on"), s2, String(HS[i].n)); b.addEventListener("click", () => grid.scrollTo({ left: f.fig.offsetLeft - grid.offsetLeft, behavior: "smooth" })); return b; });
        grid.addEventListener("scroll", () => { const i = Math.round(grid.scrollLeft / Math.max(1, grid.clientWidth)); bs.forEach((b, k) => b.classList.toggle("on", k === i)); }); }
      grid.scrollLeft = 0;
    };
    loadModel(C ? C.short : r.short).then(go);
    let rt = 0; const onResize = () => { clearTimeout(rt); rt = setTimeout(() => { if (!grid.isConnected) { removeEventListener("resize", onResize); mo.disconnect(); return; } figs.forEach(f => { if (f.D) build(f, r, f.cur, hpx); }); redrawVis(); }, 200); };
    addEventListener("resize", onResize);
    const mo = new MutationObserver(() => { if (!grid.isConnected) { mo.disconnect(); return; } figs.forEach(f => { if (f.D) build(f, r, f.cur, hpx); }); redrawVis(); }); mo.observe(document.documentElement, { attributes: true, attributeFilter: ["data-theme"] });
  };

  /* ---------- 開球散布圖 ---------- */
  /* 一個點在路線上的位置：沿路線走了幾碼（s）、離路線左右幾碼（正＝右）；路線兩端往外延長 */
  const along = (H, q) => {
    const P = H.path && H.path.length > 1 ? H.path : [H.tee, H.pin]; let best = null, acc = 0;
    for (let i = 1; i < P.length; i++) { const ax = P[i - 1][0], ay = P[i - 1][1], dx = P[i][0] - ax, dy = P[i][1] - ay, L = Math.hypot(dx, dy) || 1, ux = dx / L, uy = dy / L, vx = q[0] - ax, vy = q[1] - ay;
      let t = vx * ux + vy * uy; const tc = i === 1 ? Math.min(t, L) : i === P.length - 1 ? Math.max(t, 0) : Math.min(Math.max(t, 0), L), d = Math.hypot(vx - ux * tc, vy - uy * tc);
      if (!best || d < best.d) best = { d, s: acc + tc, lat: ux * vy - uy * vx }; acc += L; }
    return { s: best.s * H.k, lat: best.lat * H.k };
  };
  const COL = { fw: "#2f9e44", L: "#e0a100", R: "#2b7de9", pen: "#e03131" };
  const driveData = (r, model) => {
    const C = courseOf(r), out = [];
    r.gps.holes.forEach(cur => { const s0 = cur.shots[0], row = r.holes[cur.n - 1] || [], par = cur.par || row[1]; if (!s0 || s0[1] !== "d" || !(par >= 4)) return;
      const D = holeData(model, C, cur); if (!D) return; const a = D.pts[0], b = D.ends[0]; if (!a || !b) return;
      const A = along(D.H, a), B = along(D.H, b), fwd = Math.max(0, B.s - A.s), lat = B.lat - A.lat, hz = (row[3] && row[3][0] && row[3][0][4]) || s0[9] || (/Water|OB/i.test(s0[7] || "") ? "罰桿" : "");
      const dv = (r.gps.drive || []).find(d => d.hole === cur.n), fwk = dv && dv.fw != null ? !!dv.fw : Math.abs(lat) <= 15;
      out.push({ n: cur.n, fwd, lat, hz, kind: hz ? "pen" : fwk ? "fw" : lat < 0 ? "L" : "R" }); });
    return out;
  };
  const drivePanel = (r, host) => {
    const ph = h("div", "rmload", host, "讀取球場…"), C = courseOf(r);
    loadModel(C ? C.short : r.short).then(model => { ph.remove(); paintDrive(r, host, driveData(r, model)); });
  };
  const paintDrive = (r, host, d) => {
    if (!d.length) { h("p", "note", host, "這一場沒有一號木開球紀錄"); return; }
    const W = Math.max(host.clientWidth, MIN_W), nar = W < 560, Hh = nar ? 400 : 460, top = 36, bot = 26, cx = W / 2, ty = Hh - bot;
    const med = d.map(p => p.fwd).sort((x, y) => x - y)[Math.floor((d.length - 1) / 2)], maxF = Math.max(...d.map(p => p.fwd)), maxL = Math.max(20, ...d.map(p => Math.abs(p.lat)));
    const minF = Math.min(...d.map(p => p.fwd)), lo = Math.max(0, Math.floor((minF - 12) / 50) * 50), R = Math.max(lo + 100, Math.ceil((maxF + 10) / 50) * 50); let sc = (ty - top) / (R - lo); sc = Math.min(sc, (W / 2 - 18) / maxL);
    const cyT = ty + lo * sc, avg = Math.round(d.reduce((a, p) => a + p.fwd, 0) / d.length);
    d.forEach(p => { p.odd = p.kind === "pen" || (d.length >= 3 && p.fwd < 0.7 * med) || Math.abs(p.lat) >= 35; p.x = cx + p.lat * sc; p.y = cyT - p.fwd * sc;
      p.why = !p.odd ? "" : p.kind === "pen" ? (/OB/i.test(p.hz) ? "OB" : /水|Water/i.test(p.hz) ? "下水" : "罰桿") : Math.abs(p.lat) >= 35 ? (p.lat < 0 ? "左 " : "右 ") + Math.round(Math.abs(p.lat)) : "只打 " + Math.round(p.fwd); });
    const rr = 10; for (let it = 0; it < 14; it++) for (let i = 0; i < d.length; i++) for (let j = i + 1; j < d.length; j++) { const dx = d[j].x - d[i].x, dy = d[j].y - d[i].y, L = Math.hypot(dx, dy); if (L < 2 * rr - 0.5) { const m = (2 * rr - L) / 2, ux = L ? dx / L : 1, uy = L ? dy / L : 0; d[i].x -= ux * m; d[i].y -= uy * m; d[j].x += ux * m; d[j].y += uy * m; } }
    const svg = el("svg", { viewBox: `0 0 ${W} ${Hh}`, role: "img", "aria-label": "一號木開球散布圖" }, host), cid = "rmclip" + Math.round(Math.random() * 1e6);
    el("clipPath", { id: cid }, el("defs", {}, svg)).appendChild(el("rect", { x: 0, y: top - 14, width: W, height: ty + 6 - (top - 14) }, null));
    const g0 = el("g", { "clip-path": `url(#${cid})` }, svg);
    const arc = (v, dash) => { const rad = v * sc, a = Math.min(Math.PI / 2.4, Math.asin(Math.min(1, (W / 2 - 6) / rad))), x1 = cx - Math.sin(a) * rad, x2 = cx + Math.sin(a) * rad, y1 = cyT - Math.cos(a) * rad;
      el("path", Object.assign({ d: `M${x1},${y1} A${rad},${rad} 0 0 1 ${x2},${y1}`, fill: "none" }, dash ? { stroke: "var(--ink2)", "stroke-width": 1.4, "stroke-dasharray": "5 4", "stroke-opacity": 0.75 } : { stroke: "var(--grid)", "stroke-width": 1.5 }), g0); return { x1, x2, y1 }; };
    const boxes = [];
    for (let v = Math.ceil(lo / 50) * 50; v <= R; v += 50) { const q = arc(v, false); if (v > lo) { el("text", { x: q.x2 - 2, y: q.y1 - 4, "text-anchor": "end", class: "tick" }, svg, v + " 碼"); boxes.push([q.x2 - 44, q.y1 - 16, q.x2, q.y1 - 2]); } }
    const qa = arc(avg, true); el("text", { x: qa.x1 + 2, y: qa.y1 - 4, "text-anchor": "start", class: "tick", "font-weight": 700, fill: "var(--ink2)", stroke: "var(--surface)", "stroke-width": 3, "paint-order": "stroke" }, svg, "平均 " + avg); boxes.push([qa.x1, qa.y1 - 16, qa.x1 + 62, qa.y1 - 2]);
    el("line", { x1: cx, x2: cx, y1: ty, y2: top - 8, stroke: "var(--ink)", "stroke-dasharray": "4 4", "stroke-opacity": 0.6 }, svg);
    el("text", { x: 8, y: ty + 19, "text-anchor": "start", class: "tick" }, svg, "← 左"); el("text", { x: W - 8, y: ty + 19, "text-anchor": "end", class: "tick" }, svg, "右 →");
    if (lo === 0) { el("circle", { cx, cy: ty, r: 5, fill: "var(--ink)" }, svg); el("text", { x: cx, y: ty + 19, "text-anchor": "middle", class: "tick" }, svg, "發球台"); } else el("text", { x: cx, y: ty + 19, "text-anchor": "middle", class: "tick" }, svg, `發球台 ↓${lo} 碼`);
    const kinds = ["fw", "L", "R", "pen"].filter(k => d.some(p => p.kind === k)), nm = { fw: "球道", L: "左", R: "右", pen: "罰桿" }; let lx = W - 8;
    kinds.slice().reverse().forEach(k => { const w = nm[k].length * 12 + 4; el("text", { x: lx, y: 15, "text-anchor": "end", class: "tick" }, svg, nm[k]); el("circle", { cx: lx - w - 5, cy: 11, r: 4.5, fill: COL[k] }, svg); lx -= w + 22; });
    d.forEach(p => boxes.push([p.x - rr - 6, p.y - rr - 6, p.x + rr + 6, p.y + rr + 6]));
    const tw = s => { let w = 0; for (const c of s) w += c.charCodeAt(0) > 255 ? 12 : 6.8; return w + 2; }, hit = (a, b) => a[0] < b[2] && a[2] > b[0] && a[1] < b[3] && a[3] > b[1];
    const lbl = []; d.filter(p => p.odd).sort((a, b) => b.fwd - a.fwd).forEach(p => { const w = tw(p.why), hh = 14; let pick = null;
      for (const rad of [rr + 9, rr + 24, rr + 40, rr + 58]) { for (const ang of [0, 180, -90, 90, -45, 45, 225, 135, -20, 200, 20, 160]) { const a = ang * Math.PI / 180, ax = p.x + Math.cos(a) * rad, ay = p.y + Math.sin(a) * rad, bx = Math.cos(a) >= 0.3 ? [ax, ax + w] : Math.cos(a) <= -0.3 ? [ax - w, ax] : [ax - w / 2, ax + w / 2], bb = [bx[0], ay - hh / 2, bx[1], ay + hh / 2];
          if (bb[0] < 2 || bb[2] > W - 2 || bb[1] < 18 || bb[3] > ty + 4) continue; if (boxes.some(q => hit(bb, q))) continue; pick = { bb, rad, bx, ay }; break; } if (pick) break; }
      if (!pick) pick = { bb: [p.x + rr + 6, p.y - 7, p.x + rr + 6 + w, p.y + 7], rad: 0, bx: [p.x + rr + 6, p.x + rr + 6 + w], ay: p.y };
      boxes.push(pick.bb); lbl.push([p, pick, w]); });
    d.slice().sort((a, b) => (a.odd ? 1 : 0) - (b.odd ? 1 : 0)).forEach(p => { const g = el("g", { "data-hole": p.n, "data-odd": p.odd ? 1 : 0, "data-kind": p.kind }, svg);
      if (p.odd) el("circle", { cx: p.x, cy: p.y, r: rr + 6, fill: "none", stroke: "var(--down)", "stroke-width": 2.2 }, g);
      el("circle", { cx: p.x, cy: p.y, r: rr, fill: COL[p.kind], stroke: "var(--surface)", "stroke-width": 2 }, g);
      el("text", { x: p.x, y: p.y + 3.6, "text-anchor": "middle", "font-size": 10.5, "font-weight": 800, fill: p.kind === "L" ? "#111" : "#fff" }, g, String(p.n)); });
    lbl.forEach(([p, k, w]) => { const lft = k.bx[0] < p.x - 4 && k.bx[1] <= p.x + 2, mid = k.bx[0] < p.x && k.bx[1] > p.x, tx = mid ? (k.bx[0] + k.bx[1]) / 2 : lft ? k.bx[1] : k.bx[0];
      if (k.rad > rr + 30) { const ex = mid ? tx : lft ? k.bx[1] + 2 : k.bx[0] - 2; el("line", { x1: p.x, y1: p.y, x2: ex, y2: k.ay, stroke: "var(--down)", "stroke-width": 1, "stroke-opacity": 0.7 }, svg); }
      el("text", { x: tx, y: k.ay + 4, "text-anchor": mid ? "middle" : lft ? "end" : "start", "font-size": 12, "font-weight": 800, fill: "var(--down)", "data-why": p.n, class: "rmwhy" }, svg, p.why); });
    const fwn = d.filter(p => p.kind === "fw").length, odd = d.filter(p => p.odd).sort((a, b) => a.n - b.n), sm = h("div", "rmsum", host);
    h("div", "", sm, `一號木 ${d.length} 球・平均 ${avg} 碼・上球道 ${fwn} 球`);
    if (odd.length) h("div", "rmbad", sm, "要檢討：" + odd.map(p => `第 ${p.n} 洞（${p.why}）`).join("、"));
  };
  return { map: mapPanel, drive: drivePanel, driveData, along };
})();
