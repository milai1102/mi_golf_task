/* 打球行事曆（使用者 2026-12-21，docs/2026-12/2026-12-21_打球行事曆.md）：要去打的球場排一張名單 mi-caddie-sched＝[{c: 球場簡稱, d: "YYYY-MM-DD" 或 null（想去打、還沒排日期）, t: 寫入時間}]，一座球場一天一筆。
   規劃的內容照舊一座球場一份（mi-caddie-view），同一座球場排兩天打開的是同一份規劃。
   ① 桿弟「這一場要做什麼？」選「上場前規劃」時，下面「① 去哪一座？」「② 加進行事曆？」：不加｜日期未定｜選日期（cal.js，今天以後）；確認＝照選的那一格加進名單（或改那一筆的日期）；已經在名單裡的沒有「不加」、才有一行淡淡的「從行事曆拿掉」（拿掉不刪規劃）。
   ② 成績 → 場次最上面「即將上場・N」：一筆一張卡片，點了開桿弟（#plan=日期|簡稱 規劃；那一天當天 #live=簡稱 上場記錄）。成績頁只看、不刪。看作者的資料時不出現。
   ③ 讀的時候整理：日期過了、那一天那座球場打過（這台裝置有紀錄）就拿掉，沒打就改成日期未定（使用者：不要刪）。
   成績頁也帶這個檔（build_report.py 的 _ALSO）。 */
