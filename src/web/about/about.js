/* 「關於」頁的順序（使用者 2026-12-20）：這個網站能做什麼 › → 我的球袋 › → 資料與備份（最下面一列「換成作者的資料（範例）」）→ 關於作者（只有自我介紹）→ 除錯模式（預設開）。一整疊同一種卡片，間距 --gap-sec */
DRAW.about = (sec, host) => {
  const d = sec.data || {}, st = h("div", "ab-stack", host); howCard(st); bagCard(st); MIBK.card(st); avRow(st.lastElementChild); if (d.name || d.intro) authorCard(st, d); dbgCard(st); };
function authorCard(host, d) { const box = h("div", "ab-box", host); h("h3", "bk-h ab-who", box, "關於作者");
  const unmail = s => { try { return new TextDecoder().decode(Uint8Array.from(atob(s), c => c.charCodeAt(0))).split("").reverse().join(""); } catch (e) { return ""; } };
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
  const mail = d.m ? unmail(d.m) : "";
  if (mail) row("✉", "Email", mail, "mailto:" + mail);
  if (d.url) row("🔗", "個人網站", d.url.replace(/^https?:\/\//, "").replace(/\/$/, ""), d.url);
  if (d.site_why) { h("h3", "ab-h", box, "這個網站"); h("p", "ab-why", box, d.site_why); }
  if (d.source) { const p = h("p", "ab-src", box), a = h("a", "", p, "原始碼（GitHub）›"); a.href = d.source; a.target = "_blank"; a.rel = "noopener"; }
}
/* 資料與備份最下面一列：用作者真實、長期的紀錄當範例（只換讀的來源，自己的資料不動）；已經在用時變成「回到我的資料」。成績一場都沒有的空白頁是主要入口，這裡是之後還想看的人用的 */
function avRow(box) { if (!box || typeof AV === "undefined") return; const r = h("div", "ab-av", box);
  if (AV.on()) { h("div", "ab-avt", r, "正在用作者的資料" + (AV.extent() ? "・" + AV.extent() : "")); const x = h("button", "ab-avb go", r, "回到我的資料"); x.type = "button"; x.addEventListener("click", AV.stop); }
  else { AV.button(r, "ab-avb", "index.html", AV.LABEL_ABOUT); h("div", "ab-avs", r, "你自己的資料都還在，隨時可以換回來"); } }
/* 「我的球袋 ›」（使用者 2026-12-20）：每支桿在不在袋子裡、分類、平常距離；桿弟和統計頁都讀它 */
function bagCard(host) { const a = h("a", "ab-how ab-bag", host); a.href = "bag.html"; h("span", "ab-hic ab-bic", a, "⛳"); const t = h("span", "ab-ht", a); h("b", "", t, "我的球袋"); h("span", "", t, "分類、距離、在不在袋子裡"); h("span", "ab-go", a, "›"); }
/* 「關於」頁的順序（使用者 2026-12-16）：資料與備份 → 除錯模式 → 自我介紹。除錯模式預設打開（mi-swing-debug 不是 "0" 就是開），關掉才存 "0"；紀錄本身在錄影頁記（MILOG） */
function dbgCard(host) { const on = () => { try { return localStorage.getItem("mi-swing-debug") !== "0"; } catch (e) { return true; } };
  const box = h("div", "ab-dbg", host), hd = h("div", "ab-dh", box), t = h("div", "ab-dt", hd); h("h3", "bk-h", t, "除錯模式"); h("span", "ab-dv", t, "版本 v" + (REPORT.ver || "")); const sw = h("button", "ab-sw", hd); sw.type = "button"; sw.setAttribute("role", "switch"); sw.setAttribute("aria-label", "除錯模式"); h("i", "", sw);
  const cp = h("button", "ab-cp", box); cp.type = "button";
  const cnt = () => { cp.textContent = "複製除錯紀錄・" + MILOG.count() + " 行"; };
  const paint = () => { const v = on(); sw.classList.toggle("on", v); sw.setAttribute("aria-checked", v ? "true" : "false"); cp.hidden = !v; if (v) cnt(); };
  sw.addEventListener("click", () => { try { if (on()) localStorage.setItem("mi-swing-debug", "0"); else localStorage.removeItem("mi-swing-debug"); } catch (e) {} MILOG.on(on()); if (on()) MILOG.add("==== 除錯模式打開（關於頁） v" + REPORT.ver + " " + navigator.userAgent); paint(); });
  cp.addEventListener("click", async () => { const txt = ["mi_golf 除錯紀錄", new Date().toISOString(), "v" + REPORT.ver, navigator.userAgent, "", MILOG.text()].join("\n"); let ok = false; try { await navigator.clipboard.writeText(txt); ok = true; } catch (e) { try { const ta = document.createElement("textarea"); ta.value = txt; ta.style.cssText = "position:fixed;left:0;top:0;opacity:0"; document.body.appendChild(ta); ta.select(); ok = document.execCommand("copy"); ta.remove(); } catch (e2) {} } cp.textContent = ok ? "已複製 " + MILOG.count() + " 行" : "複製失敗"; setTimeout(cnt, 2500); });
  paint(); MILOG.ready().then(() => { if (on()) cnt(); }); }
/* 最上面一張「這個網站能做什麼 ›」（使用者 2026-12-16）：給一般球友的使用說明，進 howto.html；沒有 data/about.json 也一樣有 */
function howCard(host) { const a = h("a", "ab-how", host); a.href = "howto.html"; h("img", "ab-hic", a).src = "app/icon-192.png"; const t = h("span", "ab-ht", a); h("b", "", t, "這個網站能做什麼"); h("span", "", t, "錄揮桿、桿弟、成績，一張一張看"); h("span", "ab-go", a, "›"); }
