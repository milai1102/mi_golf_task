/* 拖落點、拖打過的桿時的那條線（使用者 2026-12-24：「拉一下子就跳掉，好像會卡住」「不需要畫那個標誌」）。
   拖的時候不重畫地圖：原本的路線變淡，上面疊一條會動的線＋圈＋碼數，每一格只改這幾個元素的座標；放開才重算、重畫一次。
   svg＝地圖，box＝外框，px＝一個螢幕像素是幾個 svg 單位；P＝路線上的點，i＝拖的是第幾點；kind＝"plan"（黃虛線）或 "shot"（打過的白實線）；label(q)＝圈上面的字 { t, bad }，seg(a, b)＝兩點之間的字（可以不給） */
const DRAGL = (() => {
  const line = (g, sw, col, o) => el("polyline", Object.assign({ fill: "none", stroke: col, "stroke-width": sw, "stroke-linejoin": "round", "stroke-linecap": "round" }, o), g);
  return { start({ svg, box, px: u, P, i, kind, label, seg }) {
    const plan = kind === "plan", g0 = el("g", { class: "cad-dgl", "pointer-events": "none" }), first = svg.querySelector("circle[data-i]"); svg.insertBefore(g0, first && first.parentNode === svg ? first : null);
    const g1 = el("g", { class: "cad-dg", "pointer-events": "none" }, svg), da = plan ? { "stroke-dasharray": `${12 * u} ${8 * u}`, "stroke-linecap": "butt" } : {};
    const l0 = line(g0, (plan ? 6.5 : 7) * u, "#142810", { ...da, "stroke-opacity": 0.85 }), l1 = line(g0, (plan ? 3.5 : 4) * u, plan ? "#ffe24a" : "#fff", da);
    const c0 = el("circle", { r: 15 * u, fill: "none", stroke: "#142810", "stroke-width": 6 * u, "stroke-opacity": 0.7 }, g1), c1 = el("circle", { r: 15 * u, fill: "none", stroke: "#ffe24a", "stroke-width": 3.2 * u }, g1), c2 = el("circle", { r: 2.6 * u, fill: "#ffe24a", stroke: "#142810", "stroke-width": u }, g1);
    const lb = label ? [el("rect", { height: 36 * u, rx: 9 * u, fill: "#142810", "fill-opacity": 0.92 }, g1), el("text", { "text-anchor": "middle", "font-size": 20 * u, "font-weight": 800, class: "cad-hdt" }, g1)] : null;
    const mid = seg ? [0, 1].map(() => el("text", { "font-size": 20 * u, "font-weight": 800, fill: "#ffe24a", stroke: "#000", "stroke-width": 3.4 * u, "paint-order": "stroke", "stroke-linejoin": "round", class: "cad-dgs" }, g1)) : [];
    const vb = svg.viewBox.baseVal, r = svg.getBoundingClientRect(), wide = r.width * u, tall = r.height * u, X0 = vb.x + vb.width / 2 - wide / 2, Y0 = vb.y + vb.height / 2 - tall / 2;
    box.classList.add("cad-dging", plan ? "dgp" : "dgs");
    const at = q => { const Q = P.map((z, k) => k === i ? q : z), pts = Q.map(z => z[0].toFixed(1) + "," + z[1].toFixed(1)).join(" "); [l0, l1].forEach(z => z.setAttribute("points", pts)); [c0, c1, c2].forEach(z => { z.setAttribute("cx", q[0]); z.setAttribute("cy", q[1]); });
      if (lb) { const { t, bad } = label(q), w = [...t].reduce((a, ch) => a + (ch.charCodeAt(0) > 255 ? 20 : 11.6), 24) * u, x = Math.max(X0 + 6 * u, Math.min(X0 + wide - w - 6 * u, q[0] - w / 2)), y = q[1] - 88 * u < Y0 + 4 * u ? q[1] + 50 * u : q[1] - 88 * u; lb[0].setAttribute("x", x); lb[0].setAttribute("y", y); lb[0].setAttribute("width", w); lb[1].setAttribute("x", x + w / 2); lb[1].setAttribute("y", y + 25 * u); lb[1].setAttribute("fill", bad ? "#ff9a8a" : "#ffe24a"); lb[1].textContent = t; }
      mid.forEach((z, k) => { const a = Q[i - 1 + k], b = Q[i + k]; if (!a || !b) { z.textContent = ""; return; } const lf = (a[0] + b[0]) / 2 > X0 + wide * 0.62; z.setAttribute("x", (a[0] + b[0]) / 2 + (lf ? -14 : 14) * u); z.setAttribute("y", (a[1] + b[1]) / 2 + 7 * u); z.setAttribute("text-anchor", lf ? "end" : "start"); z.textContent = seg(a, b); }); };
    at(P[i]); return { at, off() { g0.remove(); g1.remove(); box.classList.remove("cad-dging", "dgp", "dgs"); } }; } }; })();
