import asyncio, datetime, sys
from playwright.async_api import async_playwright
day=datetime.date.today().isoformat()
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch()
        for sch,W in [("dark",393),("light",360)]:
            ctx=await b.new_context(viewport={"width":W,"height":780},device_scale_factor=2,color_scheme=sch,has_touch=False)
            pg=await ctx.new_page(); errs=[]; pg.on("pageerror",lambda e:errs.append(str(e)))
            await pg.goto("http://localhost:8765/reports/caddie.html"); await pg.wait_for_timeout(1500)
            ci=await pg.evaluate("""()=>REPORT.sections.find(s=>s.kind==='caddie').data.findIndex(c=>c.short==='楊梅')""")
            await pg.evaluate("""([day,ci])=>{localStorage.clear();localStorage.setItem('mi-caddie-mode',JSON.stringify({day,mode:'post',d:day,man:true}));localStorage.setItem('mi-caddie',JSON.stringify([ci,0,'楊梅',0,day]));localStorage.__cad_noask=1}""",[day,ci])
            await pg.reload(); await pg.wait_for_timeout(2000)
            o=f"/tmp/golf_tests/r5_{sch}{W}_"; S=lambda n: pg.screenshot(path=o+n+".png")
            print("photo btn:", await pg.locator(".cad-ph").count(), "nav:", [round((await pg.locator(sel).bounding_box())["width"]) for sel in [".cad-nb.pv",".cad-hole",".cad-nb.nx"]])
            await S("0")
            svg=pg.locator(".cad-map > svg"); m=await svg.bounding_box()
            async def at(fx,fy): return (m["x"]+m["width"]*fx, m["y"]+m["height"]*fy)
            # record score 4 ON 2 putts -> auto est shots
            await pg.click(".cad-finb"); await pg.wait_for_timeout(300)
            await pg.click('.cad-sheet .nums >> nth=0 >> text="4"'); await pg.click('.cad-sheet .nums >> nth=1 >> text="2"')
            await pg.evaluate("()=>{const n=document.querySelectorAll('.cad-sheet .nums');if(n.length>=3&&!n[2].querySelector('button.on')){const b=[...n[2].querySelectorAll('button')].find(x=>x.textContent==='3');if(b)b.click()}}"); await pg.click('.cad-sheet .ok'); await pg.wait_for_timeout(800); await S("1")
            print("msg:", await pg.locator('.cad-msg').inner_text(), "| q marks:", await pg.locator('.cad-card em.q').count())
            # find shot 2 circle position
            c=await pg.evaluate("""()=>{const e=document.querySelector('.cad-map > svg circle[data-i="1"]');const r=e.getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]}""")
            await pg.mouse.click(c[0]+6,c[1]+4); await pg.wait_for_timeout(700); await S("2")
            print("sheet title:", await pg.locator('.cad-sheet .hd b').inner_text(), "| acts:", await pg.locator('.cad-sheet .acts3').inner_text())
            await pg.click('.cad-sheet .clubs3 button[data-c="H"]'); await pg.evaluate("()=>{const b=document.querySelector('.cad-sheet .finbar .ok');if(b&&document.querySelector('.cad-sheet .clubs3'))b.click()}"); await pg.wait_for_timeout(200)
            print("sheet still open:", await pg.locator('.cad-sheet').is_visible())
            await pg.evaluate("()=>{const b=document.querySelector('.cad-sheet .finbar .ok');if(b)b.click()}"); await pg.wait_for_timeout(400)
            # drag shot 2
            c=await pg.evaluate("""()=>{const e=document.querySelector('.cad-map > svg circle[data-i="1"]');const r=e.getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2,e.getAttribute('stroke-dasharray')]}""")
            print("before drag dash:", c[2])
            await pg.mouse.move(c[0],c[1]); await pg.mouse.down(); 
            for k in range(1,8): await pg.mouse.move(c[0]+k*6,c[1]-k*4); await pg.wait_for_timeout(30)
            await pg.mouse.up(); await pg.wait_for_timeout(800)
            c2=await pg.evaluate("""()=>{const e=document.querySelector('.cad-map > svg circle[data-i="1"]');const r=e.getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2,e.getAttribute('stroke-dasharray')]}""")
            print("after drag:", [round(c2[0]-c[0]),round(c2[1]-c[1])], "dash:", c2[2], "msg:", await pg.locator('.cad-msg').inner_text(), "sheet:", await pg.locator('.cad-sheet').is_visible())
            await S("3")
            # tap empty far from shots -> ask
            x,y=await at(0.15,0.5); await pg.mouse.click(x,y); await pg.wait_for_timeout(700); await S("4")
            print("ask:", await pg.locator('.cad-msg').inner_text().__await__() if False else (await pg.locator('.cad-msg').inner_text()).replace("\n"," "))
            await pg.click('.cad-msg .askb:not(.ok)'); await pg.wait_for_timeout(300)
            print("after cancel empty:", (await pg.locator('.cad-msg').inner_text())=="")
            # next hole then back: view resets
            await pg.click(".cad-nb.nx"); await pg.wait_for_timeout(700); await S("5")
            await pg.mouse.move(m["x"]+100,m["y"]+200); await pg.mouse.wheel(0,-400); await pg.wait_for_timeout(300)
            await pg.click(".cad-nb.nx"); await pg.wait_for_timeout(500); await pg.click(".cad-nb.pv"); await pg.wait_for_timeout(700); await S("6")
            print("mini after return (should be 0):", await pg.locator(".hud.bl").count())
            print("errs:", errs); await ctx.close()
        await b.close()
asyncio.run(main())
