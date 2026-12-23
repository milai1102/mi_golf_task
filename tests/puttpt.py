# 開始推桿（使用者 2026-12-20）：按＋點「果嶺」（不自動預選），確認後記下推桿的起點（不是一桿）、圖上有記號和碼數、記成績面板寫第一推幾碼、點記號可移除
# 用法：puttpt.py [dark|light] [寬度]　環境變數 MI_PORT（預設 8904）。截圖在 /tmp/golf_tests/puttpt_*
import asyncio, json, sys, os, math, socket
from playwright.async_api import async_playwright
R0 = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/'
rep = open(R0 + 'reports/caddie.html', encoding='utf-8').read(); D = json.JSONDecoder().raw_decode(rep[rep.index('const REPORT = ') + 15:])[0]
D = __import__("cadlib").fill(D)   # 桿弟用球場簡圖時，球場資料從 data/course_model 轉（tests/cadlib.py）
D = __import__("cadlib").author_model(D)   # 公開網站的桿弟頁沒有作者的球桿樣本（PR #360）：照原本的算法算回來，瀏覽器用「看作者的高爾夫球資料」
sec = [x for x in D['sections'] if x.get('kind') == 'caddie'][0]; M = sec['model']; CI = [i for i, c in enumerate(sec['data']) if c['short'] == '楊梅'][0]
HS = sec['data'][CI]['layouts'][0]['holes']; CL = D.get('clubs') or {}
def ll(H, p):
    lat0, lon0, a, b, c, d, e, f = H['ll']; x, y = p; det = a * e - b * d
    return lat0 + (a * (y - f) - d * (x - c)) / det, lon0 + ((x - c) * e - b * (y - f)) / det
def pt(H, t, side=0):      # 沿發球台→旗桿 t 的地方，往旁邊 side 碼
    tx, ty = H['tee']; px, py = H['pin']; L = math.hypot(px - tx, py - ty); ux, uy = (px - tx) / L, (py - ty) / L
    return [tx + (px - tx) * t - uy * side / H['k'], ty + (py - ty) * t + ux * side / H['k']]
SCH = sys.argv[1] if len(sys.argv) > 1 else 'dark'; W = int(sys.argv[2]) if len(sys.argv) > 2 else 393
os.makedirs("/tmp/golf_tests/puttpt", exist_ok=True); O = f"/tmp/golf_tests/puttpt/puttpt_{SCH}{W}_"; ok = []
def check(name, cond, extra=""):
    ok.append(bool(cond)); print(("OK  " if cond else "BAD ") + name, "" if cond else extra)
