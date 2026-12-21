# 第一 帕瑪：洞號照實際計分卡、18 洞都選得到；位置還沒確認的洞（11、12、14）退化成示意洞（寫「示意圖」、照碼數給建議），按＋照樣記（2026-12-19 起，原本是「圖未確認・只記 GPS」不給建議）
# 用法：palmer18.py [dark|light] [寬度]
import asyncio, json, sys, os
from playwright.async_api import async_playwright
PORT = os.environ.get('MI_PORT', '8765'); R0 = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/'
rep = open(R0 + 'reports/caddie.html', encoding='utf-8').read(); D = json.JSONDecoder().raw_decode(rep[rep.index('const REPORT = ') + 15:])[0]
D = __import__("cadlib").fill(D)   # 桿弟用球場簡圖時，球場資料從 data/course_model 轉（tests/cadlib.py）
sec = [x for x in D['sections'] if x.get('kind') == 'caddie'][0]; CI = [i for i, c in enumerate(sec['data']) if c['short'] == '第一' and any(L['cid'] == '032569' for L in c['layouts'])][0]   # 第一有兩組（阿諾、帕瑪）各一筆
LS = sec['data'][CI]['layouts']; LI = [i for i, L in enumerate(LS) if L['cid'] == '032569'][0]; HS = LS[LI]['holes']
CARD = {1: (5, 475), 2: (4, 417), 3: (3, 166), 4: (5, 550), 5: (4, 395), 6: (3, 179), 7: (5, 495), 8: (4, 391), 9: (4, 360), 10: (3, 180), 11: (4, 362), 12: (4, 331), 13: (3, 142), 14: (5, 549), 15: (3, 124), 16: (4, 406), 17: (4, 446), 18: (5, 506)}
def ll(H, p):
    lat0, lon0, a, b, c, d, e, f = H['ll']; x, y = p; det = a * e - b * d
    return lat0 + (a * (y - f) - d * (x - c)) / det, lon0 + ((x - c) * e - b * (y - f)) / det
SCH = sys.argv[1] if len(sys.argv) > 1 else 'dark'; W = int(sys.argv[2]) if len(sys.argv) > 2 else 393
O = f"/tmp/golf_tests/palmer_{SCH}{W}_"; ok = []
def check(name, cond, extra=""):
    ok.append(bool(cond)); print(("OK  " if cond else "BAD ") + name, extra)
check("帕瑪 18 洞，洞號 1–18", [H['h'] for H in HS] == list(range(1, 19)), [H['h'] for H in HS])
check("每洞 Par、碼數和計分卡一樣", all((H['par'], H['yd']) == CARD[H['h']] for H in HS), [(H['h'], H['par'], H['yd']) for H in HS if (H['par'], H['yd']) != CARD[H['h']]])
check("11、12、14 洞是示意洞", [H["h"] for H in HS if H.get("sch")] == [11, 12, 14])
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); H11 = HS[10]; g = ll(H11, [H11['tee'][0] + 10, H11['tee'][1] - 40])
        ctx = await b.new_context(viewport={"width": W, "height": 760}, device_scale_factor=2, color_scheme=SCH, timezone_id="Asia/Taipei", permissions=["geolocation"], geolocation={"latitude": g[0], "longitude": g[1], "accuracy": 5})
        pg = await ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("console", lambda m: errs.append(m.text[:200]) if m.type == "error" else None)
        await pg.goto(f"http://localhost:{PORT}/reports/caddie.html"); await pg.wait_for_timeout(300)
        await pg.evaluate("([ci,li])=>{localStorage.clear();const d=new Date().toLocaleDateString('sv');localStorage.__cad_noask=1;localStorage.setItem('mi-caddie',JSON.stringify([ci,li,'第一',0,d]));localStorage.setItem('mi-caddie-mode',JSON.stringify({day:d,mode:'live',d,man:true}))}", [CI, LI])
        await pg.reload(); await pg.wait_for_timeout(3500)
        seen = []
        for k in range(18):
            hb = (await pg.locator(".cad-hole").text_content() or "").replace("\n", " ")
            seen.append(hb)
            if k in (10, 11, 13, 16, 17): await pg.screenshot(path=O + f"h{k + 1}.png")
            if k == 10:
                txt = await pg.evaluate("()=>[...document.querySelectorAll('.hud')].map(e=>e.textContent).join(' | ')")
                at = await pg.evaluate("()=>[...document.querySelectorAll('.cad-attr')].map(e=>e.textContent).join('')")
                check("第 11 洞：寫示意圖、不寫圖未確認", "示意圖" in at and "圖未確認" not in txt, at + " | " + txt)
                check("第 11 洞：照樣給建議幾 ON", "建議" in txt and "ON" in txt, txt)
                await pg.click(".cad-add"); await pg.wait_for_timeout(500)
                s = await pg.evaluate("()=>{const o=JSON.parse(localStorage.getItem('mi-caddie-shots')||'{}').holes||{};return Object.entries(o).filter(([k])=>k.endsWith('|11')).map(([k,v])=>v.s)}")
                check("第 11 洞：按＋照樣記下、有原始 GPS", s and len(s[0]) == 1 and s[0][0].get('f'), s)
                title = await pg.locator(".cad-sheet .hd b").first.text_content()
                check("面板標題只寫「第 1 桿」", title == "第 1 桿", title)
                await pg.screenshot(path=O + "h11_add.png")
                await pg.locator(".cad-sheet .finbar .ok").click(); await pg.wait_for_timeout(400)
                await pg.screenshot(path=O + "h11_after.png")
            if k < 17:
                await pg.locator(".cad-nb.nx").first.click(); await pg.wait_for_timeout(500)
                if k == 8:   # 前九打完：不主動問後九（使用者 2026-12-21），自己點右上角「後九？」，預選同一組的 IN
                    check("帕瑪第 9 洞按下一洞：不跳面板", await pg.locator(".cad-sheet:not([hidden]) .nine-g").count() == 0)
                    await pg.locator(".cad-seg button").nth(1).click(); await pg.wait_for_timeout(500)
                    ch = await pg.evaluate("()=>[...document.querySelectorAll('.cad-sheet:not([hidden]) .nine-g button')].map(b=>(b.classList.contains('on')?'*':'')+b.textContent)")
                    check("帕瑪第 9 洞按下一洞：問後九、預選帕瑪 IN", "*帕瑪 IN" in ch and len(ch) == 3, ch)
                    if ch: await pg.click(".cad-sheet .finbar .ok"); await pg.wait_for_timeout(500); await pg.locator(".cad-nb.nx").first.click(); await pg.wait_for_timeout(500)
                if await pg.locator(".cad-sheet button:has-text('先跳過')").count(): await pg.locator(".cad-sheet button:has-text('先跳過')").click(); await pg.wait_for_timeout(400)
                if await pg.locator(".cad-msg button:has-text('先跳過'), .cad-gps-msg button:has-text('先跳過'), button:has-text('先跳過')").count(): await pg.locator("button:has-text('先跳過')").first.click(); await pg.wait_for_timeout(400)
        check("一路按下一洞走完 18 洞", all(f"第 {i + 1} 洞" in s.replace("第", "第 ").replace("洞", " 洞").replace("  ", " ") or str(i + 1) in s for i, s in enumerate(seen)), seen)
        print("errs:", errs); check("沒有 JS 錯誤", not errs)
        await b.close()
    print("全部通過" if all(ok) else f"有 {ok.count(False)} 項沒過")
asyncio.run(main())
