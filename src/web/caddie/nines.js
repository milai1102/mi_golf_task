/* 前九、後九打哪一區（使用者 2026-12-21：「球場是一個動作，選定球場之後，到場之後才會確定前九打什麼」「有時候前九打完才知道後九要打什麼場地」「規劃的時候…很有可能三個都可以，所有的場地都需要看一下」；docs/2026-12/2026-12-21_前九後九.md）。
   一座球場的「區」（part）：九洞一區的球場每一區一個；18 洞的分成 OUT（1–9）、IN（10–18），兩組 18 洞（第一 阿諾／帕瑪、南一 左／右）就是四個（「阿諾 OUT」…）；18 洞的 OUT／IN 只給程式記先後、顯示用，畫面上不選（使用者 2026-12-27）；其他洞數（14、17 洞）整組當一個。
   RNINE.parts(C, nine, areaShort) → [{ k: "j:a", j: 第幾組, a: 這一區的第一洞（索引）, n: 幾洞, name }]；RNINE.chips(par, parts, sel, onPick) 一排膠囊；RNINE.parse("j:a,j:a")。
   紀錄的 key 照舊是「簡稱|組|洞號」，所以換區不會動到任何一洞。只有桿弟頁帶（caddie/）。 */
const RNINE = (() => {
  const h = (t, c, p, x) => { const e = document.createElement(t); if (c) e.className = c; if (x != null) e.textContent = x; if (p) p.appendChild(e); return e; };
  const parts = (C, nine, areaShort) => {
    const many = C.layouts.length > 1, idx = C.layouts.map((L, j) => j);
    if (many) { const nm = j => areaShort(C.layouts[j], j), lr = t => t === "左" ? 0 : t === "右" ? 1 : 2; idx.sort((a, b) => lr(nm(a)) - lr(nm(b)) || (nine ? String(C.layouts[a].label || "").localeCompare(String(C.layouts[b].label || ""), "zh-Hant") : a - b)); }
    const out = []; idx.forEach(j => { const L = C.layouts[j], n = L.holes.length, an = many ? areaShort(L, j) : ""; if (!n) return;
      if (n === 18 && !nine) { out.push({ k: j + ":0", j, a: 0, n: 9, name: (an ? an + " " : "") + "OUT" }); out.push({ k: j + ":9", j, a: 9, n: 9, name: (an ? an + " " : "") + "IN" }); }
      else out.push({ k: j + ":0", j, a: 0, n, name: an || (n + " 洞") }); });
    return out; };
  const chips = (par, ps, sel, onPick) => { /* 幾格一排照區數（A、B、C＝三格），一樣寬、不跟著字 */ const N = ps.length; const g = h("div", "nine-g", par); g.style.setProperty("--nc", N === 4 ? 2 : Math.max(2, Math.min(3, N))); ps.forEach(p => { const b = h("button", p.k === sel ? "on" : "", g, p.name); b.type = "button"; b.dataset.k = p.k; b.addEventListener("click", () => { g.querySelectorAll("button").forEach(x => x.classList.toggle("on", x === b)); onPick(p.k); }); }); return g; };
  const parse = s => { const a = String(s || "").split(",").filter(x => /^\d+:\d+$/.test(x)); return { f: a[0] || null, b: a[1] || null }; };
  return { parts, chips, parse };
})();
