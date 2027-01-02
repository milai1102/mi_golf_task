# 桿弟按「＋」選球桿的那一張：名單＝「我的球袋」裡的，清單以外自己打的桿（57°、2i）也在（使用者 2027-01-01；以前固定那 11 支，球袋放了 5H、56° 也選不到）
# 用法：CAD_BASE=http://127.0.0.1:埠 clubpick.py [light|dark] [寬度]；截圖 $MI_OUT（預設 /tmp/golf_tests/）clubpick_*.png
import asyncio, os, re, sys
W = next((int(x) for x in sys.argv[1:] if x.isdigit()), 393); TH = next((x for x in sys.argv[1:] if x in ("light", "dark")), "light"); sys.argv = sys.argv[:1]
from playwright.async_api import async_playwright
T = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, T); import quickcam as Q  # noqa
GEO = re.search(r'^GEO = """([\s\S]*?)"""', open(T + "/teemiss.py", encoding="utf-8").read(), re.M).group(1)
OUT = os.environ.get("MI_OUT", "/tmp/golf_tests/"); ok = []
def check(n, c, x=""): ok.append(bool(c)); print(("OK  " if c else "BAD ") + n, "" if c else x, flush=True)
LIST = "()=>[...document.querySelectorAll('.cad-sheet .clubs3 button')].map(b=>b.dataset.c)"
SHOTS = "k=>(((JSON.parse(localStorage['mi-caddie-shots']||'{}').holes||{})[k])||{s:[]}).s.map(z=>z.c)"
BAG = {"一號木桿": [200, 0, 1, "full"], "三號木杆": [180, 0, 0, "full"], "鐵木桿": [160, 0, 0, "full"], "5號鐵木桿": [150, 0, 1, "full"], "2鐵": [175, 0, 1, "full"], "7鐵": [130, 0, 1, "full"], "8鐵": [120, 0, 0, "full"], "54度": [70, 0, 0, "chip"], "57度": [62, 0, 1, "chip"]}

async def main():
    os.makedirs(OUT, exist_ok=True)
    async with async_playwright() as p:
        b = await p.chromium.launch(); er = []
        async def new(ref, at=0):
            o, X = Q.state("揚昇", 0, 1); o["__cad_pluspanel"] = "1"; c = await b.new_context(viewport={"width": W, "height": 793}, device_scale_factor=2, has_touch=True, is_mobile=True, color_scheme=TH); await c.route("**/wmts*/**", lambda r: r.abort()); await c.add_init_script(GEO)
            g = await c.new_page(); g.set_default_timeout(9000); g.on("pageerror", lambda e: er.append(str(e)[:300])); await g.goto(Q.B + "about.html")
            await g.evaluate("([o,t,r])=>{localStorage.clear();for(const k in o)localStorage[k]=o[k];localStorage['mi-gps-ok']='1';localStorage['mi-theme-cad']=t;delete localStorage['mi-caddie-ref'];if(r)localStorage['mi-caddie-ref']=JSON.stringify({ed:1,c:r})}", [o, TH, ref])
            await g.evaluate("([a,b])=>__fix(a,b,5)", Q.ll(X, Q.along(X, at))); await g.goto(Q.B + "caddie.html"); await g.wait_for_selector(".cad-map>svg"); await g.wait_for_timeout(2000); return c, g, X
        c, g, X = await new(BAG); await g.locator(".cad-add").click(); await g.wait_for_timeout(400); L = await g.evaluate(LIST); await g.screenshot(path=f"{OUT}clubpick_1_{TH}_{W}.png")
        check("名單＝球袋裡的，遠的在前；5H、2i、57° 都在，沒帶的 3W、8i、54° 不在", L[:3] == ["1W", "2i", "5H"] and L[-1] == "57°" and not {"3W", "H", "8i", "54°"} & set(L), L)
        await g.locator('.cad-sheet .clubs3 button[data-c="57°"]').click(); await g.locator(".cad-sheet .finbar .ok").click(); await g.wait_for_timeout(500); z = await g.evaluate(SHOTS, "揚昇|0|1"); tx = await g.locator(".cad-map").inner_text()
        check("選 57°：記成 57度，圖上寫 57°", z == ["57度"] and "57°" in tx and "57度" not in tx, (z, tx))
        await g.evaluate("()=>{const o=JSON.parse(localStorage['mi-caddie-ref']);o.c['57度'][2]=0;localStorage['mi-caddie-ref']=JSON.stringify(o)}"); await g.reload(); await g.wait_for_selector(".cad-map>svg"); await g.wait_for_timeout(2000); await g.locator(".cad-map .hud.br .r.done").first.click(); await g.wait_for_timeout(400); L = await g.evaluate(LIST)
        check("後來從球袋拿掉：改那一桿的時候還在、還是選著的", "57°" in L and await g.locator(".cad-sheet .clubs3 button.on").get_attribute("data-c") == "57°", L); await c.close()
        c, g, X = await new(None); await g.locator(".cad-add").click(); await g.wait_for_timeout(400); L = await g.evaluate(LIST)
        check("沒動過球袋的人：照舊 11 支都在", set(L) == {"1W", "3W", "H", "6i", "7i", "8i", "9i", "P", "A", "54°", "60°"}, L); await c.close()
        check("沒有程式錯誤", not er, er); await b.close()
    print("全部通過" if all(ok) else f"{ok.count(False)} 項沒過"); sys.exit(0 if all(ok) else 1)
asyncio.run(main())
