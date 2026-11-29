const REPORT = __DATA__;
const NS = "http://www.w3.org/2000/svg";
const el = (tag, attrs, parent, text) => { const e = document.createElementNS(NS, tag); for (const k in attrs) e.setAttribute(k, attrs[k]); if (text != null) e.textContent = text; if (parent) parent.appendChild(e); return e; };
const h = (tag, cls, parent, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; if (parent) parent.appendChild(e); return e; };

const BIN = 10;   // 色條每格 10 碼
const OK = REPORT.success;   // 成功門檻：眾數的幾成
const THEME = document.documentElement.dataset.theme || "", DARK = THEME ? THEME === "dark" : matchMedia("(prefers-color-scheme: dark)").matches;
const STOPS = DARK ? [[57, 135, 229], [138, 138, 132], [235, 96, 96]] : [[42, 120, 214], [226, 224, 216], [227, 73, 72]];   // 少=藍 → 中性 → 多=紅
const heat = t => { const u = t * 2, a = STOPS[u < 1 ? 0 : 1], b = STOPS[u < 1 ? 1 : 2], f = u < 1 ? u : u - 1;
  return "rgb(" + a.map((v, i) => Math.round(v + (b[i] - v) * f)).join(",") + ")"; };
// 球桿距離圖專用的機率色階：藍（少）→ 紫 → 紅（多），中間不經過灰色，才不會和「沒成功的灰點」混淆
const PSTOPS = DARK ? [[57, 135, 229], [170, 105, 215], [235, 96, 96]] : [[42, 120, 214], [150, 90, 200], [227, 73, 72]];
const prob = t => { const u = t * 2, a = PSTOPS[u < 1 ? 0 : 1], b = PSTOPS[u < 1 ? 1 : 2], f = u < 1 ? u : u - 1;
  return "rgb(" + a.map((v, i) => Math.round(v + (b[i] - v) * f)).join(",") + ")"; };
const WIDE_R = () => innerWidth >= 900;
const NARROW = () => innerWidth <= 640;
// 寬度不夠時：圖照 min 寬度畫（字不縮小），外框改成可以左右滑動
const wide = (host, min, mobile) => { const cw = host.clientWidth; if (cw >= min) return cw;
  const w = mobile || min; host.classList.add("scroll"); host.style.setProperty("--w", w + "px"); return w; };
// 球場示意圖的畫法：長草是底色，樹林用深色加樹冠的圓點，球道用淺色斜條紋加亮邊，果嶺最亮，沙坑米色，水藍色
const COURSE_STYLE = { outline: { fill: "#4a8a3c" }, tree: { fill: "url(#pTree)", stroke: "#14351b", "stroke-width": 3, "stroke-linejoin": "round" }, water: { fill: "#3d8fe6", stroke: "#8cc4ff", "stroke-width": 1.5 },
  fairway: { fill: "url(#pFw)", stroke: "#c9f0a2", "stroke-width": 1.6, "stroke-linejoin": "round" }, sand: { fill: "#f1e2b4", stroke: "#b9a36a", "stroke-width": 1 }, green: { fill: "#b5ec83", stroke: "#e6ffc9", "stroke-width": 1.4, "stroke-linejoin": "round" } };
// 桿弟頁的球場配色：長草與樹林收暗，球道、果嶺、沙坑、水要一眼分得出來；邊線不隨放大變粗
const NS2 = { "vector-effect": "non-scaling-stroke", "stroke-linejoin": "round" };
const CADDIE_STYLE = { outline: { fill: "#2f5f28" }, tree: Object.assign({ fill: "url(#pTree2)", stroke: "#0f2814", "stroke-width": 1 }, NS2), water: Object.assign({ fill: "#1683ff", stroke: "#c3e4ff", "stroke-width": 2.2 }, NS2),
  fairway: Object.assign({ fill: "url(#pFw2)", stroke: "#dcf8bd", "stroke-width": 1.6 }, NS2), sand: Object.assign({ fill: "#f7e8b8", stroke: "#b9924a", "stroke-width": 1.8 }, NS2), green: Object.assign({ fill: "#bff58e", stroke: "#ffffff", "stroke-width": 1.8 }, NS2) };
