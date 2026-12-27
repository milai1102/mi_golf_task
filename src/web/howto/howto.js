/* 「使用說明」（使用者 2026-12-16；2026-12-26 改版）：一頁由上往下——一支影片、一場球分五步、常見問題、其他影片。五步和問題點了原地展開，和計分卡、我的球袋同一種操作。文字在 src/report/howto.py，截圖 scripts/howto_shots.py */
DRAW.howto = (sec, host) => {
  const d = sec.data || {}, V = d.vids || [], box = h("div", "ht", host), PLAY = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M8 5.5v13l11-6.5z"/></svg>';
  /* 影片點了才下載、黑底滿版（data/config.json 的 intro_videos，和電腦版同一份、教學在前） */
  const play = v => { const z = h("div", "ht-play", document.body), m = h("video", "", z), bar = h("div", "ht-pbar", z); m.controls = true; m.playsInline = true; m.setAttribute("playsinline", ""); m.preload = "none"; m.poster = v.poster || ""; m.src = v.src;
    const off = () => { try { m.pause(); m.removeAttribute("src"); m.load(); } catch (e) {} z.remove(); removeEventListener("keydown", esc, true); }, esc = e => { e.stopPropagation(); if (e.key === "Escape") off(); }; addEventListener("keydown", esc, true);
    const bk = h("button", "", bar, "返回"); bk.type = "button"; bk.addEventListener("click", off); try { m.play().catch(() => {}); } catch (e) {} };
  const vbtn = (cls, v, par) => { const b = h("button", cls, par); b.type = "button"; b.setAttribute("aria-label", "播放：" + v.title); const p = h("span", "ht-pic", b), im = h("img", "", p); im.src = v.poster; im.alt = ""; const t = h("span", "ht-vt", b); h("b", "", t, v.title); h("small", "", t, v.len || ""); h("i", "ht-go", b).innerHTML = PLAY; b.addEventListener("click", () => play(v)); return b; };
  if (V.length) vbtn("ht-hero", V[0], box);
  /* 一張卡片裡一列一列；點了在正下面展開，一次只開一列，再點收起 */
  const list = (name, rows, cls) => { h("h3", "ht-h", box, name); const c = h("div", "ht-list " + cls, box), its = rows.map((r, i) => { const w = h("div", "ht-it", c), b = h("button", "ht-row", w); b.type = "button"; b.setAttribute("aria-expanded", "false"); r.row(b); h("span", "ht-ch", b, "›"); const p = h("div", "ht-more", w); p.hidden = true; b.addEventListener("click", () => tog(i)); return { w, b, p, r }; });
    const tog = (i, jump) => its.forEach((t, k) => { const on = k === i && (jump || t.p.hidden); if (on && !t.p.firstChild) t.r.body(t.p); t.p.hidden = !on; t.w.classList.toggle("on", on); t.b.setAttribute("aria-expanded", on ? "true" : "false"); if (on) requestAnimationFrame(() => { const top = t.b.getBoundingClientRect().top, hd = MOB ? (document.querySelector(".topsafe") || {}).offsetHeight || 0 : (document.getElementById("ptabs") || document.body).getBoundingClientRect().bottom; if (jump || top < hd) scrollBy({ top: top - hd - 12, behavior: "auto" }); }); }); return tog; };
  const S = d.steps || [], open = list("一場球，這樣用", S.map((s, i) => ({
    row: b => { h("span", "ht-no", b, String(i + 1)); const t = h("span", "ht-tx", b); h("small", "", t, s.tag); h("b", "", t, s.head); },
    body: p => { const im = h("img", "ht-shot", p); im.src = DARK && s.img_d ? s.img_d : s.img; im.alt = s.head; const ol = h("ol", "", p); s.steps.forEach(x => MSG(h("li", "", ol), x)); if (s.tip) MSG(h("p", "ht-tip", p), s.tip); } })), "steps");
  if ((d.faq || []).length) list("常見問題", d.faq.map(([q, a]) => ({ row: b => { const t = h("span", "ht-tx", b); h("b", "", t, q); }, body: p => MSG(h("p", "", p), a) })), "faq");
  if (V.length > 1) { h("h3", "ht-h", box, V.length > 2 ? "其他影片" : "介紹影片"); const c = h("div", "ht-list vids", box); V.slice(1).forEach(v => vbtn("ht-row", v, c)); }
  const nb = h("a", "bksq", box); h("b", "", nb, "‹"); h("span", "", nb, "返回"); nb.href = "about.html"; nb.setAttribute("aria-label", "返回"); h("div", "bksq-pad", box);
  const k0 = S.findIndex(s => "#" + s.key === location.hash); if (k0 >= 0) requestAnimationFrame(() => open(k0, true));
};
