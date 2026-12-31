/* 備註唸一句 → 球桿、次數（src/web/swing/note.js 的 NOTE.parse、line、piece）。node tests/note_node.js；例子是使用者真的寫過、唸過的備註（語音聽錯的字也在裡面） */
const fs = require("fs"), S = fs.readFileSync(__dirname + "/../src/web/swing/note.js", "utf8"), ST = {}; let mem = {}; const localStorage = { getItem: k => (k in mem ? mem[k] : null), setItem: (k, v) => { mem[k] = v; } };
const NOTE = new Function("ST", "localStorage", S + "\nreturn NOTE;")(ST, localStorage); let bad = 0; const eq = (n, a, b) => { const ok = JSON.stringify(a) === JSON.stringify(b); if (!ok) bad++; console.log((ok ? "ok   " : "FAIL ") + n, ok ? "" : JSON.stringify(a) + " 要 " + JSON.stringify(b)); };
[["A, 大約20碼，5次", "A", 5], ["A杆40-60碼，4次", "A", 4], ["P,2次，90碼", "P", 2], ["8號鐵桿兩次第一次120第二次大概90左右吧", "8i", 2], ["三號木桿兩次150到160", "3W", 2], ["鐵木乾兩次130到150", "H", 2], ["三號木桿兩次160到170左右", "3W", 2], ["6號鐵桿兩次大概140和110", "6i", 2],
 ["1號木桿第一球是大右曲，第二球就比較正常，180附近", "1W", null], ["7號鐵桿兩隻大概140", "7i", 2], ["鐵木桿兩次感覺沒有打好，但測出來居然還有150", "H", 2], ["這個是A肝打了五次大概是50到60而已，但是這個估算的距離全部都是錯的，而且錯的很離譜", "A", 5],
 ["1號木桿兩次大概170 180附近吧", "1W", 2], ["3號木桿兩次打得蠻遠的應該有170上下", "3W", 2], ["這是A肝，打了五次", "A", 5], ["1號木桿打兩次地衣球偏右第二球在左邊打得很好，可惜沒有找出軌跡", "1W", 2],
 ["一號木桿兩次一百六大右曲", "1W", 2], ["木桿兩次", null, 2], ["小明 一號木", "1W", null], ["9 號鐵桿三次", "9i", 3], ["五號木 1 次", "5W", 1], ["7 鐵兩次 大右曲", "7i", 2], ["7i 3次", "7i", 3], ["五十四度十二次", "54°", 12], ["60度切球四球", "60°", 4], ["劈起桿五次", "P", 5], ["混合桿兩次", "H", 2], ["駕駛一號木兩支", "1W", 2],
 ["", null, null], ["大右曲", null, null], ["Happy", null, null], ["小明第二次比較好", null, null], ["３號木桿２次", "3W", 2], ["七號桿兩次", "7i", 2], ["1W两次", "1W", 2], ["PAR 3 發球", null, null], ["風很大 180 碼", null, null]
].forEach(([t, c, n]) => { const r = NOTE.parse(t); eq(t || "（空的）", [r.club, r.cnt], [c, n]); });
eq("一行：點的球桿、次數寫在前面", NOTE.line({ club: "3W", cnt: 2, txt: "大右曲" }), "3W・2 次 大右曲"); eq("一行：描述裡講過的不重複", NOTE.line({ club: "3W", cnt: 2, txt: "三號木桿兩次大右曲" }), "三號木桿兩次大右曲"); eq("一行：只點球桿", NOTE.line({ club: "7i", txt: "" }), "7i"); eq("一行：改過次數就寫改過的", NOTE.line({ club: "A", cnt: 4, txt: "A桿五次" }), "4 次 A桿五次");
eq("可以點的字：名字、球路，不要球桿、次數、碼數", NOTE.piece("小明 三號木桿兩次大概160碼 大右曲"), ["小明", "大右曲"]); NOTE.learn("小明 大右曲"); NOTE.learn("阿華 7鐵兩次"); eq("最近用的在前面", NOTE.words(), ["阿華", "小明", "大右曲"]);
/* 從桿弟錄的：第一行「南寶 B 第 5 洞・開球區」先寫好（使用者 2026-12-26） */ const LC = "南寶 A 第 5 洞・開球區", sp = (n, v, l, w) => eq("第一行 " + n, NOTE.split(v, l), w);
sp("沒動，下一行接著寫", LC + "\n三號木桿兩次", LC, { loc: LC, txt: "\n三號木桿兩次" }); sp("寫在同一行", LC + " 大右曲", LC, { loc: LC, txt: " 大右曲" }); sp("改了洞號", "南寶 A 第 6 洞・開球區\n大右曲", LC, { loc: "南寶 A 第 6 洞・開球區", txt: "\n大右曲" }); sp("刪掉開球區", "南寶 A 第 5 洞\n大右曲", LC, { loc: "南寶 A 第 5 洞", txt: "\n大右曲" });
sp("整個刪掉", "7 鐵兩次", LC, { loc: null, txt: "7 鐵兩次" }); sp("全空", "", LC, { loc: null, txt: "" }); sp("不是從桿弟錄的，寫什麼都不動", "第 3 洞 大右曲", null, { loc: null, txt: "第 3 洞 大右曲" }); sp("剩幾碼", "揮皇 第 12 洞・剩 90 碼\n", "揮皇 第 12 洞・剩 135 碼", { loc: "揮皇 第 12 洞", txt: "\n" });
sp("改了洞號，後面的剩幾碼不要", "礁溪 第 16 洞・剩 64 碼\n", "礁溪 第 15 洞・剩 64 碼", { loc: "礁溪 第 16 洞", txt: "\n" }); sp("只有球場，沒動", "礁溪\n大右曲", "礁溪", { loc: "礁溪", txt: "\n大右曲" }); sp("只有球場，自己補第幾洞", "礁溪 第 16 洞\n大右曲", "礁溪", { loc: "礁溪 第 16 洞", txt: "\n大右曲" });
console.log(bad ? `失敗 ${bad}` : "全部通過"); process.exit(bad ? 1 : 0);
