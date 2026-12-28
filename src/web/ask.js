/* 全站同一種詢問的對話框（使用者 2026-12-24：「有出現詢問的地方，風格就是出現對話框、裡面有按鍵」；和影片頁的 .sw-lmodal 同一個樣子，樣式在 style.css 的 .ask-bg）。
   ASK(標題, { sub 一行字, ok 主要的鍵, go 按了做什麼, no 另一顆（預設「取消」）, off 按了另一顆做什麼, del 紅色（刪除類）, info 只有一顆鍵 })：一次只有一張，點外面不關（只抖一下）。回傳關掉它的函式。
   地圖上要看得到那個點的（拖一桿、補一桿、加一桿、拿掉落點）不用這個，用地圖上的小卡片（.cad-msg.ask） */
/* 會刪掉東西的入口（.delx）：垃圾桶；旁邊的標題已經寫清楚刪哪一個就只放圖示，不然圖示＋字（使用者 2026-12-24：垃圾桶比較漂亮；2026-12-16：只有一顆垃圾桶不知道刪這一段還是這一桿，不敢按）。DELB(按鍵, 字, 圖示) */
const TRASH = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 7h16M10 11v6M14 11v6M6 7l1 13h10l1-13M9 7V4h6v3"/></svg>', RESETI = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12a7 7 0 1 0 2.2-5.1M5 4.5v4h4"/></svg>', DELB = (b, t, i) => { b.innerHTML = i || TRASH; if (t) h("span", "", b, t); b.classList.toggle("ic", !t); return b; };
const ASK = (() => {
  const close = () => document.querySelectorAll(".ask-bg").forEach(e => e.remove());
  const open = (t, o) => { close(); const bg = h("div", "ask-bg", document.body), c = MSG.box(h("div", "ask-card", bg)); c.setAttribute("role", "alertdialog"); c.setAttribute("aria-modal", "true"); h("b", "", c, t); if (o.sub) h("small", o.warn ? "warn" : "", c, o.sub);
    const mk = (cls, w, f) => { const b = h("button", cls, c, w); b.type = "button"; b.addEventListener("click", ev => { ev.stopPropagation(); bg.remove(); if (f) f(); }); return b; }; { const b = mk("ask-ok" + (o.del ? " del" : ""), o.ok, o.go); if (o.del) DELB(b, o.ok, o.ok === "重置" ? RESETI : TRASH); } if (!o.info) mk("ask-no", o.no || "取消", o.off);
    bg.addEventListener("click", e => { e.stopPropagation(); if (e.target !== bg) return; c.classList.remove("shake"); void c.offsetWidth; c.classList.add("shake"); }); return () => bg.remove(); };
  open.close = close; open.on = () => !!document.querySelector(".ask-bg"); return open; })();
/* 連點兩下（使用者 2026-12-27：「確認」點兩下，第二下點到底下的「錄影」「返回」）：面板、對話框的一顆鍵把它關掉（或換成另一張）之後 0.6 秒內，同一個位置附近（48 px）再點，不傳到底下的鍵。
   全部面板共用這一處（桿弟的 .cad-sheet、詢問 .ask-bg、影片的 .sw-lmodal）。隔開的、換了地方的點擊不受影響；同一張面板裡面連點（＋／− 之類）照舊 */
(() => { const PAN = ".cad-sheet,.ask-bg,.sw-lmodal,.oq-bg", sig = p => { const b = p && p.querySelector(".hd b, .ask-card b, .ok b, b"); return b ? b.textContent : ""; }, shown = p => !!(p && p.isConnected && !p.hidden && p.getClientRects().length); let L = null;
  addEventListener("click", e => { if (!e.isTrusted || !e.detail) return; const t = e.timeStamp, p = e.target.closest ? e.target.closest(PAN) : null;
    if (L && t - L.t < 600 && Math.hypot(e.clientX - L.x, e.clientY - L.y) < 48 && (!shown(L.p) || (p && (p !== L.p || sig(p) !== L.s)))) { e.stopImmediatePropagation(); e.preventDefault(); return; }
    L = p ? { t, x: e.clientX, y: e.clientY, p, s: sig(p) } : null; }, true); })();
