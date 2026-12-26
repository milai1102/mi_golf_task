# 下場之後修正：過去的比賽（按「修改」）和補登，打過的桿要壓住 0.3 秒才拖得動，碰到就滑是移動地圖；放開先問，確認才存（使用者 2026-12-23，和規劃的落點同一套）。
# 用法：CAD_BASE=http://127.0.0.1:埠 pastdrag.py [dark|light] [寬度]
import asyncio, sys, os
from playwright.async_api import async_playwright
B = os.environ.get("CAD_BASE", "http://localhost:8765") + "/reports/"; TH = sys.argv[1] if len(sys.argv) > 1 else "light"; W = int(sys.argv[2]) if len(sys.argv) > 2 else 393; ok = []
def check(n, c, x=""): ok.append(bool(c)); print("OK " if c else "BAD", n, "" if c else x, flush=True)
MSGT = "()=>document.querySelector('.cad-msg').innerText.replace(/\\s+/g,'')"; VB = "()=>document.querySelector('.cad-map>svg').getAttribute('viewBox')"
C = "()=>[...document.querySelectorAll('.cad-map>svg circle[data-i]')].map(e=>{const r=e.getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]})"
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); c = await b.new_context(viewport={"width": W, "height": 800}, color_scheme=TH, permissions=["geolocation"], geolocation={"latitude": 25.03, "longitude": 121.56}); g = await c.new_page(); er = []; g.on("pageerror", lambda e: er.append(str(e)))
        async def drag(q, dx, dy, press):
            await g.mouse.move(*q); await g.mouse.down(); await g.wait_for_timeout(press); await g.mouse.move(q[0] + dx / 2, q[1] + dy / 2, steps=4); await g.mouse.move(q[0] + dx, q[1] + dy, steps=4); await g.wait_for_timeout(120); await g.mouse.up(); await g.wait_for_timeout(500)
        async def three(nm, store):
            await g.wait_for_selector(".cad-map>svg circle[data-i]"); await g.wait_for_timeout(1200); q = (await g.evaluate(C))[1]; s0 = await g.evaluate(store); v0 = await g.evaluate(VB)
            await drag(q, 24, 40, 30); check(f"{nm}：碰到就滑＝移動地圖，桿沒動、不問", await g.evaluate(VB) != v0 and "移到這裡" not in await g.evaluate(MSGT) and await g.evaluate(store) == s0, await g.evaluate(MSGT))
            q = (await g.evaluate(C))[1]; await drag(q, 14, 20, 700); m = await g.evaluate(MSGT); check(f"{nm}：壓住再拖：問「第 2 桿移到這裡？」、還沒存", "第2桿移到這裡" in m and await g.evaluate(store) == s0, m)
            await g.locator(".cad-msg .cad-undo:not(.ok)").click(); await g.wait_for_timeout(400); q2 = (await g.evaluate(C))[1]; check(f"{nm}：復原回原位", abs(q2[0] - q[0]) < 2 and abs(q2[1] - q[1]) < 2 and await g.evaluate(store) == s0, (q, q2))
            await drag(q, 14, 20, 420); await g.locator(".cad-msg .cad-dragq").click(); await g.wait_for_timeout(500); check(f"{nm}：確認才存", await g.evaluate(store) != s0)
        await g.goto(B + "about.html"); await g.evaluate("async()=>{localStorage['mi-hist']=JSON.stringify(LOCAL.fromFile(await (await fetch('author_data.json')).json()))}"); await g.goto(B + "index.html"); await g.wait_for_timeout(1500); await g.locator(".rcard").first.click(); await g.wait_for_timeout(500); await g.locator(".rcard.on .rgo").click(); await g.wait_for_selector(".cad-map>svg circle[data-i]"); await g.wait_for_timeout(1500)
        q = (await g.evaluate(C))[1]; await g.mouse.move(*q); await g.mouse.down(); await g.wait_for_timeout(700); q1 = await g.locator(".ask-card").all_inner_texts(); check("過去的比賽只能看：壓住打過的點就問「修改這一場？」（不等放手）", bool(q1) and "修改這一場" in q1[0].replace("\u200b", ""), q1); await g.mouse.up(); await g.wait_for_timeout(800)
        await g.locator(".ask-ok").click(); await g.wait_for_timeout(500); check("修改之後沒有「＋」", "桿" not in (await g.inner_text(".cad-add") if await g.locator(".cad-add").is_visible() else ""))
        await three("過去修改", "()=>(localStorage['mi-caddie-days']||'')+'|'+(localStorage['mi-caddie-post']||'')")
        q = (await g.evaluate(C))[1]; await g.wait_for_timeout(900); await g.mouse.click(*q); await g.wait_for_timeout(800); check("輕點打過的桿：照舊打開修改面板", await g.locator(".cad-sheet .finbar .ok").count() == 1)
        check("沒有 JS 錯誤", er == [], er); await b.close()
asyncio.run(main()); print("全部通過" if all(ok) else f"有 {ok.count(False)} 項沒過"); sys.exit(0 if all(ok) else 1)