const CADDIE_STYLE2 = { outline: { fill: "#2c5a27" }, tree: Object.assign({ fill: "url(#pTree3)", stroke: "#0b2010", "stroke-width": 1 }, NS2), water: Object.assign({ fill: "url(#gWater)", stroke: "#bfe2ff", "stroke-width": 2 }, NS2), fairway: Object.assign({ fill: "url(#pFw3)", stroke: "#d9f7b6", "stroke-width": 1.4 }, NS2), sand: Object.assign({ fill: "url(#gSand)", stroke: "#b48c45", "stroke-width": 1.6 }, NS2), green: Object.assign({ fill: "url(#gGreen)", stroke: "#ffffff", "stroke-width": 1.8 }, NS2) };
const drawCourse2 = (svg, geo) => ["outline", "tree", "fairway", "water", "sand", "green"].forEach(key => { const g = el("g", key === "tree" ? { filter: "url(#fTree)" } : key === "fairway" || key === "green" ? { filter: "url(#fLift)" } : key === "water" || key === "sand" ? { filter: "url(#fSink)" } : {}, svg); (geo[key] || []).forEach(p => el("polygon", Object.assign({ points: p.map(q => q.join(",")).join(" ") }, CADDIE_STYLE2[key]), g)); });
const drawCourse = (svg, geo, style) => ["outline", "tree", "fairway", "water", "sand", "green"].forEach(key => (geo[key] || []).forEach(p => el("polygon", Object.assign({ points: p.map(q => q.join(",")).join(" ") }, (style || COURSE_STYLE)[key]), svg)));
const DRAW = {
  box(sec, host) {
    const d = sec.data, W = wide(host, 560, 1000), H = 600, m = { l: 104, r: 34, t: 12, b: 136 };
    const all = d.flatMap(x => x.pts).sort((p, q) => p - q);
    const top = Math.ceil(all[Math.floor(all.length * 0.997)] * 1.02 / 50) * 50;   // 極端離群值不拉長座標軸（滑鼠提示仍顯示最遠值）
    const y = v => m.t + (H - m.t - m.b) * (1 - v / top), band = (W - m.l - m.r) / d.length, bw = Math.min(22, band * 0.24);
    const svg = el("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": sec.title }, host);
    for (let v = 0; v <= top; v += 50) {
      el("line", { x1: m.l, x2: W - m.r, y1: y(v), y2: y(v), stroke: v ? "var(--grid)" : "var(--axis)", "stroke-width": 1 }, svg);
      el("text", { x: m.l - 8, y: y(v) + 4, "text-anchor": "end", class: "tick" }, svg, v);
    }
    const tip = h("div", "tip", host);
    [["使用率", 38], ["近 10 場使用率", 55], ["成功率", 76], ["近 10 場成功率", 93]].forEach(([t, dy]) => el("text", { x: m.l - 12, y: H - m.b + dy, "text-anchor": "end", class: "xn" }, svg, t));   // 列標題只寫一次，放最左邊
    const arrowed = (xx, yy, now, base, good) => { const tx = el("text", { x: xx, y: yy, "text-anchor": "middle", class: "xn" }, svg, now == null ? "—" : now + "%");
      if (now != null && Math.abs(now - base) >= 3) { const up = now > base, sp = el("tspan", { dx: 3, fill: good ? (up ? "var(--up)" : "var(--down)") : "var(--muted)" }, tx); sp.textContent = up ? "▲" : "▼"; } };
    const groups = []; d.forEach((c, i) => { const g = groups[groups.length - 1]; if (g && g.name === c.group) g.to = i; else groups.push({ name: c.group, from: i, to: i }); });
    groups.forEach((g, gi) => { const x1 = m.l + band * g.from + 8, x2 = m.l + band * (g.to + 1) - 8, yy = H - m.b + 108;
      const c0 = d[g.from]; if (c0.grouped) { const gx = (x1 + x2) / 2;   // 切球桿：整組共用「一次上果嶺」的比例
        el("text", { x: gx, y: H - m.b + 76, "text-anchor": "middle", class: "xl", "font-weight": 600 }, svg, c0.success + "%");
        const tx = el("text", { x: gx, y: H - m.b + 93, "text-anchor": "middle", class: "xl", "font-weight": 600 }, svg, c0.success10 + "%");
        if (Math.abs(c0.success10 - c0.success) >= 3) { const up = c0.success10 > c0.success, sp = el("tspan", { dx: 3, fill: up ? "var(--up)" : "var(--down)" }, tx); sp.textContent = up ? "▲" : "▼"; } }
      el("line", { x1, x2, y1: yy, y2: yy, stroke: "var(--axis)", "stroke-width": 1.5 }, svg);
      el("text", { x: (x1 + x2) / 2, y: yy + 18, "text-anchor": "middle", class: "xl", "font-weight": 600 }, svg, g.name);
      if (gi) el("line", { x1: x1 - 8, x2: x1 - 8, y1: m.t, y2: H - m.b, stroke: "var(--axis)", "stroke-width": 1, "stroke-dasharray": "3 4" }, svg); });
    d.forEach((c, i) => {
      const mid = m.l + band * (i + 0.5), cx = mid + band * 0.2, g = el("g", {}, svg);
      const jw = band * 0.42, x0 = mid - band * 0.4;
      const bins = {}; c.pts.forEach(v => { const k = Math.floor(v / BIN); bins[k] = (bins[k] || 0) + 1; });
      const peak = Math.max(...Object.values(bins)), modeK = +Object.keys(bins).find(k => bins[k] === peak);
      c.pts.forEach((v, k) => { const r = Math.sin(k * 12.9898 + i * 78.233) * 43758.5453, j = r - Math.floor(r);   // 固定的假亂數，重畫時點不會跳動
        if (v > top) return;
        const inside = v >= OK * c.mode;   // 成功的球（打到眾數的 90% 以上）用右邊色條同一格的顏色，沒成功的用淡灰
        el("circle", { cx: x0 + j * jw, cy: y(v), r: 2.3, fill: inside ? prob(bins[Math.floor(v / BIN)] / peak) : "var(--ink2)", "fill-opacity": inside ? 0.75 : 0.25 }, g); });
      for (const k in bins) { const lo = Math.max(k * BIN, OK * c.mode), hi = Math.min(k * BIN + BIN, c.p95); if (hi - lo < 1) continue;
        el("rect", { x: cx - bw / 2, y: y(hi) + 0.5, width: bw, height: Math.max(y(lo) - y(hi) - 1, 1), rx: 2, fill: prob(bins[k] / peak) }, g); }
      el("line", { x1: cx - bw / 2 - 3, x2: cx + bw / 2 + 3, y1: y(c.med), y2: y(c.med), stroke: "var(--ink)", "stroke-width": 1.5 }, g);
      const ym = y(c.mode), xr = cx + bw / 2;
      el("path", { d: `M${xr + 2},${ym} l8,-5 v10 z`, fill: "var(--ink)" }, g);
      el("text", { x: xr + 13, y: ym + 5, class: "xl", "font-weight": 700, "font-size": 14 }, g, c.mode);
      let yl = y(c.med); if (Math.abs(yl - ym) < 14) yl = ym + (yl >= ym ? 14 : -14);
      el("text", { x: xr + 13, y: yl + 4, class: "xn" }, g, c.med);
      el("text", { x: mid, y: H - m.b + 20, "text-anchor": "middle", class: "xl" }, svg, c.club);
      el("text", { x: mid, y: H - m.b + 38, "text-anchor": "middle", class: "xn" }, svg, c.share + "%");
      arrowed(mid, H - m.b + 55, c.share10, c.share, false);
      if (!c.grouped) { el("text", { x: mid, y: H - m.b + 76, "text-anchor": "middle", class: "xn" }, svg, c.success + "%");
        arrowed(mid, H - m.b + 93, c.success10, c.success, true); }
      const hit = el("rect", { x: mid - band / 2, y: m.t, width: band, height: H - m.t - m.b, fill: "transparent" }, svg);
      hit.addEventListener("mousemove", e => {
        const sb = svg.getBoundingClientRect(), py = (e.clientY - sb.top) * H / sb.height;
        const k = Math.floor(top * (1 - (py - m.t) / (H - m.t - m.b)) / BIN), cnt = bins[k] || 0;
        tip.replaceChildren(); h("b", "", tip, `${c.club}（${c.n} 桿）`);
        const pr = h("div", "", tip); h("span", "", pr, `${k * BIN}–${k * BIN + BIN} 碼的機率`); h("span", "", pr, (100 * cnt / c.n).toFixed(1) + "%");
        [["眾數（最常打出）", c.mode], [c.grouped ? "一次上果嶺（整組）" : "成功率", c.success + "%"], ["95%", c.p95], ["中位數", c.med], ["平均", c.mean], ["5%", c.p5]]
          .forEach(([k, v]) => { const r = h("div", "", tip); h("span", "", r, k); h("span", "", r, String(v).endsWith("%") ? v : v + " 碼"); });
        tip.style.display = "block";
        // 提示框固定在圖的上緣，自動挑最靠右、且下方沒有資料的位置，不蓋到任何一桿
        const f = sb.height / H, tw = tip.offsetWidth, th = tip.offsetHeight + 10;
        const clearBelow = top * (1 - (th / f - m.t) / (H - m.t - m.b));
        let left = sb.width - tw - 8;
        for (let r = d.length; r >= 1; r--) {
          const right = (m.l + band * r) * f, l = right - tw, i0 = Math.max(Math.floor((l / f - m.l) / band), 0);
          if (l < m.l * f) break;
          if (d.slice(i0, r).every(x => Math.min(x.max, top) < clearBelow)) { left = l; break; }
        }
        tip.style.left = left + "px"; tip.style.top = "4px"; tip.style.right = "auto";
      });
      hit.addEventListener("mouseleave", () => (tip.style.display = "none"));
    });
    const lg = h("div", "legend", host.parentNode);
    const sw = [0.1, 0.3, 0.5, 0.75, 1].map(t => `<rect x="${(t === 1 ? 4 : [0.1, 0.3, 0.5, 0.75].indexOf(t)) * 15}" y="1" width="14" height="12" rx="2" fill="${prob(t)}"/>`).join("");
    lg.innerHTML = `<span><svg width="12" height="14"><path d="M1,7 l9,-5 v10 z" fill="var(--ink)"/></svg>眾數：最常打出的距離（粗體）</span><span>機率　低<svg width="75" height="14">${sw}</svg>高</span><span><svg width="16" height="14"><line x1="1" y1="7" x2="15" y2="7" stroke="var(--ink)" stroke-width="3"/></svg>中位數（小字）</span><span>色條與彩色的點：成功的範圍</span><span><svg width="14" height="14"><circle cx="7" cy="7" r="2.5" fill="var(--ink2)" fill-opacity=".4"/></svg>沒成功的球</span><span>成功：打到眾數的 90% 以上；切球桿的成功是切一次就上果嶺</span>`;
    host.after(lg);
  },
};

