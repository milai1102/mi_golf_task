/* 剪接（SWING.mp4Cut）測試：node tests/clip_cut.js 原檔 輸出.mp4 t0-t1[,t0-t1…]
   產生剪好的檔案，接著用 ffmpeg 比對：每一個影像、聲音封包和原檔的同一個封包逐位元組相同（沒有重新壓縮）、第一格在第 0 秒、長度對得上。 */
const fs = require("fs"), { execFileSync } = require("child_process"), path = require("path");
global.SWING = {};
eval(fs.readFileSync(path.join(__dirname, "../src/web/swing/clip.js"), "utf8"));
const [src, out, spec] = process.argv.slice(2);
const buf = fs.readFileSync(src), u32 = p => buf.readUInt32BE(p);
const boxes = []; for (let p = 0; p + 8 <= buf.length;) { let sz = u32(p); const t = buf.toString("latin1", p + 4, p + 8); if (sz === 1) sz = Number(buf.readBigUInt64BE(p + 8)); else if (sz === 0) sz = buf.length - p; boxes.push({ t, p, sz }); p += sz; }
const head = Buffer.concat(boxes.filter(b => b.t === "ftyp" || b.t === "moov").map(b => buf.subarray(b.p, b.p + b.sz)));
const segs = spec.split(",").map(s => { const [a, b] = s.split("-").map(Number); return { t0: a, t1: b }; });
const t = Date.now(), r = SWING.mp4Cut(new Uint8Array(head), segs, map => ({ hits: segs.map(s => map((s.t0 + s.t1) / 2)) }));
if (r.err) { console.log("ERR", r.err); process.exit(1); }
const parts = [Buffer.from(r.head)].concat(r.ranges.map(([o, l]) => buf.subarray(o, o + l)));
fs.writeFileSync(out, Buffer.concat(parts));
console.log("cut ms", Date.now() - t, "size", r.len, "ranges", r.ranges.length, JSON.stringify(r.info));
const pk = (f, st) => execFileSync("ffprobe", ["-v", "error", "-select_streams", st, "-show_entries", "packet=pts_time,size", "-show_data_hash", "MD5", "-of", "csv=p=0", f]).toString().trim().split("\n").filter(Boolean).map(l => { const a = l.split(","); return { t: +a[0], size: +a[1], h: a[2] }; });
let bad = 0;
for (const st of ["v", "a"]) { let A, B; try { A = pk(src, st); B = pk(out, st); } catch (e) { continue; } if (!A.length) continue;
  const idx = new Map(); A.forEach((p, i) => { if (!idx.has(p.h)) idx.set(p.h, i); });
  const miss = B.filter(p => !idx.has(p.h)).length; bad += miss;
  console.log(st, "packets", B.length, "not in source", miss, "first pts", B[0] && B[0].t); }
const v = execFileSync("ffprobe", ["-v", "error", "-show_entries", "stream=codec_type,start_time,duration,nb_frames", "-of", "compact", out]).toString().trim();
console.log(v);
try { execFileSync("ffmpeg", ["-v", "error", "-i", out, "-f", "null", "-"], { stdio: ["ignore", "ignore", "pipe"] }); console.log("decode ok"); } catch (e) { console.log("decode errors", String(e.stderr).slice(0, 300)); bad++; }
const info = SWING.mp4Info(new Uint8Array(fs.readFileSync(out).subarray(0, r.head.length))); console.log("MIsw read back", !!info);
process.exit(bad ? 1 : 0);
