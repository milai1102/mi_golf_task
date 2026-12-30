/* 切球「有沒有打到球」的純計算（src/web/swing/hitchk.js 的 SWING.hitJudge、SWING.tjOdd）用合成畫格測：
   打走（球在站姿時在、擊球後不見）→ 算；一直在（晃桿、擦臉）→ 不算；撥到旁邊（球移了幾十公分還在）→ 不算；被桿頭擋一下又出現 → 不算；
   切球的軌跡球速、距離超出範圍→ 不給答案。
   用法（repo 根目錄）：node tests/hitchk_node.js */
const fs = require("fs"), path = require("path");
const SWING = { CFG: {} };
eval(fs.readFileSync(path.join(__dirname, "../src/web/swing/hitchk.js"), "utf8"));
const W = 200, H = 200, hb = 500, gx = 100, gy = 110;
const frame = balls => { const g = new Uint8Array(W * H); for (let i = 0; i < g.length; i++) g[i] = 90 + ((i * 7919) % 11); for (const [bx, by] of balls) for (let y = by - 6; y <= by + 6; y++) for (let x = bx - 6; x <= bx + 6; x++) if (Math.hypot(x - bx, y - by) <= 5.5) g[y * W + x] = 230; return g; };
const run = fn => { const F = [], ts = []; for (let t = 9.9; t <= 11.9; t += 1 / 15) { F.push(frame(fn(t))); ts.push(t); } return SWING.hitJudge(F, ts, W, H, gx, gy, hb, { addr: 10, feet: [-40, 170], last: true }); };
let bad = 0; const ok = (name, got, want) => { const pass = got === want; if (!pass) bad++; console.log((pass ? "OK  " : "NG  ") + name + "：" + got); };
ok("打走", run(t => (t < 10.6 ? [[105, 112]] : [])).ok, true);
ok("一直在（晃桿）", run(() => [[105, 112]]).ok, false);
ok("撥到旁邊", run(t => (t < 10.6 ? [[105, 112]] : [[135, 112]])).ok, false);
ok("被擋一下又出現", run(t => (t > 10.6 && t < 10.9 ? [] : [[105, 112]])).ok, false);
ok("沒有球", run(() => []).ok, false);
ok("站姿一開始就不見（站姿 0.03 秒）", run(t => (t < 10.03 ? [[105, 112]] : [])).ok, false);
{ const F = [], ts = []; for (let t = 9.9; t <= 11.9; t += 1 / 15) { const g = frame([[105, 112], [150, 112]]); if (t < 10.6) for (let y = 128; y <= 132; y++) for (let x = 118; x <= 122; x++) g[y * W + x] = 140; F.push(g); ts.push(t); }
  ok("切球：暗的小點不見、亮的球都在 → 不算", SWING.hitJudge(F, ts, W, H, gx, gy, hb, { addr: 10, feet: [-40, 170], last: true }).ok, false); }
{ const F = [], ts = []; for (let t = 9.9; t <= 11.9; t += 1 / 15) { F.push(frame(t < 10.6 ? [[105, 112], [150, 120]] : [[150, 120]])); ts.push(t); }
  const rF = SWING.hitJudge(F, ts, W, H, gx, gy, hb, { addr: 10, feet: [30, 900], last: true, full: true, hit: 10.6 }); ok("全揮桿：球堆最亮的一直在，但腳前的球在擊球時不見 → 打到", rF.ok, true); }
{ const F = [], ts = []; for (let t = 9.9; t <= 11.9; t += 1 / 15) { F.push(frame([[105, 112]])); ts.push(t); } const r = SWING.hitJudge(F, ts, W, H, gx, gy, hb, { addr: 10, feet: [30, 900], last: true, full: true, hit: 10.6 }); ok("全揮桿：腳前很亮的球一直在 → 確定空揮（sure）", r.sure, 1); }
{ const F = [], ts = []; for (let t = 9.9; t <= 11.9; t += 1 / 15) { const g = frame([[105, 112]]); if (t < 10.6) for (let y = 126; y <= 134; y++) for (let x = 116; x <= 124; x++) g[y * W + x] = 140; F.push(g); ts.push(t); } const r = SWING.hitJudge(F, ts, W, H, gx, gy, hb, { addr: 10, feet: [30, 900], last: true, full: true, hit: 10.6 }); ok("全揮桿：亮的一直在、暗的在擊球時不見 → 不確定", !!r.sure, false); }
{ const F = [], ts = []; for (let t = 9.9; t <= 12.5; t += 1 / 15) { F.push(frame(t < 11.5 ? [[105, 112]] : [])); ts.push(t); } const r = SWING.hitJudge(F, ts, W, H, gx, gy, hb, { addr: 10, feet: [30, 900], last: true, full: true, hit: 10.6 }); ok("全揮桿：擊球 0.9 秒後才不見（走過去擋住）→ 確定空揮", r.sure, 1); }
ok("切球：擊球 1 秒以後才不見（撥球）", SWING.hitJudge(...(() => { const F = [], ts = []; for (let t = 9.9; t <= 12.5; t += 1 / 15) { F.push(frame(t < 11.4 ? [[105, 112]] : [])); ts.push(t); } return [F, ts]; })(), W, H, gx, gy, hb, { addr: 10, feet: [-40, 170], last: true, hit: 10.2 }).ok, false);
/* 白鞋頭（2026-12-24 17:53）：球被桿頭擋住，站姿時只看到兩腳旁邊的白鞋，抬腳就「不見」→ 不算；真的球離兩腳中間至少 0.3 個站姿高度 */
ok("切球：兩腳旁邊的白鞋頭動了 → 不算", (() => { const F = [], ts = []; for (let t = 9.9; t <= 11.9; t += 1 / 15) { F.push(frame(t < 10.6 ? [[90, 112]] : [])); ts.push(t); } return SWING.hitJudge(F, ts, W, H, gx, gy, hb, { addr: 10, feet: [30, 140], last: true }).ok; })(), false);
/* 橘色的球：切球的灰階紅色也算，和草地差得比較多；全揮桿照舊只看亮度 */
{ const px = [240, 90, 60, 100, 120, 70], a = SWING.ballGray(px, 2, 3, 1), b = SWING.ballGray(px, 2, 3, 0); ok("橘球：切球看紅色差很多", a[0] - a[1] > 100, true); ok("橘球：全揮桿照舊看亮度", b[0] - b[1] < 30, true); }
/* 全揮桿的桃紅球：亮度看不出來（草一直在＝空揮），紅比綠多的那一張看得到球在擊球時不見 → 救回來；球一直在 → 照舊空揮 */
{ const go = away => { const F = [], FR = [], ts = []; for (let t = 9.9; t <= 11.9; t += 1 / 15) { F.push(frame([[105, 112]])); const g = new Uint8Array(W * H); if (!away || t < 10.6) for (let y = 114; y <= 126; y++) for (let x = 114; x <= 126; x++) if ((x - 120) ** 2 + (y - 120) ** 2 < 36) g[y * W + x] = 180; FR.push(g); ts.push(t); } const A = [ts, W, H, gx, gy, hb, { addr: 10, feet: [30, 900], last: true, full: true, hit: 10.6 }]; return SWING.hitRed(SWING.hitJudge(F, ...A), FR, ...A); };
  const a = go(true), b = go(false); ok("全揮桿：桃紅球在擊球時不見 → 打到了", a.ok === true && a.col === 1 && Math.abs(a.td - 10.6) < 0.1, true); ok("全揮桿：桃紅球一直在 → 還是空揮", b.ok, false); }
