/* 桿弟球洞圖的地形底圖（2026-12-18，使用者：形狀對了，可是樹林的雜點很醜，要像有立體感的插畫）。
   只有桿弟頁載入（src/web/caddie/）。整張地形（長草、樹林、球道、果嶺、沙坑、水）先畫在一張畫布上，放在球洞圖 SVG 的下面；
   瞄準線、落點圈、碼數、球、旗子照舊畫在 SVG 上，所以一定在最上面。
   - 樹林：六角形格子，每一格的中心在樹林裡就種 2–4 棵樹（位置、大小照格子編號固定，不會每次不一樣），從上往下畫，影子朝右下，看起來是立體的。
   - 長草、球道：小塊的草地紋理；球道沿著發球台到旗桿的方向畫割草條紋。HEX 設成 "all" 時長草也一格一格畫成六角形（比較圖用）。
   - 球道、果嶺、沙坑、水的邊照原本的向量輪廓畫，形狀不變。
   - 一洞、一個縮放等級畫一次就留著（最多留 4 張、總共 1000 萬像素），GPS 進來、重畫建議都直接用；拖動、縮放只改畫布的 CSS 位置。
   - 樹（第二輪，2026-12-18 晚上，使用者：圓圈的樹不好看、太密）：預設「照片樹」（OpenGameArt Prime_8 的 CC0 圖，reports/vendor/trees/，LICENSE.md；
     轉角度、疊上這一套的樹冠色），圖還沒載入時先畫多邊形樹、載好重畫一次；localStorage.__terr_tree = "poly" 換成程式畫的低多邊形樹冠
     （亮面朝左上、暗面朝右下），"round" 是第一版的圓圈樹（比較用）。
     密度照球場簡圖每一塊樹林的 dens（0–1，空拍量的；沒有＝預設 0.65），一叢一叢有大有小、有空地（低頻的雜訊），不是平均鋪滿。
   - 放大時清楚：caddie.js 放開手指（縮放、拖動結束）會重畫，這裡照新的縮放等級畫一張（裝置像素比最多 3，總量有上限、舊的丟掉）。
   - 草是程式畫的。深色、淺色各一套顏色。
   caddie.js 只有一個掛勾：TERR2.draw(mapBox, svg, H, geo, key, log)，回傳 false 就照舊畫向量（drawCourse2）。 */
