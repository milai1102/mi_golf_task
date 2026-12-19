import asyncio, datetime
from playwright.async_api import async_playwright
O="/tmp/golf_tests/s10_"
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch()
        for sch,W in [("dark",393),("light",360)]:
            ctx=await b.new_context(viewport={"width":W,"height":780},device_scale_factor=2,color_scheme=sch,timezone_id="Asia/Taipei")
            pg=await ctx.new_page(); errs=[]; pg.on("pageerror",lambda e:errs.append(str(e)))
            await pg.goto("http://localhost:8765/reports/caddie.html"); await pg.wait_for_timeout(1500)
            ci=await pg.evaluate("()=>REPORT.sections.find(s=>s.kind==='caddie').data.findIndex(c=>c.short==='南寶')")
            await pg.evaluate("""(ci)=>{const day=new Date().toLocaleDateString('sv');localStorage.clear();localStorage.setItem('mi-caddie-mode',JSON.stringify({day,mode:'post',d:day,man:true}));localStorage.setItem('mi-caddie',JSON.stringify([ci,0,'南寶',0,day]));localStorage.__cad_noask=1}""",ci)
            await pg.reload(); await pg.wait_for_timeout(1800)
            H=lambda: pg.locator(".cad-hole .hn b").inner_text(); T=lambda: pg.locator(".cad-top").inner_text()
            await pg.click(".cad-course"); await pg.wait_for_timeout(250); await pg.click(".cad-sheet .md-course .rr-ed"); await pg.wait_for_timeout(300); await pg.click(".combo .cname"); await pg.wait_for_timeout(300)
            await pg.click('.clist .cr:has-text("楊梅")'); await pg.wait_for_timeout(500)
            await pg.screenshot(path=O+f"{sch}{W}_0.png")
            print(W,"panel:", (await pg.locator(".combo").inner_text()).replace("\n"," "), "| hole", await H())
            await pg.click('.combo .cbr >> nth=1 >> button:has-text("IN")'); await pg.wait_for_timeout(400)
            await pg.screenshot(path=O+f"{sch}{W}_1.png")
            await pg.click(".cad-sheet .finbar .ok"); await pg.wait_for_timeout(400)
            print("after set: hole", await H(), "| top", (await T()).replace("\n"," "), "| prev dis", await pg.locator(".cad-nb.pv").is_disabled())
            await pg.screenshot(path=O+f"{sch}{W}_2.png")
            for k in range(8): await pg.click(".cad-nb.nx"); await pg.wait_for_timeout(120)
            print("at", await H(), "next dis", await pg.locator(".cad-nb.nx").is_disabled()); await pg.click(".cad-nb.nx"); await pg.wait_for_timeout(300)
            print("wrap ->", await H(), "seg", (await pg.locator(".cad-seg").inner_text()).replace("\n","|"))
            for k in range(8): await pg.click(".cad-nb.nx"); await pg.wait_for_timeout(120)
            print("at", await H(), "next dis", await pg.locator(".cad-nb.nx").is_disabled())
            await pg.click('.cad-seg button:has-text("IN")'); await pg.wait_for_timeout(300); print("seg jump ->", await H())
            # reload keeps
            await pg.reload(); await pg.wait_for_timeout(1500); print("reload hole", await H(), (await pg.locator(".cad-seg").inner_text()).replace("\n","|"))
            # 第一
            await pg.click(".cad-course"); await pg.wait_for_timeout(250); await pg.click(".cad-sheet .md-course .rr-ed"); await pg.wait_for_timeout(300); await pg.click(".combo .cname"); await pg.wait_for_timeout(300)
            await pg.click('.clist .cr:has-text("第一")'); await pg.wait_for_timeout(500)
            print("第一 panel:", (await pg.locator(".combo").inner_text()).replace("\n"," "))
            await pg.screenshot(path=O+f"{sch}{W}_3.png")
            await pg.click('.combo .cbr >> nth=1 >> button >> nth=1'); await pg.wait_for_timeout(300)
            print("第一 after group:", (await pg.locator(".combo").inner_text()).replace("\n"," "))
            await pg.click(".cad-sheet .finbar .ok"); await pg.wait_for_timeout(300); print("top", (await T()).replace("\n"," "))
            # 南寶 still nine panel
            await pg.click(".cad-course"); await pg.wait_for_timeout(250); await pg.click(".cad-sheet .md-course .rr-ed"); await pg.wait_for_timeout(300); await pg.click(".combo .cname"); await pg.wait_for_timeout(300)
            await pg.click('.clist .cr:has-text("南寶")'); await pg.wait_for_timeout(400)
            print("南寶 panel:", (await pg.locator(".combo").inner_text()).replace("\n"," "))
            print("errs",errs); await ctx.close()
        await b.close()
asyncio.run(main())
