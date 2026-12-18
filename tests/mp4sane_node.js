/* 影片檔的內容對不對得上檔頭（SWING.mp4Sane）：node tests/mp4sane_node.js 影片.mp4 [更多…]
   每個檔印 ok／壞在哪一格。2026-12-18 上場那兩段整段黑的（錄影保險救回來、影片庫存壞了）要是 false，其他正常的要是 true。 */
const fs = require("fs"), path = require("path");
global.SWING = {};
eval(fs.readFileSync(path.join(__dirname, "../src/web/swing/clip.js"), "utf8"));
(async () => { let bad = 0;
  for (const f of process.argv.slice(2)) { const buf = fs.readFileSync(f); const parts = []; for (let p = 0; p + 8 <= buf.length;) { let sz = buf.readUInt32BE(p); const t = buf.toString("latin1", p + 4, p + 8); if (sz === 1) sz = Number(buf.readBigUInt64BE(p + 8)); else if (sz === 0) sz = buf.length - p; if (sz < 8) break; if (t === "ftyp" || t === "moov") parts.push(buf.subarray(p, p + sz)); p += sz; }
    const r = await SWING.mp4Sane(new Uint8Array(Buffer.concat(parts)), async (o, n) => new Uint8Array(buf.subarray(o, o + n)), buf.length); console.log(path.basename(f), JSON.stringify(r)); if (r.ok === false) bad++; }
  console.log("壞的", bad); })();
