/* 全站同一種詢問的對話框（使用者 2026-12-24：「有出現詢問的地方，風格就是出現對話框、裡面有按鍵」；和影片頁的 .sw-lmodal 同一個樣子，樣式在 style.css 的 .ask-bg）。
   ASK(標題, { sub 一行字, ok 主要的鍵, go 按了做什麼, no 另一顆（預設「取消」）, off 按了另一顆做什麼, del 紅色（刪除類）, info 只有一顆鍵 })：一次只有一張，點外面不關（只抖一下）。回傳關掉它的函式。
   地圖上要看得到那個點的（拖一桿、補一桿、加一桿、拿掉落點）不用這個，用地圖上的小卡片（.cad-msg.ask） */
const ASK = (() => {
  const close = () => document.querySelectorAll(".ask-bg").forEach(e => e.remove());
  const open = (t, o) => { close(); const bg = h("div", "ask-bg", document.body), c = MSG.box(h("div", "ask-card", bg)); c.setAttribute("role", "alertdialog"); c.setAttribute("aria-modal", "true"); h("b", "", c, t); if (o.sub) h("small", o.warn ? "warn" : "", c, o.sub);
    const mk = (cls, w, f) => { const b = h("button", cls, c, w); b.type = "button"; b.addEventListener("click", ev => { ev.stopPropagation(); bg.remove(); if (f) f(); }); return b; }; mk("ask-ok" + (o.del ? " del" : ""), o.ok, o.go); if (!o.info) mk("ask-no", o.no || "取消", o.off);
    bg.addEventListener("click", e => { e.stopPropagation(); if (e.target !== bg) return; c.classList.remove("shake"); void c.offsetWidth; c.classList.add("shake"); }); return () => bg.remove(); };
  open.close = close; open.on = () => !!document.querySelector(".ask-bg"); return open; })();
