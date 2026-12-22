# 切換空拍／插畫不能閃舊圖（2026-12-22）：切換、換洞、重畫（定位更新）時每一格都看——底圖一定是插畫或載好的空拍，不能是空白、不能只載一半、不能有舊的向量圖
# 用法：aerflash.py [dark|light] [寬度]（CAD_BASE 指定網頁伺服器）；圖磚用假的（棋盤格），故意慢慢給
import asyncio, os, sys, importlib.util
from playwright.async_api import async_playwright
BASE = os.environ.get("CAD_BASE", "http://localhost:8765"); SCH = sys.argv[1] if len(sys.argv) > 1 else "light"; W = int(sys.argv[2]) if len(sys.argv) > 2 else 393; SH = "揚昇"; ok = []
def check(n, c, x=""):
    ok.append(bool(c)); print(("OK  " if c else "BAD ") + n, "" if c else x)
import zlib, struct
def png(w=256):
    ch = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d)); raw = b"".join(b"\x00" + b"".join(bytes([60 + ((x // 16 + y // 16) % 2) * 50, 120, 70]) for x in range(w)) for y in range(w))
    return b"\x89PNG\r\n\x1a\n" + ch(b"IHDR", struct.pack(">IIBBBBB", w, w, 8, 2, 0, 0, 0)) + ch(b"IDAT", zlib.compress(raw)) + ch(b"IEND", b"")
TILE = png()
async def tile(r): await asyncio.sleep(0.05); await r.fulfill(status=200, content_type="image/png", body=TILE, headers={"access-control-allow-origin": "*"})
# 每一格記：島上看到什麼（ill＝插畫露出來、ph＝空拍露出來而且每一張都好、half＝空拍露出來但有還沒好的、none＝都沒有、old＝有向量的多邊形）
SPY = """()=>{window.__f=[];const one=()=>{const m=document.querySelector('.cad-map'),sv=m&&m.querySelector(':scope > svg');if(sv){const c=m.querySelector(':scope > canvas.cad-terr'),ill=!!c&&c.style.visibility!=='hidden',g=sv.querySelector('.cad-photo'),show=!!g&&!sv.classList.contains('ph-wait'),im=g?[...g.querySelectorAll('image')]:[],good=im.filter(i=>i.classList.contains('ok')).length;const vc=sv.querySelector('.cad-vec'),old=!!vc&&vc.style.display!=='none'&&vc.querySelectorAll('polygon').length>0;window.__f.push(old?'old':show&&good&&good===im.length?'ph':show&&good?'half':show?'none':ill?'ill':'none')}window.__r=requestAnimationFrame(one)};one()}"""
RUN = "()=>{const a=window.__f,o=[];a.forEach(x=>{if(!o.length||o[o.length-1][0]!==x)o.push([x,1]);else o[o.length-1][1]++});window.__f=[];return o}"
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); c = await b.new_context(viewport={"width": W, "height": 780}, device_scale_factor=2, color_scheme=SCH, timezone_id="Asia/Taipei"); await c.route("**/wmts.nlsc.gov.tw/**", tile); g = await c.new_page(); er = []; g.on("pageerror", lambda e: er.append(str(e)[:200]))
        await g.goto(BASE + "/reports/caddie.html"); await g.evaluate("s=>{localStorage.clear();localStorage.__cad_noask=1;localStorage.setItem('mi-caddie-photo','0')}", SH); await g.goto("about:blank"); await g.goto(BASE + "/reports/caddie.html#course=" + SH); await g.wait_for_timeout(3500)
        await g.click(".cad-ph"); await g.wait_for_function("()=>document.querySelector('.cad-ph')?.textContent==='插畫'", timeout=180000); await g.wait_for_timeout(2500); await g.evaluate(SPY)
        bad = lambda o: [x for x in o if x[0] in ("old", "half", "none")]
        await g.click(".cad-ph"); await g.wait_for_timeout(1200); o = await g.evaluate(RUN); print("    空拍→插畫", o); check("空拍→插畫：直接換，沒有舊圖、空白", not bad(o) and o[-1][0] == "ill", o)
        await g.click(".cad-ph"); await g.wait_for_timeout(1500); o = await g.evaluate(RUN); print("    插畫→空拍", o); check("插畫→空拍（同一洞載過）：直接換", not bad(o) and o[-1][0] == "ph", o)
        await g.click("button:has-text('下一洞')"); await g.wait_for_timeout(2500); o = await g.evaluate(RUN); print("    空拍時換洞", o); check("空拍時換洞：先插畫、全部載好才換空拍", not bad(o) and o[-1][0] == "ph" and len(o) <= 3, o)
        await g.click(".cad-ph"); await g.wait_for_timeout(700); await g.click("button:has-text('下一洞')"); await g.wait_for_timeout(1200); await g.evaluate(RUN); await g.click(".cad-ph"); await g.wait_for_timeout(2500); o = await g.evaluate(RUN); print("    沒載過的洞插畫→空拍", o); check("沒載過的洞，插畫→空拍：插畫留到空拍好了才換", not bad(o) and o[-1][0] == "ph" and len(o) <= 2, o)
        await g.evaluate("()=>{const n0=document.querySelector('.cad-map > svg');window.__rd=0;for(let i=0;i<6;i++)setTimeout(()=>{const o=document.querySelector('.cad-map > svg');window.__cadAt([300+i*4,400]);if(document.querySelector('.cad-map > svg')!==o)window.__rd++},i*150)}"); await g.wait_for_timeout(1600); o = await g.evaluate(RUN); print("    一直重畫", o); rd = await g.evaluate("()=>window.__rd"); check("空拍時一直重畫（定位更新）：真的重畫了 6 次、不閃", rd == 6 and not bad(o) and all(x[0] == "ph" for x in o), (rd, o))
        for _ in range(8): await g.click(".cad-ph"); await g.wait_for_timeout(90)
        await g.wait_for_timeout(1500); o = await g.evaluate(RUN); print("    連按 8 次", o); check("連按：不閃、最後是對的", not bad(o) and o[-1][0] == "ph", o)
        await g.screenshot(path=f"/tmp/aerflash_{SCH}{W}.png"); check("沒有程式錯誤", not er, er); await b.close()
asyncio.run(main()); print("全部通過" if all(ok) else "有沒過的"); sys.exit(0 if all(ok) else 1)