def base(): return f"http://localhost:{os.environ.get('MI_PORT', '8904')}/reports/caddie.html"
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); HI = [i for i, h in enumerate(HS) if h['par'] in (4, 5) and (h.get('yd') or 0) > 330][0]; H = HS[HI]
        async def at(q): g = ll(H, q); await ctx.set_geolocation({"latitude": g[0], "longitude": g[1], "accuracy": 5}); await pg.wait_for_timeout(2500)
        g = ll(H, pt(H, 0.02, 55))
        ctx = await b.new_context(viewport={"width": W, "height": 760}, device_scale_factor=2, color_scheme=SCH, timezone_id="Asia/Taipei", permissions=["geolocation"], geolocation={"latitude": g[0], "longitude": g[1], "accuracy": 5})
        await __import__("cadlib").author(ctx)
        pg = await ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("console", lambda m: errs.append(m.text[:200]) if m.type == "error" and "Failed to load resource" not in m.text else None)
        await pg.goto(base()); await pg.wait_for_timeout(300)
        await pg.evaluate("([ci,hi,sch])=>{localStorage.clear();const d=new Date().toLocaleDateString('sv');localStorage.__cad_noask=1;localStorage['mi-theme-cad']=sch;localStorage.setItem('mi-caddie',JSON.stringify([ci,0,'楊梅',hi,d]));localStorage.setItem('mi-caddie-mode',JSON.stringify({day:d,mode:'live',d,man:true}))}", [CI, HI, SCH])
        await pg.reload(); await pg.wait_for_timeout(3500)
        hole = lambda: pg.evaluate("()=>{const o=JSON.parse(localStorage.getItem('mi-caddie-shots')||'{}');const k=Object.keys(o.holes||{})[0];return k?o.holes[k]:null}")
        async def plus_ok():
            await pg.click(".cad-add"); await pg.wait_for_timeout(400); await pg.locator(".cad-sheet .finbar .ok").click(); await pg.wait_for_timeout(400)
        await plus_ok(); await at(pt(H, 0.5)); await plus_ok()
        h0 = await hole(); check("記了兩桿、還沒有開始推桿", len(h0['s']) == 2 and not h0.get('pp'), h0)
        # 球道上按＋：不預選開始推桿，但有這顆鍵
        await at(pt(H, 0.8)); await pg.click(".cad-add"); await pg.wait_for_timeout(500)
        check("球道上：球位有「果嶺」格、沒有預選", await pg.locator(".cad-sheet .lies:not(.p2) button[data-l=G]").count() == 1 and await pg.locator(".cad-sheet .lies:not(.p2) button[data-l=G].on").count() == 0)
        await pg.screenshot(path=O + "panel2.png")
        await pg.locator(".cad-sheet .finbar .cxl").click(); await pg.wait_for_timeout(300)
        # 果嶺上按＋：不自動選果嶺（果嶺邊可能還是切；使用者 2026-12-20），自己點果嶺
        await at(H['pin']); await pg.click(".cad-add"); await pg.wait_for_timeout(500)
        check("果嶺上：不預選果嶺、確認鍵寫「確認」", await pg.locator(".cad-sheet .lies:not(.p2) button[data-l=G].on").count() == 0 and (await pg.locator(".cad-sheet .finbar .ok").text_content()).strip() == "確認")
        await pg.locator(".cad-sheet .lies:not(.p2) button[data-l=G]").click(); await pg.wait_for_timeout(300)
        check("點果嶺：確認鍵變「開始推桿」", await pg.locator(".cad-sheet .box.pp").count() == 1 and (await pg.locator(".cad-sheet .finbar .ok").text_content()).strip() == "開始推桿")
        check("開始推桿時結果、球桿列收起來", not await pg.locator(".cad-sheet .lies.p2").is_visible() and not await pg.locator(".cad-sheet .clubs3").is_visible())
        await pg.screenshot(path=O + "panel.png")
        await pg.locator(".cad-sheet .finbar .ok").click(); await pg.wait_for_timeout(600)
        h1 = await hole(); pp = h1.get('pp')
        check("確認後還是兩桿（開始推桿不算一桿）", len(h1['s']) == 2, len(h1['s']))
        check("記下推桿起點（位置）", pp and pp.get('p') and (pp.get('f') or pp.get('g')), pp)
        check("圖上有開始推桿的記號和碼數", await pg.locator("svg .cad-pp").count() == 1 and "推" in (await pg.locator("svg .cad-pptxt").text_content()))
        await at(pt(H, 0.9, 12)); await pg.wait_for_timeout(1500); await pg.screenshot(path=O + "map.png")
        # 再按＋：預選回到切桿，鍵上寫「改成這個位置」
        await pg.click(".cad-add"); await pg.wait_for_timeout(500)
        check("已經有推桿起點：不預選", await pg.locator(".cad-sheet .lies:not(.p2) button[data-l=G].on").count() == 0)
        await pg.locator(".cad-sheet .finbar .cxl").click(); await pg.wait_for_timeout(300)
        h2 = await hole(); check("取消：桿數不變、推桿起點還在", len(h2['s']) == 2 and h2.get('pp'), h2)
        # 記成績面板
        await pg.click(".cad-finb"); await pg.wait_for_timeout(400)
        await pg.locator('.cad-sheet .nums button', has_text="2").first.click(); await pg.wait_for_timeout(200)
        await pg.locator('.cad-sheet .lab', has_text="推桿").first.wait_for()
        pb = pg.locator('.cad-sheet .nums').nth(1).locator('button', has_text="2"); await pb.first.click(); await pg.wait_for_timeout(300)
        txt = await pg.locator(".cad-sheet .box").inner_text()
        check("記成績面板寫第一推幾碼", "第一推幾步（第一推" in txt, txt[:200])
        await pg.screenshot(path=O + "score.png")
        await pg.locator(".cad-sheet .finbar .cxl").click(); await pg.wait_for_timeout(300)
        # 點記號：問要不要移除
        await pg.evaluate("()=>{const c=document.querySelector('svg .cad-pp circle');c.dispatchEvent(new MouseEvent('click',{bubbles:true}))}")
        box = await pg.locator("svg .cad-pp circle").bounding_box()
        await pg.mouse.click(box['x'] + box['width'] / 2, box['y'] + box['height'] / 2); await pg.wait_for_timeout(800)
        asked = "移除開始推桿的點" in (await pg.locator(".cad-msg").inner_text())
        check("點記號：問要不要移除", asked)
        if asked:
            await pg.locator(".cad-msg .askb.ok").click(); await pg.wait_for_timeout(400)
            h3 = await hole(); check("移除後沒有推桿起點、桿數不變", not h3.get('pp') and len(h3['s']) == 2, h3)
        # 記好成績之後（✎ 改成績）也能補推桿起點：人離旗桿有真的距離
        await at(pt(H, 0.5)); await pg.click(".cad-add"); await pg.wait_for_timeout(400)
        pre = await pg.locator(".cad-sheet .hd b").first.inner_text(); await pg.locator(".cad-sheet .lies:not(.p2) button[data-l=G]").click(); await pg.wait_for_timeout(200)
        chk1 = not await pg.locator(".cad-sheet .lies.p2").is_visible()
        sel = await pg.locator(".cad-sheet .hd b").first.inner_text(); await pg.locator(".cad-sheet .lies:not(.p2) button[data-l=G]").click(); await pg.wait_for_timeout(200)
        chk2 = await pg.locator(".cad-sheet .lies:not(.p2) button[data-l=G].on").count() == 0 and await pg.locator(".cad-sheet .lies.p2").is_visible() and await pg.locator(".cad-sheet .clubs3").is_visible()
        back = await pg.locator(".cad-sheet .hd b").first.inner_text()
        check("面板標題：選到開始推桿寫「開始推桿」，取消選取變回第 N 桿", chk1 and chk2 and sel == "開始推桿" and back == pre and pre.startswith("第"), (pre, sel, back))
        await pg.locator(".cad-sheet .finbar .cxl").click(); await pg.wait_for_timeout(300)
        await at(pt(H, 0.93, 6)); await pg.click(".cad-finb"); await pg.wait_for_timeout(400)
        await pg.locator('.cad-sheet .nums').nth(0).locator('button', has_text="2").first.click(); await pg.wait_for_timeout(200)
        await pg.locator('.cad-sheet .nums').nth(1).locator('button', has_text="2").first.click(); await pg.wait_for_timeout(200)
        await pg.locator('.cad-sheet .nums').nth(2).locator('button', has_text="5").first.click(); await pg.wait_for_timeout(200)
        await pg.locator(".cad-sheet .finbar .ok").click(); await pg.wait_for_timeout(500)
        check("已記好成績（按鈕變改成績）", await pg.locator(".cad-add", has_text="改成績").count() == 1)
        await pg.click(".cad-add"); await pg.wait_for_timeout(500)
        check("改成績面板有「記推桿起點」", await pg.locator(".cad-sheet .ppsr .ppbtn", has_text="記推桿起點").count() == 1)
        await pg.locator(".cad-sheet .ppsr .ppbtn").first.click(); await pg.wait_for_timeout(400)
        h4 = await hole(); import math
        dpin = await pg.evaluate("()=>{const t=[...document.querySelectorAll('.cad-sheet .ppsr span')].map(e=>e.textContent).join('');return t}")
        check("成績記好後補到推桿起點、離旗桿有距離", h4.get('pp') and "離旗桿" in dpin and "離旗桿 0 碼" not in dpin, (h4.get('pp'), dpin))
        await pg.screenshot(path=O + "score2.png")
        await pg.locator(".cad-sheet .finbar .ok").click(); await pg.wait_for_timeout(800); await pg.screenshot(path=O + "map2.png")
        print("errs:", errs); check("沒有 JS 錯誤", not errs)
        await b.close()
    print("全部通過" if all(ok) else f"有 {ok.count(False)} 項沒過")
asyncio.run(main())
