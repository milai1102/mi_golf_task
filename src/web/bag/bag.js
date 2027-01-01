/* 我的球袋（bag.html，使用者 2026-12-20、12-31、2027-01-01）：照種類一組一張卡片，一支桿一列：桿名、一條「從哪裡打到哪裡」（整袋同一把尺）、平常距離。點一列，從下面滑上來一張：桿名旁邊寫廠牌型號（同一組的可以一起寫）、拉桿（偏短、平常、偏遠）、切球用（只有挖起桿和 7 到 9 號鐵，幾支都可以）。
   最下面固定一條「加桿、拿掉｜返回」：清單捲在它上面，點桿子不會按到返回。改了馬上存在這台裝置（mi-caddie-ref，bagcore.js 的 MYBAG），「完成」只是收起來；桿弟、成績的統計頁都讀這一份，型號只有這一頁用。
   有紀錄的在碼數下面淡淡寫「紀錄 N」；改過任何一支就是依設定。 */
DRAW.bag = (sec, host) => {
  const wrap = h("div", "mb-wrap", host), ABR = REPORT.abbr || {};
  let rec = null; try { rec = LOCAL.recClubs(); } catch (e) {}
  const hasRec = !!rec, med = {}; if (rec) Object.keys(rec.clubs).forEach(n => { med[n] = rec.clubs[n].med; });
  const st = MYBAG.read({ med, bag: rec ? rec.bag : [], hasRec }), dr = { c: JSON.parse(JSON.stringify(st.c)), ed: st.ed, m: Object.assign({}, st.m) };
  const from = /from=caddie/.test(location.hash), back = from ? "caddie.html" : "about.html" /* 設定 */;
  const save = () => { dr.ed = 1; return MYBAG.save({ c: dr.c, ed: 1, m: dr.m }); };
  const head = h("div", "mb-head", wrap); h("h2", "mb-ttl", head, "我的球袋"); const cnt0 = h("span", "mb-n", head);
  const list = h("div", "mb-list", wrap);
  h("div", "bksq-pad mb-pad", wrap); const dock = h("div", "mb-dock", wrap), add = h("button", "mb-add", dock), bk = h("a", "bksq", wrap); add.type = "button"; h("i", "", add, "＋"); h("span", "", add, "加桿、拿掉"); add.addEventListener("click", () => pick()); h("b", "", bk, "‹"); h("span", "", bk, "返回"); bk.href = back; bk.setAttribute("aria-label", from ? "回桿弟" : "返回");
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
  const edit = (n, name) => { const v = dr.c[n], S = sheet("mb-ed"), box = h("div", "mb-pb", S.c), hd = h("div", "mb-eh"), keep = () => { if (!save()) msgAt(box, "存不進這台裝置，空間可能滿了"); }; S.c.prepend(hd); h("b", "", hd, nm(n));
    const inp = h("input", "mb-in", hd), old = {}, M = mates(n); inp.type = "text"; inp.maxLength = 30; inp.placeholder = "廠牌、型號"; inp.autocomplete = "off"; inp.setAttribute("autocapitalize", "words"); inp.enterKeyHint = "done"; inp.value = dr.m[n] || ""; inp.setAttribute("aria-label", nm(n) + "的廠牌和型號"); inp.addEventListener("keydown", e => { if (e.key === "Enter" && !e.isComposing) inp.blur(); });
    /* 點進格子才出現（只調碼數的人看不到）：還沒寫＝袋子裡寫過的型號和常見的廠牌，按一下就帶進去；寫了＝同一套的其他幾支，按一下一起寫，再按一下還原 */
    const ms = h("div", "mb-mt", box), put = (x, t) => { if (t) dr.m[x] = t; else delete dr.m[x]; }, same = x => !!dr.m[n] && dr.m[x] === dr.m[n]; let used = false, link = M.filter(same);   /* link＝跟著這一支一起改的；整個刪掉重打，中間空白的時候不動它們 */
    const key = (g, t, on, fn) => { const b = h("button", on ? "on" : "", g, t); b.type = "button"; b.addEventListener("pointerdown", e => e.preventDefault()); b.addEventListener("click", fn); return b; };
    const mate = () => { ms.replaceChildren(); ms.hidden = !used || (!!dr.m[n] && !M.length); if (ms.hidden) return; if (dr.m[n]) h("span", "mb-sl", ms, "同型號"); const g = h("div", "mb-mg" + (dr.m[n] ? "" : " txt"), ms);
      if (dr.m[n]) M.forEach(x => key(g, nm(x), same(x), () => { if (same(x)) { put(x, old[x] === dr.m[n] ? "" : old[x]); link = link.filter(y => y !== x); } else { old[x] = dr.m[x] || ""; put(x, dr.m[n]); link.push(x); } keep(); mate(); }).setAttribute("aria-pressed", same(x) ? "true" : "false"));
      else { [...new Set(M.concat(inBag()).map(x => dr.m[x]).filter(Boolean))].slice(0, 3).forEach(t => key(g, t, false, () => { inp.value = t; inp.blur(); typed(); })); BRAND.forEach(t => key(g, t, false, () => { inp.value = t + " "; inp.focus(); typed(); })); } };
    const typed = () => { const t = inp.value.trim(); put(n, t); if (t) link.forEach(x => put(x, t)); keep(); mate(); };
    inp.addEventListener("input", typed); inp.addEventListener("focus", () => { used = true; mate(); }); mate();
    ruler(n, box, () => { keep(); face(n); });
    if (MYBAG.canChip(n) || v[3] === "chip") { const s = h("div", "mb-sec mb-chip", box), b = h("button", "mb-sw", s); s.prepend(h("span", "mb-sl", null, "切球用")); b.type = "button"; b.setAttribute("role", "switch"); b.setAttribute("aria-label", nm(n) + "切球用"); h("i", "", b); const pt = () => { const on = v[3] === "chip"; b.classList.toggle("on", on); b.setAttribute("aria-checked", on ? "true" : "false"); }; pt(); b.addEventListener("click", () => { v[3] = v[3] === "chip" ? "full" : "chip"; keep(); pt(); }); }
    S.done(); if (name) inp.focus(); };
  const recS = {}; if (rec) Object.keys(rec.clubs).forEach(n => { recS[n] = MYBAG.recS(rec.clubs[n]); });
  const rng = n => dr.c[n][4] || MYBAG.autoR(n, dr.c[n][0], dr.c[n][1], recS[n]);
  /* 一條拉桿三個點：小山的頂＝平常，兩邊山腳＝偏短、偏遠（十球有八球落在中間）。頂的把手在線上面、山腳的在線下面，靠很近也不會互相蓋到；數字固定在最上面一排，手指擋不到。
     兩邊還沒自己拉過時，拉平常三個一起走；自己拉過之後各動各的。直的滑是捲頁面（touch-action: pan-y，瀏覽器收走就還原），橫的才是拉 */
  const ruler = (n, host, done) => { const v = dr.c[n], z = h("div", "mb-rl", host), T = ["偏短", "平常", "偏遠"], top = h("div", "mb-nm", z), N = T.map((t, i) => { const c = h("span", i === 1 ? "mid" : "", top); h("small", "", c, t); const b = h("b", "", c); b.append("", h("i", "", null, "碼")); return b.firstChild; }), tr = h("div", "mb-tr", z);
    tr.innerHTML = '<svg preserveAspectRatio="none" viewBox="0 0 1000 100"><path/></svg>'; const hill = tr.querySelector("path"), tk = h("div", "mb-tk", tr), K = T.map((t, i) => { const b = h("button", "mb-k k" + i, tr); b.type = "button"; b.setAttribute("role", "slider"); return b; }); let R = rng(n).slice(), a = 0, w = 1;
    const val = i => (i === 1 ? v[0] : R[i ? 1 : 0]), scale = () => { const lo = Math.min(R[0] - v[0] * 0.06, v[0] * 0.7), hi = Math.max(R[1] + v[0] * 0.06, v[0] * 1.25); a = Math.max(0, lo); w = hi - a; }, pc = x => (x - a) / w * 100;
    const ticks = () => { tk.replaceChildren(); const st = w > 70 ? 50 : 20, f = st / 5; for (let x = Math.ceil(a / f) * f; x <= a + w; x += f) { const i = h("i", x % st ? "" : "l", tk), q = pc(x); i.style.left = q + "%"; if (!(x % st) && q > 4 && q < 96) h("small", "", i, String(x)); } };
    const paint = () => { const L = pc(R[0]) * 10, M = pc(v[0]) * 10, H = pc(R[1]) * 10, el = (M - L) * 0.45, er = (H - M) * 0.45; hill.setAttribute("d", `M${L - el * 0.5} 100C${L + el * 0.5} 97 ${M - el} 0 ${M} 0C${M + er} 0 ${H - er * 0.5} 97 ${H + er * 0.5} 100Z`); [0, 1, 2].forEach(i => { N[i].textContent = val(i); K[i].style.left = Math.max(0, Math.min(100, pc(val(i)))) + "%"; K[i].setAttribute("aria-valuenow", val(i)); K[i].setAttribute("aria-label", nm(n) + T[i] + " " + val(i) + " 碼"); }); };
    const set = (i, x) => { x = Math.max(10, Math.min(400, Math.round(x / 5) * 5)); if (i === 1) { v[0] = x; if (v[4]) { R = MYBAG.fitR(x, R0[0], R0[1]); v[4] = R.slice(); } else R = rng(n).slice(); } else { R = MYBAG.fitR(v[0], i ? R[0] : x, i ? x : R[1]); v[4] = R.slice(); v[1] = 0; } paint(); face(n); }; let R0 = R.slice();
    const fin = () => { z.classList.add("ease"); scale(); ticks(); paint(); setTimeout(() => z.classList.remove("ease"), 260); done(); };
    K.forEach((b, i) => { b.addEventListener("pointerdown", e => { R0 = R.slice(); const keep = JSON.stringify(v), x0 = e.clientX, v0 = val(i), px = tr.clientWidth / w; let go = false; b.classList.add("on"); N[i].parentNode.parentNode.classList.add("on"); try { b.setPointerCapture(e.pointerId); } catch (x) {}
        const mv = q => { if (!go && Math.abs(q.clientX - x0) < 6) return; go = true; set(i, v0 + (q.clientX - x0) / px); }, end = no => { b.removeEventListener("pointermove", mv); b.removeEventListener("pointerup", up); b.removeEventListener("pointercancel", cx); b.classList.remove("on"); N[i].parentNode.parentNode.classList.remove("on"); if (no) { const o = JSON.parse(keep); v.length = 0; v.push(...o); R = rng(n).slice(); paint(); face(n); } else if (go) fin(); }, up = () => end(false), cx = () => end(true); b.addEventListener("pointermove", mv); b.addEventListener("pointerup", up); b.addEventListener("pointercancel", cx); });
      b.addEventListener("keydown", e => { const d = { ArrowLeft: -5, ArrowDown: -5, ArrowRight: 5, ArrowUp: 5 }[e.key]; if (!d) return; e.preventDefault(); R0 = R.slice(); set(i, val(i) + d); fin(); }); });
    scale(); ticks(); paint(); };
  /* 收起來的清單：整袋用同一把尺（從最短那支開始，不從 0），不畫格線；哪兩支重疊、中間缺一段，往下看就知道 */
  const span = () => { const R = MYBAG.cat().filter(z => dr.c[z[0]][2]).map(z => rng(z[0])); return [Math.floor(Math.min(...R.map(r => r[0])) / 25) * 25, Math.max(...R.map(r => r[1])) + 5]; };
  const bar1 = (e, n) => { const R = rng(n), [a, t] = span(), p = x => Math.max(0, Math.min(100, (x - a) / (t - a) * 100)), b = h("i", "", null), m = h("u", "", null); e.replaceChildren(b, m); b.style.left = p(R[0]) + "%"; b.style.width = p(R[1]) - p(R[0]) + "%"; m.style.left = p(dr.c[n][0]) + "%"; };
  const face = n => { list.querySelectorAll(".mb-row").forEach(r => { const e = r.querySelector(".mb-bar"); if (e) bar1(e, r.dataset.n); if (r.dataset.n === n) r.querySelector(".mb-rt b").firstChild.textContent = dist(n); }); };
  const inBag = () => MYBAG.cat().map(z => z[0]).filter(n => dr.c[n][2]).sort((a, b) => dist(b) - dist(a));
  const row = (n, parent, md) => { const v = dr.c[n], b = h("button", "mb-row", parent), l = h("span", "mb-lt", b); b.type = "button"; b.dataset.n = n; h("b", "", l, nm(n));
    bar1(h("span", "mb-bar", b), n); const r = h("span", "mb-rt", b); h("b", "", r).append(String(dist(n)), h("small", "", null, "碼")); if (rec && rec.clubs[n]) h("small", "mb-rc", r, "紀錄 " + Math.round(rec.clubs[n].med)); h("i", "mb-go", b, "›");
    if (v[3] === "chip" || md) { const q = h("span", "mb-md", b); if (v[3] === "chip") h("i", "", q, "切球"); if (md) h("span", "", q, md); } b.addEventListener("click", () => edit(n)); };
  /* 桿頭（自己畫的），一種一個 */
  const HEAD = { wood: ["M34.8 15.2 42.4 3", "M34.2 13.6 36.6 15 33.7 19.7C32.5 25.2 29.8 28.5 25 28.5L11.5 28.5C6 28.5 3.5 24.8 4 19.2 4.5 13.2 9.5 9.5 16.5 9.5 23.2 9.5 28.2 12.6 31.3 18.2Z", "M9.5 24.8Q17.5 23.6 25.5 24.8"], hybrid: ["M34.7 15.4 41.6 3", "M34.1 13.9 36.3 15.1 33.8 19.7C32.5 25.5 30 28.5 25.5 28.5L11.5 28.5C7.5 28.5 5.5 26 6 22.8 6.5 18.8 10.5 16.5 17 16.5 23.5 16.5 28.5 17.2 31.6 18.5Z", "M12 24.8H25.5"],
    iron: ["M34 14 39.6 3", "M33.4 12.5 35.6 13.5 31.5 21.5C30.4 25.8 28.6 28.5 24.8 28.5L12.5 28.5C8.8 28.5 7 25.5 7.2 21.2 7.4 16.8 9 14.2 12 14.8L29.3 20.5Z", "M12 25.2H25.5M12 22.3H25.5M12 19.4H21.5"], wedge: ["M33.8 13.9 38.9 3", "M33.1 12.5 35.3 13.5 31.9 20.7C30.8 25.6 28.5 28.8 23.5 28.8Q18 29.2 13 28.2C8.2 27.2 6.8 22.8 7.6 17.5 8.4 12.2 11.8 10 16.5 11.2 21.8 12.5 26.5 16 29.7 19.7Z", "M12 25.2H25.5M11 22.4H26M11 19.6H25M12 16.8H21.5"] };
  const paint0 = () => { list.replaceChildren(); const A = inBag(); cnt0.textContent = A.length + " 支";
    Object.keys(LOCAL.TYPES).forEach(t => { const L = A.filter(n => MYBAG.typeOf(n) === t); if (!L.length) return; const one = dr.m[L[0]] && L.every(n => dr.m[n] === dr.m[L[0]]) ? dr.m[L[0]] : "", g = h("section", "mb-gp", list), d = h("div", "mb-gh", g), ic = h("span", "mb-ic", d); ic.innerHTML = '<svg viewBox="0 0 46 32" aria-hidden="true">' + HEAD[t].map((d, k) => `<path class="p${k}" d="${d}"/>`).join("") + "</svg>"; h("b", "", d, LOCAL.TYPES[t]); if (one) h("span", "mb-tag", d, one); else if (!L.some(n => dr.m[n])) { const q = h("button", "mb-ask", d, "＋ 型號"); q.type = "button"; q.setAttribute("aria-label", LOCAL.TYPES[t] + "：寫廠牌型號"); q.addEventListener("click", () => edit(L[0], 1)); } L.forEach(n => row(n, g, one ? "" : dr.m[n])); }); };
  /* 袋子裡有哪些桿：照種類排好的鍵，按一下放進去、再按拿出來，不用打字。剛放進去的距離照自己別支桿和預設差幾成推，之後再拉 */
  const pick = () => { const S = sheet(""), c = S.c, hd = h("b", "mb-ph", c), bd = h("div", "mb-pb", c), cnt = () => { hd.textContent = "袋子裡 " + nIn() + " 支"; h("small", "", hd, "不含推桿"); };
    Object.keys(LOCAL.TYPES).forEach(t => { const L = MYBAG.cat().filter(z => MYBAG.typeOf(z[0]) === t); if (!L.length) return; h("small", "", bd, LOCAL.TYPES[t]); const dg = z => /度$/.test(z[0]); let g = h("div", "mb-pg", bd); L.sort((x, y) => dg(x) - dg(y)).forEach((z, i) => { if (i && dg(z) && !dg(L[i - 1])) g = h("div", "mb-pg", bd); const n = z[0], b = h("button", "", g, nm(n)), pt = () => { b.classList.toggle("on", !!dr.c[n][2]); b.setAttribute("aria-pressed", dr.c[n][2] ? "true" : "false"); }; b.type = "button"; pt();
      b.addEventListener("click", () => { const v = dr.c[n]; if (v[2] && nIn() <= 1) return; v[2] = v[2] ? 0 : 1; if (v[2]) { const st = JSON.parse(localStorage.getItem(MYBAG.K) || "{}"), had = st.c && st.c[n] && st.c[n][0] !== z[2]; if (!had && !(rec && rec.clubs[n])) { const q = MYBAG.cat().filter(y => dr.c[y[0]][2] && y[0] !== n).map(y => dr.c[y[0]][0] / y[2]).sort((x, y) => x - y); if (q.length) v[0] = MYBAG.r5(z[2] * q[q.length >> 1]); } } save(); pt(); cnt(); }); }); });
    cnt(); S.done(); };
  paint0();
};
