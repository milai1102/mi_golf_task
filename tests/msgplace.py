# 訊息不擋重點：拖圈、新增一桿只出現點旁的小字；「在這裡補一桿？」放在離點較遠的一側
# 用法：python3 tests/msgplace.py [dark|light] [寬度]
import asyncio, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from playwright.async_api import async_playwright
import cadlib
O = "/tmp/golf_tests/mp_"
async def main():
    sch = sys.argv[1] if len(sys.argv) > 1 else "dark"; W = int(sys.argv[2]) if len(sys.argv) > 2 else 393
    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx = await b.new_context(viewport={"width": W, "height": 760}, device_scale_factor=2, color_scheme=sch, timezone_id="Asia/Taipei")
        pg = await ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.goto(__import__("os").environ.get("CAD_URL", "http://localhost:8765/reports/caddie.html")); await pg.wait_for_timeout(1200)
        await pg.evaluate("""()=>{const td=new Date().toLocaleDateString('sv');const y0=new Date();y0.setDate(y0.getDate()-1);const yd=y0.toLocaleDateString('sv');const day=yd;localStorage.clear();localStorage.setItem('mi-caddie-mode',JSON.stringify({day:td,mode:'post',d:day,man:true}));const d=REPORT.sections.find(s=>s.kind==='caddie').data;const ci=d.findIndex(c=>c.short==='楊梅');const H=d[ci].layouts[0].holes[0],t=H.tee,q=H.pin;const P=f=>[Math.round(t[0]+(q[0]-t[0])*f),Math.round(t[1]+(q[1]-t[1])*f)];localStorage.setItem('mi-caddie',JSON.stringify([ci,0,'楊梅',0,day]));localStorage.__cad_noask=1;sessionStorage.setItem('mi-cad-past',day);
          const now=Date.now();localStorage.setItem('mi-caddie-post',JSON.stringify({[day]:{day,holes:{'楊梅|0|1':{s:[{p:t,c:'一號木桿',t:now-600000,l:'T'},{p:P(0.5),c:'鐵木桿',t:now-400000,l:'F'},{p:P(0.85),c:'A杆',t:now-200000,l:'R'}],pen:0,putts:null}}}}))}""")
        await pg.reload(); await pg.wait_for_timeout(2000)
        M = pg.locator(".cad-msg")
        async def circ(i):
            return await pg.evaluate(f"""()=>{{const e=document.querySelector('.cad-map > svg circle[data-i="{i}"]');const r=e.getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]}}""")
        async def state(tag):
            m = await M.bounding_box() if await M.inner_text() else None
            tg = await pg.locator(".cad-tag:not(.ar)").all_inner_texts()
            return tag, (await M.inner_text()).replace("\n", "/"), tg, m and [round(m["y"]), round(m["y"] + m["height"])]
        ok = True
        mb = await pg.locator(".cad-map").bounding_box()
        await pg.mouse.dblclick(mb["x"] + mb["width"] * 0.5, mb["y"] + mb["height"] * 0.5); await pg.wait_for_timeout(600)   # 點兩下回到整洞
        # 拖動第 2 桿（中間）與第 3 桿（上方）
        for i in (1, 2):
            c = await circ(i)
            await pg.mouse.move(*c); await pg.mouse.down()
            for k in range(1, 8): await pg.mouse.move(c[0] + k * 4, c[1] + k * 2); await pg.wait_for_timeout(30)
            await pg.mouse.up(); await pg.wait_for_timeout(250)
            q = (await M.inner_text()).replace("\n", "/"); print(" 放開後問：", q); ok &= "移到這裡" in q   # 拖圈放開先問（2026-12-18：不小心拖到不能默默改）
            if i == 2:   # 第 3 桿按「復原」：回到原位
                await pg.click(".cad-msg .askb:not(.ok)"); await pg.wait_for_timeout(300); c2 = await circ(i)
                print(" 復原後位置差", round(c2[0] - c[0]), round(c2[1] - c[1])); ok &= abs(c2[0] - c[0]) < 2 and abs(c2[1] - c[1]) < 2
                await pg.mouse.move(*c); await pg.mouse.down()
                for k in range(1, 8): await pg.mouse.move(c[0] + k * 4, c[1] + k * 2); await pg.wait_for_timeout(30)
                await pg.mouse.up(); await pg.wait_for_timeout(250)
            await pg.click(".cad-msg .cad-dragq"); await pg.wait_for_timeout(200)
            st = await state(f"drag{i+1}"); print(st); ok &= st[1] == "" and any("已更新" in x for x in st[2])
            await pg.screenshot(path=f"{O}{sch}{W}_drag{i+1}.png")
            await pg.wait_for_timeout(2300); n = await pg.locator(".cad-tag:not(.ar)").count(); print(" tag after 2.3s:", n); ok &= n == 0
        # 點空白：上半部與下半部
        for name, fy in (("ask_top", 0.25), ("ask_low", 0.72)):
            x, y = mb["x"] + mb["width"] * 0.25, mb["y"] + mb["height"] * fy
            await pg.wait_for_timeout(900); await pg.mouse.click(x, y); await pg.wait_for_timeout(700)
            st = await state(name); print(st)
            m = await M.bounding_box(); cover = m and m["y"] - 12 <= y <= m["y"] + m["height"] + 12
            print(" 點的位置", round(y), "被訊息蓋住" if cover else "沒有被蓋住"); ok &= bool(m) and not cover
            await pg.screenshot(path=f"{O}{sch}{W}_{name}.png")
            await pg.click(".cad-msg .askb:not(.ok)"); await pg.wait_for_timeout(300)
        # 新增一桿：小字，不跳訊息
        await cadlib.club(pg, "H"); await pg.wait_for_timeout(300)
        st = await state("add"); print(st); ok &= st[1] == "" and any("④" in x for x in st[2])
        await pg.screenshot(path=f"{O}{sch}{W}_add.png")
        print("errs:", errs); print("全部通過" if ok and not errs else "有問題")
        await ctx.close(); await b.close()
asyncio.run(main())
