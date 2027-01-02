/* 回頭補球桿時，先列三支最可能的（使用者 2027-01-02：打球時「＋」只記位置，球桿打完再補）。純計算，caddie.js 的 pickPanel 用；怎麼試出來的：docs/2027-01/2027-01-02_按一下就記好.md。
   以前打過的每一桿投票：球位同一類、離旗桿差不多、打出去也差不多遠的票數多，近的場次票數多；再加上球袋設的距離，沒有紀錄的人也排得出來。只列出來給人選，不會自己填。
   rows＝[{ c 球桿, t 是不是開球, p3 三桿洞, l 球位 T／F／B／R, pin 離旗桿幾碼, d 打了幾碼（不知道就 null）, w 新舊的份量 }] */
const CLUBGUESS = (() => {
  const G = z => Math.exp(-0.5 * z * z), L = { TeeBox: "T", Fairway: "F", Bunker: "B" };
  const rows = D => { const ids = [...new Set(D.S.map(s => s.round_id))].map(i => [i, D.rid(i).date || ""]).sort((a, b) => a[1] < b[1] ? 1 : -1), age = new Map(ids.map((x, i) => [x[0], i])), out = []; D.S.forEach(s => { if (!s.club || s.to_pin_start_m == null || s.shot_type === "PUTT") return; const h = D.hole(s.round_id, s.seq); if (!h) return; out.push({ c: s.club, t: s.shot_no === 1, p3: h.par === 3, l: L[s.start_lie] || "R", pin: s.to_pin_start_m * 1.09361, d: s.distance_yd, w: Math.pow(0.5, age.get(s.round_id) / 8) }); }); return out; };
  /* x＝這一桿（同上）；bag＝[[球桿, 平常幾碼]…]；drv＝一號木。回傳 n 支，遠的在前 */
  const top = (R, bag, drv, x, n) => { const W = {}, tee4 = x.t && !x.p3; bag.forEach(([c, y]) => { const want = x.d != null && x.d < x.pin * 0.9 ? Math.min(x.pin, x.d * 1.1) : x.pin; W[c] = tee4 && c === drv ? 2 : !y || (c === drv && !x.t) ? 0.001 : 0.5 * G((y - want) / (10 + 0.15 * want)) + 0.001; });
    R.forEach(y => { if (!(y.c in W) || y.t !== x.t) return; let w = y.w * G((y.pin - x.pin) / (12 + 0.12 * x.pin)); if (y.l !== x.l) w *= 0.5; if (x.t && y.p3 !== x.p3) w *= 0.05; if (x.d != null && y.d != null) w *= G((y.d - x.d) / (8 + 0.08 * x.d)) + 0.002; W[y.c] += w; });
    const o = bag.map(b => b[0]); return o.slice().sort((a, b) => W[b] - W[a]).slice(0, n).sort((a, b) => o.indexOf(a) - o.indexOf(b)); };
  /* 四、五桿洞的開球幾乎每次都是一號木的人（十次以上、九成以上）：這一支不用他填 */
  const sure = (R, drv) => { const a = R.filter(y => y.t && !y.p3), b = a.slice(-60); return b.length >= 10 && b.filter(y => y.c === drv).length / b.length >= 0.9; };
  return { rows, top, sure };
})();
if (typeof module !== "undefined") module.exports = CLUBGUESS;
