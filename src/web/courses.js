// 場次總表：一列一場，可篩選類別，點一下展開該場 18 洞明細
// 球場紀錄：選球場 → 一洞一張大圖，左右滑動；每一洞疊上歷次的路線
DRAW.courses = (sec, host) => {
  const MAPC = { outline: "#2f5d2a", tree: "#1c3a1e", fairway: "#58963f", water: "#3c6edc", sand: "#e1cdaa", green: "#8ccd6e" }, SHOTC = { d: "#ff5a5a", w: "#ffa51f", i: "#5aa9ff", c: "#ffffff" };
  let ci = 0, li = 0, region = sec.data[0].region, map = null, marks = [];
  const regions = ["北台灣", "中台灣", "南台灣", "越南河內", "越南", "國外", "其他"].filter(g => sec.data.some(c => c.region === g)), s0 = h("div", "filters", host), mapEl = h("div", "cmap", host); mapEl.style.display = "none";
  const fit = () => { if (!map) return; map.invalidateSize(); const pts = sec.data.filter(c => c.region === region && c.ll).map(c => c.ll), all = sec.data.filter(c => c.ll).map(c => c.ll); if (pts.length) map.fitBounds(pts, { padding: [48, 48], maxZoom: 11 }); else if (all.length) map.fitBounds(all, { padding: [48, 48], maxZoom: 11 }); else map.setView([23.7, 121], 7); };
  const paint = () => map && map._loaded && marks.forEach(([i, m]) => { const on = i === ci; m.setStyle({ radius: on ? 11 : 8, fillColor: on ? "#ff5a5a" : "#3987e5", weight: on ? 3 : 2 }); if (on) m.bringToFront(); });
  const initMap = () => { mapEl.style.display = ""; map = L.map(mapEl, { zoomControl: true, attributionControl: true, scrollWheelZoom: false, preferCanvas: true, zoomSnap: 0.25 }); map.attributionControl.setPrefix(false);
    L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", { maxZoom: 18, className: DARK ? "tdark" : "", attribution: "© OpenStreetMap contributors" }).addTo(map);
    sec.data.forEach((c, i) => { if (!c.ll) return; const m = L.circleMarker(c.ll, { color: "#fff", fillOpacity: 1 }).addTo(map);
      m.bindTooltip(`${c.short} ${c.n}`, { permanent: true, direction: "top", offset: [0, -8], className: "ctip", interactive: true }); m.on("click", () => { ci = i; li = 0; region = c.region; draw(); host.querySelector(".sub.holes").scrollIntoView({ behavior: "smooth", block: "start" }); }); marks.push([i, m]); });
    fit(); paint(); };
  { const css = document.createElement("link"); css.rel = "stylesheet"; css.href = "https://unpkg.com/leaflet@1.9.4/dist/leaflet.css"; document.head.appendChild(css);
    const js = document.createElement("script"); js.src = "https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"; js.onload = () => { try { initMap(); } catch (e) { mapEl.style.display = "none"; } }; document.head.appendChild(js); }
  const s1 = h("div", "filters", host), s2 = h("div", "sub", host), s3 = h("div", "sub holes", host), strip = h("div", "maps strip big", host), lg = h("div", "legend", host);
  lg.innerHTML = [["d", "一號木"], ["w", "鐵木桿"], ["i", "鐵桿"]].map(([c, t]) => `<span><svg width="20" height="14"><line x1="1" y1="7" x2="13" y2="7" stroke="${SHOTC[c]}" stroke-width="2.4"/><circle cx="15" cy="7" r="3.6" fill="${SHOTC[c]}"/></svg>${t}</span>`).join("") +
    `<span><svg width="20" height="14"><line x1="1" y1="7" x2="19" y2="7" stroke="var(--ink2)" stroke-width="1.2"/></svg>切球桿</span><span>越淡＝越早的場次</span>`;
  const fig = (L, H) => { const f = document.createElement("figure"), geo = (REPORT.geo[L.cid] || {})[H.h] || {}, P = H.plays, sts = P.map(p => p.st).filter(v => v != null);
    const dr = P.map(p => p.shots[0]).filter(s => s && s[1] === "d"), fw = dr.filter(s => s[7] === "Fairway").length;
    h("figcaption", "", f, `第 ${H.h} 洞　Par ${H.par}` + (H.yd ? `　${H.yd} 碼` : ""));
    const st = h("div", "cstat", f); st.innerHTML = `<span>打過 <b>${P.length}</b> 次</span>` + (sts.length ? `<span>平均 <b>${(sts.reduce((a, b) => a + b, 0) / sts.length).toFixed(1)}</b> 桿</span><span>最好 <b>${Math.min(...sts)}</b></span>` : "") + (dr.length ? `<span>一號木上球道 <b>${fw}/${dr.length}</b></span>` : "");
    const pts = []; (geo.outline || []).forEach(p => pts.push(...p)); P.forEach(p => { p.shots.forEach(s => pts.push([s[2], s[3]], [s[4], s[5]])); if (p.pin) pts.push(p.pin); }); const xs = pts.map(p => p[0]), ys = pts.map(p => p[1]);
    if (pts.length) { const pad = geo.outline ? 10 : 40, x0 = Math.min(...xs) - pad, y0 = Math.min(...ys) - pad, w = Math.max(...xs) - x0 + pad, hh = Math.max(...ys) - y0 + pad, k = Math.max(w, hh) / 330;
      const svg = el("svg", { viewBox: `${x0} ${y0} ${w} ${hh}`, style: `height:${NARROW() ? 470 : 520}px`, preserveAspectRatio: "xMidYMid meet" }, f);
      drawCourse(svg, geo);
      P.forEach((p, i) => { const op = P.length === 1 ? 1 : 0.3 + 0.7 * i / (P.length - 1);      // 越新的越清楚
        p.shots.forEach(s => { const c = SHOTC[s[1]], thin = s[1] === "c";
          el("line", { x1: s[2], y1: s[3], x2: s[4], y2: s[5], stroke: c, "stroke-width": (thin ? 1.1 : 2.2) * k, "stroke-opacity": (thin ? 0.6 : 1) * op, "stroke-linecap": "round" }, svg);
          if (!thin) el("circle", { cx: s[4], cy: s[5], r: 3.8 * k, fill: c, "fill-opacity": op, stroke: "#111", "stroke-width": 0.8 * k, "stroke-opacity": op }, svg).appendChild(el("title", {}, null, `${p.date}　${s[0]} ${s[6]} 碼`)); }); });
      const pin = (P[P.length - 1] || {}).pin; if (pin) { const [px, py] = pin; el("line", { x1: px, y1: py, x2: px, y2: py - 16 * k, stroke: "#fff", "stroke-width": 1.5 * k }, svg); el("polygon", { points: `${px},${py - 16 * k} ${px + 9 * k},${py - 12.5 * k} ${px},${py - 9 * k}`, fill: "#ff3b3b" }, svg); } }
    const tb = h("table", "cplays", f); P.slice().reverse().forEach(p => { const tr = h("tr", "", tb), d0 = p.shots[0], dv = p.st == null ? null : p.st - H.par;
      h("td", "", tr, p.date.slice(2).replace(/-/g, "/")); h("td", dv == null ? "" : dv >= 3 ? "bad" : dv <= 0 ? "good" : "", tr, p.st == null ? "" : p.st + " 桿"); h("td", p.putts >= 3 ? "bad" : "", tr, p.putts == null ? "" : p.putts + " 推");
      h("td", "", tr, d0 ? `${d0[0].replace("桿", "").replace("杆", "")} ${d0[6]} 碼` : ""); h("td", d0 && d0[7] === "Fairway" ? "good" : "", tr, d0 ? ({ Fairway: "球道", Rough: "長草", Bunker: "沙坑", Green: "果嶺", Waste: "荒地" }[d0[7]] || "") : ""); });
    return f; };
  const draw = () => { s0.replaceChildren(); s1.replaceChildren(); s2.replaceChildren(); s3.replaceChildren(); strip.replaceChildren();
    if (regions.length > 1) regions.forEach(g => { const b = h("button", "fchip" + (g === region ? " on" : ""), s0, `${g} ${sec.data.filter(c => c.region === g).length}`);
      b.addEventListener("click", () => { region = g; if (sec.data[ci].region !== g) { ci = sec.data.findIndex(c => c.region === g); li = 0; } draw(); fit(); }); });
    paint(); const C = sec.data[ci], L = C.layouts[li] || C.layouts[0];
    sec.data.forEach((c, i) => { if (c.region !== region) return; const b = h("button", "fchip" + (i === ci ? " on" : ""), s1, `${c.short} ${c.n}`); b.addEventListener("click", () => { ci = i; li = 0; draw(); }); });
    if (C.layouts.length > 1) C.layouts.forEach((l, i) => { const b = h("button", "fchip" + (i === li ? " on" : ""), s2, l.label || `區 ${i + 1}`); b.addEventListener("click", () => { li = i; draw(); }); });
    strip.style.setProperty("--per", NARROW() ? 1 : Math.min(3, L.holes.length));
    L.holes.forEach((H, i) => { const f = fig(L, H); strip.appendChild(f); const b = h("button", "fchip", s3, H.h); b.addEventListener("click", () => strip.scrollTo({ left: f.offsetLeft - strip.offsetLeft, behavior: "smooth" })); });
    strip.scrollLeft = 0; };
  draw();
};

