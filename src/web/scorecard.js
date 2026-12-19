/* 標準計分卡的格子（使用者 2026-12-19：全站計分卡都用標準寫法）：格子裡寫實際桿數，記號照一般計分卡——圓圈＝Birdie、雙圓圈＝Eagle 以下、無記號＝Par、方框＝Bogey、雙方框＝Double、實心方塊＝+3 以上；下面的小點是推桿數（三推以上紅色）。
   場次明細、場次列表的卡片、桿弟下面的計分卡都用這裡的 mark() 和 cell()，樣式是 style_tail.css 的 .m。 */
const SCM = (() => {
  const mark = dv => dv <= -2 ? "eagle" : dv === -1 ? "birdie" : dv === 0 ? "" : dv === 1 ? "bogey" : dv === 2 ? "dbl" : "blow";
  const dots = p => p == null ? "" : "•".repeat(Math.min(p, 4));
  const cell = (box, par, strokes, putts, cls) => { const c = h("div", "c" + (cls || ""), box); h("u", "", c, par); h("span", "m " + mark(strokes - par), c, strokes); h("i", putts >= 3 ? "t" : "", c, dots(putts)); return c; };
  const legend = host => { const lg = h("div", "sclg", host);
    [["birdie", "Birdie"], ["bogey", "Bogey"], ["dbl", "Double"], ["blow", "+3 以上"]].forEach(([c, t]) => { const sp = h("span", "", lg); h("i", "m " + c, sp, ""); sp.append(t); });
    h("span", "", lg, "• 推桿數"); { const sp = h("span", "", lg); h("b", "three", sp, "•••"); sp.append("三推以上"); } return lg; };
  return { mark, dots, cell, legend };
})();
