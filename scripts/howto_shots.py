"""重拍「使用說明」（reports/howto.html）的截圖：reports/howto/*.jpg。
畫面改了之後：python3 src/build_report.py → python3 scripts/howto_shots.py → 重建一次網站，打開 howto.html 看過。
自己在專案根目錄開一個本機網頁伺服器（隨機埠，結束時照 PID 關掉），無頭 Chromium、手機 390 寬、淺色和深色各一套（深色檔名加 _d），
每張截一個 4:3 的區域（390×292），存成 780×585 的 JPEG（每張 < 150 KB）。
成績、行事曆、球場制霸用編出來的三場（fake_round：揚昇、礁溪、台北各 18 洞，每洞的桿數照固定的樣子排，不是任何人的紀錄、沒有 GPS）和兩筆行事曆放進這個瀏覽器，才看得到成績卡。
桿弟「上場記錄」那兩張用假定位站在揚昇第 1 洞發球台；「上場前規劃」「補登」用台北市區的假定位（不在球場）。
用法：[MI_PORT=埠] python3 scripts/howto_shots.py [輸出資料夾，預設 reports/howto]"""
import asyncio, glob, io, json, os, re, socket, subprocess, sys, time
from playwright.async_api import async_playwright
from PIL import Image

R0 = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.join(R0, "reports", "howto")
W, H = 390, 292                                   # 4:3，卡片上的手機框照這個比例

def free_port():
    s = socket.socket(); s.bind(("127.0.0.1", 0)); p = s.getsockname()[1]; s.close(); return p

def to_phone(r, CC):
    """data/raw/caddie 的一場 → 桿弟在手機上存的格式（和 tests/myrounds.py 同一套）。"""
    C = next(c for c in CC["courses"] if c["short"] == r["course_short"]); holes = {}
    for ck, v in r["holes"].items():
        cid, hn = ck.split("_"); li = next(i for i, L in enumerate(C["layouts"]) if L["cid"] == cid); s = []
        for x in v["shots"]:
            o = {"c": x["club"], "t": x["t"], "p": [0, 0]}
            q = x.get("drag") or ([x["lat"], x["lon"]] if x.get("lat") is not None else None)
            if q: o["f"] = [q[0], q[1], 5, 1]
            for a, b in (("lie", "l"), ("pen", "pen"), ("est", "est")):
                if x.get(a): o[b] = x[a]
            s.append(o)
        for i, o in enumerate(s):
            if i + 1 < len(s) and s[i + 1].get("l") in ("W", "O1", "O2"): o["hz"] = s[i + 1].pop("l"); o["pen"] = s[i + 1].pop("pen", 1)
        holes[f"{r['course_short']}|{li}|{hn}"] = {"on": v["on"], "putts": v["putts"], "s": s, **({"steps": v["steps"]} if v.get("steps") is not None else {}), **({"st": v["st"]} if v.get("st") else {})}
    return {"day": r["date"], "holes": holes}

def fake_round(CC, day, short="揚昇", rot=0):
    """編出來的一場（2026-12-18：網站上的截圖不用作者的紀錄）：每洞超出標準桿照 OVER 排、推桿照 PUTTS 排，球桿照洞長隨便挑合理的。
    rot 把兩排轉幾格（好幾場才不會一模一樣）；第 7 洞（rot 0）開球下水 +1，回顧才看得到罰桿。"""
    C = next(c for c in CC["courses"] if c["short"] == short); holes = {}; k = 0
    OVER = [1, 0, 2, 1, 1, 0, 3, 1, 2, 1, 1, 0, 2, 1, 1, 2, 0, 1]; PUTTS = [2, 2, 2, 1, 2, 2, 3, 2, 2, 2, 2, 1, 2, 2, 2, 3, 2, 2]
    OVER = OVER[rot:] + OVER[:rot]; PUTTS = PUTTS[rot:] + PUTTS[:rot]
    for li, L in enumerate(C["layouts"]):
        for H in L["holes"]:
            if k >= 18: break
            hn, par, yd = H[0], H[1], H[3] or 150; tot = par + OVER[k]; pu = PUTTS[k]; on = tot - pu; pen = 1 if k == 6 and rot == 0 and par > 3 else 0; k += 1
            clubs = (["一號木桿"] if par > 3 else ["鐵木桿" if yd > 150 else "7鐵"]) + ["鐵木桿", "7鐵", "9鐵", "A杆", "54度"][:max(0, on - pen - 2)] + (["A杆"] if on - pen >= 2 else [])
            s = [{"c": c, "t": i + 1, "p": [0, 0], "est": 1} for i, c in enumerate(clubs[:on - pen])]
            if pen: s[0]["hz"] = "W"; s[0]["pen"] = 1
            holes[f"{short}|{li}|{hn}"] = {"on": on, "putts": pu, "s": s, **({"steps": 3} if pu else {})}
    return {"day": day, "holes": holes}

