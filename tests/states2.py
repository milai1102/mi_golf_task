import asyncio, sys
sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.abspath(__file__)))
from playwright.async_api import async_playwright
d = lambda v: v*180/2**31
TEE=(d(276218362),d(1436102968)); S2=(d(276233641),d(1436103681)); S3=(d(276242542),d(1436101041))
async def main():
    sch = sys.argv[1] if len(sys.argv)>1 else "dark"
    async with async_playwright() as p:
        b=await p.chromium.launch()
        ctx=await b.new_context(viewport={"width":393,"height":760},device_scale_factor=2,color_scheme=sch,permissions=["geolocation"],geolocation={"latitude":TEE[0],"longitude":TEE[1],"accuracy":5})
        pg=await ctx.new_page(); await pg.add_init_script("localStorage.setItem('__cad_autohole','1')"); await pg.add_init_script("(()=>{const d=new Date(),p=v=>String(v).padStart(2,'0');if(!localStorage.getItem('mi-caddie-mode'))localStorage.setItem('mi-caddie-mode',JSON.stringify({day:d.getFullYear()+'-'+p(d.getMonth()+1)+'-'+p(d.getDate()),m:'play',man:true}))})()"); errs=[]; pg.on("pageerror",lambda e:errs.append(str(e)))
        await pg.goto("http://localhost:8765/reports/caddie.html"); await pg.wait_for_timeout(2500)
        async def shot(n): await pg.screenshot(path=f"/tmp/golf_tests/s2_{sch}_{n}.png")
        await pg.click(".cad-add"); await pg.wait_for_timeout(300)
        await pg.click('.cad-sheet .clubs3 button[data-c="1W"]'); await pg.evaluate("()=>{const b=document.querySelector('.cad-sheet .finbar .ok');if(b&&document.querySelector('.cad-sheet .clubs3'))b.click()}"); await pg.wait_for_timeout(500)
        await ctx.set_geolocation({"latitude":S2[0],"longitude":S2[1],"accuracy":6}); await pg.wait_for_timeout(5000)
        await pg.click(".cad-add"); await pg.wait_for_timeout(300); await pg.click('.cad-sheet .clubs3 button[data-c="H"]'); await pg.evaluate("()=>{const b=document.querySelector('.cad-sheet .finbar .ok');if(b&&document.querySelector('.cad-sheet .clubs3'))b.click()}"); await pg.wait_for_timeout(500)
        await ctx.set_geolocation({"latitude":S3[0],"longitude":S3[1],"accuracy":6}); await pg.wait_for_timeout(5000)
        await pg.click(".cad-add"); await pg.wait_for_timeout(300); await pg.click('.cad-sheet .clubs3 button[data-c="A"]'); await pg.evaluate("()=>{const b=document.querySelector('.cad-sheet .finbar .ok');if(b&&document.querySelector('.cad-sheet .clubs3'))b.click()}"); await pg.wait_for_timeout(500)
        print('edit btn visible:', await pg.locator('.cad-edit').is_visible())
        await shot(1)
        # tap map: should not move
        m = await pg.locator(".cad-map > svg").bounding_box(); before = await pg.locator('.hud.tl').inner_text()
        await pg.mouse.click(m["x"]+60, m["y"]+120); await pg.wait_for_timeout(400); print('tap changed:', before, await pg.locator('.hud.tl').inner_text())
        await pg.click(".cad-finb"); await pg.wait_for_timeout(300)
        await pg.click('.cad-sheet .nums >> nth=0 >> text="3"'); await pg.wait_for_timeout(150)
        await pg.click('.cad-sheet .nums >> nth=1 >> text="2"'); await pg.wait_for_timeout(150)
        await pg.click('.cad-sheet .nums >> nth=2 >> text="5"'); await pg.wait_for_timeout(150)
        await pg.evaluate("()=>{const n=document.querySelectorAll('.cad-sheet .nums');if(n.length>=3&&!n[2].querySelector('button.on')){const b=[...n[2].querySelectorAll('button')].find(x=>x.textContent==='3');if(b)b.click()}}"); await pg.click('.cad-sheet .ok'); await pg.wait_for_timeout(600); await shot(2)
        print('hud rows:', await pg.locator('.hud.br .r.done').all_inner_texts())
        await pg.click(".cad-card"); await pg.wait_for_timeout(300); await shot(3)
        await pg.locator('.cad-sheet .fsc .c').first.click(); await pg.wait_for_timeout(300); await shot(4)
        await pg.locator('.cad-sheet .shots button').nth(1).click(); await pg.wait_for_timeout(300)
        await pg.click('.cad-sheet .lies button[data-l="W"]'); await pg.click('.cad-sheet .clubs3 button[data-c="H"]'); await pg.evaluate("()=>{const b=document.querySelector('.cad-sheet .finbar .ok');if(b&&document.querySelector('.cad-sheet .clubs3'))b.click()}"); await pg.wait_for_timeout(400); await shot(5)
        await pg.click('.cad-sheet .x'); await pg.wait_for_timeout(200)
        await pg.click('.cad-course'); await pg.wait_for_timeout(250); await pg.click(".cad-sheet .md-course .rr-ed"); await pg.wait_for_timeout(300); await shot(6)
        print(errs); await b.close()
asyncio.run(main())
