/* 今天正在打的那一場（使用者 2026-12-23，docs/2026-12/2026-12-23_桿弟四顆大鍵與今天的卡片.md）：按下「上場記錄」就記在 mi-caddie-today＝{ d: 今天, c: 現在這一場的球場簡稱, s: { 簡稱: { t: 開始的時間, li: 分區, h: 洞號 } } }，
   成績頁最上面馬上有一張「進行中」的卡片（一桿都還沒記就有），點了回到桿弟今天那一洞；隔天日期不同就不算，有記的那一場照平常出現在打過的，一桿都沒記的自動消失。
   這裡只管「今天是哪一場、上次停在哪一洞」，每一桿、成績照舊在桿弟的紀錄裡（mi-caddie-shots）。成績頁也帶這個檔（build_report.py 的 _ALSO）；成績頁只看不刪，刪除在桿弟。 */
const RTODAY = (() => {
  const K = "mi-caddie-today", h = (t, c, p, x) => { const e = document.createElement(t); if (c) e.className = c; if (x != null) e.textContent = x; if (p) p.appendChild(e); return e; };
  const p2 = v => String(v).padStart(2, "0"), todayS = () => { const d = new Date(); return d.getFullYear() + "-" + p2(d.getMonth() + 1) + "-" + p2(d.getDate()); };
  const J = (k, d) => { try { const v = JSON.parse(localStorage.getItem(k) || "null"); return v == null ? d : v; } catch (e) { return d; } };
  const raw = () => { const o = J(K, null); return o && o.d === todayS() && o.s ? o : { d: todayS(), c: null, s: {} }; };
  const save = o => { try { if (Object.keys(o.s).length) localStorage.setItem(K, JSON.stringify(o)); else localStorage.removeItem(K); } catch (e) {} };
  /* 今天正式紀錄裡這座球場的洞（有記桿或有成績才算） */
  const holesOf = c => { const lv = J("mi-caddie-shots", null), H = lv && lv.day === todayS() && lv.holes ? lv.holes : {}, o = {}; Object.keys(H).forEach(k => { const r = H[k]; if (k.split("|")[0] === c && r && ((Array.isArray(r.s) && r.s.length) || r.putts != null || r.on != null)) o[k] = r; }); return o; };
  const recorded = () => { const lv = J("mi-caddie-shots", null), H = lv && lv.day === todayS() && lv.holes ? lv.holes : {}; return [...new Set(Object.keys(H).map(k => k.split("|")[0]))].filter(c => Object.keys(holesOf(c)).length); };
  /* 開始（或回到）一場。原本那一場還沒記任何東西＝選錯球場，直接換掉 */
  const start = c => { const o = raw(); Object.keys(o.s).forEach(k => { if (k !== c && !Object.keys(holesOf(k)).length) delete o.s[k]; }); if (!o.s[c]) o.s[c] = { t: Date.now() }; o.c = c; save(o); };
  const at = (c, li, hole) => { const o = raw(), e = o.s[c]; if (e && o.c === c && e.li === li && e.h === hole) return; o.s[c] = Object.assign({ t: Date.now() }, e, { li, h: hole }); o.c = c; save(o); };
  const remove = c => { try { if ((J("mi-live-q", null) || {}).c === c) localStorage.removeItem("mi-live-q"); } catch (e) {} const o = raw(); delete o.s[c]; if (o.c === c) o.c = Object.keys(o.s).sort((a, b) => o.s[b].t - o.s[a].t)[0] || null; save(o); };
  const get = () => { const o = raw(), c = o.c || recorded()[0] || null; return c ? Object.assign({ c }, o.s[c] || {}) : null; };
  const scoreOf = c => { try { MYR.sync(); const cc = REPORT.cc, R = (J("mi-caddie-rounds", {}) || {})[todayS() + "|" + c], x = R && MYR.rowsOf(cc, R); return x ? { n: x.r[5], tot: x.r[6], over: x.r[8] } : null; } catch (e) { return null; } };
  const list = () => { const o = raw(), cs = [...new Set(Object.keys(o.s).concat(recorded()))]; return cs.map(c => ({ c, t: (o.s[c] || {}).t || 0, h: (o.s[c] || {}).h, n: Object.keys(holesOf(c)).length, now: c === o.c })).sort((a, b) => (b.now - a.now) || b.t - a.t); };
  /* 全部的洞都記好成績＝打完了（和 myrounds.js 的 ready 同一個規則）：不再是「進行中」，馬上排進打過的（使用者 2026-12-25：打完了就直接移到成績頁，還是可以改） */ const done = c => { try { return !!MYR.ready(todayS(), c); } catch (e) { return false; } };
  const pm = v => v > 0 ? "+" + v : v === 0 ? "E" : "−" + (-v);
  /* 「記了 6 洞・+5」 */
  const line = e => { const s = e.n ? scoreOf(e.c) : null; return [e.n ? `記了 ${e.n} 洞` : "還沒記", s ? pm(s.over) : ""].filter(Boolean).join("・"); };
  const go = c => { try { const pg = location.pathname.split("/").pop() || "index.html"; sessionStorage.setItem("mi-back-from", pg); } catch (x) {} location.href = "caddie.html#live=" + encodeURIComponent(c); };
  /* 成績 → 場次最上面 */
  const section = host => { try { if (typeof AV !== "undefined" && AV.on()) return []; } catch (e) {} const L = list().filter(e => !done(e.c)); if (!L.length) return []; const box = h("div", "rs-sec td-sec", host);
    /* 和打過的大卡片同一家族（roundmap/card.js），另外有「進行中」、最下面整排白色的「回到球場」 */
    L.forEach(e => { const c = h("div", "td-card rz-hero", box); c.tabIndex = 0; c.setAttribute("role", "link"); const t = RCARD.top(c, e.c, ""), st = h("div", "td-st"); h("i", "", st); st.append("進行中"); t.querySelector(".rz-nm").before(st); const w = h("div", "td-rw", t); if (e.h != null) h("b", "td-ho", w, `第 ${e.h} 洞`); h("span", "td-ln", w, line(e)); h("span", "td-go", c, "回到球場");
      c.addEventListener("click", () => go(e.c)); c.addEventListener("keydown", ev => { if (ev.key === "Enter" || ev.key === " ") { ev.preventDefault(); go(e.c); } }); }); return L.map(e => e.c); };
  /* 只記了桿、還沒有任何一洞成績的那幾場（MYR.bare）：也看得到，點了到桿弟補 */
  const bares = () => { try { return typeof AV !== "undefined" && AV.on() ? [] : MYR.bare().sort((a, b) => a.date < b.date ? 1 : -1); } catch (e) { return []; } };
  const bareEl = (par, b) => { const a = h("a", "rbare rz-li", par), l = h("div", "rz-a", a); a.href = "caddie.html#open=" + encodeURIComponent(b.date + "|" + b.short); h("span", "rname", h("div", "rz-ln", l), b.short); const s = h("div", "rz-sb", l); h("span", "rdate", s, RCARD.dShort(b.date)); h("span", "", s, "還沒有成績"); h("span", "rz-go", a, "桿弟"); return a; };
  return { bares, bareEl, K, start, at, remove, get, list, done, line, holesOf, section, today: todayS };
})();
