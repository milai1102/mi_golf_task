/* 成績 → 場次（使用者 2026-12-26，改版方案一，docs/2026-12/2026-12-26_改版方案一.md）：由上到下＝進行中（today.js）→ 即將上場（sched.js）→ 這個月（「12 月　平均 100　97–104　目前 6 場」）→ 場次 → 以前的一個月一列。
   只有一張綠色大卡片：點開的那一場；都沒點開就是最近一場；正在打球時最近一場照樣排在清單裡。其他場都在白紙上一場一行。點一場＝原地變成大卡片、卡片裡長出計分卡和「回顧｜明細｜開球｜桿弟」，內容接在卡片下面；再點卡片上半部收起來，一次只開一場。
   網址 #r=日期|球場[|頁籤] 只用 replaceState 記狀態，直接開網址、重新整理、從桿弟返回都停在那一場；#c=球場 只列那一座。卡片怎麼畫在 roundmap/card.js */
DRAW.roundlist = (sec, host) => {
  const TABS = ["回顧", "明細", "開球"], DEF = "回顧", FULL = sec.data.filter(RCARD.isFull), AVN = typeof AV !== "undefined" && AV.on();
  const root = h("div", "rz", host), fbar = h("div", "rfilt", root), list = h("div", "rlist", root);
  if (!window.__backHook) { window.__backHook = 1; document.addEventListener("click", e => { const a = e.target.closest && e.target.closest('a[href^="caddie.html#open="]'); if (a) { try { sessionStorage.setItem("mi-back-from", location.pathname.split("/").pop() + location.hash); } catch (x) {} } }, true); }
  const hashOf = (r, tab) => "#r=" + encodeURIComponent([r.date, r.short].concat(tab && tab !== DEF ? [tab] : []).join("|"));
  const fromHash = () => { const m = /^#r=(.+)$/.exec(location.hash); if (!m) return null; let a; try { a = decodeURIComponent(m[1]).split("|"); } catch (e) { return null; } const r = sec.data.find(x => x.date === a[0] && x.short === a[1]); return r ? { r, tab: TABS.includes(a[2]) ? a[2] : DEF } : null; };
  const setUrl = x => history.replaceState(null, "", x || location.pathname + location.search);
  /* 只看一座球場（成績→球場收集的「看成績 ›」帶 #c=簡稱）：列表最上面一行「只看揚昇 ✕」，點 ✕ 取消 */
  let filt = null; { const m = /^#c=(.+)$/.exec(location.hash); if (m) { try { filt = decodeURIComponent(m[1]); } catch (e) {} } }
  let open = null, tab = DEF; const SHOW = 3, openM = new Set(); /* openM：展開的月份 */
  const cardOf = r => list.querySelector('.rcard[data-r="' + CSS.escape(r.date + "|" + r.short) + '"]'), hot = c => c.querySelector(".rz-top") || c;
  /* 開著的那一場：計分卡、一排切換（桿弟是去另一頁的連結），內容放在卡片下面 */
  const fill = (c, r) => { RCARD.score(c, r); const seg = h("div", "rseg", c), x = h("div", "rinl"), panel = h("div", "panel", x), bs = {}; seg.setAttribute("role", "tablist");
    const items = { 回顧: p => RVW.draw(r, p, sec.data), 明細: p => p.appendChild(RCARD.shots(r)) }; if (r.gps) items["開球"] = p => RMAP.drive(r, h("div", "rz-sheet rz-pad", p), sec.data);
    const show = (k, user) => { tab = k; panel.replaceChildren(); Object.keys(bs).forEach(q => { bs[q].classList.toggle("on", q === k); bs[q].setAttribute("aria-selected", String(q === k)); }); items[k](panel); if (user) setUrl(hashOf(r, k)); };
    TABS.filter(k => items[k]).forEach(k => { const b = bs[k] = h("button", "", seg, k); b.type = "button"; b.setAttribute("role", "tab"); b.addEventListener("click", () => { if (tab !== k) show(k, true); }); });
    h("a", "rgo", seg, "桿弟").href = RVW.hrefOf(r, null, null); RMAP.warm(r); show(items[tab] ? tab : DEF, false); return x; };
  /* 黏在最上面的切換列、最下面的頁籤擋住的高度：點開之後整張卡片要看得到 */
  const edge = () => { const s = document.querySelector(".rsub"), n = document.getElementById("ptabs"), fx = n && getComputedStyle(n).position === "fixed" && n.offsetHeight; return [(s ? s.offsetHeight + (parseFloat(getComputedStyle(s).top) || 0) : 0) + 8, innerHeight - (fx || 0) - 8]; };
  const reveal = c => { const q = c.getBoundingClientRect(), [a, b] = edge(); if (q.top < a) scrollBy(0, q.top - a); else if (q.bottom > b) scrollBy(0, Math.min(q.bottom - b, q.top - a)); };
  const pick = r => { const y0 = cardOf(r).getBoundingClientRect().top; open = open === r ? null : r; tab = DEF; setUrl(open ? hashOf(r, tab) : null); draw(); const c = cardOf(r); hot(c).focus({ preventScroll: true }); scrollBy(0, c.getBoundingClientRect().top - y0); reveal(c); };
  const wire = (r, k) => { const t = hot(k); t.tabIndex = 0; t.setAttribute("role", "button"); t.setAttribute("aria-expanded", String(open === r)); k.dataset.r = r.date + "|" + r.short; t.addEventListener("click", () => pick(r));
    t.addEventListener("keydown", e => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); pick(r); return; } const d = e.key === "ArrowDown" ? 1 : e.key === "ArrowUp" ? -1 : 0; if (!d) return; e.preventDefault(); const cs = [...list.querySelectorAll(".rcard")], n = cs[cs.indexOf(k) + d]; if (n) hot(n).focus(); }); return k; };
  const draw = () => { list.replaceChildren(); fbar.replaceChildren(); fbar.hidden = !filt;
    if (filt) { h("span", "", fbar, "只看 " + filt); const x = h("button", "", fbar, "✕"); x.type = "button"; x.setAttribute("aria-label", "取消只看這座球場"); x.addEventListener("click", () => { filt = null; if (/^#c=/.test(location.hash)) setUrl(null); draw(); }); }
    /* 今天正在打的那一場在最上面「進行中」，不在打過的裡面重複；隔天自動收進來 */
    const TD = typeof RTODAY !== "undefined" ? RTODAY : null, live = !filt && TD ? TD.section(list) : [], bares = TD ? TD.bares().filter(b => !filt || b.short === filt) : []; if (!filt && typeof RSCHED !== "undefined") RSCHED.section(list, live);
    const rows = (filt ? sec.data.filter(r => r.short === filt) : sec.data).filter(r => !(TD && r.date === TD.today() && live.includes(r.short))); if (open && !rows.includes(open)) open = null;
    const n = rows.length + bares.length; if (!n) { if (filt) h("div", "lneed", list, "這座球場還沒有場次"); return; }
    if (filt || AVN) h("span", "", h("div", "rz-h", list), (AVN ? "作者" : "") + "打過 " + n + " 場");   /* 平常不寫總共幾場、近 5 場：每個月那一行就有，趨勢在「統計」 */
    const big = open || (live.length ? null : rows[0]), all = rows.map(r => ({ d: r.date, r })).concat(bares.map(b => ({ d: b.date, b }))).sort((x, y) => x.d < y.d ? 1 : x.d > y.d ? -1 : 0);
    /* 平常只列最近幾場，以前的一個月一列、去年以前一年一列：點了就在那一列下面展開、再點收起；往下看時展開的那一列停在最上面，在哪裡都收得起來（使用者 2026-12-26：「不需要全部都展開」「要收合卻要跑到最下面，很有問題」）；只看一座球場時全部列 */
    /* 上面照整個月列：最近那個月全部列出來（不到 SHOW 場就再加前一個月），下面每一列的「N 場」就是那個月真的打了幾場，不會有一個月被拆成兩邊（使用者 2026-12-30：上面列了 5 場 12 月的，下面又寫「12 月 1 場」）。年初（最近一場在 1–3 月）去年的也一個月一列，去年才不會只剩一整包 */
    const yr = all.length ? all[0].d.slice(0, 4) : "", py = all.length && +all[0].d.slice(5, 7) <= 3 ? String(yr - 1) : "", keyM = d => [yr, py].includes(d.slice(0, 4)) ? d.slice(0, 7) : d.slice(0, 4);
    const cut = (() => { if (filt || all.length <= SHOW + 4) return all.length; let c = 0; while (c < SHOW && all[c] && (!c || keyM(all[c].d).length > 4)) { const k = keyM(all[c].d); while (c < all.length && keyM(all[c].d) === k) c++; } return c; })(); if (open) { const i = all.findIndex(e => e.r === open); if (i >= cut) openM.add(keyM(all[i].d)); }
    /* 一個月（或一年）的那一行：月份、平均、最少–最多、幾場；上面展開的和下面收著的同一種寫法。now＝這個月還沒過完，寫「目前 6 場」（使用者 2026-12-31：「最上面應該是寫 12 月目前幾場」） */
    const D0 = new Date(), NOWM = D0.getFullYear() + "-" + String(D0.getMonth() + 1).padStart(2, "0"), mhd = (b, k, es, now) => { { const n = h("b", "", b); if (k.length > 4 && k.slice(0, 4) !== yr) h("small", "", n, k.slice(0, 4) + " 年"); n.append(k.length > 4 ? +k.slice(5) + " 月" : k + " 年"); } { const f = es.filter(e => e.r && RCARD.isFull(e.r)).map(e => e.r.strokes); /* 平均、最少–最多只算完整的 18 洞；那一段一半以上不是（中油、沒打完）就不寫，免得以為是全部的平均 */ if (f.length * 2 > es.length) { const q = h("em", "", b), lo = Math.min(...f), hi = Math.max(...f); if (f.length > 1) { h("small", "", q, "平均"); h("strong", "", q, Math.round(f.reduce((x, y) => x + y, 0) / f.length)); h("u", "", q, lo + "–" + hi); } else h("strong", "", q, lo); } } h("span", "", b, (now ? "目前 " : "") + es.length + " 場"); };
    /* 沒有收在月份列裡的，換到不是今年的那一年先寫一行「2025 年」（卡片的日曆格只有月和日） */
    let g = null, yy = ""; const put = e => { if (e.r && e.r === big) { g = null; const H = RCARD.hero(e.r, open === e.r, FULL); list.appendChild(wire(e.r, H.el)); if (open === e.r) list.appendChild(fill(H.el, e.r)); return; }
      if (!g) g = h("div", "rz-g", list); if (e.b) TD.bareEl(g, e.b); else g.appendChild(wire(e.r, RCARD.row(e.r, FULL))); };
    const top = all.slice(0, cut); let mk = ""; top.forEach(e => { const y = e.d.slice(0, 4), k = keyM(e.d); if (y !== yy && !RCARD.thisY(e.d) && (filt || k.length > 4)) { g = null; h("div", "rz-h rz-yr", list, y + " 年"); } yy = y; if (!filt && k !== mk) { mk = k; g = null; mhd(h("div", "rz-mth top", list), k, top.filter(q => keyM(q.d) === k), k === NOWM); } put(e); });
    if (cut < all.length) { const M = new Map(); all.slice(cut).forEach(e => { const k = keyM(e.d); if (!M.has(k)) M.set(k, []); M.get(k).push(e); });
      M.forEach((es, k) => { const on = openM.has(k), b = h("button", "rz-mth" + (on ? " on" : ""), list); b.type = "button"; b.dataset.m = k; b.setAttribute("aria-expanded", String(on)); mhd(b, k, es); h("i", "", b);
        b.addEventListener("click", () => { const y = b.getBoundingClientRect().top; if (on) { openM.delete(k); if (open && es.some(e => e.r === open)) { open = null; setUrl(null); } } else openM.add(k); draw(); const nb = list.querySelector(`.rz-mth[data-m="${k}"]`); if (nb) scrollBy(0, nb.getBoundingClientRect().top - y); });
        if (on) { g = null; es.forEach(put); g = null; } }); } };
  const go = hs => { open = hs.r; tab = hs.tab; draw(); const c = open && cardOf(open); if (c && c !== list.querySelector(".rcard")) requestAnimationFrame(() => { scrollBy(0, c.getBoundingClientRect().top - edge()[0]); }); };
  if (window.__rlhc) removeEventListener("hashchange", window.__rlhc);
  window.__rlhc = () => { const hs = fromHash(); if (hs && !(hs.r === open && hs.tab === tab)) go(hs); }; addEventListener("hashchange", window.__rlhc);
  const hs = fromHash(); if (hs) go(hs); else draw();
};