const RSCHED = (() => {
  const K = "mi-caddie-sched", PREF = "mi-cad-sched", WD = "日一二三四五六";
  const h = (t, c, p, x) => { const e = document.createElement(t); if (c) e.className = c; if (x != null) e.textContent = x; if (p) p.appendChild(e); return e; };
  const p2 = v => String(v).padStart(2, "0"), fmt = d => d.getFullYear() + "-" + p2(d.getMonth() + 1) + "-" + p2(d.getDate());
  const todayS = () => fmt(new Date()), isDay = d => /^\d{4}-\d\d-\d\d$/.test(d || ""), dOf = s => new Date(+s.slice(0, 4), +s.slice(5, 7) - 1, +s.slice(8, 10));
  const md = d => (+d.slice(5, 7)) + "/" + (+d.slice(8)), wd = d => WD[dOf(d).getDay()], mdw = d => md(d) + " " + wd(d);
  const J = (k, d) => { try { const v = JSON.parse(localStorage.getItem(k) || "null"); return v == null ? d : v; } catch (e) { return d; } };
  const raw = () => { const a = J(K, []); return Array.isArray(a) ? a.filter(e => e && typeof e.c === "string" && e.c).map(e => ({ c: e.c, d: isDay(e.d) ? e.d : null, t: +e.t || 0 })) : []; };
  const save = a => { try { if (a.length) localStorage.setItem(K, JSON.stringify(a)); else localStorage.removeItem(K); } catch (e) {} };
  const hasC = (o, c) => !!(o && o.holes && Object.keys(o.holes).some(k => k.split("|")[0] === c));
  const played = (d, c) => { const key = d + "|" + c, lv = J("mi-caddie-shots", null); return !!(J("mi-caddie-rounds", {}) || {})[key] || !!((J("mi-hist", {}) || {}).rounds || {})[key] || hasC((J("mi-caddie-days", {}) || {})[d], c) || hasC((J("mi-caddie-post", {}) || {})[d], c) || (!!lv && lv.day === d && hasC(lv, c)); };
  const dedup = a => { const m = {}; a.forEach(e => { const k = e.c + "|" + (e.d || ""); if (!m[k] || e.t > m[k].t) m[k] = e; }); return Object.values(m); };
  const sortL = a => a.sort((x, y) => x.d && y.d ? (x.d < y.d ? -1 : x.d > y.d ? 1 : x.t - y.t) : x.d ? -1 : y.d ? 1 : x.t - y.t);
  const list = () => { const t = todayS(), a0 = raw(), out = []; let ch = false;
    a0.forEach(e => { if (e.d && e.d < t) { ch = true; if (played(e.d, e.c)) return; out.push({ c: e.c, d: null, t: e.t }); return; } out.push(e); });
    const a = dedup(out); if (ch || a.length !== a0.length) save(a); return sortL(a); };
  const pref = () => { try { const p = JSON.parse(sessionStorage.getItem(PREF) || "null"); return p && p.c ? p : null; } catch (e) { return null; } };
  const setPref = (c, d) => { try { sessionStorage.setItem(PREF, JSON.stringify({ c, d: d || null })); } catch (e) {} };
  const entryOf = c => { const L = list().filter(e => e.c === c); if (!L.length) return null; const p = pref(); return (p && p.c === c && L.find(e => e.d === (p.d || null))) || L[0]; };
  const put = (c, d, from) => { let a = list(); if (from !== undefined) a = a.filter(e => !(e.c === c && e.d === from)); a = a.filter(e => !(e.c === c && e.d === d)); a.push({ c, d, t: Date.now() }); save(a); setPref(c, d); };
  const drop = (c, d) => { save(list().filter(e => !(e.c === c && e.d === d))); };
  const label = c => { const e = entryOf(c); return e && e.d ? md(e.d) : null; };
  const weekend = () => { const out = []; for (let k = 1; out.length < 2 && k < 10; k++) { const x = new Date(); x.setDate(x.getDate() + k); if (x.getDay() === 6 || x.getDay() === 0) out.push(fmt(x)); } return out; };
  /* ① 桿弟「這一場要做什麼？」裡「上場前規劃」下面的「② 加進行事曆？」：「不加｜日期未定｜選日期」三格一樣寬，一定有一格是選到的（使用者 2026-12-22：兩格都沒選就是不加，可是畫面上沒說，連他自己都不知道）。
     不在名單裡的球場預設「不加」（確認只是打開來規劃、看看）；已經在名單裡的預選那一天、沒有「不加」（要拿掉用下面的「從行事曆拿掉」，不加和拿掉才不會搞混）。
     點「選日期」展開月曆（cal.js，今天以後；有排球場的那一天下面一個藍點），選好一天就收起來、那一格寫日期；沒選就收起來＝回到原本選的那一格。
     回傳 { el, commit, st, need }：commit()＝按「確認」時呼叫，有沒有改到名單；st()＝自己點過的選擇（面板重畫時照舊，undefined＝沒動過）；need()＝「選日期」展開著還沒選一天：不能確認，月曆抖一下 */
  const chips = (par, c, onChange, keep) => { const el = h("div", "rs-pick", par); let e0 = entryOf(c), tch = keep !== undefined && !(keep === "no" && e0), sel = tch ? keep : e0 ? (e0.d || "none") : "no", op = false;
    const draw = () => { el.replaceChildren(); h("b", "md-st", el, "② 加進行事曆？"); const days = new Set(list().filter(e => e.d).map(e => e.d)), r = h("div", "md-days rs-nd", el), wait = op && !isDay(sel);
      const cell = (k, t, on, f) => { const b = h("button", "md-d" + (on ? " on" : ""), r, t); b.type = "button"; b.dataset.k = k; b.setAttribute("aria-pressed", on); b.addEventListener("click", f); return b; }, set = v => () => { sel = v; tch = true; op = false; draw(); };
      if (!e0) cell("no", "不加", sel === "no" && !wait, set("no")); cell("none", "日期未定", sel === "none" && !wait, set("none"));
      const db = cell("day", isDay(sel) ? "" : "選日期", isDay(sel) || wait, () => { op = !op; draw(); }); db.classList.add("rs-dd"); db.setAttribute("aria-expanded", op); if (isDay(sel)) { db.dataset.d = sel; h("span", "", db, md(sel)); h("span", "rs-po", db, "（"); h("span", "", db, wd(sel)); h("span", "rs-pc", db, "）"); }
      if (op) RCAL.make(el, { min: todayS(), sel: isDay(sel) ? sel : null, dot: d => days.has(d), onPick: d => { set(d)(); } });
      if (!e0) return; const rm = MSG.box(h("div", "rs-rm", el)), nm = c + (e0.d ? " " + md(e0.d) : ""), link = h("button", "rs-rml", rm, "從行事曆拿掉"); link.type = "button";
      link.addEventListener("click", () => { rm.replaceChildren(); MSG(h("span", "", rm), `拿掉 ${nm}？`); const y = h("button", "rs-rmy", rm, "拿掉"), n = h("button", "rs-rmn", rm, "取消"); y.type = n.type = "button"; n.addEventListener("click", draw);
        y.addEventListener("click", () => { drop(c, e0.d); e0 = null; sel = "no"; tch = false; op = false; draw(); if (onChange) onChange(`已從行事曆拿掉 ${nm}`); }); }); };
    draw();
    const commit = () => { if (sel === "no") return false; const d = sel === "none" ? null : sel; if (e0 && e0.d === d) { setPref(c, d); return false; } put(c, d, e0 ? e0.d : undefined); e0 = entryOf(c); return true; };
    const need = () => { if (!op || isDay(sel)) return false; const m = el.querySelector(".rc"); if (m) { m.classList.remove("shake"); void m.offsetWidth; m.classList.add("shake"); m.scrollIntoView({ block: "nearest" }); } return true; };
    return { el, commit, st: () => tch ? sel : undefined, need }; };
  /* ② 成績 → 場次最上面的「即將上場」 */
  const holesOf = c => { let n = 18; try { const z = (REPORT.cm || []).find(x => x.s === c); if (z) n = Math.min(18, (z.L || []).reduce((a, L) => a + ((L.h || []).length), 0)) || 18; } catch (e) {} return n; };
  const planned = c => { const o = J("mi-caddie-view", {}) || {}, H = o.holes || {}; return Object.keys(H).filter(k => k.split("|")[0] === c && H[k] && Array.isArray(H[k].s) && H[k].s.length).length; };
  const hrefOf = (e, t) => e.d === t ? "caddie.html#live=" + encodeURIComponent(e.c) : "caddie.html#plan=" + encodeURIComponent((e.d || "") + "|" + e.c);
  const go = (e, t) => { try { const pg = location.pathname.split("/").pop() || "index.html", hs = /^#r=/.test(location.hash) ? location.hash : ""; sessionStorage.setItem("mi-back-from", pg + hs); } catch (x) {} if (e.d !== t) setPref(e.c, e.d); location.href = hrefOf(e, t); };
  const card = (par, e, t) => { const now = e.d === t, c = h("div", "rs-card" + (now ? " now" : ""), par); c.tabIndex = 0; c.setAttribute("role", "link");
    const tl = h("div", "rs-tile" + (e.d ? "" : " nod"), c); h("span", "rs-band", tl, now ? "今天" : e.d ? (+e.d.slice(5, 7)) + "月" : ""); if (e.d) { h("b", "rs-day", tl, String(+e.d.slice(8))); h("span", "rs-wd", tl, "週" + wd(e.d)); } else h("b", "rs-und", tl, "未定");
    const mid = h("div", "rs-mid", c); h("b", "rs-nm", mid, e.c); const n = planned(e.c), tot = holesOf(e.c), pl = n ? `已規劃 ${Math.min(n, tot)}/${tot} 洞` : "還沒規劃", days = e.d ? Math.round((dOf(e.d) - dOf(t)) / 864e5) : null;
    h("span", "rs-sub", mid, [now ? "今天" : days != null ? (days === 1 ? "明天" : `還有 ${days} 天`) : "", pl].filter(Boolean).join("・"));
    h("span", "rs-go", c, now ? "上場 ›" : "規劃 ›");
    c.addEventListener("click", () => go(e, t)); c.addEventListener("keydown", ev => { if (ev.key === "Enter" || ev.key === " ") { ev.preventDefault(); go(e, t); } }); return c; };
  /* skip：今天已經開始打的球場（today.js 的「進行中」那張卡片），同一場不出現兩張 */ const section = (host, nPlayed, skip) => { try { if (typeof AV !== "undefined" && AV.on()) return null; } catch (e) {} const t = todayS(), L = list().filter(e => !(e.d === t && (skip || []).includes(e.c))); if (!L.length) { if (nPlayed && (skip || []).length) h("div", "rs-hd rs-hd2", host, `打過的・${nPlayed}`); return null; } const box = h("div", "rs-sec", host);
    h("div", "rs-hd", box, `即將上場・${L.length}`); L.forEach(e => card(box, e, t)); if (nPlayed != null) h("div", "rs-hd rs-hd2", host, `打過的・${nPlayed}`); return box; };
  return { K, list, put, drop, label, chips, section, hrefOf, weekend, played, pref, setPref };
})();
