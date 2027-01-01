/* 我的球袋（bag.html，使用者 2026-12-20、12-31、2027-01-01）：像手機桌面，一支桿一格、一排四格。上半是顏色和桿頭（藍木桿、青鐵木桿、綠鐵桿、橘挖起桿、灰推桿），桿名印在桿頭上；下半只寫平常碼數，一格只講一件事。最下面固定一個球袋口，支數多就往上滑，球袋和按鍵不動、也不會蓋到桿子。
   點一格，從下面滑上來一張：桿名旁邊寫廠牌型號（同一組的可以一起寫）、弧線（偏短、平常、偏遠）、切球用（只有挖起桿和 7 到 9 號鐵，幾支都可以）。推桿只有型號。改了馬上存在這台裝置（mi-caddie-ref，bagcore.js 的 MYBAG），「完成」只是收起來；桿弟、成績的統計頁都讀這一份，型號只有這一頁用。
   有紀錄的，點開在弧線上面寫「紀錄 N 碼」；改過任何一支就是依設定。 */
DRAW.bag = (sec, host) => {
  const wrap = h("div", "mb-wrap", host), ABR = REPORT.abbr || {};
  let rec = null; try { rec = LOCAL.recClubs(); } catch (e) {}
  const hasRec = !!rec, med = {}; if (rec) Object.keys(rec.clubs).forEach(n => { med[n] = rec.clubs[n].med; });
  const st = MYBAG.read({ med, bag: rec ? rec.bag : [], hasRec }), dr = { c: JSON.parse(JSON.stringify(st.c)), ed: st.ed, m: Object.assign({}, st.m) };
  const from = /from=caddie/.test(location.hash), back = from ? "caddie.html" : "about.html" /* 設定 */;
  const save = () => { dr.ed = 1; return MYBAG.save({ c: dr.c, ed: 1, m: dr.m }); };
  const head = h("div", "mb-head", wrap); h("h2", "mb-ttl", head, "我的球袋"); const cnt0 = h("span", "mb-n", head);
  const list = h("div", "mb-list", wrap);
  h("div", "mb-pad", wrap); const dock = h("div", "mb-dock", wrap);
  /* 球袋口：黑色的開口、兩片隔板、皮革和車線 */ dock.innerHTML = '<svg viewBox="0 0 393 132" preserveAspectRatio="none" aria-hidden="true"><defs><linearGradient id="bgA"><stop offset="0" stop-color="#0e1512"/><stop offset=".32" stop-color="#33433a"/><stop offset=".62" stop-color="#1b2620"/><stop offset="1" stop-color="#0a0f0c"/></linearGradient><linearGradient id="bgB"><stop offset="0" stop-color="#2a342e"/><stop offset=".3" stop-color="#9aa69d"/><stop offset=".5" stop-color="#48554c"/><stop offset="1" stop-color="#1c241f"/></linearGradient></defs><path d="M0 0H393V40H0Z" fill="#060a08"/><path d="M0 0Q196 7 393 0V5Q196 12 0 5Z" fill="url(#bgB)"/><path d="M104 6 96 30M289 6 297 30" stroke="#55655b" stroke-width="3"/><path d="M0 15Q196 41 393 15V132H0Z" fill="url(#bgA)"/><path d="M0 12Q196 38 393 12V20Q196 46 0 20Z" fill="url(#bgB)"/><path d="M0 26Q196 52 393 26" fill="none" stroke="#c9bf9f" stroke-width="1.6" stroke-dasharray="6 4.5"/></svg>';
  const  add = h("button", "mb-add", dock), bk = h("a", "bksq", wrap); add.type = "button"; h("i", "", add, "＋"); h("span", "", add, "加桿、拿掉"); add.addEventListener("click", () => pick()); h("b", "", bk, "‹"); h("span", "", bk, "返回"); bk.href = back; bk.setAttribute("aria-label", from ? "回桿弟" : "返回");
  /* 「完成」收起來之後，返回就露在同一個地方：半秒內的第二下不算 */ let shutAt = 0; bk.addEventListener("click", e => { if (Date.now() - shutAt < 500) { e.preventDefault(); return; } if (!dr.ed) save(); });
  const nIn = () => MYBAG.cat().filter(z => dr.c[z[0]][2]).length;
  const nm = n => ABR[n] || (MYBAG.cat().find(z => z[0] === n) || [])[1] || n;
  const dist = n => dr.c[n][0];
  const msgAt = (box, t) => { let m = box.querySelector(".mb-msg"); if (!m) m = MSG(h("div", "mb-msg", box)); m.textContent = t; };
  /* 從下面滑上來的一張（加桿、一支桿共用）：點外面、按「完成」都是收起來 */
  const sheet = cls => { const mo = h("div", "mb-pk", wrap), c = h("div", "mb-pc " + cls, mo), shut = () => { if (!mo.isConnected) return; const a = document.activeElement; if (a && mo.contains(a)) a.blur(); mo.remove(); shutAt = Date.now(); document.body.classList.remove("mb-lock"); paint0(); }; document.body.classList.add("mb-lock"); mo.addEventListener("click", e => { if (e.target === mo) shut(); }); return { mo, c, done: () => { const ok = h("button", "mb-ok", c, "完成"); ok.type = "button"; ok.addEventListener("click", shut); } }; };
  /* 一套的：木桿、鐵木桿各自一套；鐵桿和寫字母的挖起桿（P、A、G、S、L）一套；寫度數的挖起桿一套 */
  const fam = n => { const t = MYBAG.typeOf(n); return t !== "wedge" ? t : /度$/.test(n) ? "deg" : "iron"; }, mates = n => inBag().filter(x => x !== n && fam(x) === fam(n));
  /* 一支桿：直接改 dr.c[n]、dr.m[n] 並存起來 */
  const BRAND = ["Callaway", "TaylorMade", "PING", "Titleist", "XXIO", "Mizuno"];
  const edit = n => { const pt = n === "推桿", v = pt ? [] : dr.c[n], S = sheet("mb-ed"), box = h("div", "mb-pb", S.c), hd = h("div", "mb-eh"), keep = () => { if (!save()) msgAt(box, "存不進這台裝置，空間可能滿了"); }; S.c.prepend(hd); h("b", "", hd, pt ? n : nm(n));
    const inp = h("input", "mb-in", hd), old = {}, M = pt ? [] : mates(n); inp.type = "text"; inp.maxLength = 30; inp.placeholder = "廠牌、型號"; inp.autocomplete = "off"; inp.setAttribute("autocapitalize", "words"); inp.enterKeyHint = "done"; inp.value = dr.m[n] || ""; inp.setAttribute("aria-label", (pt ? n : nm(n)) + "的廠牌和型號"); inp.addEventListener("keydown", e => { if (e.key === "Enter" && !e.isComposing) inp.blur(); });
    /* 點進格子才出現（只調碼數的人看不到）：還沒寫＝袋子裡寫過的型號和常見的廠牌，按一下就帶進去；寫了＝同一套的其他幾支，按一下一起寫，再按一下還原 */
    const ms = h("div", "mb-mt", box), put = (x, t) => { if (t) dr.m[x] = t; else delete dr.m[x]; }, same = x => !!dr.m[n] && dr.m[x] === dr.m[n]; let used = false, link = M.filter(same);   /* link＝跟著這一支一起改的；整個刪掉重打，中間空白的時候不動它們 */
    const key = (g, t, on, fn) => { const b = h("button", on ? "on" : "", g, t); b.type = "button"; b.addEventListener("pointerdown", e => e.preventDefault()); b.addEventListener("click", fn); return b; };
    const mate = () => { ms.replaceChildren(); ms.hidden = !used || (!!dr.m[n] && !M.length); if (ms.hidden) return; if (dr.m[n]) h("span", "mb-sl", ms, "同型號"); const g = h("div", "mb-mg" + (dr.m[n] ? "" : " txt"), ms);
      if (dr.m[n]) M.forEach(x => key(g, nm(x), same(x), () => { if (same(x)) { put(x, old[x] === dr.m[n] ? "" : old[x]); link = link.filter(y => y !== x); } else { old[x] = dr.m[x] || ""; put(x, dr.m[n]); link.push(x); } keep(); mate(); }).setAttribute("aria-pressed", same(x) ? "true" : "false"));
      else { [...new Set(M.concat(inBag()).map(x => dr.m[x]).filter(Boolean))].slice(0, 3).forEach(t => key(g, t, false, () => { inp.value = t; inp.blur(); typed(); })); BRAND.forEach(t => key(g, t, false, () => { inp.value = t + " "; inp.focus(); typed(); })); } };
    const typed = () => { const t = inp.value.trim(); put(n, t); if (t) link.forEach(x => put(x, t)); keep(); mate(); };
    inp.addEventListener("input", typed); inp.addEventListener("focus", () => { used = true; mate(); }); mate();
    if (!pt && rec && rec.clubs[n]) h("div", "mb-rec", box, "紀錄 " + Math.round(rec.clubs[n].med) + " 碼");
    if (!pt) ruler(n, box, () => { keep(); face(n); });
    if (!pt && (MYBAG.canChip(n) || v[3] === "chip")) { const s = h("div", "mb-sec mb-chip", box), b = h("button", "mb-sw", s); s.prepend(h("span", "mb-sl", null, "切球用")); b.type = "button"; b.setAttribute("role", "switch"); b.setAttribute("aria-label", nm(n) + "切球用"); h("i", "", b); const pt = () => { const on = v[3] === "chip"; b.classList.toggle("on", on); b.setAttribute("aria-checked", on ? "true" : "false"); }; pt(); b.addEventListener("click", () => { v[3] = v[3] === "chip" ? "full" : "chip"; keep(); pt(); }); }
    S.done(); };
  const recS = {}; if (rec) Object.keys(rec.clubs).forEach(n => { recS[n] = MYBAG.recS(rec.clubs[n]); });
  const rng = n => dr.c[n][4] || MYBAG.autoR(n, dr.c[n][0], dr.c[n][1], recS[n]);
  /* 一條弧線三個點：小山的頂＝平常，兩邊山腳＝偏短、偏遠（十球有八球落在中間）。拉平常三個一起走，拉兩邊只動自己。尺在打開的時候定好，拉到哪裡停哪裡，放手不會滑走；只有碰到邊才往那一邊多長一段。
     上面三個數字點了就選那一個，下面「− 5」「＋ 5」調選到的那一個（一號木一格只有十幾點，手指拉不準）；按住會一直走。直的滑是捲頁面，橫的拉 10 點以上才算；放手那一下的抖動不算 */
  const ruler = (n, host, done) => { const v = dr.c[n], z = h("div", "mb-rl", host), T = ["偏短", "平常", "偏遠"], top = h("div", "mb-nm", z), N = T.map((t, i) => { const c = h("button", i === 1 ? "mid" : "", top); c.type = "button"; h("small", "", c, t); const b = h("b", "", c); b.append("", h("i", "", null, "碼")); c.addEventListener("click", () => pick1(i)); return b.firstChild; }), tr = h("div", "mb-tr", z);
    tr.innerHTML = '<svg preserveAspectRatio="none" viewBox="0 0 1000 100"><path/></svg>'; const hill = tr.querySelector("path"), tk = h("div", "mb-tk", tr), K = T.map((t, i) => { const b = h("button", "mb-k k" + i, tr); b.type = "button"; b.setAttribute("role", "slider"); return b; }); let R = rng(n).slice(), a = 0, w = 1, sel = 1;
    const pm = h("div", "mb-pm2", z), pick1 = i => { sel = i; N.forEach((x, k) => x.parentNode.parentNode.classList.toggle("on", k === i)); K.forEach((b, k) => b.classList.toggle("sel", k === i)); };
    const val = i => (i === 1 ? v[0] : R[i ? 1 : 0]), pc = x => (x - a) / w * 100, scale = () => { const lo = Math.max(0, Math.min(v[0] * 0.62, R[0] - 10)), hi = Math.max(v[0] * 1.3, R[1] + 10), min = tr.clientWidth / 36 * 5, more = Math.max(0, min - (hi - lo)); a = Math.max(0, lo - more / 2); w = Math.max(hi - a, min); };
    /* 碰到邊：往那一邊多長一段，另一邊不動 */ const grow = () => { const e = w * 0.03; let f = false; if (R[0] < a + e && a > 0) { const q = Math.max(0, R[0] - w * 0.2); w += a - q; a = q; f = true; } if (R[1] > a + w - e) { w = R[1] + w * 0.2 - a; f = true; } return f; };
    const ticks = () => { tk.replaceChildren(); const st = w > 90 ? 50 : 20, f = st / 5; for (let x = Math.ceil(a / f) * f; x <= a + w; x += f) { const i = h("i", x % st ? "" : "l", tk), q = pc(x); i.style.left = q + "%"; if (!(x % st) && q > 3 && q < 97) h("small", "", i, String(x)); } };
    const paint = () => { const L = pc(R[0]) * 10, M = pc(v[0]) * 10, H = pc(R[1]) * 10, el = (M - L) * 0.45, er = (H - M) * 0.45; hill.setAttribute("d", `M${L - el * 0.5} 100C${L + el * 0.5} 97 ${M - el} 0 ${M} 0C${M + er} 0 ${H - er * 0.5} 97 ${H + er * 0.5} 100Z`); [0, 1, 2].forEach(i => { N[i].textContent = val(i); K[i].style.left = Math.max(0, Math.min(100, pc(val(i)))) + "%"; K[i].setAttribute("aria-valuenow", val(i)); K[i].setAttribute("aria-label", nm(n) + T[i] + " " + val(i) + " 碼"); }); };
    let R0 = R.slice(), d0 = v[0]; const hold = () => { R0 = R.slice(); d0 = v[0]; };
    const set = (i, x) => { x = Math.max(10, Math.min(400, Math.round(x / 5) * 5)); if (i === 1) { v[0] = x; if (v[4]) { R = MYBAG.fitR(x, R0[0] + x - d0, R0[1] + x - d0); v[4] = R.slice(); } else R = rng(n).slice(); } else { R = MYBAG.fitR(v[0], i ? R[0] : x, i ? x : R[1]); v[4] = R.slice(); v[1] = 0; } paint(); };
    const fin = () => { if (grow()) { z.classList.add("ease"); ticks(); paint(); setTimeout(() => z.classList.remove("ease"), 260); } done(); };
    [-5, 5].forEach(d => { const b = h("button", "", pm); b.type = "button"; b.append(h("i", "", null, d < 0 ? "−" : "＋"), " 5 碼"); let t = 0, far = false; const go = () => { hold(); set(sel, val(sel) + d); fin(); }, stop = () => { clearTimeout(t); t = 0; }; b.addEventListener("pointerdown", () => { far = false; const rep = () => { far = true; go(); t = setTimeout(rep, 170); }; t = setTimeout(rep, 450); }); ["pointerup", "pointercancel", "pointerleave"].forEach(e => b.addEventListener(e, stop)); b.addEventListener("click", () => { stop(); if (!far) go(); far = false; }); b.addEventListener("contextmenu", e => e.preventDefault()); });
    K.forEach((b, i) => { b.addEventListener("pointerdown", e => { hold(); const keep = JSON.stringify(v), px = tr.clientWidth / w, v0 = val(i); let x0 = e.clientX, y0 = e.clientY, go = false, log = []; b.classList.add("grab"); pick1(i); try { b.setPointerCapture(e.pointerId); } catch (x) {}
        const mv = q => { const dx = q.clientX - x0; if (!go) { if (Math.abs(dx) < 10 || Math.abs(dx) < Math.abs(q.clientY - y0) * 1.2) return; go = true; x0 += Math.sign(dx) * 10; } const lo = a + 1, hi = a + w - 1, x = Math.max(lo, Math.min(hi, v0 + (q.clientX - x0) / px)), was = val(i); set(i, x); if (val(i) !== was) log.push([performance.now(), q.clientX, was]); };
        const end = no => { b.removeEventListener("pointermove", mv); b.removeEventListener("pointerup", up); b.removeEventListener("pointercancel", cx); b.classList.remove("grab"); if (no) { const o = JSON.parse(keep); v.length = 0; v.push(...o); R = rng(n).slice(); paint(); } else if (go) { const l = log[log.length - 1], p = log[log.length - 2]; if (l && performance.now() - l[0] < 70 && (!p || l[0] - p[0] > 250)) set(i, l[2]); fin(); } }, up = () => end(false), cx = () => end(true);
        b.addEventListener("pointermove", mv); b.addEventListener("pointerup", up); b.addEventListener("pointercancel", cx); });
      b.addEventListener("keydown", e => { const d = { ArrowLeft: -5, ArrowDown: -5, ArrowRight: 5, ArrowUp: 5 }[e.key]; if (!d) return; e.preventDefault(); hold(); pick1(i); set(i, val(i) + d); fin(); }); });
    scale(); grow(); ticks(); paint(); pick1(1); };
  const face = n => { const e = list.querySelector(`[data-n="${n}"] b`); if (e) e.textContent = dist(n); };
  const inBag = () => MYBAG.cat().map(z => z[0]).filter(n => dr.c[n][2]).sort((a, b) => dist(b) - dist(a));
  /* 一格：木桿、鐵木桿、鐵桿、挖起桿、推桿的順序，同一種由遠到近 */
  const tile = (n, t) => { const b = h("button", "mb-tl t-" + t, list), pt = t === "putter"; b.type = "button"; b.dataset.n = n; b.insertAdjacentHTML("beforeend", BAGHEAD(t, pt ? "" : nm(n))); h("b", pt ? "pt" : "", b, pt ? n : String(dist(n))); b.setAttribute("aria-label", pt ? n : nm(n) + " 平常 " + dist(n) + " 碼"); b.addEventListener("click", () => edit(n)); };
  /* 一格多高：整袋放得下就平分（128 到 108），放不下就固定 120、往上滑，最後一排從袋口露出一半，看得出下面還有 */
  const paint0 = () => { list.replaceChildren(); const A = inBag(), ord = Object.keys(LOCAL.TYPES), rows = Math.ceil((A.length + 1) / 4), free = dock.getBoundingClientRect().top - list.getBoundingClientRect().top - scrollY - 6, each = free / rows - 12; list.style.setProperty("--th", (each >= 108 ? Math.min(128, each) : 120) + "px"); cnt0.textContent = A.length + " 支＋推桿"; list.insertAdjacentHTML("beforeend", BAGHEAD.defs); ord.forEach(t => A.filter(n => MYBAG.typeOf(n) === t).forEach(n => tile(n, t))); tile("推桿", "putter"); };
  /* 袋子裡有哪些桿：照種類排好的鍵，按一下放進去、再按拿出來，不用打字。剛放進去的距離照自己別支桿和預設差幾成推，之後再拉 */
  const pick = () => { const S = sheet(""), c = S.c, hd = h("b", "mb-ph", c), bd = h("div", "mb-pb", c), cnt = () => { hd.textContent = "袋子裡 " + nIn() + " 支"; h("small", "", hd, "不含推桿"); };
    Object.keys(LOCAL.TYPES).forEach(t => { const L = MYBAG.cat().filter(z => MYBAG.typeOf(z[0]) === t); if (!L.length) return; h("small", "", bd, LOCAL.TYPES[t]); const dg = z => /度$/.test(z[0]); let g = h("div", "mb-pg", bd); L.sort((x, y) => dg(x) - dg(y)).forEach((z, i) => { if (i && dg(z) && !dg(L[i - 1])) g = h("div", "mb-pg", bd); const n = z[0], b = h("button", "", g, nm(n)), pt = () => { b.classList.toggle("on", !!dr.c[n][2]); b.setAttribute("aria-pressed", dr.c[n][2] ? "true" : "false"); }; b.type = "button"; pt();
      b.addEventListener("click", () => { const v = dr.c[n]; if (v[2] && nIn() <= 1) return; v[2] = v[2] ? 0 : 1; if (v[2]) { const st = JSON.parse(localStorage.getItem(MYBAG.K) || "{}"), had = st.c && st.c[n] && st.c[n][0] !== z[2]; if (!had && !(rec && rec.clubs[n])) { const q = MYBAG.cat().filter(y => dr.c[y[0]][2] && y[0] !== n).map(y => dr.c[y[0]][0] / y[2]).sort((x, y) => x - y); if (q.length) v[0] = MYBAG.r5(z[2] * q[q.length >> 1]); } } save(); pt(); cnt(); }); }); });
    cnt(); S.done(); };
  paint0();
};
