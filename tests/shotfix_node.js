/* 影片不能少一桿（docs/2026-12/2026-12-27_影片不能少一桿.md）：node tests/shotfix_node.js（不到 1 秒，用網站的範例影片）
   ① 時間超出檔頭檔尾一點點夾到頭尾，不寫 null ② 已經存著的舊檔（結尾是 null）救得回來 ③ 刪掉的一桿換版重找也對得上，不會多拿掉別桿 */
const fs = require("fs"), path = require("path"), D = path.join(__dirname, ".."); global.SWING = {}; eval(fs.readFileSync(path.join(D, "src/web/swing/clip.js"), "utf8"));
let bad = 0; const ck = (n, c, x) => { console.log((c ? "  OK  " : "  XX  ") + n + (c ? "" : "  → " + JSON.stringify(x))); if (!c) bad++; };
const buf = fs.readFileSync(path.join(D, "tests/fixtures/swing_two.mp4")), P = []; for (let p = 0; p + 8 <= buf.length;) { let z = buf.readUInt32BE(p); const t = buf.toString("latin1", p + 4, p + 8); if (z === 1) z = Number(buf.readBigUInt64BE(p + 8)); if (t === "ftyp" || t === "moov") P.push(buf.subarray(p, p + z)); p += z || buf.length; } const head = new Uint8Array(Buffer.concat(P));
let M = null; const r = SWING.mp4Cut(head, [{ t0: 0, t1: 1e9 }], map => { M = map; return {}; }), end = r.info.segs[0].d, f3 = v => +v.toFixed(3);
ck("整段：檔尾 " + end + " 秒", end > 5, r.err); for (const ms of [2, 20, 150, 1900]) ck(`超出檔尾 ${ms} 毫秒 → 檔尾`, M(end + ms / 1000) === f3(end), M(end + ms / 1000)); ck("超出 3 秒：不是這個檔的時間，照舊 null", M(end + 3) === null, M(end + 3)); ck("比檔頭早一點 → 0", M(-0.05) === 0, M(-0.05)); ck("檔案裡面的照原來的", M(3.21) === 3.21, M(3.21));
let N = null; SWING.mp4Cut(head, [{ t0: 20, t1: 22 }], map => { N = map; return {}; }); ck("剪出來的一段：沒有剪進去的時間照舊 null（不能夾）", N(0.2) === null && N(end - 0.1) === null, [N(0.2), N(end - 0.1)]);
const C = { preHit: 1.8, postHitMax: 7, postChipMax: 4 }, sh = [{ t0: 1, t1: 8, hit: 3 }, { t0: 10, t1: null, hit: 12 }], a = SWING.shotFix(sh, 14.5, C); ck("結尾 null：補到檔尾", a.length === 2 && a[1].t1 === 14.5, a);
ck("結尾 null、離檔尾很遠：最多到擊球後 7 秒（切球 4 秒）", SWING.shotFix([sh[1]], 60, C)[0].t1 === 19 && SWING.shotFix([Object.assign({ chip: true }, sh[1])], 60, C)[0].t1 === 16);
ck("開頭、擊球也是 null：用原檔的擊球時間", (x => x.length === 1 && Math.abs(x[0].t0 - 10.2) < 1e-6 && x[0].t1 === 12.5)(SWING.shotFix([{ t0: null, t1: null, hit: null, srcHit: 12 }], 12.5, C)), 0); ck("什麼時間都沒有的才不要", SWING.shotFix([{ t0: null, t1: null, hit: null }], 12, C).length === 0);
const H = (h, rm) => [...SWING.hitDrop(h, rm)]; ck("刪掉的一桿：差 0.3 秒照樣對到最近的那一桿", H([5, 12.3, 13.2], [12.6]).join() === "1", H([5, 12.3, 13.2], [12.6])); ck("刪兩桿：一對一", H([5, 5.9, 20], [5.1, 5.8]).sort().join() === "0,1"); ck("重找之後沒有那一桿：別桿不受影響", H([5, 20], [12]).length === 0);
console.log(bad ? `失敗 ${bad} 項` : "全部通過"); process.exit(bad ? 1 : 0);
