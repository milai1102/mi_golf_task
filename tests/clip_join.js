/* 接起好幾段剪好的檔（SWING.mp4Join）測試：node tests/clip_join.js 輸出.mp4 原檔A t0-t1[,t0-t1…] 原檔B t0-t1 …
   每一段先用 mp4Cut 剪、再接成一個檔；用 ffmpeg 比對：每一個影像、聲音封包都在原檔裡（沒有重新壓縮）、整個檔解得開、影像和聲音長度差不到 0.1 秒、MIsw 讀得回來。 */
const fs = require("fs"), { execFileSync } = require("child_process"), path = require("path");
global.SWING = {};
eval(fs.readFileSync(path.join(__dirname, "../src/web/swing/clip.js"), "utf8"));
const [out, ...rest] = process.argv.slice(2), srcs = [];
for (let i = 0; i + 1 < rest.length; i += 2) srcs.push({ f: rest[i], segs: rest[i + 1].split(",").map(s => { const [a, b] = s.split("-").map(Number); return { t0: a, t1: b }; }) });
const headOf = buf => { const u32 = p => buf.readUInt32BE(p), bx = []; for (let p = 0; p + 8 <= buf.length;) { let sz = u32(p); const t = buf.toString("latin1", p + 4, p + 8); if (sz === 1) sz = Number(buf.readBigUInt64BE(p + 8)); else if (sz === 0) sz = buf.length - p; bx.push({ t, p, sz }); p += sz; } return Buffer.concat(bx.filter(b => b.t === "ftyp" || b.t === "moov").map(b => buf.subarray(b.p, b.p + b.sz))); };
const t = Date.now(), cuts = srcs.map(s => { const buf = fs.readFileSync(s.f), r = SWING.mp4Cut(new Uint8Array(headOf(buf)), s.segs, map => ({ shots: s.segs.map(g => ({ hit: map((g.t0 + g.t1) / 2) })) })); if (r.err) { console.log("cut ERR", r.err); process.exit(1); } return Buffer.concat([Buffer.from(r.head)].concat(r.ranges.map(([o, l]) => buf.subarray(o, o + l)))); });
const J = SWING.mp4Join(cuts.map(c => new Uint8Array(headOf(c))), at => ({ at, shots: [] }), "join test");
if (J.err) { console.log("join ERR", J.err); process.exit(1); }
fs.writeFileSync(out, Buffer.concat([Buffer.from(J.head)].concat(J.ranges.map(([k, o, l]) => cuts[k].subarray(o, o + l)))));
console.log("join ms", Date.now() - t, "size", J.len, "ranges", J.ranges.length, "at", J.at);
const pk = (f, st) => execFileSync("ffprobe", ["-v", "error", "-select_streams", st, "-show_entries", "packet=pts_time,size", "-show_data_hash", "MD5", "-of", "csv=p=0", f]).toString().trim().split("\n").filter(Boolean).map(l => { const a = l.split(","); return { t: +a[0], size: +a[1], h: a[2] }; });
let bad = 0;
for (const st of ["v", "a"]) { const H = new Set(); let any = false; for (const s of srcs) { try { pk(s.f, st).forEach(p => { H.add(p.h); any = true; }); } catch (e) {} } if (!any) continue; const B = pk(out, st), miss = B.filter(p => !H.has(p.h)).length; bad += miss; console.log(st, "packets", B.length, "not in sources", miss); }
const d = execFileSync("ffprobe", ["-v", "error", "-show_entries", "stream=codec_type,duration", "-of", "csv=p=0", out]).toString().trim().split("\n").map(l => l.split(",")); console.log(d.map(x => x.join(" ")).join(" | "));
const dv = d.find(x => x[0] === "video"), da = d.find(x => x[0] === "audio"); if (dv && da && Math.abs(+dv[1] - +da[1]) > 0.1) { console.log("audio/video length differ"); bad++; }
try { execFileSync("ffmpeg", ["-v", "error", "-i", out, "-f", "null", "-"], { stdio: ["ignore", "ignore", "pipe"] }); console.log("decode ok"); } catch (e) { console.log("decode errors", String(e.stderr).slice(0, 300)); bad++; }
const info = SWING.mp4Info(new Uint8Array(fs.readFileSync(out).subarray(0, J.head.length))); console.log("MIsw", JSON.stringify(info)); if (!info || info.joined !== srcs.length) bad++;
console.log(bad ? "FAIL" : "PASS"); process.exit(bad ? 1 : 0);
