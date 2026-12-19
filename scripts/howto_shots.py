"""重拍「這個網站能做什麼」（reports/howto.html）的截圖：reports/howto/*.jpg。
畫面改了之後：python3 src/build_report.py → python3 scripts/howto_shots.py → 重建一次網站，打開 howto.html 看過。
自己在專案根目錄開一個本機網頁伺服器（隨機埠，結束時照 PID 關掉），無頭 Chromium、手機 390 寬、淺色和深色各一套（深色檔名加 _d），
每張截一個 4:3 的區域（390×292），存成 780×585 的 JPEG（每張 < 150 KB）。
成績那一張用編出來的一場（fake_round：揚昇 18 洞、每洞的桿數照固定的樣子排，不是任何人的紀錄、沒有 GPS）放進這個瀏覽器的桿弟紀錄，才看得到成績卡。
用法：python3 scripts/howto_shots.py [輸出資料夾，預設 reports/howto]"""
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

def fake_round(CC, day, short="揚昇"):
    """編出來的一場（2026-12-18：網站上的截圖不用作者的紀錄）：每洞超出標準桿照 OVER 排、推桿照 PUTTS 排，球桿照洞長隨便挑合理的。"""
    C = next(c for c in CC["courses"] if c["short"] == short); holes = {}; k = 0
    OVER = [1, 0, 2, 1, 1, 0, 3, 1, 2, 1, 1, 0, 2, 1, 1, 2, 0, 1]; PUTTS = [2, 2, 2, 1, 2, 2, 3, 2, 2, 2, 2, 1, 2, 2, 2, 3, 2, 2]
    for li, L in enumerate(C["layouts"]):
        for H in L["holes"]:
            if k >= 18: break
            hn, par, yd = H[0], H[1], H[3] or 150; tot = par + OVER[k]; pu = PUTTS[k]; on = tot - pu; k += 1
            clubs = (["一號木桿"] if par > 3 else ["鐵木桿" if yd > 150 else "7鐵"]) + ["鐵木桿", "7鐵", "9鐵", "A杆", "54度"][:max(0, on - 2)] + (["A杆"] if on >= 2 else [])
            holes[f"{short}|{li}|{hn}"] = {"on": on, "putts": pu, "steps": 3 if pu else None, "s": [{"c": c, "t": i + 1, "p": [0, 0], "est": 1} for i, c in enumerate(clubs[:on])]}
            if holes[f"{short}|{li}|{hn}"]["steps"] is None: holes[f"{short}|{li}|{hn}"].pop("steps")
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

