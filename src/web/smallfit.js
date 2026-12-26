/* 小台的手機（螢幕高不到 740：iPhone SE 這一類）：整頁照大手機的版面排，再一起等比縮進螢幕——按鍵、字、表格、地圖同一個比例，不是只縮地圖（使用者 2026-12-26 晚上：「等比縮小，而不是都去讓圖縮小；年長者的手機通常比較大台」）。
   做法是把 viewport 的寬設大（375×667 → 450 寬），版面和量測都不用另外處理。看的是整個螢幕、不是瀏覽器現在露出多少，所以大手機用 Safari 開不會變小。平板、電腦不動。
   iPhone 點輸入框會自己放大：上限設成同一個倍率就不會。自動測試照原本的寬度，localStorage.__fit = "1" 才縮（tests/smallfit.py） */
(function () { try { if (navigator.webdriver && localStorage.__fit !== "1") return; var a = Math.min(screen.width, screen.height), b = Math.max(screen.width, screen.height); if (!("ontouchstart" in window) || a >= 500 || b >= 740 || b < 400) return;
  var W = Math.round(a * 800 / b), m = document.querySelector("meta[name=viewport]"); m.setAttribute("content", "width=" + W + (window.CSS && CSS.supports && CSS.supports("-webkit-touch-callout", "none") ? ", maximum-scale=" + (a / W).toFixed(3) : "")); document.documentElement.dataset.fit = W; } catch (e) {} })();
