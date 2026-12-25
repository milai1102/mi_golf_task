/* 桿弟點模式鍵打開的「這一場要做什麼？」面板的第四個選項「過去的比賽」（使用者 2026-12-19：「選擇過去的任何一場比賽，而且只有在他選擇的時候才可以刪除這場比賽」）：
   打過的場次清單，新的在上面；一列＝日期、球場簡稱（有分區名就加）、總桿，和成績場次列表第 11 場起的一行同一種。資料和成績頁同一份（LOCAL.allRounds：匯入的歷史＋桿弟存過的；看作者的資料時就是作者的），今天的那一場還沒打完不列（屬於「上場記錄」），打完了排第一筆（2026-12-25）。
   點一列＝選它；按「確認」由 caddie.js 帶 caddie.html#open=日期|簡稱，和從成績打開同一條路（reopen.js）。只有桿弟頁帶（caddie/）。 */
const RPAST = (() => {
  const h = (t, c, p, x) => { const e = document.createElement(t); if (c) e.className = c; if (x != null) e.textContent = x; if (p) p.appendChild(e); return e; };
  const doneT = c => { try { return RTODAY.done(c); } catch (e) { return false; } };
  const rows = today => { if (typeof LOCAL === "undefined") return []; let all = []; try { all = LOCAL.allRounds(); } catch (e) { return []; } const C = LOCAL.COLS.r, ix = k => C.indexOf(k);
    return all.map(R => { const r = R.r || [], o = { date: r[ix("date")], short: r[ix("course_short")], strokes: r[ix("strokes")] }; let a = ""; try { a = LOCAL.areaOf({ course_short: o.short, layouts: r[ix("layouts")] || "" }); } catch (e) {} o.area = a; const n = r[ix("holes_played")]; if (n && n !== 18) o.area = [a, n + " 洞"].filter(Boolean).join("・"); return o; })
      .concat((() => { try { return typeof AV !== "undefined" && AV.on() ? [] : MYR.bare().map(b => ({ date: b.date, short: b.short, strokes: null, area: "" })); } catch (e) { return []; } })()).filter(o => /^\d{4}-\d\d-\d\d$/.test(o.date || "") && o.short && (o.date < today || (o.date === today && doneT(o.short)))).sort((a, b) => a.date < b.date ? 1 : a.date > b.date ? -1 : a.short < b.short ? -1 : 1); };
  const md = (d, today) => (d.slice(0, 4) !== today.slice(0, 4) ? d.slice(2, 4) + "/" : "") + (+d.slice(5, 7)) + "/" + (+d.slice(8));
  const list = (par, today, sel0, onPick) => {
    const pb = h("div", "md-past", par); const R = rows(today);
    if (!R.length) { h("span", "md-pnone", pb, "還沒有打過的場次"); return pb; }
    const ls = h("div", "md-plist", pb); let on = null;
    R.forEach(o => { const b = h("button", "md-prow", ls); b.type = "button"; h("span", "pd", b, md(o.date, today)); const nm = h("span", "pn", b, o.short); if (o.area) h("span", "pa", nm, " " + o.area); h("b", "pt", b, o.strokes != null ? String(o.strokes) : "");
      if (sel0 && sel0.date === o.date && sel0.short === o.short) on = b;
      b.addEventListener("click", () => { ls.querySelectorAll(".md-prow.on").forEach(x => x.classList.remove("on")); b.classList.add("on"); onPick({ date: o.date, short: o.short }); }); });
    if (on) { on.classList.add("on"); pb.__on = on; }
    return pb; };
  const href = (d, short) => "caddie.html#open=" + encodeURIComponent(d + "|" + short);
  return { rows, list, href };
})();
