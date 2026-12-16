"""錄影頁的鏡頭選擇和相機自檢：用假的相機模擬各種手機（不需要影片、不需要真的相機）。
重點是「不照機型、不照名稱寫死」：只看手機回報的能力，開了之後自己驗證畫面，不過關就退回一般鏡頭。
用法：先在 repo 根目錄開 python3 -m http.server 8765，再 python3 tests/swing_lens.py"""
import asyncio, json, sys
from playwright.async_api import async_playwright
URL = ("http://localhost:%s/reports/swing.html" % __import__("os").environ.get("SWING_PORT", "8765"))
INIT = """(()=>{const C=__CFG__,c=document.createElement("canvas");c.width=720;c.height=1280;const g=c.getContext("2d");let shrunk=false,n=0;
setInterval(()=>{n++;g.fillStyle="#000";g.fillRect(0,0,720,1280);const x=shrunk?160:0,y=shrunk?280:0,w=shrunk?400:720,h=shrunk?720:1280;g.fillStyle="#6a8";g.fillRect(x,y,w,h);g.fillStyle="#fff";g.fillRect(x+(n*7)%w,y+h/2,12,12)},33);
navigator.mediaDevices.enumerateDevices=async()=>C.devs.map(d=>Object.assign({kind:"videoinput",deviceId:d.id,label:d.label},d.zoom?{getCapabilities:()=>({zoom:{min:d.zoom[0],max:d.zoom[1]},facingMode:[d.face||"environment"]})}:{}));
navigator.mediaDevices.getUserMedia=async k=>{const dev=k.video&&k.video.deviceId?k.video.deviceId.exact:C.devs[0].id,D=C.devs.find(d=>d.id===dev)||{},st=c.captureStream(30),t=st.getVideoTracks()[0];let z=1;(window.__gum=window.__gum||[]).push(dev);shrunk=false;
const setZ=v=>{if(D.throws)throw new Error("zoom");z=v;shrunk=!!D.shrinks&&v<1};if(k.video&&k.video.zoom&&D.gumZoom)setZ(k.video.zoom.ideal);t.applyConstraints=async q=>{if(q.advanced&&q.advanced[0].zoom!=null)setZ(q.advanced[0].zoom)};
const gs=t.getSettings.bind(t);t.getSettings=()=>Object.assign(gs(),{zoom:z,deviceId:dev,frameRate:60},D.landscape&&z<1?{width:1280,height:720}:{});return st};})()"""
CASES = [
    ("沒有回報變焦的手機", {"devs": [{"id": "a", "label": "camera 0"}]}, dict(lens=False, toggle=False, ball=0.58, last="a")),
    ("中文名稱（使用者的 iPhone）", {"devs": [{"id": "m", "label": "後置相機", "zoom": [1, 10]}, {"id": "t", "label": "後置三鏡頭相機", "zoom": [0.5, 10]}, {"id": "d", "label": "後置雙廣角相機", "zoom": [0.5, 10]}, {"id": "u", "label": "後置超廣角相機", "zoom": [1, 10]}, {"id": "f", "label": "前置相機", "zoom": [1, 10], "face": "user"}]}, dict(lens=True, toggle=False, ball=0.6, last="d")),
    ("英文名稱", {"devs": [{"id": "m", "label": "Back Camera", "zoom": [1, 4]}, {"id": "u", "label": "Back Ultra Wide Camera", "zoom": [0.5, 2]}]}, dict(lens=True, toggle=False, ball=0.6, last="u")),
    ("認不得的名稱（別的語言、別的廠牌）", {"devs": [{"id": "m", "label": "カメラ 1", "zoom": [1, 8]}, {"id": "w", "label": "カメラ 2", "zoom": [0.6, 8]}]}, dict(lens=True, toggle=False, ball=0.6, last="w")),
    ("開相機時就能帶變焦的手機", {"devs": [{"id": "m", "label": "cam", "zoom": [1, 4]}, {"id": "w", "label": "cam wide", "zoom": [0.5, 4], "gumZoom": True}]}, dict(lens=True, toggle=False, ball=0.6, last="w")),
    ("第一顆候選把畫面縮小加黑邊，第二顆正常", {"devs": [{"id": "m", "label": "main", "zoom": [1, 4]}, {"id": "b", "label": "Dual Wide", "zoom": [0.5, 4], "shrinks": True}, {"id": "g", "label": "other", "zoom": [0.5, 4]}]}, dict(lens=True, toggle=False, ball=0.6, last="g")),
    ("每一顆都把畫面縮小", {"devs": [{"id": "m", "label": "main", "zoom": [1, 4]}, {"id": "b", "label": "wide", "zoom": [0.5, 4], "shrinks": True}]}, dict(lens=False, toggle=False, ball=0.58, last="m")),
    ("變焦後回報的方向和畫面對不上", {"devs": [{"id": "m", "label": "main", "zoom": [1, 4]}, {"id": "b", "label": "wide", "zoom": [0.5, 4], "landscape": True}]}, dict(lens=False, toggle=False, ball=0.58, last="m")),
    ("設變焦會出錯", {"devs": [{"id": "m", "label": "main", "zoom": [1, 4]}, {"id": "b", "label": "wide", "zoom": [0.5, 4], "throws": True}]}, dict(lens=False, toggle=False, ball=0.58, last="m")),
]
async def main():
    bad = 0
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for name, cfg, want in CASES:
            ctx = await b.new_context(viewport={"width": 393, "height": 800}); pg = await ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
            await pg.add_init_script(INIT.replace("__CFG__", json.dumps(cfg))); await pg.goto(URL); await pg.wait_for_timeout(300); await pg.locator(".sw-pcam").click()
            for _ in range(80):
                await pg.wait_for_timeout(250)
                if await pg.evaluate("()=>!!(window.__swing.cam&&window.__swing.cam.fpsReal!=null)||!!document.querySelector('.sw-ctop small:not([hidden])')&&!document.querySelector('.sw-rec').disabled&&performance.now()>9000"): break
            await pg.wait_for_timeout(400)
            got = await pg.evaluate("()=>{const s=document.querySelector('.sw-guide'),vb=s.viewBox.baseVal,c=[...s.querySelectorAll('circle')].pop(),S=window.__swing;return {lens:!!S.lensOn,toggle:(()=>{const e=document.querySelector('.sw-lens');return !!e&&e.offsetParent!==null})(),pv:!!document.querySelector('.sw-pane canvas.sw-pv'),pvn:S.pvFrames||0,ball:+(c.cx.baseVal.value/vb.width).toFixed(2),last:window.__gum[window.__gum.length-1],go:!document.querySelector('.sw-rec').disabled,zoom:S.cam&&S.cam.zoom,gum:window.__gum}}")
            ok = all(got[k] == v for k, v in want.items()) and got["go"] and not errs and (got["zoom"] < 1) == want["lens"] and got["pv"] == want["lens"] and (got["pvn"] > 5 or not want["lens"])
            print(("  OK  " if ok else "  BAD ") + name + "　" + json.dumps(got, ensure_ascii=False) + (" " + str(errs) if errs else "")); bad += 0 if ok else 1
            await ctx.close()
    print("全部通過" if not bad else f"{bad} 項沒過"); sys.exit(1 if bad else 0)
asyncio.run(main())
