import asyncio, sys
from playwright.async_api import async_playwright
import cadlib
O="/home/claude/shot/msg_"
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(); sch=sys.argv[1]; W=int(sys.argv[2])
        ctx=await b.new_context(viewport={"width":W,"height":740},device_scale_factor=2,color_scheme=sch,timezone_id="Asia/Taipei")
        pg=await ctx.new_page(); errs=[]; pg.on("pageerror",lambda e:errs.append(str(e)))
        await pg.goto("http://localhost:8765/reports/caddie.html"); await pg.wait_for_timeout(1200)
        await pg.evaluate("""()=>{const day=new Date().toLocaleDateString('sv');localStorage.clear();localStorage.setItem('mi-caddie-mode',JSON.stringify({day,sim:true,man:true}));const d=REPORT.sections.find(s=>s.kind==='caddie').data;const ci=d.findIndex(c=>c.short==='南寶');localStorage.setItem('mi-caddie',JSON.stringify([ci,0,'南寶',0,day]));localStorage.__cad_noask=1;localStorage.__cad_tap=1;}""")
        await pg.reload(); await pg.wait_for_timeout(1800)
        M=pg.locator(".cad-msg")
        async def S(n):
            await pg.wait_for_timeout(300); print(n, repr(await M.inner_text())); await pg.screenshot(path=f"{O}{sch}{W}_{n}.png")
        await cadlib.club(pg,"sg"); await S("4add1")
        await pg.wait_for_timeout(5000); await cadlib.club(pg,"sg"); await S("4add2")
        await pg.click(".cad-msg"); await pg.wait_for_timeout(300)
        m=await pg.locator(".cad-map > svg").bounding_box()
        await pg.mouse.click(m["x"]+m["width"]*0.3,m["y"]+m["height"]*0.62); await pg.wait_for_timeout(700); await S("5ask")
        print("errs",errs); await ctx.close(); await b.close()
asyncio.run(main())
