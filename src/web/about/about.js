/* 「關於」頁的順序（使用者 2026-12-20）：使用說明 › → 我的球袋 › → 資料與備份（最下面一列「換成作者的資料（範例）」）→ 關於作者（只有自我介紹）→ 除錯模式（預設開）。一整疊同一種卡片，間距 --gap-sec */
DRAW.about = (sec, host) => {
  const d = sec.data || {}, st = h("div", "ab-stack", host); howCard(st); bagCard(st); MIBK.card(st); avRow(st.lastElementChild); if (d.name || d.intro) authorCard(st, d); labCard(st); dbgCard(st, d); mapCredit(host); };
/* 地圖資料的出處（OpenStreetMap 的授權 ODbL 規定要寫；每一個架起來的網站都要有，不看 data/about.json） */
function mapCredit(host) { const p = h("div", "ab-map", host), a1 = h("span", "", p, "球場資料部分取自 "), a = h("a", "", a1, "© OpenStreetMap contributors"); a.href = "https://www.openstreetmap.org/copyright"; a.target = "_blank"; a.rel = "noopener"; a1.append("（ODbL）"); h("span", "", p, "空拍：內政部國土測繪中心"); }
/* 作者的 email：網頁原始碼裡不放明文，用的時候才解開（src/report/about.py 編碼）；沒有 about.json、裡面沒寫 email 就是空字串 */
const abMail = d => { if (!d || !d.m) return ""; try { return new TextDecoder().decode(Uint8Array.from(atob(d.m), c => c.charCodeAt(0))).split("").reverse().join(""); } catch (e) { return ""; } };
function authorCard(host, d) { const box = h("div", "ab-box", host); h("h3", "bk-h ab-who", box, "關於作者");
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
/* 資料與備份最下面一列：用作者真實、長期的紀錄當範例（只換讀的來源，自己的資料不動）；已經在用時變成「回到我的資料」。成績一場都沒有的空白頁是主要入口，這裡是之後還想看的人用的 */
function avRow(box) { if (!box || typeof AV === "undefined") return; const r = h("div", "ab-av", box);
  if (AV.on()) { h("div", "ab-avt", r, "正在用作者的資料" + (AV.extent() ? "・" + AV.extent() : "")); const x = h("button", "ab-avb go", r, "回到我的資料"); x.type = "button"; x.addEventListener("click", AV.stop); }
  else { AV.button(r, "ab-avb", "index.html", AV.LABEL_ABOUT); MSG(h("div", "ab-avs", r), "你自己的資料都還在，隨時可以換回來"); } }
/* 「我的球袋 ›」（使用者 2026-12-20）：每支桿在不在袋子裡、分類、平常距離；桿弟和統計頁都讀它 */
/* 「使用說明」「我的球袋」：和桿弟、影片的入口同一種大鍵 .lbig（使用者 2026-12-23：別頁最上面那顆是塗滿的綠色，這裡不是，操作上會誤會） */
const ABIG = { how: '<path d="M4 5.5A2.5 2.5 0 0 1 6.5 3H12v16H6.5A2.5 2.5 0 0 0 4 21.5z"/><path d="M20 5.5A2.5 2.5 0 0 0 17.5 3H12v16h5.5a2.5 2.5 0 0 1 2.5 2.5z"/>', bag: '<path d="M7.5 9h9l-1 12h-7z"/><path d="M6.5 9h11M9.5 9V3.5M12 9V2.5M14.5 9V4.5M8 3.5h1.5M12 2.5h2M9 14.5h6"/>' };
function bigCard(host, k, href, t, s, go) { const a = h("a", "lbig ab-how ab-" + k + (go ? " go" : " go2"), host); a.href = href; const i = h("span", "lbico", a); i.innerHTML = '<svg viewBox="0 0 24 24" width="30" height="30" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' + ABIG[k] + "</svg>"; const x = h("span", "lbtx", a); h("b", "", x, t); h("small", "", x, s); return a; }
function bagCard(host) { bigCard(host, "bag", "bag.html", "我的球袋", "分類、距離、在不在袋子裡"); }
/* 「實驗室」（使用者 2026-12-24）：還沒成熟的功能收在這裡，一個開關、預設關；開了回看影片時右下角多「骨架、分析、頻閃」。和除錯模式同一種卡片，排在它上面 */
function labCard(host) { const K = "mi-lab-pose", on = () => { try { return localStorage.getItem(K) === "1"; } catch (e) { return false; } };
  const box = h("div", "ab-dbg ab-lab", host); h("h3", "bk-h", box, "實驗室"); const hd = h("div", "ab-dh", box); h("span", "ab-ln", hd, "揮桿姿勢分析"); const sw = h("button", "ab-sw", hd); sw.type = "button"; sw.setAttribute("role", "switch"); sw.setAttribute("aria-label", "揮桿姿勢分析"); h("i", "", sw);
  const paint = () => { sw.classList.toggle("on", on()); sw.setAttribute("aria-checked", on() ? "true" : "false"); }; sw.addEventListener("click", () => { try { if (on()) localStorage.removeItem(K); else localStorage.setItem(K, "1"); } catch (e) {} paint(); }); paint(); }
/* 「關於」頁的順序（使用者 2026-12-16）：資料與備份 → 除錯模式 → 自我介紹。除錯模式預設打開（mi-swing-debug 不是 "0" 就是開），關掉才存 "0"；紀錄本身在錄影頁記（MILOG） */
function dbgCard(host, d) { const on = () => { try { return localStorage.getItem("mi-swing-debug") !== "0"; } catch (e) { return true; } };
  const box = h("div", "ab-dbg", host), hd = h("div", "ab-dh", box), t = h("div", "ab-dt", hd); h("h3", "bk-h", t, "除錯模式"); h("span", "ab-dv", t, "版本 v" + (REPORT.ver || "")); const sw = h("button", "ab-sw", hd); sw.type = "button"; sw.setAttribute("role", "switch"); sw.setAttribute("aria-label", "除錯模式"); h("i", "", sw);
  const cp = h("button", "ab-cp", box); cp.type = "button";
  /* 意見只收 email（使用者 2026-12-22）：紀錄不會自動送出，要使用者自己寄。複製好了才出現一行字和「寄信」（mailto 只帶主旨和空白的內文，紀錄有一萬行，要自己貼上）；沒有作者 email 的網站只寫「已複製」 */
  const mail = abMail(d), sd = MSG(h("div", "ab-dn ok", box)), nt = MSG(h("div", "ab-dn", box), "紀錄不會自動送出；存出去的影片裡有一份"), ml = h("a", "ab-cp ab-ml", null, "寄信"); sd.hidden = true; if (mail) ml.href = "mailto:" + mail + "?subject=" + encodeURIComponent(REPORT.title + " v" + (REPORT.ver || "") + " 除錯紀錄") + "&body=" + encodeURIComponent("\n\n"); sd.after(ml); ml.hidden = true;
  const cnt = () => { cp.textContent = "複製除錯紀錄・" + MILOG.count() + " 行" + (MILOG.full() ? "" : "（最近的）"); };
  const paint = () => { const v = on(); sw.classList.toggle("on", v); sw.setAttribute("aria-checked", v ? "true" : "false"); cp.hidden = nt.hidden = !v; if (!v) sd.hidden = ml.hidden = true; if (v) cnt(); };
  sw.addEventListener("click", () => { try { if (on()) localStorage.setItem("mi-swing-debug", "0"); else localStorage.removeItem("mi-swing-debug"); } catch (e) {} MILOG.on(on()); if (on()) MILOG.add("==== 除錯模式打開（關於頁） v" + REPORT.ver + " " + navigator.userAgent); paint(); });
  /* 裝置狀況（空間、錄影檔、資料庫能不能用）打開這一頁就先檢查好（MIDIAG），按下去馬上寫剪貼簿；還沒好就用 ClipboardItem 等它（iPhone 不能先等再寫） */ MIDIAG.refresh();
  cp.addEventListener("click", async () => { let ok = false; if (!MIDIAG.lines() && window.ClipboardItem) { try { await navigator.clipboard.write([new ClipboardItem({ "text/plain": MIDIAG.refresh().then(() => new Blob([MILOG.report()], { type: "text/plain" })) })]); ok = true; } catch (e) {} } const txt = MILOG.report(); if (!ok) try { await navigator.clipboard.writeText(txt); ok = true; } catch (e) { try { const ta = document.createElement("textarea"); ta.value = txt; ta.style.cssText = "position:fixed;left:0;top:0;opacity:0"; document.body.appendChild(ta); ta.select(); ok = document.execCommand("copy"); ta.remove(); } catch (e2) {} } sd.hidden = false; sd.textContent = ok ? (mail ? "已複製，貼到 email 寄給開發者" : "已複製") : "複製失敗，再按一次"; ml.hidden = !(ok && mail); });
  paint(); MILOG.ready().then(() => { if (on()) cnt(); }); [3000, 9000, 16000].forEach(ms => setTimeout(() => { if (on()) cnt(); }, ms)); }
/* 最上面一張「使用說明 ›」（使用者 2026-12-16）：給一般球友的使用說明，進 howto.html；沒有 data/about.json 也一樣有 */
function howCard(host) { bigCard(host, "how", "howto.html", "使用說明", "錄揮桿、桿弟、成績，一張一張看", true); }
