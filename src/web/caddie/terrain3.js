/* 桿弟球洞圖：單洞插畫（2026-12-19，使用者：要和 Garmin 一樣美，但是我們自己的畫法；設計研究在 docs/2026-12/2026-12-19_球洞圖插畫.md）。
   只有桿弟頁載入（src/web/caddie/）。和 terrain.js（TERR2，v374 的畫法）同一個掛勾：TERR3.draw(mapBox, svg, H, geo, key, log)，回傳 false 就照舊畫向量。
   localStorage.__terr_style = "v374" 換回 TERR2（比較用）。
   - 只畫這一洞：一座平滑的島（包住發球台、路線、球道、果嶺、附近的沙坑和水，往外留一點，再整個模糊、取等高線、Chaikin 平滑），
     島外是一整片安靜的底色（淺色：淡鼠尾草綠；深色：深綠灰），可以四處拉，拉到哪裡都是同一片底色，不畫鄰洞的任何東西。
   - 島裡的地面只有一種綠；球道、果嶺靠細條紋和一點點明度差、柔邊區分。所有輪廓畫之前先簡化（去掉空拍描的階梯）再平滑。
   - 樹一棵一棵種在綠地上：位置照固定的格子＋雜湊（同一洞每次一樣），樹林多邊形的 dens 決定多密，島的邊上排一到兩排；
     先畫整層影子（往右下，同一個光源），再從上往下畫樹冠（左上亮、右下暗），三種綠混著、約一成黃綠／黃。不先塗深色底。
   - 一洞、一個縮放等級畫一次就留著（和 TERR2 同一套快取、放大重畫）；樹冠小圖照大小快取，換洞不用重做。
   - island(H, geo)：島的形狀（圖上的像素座標），空拍模式用它把這一洞以外壓暗。 */
