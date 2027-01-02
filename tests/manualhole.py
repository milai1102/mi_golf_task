# 手動換洞（預設）＋上場最精簡的用法：發球台按＋、走路只動藍點、不換洞、記成績自動補桿、拖圈修改、手動下一洞
# 用法：manualhole.py [dark|light] [寬度]
import asyncio, json, sys, os
from playwright.async_api import async_playwright
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/'
rep = open(R + 'reports/caddie.html', encoding='utf-8').read(); D = json.JSONDecoder().raw_decode(rep[rep.index('const REPORT = ') + 15:])[0]
D = __import__("cadlib").fill(D)   # 桿弟用球場簡圖時，球場資料從 data/course_model 轉（tests/cadlib.py）
sec = [x for x in D['sections'] if x.get('kind') == 'caddie'][0]; CI = [i for i, c in enumerate(sec['data']) if c['short'] == '楊梅'][0]
HS = sec['data'][CI]['layouts'][0]['holes']
def ll(H, p):
    lat0, lon0, a, b, c, d, e, f = H['ll']; x, y = p; det = a * e - b * d
    return lat0 + (a * (y - f) - d * (x - c)) / det, lon0 + ((x - c) * e - b * (y - f)) / det
def mix(H, t): return ll(H, [H['tee'][0] + (H['pin'][0] - H['tee'][0]) * t, H['tee'][1] + (H['pin'][1] - H['tee'][1]) * t])
SCH = sys.argv[1] if len(sys.argv) > 1 else 'dark'; W = int(sys.argv[2]) if len(sys.argv) > 2 else 393
O = f"/tmp/golf_tests/mh_{SCH}{W}_"; ok = []
def check(name, cond, extra=""):
    ok.append(bool(cond)); print(("OK  " if cond else "BAD ") + name, extra)
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        t1 = mix(HS[0], 0)
        ctx = await b.new_context(viewport={"width": W, "height": 760}, device_scale_factor=2, color_scheme=SCH, timezone_id="Asia/Taipei", permissions=["geolocation"], geolocation={"latitude": t1[0], "longitude": t1[1], "accuracy": 6})
        pg = await ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.goto(__import__("os").environ.get("CAD_BASE", "http://localhost:8765") + "/reports/caddie.html"); await pg.wait_for_timeout(500)
        await pg.evaluate("ci=>{localStorage.clear();const d=new Date().toLocaleDateString('sv');localStorage.__cad_noask=localStorage.__cad_pluspanel=1;localStorage.setItem('mi-caddie',JSON.stringify([ci,0,'楊梅',0,d]));localStorage.setItem('mi-caddie-mode',JSON.stringify({day:d,mode:'live',d,man:true}));localStorage.setItem('mi-caddie-last',JSON.stringify({day:d,at:'map',t:Date.now(),v:String(REPORT.ver||'')}))}", CI)
        await pg.reload(); await pg.wait_for_timeout(5000)
        hole = lambda: pg.inner_text(".cad-hole")
        st = lambda: pg.evaluate("()=>{const o=JSON.parse(localStorage.getItem('mi-caddie-shots')||'{}');return o.holes||{}}")
        md = await __import__("cadlib").mode(pg); check("上場記錄", md == "上場記錄", md)
        check("第 1 洞", "1" in (await hole()).split("\n")[1] if "\n" in await hole() else "1" in await hole(), await hole())
        # 發球台按＋
        await pg.click(".cad-add"); await pg.wait_for_timeout(200); await pg.locator('.cad-sheet .clubs3 button[data-c="1W"]').first.click(); await pg.evaluate("()=>{const b=document.querySelector('.cad-sheet .finbar .ok');if(b&&document.querySelector('.cad-sheet .clubs3'))b.click()}"); await pg.wait_for_timeout(1500)
        s = (await st()).get("楊梅|0|1", {}).get("s", [])
        check("發球台那一桿用 GPS", len(s) == 1 and s[0].get("f") and not s[0].get("est"), s)
        await pg.screenshot(path=O + "1tee.png"); p0 = s[0]["p"] if s else None
        # 走到球道中間：只動藍點，不換洞、不跳訊息、球不動
        for t in (0.25, 0.45):
            g = mix(HS[0], t); await ctx.set_geolocation({"latitude": g[0], "longitude": g[1], "accuracy": 6}); await pg.wait_for_timeout(3500)
        msg = await pg.inner_text(".cad-msg"); h1 = await hole()
        check("走路不換洞、不跳訊息", "1" in h1 and msg.strip() == "", (h1, msg))
        await pg.screenshot(path=O + "2walk.png")
        # 走到第 2 洞發球台：還是第 1 洞，不問要不要切
        g = mix(HS[1], 0); await ctx.set_geolocation({"latitude": g[0], "longitude": g[1], "accuracy": 6}); await pg.wait_for_timeout(4000)
        msg = await pg.inner_text(".cad-msg"); h1 = await hole()
        check("到第 2 洞發球台也不換洞、不問", h1.replace("\n", " ").find("第 1") >= 0 or h1.replace("\n", "").startswith("第1"), (h1, msg))
        check("不跳「切到第 2 洞」", "切到" not in msg, msg)
        # 記成績 4 ON 2 推 → 自動補估計的桿
        await pg.click(".cad-finb"); await pg.wait_for_timeout(400)
        await pg.locator('.cad-sheet .nums:not([data-f=pen])').nth(0).get_by_text("4", exact=True).click(); await pg.locator('.cad-sheet .nums:not([data-f=pen])').nth(1).get_by_text("2", exact=True).click(); await pg.evaluate("()=>{const n=document.querySelectorAll('.cad-sheet .nums:not([data-f=pen])');if(n.length>=3&&!n[2].querySelector('button.on')){const b=[...n[2].querySelectorAll('button')].find(x=>x.textContent==='3');if(b)b.click()}}"); await pg.click('.cad-sheet .ok'); await pg.wait_for_timeout(1500)
        s = (await st()).get("楊梅|0|1", {}).get("s", [])
        check("記成績後補到 4 桿（第 1 桿 GPS 不動，其餘估）", len(s) == 4 and s[0]["p"] == p0 and s[0].get("f") and all(z.get("est") for z in s[1:]), [(z["p"], z.get("est")) for z in s])
        check("還在第 1 洞", "1" in await hole())
        await pg.screenshot(path=O + "3score.png")
        # 拖第 3 桿
        c = await pg.evaluate("""()=>{const e=document.querySelector('.cad-map > svg circle[data-i="2"]');if(!e)return null;const r=e.getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]}""")
        if c:
            await pg.mouse.move(c[0], c[1]); await pg.mouse.down()
            for k in range(1, 8): await pg.mouse.move(c[0] + k * 6, c[1] - k * 4); await pg.wait_for_timeout(30)
            await pg.mouse.up(); await pg.wait_for_timeout(400); await pg.click(".cad-msg .cad-dragq"); await pg.wait_for_timeout(600)   # 拖完要按「確認」
        s2 = (await st()).get("楊梅|0|1", {}).get("s", [])
        check("拖圈改位置", c and len(s2) == 4 and s2[2]["p"] != s[2]["p"] and s2[0]["p"] == p0, (c, s2[2]["p"] if len(s2) > 2 else None))
        await pg.screenshot(path=O + "4drag.png")
        # 手動下一洞、在第 2 洞發球台按＋
        await pg.click(".cad-nb.nx"); await pg.wait_for_timeout(1500)
        check("按下一洞 → 第 2 洞", "2" in await hole(), await hole())
        await pg.click(".cad-add"); await pg.wait_for_timeout(200); await pg.locator('.cad-sheet .clubs3 button[data-c="H"]').first.click(); await pg.evaluate("()=>{const b=document.querySelector('.cad-sheet .finbar .ok');if(b&&document.querySelector('.cad-sheet .clubs3'))b.click()}"); await pg.wait_for_timeout(1500)
        s = (await st()).get("楊梅|0|2", {}).get("s", [])
        check("第 2 洞發球台用 GPS", len(s) == 1 and s[0].get("f"), s)
        # 人在第 3 洞，按定位：洞不變
        g = mix(HS[2], 0.5); await ctx.set_geolocation({"latitude": g[0], "longitude": g[1], "accuracy": 6}); await pg.wait_for_timeout(3000)
        await pg.click(".cad-here"); await pg.wait_for_timeout(2500)
        check("按定位也不換洞", "2" in await hole(), (await hole(), await pg.inner_text(".cad-msg")))
        await pg.screenshot(path=O + "5here.png")
        # 重新整理：洞不變
        await pg.reload(); await pg.wait_for_timeout(4000)
        check("重新整理還在第 2 洞", "2" in await hole(), await hole())
        print("errs:", errs); check("沒有 JS 錯誤", not errs)
        await b.close()
    print("全部通過" if all(ok) else f"有 {ok.count(False)} 項沒過")
asyncio.run(main())
