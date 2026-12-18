DRAW.about = (sec, host) => {
  const d = sec.data || {}; howCard(host); MIBK.card(host); dbgCard(host); if (!d.name && !d.intro) return; const box = h("div", "ab-box", host); h("h3", "bk-h ab-who", box, "關於作者");
  const unmail = s => { try { return new TextDecoder().decode(Uint8Array.from(atob(s), c => c.charCodeAt(0))).split("").reverse().join(""); } catch (e) { return ""; } };
  const top = h("div", "ab-top", box);
  if (d.photo) { const im = h("img", "ab-photo", top); im.src = d.photo; im.alt = d.name || ""; im.width = 132; im.height = 132; }
  const id = h("div", "ab-id", top), nm = h("div", "ab-name", id, d.name || "");
  if (d.nick) h("span", "ab-nick", nm, "(" + d.nick + ")");
  if (d.suffix) h("span", "ab-suf", nm, d.suffix);
  if (d.title) h("div", "ab-title", id, d.title);
  if (d.intro) h("p", "ab-intro", box, d.intro);
  /* 看作者的高爾夫球資料（使用者 2026-12-18）：作者真實、長期的紀錄當範例；只換成績頁和桿弟「依紀錄」讀的來源，不碰這台裝置自己的資料 */
  if (typeof AV !== "undefined") { const av = h("div", "ab-av", box); if (AV.on()) { const r = h("div", "on", av); h("span", "", r, "正在看作者的高爾夫球資料" + (AV.extent() ? "・" + AV.extent() : "")); const x = h("button", "", r, "回到原來的狀態"); x.type = "button"; x.addEventListener("click", AV.stop); } else AV.button(av, "", "index.html"); }
  if ((d.career || []).length) { h("h3", "ab-h", box, "資歷"); const ul = h("ul", "ab-list", box); d.career.forEach(x => h("li", "", ul, x)); }
  const ct = h("div", "ab-links", box);
  const row = (icon, label, text, href) => { const a = h("a", "ab-link", ct); a.href = href; if (/^https?:/.test(href)) { a.target = "_blank"; a.rel = "noopener"; } h("span", "ab-ic", a, icon); const t = h("span", "ab-lt", a); h("span", "ab-lk", t, label); h("span", "ab-lv", t, text); h("span", "ab-go", a, "›"); };
  const mail = d.m ? unmail(d.m) : "";
  if (mail) row("✉", "Email", mail, "mailto:" + mail);
  if (d.url) row("🔗", "個人網站", d.url.replace(/^https?:\/\//, "").replace(/\/$/, ""), d.url);
  if (d.site_why) { h("h3", "ab-h", box, "這個網站"); h("p", "ab-why", box, d.site_why); }
  if (d.source) { const p = h("p", "ab-src", box), a = h("a", "", p, "原始碼（GitHub）›"); a.href = d.source; a.target = "_blank"; a.rel = "noopener"; }
};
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
