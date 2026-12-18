/* 新版：「更多分析」的 19 張圖，在瀏覽器裡用這台裝置上的資料算（src/report/stats.py 同名函式的逐行翻譯；tests/local_node.js 和 Python 逐數字比）。 */
(() => {
  const { U, reg, cfg, recentIds, byDate, holesNS, lastNo, nRounds } = LOCAL, { pround, pf, fx, mean, median, pct, kdeMode, sum, cnt, addTrend, YD, MIN_N, ROLE_LABEL, ROLE_ORDER } = U;
  const NS = (D, x) => D.rid(x.round_id).category !== "short_course";
  const grp = (rows, keyf) => { const m = new Map(); rows.forEach(r => { const k = keyf(r); if (!m.has(k)) m.set(k, []); m.get(k).push(r); }); return m; };
  const sorted = (D, s) => D.shots(s.round_id, s.seq);
  const pctS = v => pf(v) + "%";

  /* ---- 推桿 ---- */
  const PUTT_ROWS = ["1 推", "2 推", "3 推以上"];
  const puttCol = (label, a, unit = "洞") => { const c = [cnt(a, p => p === 1), cnt(a, p => p === 2), cnt(a, p => p >= 3)], m = pround(mean(a), 2); return { label, n: a.length, mean: m, top: `平均 ${fx(m, 2)} 推`, sub: `${a.length} ${unit}`, p: c.map(x => pround(100 * x / a.length, 1)) }; };
  const puttTable = (first, cols) => ({ head: [first, "洞數"].concat(PUTT_ROWS, ["平均推桿"]), rows: cols.map(c => [c.label, c.n].concat(c.p.map(pctS), [c.mean])) });
  /* 每場一列（GROUP BY round）：只算非短球場、照日期排 */
  const perRound = (D, f) => byDate(D.R.filter(r => r.category !== "short_course")).map(r => f(r, D.H.filter(h => h.round_id === r.round_id))).filter(Boolean);
  const avg5 = (rows, i, k) => { const last = rows.slice(Math.max(0, i - 4), i + 1).map(r => r[k]); return last.length >= 3 ? pround(mean(last), 1) : null; };
  const plain = (f, unit) => D => { const s = addTrend(f(D), unit); s.opts.plain = true; return s; };
  const putt_trend = D => { const rows = perRound(D, (r, hs) => { const p = hs.filter(h => h.putts != null).map(h => h.putts); if (!p.length) throw new Error("AVG is NULL"); return { r, p18: sum(p) / p.length * 18 }; });
    const data = rows.map((x, i) => ({ date: x.r.date, course: x.r.course, v: pround(x.p18, 1), measured: !!x.r.has_putts, holes: x.r.holes_played, avg: avg5(rows, i, "p18") }));
    return { id: "putt-trend", title: "每場推桿數（換算 18 洞）", note: "每場的推桿數換算成 18 洞（平均每洞推桿 × 18），不含中油短球場。空心點是估算值（總桿 − 記錄擊球 − 罰桿，限 1 到 3），實心點是手錶實際輸入。估算值可能略為高估。折線是最近 5 場的移動平均。", kind: "trend", data,
      table: { head: ["日期", "球場", "洞數", "推桿／18 洞", "來源", "近 5 場平均"], rows: data.map(d => [d.date, d.course, d.holes, d.v, d.measured ? "實際" : "估算", d.avg || ""]) } }; };
  const putt_share = D => { const rows = perRound(D, (r, hs) => { const a = hs.filter(h => h.putts != null); if (!a.length) return null; return { r, v: 100.0 * sum(a.map(h => h.putts)) / sum(a.map(h => h.strokes)) }; });
    const data = rows.map((x, i) => ({ date: x.r.date, course: x.r.course, v: pround(x.v, 1), measured: !!x.r.has_putts, holes: x.r.holes_played, avg: avg5(rows, i, "v") }));
    return { id: "putt-share", title: "推桿佔總桿的比例", note: "每場的推桿數 ÷ 總桿（只算有推桿數的洞），不含中油短球場。空心點的推桿是估算值。折線是最近 5 場的移動平均。", kind: "trend", data,
      table: { head: ["日期", "球場", "洞數", "推桿佔比 %", "來源", "近 5 場平均"], rows: data.map(d => [d.date, d.course, d.holes, d.v, d.measured ? "實際" : "估算", d.avg || ""]) }, opts: { unit: "%", step: 5 } }; };
  const putt_par = D => { const rows = holesNS(D).filter(h => h.putts != null), names = { 3: "三桿洞", 4: "四桿洞", 5: "五桿洞" }, cols = [3, 4, 5].map(p => puttCol(names[p], rows.filter(h => Math.min(h.par, 5) === p).map(h => h.putts)));
    return { id: "putt-par", title: "各洞型的推桿數", note: "不含中油短球場；六桿洞併入五桿洞。推桿數多數是估算值（見上一張圖的說明）。每一欄的機率加總為 100%。", kind: "heat", data: { cols, rows: PUTT_ROWS, xlabel: "" }, table: puttTable("洞型", cols) }; };
  const APPROACH = [[0, 20], [20, 40], [40, 70], [70, 110], [110, 150], [150, 999]];
  const putt_approach = D => { const rows = []; D.S.forEach(s => { if (!NS(D, s)) return; const h = D.hole(s.round_id, s.seq); if (h.putts == null || s.end_lie !== "Green" || s.shot_type === "PUTT" || s.shot_type == null || s.to_pin_start_m == null || s.shot_no !== lastNo(D, s)) return; rows.push([s.to_pin_start_m * YD, h.putts]); });
    const cols = []; APPROACH.forEach(([lo, hi]) => { const a = rows.filter(([y]) => lo <= y && y < hi).map(x => x[1]); if (a.length) cols.push(puttCol(lo === 0 ? `${hi} 內` : hi === 999 ? `${lo} 以上` : `${lo}–${hi}`, a)); });
    return { id: "putt-approach", title: "上果嶺那一桿的距離與推桿數", note: "只算最後一筆記錄擊球停在果嶺上的洞，以那一桿擊球前離旗桿的距離分組。不含中油短球場。推桿數多數是估算值。", kind: "heat", data: { cols, rows: PUTT_ROWS, xlabel: "上果嶺那一桿離旗桿（碼）" }, table: puttTable("離旗桿（碼）", cols) }; };
  const putt_course = D => { const by = grp(holesNS(D).filter(h => h.putts != null), h => D.rid(h.round_id).course), short = n => n.replace("高爾夫鄉村俱樂部", "").replace("高爾夫俱樂部", "").replace("高爾夫球場", "").replace("國際", "");
    const cols = [...by].filter(([, a]) => a.length >= 36).map(([c, a]) => puttCol(short(c), a.map(h => h.putts))).sort((a, b) => a.mean - b.mean);
    return { id: "putt-course", title: "各球場的推桿數", note: "只列打過 36 洞以上的球場，由平均推桿少到多排列。不含中油短球場。推桿數多數是估算值。", kind: "heat", data: { cols, rows: PUTT_ROWS, xlabel: "" }, table: puttTable("球場", cols) }; };
  const putt_holes = D => { const C = cfg(), RN = C.RECENT, rows = perRound(D, (r, hs) => { const p = hs.filter(h => h.putts != null).map(h => h.putts); if (p.length < 9) return null; return { r, a: cnt(p, x => x === 1), b: cnt(p, x => x === 2), e: cnt(p, x => x >= 3), n: p.length, avg: sum(p) / p.length }; });
    const rounds = rows.map(x => ({ date: x.r.date, course: x.r.course, c: [pround(18 * x.a / x.n, 1), pround(18 * x.b / x.n, 1), pround(18 * x.e / x.n, 1)], avg: pround(x.avg, 2), v: 18 * x.e / x.n }));
    const tmp = addTrend({ data: rounds, note: "" }, " 洞"), trend = tmp.opts.trend, recent = recentIds(D, RN), rp = holesNS(D).filter(h => h.putts != null && recent.has(h.round_id)).map(h => h.putts);
    if (!rp.length) throw new Error("recent AVG is NULL"); const rec = sum(rp) / rp.length; rounds.forEach(r => { delete r.v; });
    const bym = new Map(); rows.forEach(x => { const ym = x.r.date.slice(0, 7); if (!bym.has(ym)) bym.set(ym, [0, 0, 0, 0, 0, 0.0]); const k = bym.get(ym); k[0] += x.a; k[1] += x.b; k[2] += x.e; k[3] += x.n; k[4] += 1; k[5] += x.avg * x.n; });
    const months = [...bym].sort((a, b) => a[0] < b[0] ? -1 : 1).map(([ym, k]) => ({ label: `${+ym.slice(0, 4)}/${+ym.slice(5)}`, rounds: k[4], c: [0, 1, 2].map(j => pround(18 * k[j] / k[3], 1)), avg: pround(k[5] / k[3], 2) }));
    const note = "每個月三根柱子：把該月所有洞依推桿數分成一推、兩推、三推以上，換算成 18 洞裡有幾洞。不含中油短球場。沒有手錶紀錄的洞，推桿數由「總桿 − 記錄擊球 − 罰桿」推算，上限 3 推。" + tmp.note;
    return { id: "putt-holes", title: "每月的推桿：18 洞裡幾洞一推、兩推、三推", note, kind: "putts", data: { months, trend, recent: pround(rec, 2), target: 2.0 }, table: { head: ["月份", "場數", "一推（洞）", "兩推（洞）", "三推以上（洞）", "每洞平均"], rows: months.map(m => [m.label, m.rounds].concat(m.c, [m.avg])) } }; };

  /* ---- 球桿比較 ---- */
  const BAD_CLUB = new Set(["", "Putter", "已刪除球桿", "未知球桿"]);
  const club_recent = D => { const C = cfg(), RN = C.RECENT, roles = C.roles, role = c => roles[c] || "full", recent = recentIds(D, RN), by = new Map();
    D.S.forEach(s => { if (s.shot_type === "PUTT" || s.shot_type == null || s.distance_yd == null || s.club == null || BAD_CLUB.has(s.club)) return; if (["full", "practice"].includes(role(s.club)) && ["CHIP", "RECOVERY"].includes(s.shot_type)) return; if (!by.has(s.club)) by.set(s.club, [[], []]); by.get(s.club)[recent.has(s.round_id) ? 1 : 0].push(s.distance_yd); });
    const totO = sum([...by.values()].map(x => x[0].length)), totN = sum([...by.values()].map(x => x[1].length)), data = [];
    by.forEach(([old, nw], club) => { if (old.length < 30 || nw.length < 30) return; const ref = kdeMode(old.concat(nw)), side = a => ({ pts: a.slice().sort((x, y) => x - y), n: a.length, p10: pround(pct(a, .05)), p90: pround(pct(a, .95)), mode: kdeMode(a), success: pround(100 * cnt(a, v => v >= C.SUC * ref) / a.length) });
      const r = role(club), d = { club, role: r, group: ROLE_LABEL[r], ref, old: side(old), new: side(nw) }; d.old.share = pround(100 * old.length / totO); d.new.share = pround(100 * nw.length / totN); data.push(d); });
    data.sort((a, b) => ROLE_ORDER.indexOf(a.role) - ROLE_ORDER.indexOf(b.role) || b.ref - a.ref);
    return { id: "club-recent", title: `各球桿：最近 ${RN} 場與過去比較（碼）`, note: `每支桿左邊窄的是過去（最近 ${RN} 場之前）、右邊寬的是最近 ${RN} 場。色條涵蓋 90% 的球，數字是眾數。兩個時期都至少要有 30 桿才列入。`, kind: "compare", data,
      table: { head: ["球桿", "過去桿數", "近期桿數", "過去使用率 %", "近期使用率 %", "過去眾數", "近期眾數", "過去成功率 %", "近期成功率 %"], rows: data.map(d => [d.club, d.old.n, d.new.n, d.old.share, d.new.share, d.old.mode, d.new.mode, d.old.success, d.new.success]) } }; };

  /* ---- 由前後擊球判斷成敗（classified_shots） ---- */
  const SEQ_GOOD = 0.9, SEQ_BAD = 0.5, SEQ_ROWS = ["成功", "普通", "失敗"];
  const SEQ_NOTE = "判斷方式：看下一桿從哪裡打，算出這一桿朝旗桿前進了多少，再除以目標（該桿的眾數距離，離旗桿比較近時取離旗桿的距離）。達到 90% 以上算成功，不到 50% 算失敗；一洞最後一筆記錄擊球之後只剩推桿，視為成功。只算全揮桿球桿，不含中油短球場。";
  const classified = D => { const roles = cfg().roles, full = D.S.filter(s => NS(D, s) && roles[s.club] === "full" && !["CHIP", "RECOVERY", "PUTT"].includes(s.shot_type) && s.distance_yd != null && s.to_pin_start_m != null && s.to_pin_end_m != null);
    const by = grp(full, s => s.club), mode = {}; by.forEach((a, c) => { if (a.length >= MIN_N) mode[c] = kdeMode(a.map(s => s.distance_yd)); });
    const out = []; full.forEach(s => { if (!(s.club in mode)) return; const target = Math.min(mode[s.club], s.to_pin_start_m * YD); if (target < 40) return; const last = s.shot_no === lastNo(D, s);
      const ratio = last && s.to_pin_end_m === 0 ? 1.0 : (s.to_pin_start_m - s.to_pin_end_m) * YD / target; out.push([s.round_id, s.seq, s.shot_no, s.club, ratio >= SEQ_GOOD ? 0 : ratio >= SEQ_BAD ? 1 : 2]); });
    return out; };
  const seqCol = (label, a, sub) => ({ label, n: a.length, top: "", sub: sub || `${a.length} 桿`, p: [0, 1, 2].map(k => pround(100 * cnt(a, v => v === k) / a.length, 1)) });
  const seqTable = (first, cols) => ({ head: [first, "桿數"].concat(SEQ_ROWS.map(r => r + " %")), rows: cols.map(c => [c.label, c.n].concat(c.p)) });
  const seq_club = D => { const by = grp(classified(D), x => x[3]), cols = [...by].filter(([, a]) => a.length >= 20).map(([c, a]) => seqCol(c, a.map(x => x[4]))).sort((a, b) => b.n - a.n);
    return { id: "seq-club", title: "各球桿的成功與失敗（由前後擊球判斷）", note: SEQ_NOTE, kind: "heat", data: { cols, rows: SEQ_ROWS, xlabel: "" }, table: seqTable("球桿", cols) }; };
  const seq_chain = D => { const sh = classified(D), prev = new Map(sh.map(x => [x[0] + "_" + x[1] + "_" + x[2], x[4]])), G = { "上一桿成功": [], "上一桿普通": [], "上一桿失敗": [] }, first = [];
    sh.forEach(([r, q, n, , res]) => { const p = prev.get(r + "_" + q + "_" + (n - 1)); (p === undefined ? first : G[["上一桿成功", "上一桿普通", "上一桿失敗"][p]]).push(res); });
    const cols = [seqCol("該洞第一桿", first)].concat(Object.entries(G).filter(([, a]) => a.length).map(([k, a]) => seqCol(k, a)));
    return { id: "seq-chain", title: "上一桿的結果會不會影響這一桿", note: SEQ_NOTE + " 每一欄是「這一桿」的結果分布。", kind: "heat", data: { cols, rows: SEQ_ROWS, xlabel: "" }, table: seqTable("情況", cols) }; };

  /* ---- 成績分布 ---- */
  const SCORE_ROWS = ["Par 以內", "Bogey", "Double", "Triple 以上（爆桿）"];
  const scoreCol = (label, a) => { const c = [cnt(a, v => v <= 0), cnt(a, v => v === 1), cnt(a, v => v === 2), cnt(a, v => v >= 3)], m = mean(a); return { label, n: a.length, mean: pround(m, 2), top: `平均 +${fx(m, 2)}`, sub: `${a.length} 洞`, p: c.map(x => pround(100 * x / a.length, 1)) }; };
  const scoreTable = (first, cols) => ({ head: [first, "洞數"].concat(SCORE_ROWS, ["平均超出標準桿"]), rows: cols.map(c => [c.label, c.n].concat(c.p.map(pctS), [c.mean])) });
  const seq_cost = D => { const fails = new Map(); classified(D).forEach(([r, q, , , res]) => { const k = r + "_" + q; fails.set(k, (fails.get(k) || 0) + (res === 2 ? 1 : 0)); });
    const G = [["沒有失敗", []], ["失敗 1 次", []], ["失敗 2 次以上", []]]; fails.forEach((k, key) => { const [r, q] = key.split("_").map(Number); G[Math.min(k, 2)][1].push(D.hole(r, q).over_par); });
    const cols = G.filter(([, a]) => a.length).map(([n, a]) => scoreCol(n, a));
    return { id: "seq-cost", title: "一洞裡全揮桿失敗幾次與該洞成績", note: SEQ_NOTE, kind: "stack", data: { cols, rows: SCORE_ROWS, xlabel: "" }, table: scoreTable("該洞全揮桿失敗次數", cols) }; };
  const score_par = D => { const rows = holesNS(D), cols = [[3, "三桿洞"], [4, "四桿洞"], [5, "五桿洞"]].map(([p, n]) => scoreCol(n, rows.filter(h => Math.min(h.par, 5) === p).map(h => h.over_par)));
    return { id: "score-par-dist", title: "各洞型的成績分布", note: "不含中油短球場；六桿洞併入五桿洞。每一欄的機率加總為 100%。", kind: "heat", data: { cols, rows: SCORE_ROWS, xlabel: "" }, table: scoreTable("洞型", cols) }; };
  const lengthSec = (par, name, buckets) => D => { const rows = holesNS(D).filter(h => h.par === par && h.length_yd != null), cols = [];
    buckets.forEach(([lo, hi]) => { const a = rows.filter(h => lo <= h.length_yd && h.length_yd < hi).map(h => h.over_par); if (a.length) cols.push(scoreCol(lo === 0 ? `${hi} 以下` : hi === 999 ? `${lo} 以上` : `${lo}–${hi}`, a)); });
    return { id: `length-par${par}`, title: `${name}：洞長與成績`, note: "洞長是開球點到旗桿的直線距離（由手錶紀錄推算），沒有開球紀錄的洞不列入。不含中油短球場。", kind: "heat", data: { cols, rows: SCORE_ROWS, xlabel: "洞長（碼）" }, table: scoreTable("洞長（碼）", cols) }; };
  const blowup = D => { const rows = holesNS(D).filter(h => h.putts != null).map(h => { const ss = sorted(D, h), c = f => cnt(ss, s => f(s.shot_type)); return [h.over_par >= 3, h.strokes, h.putts || 0, h.penalties || 0, h.unrecorded || 0, c(t => t === "TEE"), c(t => ["APPROACH", "LAYUP", "UNKNOWN"].includes(t)), c(t => t === "CHIP"), c(t => t === "RECOVERY")]; });
    const labels = ["開球", "長桿", "切球", "救球", "罰桿", "推桿", "手錶漏記的擊球"];
    const col = (name, sel) => { const a = rows.filter(r => r[0] === sel), vals = [5, 6, 7, 8, 3, 2, 4].map(i => mean(a.map(r => r[i]))); return { label: name, n: a.length, top: `平均 ${fx(mean(a.map(r => r[1])), 1)} 桿`, sub: `${a.length} 洞`, p: vals.map(v => pround(v, 2)) }; };
    const cols = [col("一般的洞（+2 以內）", false), col("爆桿的洞（+3 以上）", true)]; cols.push({ label: "爆桿洞多打的桿數", n: 1, top: "", sub: "", p: cols[0].p.map((a, i) => Math.max(pround(cols[1].p[i] - a, 2), 0)) });
    return { id: "blowup", title: "爆桿的洞多打在哪裡", note: "每格是平均每洞打了幾桿。長桿包含進攻果嶺與過渡的擊球。推桿多數是估算值（上限 3），超出的部分會算在「手錶漏記的擊球」。不含中油短球場。", kind: "heat", data: { cols, rows: labels, xlabel: "", unit: "" },
      table: { head: ["類別"].concat(cols.map(c => c.label)), rows: labels.map((l, i) => [l].concat(cols.map(c => c.p[i]))) } }; };

  /* ---- 切球 ---- */
  const CHIP_B = [[0, 20], [20, 30], [30, 40], [40, 60], [60, 80], [80, 100]], CHIP_ROWS = ["再 1 桿內進洞", "再 2 桿", "再 3 桿", "再 4 桿以上"];
  const chip = D => { const roles = cfg().roles, clubs = Object.keys(roles).filter(c => roles[c] === "chip"), rows = D.S.filter(s => s.shot_type !== "PUTT" && s.shot_type != null && s.to_pin_start_m != null && clubs.includes(s.club)).map(s => [s.to_pin_start_m, D.hole(s.round_id, s.seq).strokes - s.shot_no]);
    const cols = CHIP_B.map(([lo, hi]) => { const rem = rows.filter(([m]) => lo <= m * YD && m * YD < hi).map(([, r]) => Math.max(r, 0)), c = [cnt(rem, r => r <= 1), cnt(rem, r => r === 2), cnt(rem, r => r === 3), cnt(rem, r => r >= 4)], m = rem.length ? pround(mean(rem), 2) : null;
      return { label: lo ? `${lo}–${hi}` : `${hi} 內`, n: rem.length, mean: m, top: rem.length ? `平均再 ${fx(m, 1)} 桿` : "", sub: `${rem.length} 桿`, p: c.map(x => rem.length ? pround(100 * x / rem.length, 1) : 0), _e: !rem.length }; });
    const table = { head: ["離旗桿（碼）", "桿數"].concat(CHIP_ROWS, ["平均再幾桿"]), rows: cols.map(c => [c.label, c.n].concat(c.p.map(v => c._e ? v + "%" : pctS(v)), [c.mean])) }; cols.forEach(c => { delete c._e; });
    return { id: "chip", title: "切球之後還要幾桿進洞", note: `對象是切球桿（${clubs.join("、")}）在 100 碼內的每一次擊球。「再幾桿進洞」= 該洞總桿 − 這一桿是該洞第幾筆紀錄；前面如果有沒被手錶記錄到的擊球，這個數字會偏高。每一欄的機率加總為 100%。`, kind: "heat", data: { cols, rows: CHIP_ROWS, xlabel: "切球前離旗桿（碼）" }, table }; };

  /* ---- 打壞 ---- */
  const MIS = () => cfg().MIS;
  const fullSwing = D => { const roles = cfg().roles, rows = []; byDate(D.R).forEach(r => D.S.forEach(s => { if (s.round_id !== r.round_id || ["CHIP", "RECOVERY", "PUTT"].includes(s.shot_type) || s.shot_type == null || s.distance_yd == null || roles[s.club] !== "full") return; rows.push([r.round_id, r.date, r.course, s.club, s.distance_yd]); }));
    const by = grp(rows, x => x[3]), med = {}; by.forEach((a, c) => { med[c] = median(a.map(x => x[4])); }); return rows.map(r => r.concat([r[4] < MIS() * med[r[3]]])); };
  const mishit_trend = D => { const by = grp(fullSwing(D), x => x[1] + "\u0000" + x[2]), rows = [...by].sort((a, b) => a[0] < b[0] ? -1 : a[0] > b[0] ? 1 : 0).map(([k, a]) => { const [d, c] = k.split("\u0000"); return { d, c, v: 100 * cnt(a, x => x[5]) / a.length, n: a.length }; }).filter(x => x.n >= 10);
    const data = rows.map((x, i) => ({ date: x.d, course: x.c, v: pround(x.v, 1), measured: true, extra: `${x.n} 桿`, avg: avg5(rows, i, "v") }));
    const sec = { id: "mishit-trend", title: "每場的打壞率", note: `打壞的定義：全揮桿球桿的擊球距離低於該桿整體中位數的 ${Math.trunc(MIS() * 100)}%。每場至少 10 桿全揮桿才列入。折線是最近 5 場的移動平均。`, kind: "trend", data,
      table: { head: ["日期", "球場", "全揮桿桿數", "打壞率 %", "近 5 場平均"], rows: data.map(d => [d.date, d.course, d.extra, d.v, d.avg || ""]) }, opts: { unit: "%", step: 5, plain: true } };
    return addTrend(sec, " 個百分點"); };
  const mishit_club = D => { const C = cfg(), G = { [C.DRIVER]: "一號木桿", [C.FAIRWAY]: "鐵木桿" }, RL = ["一號木桿", "鐵木桿", "7 鐵到 P 桿"], q = d => `${d.slice(0, 4)} Q${Math.floor((+d.slice(5, 7) - 1) / 3) + 1}`, by = {};
    fullSwing(D).forEach(x => { const k = q(x[1]), g = G[x[3]] || "7 鐵到 P 桿"; ((by[k] = by[k] || {})[g] = by[k][g] || []).push(x[5]); });
    const cols = Object.keys(by).sort().map(k => { const all = [].concat(...Object.values(by[k])); return { label: k, n: all.length, top: `整體 ${fx(100 * cnt(all, b => b) / all.length, 0)}%`, sub: `${all.length} 桿`, p: RL.map(g => by[k][g] && by[k][g].length ? pround(100 * cnt(by[k][g], b => b) / by[k][g].length, 1) : 0), ns: RL.map(g => (by[k][g] || []).length), _h: RL.map(g => !!(by[k][g] && by[k][g].length)) }; });
    const table = { head: ["季", "桿數"].concat(RL.map(g => `${g} 打壞率（桿數）`)), rows: cols.map(c => [c.label, c.n].concat(c.p.map((v, i) => `${c._h[i] ? pf(v) : v}%（${c.ns[i]}）`))) }; cols.forEach(c => { delete c._h; });
    return { id: "mishit-club", title: "各球桿的打壞率（按季）", note: `每格是該季該球桿的打壞率（距離低於該桿中位數的 ${Math.trunc(MIS() * 100)}%）。樣本數見數字表；一格少於 20 桿時不要下結論。`, kind: "heat", data: { cols, rows: RL, xlabel: "" }, table }; };

  /* 每一張至少要幾場：趨勢圖 3 場、和「最近 10 場」比的要 11 場、分布圖 3 場 */
  const n3 = D => Math.max(0, 3 - nRounds(D)), n11 = D => Math.max(0, cfg().RECENT + 1 - nRounds(D));
  reg("putt-holes", putt_holes, n11); reg("club-recent", club_recent, n11); reg("seq-cost", seq_cost, n3); reg("mishit-trend", mishit_trend, n3); reg("mishit-club", mishit_club, n3);
  reg("seq-club", seq_club, n3); reg("seq-chain", seq_chain, n3); reg("chip", chip, n3); reg("score-par-dist", score_par, n3);
  reg("length-par3", lengthSec(3, "三桿洞", [[0, 120], [120, 150], [150, 180], [180, 999]]), n3); reg("length-par4", lengthSec(4, "四桿洞", [[0, 300], [300, 330], [330, 360], [360, 400], [400, 999]]), n3);
  reg("length-par5", lengthSec(5, "五桿洞", [[0, 430], [430, 470], [470, 510], [510, 999]]), n3); reg("blowup", blowup, n3); reg("putt-trend", plain(putt_trend, " 推"), n3); reg("putt-share", plain(putt_share, " 個百分點"), n3);
  reg("putt-par", putt_par, n3); reg("putt-approach", putt_approach, n3); reg("putt-course", putt_course, n3);
  LOCAL.MORE = ["putt-holes", "club-recent", "seq-cost", "mishit-trend", "mishit-club", "seq-club", "seq-chain", "chip", "chip-once", "score-par-dist", "length-par3", "length-par4", "length-par5", "blowup", "putt-trend", "putt-share", "putt-par", "putt-approach", "putt-course"];
})();
