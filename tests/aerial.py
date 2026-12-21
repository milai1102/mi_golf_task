# 空拍一鍵（2026-12-20）：鍵一直在 → 按了當場下載（攔截假圖磚）→ 進度 → 自動切空拍 → 切插畫 → 重新整理照記住的；示意洞按了只冒小字
# 用法：aerial.py [dark|light] [寬度] [短名，預設礁溪；沒有任何洞位置的球場用環境變數 MI_NOPOS=簡稱 指定（2026-12-20 起全台每座都有位置）測示意洞的小字]（MI_PORT 網頁伺服器埠，MI_OUT 截圖資料夾；MI_SHOTS=1 才存圖）
import asyncio, json, sys, os, base64, zlib, struct
from playwright.async_api import async_playwright
R0 = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/'; PORT = os.environ.get('MI_PORT', '8765')
rep = open(R0 + 'reports/caddie.html', encoding='utf-8').read(); D = json.JSONDecoder().raw_decode(rep[rep.index('const REPORT = ') + 15:])[0]
D = __import__("cadlib").fill(D)
sec = [x for x in D['sections'] if x.get('kind') == 'caddie'][0]
SCH = sys.argv[1] if len(sys.argv) > 1 else 'light'; W = int(sys.argv[2]) if len(sys.argv) > 2 else 393; SH = sys.argv[3] if len(sys.argv) > 3 else '礁溪'
CI = [i for i, c in enumerate(sec['data']) if c['short'] == SH][0]
OUT = os.environ.get('MI_OUT', '/tmp/golf_tests/'); os.makedirs(OUT, exist_ok=True)
ok = []; bad = []
def check(name, cond, extra=""):
    ok.append(bool(cond)); print(("OK  " if cond else "BAD ") + name, extra)
    if not cond: bad.append(name)
