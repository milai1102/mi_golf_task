import asyncio, sys
from playwright.async_api import async_playwright
import cadlib
O="/home/claude/shot/msg_"
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch()
        sch=sys.argv[1]; W=int(sys.argv[2])
        ctx=await b.new_context(viewport={"width":W,"height":740},device_scale_factor=2,color_scheme=sch,timezone_id="Asia/Taipei")
        pg=await ctx.new_page(); errs=[]; pg.on("pageerror",lambda e:errs.append(str(e)))
        await pg.goto("http://localhost:8765/reports/caddie.html"); await pg.wait_for_timeout(1500)
        info=await pg.evaluate("""()=>{const d=REPORT.sections.find(s=>s.kind==='caddie').data;const ci=d.findIndex(c=>c.short==='楊梅');const H=d[ci].layouts[0].holes[0];return {ci,tee:H.tee,pin:H.pin}}""")
        ci=info["ci"]; tee=info["tee"]; pin=info["pin"]
        chip=[round(tee[0]+(pin[0]-tee[0])*0.88), round(tee[1]+(pin[1]-tee[1])*0.88)]
        await pg.evaluate("""([ci,tee,chip])=>{const day=new Date().toLocaleDateString('sv');localStorage.clear();localStorage.setItem('mi-caddie-mode',JSON.stringify({day,sim:true,man:true}));localStorage.setItem('mi-caddie',JSON.stringify([ci,0,'楊梅',0,day]));localStorage.__cad_noask=1;localStorage.__cad_tap=1;
          const now=Date.now();localStorage.setItem('mi-caddie-sim',JSON.stringify({day,holes:{'楊梅|0|1':{s:[{p:tee,c:'一號木桿',t:now-600000,l:'T'},{p:chip,c:'A杆',t:now-120000,l:'R'}],pen:0,putts:null}}}))}""",[ci,tee,chip])
        await pg.reload(); await pg.wait_for_timeout(2000)
        M=pg.locator(".cad-msg")
        async def S(n):
            await pg.wait_for_timeout(250); print(n, repr(await M.inner_text())); await pg.screenshot(path=f"{O}{sch}{W}_{n}.png")
        await pg.click(".cad-finb"); await pg.wait_for_timeout(300)
        await pg.click('.cad-sheet .nums >> nth=0 >> text="4"'); await pg.click('.cad-sheet .nums >> nth=1 >> text="2"'); await pg.click('.cad-sheet .ok'); await S("1fill")
        c=await pg.evaluate("""()=>{const e=document.querySelector('.cad-map > svg circle[data-i="2"]');const r=e.getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]}""")
        await pg.mouse.move(c[0],c[1]); await pg.mouse.down()
        for k in range(1,10): await pg.mouse.move(c[0]-k*7,c[1]+k*3); await pg.wait_for_timeout(40)
        await pg.mouse.up(); await S("2drag")
        # tap on empty area -> ask
        m=await pg.locator(".cad-map > svg").bounding_box()
        await pg.mouse.click(m["x"]+m["width"]*0.3,m["y"]+m["height"]*0.75); await pg.wait_for_timeout(600); await S("3ask")
        # close via x area
        bb=await M.bounding_box()
        await pg.mouse.click(bb["x"]+bb["width"]-30,bb["y"]+30); await pg.wait_for_timeout(300); print("after x empty:", await M.inner_text()=="")
        print("errs",errs); await ctx.close(); await b.close()
asyncio.run(main())
