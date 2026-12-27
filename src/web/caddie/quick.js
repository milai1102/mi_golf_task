/* 上場記錄的左右兩邊（使用者 2026-12-25：「左下角放錄影，右邊放記錄成績和總表，右邊就是看成績的東西、左邊就是錄影的，這樣就都不會按錯」；docs/2026-12/2026-12-25_桿弟錄影鍵與成績收合.md）。
   這裡只管畫：camBtn＝「錄影」；chip＝中間那一格「前九桿數」；strip＝它們上面那一條每一洞加幾；card＝點那兩個打開的成績表。資料由 caddie.js 的 scData() 給：
   { rows: [{ name 區名, slot（"前九"｜"後九"｜""）, sum 幾桿（一洞都沒記＝null）, cells: [{ j, n, h 洞號, tot 幾桿（沒記＝null）, dv 自己加幾, cur 現在這一洞, miss 後面記了這一洞沒記 }] }], n 記了幾洞, tot 總桿 } */
const RQUICK = (() => {
  const h = (t, c, p, x) => { const e = document.createElement(t); if (c) e.className = c; if (x != null) e.textContent = x; if (p) p.appendChild(e); return e; };
  const pm = v => v > 0 ? "+" + v : v < 0 ? "−" + (-v) : "0";
  const CAM = '<svg viewBox="0 0 24 24" width="32" height="32" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round" aria-hidden="true"><rect x="2.5" y="6" width="13" height="12" rx="2.5"/><path d="M15.5 10.5l6-3.5v10l-6-3.5z"/></svg>';
  const camBtn = go => { const b = h("button", "cad-cam"); b.type = "button"; b.innerHTML = CAM; h("span", "", b, "錄影"); b.addEventListener("click", ev => { ev.stopPropagation(); go(); }); return b; };
  /* 按「錄影」的那一下順便問動作感應器（iPhone 的「動作與方向」，錄影要記手機的仰角；使用者 2026-12-27：和相機的詢問分在兩個時間很煩）。requestPermission 一定要在點按的同一步裡叫，不能先等。
     等到回答再換頁（done）；不支援、出錯、8 秒沒有回答都照樣換頁。這一次開啟問過就不再問：sessionStorage 的 mi-tilt-ask 和影片頁 tilt.js 同一個（granted｜denied｜timeout） */
  let tBusy = false; const askTilt = (on, log, done) => { if (tBusy) return; tBusy = true; const K = "mi-tilt-ask", set = v => { try { sessionStorage.setItem(K, v); } catch (e) {} }, t0 = Date.now(); let fin = false, tm = 0;
    const end = r => { if (fin) return; fin = true; clearTimeout(tm); try { log(r, Date.now() - t0); } catch (e) {} setTimeout(() => { tBusy = false; }, 1500); done(); };
    try { const D = window.DeviceMotionEvent; if (!on || !D || typeof D.requestPermission !== "function") { end("不用問"); return; } let was = ""; try { was = sessionStorage.getItem(K) || ""; } catch (e) {} if (was && was !== "asking") { end("問過 " + was); return; }
      const p = D.requestPermission(); set("asking"); tm = setTimeout(() => { if (!fin) set("timeout"); end("timeout"); }, 8000); p.then(r => { set(String(r)); end(String(r)); }, e => { if (!fin) try { sessionStorage.removeItem(K); } catch (er) {} end("err " + String(e && e.message || e).slice(0, 60)); }); } catch (e) { end("err " + String(e && e.message || e).slice(0, 60)); } };
  const scBtn = go => { const b = h("button", "cad-sc"); b.type = "button"; b.addEventListener("click", ev => { ev.stopPropagation(); go(); }); return b; };
  /* 右下那一小格（使用者 2026-12-25：「總桿數很重要…加多少我一點都不在乎」）：現在這個九洞打到幾桿；前面有洞沒記（正在打的這一洞不算）＝黃底「漏 1 洞」 */
  const chip = (b, D) => { const r = D.rows.find(x => x.cells.some(c => c.cur)) || D.rows[0]; if (!r) return; const miss = r.cells.filter(c => c.miss && !c.cur).length, t = r.slot || r.name, v = miss ? `漏 ${miss} 洞` : r.sum == null ? "–" : String(r.sum), k = t + "|" + v; b.classList.toggle("miss", miss > 0); if (b.dataset.k === k) return; b.dataset.k = k; b.replaceChildren(); h("small", "", b, t + "桿數"); h("b", "", b, v); b.setAttribute("aria-label", `${t}${miss ? v + "沒記" : r.sum == null ? "還沒記" : " " + v + " 桿"}，看每一洞`); };
  /* 地圖下面那一列正上方的一條（使用者 2026-12-27：「前九洞加多少一眼看得到」「不要壓扁，要大、要清楚」）：現在這個九洞，每一格上面洞號、下面加幾；還沒打的空著，前面漏記的黃底「?」，正在打的這一洞框起來。整條是一顆鍵 */
  const cls = c => c.miss && !c.cur ? "miss" : c.tot == null ? "no" : c.dv <= 0 ? "d0" : c.dv === 1 ? "d1" : c.dv === 2 ? "d2" : "d3", txt = c => c.miss && !c.cur ? "?" : c.tot == null ? "" : pm(c.dv);
  const stripBtn = go => { const b = h("button", "cad-ns"); b.type = "button"; b.addEventListener("click", ev => { ev.stopPropagation(); go(); }); return b; };
  const strip = (b, D) => { const r = D.rows.find(x => x.cells.some(c => c.cur)) || D.rows[0]; if (!r) return; const cs = r.cells.slice(0, 9), k = cs.map(c => c.h + cls(c) + txt(c) + (c.cur ? "*" : "")).join("|"); if (b.dataset.k === k) return; b.dataset.k = k; b.replaceChildren(); cs.forEach(c => { const e = h("span", cls(c) + (c.cur ? " cur" : ""), b); h("u", "", e, c.h); h("b", Math.abs(c.dv) > 9 ? "s" : "", e, txt(c)); }); for (let n = cs.length; n < 9; n++) h("span", "", b); b.setAttribute("aria-label", "這九洞：" + cs.map(c => `第 ${c.h} 洞${c.miss && !c.cur ? "漏記" : c.tot == null ? "還沒記" : " " + pm(c.dv)}`).join("，") + "，看成績表"); };
  /* 點那一小格打開的成績表（使用者 2026-12-25：「前九洞打的內容多少是加一、多少是加二，我會很在乎」「打球的時候不需要看這麼複雜的東西」）：每個九洞一段，格子裡只寫這一洞自己加幾，右邊是這九洞幾桿，最下面總桿。
     顏色在 caddie.css 的 .scp（0 以下綠、+1 灰、+2 淡紅、+3 以上紅、漏記黃底「?」、沒打的虛線）。go(j, n)＝點了某一洞 */
  const card = (sheet, D, go) => { sheet.replaceChildren(); sheet.hidden = false; const bg = h("div", "bg", sheet), box = h("div", "box scp", sheet), close = () => { sheet.hidden = true; sheet.replaceChildren(); }; bg.addEventListener("click", close);
    D.rows.forEach((r, i) => { const S = h("div", "scp-n" + (i === D.rows.length - 1 ? " end" : ""), box), hd = h("div", "scp-h", S); h("b", "", hd, r.slot || r.name); if (r.slot && r.name) h("span", "", hd, r.name); if (!i) { const x = h("button", "x", hd, "✕"); x.type = "button"; x.setAttribute("aria-label", "關閉"); x.addEventListener("click", close); }
      const row = h("div", "scp-r", S), g = h("div", "scp-g", row); r.cells.forEach(c => { const miss = c.miss && !c.cur, b = h("button", cls(c) + (c.cur ? " cur" : ""), g); b.type = "button"; h("u", "", b, c.h); h("span", "", b, txt(c)); b.setAttribute("aria-label", `第 ${c.h} 洞${miss ? "，漏記" : c.tot == null ? "，還沒記" : ` ${pm(c.dv)}`}`); b.addEventListener("click", () => { close(); go(c.j, c.n); }); });
      for (let k = r.cells.length; k < 9; k++) h("i", "", g); h("b", "scp-s", row, r.sum == null ? "" : r.sum); });
    const t = h("div", "scp-a", box); h("b", "", t, "總桿"); h("b", "scp-t", t, D.n ? D.tot : "–"); };
  return { askTilt, camBtn, scBtn, chip, card, stripBtn, strip };
})();
