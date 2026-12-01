# 舊圖框存的擊球（楊梅 12/1 打完後才換成 Garmin 圖框）：有 GPS 的桿要照 GPS 重新放到新圖框
# 用法：reframe.py <複製紀錄的檔案> [dark|light] [寬度]
import asyncio, json, sys, math
from playwright.async_api import async_playwright
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from playlive import HS, CI  # noqa
d = json.load(open(sys.argv[1])); SCH = sys.argv[2] if len(sys.argv) > 2 else 'dark'; W = int(sys.argv[3]) if len(sys.argv) > 3 else 393
def l2p(H, q):
    lat0, lon0, a, b, c, dd, e, f = H['ll']; u = q[0] - lat0; v = q[1] - lon0
    return c + a * v + b * u, f + dd * v + e * u
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); ctx = await b.new_context(viewport={"width": W, "height": 800}, device_scale_factor=2, color_scheme=SCH, timezone_id="Asia/Taipei")
        pg = await ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.goto("http://localhost:8765/reports/caddie.html"); await pg.wait_for_timeout(300)
        await pg.evaluate("([ci,day])=>{localStorage.clear();const d=new Date().toLocaleDateString('sv');day.day=d;localStorage.__cad_noask=1;localStorage.setItem('mi-caddie-shots',JSON.stringify(day));localStorage.setItem('mi-caddie',JSON.stringify([ci,0,'楊梅',11,d]));localStorage.setItem('mi-caddie-mode',JSON.stringify({day:d,mode:'live',d,man:true}))}", [CI, d['day']])
        await pg.reload(); await pg.wait_for_timeout(3000)
        st = await pg.evaluate("()=>JSON.parse(localStorage.getItem('mi-caddie-shots')).holes")
        worst = 0
        for k, r in st.items():
            H = HS[int(k.split('|')[2]) - 1]
            for z in r['s']:
                if z.get('f'): x, y = l2p(H, z['f']); worst = max(worst, math.hypot(x - z['p'][0], y - z['p'][1]) * H['k'])
        print("有 GPS 的桿和 GPS 最大差距", round(worst, 1), "碼", "OK" if worst < 2 else "BAD")
        await pg.screenshot(path=f"/tmp/golf_tests/reframe_{SCH}{W}_12.png")
        await pg.click(".cad-side.nx, button:has-text('下一洞')"); await pg.wait_for_timeout(800)
        await pg.screenshot(path=f"/tmp/golf_tests/reframe_{SCH}{W}_13.png")
        await pg.reload(); await pg.wait_for_timeout(2000)
        st2 = await pg.evaluate("()=>JSON.parse(localStorage.getItem('mi-caddie-shots')).holes")
        same = all(z.get('fr') for r in st2.values() for z in r['s']) and json.dumps(st2, sort_keys=True) == json.dumps(st, sort_keys=True)
        print("每一桿都蓋上圖框、重新整理不會再動", "OK" if same else "BAD"); print("errs", errs)
        await b.close()
asyncio.run(main())
