document.getElementById("meta").textContent = REPORT.meta;
{ const M = [["", "◐", "自動"], ["light", "☀", "淺色"], ["dark", "☾", "深色"]], k0 = Math.max(0, M.findIndex(m => m[0] === THEME)), b = h("button", "thb", document.getElementById("thm")); b.type = "button"; b.title = "深淺色：" + M[k0][2] + "（點一下換）"; { const ic = h("span", "ic", b); ic.innerHTML = ({ "◐": '<svg viewBox="0 0 20 20" width="18" height="18"><circle cx="10" cy="10" r="7.5" fill="none" stroke="currentColor" stroke-width="2"/><path d="M10 2.5a7.5 7.5 0 0 1 0 15z" fill="currentColor"/></svg>', "☀": '<svg viewBox="0 0 20 20" width="18" height="18"><circle cx="10" cy="10" r="4" fill="currentColor"/><g stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M10 1.5v2M10 16.5v2M1.5 10h2M16.5 10h2M4 4l1.4 1.4M14.6 14.6L16 16M4 16l1.4-1.4M14.6 5.4L16 4"/></g></svg>', "☾": '<svg viewBox="0 0 20 20" width="18" height="18"><path d="M16 12.6A7 7 0 0 1 7.4 4a7 7 0 1 0 8.6 8.6z" fill="currentColor"/></svg>' })[M[k0][1]]; } h("span", "tx", b, M[k0][2]); b.addEventListener("click", () => { const k = M[(k0 + 1) % 3][0]; try { if (k) localStorage.setItem("mi-theme", k); else localStorage.removeItem("mi-theme"); } catch (e) {} location.reload(); }); }
{ const t1 = document.getElementById("h1"); t1.textContent = REPORT.title; { const ic = document.createElement("img"); ic.className = "logo"; ic.src = "app/icon-192.png"; ic.alt = ""; t1.prepend(ic); } if (REPORT.ver) { const vb = h("button", "ver", t1, "v" + REPORT.ver + " ↻"); vb.type = "button"; vb.title = "重新載入"; vb.addEventListener("click", () => { vb.textContent = "更新中…"; location.replace(location.pathname + "?r=" + Date.now() + location.hash); }); const chk = () => { if (document.hidden || !/^https?:/.test(location.protocol)) return; fetch(location.pathname + "?r=" + Date.now(), { cache: "no-store" }).then(r => r.ok ? r.text() : "").then(t => { const m = /"ver": "(\d+)"/.exec(t); if (m && +m[1] > +REPORT.ver) { vb.textContent = "有新版 v" + m[1] + " ↻"; vb.classList.add("new"); } }).catch(() => {}); }; setTimeout(chk, 4000); document.addEventListener("visibilitychange", chk); } } document.title = REPORT.title;
(REPORT.tabs || []).filter(t => t[2] !== "m" || matchMedia("(max-width:640px)").matches || t[0] === REPORT.page).forEach(([href, label]) => { const a = h("a", href === (REPORT.tab || REPORT.page) ? "on" : "", document.getElementById("ptabs"), label); a.href = href; });
if (matchMedia("(max-width:640px)").matches && (REPORT.tabs || []).length) { const B = document.body, nv = document.getElementById("ptabs"), gp = document.createElement("div"); gp.className = "tabgrip"; B.append(gp); B.prepend(nv); { const hd = document.querySelector(".wrap > header"); if (hd) nv.prepend(hd); } B.classList.add("tabs-top"); const th = () => B.style.setProperty("--tabh", nv.offsetHeight + "px"); th(); addEventListener("resize", th); }   /* 手機：頁籤固定在每一頁最上面，不收起來（使用者 2026-11-28） */
{ const a = document.getElementById("link"); if (REPORT.link) { a.textContent = REPORT.link[1]; a.href = REPORT.link[0]; } else a.parentNode.style.display = "none"; }
const main = document.getElementById("main"), nav = document.getElementById("nav");
function render() {
  main.replaceChildren(); nav.replaceChildren();
  nav.style.display = REPORT.sections.length > 1 ? "" : "none";
  for (const sec of REPORT.sections) {
    if (REPORT.sections.length > 1) { const a = h("a", "", nav, sec.short || sec.title); a.href = "#" + sec.id; }
    const s = h("section", sec.kind === "roundlist" || sec.kind === "caddie" || sec.kind === "swing" || sec.kind === "about" ? "solo" : "", main); s.id = sec.id;
    h("h2", "", s, sec.title);
    const host = h("div", "chart", s);
    if (!DRAW[sec.kind]) { host.textContent = "場次還不夠，這一頁的統計算不出來。多打幾場再回來看。"; } else { try { DRAW[sec.kind](sec, host); } catch (e) { host.textContent = sec.kind === "caddie" ? "桿弟需要更多場次的擊球紀錄才能給建議（大約 5 場以上）。" : "這張圖畫不出來（資料不足）"; console.error(sec.id, e); } }
    if (host.classList.contains("scroll")) { const hint = h("div", "hint", null, "↔ 可左右滑動"); host.before(hint); }
    if (sec.kind === "caddie" || sec.kind === "swing" || sec.kind === "about") continue;
    const det = h("details", "", s); h("summary", "", det, sec.table.head.length ? "數字表與計算方式" : "說明"); h("p", "note", det, sec.note);
    const t = h("table", "", det), hr = h("tr", "", t);
    sec.table.head.forEach(label => h("th", "", hr, label));
    sec.table.rows.forEach(r => { const tr = h("tr", "", t); r.forEach(v => h("td", "", tr, v)); });
  }
}
render();
let rt, lastW = innerWidth;   // 手機捲動時網址列收合也會觸發 resize，只有寬度真的變了才重畫
addEventListener("resize", () => { if (innerWidth === lastW || document.querySelector(".sw-wrap")) return; lastW = innerWidth; clearTimeout(rt); rt = setTimeout(render, 150); });
