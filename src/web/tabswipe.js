/* 左右滑換頁籤（使用者 2027-01-01，docs/2027-01/2027-01-01_左右滑換頁籤.md）：看得到最下面四顆頁籤的畫面才能滑，往左滑＝右邊那一個，往右滑＝左邊那一個；到頭了就不動。
   只是替手指按那一顆頁籤（a.click()），換過去和用按的一模一樣。滑夠遠，要去的那一顆先變綠；滑回來就取消，放開才換。
   不算的：從螢幕兩邊開始（iPhone 的上一頁）、兩指、上下捲、斜的、太慢的、畫面放大著；手指下面是能左右滑的東西（寬的表、地圖）、輸入格、從下面滑上來的面板；有對話框；正在從相簿加入影片（換頁會斷掉）。
   這裡不能用雙斜線註解 */
(() => {
  const nv = document.getElementById("ptabs"); if (!MOB || !nv) return;
  const EDGE = 28, LOCK = 10, SLOW = 900, far = () => Math.max(70, innerWidth * 0.22); let g = null, going = 0;
  const shown = () => nv.offsetHeight > 0 && getComputedStyle(nv).pointerEvents !== "none" && !document.hidden;
  const open = () => ASK.on() || !!document.querySelector(".cad-sheet:not([hidden]), .sw-lmodal") || !!document.body.dataset.stay;
  const own = e => { for (; e && e.nodeType === 1 && e !== document.body; e = e.parentElement) { if (e === nv) return false; if (/^(INPUT|TEXTAREA|SELECT)$/.test(e.tagName) || e.isContentEditable || e.classList.contains("cad-map")) return true; const c = getComputedStyle(e); if ((c.position === "fixed" && !e.classList.contains("cad-home")) || c.touchAction === "none" || (/auto|scroll/.test(c.overflowX) && e.scrollWidth > e.clientWidth + 2)) return true; } return false; };
  const to = dx => { const a = [...nv.querySelectorAll("a[data-t]")], i = a.findIndex(x => x.dataset.t === (REPORT.tab || REPORT.page)); return i < 0 ? null : a[i + (dx < 0 ? 1 : -1)] || null; };
  const lit = a => { nv.querySelectorAll("a.go").forEach(x => x !== a && x.classList.remove("go")); nv.classList.toggle("going", !!a); if (a) a.classList.add("go"); };
  const drop = () => { if (g && g.a) lit(null); g = null; };
  addEventListener("touchstart", e => { if (going || e.touches.length !== 1) return drop(); const t = e.touches[0], z = window.visualViewport ? visualViewport.scale : 1; drop(); if (t.clientX < EDGE || t.clientX > innerWidth - EDGE || z > 1.02 || !shown() || open() || own(e.target)) return; g = { x: t.clientX, y: t.clientY, t: Date.now(), sy: scrollY, h: false, a: null }; }, { passive: true });
  addEventListener("touchmove", e => { if (!g) return; if (e.touches.length !== 1) return drop(); const t = e.touches[0], dx = t.clientX - g.x, dy = t.clientY - g.y, X = Math.abs(dx), Y = Math.abs(dy); if (!g.h) { if (Math.max(X, Y) < LOCK) return; if (X < Y * 1.7) return drop(); g.h = true; } if (Y > 24 && Y > X * 0.5 || Math.abs(scrollY - g.sy) > 8) return drop(); const a = X >= far() ? to(dx) : null; if (a !== g.a) { g.a = a; lit(a); } }, { passive: true });
  addEventListener("touchend", () => { const k = g; g = null; if (!k || !k.a) return; if (Date.now() - k.t > SLOW || !shown() || open()) return lit(null); going = Date.now(); setTimeout(() => { if (going) { going = 0; lit(null); } }, 4000); k.a.click(); }, { passive: true });
  addEventListener("touchcancel", drop, { passive: true });
  addEventListener("pageshow", e => { if (e.persisted) { going = 0; g = null; lit(null); } });
})();
