/* 「使用說明」：一張卡片一個功能，左右滑（使用者 2026-12-16）。文字在 src/report/howto.py，截圖 scripts/howto_shots.py */
DRAW.howto = (sec, host) => {
  const d = sec.data || {}, cards = d.cards || [], N = cards.length + 2;
  const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const box = h("div", "ht", host);
  const stage = h("div", "ht-stage", box);
  const prev = h("button", "ht-arr prev", stage, "‹"), track = h("div", "ht-track", stage), next = h("button", "ht-arr next", stage, "›");
  prev.type = next.type = "button"; prev.setAttribute("aria-label", "上一張"); next.setAttribute("aria-label", "下一張");
  track.tabIndex = 0; track.setAttribute("aria-roledescription", "輪播");
  const slides = [];
  const slide = cls => { const s = h("article", "ht-card " + cls, track); slides.push(s); return s; };
  const c0 = slide("ht-cover"), cv = d.cover || {};
  const ic = h("img", "ht-icon", c0); ic.src = "app/icon-192.png"; ic.alt = ""; ic.width = 88; ic.height = 88;
  h("h2", "ht-ttl", c0, cv.title || "");
  h("p", "ht-line", c0, cv.line || "");
  /* 影片（使用者 2026-12-25：手機上放四個小縮圖，點哪一支就放大播哪一支）：data/config.json 的 intro_videos，和電腦版同一份、教學在前；點了才下載、黑底滿版 */
  const play = v => { const z = h("div", "ht-play", document.body), m = h("video", "", z), bar = h("div", "ht-pbar", z); m.controls = true; m.playsInline = true; m.setAttribute("playsinline", ""); m.preload = "none"; m.poster = v.poster || ""; m.src = v.src;
    const off = () => { try { m.pause(); m.removeAttribute("src"); m.load(); } catch (e) {} z.remove(); removeEventListener("keydown", esc, true); }, esc = e => { e.stopPropagation(); if (e.key === "Escape") off(); }; addEventListener("keydown", esc, true);
    const bk = h("button", "", bar, "返回"); bk.type = "button"; bk.addEventListener("click", off); try { m.play().catch(() => {}); } catch (e) {} };
  if ((d.vids || []).length) { const vs = h("div", "ht-vs", c0); d.vids.forEach(v => { const b = h("button", "ht-v", vs); b.type = "button"; b.setAttribute("aria-label", "播放：" + v.title); const p = h("span", "ht-vp", b), im = h("img", "", p); im.src = v.poster; im.alt = ""; h("i", "", p); h("b", "", b, v.short || v.title); b.addEventListener("click", () => play(v)); }); }
  const menu = h("div", "ht-menu", c0);
  cards.forEach((c, i) => { const b = h("button", "ht-mi k-" + c.key, menu); b.type = "button"; h("span", "ht-tag", b, c.tag); h("span", "ht-mh", b, c.head); h("span", "ht-go", b, "›"); b.addEventListener("click", () => go(i + 1)); });
  const pts = h("div", "ht-pts", c0); (cv.points || []).forEach(p => h("span", "", pts, p));
  const zoom = src => { const z = h("div", "ht-zoom", document.body), im = h("img", "", z); im.src = src; im.alt = ""; z.addEventListener("click", () => z.remove()); };
  cards.forEach(c => {
    const s = slide("k-" + c.key), hero = h("div", "ht-hero", s), ph = h("button", "ht-phone", hero); ph.type = "button"; ph.setAttribute("aria-label", "放大截圖");
    const src = DARK && c.img_d ? c.img_d : c.img, im = h("img", "", ph); im.src = src; im.alt = c.head; im.loading = "lazy"; im.width = 720; im.height = 540;
    ph.addEventListener("click", () => zoom(src));
    h("span", "ht-tag ht-ont", hero, c.tag);
    const b = h("div", "ht-body", s);
    if (c.pain) h("p", "ht-pain", b, "「" + c.pain + "」");
    h("h3", "ht-head", b, c.head);
    if (c.solve) h("p", "ht-solve", b, c.solve);
    if (c.hi) { const hi = h("div", "ht-hi", b); h("b", "", hi, "亮點"); h("span", "", hi, c.hi); }
    const ol = h("ol", "ht-steps", b); (c.steps || []).forEach(t => h("li", "", ol, t));
    if (c.tip) h("p", "ht-tip", b, c.tip);
  });
  const cf = slide("ht-faq"); h("h3", "ht-head", cf, "常見問題");
  const dl = h("dl", "ht-qa", cf); (d.faq || []).forEach(([q, a]) => { h("dt", "", dl, q); h("dd", "", dl, a); });
  const nav = h("div", "ht-nav", box), dots = h("div", "ht-dots", nav), nb = h("a", "bksq", nav); h("b", "", nb, "‹"); h("span", "", nb, "返回"); nb.href = "about.html"; nb.setAttribute("aria-label", "返回");
  const dl2 = slides.map((s, i) => { const b = h("button", "", dots); b.type = "button"; b.setAttribute("aria-label", "第 " + (i + 1) + " 張"); b.addEventListener("click", () => go(i)); return b; });
  let cur = -1;
  const at = () => { const x = track.scrollLeft; let k = 0, bd = 1e9; slides.forEach((s, i) => { const v = Math.abs(s.offsetLeft - track.offsetLeft - x); if (v < bd) { bd = v; k = i; } }); return k; };
  const mob = matchMedia("(max-width: 899px)"); const fit = () => { track.style.height = mob.matches && cur >= 0 ? slides[cur].offsetHeight + "px" : ""; }; mob.addEventListener("change", fit); addEventListener("resize", fit);
  const paint = k => { if (k === cur) return; cur = k; fit(); dl2.forEach((b, i) => { b.classList.toggle("on", i === k); b.setAttribute("aria-current", i === k ? "true" : "false"); }); prev.disabled = k === 0; next.disabled = k === N - 1; slides.forEach((s, i) => s.setAttribute("aria-hidden", i === k ? "false" : "true")); };
  const go = k => { k = Math.max(0, Math.min(N - 1, k)); track.scrollTo({ left: slides[k].offsetLeft - track.offsetLeft, behavior: calm ? "auto" : "smooth" }); paint(k); };
  let tm = 0; track.addEventListener("scroll", () => { clearTimeout(tm); tm = setTimeout(() => paint(at()), 60); }, { passive: true });
  prev.addEventListener("click", () => go(cur - 1)); next.addEventListener("click", () => go(cur + 1));
  document.addEventListener("keydown", e => { if (e.altKey || e.ctrlKey || e.metaKey || /INPUT|TEXTAREA|SELECT/.test((e.target || {}).tagName || "")) return; if (document.querySelector(".ht-zoom")) { if (e.key === "Escape") document.querySelector(".ht-zoom").remove(); return; } if (e.key === "ArrowRight") { e.preventDefault(); go(cur + 1); } else if (e.key === "ArrowLeft") { e.preventDefault(); go(cur - 1); } });
  const k0 = Math.max(0, cards.findIndex(c => "#" + c.key === location.hash) + 1);
  paint(0); if (k0) requestAnimationFrame(() => go(k0));
};
