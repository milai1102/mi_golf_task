import os, asyncio, json
from playwright.async_api import async_playwright
d = lambda v: v*180/2**31
TEE=(d(276218362),d(1436102968)); S2=(d(276233641),d(1436103681))
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch()
        ctx=await b.new_context(viewport={"width":393,"height":760},permissions=["geolocation"],geolocation={"latitude":TEE[0],"longitude":TEE[1],"accuracy":5})
        pg=await ctx.new_page(); await pg.add_init_script("localStorage.setItem('__cad_autohole','1');localStorage.__cad_noask=localStorage.__cad_pluspanel=1"); errs=[]; pg.on("pageerror",lambda e:errs.append(str(e)))
        await pg.goto(os.environ.get("CAD_BASE","http://localhost:8765")+"/reports/caddie.html"); await pg.wait_for_timeout(2500)
        async def add(c, lie=None):
            await pg.click(".cad-add"); await pg.wait_for_timeout(300)
            if lie: await pg.click(f'.cad-sheet .lies button[data-l="{lie}"]')
            await pg.click(f'.cad-sheet .clubs3 button[data-c="{c}"]'); await pg.evaluate("()=>{const b=document.querySelector('.cad-sheet .finbar .ok');if(b&&document.querySelector('.cad-sheet .clubs3'))b.click()}"); await pg.wait_for_timeout(400)
        await add("1W")
        await ctx.set_geolocation({"latitude":S2[0],"longitude":S2[1],"accuracy":6}); await pg.wait_for_timeout(4000)
        await add("H","W")
        await pg.locator('.hud.br .r.done[data-n]').last.click(); await pg.wait_for_timeout(300)
        await pg.click('.cad-sheet .lies button[data-l="O1"]'); await pg.wait_for_timeout(300)
        on=await pg.evaluate("[...document.querySelectorAll('.cad-sheet .lies button.on')].map(b=>b.dataset.l)")
        await pg.evaluate("()=>{const n=document.querySelectorAll('.cad-sheet .nums:not([data-f=pen])');if(n.length>=3&&!n[2].querySelector('button.on')){const b=[...n[2].querySelectorAll('button')].find(x=>x.textContent==='3');if(b)b.click()}}"); await pg.click('.cad-sheet .finbar .ok'); await pg.reload(); await pg.wait_for_timeout(2000)
        st=json.loads(await pg.evaluate("localStorage.getItem('mi-caddie-shots')"))
        s=list(st['holes'].values())[0]['s']
        print('selected',on,'saved',[(x.get('l'),x.get('hz'),x.get('pen')) for x in s],'OK' if s[1].get('hz')=='O1' and s[1].get('pen')==1 else 'BAD',errs)
        await b.close()
asyncio.run(main())
