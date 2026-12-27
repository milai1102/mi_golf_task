/* 連續兩桿都罰桿（第 2 桿 OB、第 3 桿下水…）：手機的紀錄轉成場次紀錄時，罰桿一次都不能少（2026-12-27，以前後一桿把前一桿的蓋掉，明細多一個「?」）。
   同一份手機紀錄走兩條路——網頁 myrounds.js 的 toRaw、Python ingest_caddie.py 的 one——逐欄一樣，罰桿加起來＝記的、漏記 0。
   用法：node tests/penmove_node.js（要先有 reports/） */
const fs = require("fs"), path = require("path"), vm = require("vm"), os = require("os"), cp = require("child_process"), ROOT = path.join(__dirname, "..");
const REPORT = JSON.parse(/const REPORT = (\{.*?\});\n/s.exec(fs.readFileSync(path.join(ROOT, "reports/index.html"), "utf8"))[1]), mem = {}, ctx = { REPORT, console, localStorage: { getItem: k => k in mem ? mem[k] : null, setItem: (k, v) => { mem[k] = String(v); }, removeItem: k => { delete mem[k]; } } };
vm.createContext(ctx); vm.runInContext(fs.readFileSync(path.join(ROOT, "src/web/myrounds.js"), "utf8") + ";this.MYR=MYR;", ctx); const MYR = ctx.MYR, cc = REPORT.cc;
const T0 = 1798250000000, S = (hz, pens) => hz.map((h, i) => Object.assign({ p: [360, 560 - i * 60], c: i ? "7鐵" : "一號木桿", t: T0 + i * 60000, f: [25.1166 + i * 0.0005, 121.3251 + i * 0.0004, 5, 1], l: i ? "R" : "T" }, h ? { hz: h, pen: pens ? pens[i] : { W: 1, O1: 1, O2: 2 }[h] } : {}));
/* 每一洞：每一桿的結果；最後一桿有罰桿的留在自己身上 */
const CASES = { 1: ["", "O1", "W", ""], 2: ["O2", "W"], 3: ["W", "W", "W", "", ""], 4: ["", "O1", "O2", "W"], 5: ["", "W", "", "O1", ""], 6: ["O1", "O1"], 7: ["", "", ""] };
const holes = {}, PEN = { W: 1, O1: 1, O2: 2 }; let bad = 0; const ck = (n, a, b) => { const ok = JSON.stringify(a) === JSON.stringify(b); console.log(ok ? "OK " : "BAD", n, ok ? "" : JSON.stringify(a) + " ≠ " + JSON.stringify(b)); if (!ok) bad++; };
Object.entries(CASES).forEach(([h, z]) => { const p = z.reduce((a, x) => a + (PEN[x] || 0), 0); holes[`八里|0|${h}`] = { s: S(z), on: z.length + p, putts: 2, steps: 5, st: T0 + 600000 }; });
const js = MYR.toRaw(cc, MYR.holeIdx(cc), "2026-12-26", JSON.parse(JSON.stringify(holes)), new Set())["八里"];
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), "pen_")), code = `import sys,json;sys.path.insert(0,'src');import ingest_caddie as I;I.one({}, {'day':'2026-12-26','holes':json.load(open(sys.argv[1],encoding='utf-8'))})`;
fs.writeFileSync(path.join(tmp, "in.json"), JSON.stringify(holes)); cp.execFileSync("python3", ["-c", code, path.join(tmp, "in.json")], { cwd: ROOT, env: Object.assign({}, process.env, { MI_CADDIE_OUT: tmp }), stdio: ["ignore", "ignore", "inherit"] });
const py = JSON.parse(fs.readFileSync(path.join(tmp, "2026-12-26_八里.json"), "utf8")), R = MYR.rowsOf(cc, js), pick = v => v.shots.map(s => [s.club, s.lie || null, s.pen || 0, s.lat, s.lon]);
Object.entries(CASES).forEach(([h, z]) => { const k = Object.keys(js.holes).find(x => x.endsWith("_" + h)), want = z.reduce((a, x) => a + (PEN[x] || 0), 0), row = R.h.find(x => x[1] === +h), sum = v => v.shots.reduce((a, s) => a + (s.pen || 0), 0);
  ck(`第 ${h} 洞 ${z.map(x => x || "－").join(" ")}：網頁和 Python 逐桿一樣`, pick(js.holes[k]), pick(py.holes[k])); ck(`第 ${h} 洞：罰 ${want} 桿一次都沒少`, [sum(js.holes[k]), sum(py.holes[k]), row[9] || 0], [want, want, want]); ck(`第 ${h} 洞：沒有多的「?」`, row[8], 0); });
fs.rmSync(tmp, { recursive: true }); console.log(bad ? `有 ${bad} 項沒過` : "全部通過"); process.exit(bad ? 1 : 0);