const TERR2 = (() => {
  const MAXPX = 5e6, TOTPX = 1.4e7, KEEP = 4, cache = [], DENS = 0.65;
  let HEX = "tree", TREE = "cc0"; try { if (localStorage.__terr_hex) HEX = localStorage.__terr_hex; if (localStorage.__terr_tree) TREE = localStorage.__terr_tree; } catch (e) {}
  /* 照片樹（CC0）：第一次用到才載入，載入前先用多邊形樹，載好之後下一次重畫就換 */
  let IMG = null, imgOk = false; const loadImg = () => { if (IMG) return; IMG = new Image(); IMG.onload = () => { imgOk = true; redraw(); }; IMG.src = "vendor/trees/tree_cc0.png"; }; if (TREE === "cc0") loadImg();
  const isDark = () => { const t = document.documentElement.dataset.theme; return t ? t === "dark" : !!(window.matchMedia && matchMedia("(prefers-color-scheme: dark)").matches); };
  const PAL = {
    dark: { out: "#0c0e0c", rough: ["#2c5a27", "#3b7032", "#20461d"], floor: ["#14331a", "#1d4322", "#0c2410"], crown: ["#78b956", "#3a7a33", "#16401b", "#0b2a10"], crown2: ["#8cbf55", "#4a8236", "#1c4a1e", "#0e2d12"], shadow: "rgba(0,0,0,.55)",
      fw: ["#6fbf47", "#80cf56"], fwEdge: "#d9f7b6", gr: ["#d4fba8", "#93d965"], grEdge: "#ffffff", sand: ["#fff4cf", "#e3cd8e"], sandEdge: "#b48c45", water: ["#4aa6ff", "#0b5fd6"], waterEdge: "#bfe2ff" },
    light: { out: "#33402f", rough: ["#3f7a33", "#4f8d40", "#336a29"], floor: ["#1f4a25", "#2a5a2e", "#163b1b"], crown: ["#9bd86c", "#4f9a3e", "#22592a", "#123d18"], crown2: ["#b0d870", "#62a63f", "#2c632c", "#18441b"], shadow: "rgba(4,20,6,.5)",
      fw: ["#7fd052", "#90de62"], fwEdge: "#e6ffcc", gr: ["#e2ffbf", "#a4e676"], grEdge: "#ffffff", sand: ["#fff7dc", "#ead69e"], sandEdge: "#b8914a", water: ["#5bb2ff", "#1670e0"], waterEdge: "#d2ebff" } };
  const rng = s => () => { s |= 0; s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
  const hash = (a, b) => { let h = Math.imul(a | 0, 374761393) + Math.imul(b | 0, 668265263) | 0; h = Math.imul(h ^ h >>> 13, 1274126177); return ((h ^ h >>> 16) >>> 0) / 4294967296; };
  const mk = (w, h) => { const c = document.createElement("canvas"); c.width = Math.max(1, Math.round(w)); c.height = Math.max(1, Math.round(h)); return c; };

  /* ---------- 小圖：草地紋理、樹 ---------- */
  const tiles = {};
  const grassTile = (pal, kind, dpr) => { const k = kind + pal.out + dpr; if (tiles[k]) return tiles[k]; const T = Math.round(72 * dpr), c = mk(T, T), x = c.getContext("2d"), r = rng(kind === "rough" ? 7 : kind === "floor" ? 11 : 3);
    const base = kind === "rough" ? pal.rough : kind === "floor" ? pal.floor : null; x.fillStyle = base ? base[0] : "rgba(0,0,0,0)"; x.fillRect(0, 0, T, T);
    const n = kind === "fw" ? 260 : 420, L = kind === "fw" ? 1.2 : 2.4; x.lineCap = "round";
    for (let i = 0; i < n * dpr * dpr / 2; i++) { const px = r() * T, py = r() * T, lt = r() < 0.5, a = kind === "fw" ? 0.05 + r() * 0.05 : 0.08 + r() * 0.12; x.strokeStyle = base ? (lt ? base[1] : base[2]) : lt ? "#fff" : "#000"; x.globalAlpha = base ? a * 3 : a; x.lineWidth = (0.6 + r() * 0.7) * dpr; const ang = -Math.PI / 2 + (r() - 0.5) * 1.2, l = (0.6 + r()) * L * dpr;
      for (const ox of [0, -T, T]) for (const oy of [0, -T, T]) { x.beginPath(); x.moveTo(px + ox, py + oy); x.lineTo(px + ox + Math.cos(ang) * l, py + oy + Math.sin(ang) * l); x.stroke(); } }
    x.globalAlpha = 1; return tiles[k] = c; };
  const treeSprite = (pal, rp, v) => { const k = "t" + pal.out + rp + "_" + v; if (tiles[k]) return tiles[k]; const S = Math.ceil(rp * 2.4), c = mk(S, S), x = c.getContext("2d"), r = rng(101 + v * 17), m = S / 2, cr = v % 3 === 2 ? pal.crown2 : pal.crown;
    const lobes = [[0, 0, 0.66]]; const nl = 5 + (v % 3); for (let i = 0; i < nl; i++) { const a = (i + r() * 0.6) / nl * Math.PI * 2, d = 0.42 + r() * 0.1; lobes.push([Math.cos(a) * d, Math.sin(a) * d, 0.4 + r() * 0.12]); }
    const blob = () => { x.beginPath(); lobes.forEach(([lx, ly, lr]) => { x.moveTo(m + (lx + lr) * rp, m + ly * rp); x.arc(m + lx * rp, m + ly * rp, lr * rp, 0, Math.PI * 2); }); };
    const g = x.createRadialGradient(m - 0.38 * rp, m - 0.42 * rp, rp * 0.05, m, m, rp * 1.12); g.addColorStop(0, cr[0]); g.addColorStop(0.45, cr[1]); g.addColorStop(0.85, cr[2]); g.addColorStop(1, cr[3]);
    blob(); x.fillStyle = g; x.fill(); x.lineWidth = Math.max(0.6, rp * 0.07); x.strokeStyle = cr[3]; x.globalAlpha = 0.55; x.stroke(); x.globalAlpha = 1;
    x.save(); blob(); x.clip(); lobes.slice(1).forEach(([lx, ly, lr]) => { if (lx + ly > 0.1) return; const gg = x.createRadialGradient(m + (lx - lr * 0.3) * rp, m + (ly - lr * 0.35) * rp, 0, m + lx * rp, m + ly * rp, lr * rp); gg.addColorStop(0, "rgba(255,255,230,.32)"); gg.addColorStop(1, "rgba(255,255,230,0)"); x.fillStyle = gg; x.fillRect(0, 0, S, S); });
    const sh = x.createRadialGradient(m + 0.55 * rp, m + 0.6 * rp, rp * 0.2, m + 0.55 * rp, m + 0.6 * rp, rp * 1.0); sh.addColorStop(0, "rgba(0,0,0,.28)"); sh.addColorStop(1, "rgba(0,0,0,0)"); x.fillStyle = sh; x.fillRect(0, 0, S, S); x.restore();
    return tiles[k] = c; };
  /* 低多邊形的樹冠（從上往下看）：外圈 7–9 點、內圈錯開半格、頂點偏左上；每一片照面朝的方向和光（左上）給亮暗 */
  const mixC = (a, b, t) => { const p = h => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16)), A = p(a), B = p(b); return "rgb(" + A.map((v, i) => Math.round(v + (B[i] - v) * t)).join(",") + ")"; };
  const polySprite = (pal, rp, v) => { const k = "p" + pal.out + rp + "_" + v; if (tiles[k]) return tiles[k]; const S = Math.ceil(rp * 2.3), c = mk(S, S), x = c.getContext("2d"), r = rng(907 + v * 31), m = S / 2, cr = v % 3 === 2 ? pal.crown2 : pal.crown;
    const n = 7 + (v % 3), a0 = r() * Math.PI * 2, out = [], mid = [], ap = [m - 0.2 * rp, m - 0.24 * rp];
    for (let i = 0; i < n; i++) { const a = a0 + (i + (r() - 0.5) * 0.35) / n * Math.PI * 2, d = rp * (0.84 + r() * 0.16); out.push([m + Math.cos(a) * d, m + Math.sin(a) * d, a]); const b = a0 + (i + 0.5) / n * Math.PI * 2, e = rp * (0.5 + r() * 0.12); mid.push([m + Math.cos(b) * e - 0.08 * rp, m + Math.sin(b) * e - 0.1 * rp, b]); }
    const L = -2.35, lit = a => 0.5 + 0.5 * Math.cos(a - L), col = t => t > 0.5 ? mixC(cr[1], cr[0], (t - 0.5) * 2) : mixC(cr[3], cr[1], t * 2);
    const tri = (A, B, C, t) => { x.beginPath(); x.moveTo(A[0], A[1]); x.lineTo(B[0], B[1]); x.lineTo(C[0], C[1]); x.closePath(); x.fillStyle = col(Math.max(0, Math.min(1, t))); x.fill(); x.lineWidth = Math.max(0.5, rp * 0.035); x.strokeStyle = x.fillStyle; x.stroke(); };
    for (let i = 0; i < n; i++) { const o1 = out[i], o2 = out[(i + 1) % n], m1 = mid[i], m0 = mid[(i + n - 1) % n]; tri(o1, o2, m1, lit(m1[2]) * 0.78 - 0.04); tri(m0, o1, m1, lit(o1[2]) * 0.7 + 0.02); }
    for (let i = 0; i < n; i++) { const m1 = mid[i], m2 = mid[(i + 1) % n]; tri(ap, m1, m2, lit((m1[2] + m2[2]) / 2 + (Math.abs(m2[2] - m1[2]) > Math.PI ? Math.PI : 0)) * 0.55 + 0.42); }
    x.beginPath(); out.forEach((q, i) => i ? x.lineTo(q[0], q[1]) : x.moveTo(q[0], q[1])); x.closePath(); x.lineWidth = Math.max(0.6, rp * 0.06); x.strokeStyle = cr[3]; x.globalAlpha = 0.6; x.stroke(); x.globalAlpha = 1;
    return tiles[k] = c; };
  /* 照片樹：轉個角度、稍微調亮暗，讓每一棵不一樣 */
  const imgSprite = (pal, rp, v) => { const k = "i" + pal.out + rp + "_" + v; if (tiles[k]) return tiles[k]; const S = Math.ceil(rp / 0.34), c = mk(S, S), x = c.getContext("2d"), cr = v % 3 === 2 ? pal.crown2 : pal.crown; x.translate(S / 2, S / 2); x.rotate(v * 1.1); x.drawImage(IMG, -S / 2, -S / 2, S, S); x.setTransform(1, 0, 0, 1, 0, 0);
    /* 原圖偏藍灰：同形狀的一層樹冠色疊上去（color＋screen），和多邊形樹同一套顏色 */
    const t = mk(S, S), y = t.getContext("2d"); y.fillStyle = cr[1]; y.fillRect(0, 0, S, S); y.globalCompositeOperation = "destination-in"; y.drawImage(c, 0, 0);
    x.globalCompositeOperation = "color"; x.globalAlpha = 0.7; x.drawImage(t, 0, 0); x.globalCompositeOperation = "screen"; x.globalAlpha = 0.35; x.drawImage(t, 0, 0); x.globalCompositeOperation = "destination-in"; x.globalAlpha = 1; x.translate(S / 2, S / 2); x.rotate(v * 1.1); x.drawImage(IMG, -S / 2, -S / 2, S, S); x.setTransform(1, 0, 0, 1, 0, 0); x.globalCompositeOperation = "source-over";
    return tiles[k] = c; };
  const shadowSprite = (pal, rp) => { const k = "s" + pal.out + rp; if (tiles[k]) return tiles[k]; const S = Math.ceil(rp * 2.6), c = mk(S, S), x = c.getContext("2d"), m = S / 2; x.translate(m, m); x.scale(1.08, 0.86); const g = x.createRadialGradient(0, 0, rp * 0.35, 0, 0, rp * 1.12); g.addColorStop(0, pal.shadow); g.addColorStop(1, "rgba(0,0,0,0)"); x.fillStyle = g; x.beginPath(); x.arc(0, 0, rp * 1.12, 0, Math.PI * 2); x.fill(); return tiles[k] = c; };

  /* ---------- 一張地形畫布 ---------- */
  const polys = g => (g || []).filter(p => p && p.length >= 3 && Array.isArray(p[0]));
  const render = (H, geo, R, p, dpr, pal) => {
    const t0 = performance.now(), W = Math.ceil((R[2] - R[0]) * p), Hh = Math.ceil((R[3] - R[1]) * p), cv = mk(W, Hh), x = cv.getContext("2d"), X = q => (q[0] - R[0]) * p, Y = q => (q[1] - R[1]) * p;
    const path = list => { x.beginPath(); list.forEach(pl => { pl.forEach((q, i) => i ? x.lineTo(X(q), Y(q)) : x.moveTo(X(q), Y(q))); x.closePath(); }); };
    const fillP = (list, style, cx) => { if (!list.length) return; const c = cx || x; c.beginPath(); list.forEach(pl => { pl.forEach((q, i) => i ? c.lineTo(X(q), Y(q)) : c.moveTo(X(q), Y(q))); c.closePath(); }); c.fillStyle = style; c.fill(); };
    const G = k => polys(geo[k]);
    /* 每一點是什麼地形（中心點查表）：0 場外、1 長草、2 樹林、3 球道、4 水、5 沙坑、6 果嶺 */
    const q = Math.min(1, 900 / Math.max(R[2] - R[0], R[3] - R[1])), CW = Math.ceil((R[2] - R[0]) * q), CH = Math.ceil((R[3] - R[1]) * q), cc = mk(CW, CH).getContext("2d", { willReadFrequently: true });
    /* 樹林另外在綠色通道記密度（dens 0–1；沒有＝預設），樹林切塊之間 1 公尺的縫用同色的線補起來 */
    const seam = 1.8 / ((H.k || 1) * 0.9144);
    ["outline", "tree", "fairway", "water", "sand", "green"].forEach((k, i) => { const L = G(k); if (!L.length) return; L.forEach(pl => { cc.beginPath(); pl.forEach((pt, j) => j ? cc.lineTo((pt[0] - R[0]) * q, (pt[1] - R[1]) * q) : cc.moveTo((pt[0] - R[0]) * q, (pt[1] - R[1]) * q)); cc.closePath(); cc.fillStyle = `rgb(${(i + 1) * 36},${k === "tree" ? Math.round(250 * (pl.dens >= 0 ? pl.dens : DENS)) : 0},0)`; cc.fill(); if (k === "tree") { cc.lineWidth = seam * q; cc.strokeStyle = cc.fillStyle; cc.lineJoin = "round"; cc.stroke(); } }); });
    const cd = cc.getImageData(0, 0, CW, CH).data, ix = (ux, uy) => { const i = Math.floor((ux - R[0]) * q), j = Math.floor((uy - R[1]) * q); return i < 0 || j < 0 || i >= CW || j >= CH ? -1 : (j * CW + i) * 4; }, cls = (ux, uy) => { const o = ix(ux, uy); return o < 0 ? 0 : Math.min(6, Math.round(cd[o] / 36)); }, densAt = (ux, uy) => { const o = ix(ux, uy); return o < 0 ? DENS : cd[o + 1] / 250; };
    /* 場外、長草 */
    x.fillStyle = pal.out; x.fillRect(0, 0, W, Hh);
    const pat = (kind) => { const pt = x.createPattern(grassTile(pal, kind, dpr), "repeat"); return pt; };
    fillP(G("outline"), pat("rough"));
    /* 六角形格子：大小照實際的碼數（樹冠約 7 碼），太小時一級一級放大，縮放時同一級的樹不會跑來跑去 */
    const scss = p / dpr, base = 7 / (H.k || 1); let hs = base; while (hs * scss < 8.5) hs *= 2;
    const hw = Math.sqrt(3) * hs, cells = []; for (let r = Math.floor(R[1] / (1.5 * hs)) - 1, r1 = Math.ceil(R[3] / (1.5 * hs)) + 1; r <= r1; r++) for (let c = Math.floor(R[0] / hw) - 1, c1 = Math.ceil(R[2] / hw) + 1; c <= c1; c++) { const cx = c * hw + (r & 1 ? hw / 2 : 0), cy = r * 1.5 * hs; cells.push([cx, cy, c, r, cls(cx, cy)]); }
    const hexP = (cx, cy, s) => { x.beginPath(); for (let i = 0; i < 6; i++) { const a = Math.PI / 6 + i * Math.PI / 3, px = X([cx + Math.cos(a) * s, 0]), py = Y([0, cy + Math.sin(a) * s]); i ? x.lineTo(px, py) : x.moveTo(px, py); } x.closePath(); };
    if (HEX === "all") { x.save(); path(G("outline")); x.clip(); cells.forEach(([cx, cy, c, r, k]) => { if (k !== 1) return; const t = hash(c, r) - 0.5; hexP(cx, cy, hs * 0.98); x.fillStyle = t > 0 ? `rgba(255,255,210,${t * 0.14})` : `rgba(0,0,0,${-t * 0.2})`; x.fill(); x.lineWidth = Math.max(1, dpr * 0.8); x.strokeStyle = "rgba(0,0,0,.16)"; x.stroke(); }); x.restore(); }
    /* 樹林的地面 */
    { const fl = pat("floor"), tl = G("tree"); fillP(tl, fl); x.lineWidth = seam * p; x.strokeStyle = fl; x.lineJoin = "round"; tl.forEach(pl => { x.beginPath(); pl.forEach((q2, i) => i ? x.lineTo(X(q2), Y(q2)) : x.moveTo(X(q2), Y(q2))); x.closePath(); x.stroke(); }); }
    /* 球道：割草條紋（沿發球台 → 旗桿） */
    const fw = G("fairway"), ang = H.tee && H.pin ? Math.atan2(H.pin[1] - H.tee[1], H.pin[0] - H.tee[0]) : -Math.PI / 2;
    const stripes = (list, cols, bw, sh) => { if (!list.length) return; x.save(); if (sh) { x.shadowColor = "rgba(0,0,0,.42)"; x.shadowBlur = 3 * dpr; x.shadowOffsetY = 1.4 * dpr; } fillP(list, cols[0]); x.restore(); x.save(); fillP(list, cols[0]); x.clip(); const cx = W / 2, cy = Hh / 2, D = Math.hypot(W, Hh); x.translate(cx, cy); x.rotate(ang + Math.PI / 2); x.fillStyle = cols[1]; for (let s = -D; s < D; s += 2 * bw) x.fillRect(s, -D, bw, 2 * D); x.restore(); x.save(); fillP(list, "rgba(0,0,0,0)"); x.clip(); x.fillStyle = pat("fw"); x.fillRect(0, 0, W, Hh); x.restore(); };
    stripes(fw, pal.fw, Math.max(4 * dpr, 11 / (H.k || 1) * p));
    /* 水、沙坑：凹下去（內側的影子） */
    const sink = (list, cols, edge, lw) => { if (!list.length) return; list.forEach(pl => { const xs = pl.map(X), ys = pl.map(Y), y0 = Math.min(...ys), y1 = Math.max(...ys), x0 = Math.min(...xs), x1 = Math.max(...xs); const g = cols.length > 2 ? null : x.createLinearGradient(0, y0, 0, y1); if (g) { g.addColorStop(0, cols[0]); g.addColorStop(1, cols[1]); } const g2 = x.createRadialGradient((x0 + x1) / 2, y0 + (y1 - y0) * 0.4, 0, (x0 + x1) / 2, (y0 + y1) / 2, Math.max(x1 - x0, y1 - y0) * 0.7); g2.addColorStop(0, cols[0]); g2.addColorStop(1, cols[1]);
      fillP([pl], edge === pal.waterEdge ? g : g2); x.save(); fillP([pl], "rgba(0,0,0,0)"); x.clip(); x.shadowColor = "rgba(0,0,0,.5)"; x.shadowBlur = 3 * dpr; x.shadowOffsetY = 1.6 * dpr; x.lineWidth = 2.5 * dpr; x.strokeStyle = "rgba(0,0,0,.35)"; x.beginPath(); pl.forEach((q, i) => i ? x.lineTo(X(q), Y(q)) : x.moveTo(X(q), Y(q))); x.closePath(); x.stroke(); x.restore();
      if (edge === pal.waterEdge) { x.save(); fillP([pl], "rgba(0,0,0,0)"); x.clip(); const r = rng(pl.length * 31 + Math.round(x0)); x.strokeStyle = "rgba(255,255,255,.22)"; x.lineWidth = Math.max(1, 0.9 * dpr); x.lineCap = "round"; for (let i = 0, n = Math.min(60, (x1 - x0) * (y1 - y0) / (900 * dpr * dpr)); i < n; i++) { const px = x0 + r() * (x1 - x0), py = y0 + r() * (y1 - y0), l = (4 + r() * 6) * dpr; x.beginPath(); x.moveTo(px - l, py); x.quadraticCurveTo(px, py - 1.6 * dpr, px + l, py); x.stroke(); } x.restore(); }
      x.lineWidth = lw * dpr; x.strokeStyle = edge; x.lineJoin = "round"; x.beginPath(); pl.forEach((q, i) => i ? x.lineTo(X(q), Y(q)) : x.moveTo(X(q), Y(q))); x.closePath(); x.stroke(); }); };
    if (fw.length) { x.lineWidth = 1.4 * dpr; x.strokeStyle = pal.fwEdge; x.lineJoin = "round"; x.globalAlpha = 0.85; fw.forEach(pl => { x.beginPath(); pl.forEach((q, i) => i ? x.lineTo(X(q), Y(q)) : x.moveTo(X(q), Y(q))); x.closePath(); x.stroke(); }); x.globalAlpha = 1; }
    sink(G("water"), pal.water, pal.waterEdge, 2); sink(G("sand"), pal.sand, pal.sandEdge, 1.6);
    /* 果嶺：微微隆起、細的割草條紋 */
    G("green").forEach(pl => { const xs = pl.map(X), ys = pl.map(Y), cx = (Math.min(...xs) + Math.max(...xs)) / 2, cy = (Math.min(...ys) + Math.max(...ys)) / 2, rr = Math.max(Math.max(...xs) - Math.min(...xs), Math.max(...ys) - Math.min(...ys)) * 0.6, g = x.createRadialGradient(cx - rr * 0.15, cy - rr * 0.2, 0, cx, cy, rr); g.addColorStop(0, pal.gr[0]); g.addColorStop(1, pal.gr[1]);
      x.save(); x.shadowColor = "rgba(0,0,0,.45)"; x.shadowBlur = 3 * dpr; x.shadowOffsetY = 1.6 * dpr; fillP([pl], g); x.restore(); x.save(); fillP([pl], "rgba(0,0,0,0)"); x.clip(); x.translate(cx, cy); x.rotate(ang + Math.PI / 2); x.fillStyle = "rgba(255,255,255,.12)"; const bw = Math.max(2.5 * dpr, 3.5 / (H.k || 1) * p); for (let s = -rr * 1.5; s < rr * 1.5; s += 2 * bw) x.fillRect(s, -rr * 1.5, bw, rr * 3); x.restore();
      x.lineWidth = 1.8 * dpr; x.strokeStyle = pal.grEdge; x.lineJoin = "round"; x.beginPath(); pl.forEach((q, i) => i ? x.lineTo(X(q), Y(q)) : x.moveTo(X(q), Y(q))); x.closePath(); x.stroke(); });
    /* 樹：每一格 2–4 棵（中心在樹林裡的格子種在中間一圈；中心不在、但格子邊上碰到樹林的（小塊的樹林）種在邊上那一圈，只留落在樹林裡的），先畫全部的影子，再從上往下畫樹冠 */
    const trees = [];
    if (TREE === "round") cells.forEach(([cx, cy, c, r, k]) => { if (!k) return; const n = 2 + Math.floor(hash(c, r) * 3); for (let i = 0; i < n; i++) { const a = (i + hash(c * 7 + i, r * 13 - i) * 0.8) / n * Math.PI * 2, d = (k === 2 ? 0.25 + hash(c - i * 5, r + i * 3) * 0.45 : 0.55 + hash(c - i * 5, r + i * 3) * 0.35) * hs, tx = cx + Math.cos(a) * d, ty = cy + Math.sin(a) * d; if (cls(tx, ty) !== 2) continue; trees.push([tx, ty, hs * (0.5 + hash(c + i * 11, r - i * 7) * 0.22), Math.floor(hash(r * 3 + i, c * 5 + 1) * 6)]); } });
    else {
      /* 一格 0–4 棵：期望值＝密度 ×（0.5＋2.5×叢聚的雜訊），雜訊約 30 碼一個起伏（一叢一叢、中間有空地）；大小也跟著叢聚變 */
      const K = H.k || 1, vn = (u, w) => { const xi = Math.floor(u), yi = Math.floor(w), fx = u - xi, fy = w - yi, sm = t => t * t * (3 - 2 * t), A = hash(xi, yi), B = hash(xi + 1, yi), C = hash(xi, yi + 1), D = hash(xi + 1, yi + 1), uu = sm(fx), vv = sm(fy); return A + (B - A) * uu + (C - A) * vv + (A - B - C + D) * uu * vv; };
      cells.forEach(([cx, cy, c, r, k]) => { if (!k) return; const cl = vn(cx * K / 30 + 0.5, cy * K / 30 + 0.5), dn = k === 2 ? densAt(cx, cy) : DENS, n = Math.min(4, Math.floor(dn * (0.5 + 2.5 * cl) + hash(c * 3 + 1, r * 7 + 2))); for (let i = 0; i < n; i++) { const a = (i + hash(c * 7 + i, r * 13 - i) * 0.9) / Math.max(1, n) * Math.PI * 2, d = (n === 1 ? hash(c - i * 5, r + i * 3) * 0.35 : 0.3 + hash(c - i * 5, r + i * 3) * 0.5) * hs, tx = cx + Math.cos(a) * d, ty = cy + Math.sin(a) * d; if (cls(tx, ty) !== 2) continue; trees.push([tx, ty, hs * (0.36 + hash(c + i * 11, r - i * 7) * 0.26 + cl * 0.2), Math.floor(hash(r * 3 + i, c * 5 + 1) * 6)]); } });
    }
    trees.sort((a, b) => a[1] - b[1] || a[0] - b[0]);
    const sty = TREE === "cc0" && imgOk ? "cc0" : TREE === "round" ? "round" : "poly";
    if (sty !== "cc0") trees.forEach(([tx, ty, tr]) => { const rp = Math.max(2, Math.round(tr * p)), s = shadowSprite(pal, rp); x.drawImage(s, X([tx, 0]) + rp * 0.42 - s.width / 2, Y([0, ty]) + rp * 0.55 - s.height / 2); });
    trees.forEach(([tx, ty, tr, v]) => { const rp = Math.max(2, Math.round(tr * p)), s = sty === "cc0" ? imgSprite(pal, rp, v) : sty === "round" ? treeSprite(pal, rp, v) : polySprite(pal, rp, v); x.drawImage(s, X([tx, 0]) - s.width / 2, Y([0, ty]) - s.height / 2); });
    return { cv, ms: Math.round(performance.now() - t0), n: trees.length, cells: cells.length };
  };

  /* ---------- 放進球洞圖 ---------- */
  const regionOf = (H, geo) => { let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity; const add = q => { if (!q) return; x0 = Math.min(x0, q[0]); y0 = Math.min(y0, q[1]); x1 = Math.max(x1, q[0]); y1 = Math.max(y1, q[1]); }; ["outline", "tree", "fairway", "water", "sand", "green"].forEach(k => polys(geo[k]).forEach(pl => pl.forEach(add))); add(H.tee); add(H.pin); if (!isFinite(x0)) return null; const m = 80; return [x0 - m, y0 - m, x1 + m, y1 + m]; };
  const place = (box, svg, ent) => { try { const m = svg.getScreenCTM(); if (!m || !m.a) return false; const r = box.getBoundingClientRect(), s = m.a / ent.p; ent.cv.style.transform = `translate(${m.a * ent.R[0] + m.e - r.left - box.clientLeft}px,${m.d * ent.R[1] + m.f - r.top - box.clientTop}px) scale(${s})`; return true; } catch (e) { return false; } };
  let obs = null, cur = null; const redraw = () => cur && cur.args && cur.svg.isConnected ? draw(...cur.args) : false;
  const draw = (box, svg, H, geo, key, log) => {
    try {
      if (!H || !geo || H.ld || !svg) return false;
      const vb = svg.viewBox.baseVal, sr = svg.getBoundingClientRect(); if (!vb || !vb.width || !sr.width) return false;
      const dpr = Math.min(3, window.devicePixelRatio || 1), scss = Math.min(sr.width / vb.width, sr.height / vb.height), want = scss * dpr, pb = Math.pow(2, Math.ceil(Math.log2(want) * 2 - 0.15) / 2), th = isDark() ? "dark" : "light", pal = PAL[th];
      let R = regionOf(H, geo); if (!R) return false;
      if (TREE === "cc0") loadImg(); const ck = [key, th, HEX, TREE + (TREE === "cc0" && !imgOk ? "-wait" : "")].join("|"), V = [vb.x, vb.y, vb.x + vb.width, vb.y + vb.height];
      const covers = e => e.R[0] <= Math.max(R[0], V[0]) + 1 && e.R[1] <= Math.max(R[1], V[1]) + 1 && e.R[2] >= Math.min(R[2], V[2]) - 1 && e.R[3] >= Math.min(R[3], V[3]) - 1;
      let ent = cache.find(e => e.ck === ck && e.geo === geo && e.p === pb && covers(e));
      if (!ent) {
        let p = pb; if ((R[2] - R[0]) * (R[3] - R[1]) * p * p > MAXPX) { const mx = (V[2] - V[0]) * 0.25, my = (V[3] - V[1]) * 0.25; R = [Math.max(R[0], V[0] - mx), Math.max(R[1], V[1] - my), Math.min(R[2], V[2] + mx), Math.min(R[3], V[3] + my)]; if (R[2] <= R[0] || R[3] <= R[1]) return false; while ((R[2] - R[0]) * (R[3] - R[1]) * p * p > MAXPX) p /= Math.SQRT2; }
        const out = render(H, geo, R, p, dpr, pal); ent = { ck, geo, p: pb, R, cv: out.cv, px: out.cv.width * out.cv.height };
        out.cv.className = "cad-terr"; cache.unshift(ent); let tot = 0; for (let i = 0; i < cache.length; i++) { tot += cache[i].px; if (i >= KEEP || (i && tot > TOTPX)) { cache[i].cv.width = cache[i].cv.height = 0; cache.splice(i--, 1); } }
        window.__terrMs = out.ms; if (log) try { log("terrain", { ms: out.ms, px: out.cv.width + "x" + out.cv.height, trees: out.n, cells: out.cells, dpr, hex: HEX, tree: TREE }); } catch (e) {}
      } else { cache.splice(cache.indexOf(ent), 1); cache.unshift(ent); }
      box.style.isolation = "isolate"; box.style.background = pal.out; ent.cv.style.cssText = "position:absolute;left:0;top:0;z-index:-1;pointer-events:none;transform-origin:0 0;width:" + ent.cv.width + "px;height:" + ent.cv.height + "px";
      box.querySelectorAll(":scope > canvas.cad-terr").forEach(c => { if (c !== ent.cv) c.remove(); }); if (ent.cv.parentNode !== box || box.firstChild !== ent.cv) box.prepend(ent.cv); const bg = svg.querySelector(":scope > rect"); if (bg) bg.setAttribute("fill", "none");
      cur = { box, svg, ent, geo, args: [box, svg, H, geo, key, log] }; place(box, svg, ent);
      if (obs) obs.disconnect(); obs = new MutationObserver(() => { if (cur && cur.svg === svg) place(box, svg, cur.ent); }); obs.observe(svg, { attributes: true, attributeFilter: ["viewBox", "style"] });
      return true;
    } catch (e) { try { log && log("terrainerr", { e: String(e).slice(0, 200) }); } catch (er) {} return false; }
  };
  /* 畫面大小變了（轉向）：位置跟著重算一次 */
  addEventListener("resize", () => { if (cur && cur.svg.isConnected) requestAnimationFrame(() => place(cur.box, cur.svg, cur.ent)); });
  return { draw, render, PAL, set hex(v) { HEX = v; }, set tree(v) { TREE = v; }, redraw, get style() { return [TREE, imgOk, !!(cur && cur.args)]; }, get geo() { return cur && cur.geo; } };
})();
