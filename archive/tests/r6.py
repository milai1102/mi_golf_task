import asyncio, json, sys
from playwright.async_api import async_playwright
O="/tmp/golf_tests/r6_"
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch()
        sch=sys.argv[1] if len(sys.argv)>1 else "dark"; W=int(sys.argv[2]) if len(sys.argv)>2 else 393
        ctx=await b.new_context(viewport={"width":W,"height":780},device_scale_factor=2,color_scheme=sch,timezone_id="Asia/Taipei",permissions=["clipboard-read","clipboard-write"])
        pg=await ctx.new_page(); errs=[]; pg.on("pageerror",lambda e:errs.append(str(e)))
        await pg.goto("http://localhost:8765/reports/caddie.html"); await pg.wait_for_timeout(1500)
        info=await pg.evaluate("""()=>{const d=REPORT.sections.find(s=>s.kind==='caddie').data;const ci=d.findIndex(c=>c.short==='楊梅');const H=d[ci].layouts[0].holes[0];return {ci,tee:H.tee,pin:H.pin,par:H.par}}""")
        ci=info["ci"]; tee=info["tee"]; pin=info["pin"]
        chip=[round(tee[0]+(pin[0]-tee[0])*0.88), round(tee[1]+(pin[1]-tee[1])*0.88)]
        await pg.evaluate("""([ci,tee,chip])=>{const day=new Date().toLocaleDateString('sv');localStorage.clear();localStorage.setItem('mi-caddie-mode',JSON.stringify({day,mode:'post',d:day,man:true}));localStorage.setItem('mi-caddie',JSON.stringify([ci,0,'楊梅',0,day]));localStorage.__cad_noask=1;
          const now=Date.now();localStorage.setItem('mi-caddie-post',JSON.stringify({[day]:{day,holes:{'楊梅|0|1':{s:[{p:tee,c:'一號木桿',t:now-600000,l:'T'},{p:chip,c:'A杆',t:now-120000,l:'R'}],pen:0,putts:null}}}}))}""",[ci,tee,chip])
        await pg.reload(); await pg.wait_for_timeout(2000)
        S=lambda n: pg.screenshot(path=f"{O}{sch}{W}_{n}.png")
        await S("0")
        await pg.click(".cad-finb"); await pg.wait_for_timeout(300)
        await pg.click('.cad-sheet .nums >> nth=0 >> text="4"'); await pg.click('.cad-sheet .nums >> nth=1 >> text="2"'); await pg.evaluate("()=>{const n=document.querySelectorAll('.cad-sheet .nums');if(n.length>=3&&!n[2].querySelector('button.on')){const b=[...n[2].querySelectorAll('button')].find(x=>x.textContent==='3');if(b)b.click()}}"); await pg.click('.cad-sheet .ok'); await pg.wait_for_timeout(800)
        st=await pg.evaluate("""()=>{const o=(o=>o[Object.keys(o)[0]])(JSON.parse(localStorage.getItem('mi-caddie-post')));return o.holes['楊梅|0|1'].s.map(z=>[z.c,z.p,z.est?1:0])}""")
        print("after score:", st); await S("1")
        print("hud:", (await pg.locator(".hud.br").inner_text()).replace("\n"," "))
        # drag shot 3 mid-drag screenshot
        c=await pg.evaluate("""()=>{const e=document.querySelector('.cad-map > svg circle[data-i="2"]');const r=e.getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]}""")
        await pg.mouse.move(c[0],c[1]); await pg.mouse.down()
        for k in range(1,10): await pg.mouse.move(c[0]-k*7,c[1]+k*3); await pg.wait_for_timeout(40)
        await pg.wait_for_timeout(150); await S("2drag")
        mid=(await pg.locator(".hud.br").inner_text()).replace("\n"," ")
        await pg.mouse.up(); await pg.wait_for_timeout(600)
        print("mid-drag hud:", mid); print("after drag hud:", (await pg.locator(".hud.br").inner_text()).replace("\n"," "))
        print("stored before tap:", await pg.evaluate("()=>(o=>o[Object.keys(o)[0]])(JSON.parse(localStorage.getItem('mi-caddie-post'))).holes['楊梅|0|1'].s.map(z=>z.p)"))
        # tap est shot 2 -> 完成 confirms
        c=await pg.evaluate("""()=>{const e=document.querySelector('.cad-map > svg circle[data-i="1"]');const r=e.getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2,e.getAttribute('stroke-dasharray')]}""")
        await pg.mouse.click(c[0]+3,c[1]+3); await pg.wait_for_timeout(700); await pg.evaluate("()=>{const n=document.querySelectorAll('.cad-sheet .nums');if(n.length>=3&&!n[2].querySelector('button.on')){const b=[...n[2].querySelectorAll('button')].find(x=>x.textContent==='3');if(b)b.click()}}"); await pg.click(".cad-sheet .finbar .ok"); await pg.wait_for_timeout(400)
        d2=await pg.evaluate("""()=>document.querySelector('.cad-map > svg circle[data-i="1"]').getAttribute('stroke-dasharray')""")
        print("stored after 完成:", await pg.evaluate("()=>(o=>o[Object.keys(o)[0]])(JSON.parse(localStorage.getItem('mi-caddie-post'))).holes['楊梅|0|1'].s.map(z=>z.p)"), (await pg.locator(".hud.br").inner_text()).replace("\n"," "))
        print("dash before/after 完成:", c[2][:6] if c[2] else c[2], d2)
        # zoom -> minimap image
        m=await pg.locator(".cad-map > svg").bounding_box(); await pg.mouse.move(m["x"]+m["width"]/2,m["y"]+m["height"]/2); await pg.mouse.wheel(0,-600); await pg.wait_for_timeout(500)
        print("minimap image:", await pg.locator(".hud.bl image").count()); await S("3mini")
        print("errs:",errs); await ctx.close(); await b.close()
asyncio.run(main())
