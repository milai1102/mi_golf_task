/* 桿弟頁用球場簡圖時（REPORT.cm），把全部球場照瀏覽器同一套轉法（src/web/caddie/coursedata.js）轉成舊的桿弟資料：
   {data: sec.data（和網頁一樣的順序）, geo: REPORT.geo}。給 tests/cadlib.py 的 report()、scripts/caddie_sheet.py 用。
   用法：node scripts/course_model/caddie_dump.js [reports/caddie.html] > 輸出.json */
const fs = require("fs"), path = require("path"), ROOT = path.join(__dirname, "../..");
const s = fs.readFileSync(process.argv[2] || path.join(ROOT, "reports/caddie.html"), "utf8"), i = s.indexOf("const REPORT = ") + 15;
let depth = 0, j = i; for (; j < s.length; j++) { const c = s[j]; if (c === "{") depth++; else if (c === "}") { depth--; if (!depth) break; } else if (c === '"') { j++; while (s[j] !== '"') { if (s[j] === "\\") j++; j++; } } }
global.REPORT = JSON.parse(s.slice(i, j + 1));
const CD = require(path.join(ROOT, "src/web/caddie/coursedata.js")), data = [], geo = {};
CD.IDX.forEach(x => { const f = path.join(ROOT, "data/course_model", x.s + ".txt"); if (!fs.existsSync(f)) return; const r = CD.toCaddie(CD.parse(fs.readFileSync(f, "utf8")), x); if (!r.course.layouts.length) return; delete r.course._bnd; data.push(r.course); Object.assign(geo, r.geo); });
process.stdout.write(JSON.stringify({ data, geo }));