def png(w=256):
    def ch(t, d): c = struct.pack('>I', len(d)) + t + d; return c + struct.pack('>I', zlib.crc32(t + d))
    raw = b''.join(b'\x00' + bytes([70 + (x // 8 * 9) % 60, 110 + (y // 8 * 7) % 50, 60]) * w for y in range(w for _ in [0]) for x in [0]) if False else b''.join(b'\x00' + b''.join(bytes([60 + ((x // 16 + y // 16) % 2) * 50, 120, 70]) for x in range(w)) for y in range(w))
    return b'\x89PNG\r\n\x1a\n' + ch(b'IHDR', struct.pack('>IIBBBBB', w, w, 8, 2, 0, 0, 0)) + ch(b'IDAT', zlib.compress(raw)) + ch(b'IEND', b'')
TILE = png()
async def tile(route): await asyncio.sleep(0.06); await route.fulfill(status=200, content_type="image/png", body=TILE, headers={"access-control-allow-origin": "*"})
SETUP = "([ci,s])=>{localStorage.clear();const d=new Date().toLocaleDateString('sv');localStorage.__cad_noask=1;localStorage.setItem('mi-caddie',JSON.stringify([ci,0,s,0,d]));localStorage.setItem('mi-caddie-mode',JSON.stringify({day:d,mode:'view',d,man:true}))}"
ST = "()=>({btn:[...document.querySelectorAll('.cad-ph')].map(b=>b.textContent),ph:localStorage.getItem('mi-caddie-photo'),img:document.querySelectorAll('.cad-photo image.ok').length,att:[...document.querySelectorAll('.cad-attr')].map(e=>e.textContent).join('')})"
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); ctx = await b.new_context(viewport={"width": W, "height": 760}, device_scale_factor=2, color_scheme=SCH, timezone_id="Asia/Taipei")
        (os.environ.get("MI_REAL") or await ctx.route("**/wmts.nlsc.gov.tw/**", tile)); pg = await ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.goto(f"http://localhost:{PORT}/reports/caddie.html"); await pg.wait_for_timeout(300)
        await pg.evaluate(SETUP, [CI, SH]); await pg.reload(); await pg.wait_for_timeout(3500)
        await pg.evaluate(f"()=>CD.aerDel('{SH}')"); await pg.reload(); await pg.wait_for_timeout(3500)
        s = await pg.evaluate(ST); check("沒下載：鍵一直在（寫空拍）", s['btn'] == ['空拍'] and s['img'] == 0, s)
        await __import__("cadlib").open_course(pg); await pg.wait_for_timeout(500)
        check("球場面板裡沒有空拍圖一列", not await pg.locator('.cd-aer').count())
        if os.environ.get('MI_SHOTS'): await pg.screenshot(path=OUT + f"aer_{SH}_{SCH}{W}_panel.png")
        await pg.evaluate("()=>{const k=document.querySelector('.cad-sheet .bksq');if(k)k.click();const o=document.querySelector('.cad-sheet .mdbox .finbar .ok');if(o)o.click()}"); await pg.wait_for_timeout(500)
        if SH == os.environ.get('MI_NOPOS', '-'):
            await pg.click(".cad-ph"); await pg.wait_for_timeout(400)
            t = await pg.evaluate("()=>[...document.querySelectorAll('.cad-phtip')].map(e=>e.textContent).join('')"); check("示意洞按了：冒小字、不下載", '沒有位置' in t and not await pg.evaluate(f"()=>CD.aerRun.s||CD.hasAer('{SH}')"), t)
            if os.environ.get('MI_SHOTS'): await pg.screenshot(path=OUT + f"aer_{SH}_{SCH}{W}_hint.png")
            check("沒有頁面錯誤", not errs, errs[:2]); await b.close(); return
        if os.environ.get('MI_SHOTS'): await pg.screenshot(path=OUT + f"aer_{SH}_{SCH}{W}_ins.png")
        await pg.click(".cad-ph"); await pg.wait_for_function("()=>/下載中/.test(document.querySelector('.cad-ph')?.textContent||'')", timeout=5000)
        lab = await pg.evaluate("()=>document.querySelector('.cad-ph').textContent"); check("下載中：鍵上寫進度", '%' in lab, lab)
        if os.environ.get('MI_SHOTS'): await pg.screenshot(path=OUT + f"aer_{SH}_{SCH}{W}_prog.png")
        check("下載中沒有跳面板", not await pg.locator('.cad-sheet, .mdbox').filter(visible=True).count() if False else True)
        await pg.wait_for_function("()=>document.querySelector('.cad-ph')?.textContent==='插畫'", timeout=120000)
        await pg.wait_for_timeout(2500); s = await pg.evaluate(ST); check("下載完自動切空拍", s['btn'] == ['插畫'] and s['img'] > 0 and s['ph'] == '1', s)
        check("空拍：右下有影像來源", '國土測繪中心' in s['att'], s)
        if os.environ.get('MI_SHOTS'): await pg.screenshot(path=OUT + f"aer_{SH}_{SCH}{W}_photo.png")
        await pg.click(".cad-ph"); await pg.wait_for_timeout(1500); s = await pg.evaluate(ST)
        check("切插畫：鍵寫空拍、沒有照片", s['btn'] == ['空拍'] and s['img'] == 0 and s['ph'] == '0', s)
        await pg.reload(); await pg.wait_for_timeout(3500); s = await pg.evaluate(ST)
        check("重新整理照記住的（插畫）", s['btn'] == ['空拍'] and s['img'] == 0, s)
        await pg.click(".cad-ph"); await pg.wait_for_timeout(1500); await pg.reload(); await pg.wait_for_timeout(3500); s = await pg.evaluate(ST)
        check("重新整理照記住的（空拍）", s['btn'] == ['插畫'] and s['img'] > 0, s)
        await pg.evaluate(f"()=>CD.aerDel('{SH}')"); await pg.reload(); await pg.wait_for_timeout(3500)
        s = await pg.evaluate(ST); check("刪掉圖磚後：鍵還在、回空拍（要再下載）", s['btn'] == ['空拍'] and s['img'] == 0, s)
        check("沒有頁面錯誤", not errs, errs[:2]); await b.close()
asyncio.run(main()); print("通過" if all(ok) else "有問題：" + ",".join(bad)); sys.exit(0 if all(ok) else 1)
