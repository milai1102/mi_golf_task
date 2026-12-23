/* 桿弟的入口：四顆大鍵（使用者 2026-12-23：直接點「桿弟」會停在上次操作的球場很奇怪；「和影片的頁面一樣，留幾顆大的按鍵」）。
   每天第一次點桿弟是這四顆，之後停在最後看的那一頁（mi-caddie-last＝{ day, at: "home"｜"map", t, v }，模式在 mi-caddie-mode、球場和洞在 mi-caddie）；地圖左上角的模式鍵回到這裡。
   蓋在地圖上面（地圖照樣畫著，尺寸才量得到），不另開一頁；四顆鍵做的事在 caddie.js（startLive、openMode）。 */
const RHOME = (() => {
  const LK = "mi-caddie-last", h = (t, c, p, x) => { const e = document.createElement(t); if (c) e.className = c; if (x != null) e.textContent = x; if (p) p.appendChild(e); return e; };
  const S = p => '<svg viewBox="0 0 24 24" width="30" height="30" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' + p + "</svg>";
  const ICO = { live: S('<path d="M6 21V3l11 4.5L6 12"/><path d="M3 21h8"/>'), view: S('<path d="M5 20c5 0 3-7 8-7s4-6 6-9"/><circle cx="5" cy="20" r="1.6"/><path d="M16 4h4v4"/>'), add: S('<rect x="4" y="5" width="16" height="16" rx="2.5"/><path d="M4 10h16M9 3v4M15 3v4M12 13v5M9.5 15.5h5"/>'), past: S('<path d="M4 6h16M4 12h16M4 18h10"/>') };
  /* 停在最後那一頁只在「還在用」的時候：3 小時沒打開桿弟、或更新到新的一版，就回到四顆大鍵（使用者 2026-12-23）。t＝最後一次用的時間、v＝那時候的版號；切去錄影、鎖螢幕、App 被關掉沒超過 3 小時的照樣停在原地 */
  const IDLE = 3 * 3600e3, VER = () => { try { return String(REPORT.ver || ""); } catch (e) { return ""; } }, rd = () => { try { return JSON.parse(localStorage.getItem(LK) || "null"); } catch (e) { return null; } };
  const stale = o => !!o && (o.v !== VER() || !(Date.now() - (o.t || 0) < IDLE));
  const last = day => { const o = rd(); return o && o.day === day ? (stale(o) ? "home" : o.at) : null; };
  const mark = (day, at) => { try { localStorage.setItem(LK, JSON.stringify({ day, at, t: Date.now(), v: VER() })); } catch (e) {} };
  /* 還在用：記下時間（最多半分鐘寫一次）；放著超過 3 小時才回來的回傳 true，由 caddie.js 打開四顆大鍵 */
  let tw = 0; const touch = day => { const n = Date.now(), o = rd(); if (n - tw < 30000 || !o || o.day !== day) return; tw = n; mark(day, o.at); }, idle = day => { const o = rd(); return !!o && o.day === day && o.at === "map" && !(Date.now() - (o.t || 0) < IDLE); };
  /* o：{ host, day, run(k), del(c), change(), canAdd } */
  const make = o => { const el = h("div", "cad-home", null); let on = false;
    let note = ""; const draw = () => { el.replaceChildren(); if (note) MSG(h("div", "ch-note", el), note); const L = typeof RTODAY !== "undefined" ? RTODAY.list() : [], T = L.find(e => e.now) || L[0], col = h("div", "ch-col", el);
      const big = (k, t, s) => { const b = h("button", "lbig ch-" + k + (k === "live" ? " go" : " go2"), col); b.type = "button"; b.dataset.k = k; const i = h("span", "lbico", b); i.innerHTML = ICO[k]; const x = h("span", "lbtx", b); h("b", "", x, t); h("small", "", x, s); b.addEventListener("click", () => o.run(k)); return b; };
      big("live", "上場記錄", T ? `回到 ${T.c}${T.h != null ? "　第 " + T.h + " 洞" : ""}` : "今天打球，邊打邊記"); big("view", "規劃球場", "先看怎麼打"); if (o.canAdd()) big("add", "補登成績", "忘了記的，事後補"); big("past", "過去比賽", "看每一桿、修改");
      if (T) { const f = h("div", "ch-td", el); L.forEach(e => { const r = h("div", "ch-tr", f), ask = () => { r.replaceChildren(); r.classList.add("ask"); const q = MSG.box(h("div", "ch-q", r)); h("b", "", q, `刪除今天的${e.c}？`); h("span", "", q, e.n ? `已經記了 ${e.n} 洞，刪了就沒有了` : "還沒記任何一桿"); const y = h("button", "ch-yes", r, "刪除"), n = h("button", "ch-no", r, "取消"); y.type = n.type = "button"; n.addEventListener("click", draw); y.addEventListener("click", () => { o.del(e.c); draw(); }); };
          h("span", "ch-tn", r, `今天 ${e.c}`); if (e === T) { const c = h("button", "ch-no", r, "換球場"); c.type = "button"; c.addEventListener("click", () => o.change()); } const d = h("button", "ch-del", r, "刪除"); d.type = "button"; d.setAttribute("aria-label", `刪除今天的 ${e.c}`); d.addEventListener("click", ask); }); } };
    const show = t => { note = t || ""; draw(); on = true; if (el.parentNode !== o.host) o.host.appendChild(el); document.documentElement.classList.add("cad-athome"); mark(o.day, "home"); try { scrollTo(0, 0); } catch (e) {} };
    const hide = () => { mark(o.day, "map"); if (!on) return; on = false; el.remove(); document.documentElement.classList.remove("cad-athome"); };
    return { show, hide, draw, on: () => on }; };
  return { make, last, mark, touch, idle };
})();
