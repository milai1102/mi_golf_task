# 場次明細的「開球」（使用者 2026-12-19；揮桿圖已拿掉，要看每一桿到桿弟看）：
# 圖下最多兩行結論（第二行＝要檢討的洞）、離譜球旁邊直接寫完整的原因（偏右 N 碼…）；沒有顏色圖例、沒有「左／右」字；只有一張圖（一個 svg），點數＝這一場 Par 4、5 一號木開球的洞數，每個點寫洞號
# 用法：RM_URL=http://127.0.0.1:埠/reports/ python3 tests/roundmap.py [dark|light] [寬度] [輸出資料夾]　約 1 分鐘
import asyncio, json, os, sys
from playwright.async_api import async_playwright
R0 = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + "/"
URL = os.environ.get("RM_URL", "http://127.0.0.1:8791/reports/")
SCH = sys.argv[1] if len(sys.argv) > 1 else "light"; W = int(sys.argv[2]) if len(sys.argv) > 2 else 393
OUT = sys.argv[3] if len(sys.argv) > 3 else "/tmp/golf_tests"; os.makedirs(OUT, exist_ok=True)
ROUNDS = [("揚昇", "2026-12-18"), ("第一", "2026-12-15"), ("霧峰", "2026-11-12"), ("南寶", "2026-12-25"), ("楊梅", "2026-12-01"), ("南寶", "2026-11-28"), ("南一", "2026-09-28"), ("Sky Lake", "2026-11-03")]
ok = []
def check(n, c, x=""): ok.append(bool(c)); print(("OK  " if c else "BAD ") + n, "" if c else x)
AD = json.load(open(R0 + "reports/author_data.json"))
def expect_drive(key):
    x = next(r for r in AD["rounds"] if r["key"] == key); holes = {h[0]: h for h in x["h"]}; n = 0
    for cur in x["x"]["gps"]["holes"]:
        s0 = cur["shots"][0] if cur["shots"] else None; par = cur.get("par") or (x["h"][cur["n"] - 1][3] if cur["n"] - 1 < len(x["h"]) else None)
        if s0 and s0[1] == "d" and par and par >= 4: n += 1
    return n
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); ctx = await b.new_context(viewport={"width": W, "height": 900}, device_scale_factor=2, color_scheme=SCH)
        pg = await ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.goto(URL + "index.html"); await pg.evaluate("t=>{localStorage.clear();localStorage.setItem('mi-theme',t)}", SCH); await pg.reload(); await pg.wait_for_timeout(600)
        await pg.locator(".lfirst button.go").click(); await pg.wait_for_url("**/index.html", timeout=15000); await pg.wait_for_timeout(1500)
        for short, date in ROUNDS:
            key = f"{date}|{short}"; tag = f"{short}{date[5:]}"
            await pg.evaluate("()=>{let m;while(m=document.querySelector('button.rz-mth[aria-expanded=false]'))m.click()}"); await pg.wait_for_timeout(300)
            card = pg.locator(".rcard").filter(has_text=short)
            n = await card.count(); idx = 0
            for i in range(n):
                t = await card.nth(i).inner_text()
                if f"{int(date[5:7])}/{int(date[8:])}" in t or f"{int(date[5:7])} 月 {int(date[8:])} 日" in t: idx = i; break
            await card.nth(idx).scroll_into_view_if_needed(); await card.nth(idx).click(); await pg.wait_for_timeout(600)
            await pg.locator('.rseg button:has-text("開球")').first.click(); await pg.wait_for_timeout(2200)
            await pg.evaluate("()=>document.querySelector('.rseg').scrollIntoView()"); await pg.wait_for_timeout(300)
            svgs = await pg.locator(".panel svg[aria-label]").count(); dots = await pg.locator(".panel svg g[data-hole]").count(); want = expect_drive(key)
            check(f"{tag} 開球只有一張圖、點數＝{want}", svgs == 1 and dots == want, (svgs, dots, want))
            if want:
                lines = await pg.locator(".rmsum > div").count(); odd = await pg.evaluate("()=>[...document.querySelectorAll('.panel svg g[data-odd=\"1\"]')].map(g=>+g.dataset.hole).sort((a,b)=>a-b)")
                bad = await pg.evaluate("()=>{const t=document.querySelector('.rmbad');return t?[...t.textContent.matchAll(/第 (\\d+) 洞/g)].map(m=>+m[1]).sort((a,b)=>a-b):[]}")
                check(f"{tag} 圖下最多兩行；第二行的洞號＝有外圈的點 {odd}", 1 <= lines <= 2 and (lines == 2) == bool(odd) and bad == odd, (lines, odd, bad))
                whys = await pg.locator(".panel text.rmwhy").count(); check(f"{tag} 離譜球旁邊都有短原因", whys == len(odd), (whys, odd))
            q = await pg.evaluate("""()=>{const S=document.querySelector('.panel svg[aria-label]');if(!S)return null;const T=[...S.querySelectorAll('text.rmtag,text.rmwhy')].map(e=>e.textContent).filter(t=>/最遠|最近/.test(t)),past=S.querySelectorAll('circle.rmpast').length,L=S.querySelector('text.rmpavg'),A=[...S.querySelectorAll('text')].find(e=>/^平均/.test(e.textContent)),b=e=>e.getBoundingClientRect(),hit=(a,c)=>a.left<c.right&&a.right>c.left&&a.top+2<c.bottom-2&&a.bottom-2>c.top+2,m=(document.querySelector('.rmsum')||{}).textContent||'',r=[/平均 (\\d+)/.exec(A?A.textContent:''),/最近 (\\d+)/.exec(T.join()),/最遠 (\\d+)/.exec(T.join())];
              const V=b(S),out=[...S.querySelectorAll('text.rmtag,text.rmwhy,text.rmpavg')].filter(e=>b(e).left<V.left-1||b(e).right>V.right+1).length;const Q=[...S.querySelectorAll('path')].find(e=>e.getAttribute('stroke-dasharray')==='5 5'),pin=!!(L&&Q&&b(L).top>V.top&&b(L).bottom<V.bottom&&b(Q).top>V.top+4&&b(Q).top<V.bottom-20);const AV=S.querySelector('path.rmavg'),lead=!!(AV&&!AV.getAttribute('stroke-dasharray')&&+AV.getAttribute('stroke-width')>=3&&A&&L&&parseFloat(getComputedStyle(A).fontSize)>parseFloat(getComputedStyle(L).fontSize));return {T,past,lead,pin,one:(e=>e.getBoundingClientRect().height<34)(document.querySelector('.rmsum>div')),pavg:L&&L.textContent,ov:!!(L&&A&&hit(b(L),b(A))),r:r.every(Boolean)&&r.map(x=>+x[1]),out}}""")
            check(f"{tag} 最遠、最近標在球旁邊，平均在中間，圖下那一行不折", q and q["r"] and len(q["T"]) == 2 and q["one"] and 0 < q["r"][1] <= q["r"][0] <= q["r"][2], q)
            check(f"{tag} 這一場的平均是粗實線大字、「前 5 場」是細虛線、沒有舊球的淡點，字不和「平均」疊、不出界", q and q["past"] == 0 and q["lead"] and q["pin"] and (q["pavg"] or "").startswith("前 5 場 ") and not q["ov"] and not q["out"], q)
            check(f"{tag} 沒有顏色圖例和「左／右」字", await pg.locator(".panel svg text", has_text="← 左").count() == 0 and await pg.locator(".panel svg circle[r='4.5']").count() == 0)
            check(f"{tag} 成績頁沒有球洞圖的程式（揮桿圖拿掉了）", await pg.evaluate("()=>typeof TERR3==='undefined'&&typeof RMAP.map==='undefined'&&!document.querySelector('canvas.cad-terr')"))
            await pg.evaluate("()=>document.querySelectorAll('*').forEach(e=>{const p=getComputedStyle(e).position;if(p==='sticky'||p==='fixed')e.style.visibility='hidden'})")
            await pg.locator(".panel").first.screenshot(path=f"{OUT}/rm_{SCH}{W}_{tag}_drive.png")
            await pg.goto(URL + "index.html"); await pg.wait_for_timeout(1500)
        check("沒有 JS 錯誤", not errs, errs[:3])
        await b.close()
    print("全部通過" if all(ok) else f"有 {ok.count(False)} 項沒過"); sys.exit(0 if all(ok) else 1)
asyncio.run(main())
