/* 揮桿頁：iPhone 網頁錄影是分段的 MP4（moof／mdat，沒有總長度），播不了、找不到揮桿。SWING.defrag 把它重排成一般的 MP4。
   用法：node tests/swing_defrag.js 分段的錄影.mp4 [輸出.mp4]
   檢查：重排後的檔案不能再是分段的（再跑一次要回傳 null）、大小差不多、每一格的長度合理（不能有 Safari 寫的 -1）；有 ffprobe 就印出每一軌的長度和格數，畫面和聲音的長度要對得上。
   一般的影片檔（iPhone 相機 App 錄的 mov）要回傳 null（不動它）。 */
const fs = require("fs"), cp = require("child_process"), src = ["core.js", "ball.js"].map(n => fs.readFileSync(__dirname + "/../src/web/swing/" + n, "utf8")).join(""), i = src.indexOf("const SWING"), j = src.indexOf("})();", i), SW = eval("(" + src.slice(src.indexOf("(() =>", i), j + 4) + ")");
const [f, outF] = process.argv.slice(2); if (!f) { console.log("用法：node tests/swing_defrag.js 分段的錄影.mp4 [輸出.mp4]"); process.exit(1); }
const u = new Uint8Array(fs.readFileSync(f)), t0 = Date.now(), o = SW.defrag(u);
if (!o) { console.log("不是分段的 MP4（不動它）"); process.exit(0); }
const again = SW.defrag(o); let bad = 0;
console.log(`重排：${u.length} → ${o.length} bytes，${Date.now() - t0} ms`);
if (again) { console.log("錯：重排後還是分段的"); bad++; }
if (Math.abs(o.length - u.length) > u.length * 0.02) { console.log("錯：大小差太多"); bad++; }
const out = outF || "/tmp/swing_defrag_out.mp4"; fs.writeFileSync(out, o);
try { const r = JSON.parse(cp.execFileSync("ffprobe", ["-v", "error", "-show_entries", "stream=codec_type,duration,nb_frames", "-of", "json", out]).toString()); const d = r.streams.map(s => +s.duration); r.streams.forEach(s => console.log(`  ${s.codec_type}：${(+s.duration).toFixed(2)} 秒，${s.nb_frames} 格`)); if (d.some(x => !(x > 0)) || Math.max(...d) - Math.min(...d) > 0.5) { console.log("錯：長度不對"); bad++; }  const pk = cp.execFileSync("ffprobe", ["-v", "error", "-select_streams", "v", "-show_entries", "packet=duration_time", "-of", "csv=p=0", out]).toString().trim().split("\n").map(Number), mx = Math.max(...pk); console.log(`  每一格最長 ${(mx * 1000).toFixed(1)} ms`); if (!(mx < 0.2)) { console.log("錯：有一格的長度不合理（Safari 寫的 -1 沒處理掉，播到那裡會卡住）"); bad++; } } catch (e) { console.log("（沒有 ffprobe，略過長度檢查）"); }
console.log(bad ? `失敗 ${bad} 項` : "通過"); process.exit(bad ? 1 : 0);
