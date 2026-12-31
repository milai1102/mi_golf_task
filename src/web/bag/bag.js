/* 我的球袋（bag.html，使用者 2026-12-20、12-31）：一支桿一列，右邊平常距離，中間一條「從哪裡打到哪裡」，整袋同一把尺；點一列就在正下面展開（一次只開一支）：切球用（只有挖起桿和 7 到 9 號鐵，最多兩支）、拉桿（偏短、平常、偏遠）。
   最下面「＋ 加桿、拿掉」：全部的桿排成鍵，按一下放進袋子、再按拿出來。改了馬上存在這台裝置（mi-caddie-ref，bagcore.js 的 MYBAG），沒有「確認」；桿弟、成績的統計頁都讀這一份。
   有紀錄的在碼數下面淡淡寫「紀錄 N」；改過任何一支就是依設定。 */
DRAW.bag = (sec, host) => {
  const wrap = h("div", "mb-wrap", host), ABR = REPORT.abbr || {};
  let rec = null; try { rec = LOCAL.recClubs(); } catch (e) {}
  const hasRec = !!rec, med = {}; if (rec) Object.keys(rec.clubs).forEach(n => { med[n] = rec.clubs[n].med; });
  const st = MYBAG.read({ med, bag: rec ? rec.bag : [], hasRec }), dr = { cur: "", c: JSON.parse(JSON.stringify(st.c)), ed: st.ed, open: false };
  const from = /from=caddie/.test(location.hash), back = from ? "caddie.html" : "about.html" /* 設定 */;
  const save = () => { dr.ed = 1; return MYBAG.save({ c: dr.c, ed: 1 }); };
  const head = h("div", "mb-head", wrap); h("h2", "mb-ttl", head, "我的球袋");
  const list = h("div", "mb-list", wrap);
  const bar = h("div", "bksq-pad", wrap), bk = h("a", "bksq", wrap); h("b", "", bk, "‹"); h("span", "", bk, "返回"); bk.href = back; bk.setAttribute("aria-label", from ? "回桿弟" : "返回");
  bk.addEventListener("click", () => { if (!dr.ed) save(); });
  const nIn = () => MYBAG.cat().filter(z => dr.c[z[0]][2]).length;
  const nm = n => ABR[n] || (MYBAG.cat().find(z => z[0] === n) || [])[1] || n;
  const dist = n => dr.c[n][0];
  const msgAt = (box, t) => { let m = box.querySelector(".mb-msg"); if (!m) m = MSG(h("div", "mb-msg", box)); m.textContent = t; };
  /* 切球用的最多兩支（使用者 2026-12-27，MYBAG.two）：袋子裡別支已經有幾支；提示寫在「切球用」和開關中間（下面會被「返回」蓋到） */
  const chips = n => MYBAG.cat().filter(z => z[0] !== n && dr.c[z[0]][2] && dr.c[z[0]][3] === "chip").length, tip = t => { const g = list.querySelector(".mb-ed .mb-chip .mb-sw"); if (!g) return; let m = list.querySelector(".mb-tip"); if (!m) { m = MSG(h("div", "mb-msg mb-tip"), t); g.before(m); } else MSG(m, t); };
  /* 展開區：直接改 dr.c[n] 並存起來 */
  const edit = (n, host) => { const v = dr.c[n], box = h("div", "mb-ed", host), again = () => { if (!save()) msgAt(box, "存不進這台裝置，空間可能滿了"); paint0(); };
    const sec2 = lab => { const s = h("div", "mb-sec", box); h("span", "mb-sl", s, lab); return s; };
    const swi = (lab, on, fn) => { const s = sec2(lab), b = h("button", "mb-sw" + (on ? " on" : ""), s); b.type = "button"; b.setAttribute("role", "switch"); b.setAttribute("aria-checked", on ? "true" : "false"); b.setAttribute("aria-label", nm(n) + lab); h("i", "", b); b.addEventListener("click", fn); return s; };
    if (MYBAG.canChip(n) || v[3] === "chip") swi("切球用", v[3] === "chip", () => { if (v[3] !== "chip" && v[2] && chips(n) >= MYBAG.MAXC) { tip("最多兩支，先關掉一支"); return; } v[3] = v[3] === "chip" ? "full" : "chip"; again(); }).classList.add("mb-chip");
    ruler(n, box, () => { if (!save()) msgAt(box, "存不進這台裝置，空間可能滿了"); face(n); }); };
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
  /* 收起來的清單：整袋用同一把尺（從最短那支開始，不從 0），上面寫碼數、直線一路畫下來，哪兩支重疊、中間缺一段，往下看就知道 */
  const span = () => { const R = MYBAG.cat().filter(z => dr.c[z[0]][2]).map(z => rng(z[0])); return [Math.floor(Math.min(...R.map(r => r[0])) / 25) * 25, Math.max(...R.map(r => r[1])) + 5]; };
  const bar1 = (e, n) => { const R = n && rng(n), [a, t] = span(), p = x => Math.max(0, Math.min(100, (x - a) / (t - a) * 100)); e.replaceChildren(); for (let x = Math.ceil(a / 50) * 50; x < t; x += 50) { const g = h("s", "", e); g.style.left = p(x) + "%"; if (!n) h("small", "", g, String(x)); } if (!n) return; const b = h("i", "", e), m = h("u", "", e); b.style.left = p(R[0]) + "%"; b.style.width = p(R[1]) - p(R[0]) + "%"; m.style.left = p(dr.c[n][0]) + "%"; };
  const face = n => { list.querySelectorAll(".mb-row").forEach(r => { const e = r.querySelector(".mb-bar"); if (e) bar1(e, r.dataset.n); if (r.dataset.n === n) r.querySelector(".mb-rt b").firstChild.textContent = dist(n); }); const q = list.querySelector(".mb-ax .mb-bar"); if (q) bar1(q, ""); };
  const row = (n, parent) => { const v = dr.c[n], on = dr.cur === n, it = h("div", "mb-item" + (on ? " open" : ""), parent), b = h("button", "mb-row" + (v[2] ? "" : " off"), it); b.type = "button"; b.setAttribute("aria-expanded", on ? "true" : "false");
    b.dataset.n = n; const l = h("span", "mb-lt", b); h("b", "", l, nm(n)); if (v[3] === "chip") h("small", "", l, "切球");
    bar1(h("span", "mb-bar", b), n); const r = h("span", "mb-rt", b); h("b", "", r).append(String(dist(n)), h("small", "", null, "碼")); if (rec && rec.clubs[n]) h("small", "mb-rc", r, "紀錄 " + Math.round(rec.clubs[n].med));
    h("i", "mb-go", b, on ? "⌄" : "›"); b.addEventListener("click", () => { dr.cur = on ? "" : n; paint0(); const o = list.querySelector(".mb-item.open"); if (o && o.getBoundingClientRect().bottom > innerHeight - 110) o.scrollIntoView({ block: "center" }); }); if (on) edit(n, it); };
  const paint0 = () => { list.replaceChildren();
    const ax = h("div", "mb-ax", list); h("span", "mb-lt", ax); bar1(h("span", "mb-bar", ax), ""); h("span", "mb-rt", ax); h("i", "mb-go", ax); const names = MYBAG.cat().map(z => z[0]), byD = (a, b) => dist(b) - dist(a);
    names.filter(n => dr.c[n][2]).sort(byD).forEach(n => row(n, list));
    const f = h("button", "mb-add", list); f.type = "button"; h("i", "", f, "＋"); h("span", "", f, "加桿、拿掉"); f.addEventListener("click", pick); };
  /* 袋子裡有哪些桿：照種類排好的鍵，按一下放進去、再按拿出來，不用打字。剛放進去的距離照自己別支桿和預設差幾成推，之後再拉 */
  const pick = () => { const mo = h("div", "mb-pk", wrap), c = h("div", "mb-pc", mo), hd = h("b", "mb-ph", c), bd = h("div", "mb-pb", c), shut = () => { mo.remove(); document.body.classList.remove("mb-lock"); paint0(); }; document.body.classList.add("mb-lock"); mo.addEventListener("click", e => { if (e.target === mo) shut(); }); const cnt = () => { hd.textContent = "袋子裡 " + nIn() + " 支"; h("small", "", hd, "不含推桿"); };
    Object.keys(LOCAL.TYPES).forEach(t => { const L = MYBAG.cat().filter(z => MYBAG.typeOf(z[0]) === t); if (!L.length) return; h("small", "", bd, LOCAL.TYPES[t]); const dg = z => /度$/.test(z[0]); let g = h("div", "mb-pg", bd); L.sort((x, y) => dg(x) - dg(y)).forEach((z, i) => { if (i && dg(z) && !dg(L[i - 1])) g = h("div", "mb-pg", bd); const n = z[0], b = h("button", "", g, nm(n)), pt = () => { b.classList.toggle("on", !!dr.c[n][2]); b.setAttribute("aria-pressed", dr.c[n][2] ? "true" : "false"); }; b.type = "button"; pt();
      b.addEventListener("click", () => { const v = dr.c[n]; if (v[2] && nIn() <= 1) return; v[2] = v[2] ? 0 : 1; if (v[2]) { const st = JSON.parse(localStorage.getItem(MYBAG.K) || "{}"), had = st.c && st.c[n] && st.c[n][0] !== z[2]; if (!had && !(rec && rec.clubs[n])) { const q = MYBAG.cat().filter(y => dr.c[y[0]][2] && y[0] !== n).map(y => dr.c[y[0]][0] / y[2]).sort((x, y) => x - y); if (q.length) v[0] = MYBAG.r5(z[2] * q[q.length >> 1]); } if (v[3] === "chip" && chips(n) >= MYBAG.MAXC) v[3] = "full"; } save(); pt(); cnt(); }); }); });
    cnt(); const ok = h("button", "mb-ok", c, "完成"); ok.type = "button"; ok.addEventListener("click", shut); };
  paint0();
};
