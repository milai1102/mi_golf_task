/* 手機的版面一律照手機排，再整頁等比放大、縮小填滿畫面——按鍵、字、表格、地圖同一個比例。做法是改 viewport 的寬，版面和量測都不用另外處理。兩種情形：
   ① 小台的手機（螢幕高不到 740：iPhone SE 這一類）照大手機的寬排，縮進螢幕（使用者 2026-12-26：「等比縮小，而不是都去讓圖縮小」）。看的是整個螢幕、不是瀏覽器現在露出多少，所以大手機用 Safari 開不會變小。
   ② 手機的畫面變寬（投到電腦上看、視窗拉寬）：不換成電腦版，照 430～640 寬排、放大（使用者 2026-12-31：四顆頁籤不見；docs/2026-12/2026-12-31_頁籤不見.md）。畫面大小變了由 viewfix.js 再叫一次 MIFIT()。平板、電腦不動。真的橫放（又寬又矮）不處理，style.css 蓋「請轉回直的」。
   iPhone 點輸入框會自己放大：上限設成同一個倍率就不會。自動測試照原本的寬度，localStorage.__fit = "1" 才做（tests/smallfit.py、tests/viewfix.py） */
(function () { try { if (navigator.webdriver && localStorage.__fit !== "1") return; if (!("ontouchstart" in window) || !(Math.min(screen.width, screen.height) < 500 || /iPhone|iPod/.test(navigator.userAgent))) return;
  var m = document.querySelector("meta[name=viewport]"), C0 = m.getAttribute("content"), ios = !!(window.CSS && CSS.supports && CSS.supports("-webkit-touch-callout", "none")), D = document.documentElement;
  window.MIFIT = function () { var v = window.visualViewport, w = v ? v.width * v.scale : innerWidth, h = v ? v.height * v.scale : innerHeight, a = Math.min(screen.width, screen.height), b = Math.max(screen.width, screen.height), W = 0, k = 1; if (!(w > 0 && h > 0)) return;
    if (h < 500 && w > h * 1.6) W = 0; else if (w > 640) { W = Math.round(Math.min(640, Math.max(430, w / h * 700))); k = w / W; } else if (b < 740 && b >= 400) { W = Math.round(a * 800 / b); k = a / W; }
    var c = W ? "width=" + W + (ios ? ", maximum-scale=" + k.toFixed(3) : "") : C0; if (m.getAttribute("content") !== c) m.setAttribute("content", c); if (W) D.dataset.fit = W; else delete D.dataset.fit; }; MIFIT(); } catch (e) {} })();
