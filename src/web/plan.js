DRAW.plan = (sec, host) => {
  const d = sec.data, box = h("div", "plan", host);
  h("p", "lead", box, "AI 分析完 " + d.total + " 場的數據之後，制定的目標和訓練計劃。"); h("h3", "", box, "短期計劃（到 " + d.goal.by.replace("前", "") + "）");
  const g = h("div", "pgoal", box); h("div", "k", g, d.goal.by + "打出一場"); h("div", "big", g, d.goal.score + " 以下"); h("div", "k", g, "最近 " + d.base.n + " 場平均 " + d.base.strokes + "，最好 " + d.base.best + "・" + d.goal.next);
  h("h3", "", box, "每場只看兩個數字");
  const t2 = h("div", "ptiles", box);
  [["推桿", d.base.putts, d.check.putts + " 以下"], ["爆桿", d.base.blow + " 洞", d.check.blow + " 洞以下"]].forEach(([k, now, tg]) => { const t = h("div", "ptile", t2); h("div", "k", t, k); h("div", "v", t, tg); h("div", "k", t, "現在 " + now); });
  const mk = (td, v, ok) => { td.textContent = v == null ? "—" : v; if (v != null) td.className = ok ? "ok" : "no"; };
  const tb = h("table", "ptab", box), hr = h("tr", "", tb); ["", "球場", "總桿", "推桿", "爆桿"].forEach(x => h("th", "", hr, x));
  const rows = d.after.length ? d.after : d.recent;
  rows.forEach(r => { const tr = h("tr", "", tb); h("td", "", tr, r.date.slice(2).replaceAll("-", "/")); h("td", "", tr, r.short);
    mk(h("td", "", tr), r.strokes, r.strokes <= d.goal.score); mk(h("td", "", tr), r.putts, r.putts <= d.check.putts); mk(h("td", "", tr), r.blow, r.blow <= d.check.blow); });
  h("div", "cap", box, d.after.length ? "計劃開始後的 " + d.after.length + " 場，綠色是達標" : "計劃開始前最近 " + rows.length + " 場，綠色是達標。下一場起列在這裡");
  h("h3", "", box, "四個練習目標");
  d.train.forEach(([t, goal, how], i) => { const c = h("div", "pcard", box); h("b", "num", c, String(i + 1)); const w = h("div", "", c); const r = h("div", "t", w, t + "　"); h("span", "tg", r, goal); h("div", "f", w, "現在 " + d.factlist[i]); h("div", "b", w, how); });
  h("h3", "", box, "上場只想這幾件事");
  const c = h("div", "pcard rule", box), ol = h("ol", "", c); d.rule.forEach(x => h("li", "", ol, x));
  const bt = h("table", "ptab", box), bh = h("tr", "", bt); ["離旗桿", "球桿", "常態", "打得好"].forEach(x => h("th", "", bh, x));
  d.bag.forEach(b => { const tr = h("tr", "", bt), few = b.n < 30; h("td", "", tr, b.use); h("td", "strong", tr, b.club); h("td", "", tr, b.chip ? "—" : few ? "累積中" : b.med); h("td", "", tr, b.chip || few ? "—" : b.good); });
  h("div", "cap", box, "碼。常態與打得好是全揮桿的距離");
  h("h3", "", box, "長期計劃（" + d.goal.next + "）");
  const ul = h("ul", "plater", box); d.later.forEach(x => h("li", "", ul, x));
  h("div", "cap", box, "短期目標達成後才開始");
};