def save(png, name):
    im = Image.open(io.BytesIO(png)).convert("RGB")
    if im.size != (W * 2, H * 2): im = im.resize((W * 2, H * 2), Image.LANCZOS)
    for q in (82, 74, 66, 58):
        b = io.BytesIO(); im.save(b, "JPEG", quality=q, optimize=True, progressive=True)
        if b.tell() < 150_000: break
    p = os.path.join(OUT, name); open(p, "wb").write(b.getvalue()); print("存好", p, b.tell() // 1024, "KB")

async def shot(pg, name, y):
    y = max(0, round(y)); await pg.wait_for_timeout(250)
    save(await pg.screenshot(full_page=True, clip={"x": 0, "y": y, "width": W, "height": H}), name)

TEE1 = (24.8811689, 121.1569974)                 # 揚昇第 1 洞白色發球台（data/course_model/揚昇.txt）：桿弟「上場記錄」那兩張
AWAY = (25.0339, 121.5645)                        # 不在任何球場（台北市區）：「上場前規劃」「補登」那兩張，有定位權限才不會跳「沒有定位權限」

async def main(base, theme):
    sfx = "_d" if theme == "dark" else ""
    os.makedirs(OUT, exist_ok=True)
    rep = open(os.path.join(R0, "reports", "index.html"), encoding="utf-8").read()
    CC = json.loads(re.search(r"const REPORT = (\{.*?\});\n", rep, re.S).group(1))["cc"]
    import datetime; T = datetime.date.today(); ago = lambda n: (T - datetime.timedelta(days=n)).isoformat()
    PLAYED = [(ago(2), "揚昇", 0), (ago(6), "礁溪", 5), (ago(11), "台北", 11)]       # 三場編出來的（三座球場：球場制霸才有東西看）
    days = {d: fake_round(CC, d, c, r) for d, c, r in PLAYED}; saved = {f"{d}|{c}": "x" for d, c, _ in PLAYED}
    sched = [{"c": "大溪", "d": T.isoformat(), "t": 1}, {"c": "林口", "d": (T + datetime.timedelta(days=9)).isoformat(), "t": 1}]
    seed = "([d,s,c])=>{localStorage.clear();localStorage.setItem('mi-caddie-days',JSON.stringify(d));localStorage.setItem('mi-caddie-saved',JSON.stringify(s));localStorage.setItem('mi-caddie-sched',JSON.stringify(c))}"
    cadth = "()=>{localStorage.setItem('mi-theme-cad','%s')}" % theme      # 桿弟預設淺色，深色那一套要另外指定
    top = "()=>{const t=document.getElementById('ptabs');const s=document.querySelector('.rsub');return (s||t).getBoundingClientRect().bottom+scrollY}"
    ytop = lambda sel: "()=>document.querySelector('%s').getBoundingClientRect().top+scrollY" % sel
    async with async_playwright() as p:
        b = await p.chromium.launch(); errs = []
        async def new(geo=None):
            o = dict(viewport={"width": W, "height": 844}, device_scale_factor=2, color_scheme=theme, timezone_id="Asia/Taipei", has_touch=False)
            if geo: o.update(permissions=["geolocation"], geolocation={"latitude": geo[0], "longitude": geo[1], "accuracy": 6})
            c = await b.new_context(**o); pg = await c.new_page(); pg.on("pageerror", lambda e: errs.append(str(e))); return pg
        pg = await new()
        # 影片：入口三顆鍵
        await pg.goto(base + "swing.html"); await pg.evaluate("()=>localStorage.clear()"); await pg.reload(); await pg.wait_for_timeout(1500)
        await shot(pg, "swing" + sfx + ".jpg", await pg.evaluate(top) + 4)
        # 我的球袋：點開 7i 那一列（在不在袋子、分類、−／＋）
        await pg.goto(base + "bag.html"); await pg.wait_for_timeout(900)
        await pg.locator(".mb-wrap", has_text="7i").first.wait_for()
        await pg.evaluate("()=>{const r=[...document.querySelectorAll('.mb-wrap *')].find(e=>e.children.length===0&&e.textContent.trim()==='7i');r.click()}"); await pg.wait_for_timeout(600)
        y = await pg.evaluate("()=>{const r=[...document.querySelectorAll('.mb-wrap *')].find(e=>e.children.length===0&&e.textContent.trim()==='7i');return r.getBoundingClientRect().top+scrollY}")
        await shot(pg, "clubs" + sfx + ".jpg", y - 18)
        # 成績：三場編出來的＋行事曆兩筆（今天、9 天後）
        await pg.goto(base + "index.html"); await pg.evaluate(seed, [days, saved, sched]); await pg.reload(); await pg.wait_for_timeout(1400)
        await shot(pg, "sched" + sfx + ".jpg", await pg.evaluate(ytop(".rsub")) - 10)                # 即將上場
        await pg.locator(".rname").first.click(); await pg.wait_for_timeout(1500)                        # 點開最新那一場 → 回顧
        pills = await pg.evaluate("()=>{const b=[...document.querySelectorAll('button,a')].find(e=>e.textContent.trim()==='回顧');return b.getBoundingClientRect().top+scrollY}")
        await shot(pg, "rounds" + sfx + ".jpg", pills - 48)
        # 統計：球場制霸（進度環、徽章）
        await pg.goto(base + "courses.html"); await pg.wait_for_timeout(1500)
        y = await pg.evaluate("()=>{const e=document.querySelector('.cl-badges');const r=e.getBoundingClientRect();return r.bottom+scrollY}")
        await shot(pg, "stats" + sfx + ".jpg", y + 12 - H)
        # 備份：關於頁的「資料與備份」
        await pg.goto(base + "about.html"); await pg.evaluate("()=>localStorage.clear()"); await pg.reload(); await pg.wait_for_timeout(1200)
        await pg.evaluate("()=>document.querySelectorAll('.ab-dbg,.ab-box,.pmeta').forEach(e=>e.style.visibility='hidden')")   # 只留「資料與備份」：除錯模式（有版號）、自我介紹不入鏡
        await shot(pg, "backup" + sfx + ".jpg", await pg.evaluate(ytop(".bk-box")) - 14)
        # 桿弟・上場記錄：站在揚昇第 1 洞發球台 → 動作按鈕長按打開的畫面，再按「＋」跳出的面板（球位、結果、球桿都先選好）
        pg = await new(TEE1)
        await pg.goto(base + "caddie.html"); await pg.evaluate("()=>localStorage.clear()"); await pg.evaluate(cadth); await pg.reload(); await pg.wait_for_timeout(3500)
        await pg.click(".cad-home .ch-live"); await pg.wait_for_timeout(1500)
        await shot(pg, "action" + sfx + ".jpg", await pg.evaluate(top) + 4)
        await pg.click(".cad-add"); await pg.wait_for_timeout(900)
        y = await pg.evaluate("()=>{const b=document.querySelector('.cad-sheet .box');return b.getBoundingClientRect().bottom+scrollY}")
        await shot(pg, "caddie" + sfx + ".jpg", y - H)                                     # 下半：球桿已選好建議的那支＋「確認」
        # 上場前規劃（不在球場）：拖第一桿的落點，看右下跟著變
        pg = await new(AWAY)
        await pg.goto(base + "caddie.html"); await pg.evaluate("()=>localStorage.clear()"); await pg.evaluate(cadth); await pg.reload(); await pg.wait_for_timeout(3000)
        await pg.goto("about:blank"); await pg.goto(base + "caddie.html#course=揚昇"); await pg.wait_for_timeout(3000)
        m = await pg.locator(".cad-map").bounding_box(); await pg.evaluate("()=>localStorage.setItem('mi-caddie-hint','1')")
        hd = await pg.locator(".cad-hd").first.bounding_box(); x, y = hd["x"] + hd["width"] / 2, hd["y"] + hd["height"] / 2      # 落點拖到一半：把手、球桿和剩幾碼跟著變
        await pg.mouse.move(x, y); await pg.mouse.down(); await pg.wait_for_timeout(450); await pg.mouse.move(x + 6, y + 30, steps=6); await pg.mouse.move(x + 8, y + 62, steps=6); await pg.wait_for_timeout(500)
        await shot(pg, "preview" + sfx + ".jpg", m["y"] + m["height"] - H)
        await pg.mouse.up(); await pg.wait_for_timeout(300)
        # 補登成績：左上角的鍵回到四顆大鍵 →「補登成績」→ 球場、月曆
        await pg.click(".cad-mode"); await pg.wait_for_timeout(500); await pg.click(".cad-home .ch-add"); await pg.wait_for_timeout(600)
        await shot(pg, "fix" + sfx + ".jpg", await pg.evaluate(ytop(".cad-sheet .mdbox")))
        await b.close()
        if errs: print("網頁錯誤：", errs[:5])

if __name__ == "__main__":
    port = int(os.environ.get("MI_PORT") or 0) or free_port()          # MI_PORT＝指定埠（同一台機器有別人在跑時）
    srv = subprocess.Popen([sys.executable, "-m", "http.server", str(port), "--bind", "127.0.0.1"], cwd=R0, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(50):
            try: socket.create_connection(("127.0.0.1", port), 0.2).close(); break
            except OSError: time.sleep(0.1)
        for th in ("light", "dark"): asyncio.run(main(f"http://127.0.0.1:{port}/reports/", th))
    finally:
        srv.terminate(); srv.wait(5)