async def main(base, theme):
    sfx = "_d" if theme == "dark" else ""
    os.makedirs(OUT, exist_ok=True)
    rep = open(os.path.join(R0, "reports", "index.html"), encoding="utf-8").read()
    CC = json.loads(re.search(r"const REPORT = (\{.*?\});\n", rep, re.S).group(1))["cc"]
    import datetime; day = (datetime.date.today() - datetime.timedelta(days=2)).isoformat(); fr = fake_round(CC, day)
    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx = await b.new_context(viewport={"width": W, "height": 844}, device_scale_factor=2, color_scheme=theme, timezone_id="Asia/Taipei", has_touch=False)
        pg = await ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
        top = "()=>{const t=document.getElementById('ptabs');const s=document.querySelector('.rsub');return (s||t).getBoundingClientRect().bottom+scrollY}"
        # 影片：入口三顆鍵
        await pg.goto(base + "swing.html"); await pg.evaluate("()=>localStorage.clear()"); await pg.reload(); await pg.wait_for_timeout(1500)
        await shot(pg, "swing" + sfx + ".jpg", await pg.evaluate(top) + 4)
        # 桿弟：預覽、第 1 洞，按「＋」跳出的面板（球位、結果、球桿都先選好）
        await pg.goto(base + "caddie.html")
        await pg.evaluate("()=>{localStorage.clear();const d=new Date().toLocaleDateString('sv');localStorage.__cad_noask=1;localStorage.setItem('mi-caddie-mode',JSON.stringify({day:d,mode:'view',d,man:true}));}")
        await pg.reload(); await pg.wait_for_timeout(1800)
        await pg.click(".cad-add"); await pg.wait_for_timeout(700)
        y = await pg.evaluate("()=>{const b=document.querySelector('.cad-sheet .box');return b.getBoundingClientRect().bottom+scrollY}")
        await shot(pg, "caddie" + sfx + ".jpg", y - H)                                     # 下半：球桿已選好建議的那支＋「確認」
        # 動作按鈕：長按後直接打開的桿弟畫面（頁籤下面的桿弟第一屏）
        if theme == "dark": await pg.evaluate("()=>localStorage.setItem('mi-theme-cad','dark')")   # 桿弟預設淺色，深色那一套要另外指定
        await pg.reload(); await pg.wait_for_timeout(1800)
        await shot(pg, "action" + sfx + ".jpg", await pg.evaluate(top) + 4)
        # 預覽：長按地圖把球放到球道中間，看右下的建議
        m = await pg.locator(".cad-map").bounding_box()
        await pg.mouse.move(m["x"] + m["width"] * 0.42, m["y"] + m["height"] * 0.5); await pg.mouse.down(); await pg.wait_for_timeout(700); await pg.mouse.up(); await pg.wait_for_timeout(900)
        await shot(pg, "preview" + sfx + ".jpg", m["y"] + m["height"] - H)
        # 球桿距離：模式 → 改距離 ›
        await pg.click(".cad-course"); await pg.wait_for_timeout(300); await pg.click(".md-ref .rr-ed"); await pg.wait_for_timeout(300); await pg.evaluate("()=>{const b=document.querySelector('.rfbox .rf-seg button:nth-child(2)');if(b)b.click()}"); await pg.wait_for_timeout(400)   # 沒有紀錄的人沒有切換
        y = await pg.evaluate("()=>{const b=document.querySelector('.cad-sheet .box');return b.getBoundingClientRect().top+scrollY}")
        await shot(pg, "clubs" + sfx + ".jpg", y - 6)
        # 成績：編出來的一場
        await pg.goto(base + "index.html")
        await pg.evaluate("([d,k])=>{localStorage.clear();localStorage.setItem('mi-caddie-days',JSON.stringify(d));localStorage.setItem('mi-caddie-saved',JSON.stringify({[k]:'x'}));}", [{day: fr}, day + "|揚昇"])
        await pg.reload(); await pg.wait_for_timeout(1200)
        await shot(pg, "rounds" + sfx + ".jpg", await pg.evaluate("()=>document.querySelector('.rsub').getBoundingClientRect().top+scrollY") - 10)
        # 備份：關於頁的「資料與備份」
        await pg.goto(base + "about.html"); await pg.evaluate("()=>localStorage.clear()"); await pg.reload(); await pg.wait_for_timeout(1200)
        await pg.evaluate("()=>document.querySelectorAll('.ab-dbg,.ab-box,.pmeta').forEach(e=>e.style.visibility='hidden')")   # 只留「資料與備份」：除錯模式（有版號）、自我介紹不入鏡
        await shot(pg, "backup" + sfx + ".jpg", await pg.evaluate("()=>document.querySelector('.bk-box').getBoundingClientRect().top+scrollY") - 14)
        await b.close()
        if errs: print("網頁錯誤：", errs[:5])

if __name__ == "__main__":
    port = free_port()
    srv = subprocess.Popen([sys.executable, "-m", "http.server", str(port), "--bind", "127.0.0.1"], cwd=R0, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(50):
            try: socket.create_connection(("127.0.0.1", port), 0.2).close(); break
            except OSError: time.sleep(0.1)
        for th in ("light", "dark"): asyncio.run(main(f"http://127.0.0.1:{port}/reports/", th))
    finally:
        srv.terminate(); srv.wait(5)
