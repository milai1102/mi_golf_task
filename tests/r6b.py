import asyncio, json, sys
from playwright.async_api import async_playwright
O="/tmp/golf_tests/r6b_"
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch()
        ctx=await b.new_context(viewport={"width":393,"height":780},device_scale_factor=2,color_scheme="dark",timezone_id="Asia/Taipei",permissions=["clipboard-read","clipboard-write"])
        pg=await ctx.new_page(); errs=[]; pg.on("pageerror",lambda e:errs.append(str(e)))
        await pg.goto("http://localhost:8765/reports/caddie.html"); await pg.wait_for_timeout(1500)
        ci=await pg.evaluate("()=>REPORT.sections.find(s=>s.kind==='caddie').data.findIndex(c=>c.short==='楊梅')")
        await pg.evaluate("""(ci)=>{const day=new Date().toLocaleDateString('sv');localStorage.clear();localStorage.setItem('mi-caddie-mode',JSON.stringify({day,sim:false,man:true}));localStorage.setItem('mi-caddie',JSON.stringify([ci,0,'楊梅',9,day]));localStorage.__cad_noask=1}""",ci)
        await pg.reload(); await pg.wait_for_timeout(2000)
        hole=lambda: pg.locator(".cad-hole .hn b").inner_text()
        print("start hole:", await hole())
        ons=[5,4,6,5,4,5,6,4,5, 5,4,6,5,4,5,6,4,5]
        for k in range(18):
            h0=await hole()
            await pg.click(".cad-finb"); await pg.wait_for_timeout(250)
            await pg.click(f'.cad-sheet .nums >> nth=0 >> text="{ons[k]-2}"'); await pg.click('.cad-sheet .nums >> nth=1 >> text="2"'); await pg.evaluate("()=>{const n=document.querySelectorAll('.cad-sheet .nums');if(n.length>=3&&!n[2].querySelector('button.on')){const b=[...n[2].querySelectorAll('button')].find(x=>x.textContent==='3');if(b)b.click()}}"); await pg.click('.cad-sheet .ok'); await pg.wait_for_timeout(350)
            if k==8: await pg.screenshot(path=O+"at18.png"); print("at 18 next disabled:", await pg.locator(".cad-nb.nx").is_disabled(), "card:", (await pg.locator(".cad-card").inner_text()).replace("\n"," "))
            if k<17: await pg.click(".cad-nb.nx"); await pg.wait_for_timeout(350)
            if k==9: await pg.screenshot(path=O+"at1.png"); print("after wrap hole:", await hole(), "prev disabled:", await pg.locator(".cad-nb.pv").is_disabled())
        print("end hole:", await hole(), "next disabled:", await pg.locator(".cad-nb.nx").is_disabled(), "card:", (await pg.locator(".cad-card").inner_text()).replace("\n"," "))
        await pg.screenshot(path=O+"end.png")
        await pg.click(".cad-card"); await pg.wait_for_timeout(500); await pg.screenshot(path=O+"round.png")
        await pg.click(".cad-log button:has-text('複製紀錄')"); await pg.wait_for_timeout(300)
        txt=await pg.evaluate("navigator.clipboard.readText()"); open("/tmp/t10_log.json","w").write(txt); print("log bytes", len(txt))
        print("errs:",errs); await b.close()
asyncio.run(main())