/* 先空揮再打：兩桿切球（空揮 10.0、真的 10.6），兩桿看到的都是 10.6 球不見 → 只留一桿、擊球在 10.6 */
(async () => { const mk = (hit, top) => ({ chip: true, t0: hit - 1.8, t1: hit + 1.8, keys: { addr: hit - 0.7, take: hit - 0.5, top, hit, fin: hit + 0.4 } }), A = mk(10.0, 9.8), B = mk(10.62, 10.4), D = { swings: [A, B], rejected: [] };
  const P = await SWING.hitPost(D, S => ({ ok: true, td: 10.6 }), { dur: 30 });
  ok("先空揮再打：只留一桿", D.swings.length, 1); ok("先空揮再打：留下擊球最接近球不見的那一桿", Math.abs(D.swings[0].keys.hit - 10.6) < 0.05, true); ok("先空揮再打：寫進 rejected", /同一桿/.test(D.rejected[0] && D.rejected[0].why), true);
  const C = mk(20.0, 19.8), D2 = { swings: [C], rejected: [] }; await SWING.hitPost(D2, S => ({ ok: true, td: 20.65 }), { dur: 30 }); ok("空揮那一下抓到的一桿移到真的擊球", D2.swings[0].keys.hit, 20.65);
  const mf = hit => ({ t0: hit - 1.8, t1: hit + 3, keys: { addr: hit - 1, take: hit - 0.8, top: hit - 0.3, hit, fin: hit + 0.8 } }), at = [0.5, 0.8, 0.3];
  const D3 = { swings: [mf(7), mf(14), mf(21)], rejected: [] }; await SWING.hitPost(D3, S => ({ ok: false, why: "一直在", stay: 1, sure: 1, c: 72, at }), { dur: 25 }); ok("只有空揮的影片（三桿都確定空揮）→ 0 桿", D3.swings.length, 0);
  const D4 = { swings: [mf(7), mf(14), mf(21)], rejected: [] }; await SWING.hitPost(D4, S => S.keys.hit === 14 ? { ok: true, td: 14, at } : { ok: false, why: "一直在", stay: 1, sure: S.keys.hit === 7 ? 1 : 0, c: S.keys.hit === 7 ? 72 : 45, at }, { dur: 25 }); ok("確定空揮拿掉、打到的留著、後面沒有確認的不確定那一桿留著", D4.swings.map(S => S.keys.hit).join(","), "14,21");
  const D5 = { swings: [mf(7), mf(50)], rejected: [] }; await SWING.hitPost(D5, S => ({ ok: false, why: "一直在", stay: 1, sure: 0, c: 50, at }), { dur: 60 }); ok("不確定的空揮、後面沒有打到的 → 都留著", D5.swings.length, 2);
  /* 墊子上不會動的亮點（2026-12-22，1658 第 1 桿）：亮點 a（51）、球 b（33，擊球時不見）；後面那一桿打到球之後亮點還在 → 第 1 桿是打到、留著。亮點換成腳前真的球（後面那一桿它才不見）→ 還是空揮 */
  const T6 = (x, y, c, why) => ({ x, y, c, why, s: [] }), box = [100, 100, 400, 400], e6 = second => ({ D: { swings: [mf(20), mf(45)], rejected: [] }, jg: S => S.keys.hit === 20 ? { ok: false, why: "一直在", stay: 1, sure: 0, c: 66, hb: 700, box, at, tries: [T6(288, 236, 66, "一直在"), T6(350, 279, 33, "ok")] } : { ok: true, td: 45, c: 44, hb: 700, box: [103, 100, 400, 400], at, tries: second } });
  const D6 = e6([T6(285, 237, 50, "一直在"), T6(340, 280, 44, "ok")]); await SWING.hitPost(D6.D, D6.jg, { dur: 60 }); ok("墊子上的亮點比球亮、打完還在 → 第 1 桿留著", D6.D.swings.length, 2);
  const D7 = e6([T6(285, 237, 50, "ok")]); await SWING.hitPost(D7.D, D7.jg, { dur: 60 }); ok("亮的那一顆後面那一桿才被打走（真的空揮）→ 拿掉", D7.D.swings.length, 1);
  const D8 = e6([T6(320, 300, 50, "一直在"), T6(340, 280, 44, "ok")]); await SWING.hitPost(D8.D, D8.jg, { dur: 60 }); ok("後面那一桿的亮點不在同一個位置 → 照舊拿掉", D8.D.swings.length, 1);
  /* 切球：球不見的那一格和球的位置跟著這一桿走（keys.dep、keys.db），算軌跡用它，不再自己猜（2026-12-22） */
  const cs = { chip: true, t0: 8, t1: 12, keys: { addr: 9.2, take: 9.5, top: 9.9, hit: 10, fin: 10.5 } }, D9 = { swings: [cs], rejected: [] }; await SWING.hitPost(D9, () => ({ ok: true, td: 10.07, c: 110, at, x: 200, y: 250, box: [300, 1400, 600, 480], WH: [1080, 1920], tries: [] }), { dur: 20 }); ok("切球：keys.dep、keys.db", [cs.keys.dep, +(cs.keys.db[0] * 1080).toFixed(0), +(cs.keys.db[1] * 1920).toFixed(0), cs.keys.hit].join(","), "10.07,500,1650,10");
  /* 球在人的哪一邊（2026-12-27 1139）：雙手差不多在腳的正上方時看雙手在臀部的哪一邊；雙手離腳夠遠的照舊 */
ok("小切：雙手在腳正上方、在臀部右邊 → 右邊", SWING.sideOf({ wd: [0.269, 0.54], ft: [0.283, 0.75], x: 0.45 }, 0.5625, 0.38), 1);
ok("左打：雙手在腳左邊很多 → 左邊", SWING.sideOf({ wd: [0.6, 0.54], ft: [0.7, 0.75], x: -0.5 }, 0.5625, 0.38), -1);
/* 手幾乎不送的小切：上桿抬 0.24、之後停在差不多高 → 有候選；一直站著、整支舉過肩 → 沒有 */
{ const Z = f => { const o = []; for (let t = 0; t < 12; t += 0.2) o.push({ t, h: f(t), ft: [0.28, 0.75], wd: [0.27, 0.54], x: 0.45 }); return o; };
  ok("小切候選：1 個、在抬手那裡", SWING.chipSeek(Z(t => (t < 7.7 ? -0.3 : t < 8.1 ? -0.06 : -0.1)), 12).map(S => S.keys.top.toFixed(1)).join(), "7.8"); ok("一直站著：沒有候選", SWING.chipSeek(Z(() => -0.3), 12).length, 0); ok("全揮（舉過肩）：不當小切", SWING.chipSeek(Z(t => (t < 7.7 ? -0.3 : 1.2)), 12).length, 0); }
/* 聲音很小（10–18 倍）的一桿，同一段別的桿聽得很清楚：球要馬上不見才算（2026-12-30 1257 第 3 桿、12-17 165222） */
const quiet = async (nm, r, snd, want) => { const S = h => ({ keys: { hit: h, addr: h - 1 } }), A = S(10), B = S(20), D = { swings: [A, B], rejected: [] }, J = new Map([[A, r], [B, { ok: true, td: 20.07, c: 100, tries: [], at: [0.5, 0.8, 0.4] }]]); await SWING.hitPost(D, x => J.get(x), { dur: 30, snd: x => (x === A ? snd : 300) }); ok(nm, D.swings.length, want); };
(async () => { const at = [0.5, 0.8, 0.4]; await quiet("聲音 14 倍、球 0.53 秒後才不見 → 空揮", { ok: true, td: 10.53, c: 30.7, tries: [], at }, 14.8, 1); await quiet("聲音 14 倍、一直又出現 → 空揮", { ok: false, why: "又出現、太晚才不見", tries: [], at }, 14.8, 1); await quiet("聲音 14 倍、球馬上不見 → 打得很輕，留著", { ok: true, td: 10.07, c: 60, tries: [], at }, 14.4, 2); await quiet("聲音 14 倍、看不清楚 → 留著", { ok: null, why: "畫格不夠", tries: [], at }, 14.4, 2); await quiet("聲音 25 倍、球晚一點不見 → 留著", { ok: true, td: 10.53, c: 60, tries: [], at }, 25, 2);
console.log(bad ? `${bad} 項不對` : "全部對"); process.exit(bad ? 1 : 0); })();
const q = (v, yd, d) => ({ speed: v, carry_yd: yd, pts: [[0.05, 100 + d * 500, 100]], inl: [1] });
ok("軌跡：正常的切球", SWING.tjOdd(q(15, 25, 0.1), [100, 100], 500), null);
ok("軌跡：球速 68 m/s", !!SWING.tjOdd(q(68, 239, 0.1), [100, 100], 500), true);
ok("軌跡：90 碼", !!SWING.tjOdd(q(28, 90, 0.1), [100, 100], 500), true);
ok("軌跡：切球起飛角 59°（只看到往上那一段）", !!SWING.tjOdd(Object.assign(q(8, 6, 0.1), { elev: 59 }), [100, 100], 500), true); ok("軌跡：站姿像一號木的「切球」（球離腳 0.68 個站姿高度）", !!SWING.tjOdd(Object.assign(q(12, 16, 0.1), { rho: 0.68 }), [100, 100], 500), true); ok("軌跡：球離腳 0.46", SWING.tjOdd(Object.assign(q(14, 22, 0.1), { rho: 0.46 }), [100, 100], 500), null); ok("軌跡：切球起飛角 45°", SWING.tjOdd(Object.assign(q(14, 22, 0.1), { elev: 45 }), [100, 100], 500), null);
ok("軌跡：第一個點離球 0.8 個站姿高度（預設不用）", SWING.tjOdd(q(15, 25, 0.8), [100, 100], 500), null);
SWING.CFG.hitCfg = { chipD: 0.6 }; ok("軌跡：chipD 0.6 時第一個點離球 0.8", !!SWING.tjOdd(q(15, 25, 0.8), [100, 100], 500), true); SWING.CFG.hitCfg = null; })();
