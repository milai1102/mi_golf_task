/* 「設定」頁（about.html，原本叫「關於」；使用者 2026-12-26 改版方案一，docs/2026-12/2026-12-26_改版方案一.md）：
   首頁是一疊清單卡：我的球袋、使用說明、分享給球友、回報問題（note.js）｜備份、外觀｜姿勢（試用）、除錯模式、關於作者、版本；有新版時最上面一條黃色的「有新版 v551　更新 ↻」。
   「備份」「關於作者」「資料來源」（授權規定要寫，使用者 2026-12-26：不要直接把文字放在設定頁）是進去的子畫面，同一頁用 #backup、#author、#source 切換：進去時頁籤收起來、右下角是全站的「返回」；瀏覽器的上一頁、重新整理都照網址走。
   外觀、除錯模式點了在原地展開（和我的球袋、使用說明同一種） */
const SXI = { note: '<path d="M4 5h16v11H11l-4.500 4V16H4z"/><path d="M12 8v3.500M12 13.400v.1"/>', spd: '<path d="M4.500 18.500a9 9 0 1 1 15 0"/><path d="M12 13.500l4-4.500"/><circle cx="12" cy="13.500" r="1.200"/>', share: '<path d="M12 15V3.5M7.5 8L12 3.5 16.5 8M6 12H4.5v8.5h15V12H18"/>', src: '<path d="M9 4L3.5 6.500v13.500L9 17.500l6 2.500 5.500-2.500V4L15 6.500z"/><path d="M9 4v13.500M15 6.500V20"/>', bag: '<path d="M8 9h8l-1 12H9z"/><path d="M10 9V3M12.5 9V4M15 9V5M8 13h8"/>', how: '<path d="M4 5h6a2 2 0 0 1 2 2v13a2 2 0 0 0-2-2H4zM20 5h-6a2 2 0 0 0-2 2v13a2 2 0 0 1 2-2h6z"/>', bak: '<path d="M12 4v11M7 10.5l5 5 5-5M5 20h14"/>', sun: '<circle cx="12" cy="12" r="4"/><path d="M12 2.5V5M12 19v2.5M2.5 12H5M19 12h2.5M5.3 5.3l1.8 1.8M16.9 16.9l1.8 1.8M5.3 18.7l1.8-1.8M16.9 7.1l1.8-1.8"/>', pose: '<circle cx="13" cy="4.5" r="2.2"/><path d="M12 8l-3 5 4 2v6M9 13l-3 7M12 8l5 3 3-4"/>', bug: '<rect x="7" y="8" width="10" height="12" rx="5"/><path d="M9 5l1.5 3M15 5l-1.5 3M3 13h4M17 13h4M4 19l3-2M20 19l-3-2"/>', who: '<circle cx="12" cy="8" r="3.8"/><path d="M4.5 20.5c1-4.2 4-6.3 7.5-6.3s6.5 2.1 7.5 6.3"/>', ver: '<path d="M20 12a8 8 0 1 1-2.5-5.8M20 3v4.5h-4.5"/>', card: '<rect x="4.5" y="3" width="15" height="18" rx="2.5"/><path d="M8.5 8h7M8.5 12h7M8.5 16h4"/>' };
const sxGet = k => { try { return localStorage.getItem(k); } catch (e) { return null; } }, sxPut = (k, v) => { try { if (v == null) localStorage.removeItem(k); else localStorage.setItem(k, v); } catch (e) {} };
/* 一列：圖示＋名稱＋右邊的字＋箭頭。tag＝a（有 href）／button／div；go＝"›" 去別的畫面、"⌄" 原地展開、"" 沒有箭頭 */
function sxRow(par, tag, o) { const r = h(tag, "sx-row" + (o.cls ? " " + o.cls : ""), par); if (tag === "button") r.type = "button"; if (o.href) r.href = o.href; const i = h("span", "sx-ic", r); i.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true">' + SXI[o.ic] + "</svg>"; h("b", "", r, o.t); if (o.tag) h("span", "sx-tag", r, o.tag); r.val = h("span", "sx-v", r, o.v || ""); if (o.go) h("i", "sx-go", r, o.go).setAttribute("aria-hidden", "true"); return r; }
function sxSwitch(par, label, on, set) { const sw = h("button", "ab-sw", par); sw.type = "button"; sw.setAttribute("role", "switch"); sw.setAttribute("aria-label", label); h("i", "", sw); const paint = () => { const v = on(); sw.classList.toggle("on", v); sw.setAttribute("aria-checked", v ? "true" : "false"); }; sw.addEventListener("click", e => { e.stopPropagation(); set(!on()); paint(); }); paint(); return sw; }
let sxDraw = null;   /* 現在這一頁怎麼重畫（換子畫面、備份完成、上一頁） */
addEventListener("popstate", () => { if (sxDraw) sxDraw(); }); addEventListener("mi-backup", () => { if (sxDraw && !sxView()) sxDraw(); });
const sxView = () => ({ "#backup": "backup", "#author": "author", "#share": "share", "#source": "source", "#note": REPORT.send ? "note" : "" })[location.hash] || "";
/* 進子畫面＝多一筆瀏覽紀錄；「返回」退回那一筆，直接從網址或重新開 App 進來的（沒有上一筆）就把 # 拿掉 */
const sxIn = v => { history.pushState({ sx: 1 }, "", "#" + v); sxDraw(); }, sxOut = () => { if (history.state && history.state.sx) history.back(); else { history.replaceState(null, "", location.pathname + location.search); sxDraw(); } };
DRAW.about = (sec, host) => { const d = sec.data || {}; let last = null, y0 = 0;
  sxDraw = () => { let v = sxView(); if (v === "author" && !(d.name || d.intro)) v = ""; if (last === "" && v) y0 = scrollY; host.replaceChildren(); if (window.MITABS) MITABS.off(!!v);
    const st = h("div", "ab-stack" + (v ? " sx-sub" : ""), host); if (v === "backup") sxBackup(st); else if (v === "author") authorCard(st, d); else if (v === "source") sourceCard(st); else if (v === "share") shareCard(st); else if (v === "note") noteCard(st); else sxHome(st, d, host);
    if (v) { const b = h("button", "bksq", host); b.type = "button"; h("b", "", b, "‹"); h("span", "", b, "返回"); b.setAttribute("aria-label", "返回設定"); b.addEventListener("click", sxOut); h("div", "bksq-pad", host); }
    if (last !== null && last !== v) scrollTo(0, v ? 0 : y0); last = v; };
  sxDraw(); };
function sxHome(st, d, host) {
  if (typeof MIUPD !== "undefined") MIUPD.on(nv => { if (!st.isConnected || st.querySelector(".sx-upd")) return; const b = h("button", "sx-upd"); b.type = "button"; h("span", "", b, "有新版 v" + nv); h("b", "", b, "更新 ↻"); b.addEventListener("click", () => sxGo(b.lastChild)); st.prepend(b); });
  const c1 = h("div", "sx-card", st), bag = sxRow(c1, "a", { ic: "bag", t: "我的球袋", go: "›", href: "bag.html", cls: "ab-bag" }); sxRow(c1, "a", { ic: "how", t: "使用說明", go: "›", href: "howto.html", cls: "ab-how" }); sxRow(c1, "button", { ic: "share", t: "分享給球友", go: "›", cls: "sx-share" }).addEventListener("click", () => sxIn("share"));
  /* 收件的網址在 data/config.json 的 sendup.url，沒設的網站沒有這一列 */ if (REPORT.send) sxRow(c1, "button", { ic: "note", t: "回報問題", go: "›", cls: "sx-note" }).addEventListener("click", () => sxIn("note"));
  setTimeout(() => { try { bag.val.textContent = MYBAG.count() + " 支"; } catch (e) {} }, 0);   /* 有歷史成績時要算過每支桿，先畫好這一頁再算 */
  const c2 = h("div", "sx-card", st), lt = MIBK.last(); sxRow(c2, "button", { ic: "bak", t: "備份", v: lt ? "上次 " + lt : "還沒備份", go: "›", cls: "sx-bak" }).addEventListener("click", () => sxIn("backup")); sxTheme(c2); sxUnit(c2);
  const c3 = h("div", "sx-card", st); sxPose(c3); sxDebug(c3, d); if (d.name || d.intro) sxRow(c3, "button", { ic: "who", t: "關於作者", go: "›", cls: "sx-who" }).addEventListener("click", () => sxIn("author"));
  sxRow(c3, "button", { ic: "src", t: "資料來源", go: "›", cls: "sx-src" }).addEventListener("click", () => sxIn("source"));
  const vr = sxRow(c3, "button", { ic: "ver", t: "版本", v: "v" + (REPORT.ver || ""), cls: "sx-ver" }); vr.setAttribute("aria-label", "版本 v" + (REPORT.ver || "") + "，點了檢查並重新載入"); vr.addEventListener("click", () => sxGo(vr.val)); }
/* 檢查並重新載入：連得上才換頁，連不上由 MIUPD 寫「現在沒有網路」，字換回來 */
function sxGo(el) { if (typeof MIUPD === "undefined") return; const was = el.textContent; if (was === "檢查中…") return; el.textContent = "檢查中…"; MIUPD.go().then(() => setTimeout(() => { el.textContent = was; }, 1500)); }
/* 外觀：一般（mi-theme，自動＝不存）、桿弟（mi-theme-cad，沒設過＝淺色，自動要存 "auto"）。一般的馬上換；桿弟下次打開生效（開頁時 page_head.html 讀）。平板頁首另有深淺色鍵，那裡的字要跟著換，所以重新載入（#theme＝展開著） */
function sxTheme(card) { const M = [["", "自動"], ["light", "淺色"], ["dark", "深色"]], gen = () => { const v = sxGet("mi-theme"); return v === "light" || v === "dark" ? v : ""; }, cad = () => { const v = sxGet("mi-theme-cad") || "light"; return v === "light" || v === "dark" ? v : ""; }, nm = k => M.find(m => m[0] === k)[1];
  const w = h("div", "sx-fold", card), r = sxRow(w, "button", { ic: "sun", t: "外觀", v: nm(gen()), go: "›", cls: "sx-theme" }), p = h("div", "sx-more", w);
  const seg = (t, cur, set) => { const l = h("div", "sx-opt", p); h("span", "", l, t); const g = h("div", "sx-seg", l); g.setAttribute("role", "radiogroup"); g.setAttribute("aria-label", t + "的深淺色"); const bs = M.map(([k, x]) => { const b = h("button", "", g, x); b.type = "button"; b.setAttribute("role", "radio"); b.addEventListener("click", () => { set(k); paint(); }); return [k, b]; }); const paint = () => { bs.forEach(([k, b]) => { b.classList.toggle("on", k === cur()); b.setAttribute("aria-checked", k === cur() ? "true" : "false"); }); r.val.textContent = nm(gen()); }; paint(); };
  seg("一般", gen, k => { sxPut("mi-theme", k || null); if (!MOB) { history.replaceState(null, "", "#theme"); location.reload(); return; } if (k) document.documentElement.dataset.theme = k; else delete document.documentElement.dataset.theme; }); seg("桿弟", cad, k => sxPut("mi-theme-cad", k || "auto"));
  const open = v => { p.hidden = !v; w.classList.toggle("open", v); r.setAttribute("aria-expanded", v ? "true" : "false"); }; open(location.hash === "#theme"); r.addEventListener("click", () => open(p.hidden)); }
/* 球速、起飛角（使用者 2026-12-31）：平常不寫，影片上只有「約 N 碼」；想看的自己選單位打開。存 mi-spd，關＝不存 */
function sxUnit(card) { const r = sxRow(card, "div", { ic: "spd", t: "球速", cls: "sx-unit" }), g = h("div", "sx-seg", r), M = [["", "關"], ["m/s", "m/s"], ["mph", "mph"]], cur = () => { const v = sxGet("mi-spd"); return v === "m/s" || v === "mph" ? v : ""; }; g.setAttribute("role", "radiogroup"); g.setAttribute("aria-label", "影片上寫球速和起飛角"); const bs = M.map(([k, t]) => { const b = h("button", "", g, t); b.type = "button"; b.setAttribute("role", "radio"); b.addEventListener("click", () => { sxPut("mi-spd", k || null); paint(); }); return [k, b]; }), paint = () => bs.forEach(([k, b]) => { const v = k === cur(); b.classList.toggle("on", v); b.setAttribute("aria-checked", v ? "true" : "false"); }); paint(); }
/* 姿勢（試用）：回看影片時右下角多一顆「姿勢」（swing/pose.js），還沒成熟，預設關（使用者 2026-12-24 原名「實驗室」） */
function sxPose(card) { const w = h("div", "sx-fold ab-lab", card), r = sxRow(w, "div", { ic: "pose", t: "姿勢", tag: "試用" }), sw = sxSwitch(r, "姿勢分析（試用）", () => sxGet("mi-lab-pose") === "1", v => sxPut("mi-lab-pose", v ? "1" : null)); r.addEventListener("click", () => sw.click()); }
/* 分享給球友（使用者 2026-12-27：在球場要給人家網址，找了好久）：QR code 讓對方直接掃；下面傳出去（手機的分享選單）、複製網址。網址是這個網站自己的首頁，別人架的網站就是他的；QR 在瀏覽器裡算（pc/qr.js，電腦版那一頁同一份），沒有網路也看得到 */
function shareCard(host) { const here = new URL(location.href), u = /\/reports\/[^/]*$/.test(here.pathname) ? new URL("../", here) : new URL("index.html", here); u.hash = ""; u.search = ""; const L = u.href;
  h("h2", "sx-h", host, "分享給球友"); const box = h("div", "ab-box sx-shb", host), q = h("div", "sx-qr", box); q.innerHTML = QR.svg(L); q.setAttribute("role", "img"); q.setAttribute("aria-label", "這個網站的 QR code"); h("div", "sx-url", box, L.replace(/^https?:\/\//, "").replace(/\/$/, ""));
  const cp = h("button", "sx-shk", null, "複製網址"); cp.type = "button"; if (navigator.share) { const s = h("button", "sx-shk on", box, "傳給球友"); s.type = "button"; s.addEventListener("click", () => { navigator.share({ title: document.title, url: L }).catch(() => {}); }); } box.append(cp);
  cp.addEventListener("click", async () => { let ok = false; try { await navigator.clipboard.writeText(L); ok = true; } catch (e) { const t = h("textarea", "", box); t.value = L; t.select(); try { ok = document.execCommand("copy"); } catch (e2) {} t.remove(); } cp.textContent = ok ? "已複製" : "複製不了，請用掃的"; setTimeout(() => { cp.textContent = "複製網址"; }, 2000); }); }
/* 地圖資料的出處（OpenStreetMap 的授權 ODbL 規定要寫；每一個架起來的網站都要有，不看 data/about.json） */
function sourceCard(host) { h("h2", "sx-h", host, "資料來源"); const box = h("div", "ab-box sx-srcb", host); const row = (t, v, href) => { const d = h("div", "", box); h("b", "", d, t); if (href) { const a = h("a", "", d, v); a.href = href; a.target = "_blank"; a.rel = "noopener"; } else h("span", "", d, v); return d; };
  row("球場資料（部分）", "© OpenStreetMap contributors", "https://www.openstreetmap.org/copyright").append(h("span", "", null, "授權：ODbL")); row("空拍圖", "內政部國土測繪中心"); }
/* 備份：匯出、匯入（backup.js 的 MIBK.card）；下面一列用作者真實、長期的紀錄當範例（只換讀的來源，自己的資料不動），已經在用時變成「回到我的資料」 */
function sxBackup(st) { h("h2", "sx-h", st, "備份"); MIBK.card(st); if (typeof AV === "undefined") return; const c = h("div", "sx-card ab-av", st), on = AV.on(), r = sxRow(c, "button", { ic: "card", t: on ? "回到我的資料" : AV.LABEL, go: "›", cls: "ab-avb" }); r.addEventListener("click", () => on ? AV.stop() : AV.start(r, "index.html")); MSG(h("div", "ab-avs", c), on ? "正在用作者的資料" + (AV.extent() ? "・" + AV.extent() : "") : "你自己的資料都還在，隨時可以換回來"); }
/* 作者的 email：網頁原始碼裡不放明文，用的時候才解開（src/report/about.py 編碼）；沒有 about.json、裡面沒寫 email 就是空字串 */
const abMail = d => { if (!d || !d.m) return ""; try { return new TextDecoder().decode(Uint8Array.from(atob(d.m), c => c.charCodeAt(0))).split("").reverse().join(""); } catch (e) { return ""; } };
function authorCard(host, d) { h("h2", "sx-h", host, "關於作者"); const box = h("div", "ab-box", host);
  const top = h("div", "ab-top", box);
  if (d.photo) { const im = h("img", "ab-photo", top); im.src = d.photo; im.alt = d.name || ""; im.width = 132; im.height = 132; }
  const id = h("div", "ab-id", top), nm = h("div", "ab-name", id, d.name || "");
  if (d.nick) h("span", "ab-nick", nm, "(" + d.nick + ")");
  if (d.suffix) h("span", "ab-suf", nm, d.suffix);
  if (d.title) h("div", "ab-title", id, d.title);
  if (d.intro) h("p", "ab-intro", box, d.intro);
  if ((d.career || []).length) { h("h3", "ab-h", box, "資歷"); const ul = h("ul", "ab-list", box); d.career.forEach(x => h("li", "", ul, x)); }
  const ct = h("div", "ab-links", box);
  const row = (icon, label, text, href) => { const a = h("a", "ab-link", ct); a.href = href; if (/^https?:/.test(href)) { a.target = "_blank"; a.rel = "noopener"; } h("span", "ab-ic", a, icon); const t = h("span", "ab-lt", a); h("span", "ab-lk", t, label); h("span", "ab-lv", t, text); h("span", "ab-go", a, "›"); };
  const mail = abMail(d);
  if (mail) row("✉", "意見、問題寄給我", mail, "mailto:" + mail);
  if (d.url) row("🔗", "個人網站", d.url.replace(/^https?:\/\//, "").replace(/\/$/, ""), d.url);
  if (d.source) row("💻", "原始碼（GitHub）", d.source.replace(/^https?:\/\/(www\.)?github\.com\//, "").replace(/\/$/, ""), d.source);
  if (d.site_why) { h("h3", "ab-h", box, "這個網站"); h("p", "ab-why", box, d.site_why); }
}
/* 除錯模式：預設打開（mi-swing-debug 不是 "0" 就是開），關掉才存 "0"；開關在右邊，開著時點這一列展開「複製除錯紀錄・N 行」；紀錄本身在錄影頁記（MILOG） */
function sxDebug(card, d) { const on = () => { try { return localStorage.getItem("mi-swing-debug") !== "0"; } catch (e) { return true; } };
  const box = h("div", "sx-fold ab-dbg", card), rw = sxRow(box, "div", { ic: "bug", t: "除錯模式", go: "›" }), more = h("div", "sx-more", box), cp = h("button", "ab-cp", more); cp.type = "button"; let op = false;
  const fold = v => { op = v && on(); more.hidden = !op; box.classList.toggle("open", op); rw.setAttribute("aria-expanded", op ? "true" : "false"); };
  /* 意見只收 email（使用者 2026-12-22）：紀錄不會自動送出，要使用者自己寄。複製好了才出現一行字和「寄信」（mailto 只帶主旨和空白的內文，紀錄有一萬行，要自己貼上）；沒有作者 email 的網站只寫「已複製」 */
  const mail = abMail(d), sd = MSG(h("div", "ab-dn ok", more)), nt = MSG(h("div", "ab-dn", more), "紀錄不會自動送出；「只有揮桿」的影片裡有一份"), ml = h("a", "ab-cp ab-ml", null, "寄信"); sd.hidden = true; if (mail) ml.href = "mailto:" + mail + "?subject=" + encodeURIComponent(REPORT.title + " v" + (REPORT.ver || "") + " 除錯紀錄") + "&body=" + encodeURIComponent("\n\n"); sd.after(ml); ml.hidden = true;
  /* 傳給作者（使用者 2026-12-30：放在不顯眼的地方）：開到影片頁的 #send（swing/send.js）；data/config.json 沒設 sendup 就沒有 */ let up = null; if (REPORT.send) { up = h("a", "ab-cp ab-up", more, "傳揮桿影片給作者"); up.href = "swing.html#send"; }
  const cnt = () => { cp.textContent = "複製除錯紀錄・" + MILOG.count() + " 行" + (MILOG.full() ? "" : "（最近的）"); };
  const paint = () => { const v = on(); box.classList.toggle("off", !v); cp.hidden = nt.hidden = !v; if (up) up.hidden = !v; if (!v) sd.hidden = ml.hidden = true; if (v) cnt(); };
  sxSwitch(rw, "除錯模式", on, v => { sxPut("mi-swing-debug", v ? null : "0"); MILOG.on(on()); if (on()) MILOG.add("==== 除錯模式打開（設定頁） v" + REPORT.ver + " " + navigator.userAgent); paint(); fold(v); });
  rw.setAttribute("role", "button"); rw.tabIndex = 0; rw.addEventListener("click", () => { if (on()) fold(!op); }); rw.addEventListener("keydown", e => { if (e.target === rw && (e.key === "Enter" || e.key === " ")) { e.preventDefault(); rw.click(); } });
  /* 裝置狀況（空間、錄影檔、資料庫能不能用）打開這一頁就先檢查好（MIDIAG），按下去馬上寫剪貼簿；還沒好就用 ClipboardItem 等它（iPhone 不能先等再寫） */ MIDIAG.refresh();
  cp.addEventListener("click", async () => { let ok = false; if (!MIDIAG.lines() && window.ClipboardItem) { try { await navigator.clipboard.write([new ClipboardItem({ "text/plain": MIDIAG.refresh().then(() => new Blob([MILOG.report()], { type: "text/plain" })) })]); ok = true; } catch (e) {} } const txt = MILOG.report(); if (!ok) try { await navigator.clipboard.writeText(txt); ok = true; } catch (e) { try { const ta = document.createElement("textarea"); ta.value = txt; ta.style.cssText = "position:fixed;left:0;top:0;opacity:0"; document.body.appendChild(ta); ta.select(); ok = document.execCommand("copy"); ta.remove(); } catch (e2) {} } sd.hidden = false; sd.textContent = ok ? (mail ? "已複製，貼到 email 寄給開發者" : "已複製") : "複製失敗，再按一次"; ml.hidden = !(ok && mail); });
  paint(); fold(false); MILOG.ready().then(() => { if (on()) cnt(); }); [3000, 9000, 16000].forEach(ms => setTimeout(() => { if (on()) cnt(); }, ms)); }
