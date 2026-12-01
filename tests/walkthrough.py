# 一洞完整走一遍（正式模式、模擬 GPS）：每一步截圖＋檢查。給使用者看「這版真的有改好」用
# 用法：walkthrough.py [dark|light] [寬度]
import asyncio, json, sys, os, re
from playwright.async_api import async_playwright
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from playlive import HS, CI, mix  # noqa
SCH = sys.argv[1] if len(sys.argv) > 1 else 'dark'; W = int(sys.argv[2]) if len(sys.argv) > 2 else 393
O = f"/tmp/golf_tests/walk_{SCH}{W}_"; ok = []; n_shot = [0]
def check(name, cond, extra=""):
    ok.append(bool(cond)); print(("OK  " if cond else "BAD ") + name, extra)
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); H = HS[0]; g0 = mix(H, 0)
        ctx = await b.new_context(viewport={"width": W, "height": 800}, device_scale_factor=2, color_scheme=SCH, timezone_id="Asia/Taipei", permissions=["geolocation"], geolocation={"latitude": g0[0], "longitude": g0[1], "accuracy": 5})
        pg = await ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.goto("http://localhost:8765/reports/caddie.html"); await pg.wait_for_timeout(300)
        await pg.evaluate("ci=>{localStorage.clear();const d=new Date().toLocaleDateString('sv');localStorage.__cad_noask=1;localStorage.setItem('mi-caddie',JSON.stringify([ci,0,'楊梅',0,d]));localStorage.setItem('mi-caddie-mode',JSON.stringify({day:d,mode:'live',d,man:true}))}", CI)
        await pg.reload(); await pg.wait_for_timeout(4000)
        rec = lambda: pg.evaluate("()=>(JSON.parse(localStorage.getItem('mi-caddie-shots')||'{}').holes||{})['楊梅|0|1']||{s:[]}")
        tl = lambda: pg.evaluate("()=>{const e=document.querySelector('.hud.tl b');return e?e.textContent:''}")
        seg = lambda: pg.evaluate("()=>{const e=document.querySelector('.cad-map svg text.cad-seg.live');return e?e.textContent:''}")
        shot = lambda name: pg.screenshot(path=O + name + ".png")
        check("1 在發球台：沒按定位，燈自己亮", 'live' in (await pg.get_attribute(".cad-here", "class") or ""), await tl()); await shot("01tee")
        await pg.click(".cad-add"); await pg.wait_for_timeout(600)
        check("2 按＋：這一桿已經記下（還沒選桿）", len((await rec())['s']) == 1)
        check("2 面板有「👉 點球桿」、球桿區黃框在閃", '點球桿' in (await pg.locator(".cad-sheet .lab.needl").text_content()) and await pg.locator(".cad-sheet .clubs3.need").count() == 1); await shot("02panel")
        await pg.mouse.click(W // 2, 120); await pg.wait_for_timeout(250); await shot("03tapout")
        check("3 點面板外面：面板不關、提示抖一下", await pg.locator(".cad-sheet .clubs3").count() == 1 and await pg.locator(".cad-sheet .shake").count() >= 1)
        await pg.wait_for_timeout(500); await pg.locator('.cad-sheet .clubs3 button[data-c="1W"]').click(); await pg.wait_for_timeout(500)
        s = (await rec())['s']; check("4 點 1W：面板關掉、記成 1W", s[0]['c'] == '一號木桿' and not s[0].get('tc') and await pg.locator(".cad-sheet .clubs3").count() == 0); await shot("04after1W")
        T, S, B, PL = [], [], [], []
        brt = lambda: pg.evaluate("()=>[...document.querySelectorAll('.hud.br .r.done')].map(e=>e.innerText.replace(/\\s+/g,' '))")
        plan = lambda: pg.evaluate("()=>[...document.querySelectorAll('.hud.br .r.plan')].map(e=>e.innerText.replace(/\\s+/g,' ')).join(' / ')")
        # 左上距離不壓到地圖：在定位右邊，下面沒有旗子
        ovl = lambda: pg.evaluate("""()=>{const t=document.querySelector('.hud.tl');if(!t)return 'no tl';const a=t.getBoundingClientRect(),b=document.querySelector('.cad-here').getBoundingClientRect(),g=document.querySelector('.cad-gps .cad-add')||document.querySelector('.cad-add');const c=g.getBoundingClientRect();const bad=[];if(a.left<b.right)bad.push('壓到定位');if(a.right>c.left&&a.top<c.bottom)bad.push('壓到＋');[...document.querySelectorAll('.cad-map svg text, .cad-map svg path[fill="#e03131"], .cad-map svg polygon')].forEach(e=>{const r=e.getBoundingClientRect();if(r.width&&r.left<a.right&&r.right>a.left&&r.top<a.bottom&&r.bottom>a.top)bad.push(e.tagName+':'+(e.textContent||'').slice(0,8))});return bad.join(',')}""")
        for k, t in enumerate((0.2, 0.4, 0.6)):
            g = mix(H, t, 12); await ctx.set_geolocation({"latitude": g[0], "longitude": g[1], "accuracy": 5}); await pg.wait_for_timeout(2500)
            T.append(await tl()); S.append(await seg()); B.append(await brt()); PL.append(await plan()); print('   ', T[-1], '| 右下', B[-1], '| 接下來', PL[-1], '| 重疊', await ovl()); await shot(f"05cart{k+1}")
        num = lambda a: [int(re.sub(r'\D', '', x) or 0) for x in a]
        check("5 坐球車往前：左上離旗桿一直變小", num(T)[0] > num(T)[1] > num(T)[2] > 0, T)
        check("5 坐球車往前：黃色「1W → 現在」碼數一直變大", 0 < num(S)[0] < num(S)[1] < num(S)[2], S)
        check("5 右下「① 1W 碼數」跟著變大", len(set(map(str, B))) == 3 and all('1W' in x[0] for x in B), B)
        check("5 接下來的規劃跟著位置重算", len(set(PL)) >= 2, PL)
        check("5 左上距離不壓到定位、＋、旗子和字", (await ovl()) == '', await ovl())
        await pg.click(".cad-add"); await pg.wait_for_timeout(500); await pg.locator('.cad-sheet .clubs3 button[data-c="8i"]').first.click(); await pg.wait_for_timeout(400)
        g = mix(H, 0.97); await ctx.set_geolocation({"latitude": g[0], "longitude": g[1], "accuracy": 5}); await pg.wait_for_timeout(2500); await shot("06green")
        check("6 第二桿記好；走到果嶺離旗桿很近", len((await rec())['s']) == 2 and num([await tl()])[0] < 25, await tl())
        await pg.click(".cad-finb"); await pg.wait_for_timeout(500)
        onb = await pg.evaluate("()=>[...document.querySelectorAll('.cad-sheet .nums')][0].querySelector('button.on')?.textContent")
        check("7 記成績：幾 ON 已經是實心（照記的 2 桿）", onb == '2', onb)
        check("7 推桿那一列在閃", await pg.locator(".cad-sheet .nums.need").count() == 1 and '推桿' in (await pg.locator(".cad-sheet .lab.needl").text_content())); await shot("07score")
        await pg.locator(".cad-sheet .finbar .ok").click(); await pg.wait_for_timeout(250)
        check("8 還沒點推桿就按「先點推桿」：不關、抖一下", await pg.locator(".cad-sheet .finbar").count() == 1); await pg.wait_for_timeout(400)
        await pg.mouse.click(W // 2, 60); await pg.wait_for_timeout(250)
        check("8 點面板外面也不會關", await pg.locator(".cad-sheet .finbar").count() == 1); await pg.wait_for_timeout(400)
        await pg.locator(".cad-sheet .nums").nth(1).locator("button", has_text="2").first.click(); await pg.wait_for_timeout(300)
        check("9 點 2 推：換第一推幾步在閃", '幾步' in (await pg.locator(".cad-sheet .lab.needl").text_content())); await shot("09steps")
        await pg.locator(".cad-sheet .nums").nth(2).locator("button", has_text="4").first.click(); await pg.wait_for_timeout(300)
        check("10 點 4 步：完成變綠色、沒有在閃的", await pg.locator(".cad-sheet .ok.go").count() == 1 and await pg.locator(".cad-sheet .need").count() == 0); await shot("10ready")
        await pg.locator(".cad-sheet .finbar .ok").click(); await pg.wait_for_timeout(500)
        r = await rec(); check("11 完成：2 ON 2 推 4 步＝4 桿", r.get('on') == 2 and r.get('putts') == 2 and r.get('steps') == 4, {k: r.get(k) for k in ('on', 'putts', 'steps')}); await shot("11done")
        await pg.click(".cad-finb"); await pg.wait_for_timeout(400); await pg.locator(".cad-sheet button", has_text="修改成績").click(); await pg.wait_for_timeout(400)
        await pg.locator(".cad-sheet .nums").nth(1).locator("button", has_text="3").first.click(); await pg.wait_for_timeout(200); await shot("12change")
        await pg.locator(".cad-sheet .finbar .cxl").click(); await pg.wait_for_timeout(400)
        r = await rec(); check("12 改成 3 推再按取消：回到 2 推", r.get('putts') == 2 and await pg.locator(".cad-sheet .finbar").count() == 0, r.get('putts'))
        check("沒有 JS 錯誤", not errs, errs)
        await b.close()
    print("全部通過" if all(ok) else f"有 {ok.count(False)} 項沒過")
asyncio.run(main())