const TERR3 = (() => {
  const MAXPX = 5e6, TOTPX = 1.4e7, KEEP = 4, cache = [], DENS = 0.65;
  const isDark = () => { const t = document.documentElement.dataset.theme; return t ? t === "dark" : !!(window.matchMedia && matchMedia("(prefers-color-scheme: dark)").matches); };
  /* 顏色：島的顏色兩種模式一樣（深色時整座島壓暗一點），只換島外的底色 */
  const PAL = {
    light: { bg: "#dde5d5", bg0: "#e7ede1", shade: "rgba(52,74,40,.30)", dim: 0, sand: "#f4ecd2", sandRim: "#cbb98f" },
    dark: { bg: "#1b241f", bg0: "#222d27", shade: "rgba(0,0,0,.55)", dim: 0.16, sand: "#e4dabc", sandRim: "#b3a37c" } };
  const C = { ground: "#abd966", fw: "#b5e070", fwEdge: "rgba(62,104,30,.30)", gr: "#93d05c", grEdge: "rgba(48,96,30,.42)", tee: "#b9e276",
    sand: "#efdcc6", sand2: "#dcc3a6", sandEdge: "rgba(150,112,74,.55)", water: "#4b88e6", water2: "#3a72d4", waterEdge: "#9cc3f6",
    trees: ["#436f31", "#578936", "#70a33c", "#b6c440", "#dccf48"], shadowInk: "#1c3210" };
  const rng = s => () => { s |= 0; s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
  const hash = (a, b, c) => { let h = Math.imul(a | 0, 374761393) + Math.imul(b | 0, 668265263) + Math.imul(c | 0, 1442695041) | 0; h = Math.imul(h ^ h >>> 13, 1274126177); return ((h ^ h >>> 16) >>> 0) / 4294967296; };
  const strHash = s => { let h = 2166136261; for (let i = 0; i < s.length; i++) h = Math.imul(h ^ s.charCodeAt(i), 16777619); return h | 0; };
  const mk = (w, h) => { const c = document.createElement("canvas"); c.width = Math.max(1, Math.round(w)); c.height = Math.max(1, Math.round(h)); return c; };
  const hex = h => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16));
  const shadeC = (h, f) => "rgb(" + hex(h).map(v => Math.max(0, Math.min(255, Math.round(f > 1 ? v + (255 - v) * (f - 1) : v * f)))).join(",") + ")";
  const polys = g => (g || []).filter(p => p && p.length >= 3 && Array.isArray(p[0]));

  /* ---------- 幾何：簡化、平滑、距離 ---------- */
  const dp = (pts, tol) => { if (pts.length < 5) return pts; const keep = new Uint8Array(pts.length); keep[0] = keep[pts.length - 1] = 1; const st = [[0, pts.length - 1]];
    while (st.length) { const [a, b] = st.pop(); const [ax, ay] = pts[a], [bx, by] = pts[b], dx = bx - ax, dy = by - ay, L = Math.hypot(dx, dy) || 1e-9; let mi = -1, md = tol; for (let i = a + 1; i < b; i++) { const d = Math.abs((pts[i][0] - ax) * dy - (pts[i][1] - ay) * dx) / L; if (d > md) { md = d; mi = i; } } if (mi > 0) { keep[mi] = 1; st.push([a, mi], [mi, b]); } }
    return pts.filter((_, i) => keep[i]); };
  /* 封閉多邊形：從離第一點最遠的地方切開再簡化，才不會在起點留一個角 */
  const simplifyRing = (pl, tol) => { if (pl.length < 6) return pl.slice(); let far = 0, fd = -1; pl.forEach((q, i) => { const d = (q[0] - pl[0][0]) ** 2 + (q[1] - pl[0][1]) ** 2; if (d > fd) { fd = d; far = i; } });
    const a = dp(pl.slice(0, far + 1), tol), b = dp(pl.slice(far).concat([pl[0]]), tol); const r = a.concat(b.slice(1, -1)); return r.length >= 3 ? r : pl.slice(); };
  const chaikin = (pl, n) => { let p = pl; for (let k = 0; k < n; k++) { const o = []; for (let i = 0; i < p.length; i++) { const a = p[i], b = p[(i + 1) % p.length]; o.push([a[0] * 0.75 + b[0] * 0.25, a[1] * 0.75 + b[1] * 0.25], [a[0] * 0.25 + b[0] * 0.75, a[1] * 0.25 + b[1] * 0.75]); } p = o; } return p; };
  const smooth = (pl, K, tolYd, n) => chaikin(simplifyRing(pl, tolYd / K), n);
  const segD = (p, a, b) => { const dx = b[0] - a[0], dy = b[1] - a[1], L = dx * dx + dy * dy; let t = L ? ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / L : 0; t = Math.max(0, Math.min(1, t)); return Math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy); };
  const lineD = (p, L) => { let m = Infinity; for (let i = 1; i < L.length; i++) m = Math.min(m, segD(p, L[i - 1], L[i])); return L.length === 1 ? Math.hypot(p[0] - L[0][0], p[1] - L[0][1]) : m; };
  const cent = pl => { let x = 0, y = 0; pl.forEach(q => { x += q[0]; y += q[1]; }); return [x / pl.length, y / pl.length]; };
  const areaOf = pl => { let a = 0; for (let i = 0, j = pl.length - 1; i < pl.length; j = i++) a += (pl[j][0] + pl[i][0]) * (pl[j][1] - pl[i][1]); return a / 2; };
  const inP = (pt, poly) => { let c = false; for (let i = 0, k = poly.length - 1; i < poly.length; k = i++) { const [xi, yi] = poly[i], [xk, yk] = poly[k]; if ((yi > pt[1]) !== (yk > pt[1]) && pt[0] < (xk - xi) * (pt[1] - yi) / (yk - yi) + xi) c = !c; } return c; };
  const routeOf = H => H.path && H.path.length > 1 ? H.path : H.tee && H.pin ? [H.tee, H.pin] : null;

  /* ---------- 島：這一洞所有東西的聯集，往外擴、模糊、取等高線、平滑 ---------- */
  const ISL = new WeakMap();
  const boxBlur = (a, w, h, r) => { const t = new Float32Array(a.length); for (let pass = 0; pass < 3; pass++) {
      for (let y = 0; y < h; y++) { let s = 0; const o = y * w; for (let x = -r; x <= r; x++) s += a[o + Math.max(0, Math.min(w - 1, x))]; for (let x = 0; x < w; x++) { t[o + x] = s / (2 * r + 1); s += a[o + Math.min(w - 1, x + r + 1)] - a[o + Math.max(0, x - r)]; } }
      for (let x = 0; x < w; x++) { let s = 0; for (let y = -r; y <= r; y++) s += t[Math.max(0, Math.min(h - 1, y)) * w + x]; for (let y = 0; y < h; y++) { a[y * w + x] = s / (2 * r + 1); s += t[Math.min(h - 1, y + r + 1) * w + x] - t[Math.max(0, y - r) * w + x]; } } } };
  /* 等高線（marching squares）：回傳所有封閉的圈（格子座標） */
  const contours = (f, w, h, th) => {
    const V = (x, y) => x < 0 || y < 0 || x >= w || y >= h ? -1 : f[y * w + x] - th, nb = new Map(), pt = new Map();
    const eid = (x, y, d) => d + x + "," + y, at = (x, y, d) => { const k = eid(x, y, d); if (!pt.has(k)) { if (d === "h") { const a = V(x, y), b = V(x + 1, y); pt.set(k, [x + a / (a - b), y]); } else { const a = V(x, y), b = V(x, y + 1); pt.set(k, [x, y + a / (a - b)]); } } return k; };
    const link = (a, b) => { (nb.get(a) || nb.set(a, []).get(a)).push(b); (nb.get(b) || nb.set(b, []).get(b)).push(a); };
    for (let y = -1; y < h; y++) for (let x = -1; x < w; x++) {
      const a = V(x, y) > 0, b = V(x + 1, y) > 0, c = V(x + 1, y + 1) > 0, d = V(x, y + 1) > 0, s = (a ? 8 : 0) | (b ? 4 : 0) | (c ? 2 : 0) | (d ? 1 : 0); if (!s || s === 15) continue;
      const T = () => at(x, y, "h"), R = () => at(x + 1, y, "v"), B = () => at(x, y + 1, "h"), L = () => at(x, y, "v");
      const cen = (V(x, y) + V(x + 1, y) + V(x + 1, y + 1) + V(x, y + 1)) > 0;
      switch (s) { case 1: case 14: link(L(), B()); break; case 2: case 13: link(B(), R()); break; case 3: case 12: link(L(), R()); break; case 4: case 11: link(T(), R()); break; case 6: case 9: link(T(), B()); break; case 7: case 8: link(L(), T()); break;
        case 5: if (cen) { link(L(), T()); link(B(), R()); } else { link(L(), B()); link(T(), R()); } break; case 10: if (cen) { link(L(), B()); link(T(), R()); } else { link(L(), T()); link(B(), R()); } break; }
    }
    const seen = new Set(), loops = []; nb.forEach((_, k0) => { if (seen.has(k0)) return; const lp = []; let k = k0, prev = null; while (k && !seen.has(k)) { seen.add(k); lp.push(pt.get(k)); const n = nb.get(k) || []; const nx = n[0] !== prev ? n[0] : n[1]; prev = k; k = nx; } if (lp.length > 8) loops.push(lp); });
    return loops; };
  /* 球道：只留路線兩側 32 碼內（空拍自動建的「球道」常常是整張圖的草地，揚昇 18 洞 600×580 公尺），在 1.5 碼的格子上取等高線，順便把描的階梯磨平 */
  const FW = new WeakMap();
  const fairwayOf = (H, geo) => {
    const K = H.k || 1, hit = FW.get(geo); if (hit && hit.k === K) return hit.f; const list = polys(geo.fairway), route = H.nopos ? null : routeOf(H);
    let f; if (!list.length || !route) f = list.map(pl => smooth(pl, K, 1.6, 3));
    else {
      const yd = v => v / K; let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity; route.forEach(q => { x0 = Math.min(x0, q[0]); y0 = Math.min(y0, q[1]); x1 = Math.max(x1, q[0]); y1 = Math.max(y1, q[1]); }); const M = yd(45); x0 -= M; y0 -= M; x1 += M; y1 += M;
      let gs = yd(1.5); while ((x1 - x0) / gs > 500 || (y1 - y0) / gs > 500) gs *= 1.2;
      const w = Math.ceil((x1 - x0) / gs) + 1, h = Math.ceil((y1 - y0) / gs) + 1, c = mk(w, h).getContext("2d", { willReadFrequently: true }); c.setTransform(1 / gs, 0, 0, 1 / gs, -x0 / gs, -y0 / gs); c.fillStyle = c.strokeStyle = "#fff";
      list.forEach(pl => { c.beginPath(); pl.forEach((q, i) => i ? c.lineTo(q[0], q[1]) : c.moveTo(q[0], q[1])); c.closePath(); c.fill(); });
      c.globalCompositeOperation = "destination-in"; c.lineCap = c.lineJoin = "round"; c.lineWidth = yd(64); c.beginPath(); route.forEach((q, i) => i ? c.lineTo(q[0], q[1]) : c.moveTo(q[0], q[1])); c.stroke();
      const id = c.getImageData(0, 0, w, h).data, a = new Float32Array(w * h); for (let i = 0; i < w * h; i++) a[i] = id[i * 4] / 255; boxBlur(a, w, h, 1);
      f = contours(a, w, h, 0.5).filter(lp => Math.abs(areaOf(lp)) * gs * gs * K * K > 60).map(lp => chaikin(simplifyRing(lp, 0.3), 2).map(q => [x0 + q[0] * gs, y0 + q[1] * gs]));
    }
    FW.set(geo, { k: K, f }); return f; };
  const islandOf = (H, geo) => {
    if (!H || !geo) return null; const K = H.k || 1, hit = ISL.get(geo); if (hit && hit.k === K && hit.tee === String(H.tee) && hit.pin === String(H.pin)) return hit.isl;
    const yd = v => v / K, route = H.nopos ? null : routeOf(H), par = H.par || 4, Wr = par === 3 ? 50 : 62, G = k => polys(geo[k]);
    const near = (pl, lim) => !route || pl.some((q, i) => i % 3 === 0 && lineD(q, route) * K < lim) || lineD(cent(pl), route) * K < lim;
    let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity; const add = q => { x0 = Math.min(x0, q[0]); y0 = Math.min(y0, q[1]); x1 = Math.max(x1, q[0]); y1 = Math.max(y1, q[1]); };
    /* 碰到路線附近的水整個包進島裡（不在島邊切斷）；太大的（別洞共用的大湖，超過 450 碼）只照帶子 */
    const WAT = route ? G("water").filter(pl => near(pl, Wr + 25)).filter(pl => { let a = Infinity, b = Infinity, c2 = -Infinity, d = -Infinity; pl.forEach(q => { a = Math.min(a, q[0]); b = Math.min(b, q[1]); c2 = Math.max(c2, q[0]); d = Math.max(d, q[1]); }); return Math.max(c2 - a, d - b) * K < 450; }) : [];
    if (route) { route.forEach(add); WAT.forEach(pl => pl.forEach(add)); } else G("outline").forEach(pl => pl.forEach(add)); if (!isFinite(x0)) return null;
    const M = yd(H.nopos ? 30 : 110); x0 -= M; y0 -= M; x1 += M; y1 += M;
    let gs = yd(3); while ((x1 - x0) / gs > 420 || (y1 - y0) / gs > 420) gs *= 1.25;
    const w = Math.ceil((x1 - x0) / gs) + 1, h = Math.ceil((y1 - y0) / gs) + 1, cv = mk(w, h), c = cv.getContext("2d", { willReadFrequently: true });
    c.setTransform(1 / gs, 0, 0, 1 / gs, -x0 / gs, -y0 / gs); c.fillStyle = c.strokeStyle = "#fff"; c.lineJoin = c.lineCap = "round";
    const pathL = (ctx, pl, close) => { ctx.beginPath(); pl.forEach((q, i) => i ? ctx.lineTo(q[0], q[1]) : ctx.moveTo(q[0], q[1])); if (close) ctx.closePath(); };
    const blob = (pl, wYd) => { pathL(c, pl, true); c.fill(); if (wYd) { c.lineWidth = yd(2 * wYd); c.stroke(); } };
    const disc = (q, rYd) => { c.beginPath(); c.arc(q[0], q[1], yd(rYd), 0, Math.PI * 2); c.fill(); };
    if (route) {
      /* 路線兩側的帶子：發球台那頭窄、果嶺那頭寬（蛋形／腰果形） */
      { const cum = [0]; for (let i = 1; i < route.length; i++) cum.push(cum[i - 1] + Math.hypot(route[i][0] - route[i - 1][0], route[i][1] - route[i - 1][1])); const tot = cum[cum.length - 1] || 1, st = yd(5);
        for (let i = 1; i < route.length; i++) { const a = route[i - 1], b = route[i], L = cum[i] - cum[i - 1], n = Math.max(1, Math.ceil(L / st)); for (let j = 0; j <= n; j++) { const t = (cum[i - 1] + L * j / n) / tot, sm = t * t * (3 - 2 * t); disc([a[0] + (b[0] - a[0]) * j / n, a[1] + (b[1] - a[1]) * j / n], Wr * (0.66 + 0.36 * sm)); } } }
      disc(H.tee, 24); disc(H.pin, Wr);
      fairwayOf(H, geo).filter(pl => near(pl, Wr + 20)).forEach(pl => blob(pl, 8));
      G("green").filter(pl => lineD(cent(pl), [H.pin]) * K < 45).forEach(pl => blob(pl, 10));
      G("sand").filter(pl => lineD(cent(pl), route) * K < Wr + 10).forEach(pl => blob(pl, 7)); WAT.forEach(pl => blob(pl, 8));
      /* 球洞範圍（打得到的草地）：只取路線兩側一定距離內的，空拍建的球洞範圍常常連到別洞 */
      const ol = G("outline"); if (ol.length) { const o2 = mk(w, h), oc = o2.getContext("2d"); oc.setTransform(1 / gs, 0, 0, 1 / gs, -x0 / gs, -y0 / gs); oc.fillStyle = oc.strokeStyle = "#fff"; ol.forEach(pl => { pathL(oc, pl, true); oc.fill(); }); oc.globalCompositeOperation = "destination-in"; oc.lineCap = oc.lineJoin = "round"; pathL(oc, route, false); oc.lineWidth = yd(2 * (Wr + 8)); oc.stroke(); oc.beginPath(); oc.arc(H.pin[0], H.pin[1], yd(Wr + 10), 0, Math.PI * 2); oc.fill(); c.setTransform(1, 0, 0, 1, 0, 0); c.drawImage(o2, 0, 0); }
    } else G("outline").forEach(pl => blob(pl, 0));
    const id = c.getImageData(0, 0, w, h).data, f = new Float32Array(w * h); for (let i = 0; i < w * h; i++) f[i] = id[i * 4] / 255;
    boxBlur(f, w, h, Math.max(1, Math.round(yd(H.nopos ? 6 : 15) / gs)));
    if (WAT.length) { const w2 = mk(w, h), wc = w2.getContext("2d", { willReadFrequently: true }); wc.setTransform(1 / gs, 0, 0, 1 / gs, -x0 / gs, -y0 / gs); wc.fillStyle = wc.strokeStyle = "#fff"; wc.lineJoin = "round"; wc.lineWidth = yd(14); WAT.forEach(pl => { pathL(wc, pl, true); wc.fill(); wc.stroke(); }); const wd = wc.getImageData(0, 0, w, h).data, wf = new Float32Array(w * h); for (let i = 0; i < w * h; i++) wf[i] = wd[i * 4] / 255; boxBlur(wf, w, h, 2); for (let i = 0; i < w * h; i++) if (wf[i] > f[i]) f[i] = wf[i]; }
    const th = 0.34, loops = contours(f, w, h, th); if (!loops.length) return null;
    let best = loops[0], ba = 0; loops.forEach(lp => { const a = Math.abs(areaOf(lp)); if (a > ba) { ba = a; best = lp; } });
    const ring = chaikin(simplifyRing(best, 0.35), 2).map(q => [x0 + q[0] * gs, y0 + q[1] * gs]);
    /* 離島邊多遠（碼）：格子上的 chamfer 距離，樹排在島邊用 */
    const din = new Float32Array(w * h); for (let i = 0; i < w * h; i++) din[i] = f[i] >= th ? 1e6 : 0;
    const s2 = Math.SQRT2; for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) { const i = y * w + x; if (!din[i]) continue; let v = din[i]; if (x) v = Math.min(v, din[i - 1] + 1); if (y) { v = Math.min(v, din[i - w] + 1); if (x) v = Math.min(v, din[i - w - 1] + s2); if (x < w - 1) v = Math.min(v, din[i - w + 1] + s2); } if (!x || !y || x === w - 1 || y === h - 1) v = Math.min(v, 1); din[i] = v; }
    for (let y = h - 1; y >= 0; y--) for (let x = w - 1; x >= 0; x--) { const i = y * w + x; if (!din[i]) continue; let v = din[i]; if (x < w - 1) v = Math.min(v, din[i + 1] + 1); if (y < h - 1) { v = Math.min(v, din[i + w] + 1); if (x < w - 1) v = Math.min(v, din[i + w + 1] + s2); if (x) v = Math.min(v, din[i + w - 1] + s2); } din[i] = v; }
    const edge = (ux, uy) => { const i = Math.round((ux - x0) / gs), j = Math.round((uy - y0) / gs); return i < 0 || j < 0 || i >= w || j >= h ? 0 : din[j * w + i] * gs * K; };
    let bx0 = Infinity, by0 = Infinity, bx1 = -Infinity, by1 = -Infinity; ring.forEach(q => { bx0 = Math.min(bx0, q[0]); by0 = Math.min(by0, q[1]); bx1 = Math.max(bx1, q[0]); by1 = Math.max(by1, q[1]); });
    const rl = route ? route.slice(1).reduce((a, q, i) => a + Math.hypot(q[0] - route[i][0], q[1] - route[i][1]), 0) * K : 0, isl = { ring, edge, bb: [bx0, by0, bx1, by1], route, Wr, rl };
    ISL.set(geo, { k: K, tee: String(H.tee), pin: String(H.pin), isl }); return isl; };

  /* ---------- 平滑過的形狀（每一洞算一次） ---------- */
  const SM = new WeakMap();
  const shapesOf = (H, geo, isl) => { const hit = SM.get(geo); if (hit && hit.isl === isl) return hit.s; const K = H.k || 1, G = k => polys(geo[k]), inI = pl => isl.edge(...cent(pl)) > 0 || pl.some(q => isl.edge(q[0], q[1]) > 0);
    const s = { fairway: fairwayOf(H, geo).filter(inI), green: G("green").filter(pl => !H.pin || lineD(cent(pl), [H.pin]) * K < 45).filter(inI).map(pl => smooth(pl, K, 1.0, 3)),
      sand: G("sand").filter(pl => isl.edge(...cent(pl)) > 0).map(pl => smooth(pl, K, 0.8, 3)), water: G("water").filter(inI).map(pl => smooth(pl, K, 1.4, 3)) };
    /* 旗桿不在任何果嶺裡：照格式的預設補一個橢圓（28×24 公尺，長軸沿打球方向；docs/guide/course_model.md「缺的東西怎麼畫」） */
    if (H.pin && !H.nopos && !s.green.some(pl => inP(H.pin, pl))) { const a = H.tee ? Math.atan2(H.pin[1] - H.tee[1], H.pin[0] - H.tee[0]) : -Math.PI / 2, ca = Math.cos(a), sa = Math.sin(a), A = 15.3 / K, B = 13.1 / K; s.green.push(Array.from({ length: 40 }, (_, i) => { const t = i / 40 * Math.PI * 2, u = Math.cos(t) * A, v = Math.sin(t) * B; return [H.pin[0] + u * ca - v * sa, H.pin[1] + u * sa + v * ca]; })); }
    SM.set(geo, { isl, s }); return s; };

  /* ---------- 樹冠小圖（照大小、顏色、造型快取，換洞共用） ---------- */
  const tiles = new Map();
  const crown = (rp, kind, v) => { const k = rp + "|" + kind + "|" + v; let c = tiles.get(k); if (c) return c; const S = Math.ceil(rp * 2.5) + 2; c = mk(S, S); const x = c.getContext("2d"), m = S / 2, r = rng(57 + v * 131 + kind * 7), base = C.trees[kind];
    const lobes = [[0, 0, 0.74]], nl = 5 + (v % 3); for (let i = 0; i < nl; i++) { const a = (i + 0.2 + r() * 0.6) / nl * Math.PI * 2, d = 0.42 + r() * 0.06; lobes.push([Math.cos(a) * d, Math.sin(a) * d, 0.48 + r() * 0.08]); }
    const blob = (d = 0) => { x.beginPath(); lobes.forEach(([lx, ly, lr]) => { const R = Math.max(0.05, lr - d) * rp; x.moveTo(m + lx * rp + R, m + ly * rp); x.arc(m + lx * rp, m + ly * rp, R, 0, Math.PI * 2); }); };
    const g = x.createRadialGradient(m - 0.42 * rp, m - 0.46 * rp, rp * 0.05, m - 0.1 * rp, m - 0.1 * rp, rp * 1.15); g.addColorStop(0, shadeC(base, 1.32)); g.addColorStop(0.5, base); g.addColorStop(1, shadeC(base, 0.6));
    /* 外緣：先塗一層深色的整個輪廓，再把樹冠縮一點點蓋上去（不 stroke：每一團小圓的邊都會被描出來，看起來一圈一圈的） */
    blob(); x.fillStyle = shadeC(base, 0.5); x.globalAlpha = 0.55; x.fill(); x.globalAlpha = 1; blob(Math.max(0.03, 0.8 / rp)); x.fillStyle = g; x.fill();
    x.save(); blob(); x.clip();
    /* 每一團小葉子自己的受光面（左上亮），讓樹冠看起來一團一團的 */
    lobes.forEach(([lx, ly, lr], i) => { if (i && lx + ly > 0.25) return; const cx = m + lx * rp, cy = m + ly * rp, R = lr * rp, gg = x.createRadialGradient(cx - R * 0.35, cy - R * 0.4, 0, cx - R * 0.1, cy - R * 0.1, R); gg.addColorStop(0, "rgba(255,255,215," + (i ? 0.26 : 0.14) + ")"); gg.addColorStop(1, "rgba(255,255,215,0)"); x.fillStyle = gg; x.beginPath(); x.arc(cx, cy, R, 0, Math.PI * 2); x.fill(); });
    /* 葉子的細點：左上亮、右下暗，很淡 */
    if (rp >= 12) for (let i = 0; i < 7; i++) { const a = r() * Math.PI * 2, d = Math.sqrt(r()) * 0.85, px = Math.cos(a) * d, py = Math.sin(a) * d, lit = px + py < 0; x.fillStyle = lit ? "rgba(255,255,210,.16)" : "rgba(10,35,0,.14)"; x.beginPath(); x.arc(m + px * rp, m + py * rp, rp * (0.08 + r() * 0.07), 0, Math.PI * 2); x.fill(); }
    const sh = x.createRadialGradient(m + 0.6 * rp, m + 0.65 * rp, rp * 0.15, m + 0.55 * rp, m + 0.6 * rp, rp * 1.05); sh.addColorStop(0, "rgba(10,30,0,.30)"); sh.addColorStop(1, "rgba(10,30,0,0)"); x.fillStyle = sh; x.fillRect(0, 0, S, S); x.restore();
    
    tiles.set(k, c); return c; };
  const shadowSp = rp => { const k = "s" + rp; let c = tiles.get(k); if (c) return c; const S = Math.ceil(rp * 2.6) + 2; c = mk(S, S); const x = c.getContext("2d"), m = S / 2, g = x.createRadialGradient(m, m, rp * 0.84, m, m, rp * 1.0); g.addColorStop(0, C.shadowInk); g.addColorStop(1, "rgba(28,50,16,0)"); x.fillStyle = g; x.beginPath(); x.arc(m, m, rp * 1.08, 0, Math.PI * 2); x.fill(); tiles.set(k, c); return c; };
  /* 小圖只做幾種大小（√2 倍一級），畫的時候縮到實際大小：換縮放等級不用重做幾百張 */
  const qr = rp => Math.min(64, Math.max(2, Math.pow(2, Math.ceil(Math.log2(rp) * 2) / 2)));

  /* 換洞、縮放常用到的大小，閒的時候先做好（一次做幾張，不擋畫面） */
  let warmQ = [], warmT = 0; const warm = tiers => { tiers.forEach(t => { for (let k = 0; k < 5; k++) for (let v = 0; v < 4; v++) if (!tiles.has(t + "|" + k + "|" + v)) warmQ.push([t, k, v]); }); if (warmT || !warmQ.length) return;
    const step = dl => { warmT = 0; const t0 = performance.now(); while (warmQ.length && performance.now() - t0 < 8 && (!dl || dl.timeRemaining() > 2)) { const [t, k, v] = warmQ.shift(); crown(t, k, v); shadowSp(t); } if (warmQ.length) warmT = window.requestIdleCallback ? requestIdleCallback(step, { timeout: 1500 }) : setTimeout(step, 120); };
    warmT = window.requestIdleCallback ? requestIdleCallback(step, { timeout: 1500 }) : setTimeout(step, 300); };
  /* ---------- 種樹（碼的格子＋雜湊，和縮放無關，同一洞每次一樣） ---------- */
  const TREES = new WeakMap();
  const plant = (H, geo, isl, key) => {
    const hit = TREES.get(geo); if (hit && hit.isl === isl) return hit.t; if (H.nopos) { TREES.set(geo, { isl, t: [] }); return []; } const K = H.k || 1, seed = strHash(String(key || "")), G = k => polys(geo[k]);
    const [x0, y0, x1, y1] = isl.bb, q = Math.min(1, 700 / Math.max(x1 - x0, y1 - y0)), CW = Math.ceil((x1 - x0) * q) + 1, CH = Math.ceil((y1 - y0) * q) + 1, cc = mk(CW, CH).getContext("2d", { willReadFrequently: true });
    /* 每一點是什麼：1 長草、2 樹林（綠色通道＝密度）、3 球道、4 水、5 沙坑、6 果嶺、7 發球台 */
    cc.setTransform(q, 0, 0, q, -x0 * q, -y0 * q); const seam = 1.8 / (K * 0.9144), poly = (pl, col, st) => { cc.beginPath(); pl.forEach((p, i) => i ? cc.lineTo(p[0], p[1]) : cc.moveTo(p[0], p[1])); cc.closePath(); cc.fillStyle = col; cc.fill(); if (st) { cc.lineWidth = st; cc.strokeStyle = col; cc.lineJoin = "round"; cc.stroke(); } };
    poly(isl.ring, "rgb(36,0,0)");
    /* 藍色通道：這塊樹林是不是人描的、實打的（gps／garmin／manual）；空拍自動找的樹林在打球的走廊裡不畫 */
    G("tree").forEach(pl => poly(pl, `rgb(72,${Math.round(250 * (pl.dens >= 0 ? pl.dens : DENS))},${/^(gps|garmin|manual)$/.test(pl.src || "") ? 255 : 0})`, seam));
    const S = shapesOf(H, geo, isl); S.fairway.forEach(pl => poly(pl, "rgb(108,0,0)", 7 / K)); S.water.forEach(pl => poly(pl, "rgb(144,0,0)", 5 / K)); S.sand.forEach(pl => poly(pl, "rgb(180,0,0)", 5 / K)); S.green.forEach(pl => poly(pl, "rgb(216,0,0)", 8 / K));
    if (H.tee && !H.nopos) { cc.beginPath(); cc.arc(H.tee[0], H.tee[1], 12 / K, 0, Math.PI * 2); cc.fillStyle = "rgb(252,0,0)"; cc.fill(); }
    const cd = cc.getImageData(0, 0, CW, CH).data, look = (ux, uy) => { const i = Math.floor((ux - x0) * q), j = Math.floor((uy - y0) * q); if (i < 0 || j < 0 || i >= CW || j >= CH) return [0, 0, 0]; const o = (j * CW + i) * 4; return [Math.round(cd[o] / 36), cd[o + 1] / 250, cd[o + 2] > 127]; };
    /* 打球的走廊：路線、球道往外 12 碼 */
    const cw = mk(CW, CH).getContext("2d", { willReadFrequently: true }); cw.setTransform(q, 0, 0, q, -x0 * q, -y0 * q); cw.fillStyle = cw.strokeStyle = "#fff"; cw.lineJoin = cw.lineCap = "round"; cw.lineWidth = 24 / K;
    if (isl.route) { cw.beginPath(); isl.route.forEach((p, i) => i ? cw.lineTo(p[0], p[1]) : cw.moveTo(p[0], p[1])); cw.stroke(); } S.fairway.forEach(pl => { cw.beginPath(); pl.forEach((p, i) => i ? cw.lineTo(p[0], p[1]) : cw.moveTo(p[0], p[1])); cw.closePath(); cw.fill(); cw.stroke(); });
    const wd = cw.getImageData(0, 0, CW, CH).data, inCor = (ux, uy) => { const i = Math.floor((ux - x0) * q), j = Math.floor((uy - y0) * q); return i >= 0 && j >= 0 && i < CW && j < CH && wd[(j * CW + i) * 4 + 3] > 127; };
    /* 叢聚的低頻雜訊（約 45 碼一個起伏）：同樣的密度，有的地方一叢、有的地方空 */
    const vn = (u, w) => { const xi = Math.floor(u), yi = Math.floor(w), fx = u - xi, fy = w - yi, sm = t => t * t * (3 - 2 * t), A = hash(xi, yi, seed), B = hash(xi + 1, yi, seed), Cc = hash(xi, yi + 1, seed), D = hash(xi + 1, yi + 1, seed), uu = sm(fx), vv = sm(fy); return A + (B - A) * uu + (Cc - A) * vv + (A - B - Cc + D) * uu * vv; };
    /* 樹冠大小跟著這一洞的長度（整洞放進畫面時一棵一棵看得出來）；格子比樹冠大，樹和樹之間看得到地面 */
    const R0 = Math.max(7, Math.min(11, 5 + isl.rl * 0.011)), sp = R0 * 1.4, t = [], route = isl.route;
    for (let j = Math.floor(y0 * K / sp); j <= Math.ceil(y1 * K / sp); j++) for (let i = Math.floor(x0 * K / sp); i <= Math.ceil(x1 * K / sp); i++) {
      const hx = hash(i, j, seed), hy = hash(j * 7 + 3, i * 11 + 5, seed), ux = (i + 0.15 + hx * 0.7) * sp / K, uy = (j + 0.15 + hy * 0.7) * sp / K, [k, dn] = look(ux, uy); if (!k) continue;
      const e = isl.edge(ux, uy), r = R0 * (0.82 + 0.36 * hash(i * 5 + 1, j * 3 + 2, seed)), cl = vn(ux * K / 45, uy * K / 45), trusted = k === 2 && look(ux, uy)[2];
      if (e < r * 0.55) continue;
      let P = 0;
      if (!trusted && inCor(ux, uy)) continue;
      /* 島邊一到三排、越往裡越少（裡面的樹叢很少）；dens 只在這個範圍裡調疏密 */
      const row = e < sp * 1.2 ? 1 : e < sp * 2.3 ? 0.62 : e < sp * 3.4 ? 0.3 : 0.08;
      if (k === 2) P = (0.34 + 0.5 * dn) * row * (0.55 + 0.8 * cl);
      else if (k === 1) { const dr = route ? lineD([ux, uy], route) * K : 1e3; if (dr > 24) P = (row >= 1 ? 0.5 : row > 0.5 ? 0.18 : 0.03) * (0.55 + 0.8 * cl); }
      if (P <= 0 || hash(i * 13 + 7, j * 17 + 1, seed) > P) continue;
      /* 樹冠不蓋到球道、果嶺、沙坑、水、發球台（邊上四點） */
      const rr = r * 0.62 / K; if ([[rr, 0], [-rr, 0], [0, rr], [0, -rr]].some(([dx, dy]) => look(ux + dx, uy + dy)[0] >= 3)) continue;
      const hk = hash(i * 3 + 11, j * 5 + 13, seed), kind = hk < 0.06 ? 4 : hk < 0.11 ? 3 : hk < 0.42 ? 0 : hk < 0.74 ? 1 : 2;
      t.push([ux, uy, r / K, kind, Math.floor(hash(j, i, seed + 1) * 4)]);
    }
    t.sort((a, b) => a[1] - b[1] || a[0] - b[0]); TREES.set(geo, { isl, t }); return t; };

  /* ---------- 一張地形畫布 ---------- */
  let scratch = null;
  const render = (H, geo, R, p, dpr, pal, key) => {
    const t0 = performance.now(), W = Math.ceil((R[2] - R[0]) * p), Hh = Math.ceil((R[3] - R[1]) * p), cv = mk(W, Hh), x = cv.getContext("2d"), K = H.k || 1, css = dpr;
    const isl = islandOf(H, geo); if (!isl) return null; const S = shapesOf(H, geo, isl), TM = { geo: Math.round(performance.now() - t0) }, mark = n => { if (window.__terrFlush) { x.getImageData(0, 0, 1, 1); TM[n] = Math.round(performance.now() - t0); } };
    const P2 = (list, close = true) => { const pa = new Path2D(); list.forEach(pl => { pl.forEach((q, i) => i ? pa.lineTo((q[0] - R[0]) * p, (q[1] - R[1]) * p) : pa.moveTo((q[0] - R[0]) * p, (q[1] - R[1]) * p)); if (close) pa.closePath(); }); return pa; };
    const yp = v => v / K * p, iP = P2([isl.ring]);
    /* 島外不畫：畫布透明，看到的是地圖框的底色（pal.bg，一整片，拉到哪裡都一樣） */
    /* 島：柔和的投影（右下）＋地面 */
    /* 投影畫在 1/10 大小的小圖上再放大（放大的雙線性內插就是模糊；在大畫布上 shadowBlur 很慢） */
    { const f = 0.1, sw = Math.ceil(W * f) + 2, sh = Math.ceil(Hh * f) + 2, sc = mk(sw, sh), y = sc.getContext("2d"); y.setTransform(f, 0, 0, f, 0, 0); y.fillStyle = pal.shade; y.fill(iP); x.imageSmoothingEnabled = true; x.drawImage(sc, 3 * css - 0.5 / f, 6 * css - 0.5 / f, sw / f, sh / f); }
    mark('bg');
    x.fillStyle = C.ground; x.fill(iP);
    mark('isl');
    x.save(); x.clip(iP);
    /* 地面很淡的斑駁（約 14 碼一格的雜訊，放大柔化） */
    { const cs = 14 / K, [a, b, c, d] = isl.bb, nx = Math.ceil((c - a) / cs) + 2, ny = Math.ceil((d - b) / cs) + 2, nc = mk(nx, ny), nctx = nc.getContext("2d"), im = nctx.createImageData(nx, ny), i0 = Math.floor(a / cs), j0 = Math.floor(b / cs);
      for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) { const v = hash(i + i0, j + j0, 99) - 0.5, o = (j * nx + i) * 4; if (v > 0) { im.data[o] = 255; im.data[o + 1] = 255; im.data[o + 2] = 200; } im.data[o + 3] = Math.round(Math.abs(v) * 2 * 15); }
      nctx.putImageData(im, 0, 0); x.imageSmoothingEnabled = true; x.imageSmoothingQuality = "low";
      /* 只畫畫布裡看得到的那一段（放大時整張雜訊圖比畫布大很多倍） */
      const ox = (i0 * cs - R[0]) * p, oy = (j0 * cs - R[1]) * p, sp = cs * p, sx0 = Math.max(0, Math.floor(-ox / sp)), sy0 = Math.max(0, Math.floor(-oy / sp)), sx1 = Math.min(nx, Math.ceil((W - ox) / sp) + 1), sy1 = Math.min(ny, Math.ceil((Hh - oy) / sp) + 1); if (sx1 > sx0 && sy1 > sy0) x.drawImage(nc, sx0, sy0, sx1 - sx0, sy1 - sy0, ox + sx0 * sp, oy + sy0 * sp, (sx1 - sx0) * sp, (sy1 - sy0) * sp); }
    mark('noise');
    const ang = H.tee && H.pin && !H.nopos ? Math.atan2(H.pin[1] - H.tee[1], H.pin[0] - H.tee[0]) : -Math.PI / 2;
    /* 條紋：一小塊直條紋的圖當 pattern，轉到要的角度，填一次就好 */
    const stripes = (pa, a, bw, col) => { const n = Math.max(1, Math.round(bw * 2)), tc = mk(n, 4), tx = tc.getContext("2d"); tx.fillStyle = col; tx.fillRect(0, 0, n / 2, 4); const pt = x.createPattern(tc, "repeat"); if (pt.setTransform && window.DOMMatrix) pt.setTransform(new DOMMatrix().rotateSelf(a * 180 / Math.PI).scaleSelf(bw * 2 / n, 1)); x.fillStyle = pt; x.fill(pa, "evenodd"); };
    const softEdge = (pa, col, w1) => { x.save(); x.clip(pa, "evenodd"); x.lineJoin = "round"; x.strokeStyle = col; x.lineWidth = w1 * 2.2; x.globalAlpha = 0.45; x.stroke(pa); x.lineWidth = w1; x.globalAlpha = 1; x.stroke(pa); x.restore(); };
    /* 球道：亮一點點＋斜紋＋柔邊 */
    if (S.fairway.length) { const pa = P2(S.fairway); x.fillStyle = C.fw; x.fill(pa, "evenodd"); stripes(pa, ang + Math.PI / 4, Math.max(3.2 * css, yp(4.2)), "rgba(255,255,235,.11)"); softEdge(pa, C.fwEdge, 1.5 * css); }
    mark('fw');
    /* 發球台：沿第一段路線擺的圓角長方形 */
    if (H.tee && !H.nopos) { const rt = isl.route, a2 = rt && rt.length > 1 ? Math.atan2(rt[1][1] - rt[0][1], rt[1][0] - rt[0][0]) : ang, tw = Math.max(9 * css, yp(13)), tl = Math.max(6 * css, yp(8.5)); x.save(); x.translate((H.tee[0] - R[0]) * p, (H.tee[1] - R[1]) * p); x.rotate(a2 + Math.PI / 2); const pa = new Path2D(), rr = Math.min(tw, tl) * 0.3; pa.roundRect ? pa.roundRect(-tw / 2, -tl / 2, tw, tl, rr) : pa.rect(-tw / 2, -tl / 2, tw, tl); x.fillStyle = C.tee; x.fill(pa); stripes(pa, 0, Math.max(1.6 * css, yp(1.6)), "rgba(255,255,235,.14)"); x.lineWidth = 1.2 * css; x.strokeStyle = C.fwEdge; x.stroke(pa); x.restore(); }
    /* 水：飽和的藍、裡面一圈淺色的邊、上緣一點陰影 */
    S.water.forEach(pl => { const pa = P2([pl]), xs = pl.map(q => (q[1] - R[1]) * p), g = x.createLinearGradient(0, Math.min(...xs), 0, Math.max(...xs)); g.addColorStop(0, C.water); g.addColorStop(1, C.water2); x.fillStyle = g; x.fill(pa); x.save(); x.clip(pa); x.lineJoin = "round"; x.strokeStyle = C.waterEdge; x.globalAlpha = 0.75; x.lineWidth = 3.2 * css; x.stroke(pa); x.globalAlpha = 1; x.shadowColor = "rgba(0,20,60,.45)"; x.shadowBlur = 4 * css; x.shadowOffsetX = 1.2 * css; x.shadowOffsetY = 2 * css; x.strokeStyle = "rgba(0,0,0,0)"; x.lineWidth = 2 * css; x.strokeStyle = "rgba(20,50,110,.35)"; x.stroke(pa); x.restore(); x.lineWidth = 1 * css; x.strokeStyle = "rgba(40,80,40,.35)"; x.stroke(pa); });
    mark('water');
    /* 果嶺：比球道深一點、細橫紋、柔邊 */
    if (S.green.length) { const pa = P2(S.green); x.fillStyle = C.gr; x.fill(pa); stripes(pa, ang + Math.PI / 2, Math.max(1.6 * css, yp(1.7)), "rgba(255,255,235,.13)"); softEdge(pa, C.grEdge, 1.4 * css); }
    /* 沙坑：淡米色、左上內側有影子（凹下去） */
    S.sand.forEach(pl => { const pa = P2([pl]); x.fillStyle = pal.sand; x.fill(pa); x.save(); x.clip(pa); x.shadowColor = "rgba(120,96,56,.22)"; x.shadowBlur = 2 * css; x.shadowOffsetX = 0.8 * css; x.shadowOffsetY = 1.1 * css; x.lineWidth = 2 * css; x.strokeStyle = pal.sand; x.stroke(pa); x.restore(); x.save(); x.clip(pa); x.lineWidth = 2 * css; x.strokeStyle = pal.sandRim; x.stroke(pa); x.restore(); });
    mark('sand');
    /* 樹：整層影子（同一層，重疊不會越疊越黑）→ 樹冠從上往下 */
    if (window.__terrFlush) x.getImageData(0, 0, 1, 1); TM.ground = Math.round(performance.now() - t0); const T = plant(H, geo, isl, key); TM.plant = Math.round(performance.now() - t0); const vis = T.filter(([ux, uy, r]) => ux + 2 * r > R[0] && ux - 2 * r < R[2] && uy + 2 * r > R[1] && uy - 2 * r < R[3]);
    if (vis.length) {
      /* 影子另外畫在一半大小的圖上（影子本來就是柔的），重疊的地方不會越疊越黑，最後一次疊上去 */
      const hs = 0.5, SW = Math.ceil(W * hs), SH = Math.ceil(Hh * hs);
      if (!scratch || scratch.width < SW || scratch.height < SH) { if (scratch) scratch.width = scratch.height = 0; scratch = mk(SW, SH); } const sx = scratch.getContext("2d");
      let bx0 = SW, by0 = SH, bx1 = 0, by1 = 0; const dr = vis.map(([ux, uy, r]) => { const rp = r * p * hs, tq = qr(rp), s = shadowSp(tq), f = rp / tq * 1.18, w = s.width * f, hh = s.height * f, X0 = ((ux - R[0]) * p) * hs + rp * 0.9 - w / 2, Y0 = ((uy - R[1]) * p) * hs + rp * 1.05 - hh / 2; bx0 = Math.min(bx0, X0); by0 = Math.min(by0, Y0); bx1 = Math.max(bx1, X0 + w); by1 = Math.max(by1, Y0 + hh); return [s, X0, Y0, w, hh]; });
      bx0 = Math.max(0, Math.floor(bx0)); by0 = Math.max(0, Math.floor(by0)); bx1 = Math.min(SW, Math.ceil(bx1)); by1 = Math.min(SH, Math.ceil(by1));
      if (bx1 > bx0 && by1 > by0) { sx.clearRect(bx0, by0, bx1 - bx0, by1 - by0); dr.forEach(([s, X0, Y0, w, hh]) => sx.drawImage(s, X0, Y0, w, hh)); x.globalAlpha = 0.55; x.drawImage(scratch, bx0, by0, bx1 - bx0, by1 - by0, bx0 / hs, by0 / hs, (bx1 - bx0) / hs, (by1 - by0) / hs); x.globalAlpha = 1; }
    }
    if (window.__terrFlush) x.getImageData(0, 0, 1, 1); TM.shadow = Math.round(performance.now() - t0);
    /* 島的內側一圈柔和的暗邊（像斜坡） */
    x.lineJoin = "round"; x.strokeStyle = "rgba(60,96,28,.16)"; x.lineWidth = 16 * css; x.stroke(iP); x.strokeStyle = "rgba(60,96,28,.14)"; x.lineWidth = 7 * css; x.stroke(iP);
    x.restore();
    vis.forEach(([ux, uy, r, kind, v]) => { const rp = r * p, tq = qr(rp), s = crown(tq, kind, v), f = rp / tq, w = s.width * f, hh = s.height * f; x.drawImage(s, (ux - R[0]) * p - w / 2, (uy - R[1]) * p - hh / 2, w, hh); });
    /* 島的邊：一條很細的深一點的線，讓邊清楚但不搶眼 */
    x.lineWidth = 1 * css; x.strokeStyle = "rgba(70,100,40,.35)"; x.stroke(iP);
    { const tq = vis.length ? qr(vis[0][2] * p) : 0; if (tq) warm([tq / Math.SQRT2, tq * Math.SQRT2, tq / 2].map(qr)); }
    TM.crown = Math.round(performance.now() - t0); if (window.__terrFlush) { x.getImageData(0, 0, 1, 1); TM.flush = Math.round(performance.now() - t0); TM.n = vis.length; } window.__terrTM = TM;
    if (pal.dim) { x.save(); x.fillStyle = "rgba(0,0,0," + pal.dim + ")"; x.fill(iP); x.restore(); }
    return { cv, ms: Math.round(performance.now() - t0), n: vis.length, isl };
  };

  /* ---------- 放進球洞圖（和 TERR2 同一套：快取、縮放重畫、跟著 viewBox 移動） ---------- */
  const regionOf = (H, geo) => { const isl = islandOf(H, geo); if (!isl) return null; const m = 70 / (H.k || 1), [a, b, c, d] = isl.bb; return [a - m, b - m, c + m, d + m]; };
  const place = (box, svg, ent) => { try { const m = svg.getScreenCTM(); if (!m || !m.a) return false; const r = box.getBoundingClientRect(), s = m.a / ent.p; ent.cv.style.transform = `translate(${m.a * ent.R[0] + m.e - r.left - box.clientLeft}px,${m.d * ent.R[1] + m.f - r.top - box.clientTop}px) scale(${s})`; return true; } catch (e) { return false; } };
  let obs = null, cur = null; const redraw = () => cur && cur.args && cur.svg.isConnected ? draw(...cur.args) : false;
  const draw = (box, svg, H, geo, key, log) => {
    try {
      if (!H || !geo || H.ld || !svg) return false;
      const vb = svg.viewBox.baseVal, sr = svg.getBoundingClientRect(); if (!vb || !vb.width || !sr.width) return false;
      const dpr = Math.min(3, window.devicePixelRatio || 1), scss = Math.min(sr.width / vb.width, sr.height / vb.height), want = scss * dpr, pb = Math.pow(2, Math.ceil(Math.log2(want) * 2 - 0.15) / 2), th = isDark() ? "dark" : "light", pal = PAL[th];
      let R = regionOf(H, geo); if (!R) return false;
      const ck = [key, th, "ill"].join("|"), V = [vb.x, vb.y, vb.x + vb.width, vb.y + vb.height];
      const covers = e => e.R[0] <= Math.max(R[0], V[0]) + 1 && e.R[1] <= Math.max(R[1], V[1]) + 1 && e.R[2] >= Math.min(R[2], V[2]) - 1 && e.R[3] >= Math.min(R[3], V[3]) - 1;
      let ent = cache.find(e => e.ck === ck && e.geo === geo && e.pb === pb && covers(e));
      if (!ent) {
        let p = pb; if ((R[2] - R[0]) * (R[3] - R[1]) * p * p > MAXPX) { const mx = (V[2] - V[0]) * 0.25, my = (V[3] - V[1]) * 0.25; R = [Math.max(R[0], V[0] - mx), Math.max(R[1], V[1] - my), Math.min(R[2], V[2] + mx), Math.min(R[3], V[3] + my)]; if (R[2] <= R[0] || R[3] <= R[1]) return false; while ((R[2] - R[0]) * (R[3] - R[1]) * p * p > MAXPX) p /= Math.SQRT2; }
        const out = render(H, geo, R, p, dpr, pal, key); if (!out) return false; ent = { ck, geo, p, pb, R, cv: out.cv, px: out.cv.width * out.cv.height };
        out.cv.className = "cad-terr"; cache.unshift(ent); let tot = 0; for (let i = 0; i < cache.length; i++) { tot += cache[i].px; if (i >= KEEP || (i && tot > TOTPX)) { cache[i].cv.width = cache[i].cv.height = 0; cache.splice(i--, 1); } }
        window.__terrMs = out.ms; if (log) try { log("terrain", { ms: out.ms, px: out.cv.width + "x" + out.cv.height, trees: out.n, dpr, style: "ill" }); } catch (e) {}
      } else { cache.splice(cache.indexOf(ent), 1); cache.unshift(ent); }
      box.style.isolation = "isolate"; box.style.background = pal.bg; ent.cv.style.cssText = "position:absolute;left:0;top:0;z-index:-1;pointer-events:none;transform-origin:0 0;width:" + ent.cv.width + "px;height:" + ent.cv.height + "px";
      box.querySelectorAll(":scope > canvas.cad-terr").forEach(c => { if (c !== ent.cv) c.remove(); }); if (ent.cv.parentNode !== box || box.firstChild !== ent.cv) box.prepend(ent.cv); const bg = svg.querySelector(":scope > rect"); if (bg) bg.setAttribute("fill", "none");
      cur = { box, svg, ent, geo, args: [box, svg, H, geo, key, log] }; place(box, svg, ent);
      if (obs) obs.disconnect(); obs = new MutationObserver(() => { if (cur && cur.svg === svg) place(box, svg, cur.ent); }); obs.observe(svg, { attributes: true, attributeFilter: ["viewBox", "style"] });
      return true;
    } catch (e) { try { log && log("terrainerr", { e: String(e).slice(0, 200), style: "ill" }); } catch (er) {} return false; }
  };
  addEventListener("resize", () => { if (cur && cur.svg.isConnected) requestAnimationFrame(() => place(cur.box, cur.svg, cur.ent)); });
  /* 空拍模式：這一洞的島（像素座標）；拿不到就 null */
  const island = (H, geo) => { try { const i = islandOf(H, geo); return i ? i.ring : null; } catch (e) { return null; } };
  return { draw, render, redraw, island, PAL, C, get geo() { return cur && cur.geo; } };
})();
