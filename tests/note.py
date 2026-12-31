"""「設定 → 回報問題」（about.html#note，about/note.js、notesend.js）和收件程式（scripts/sendup/server.py 的 /app/note），真的送一次。約 40 秒。
① 設定頁有這一列；沒寫、沒圖不能送；三張圖、拿掉一張；照片裡的位置資料不會出去 ② 送出：一個畫面「謝謝你的回報」，伺服器收到一樣的字、圖、除錯紀錄
③ 收件沒開：畫面一樣、留在手機；換頁籤不問、重新載入才問，還沒開就繼續留；開了重新載入就補送、只有一份；換了版本也問 ④ 影片頁、桿弟頁不問 ⑤ 沒設收件網址的網站沒有這一列
⑦ 成績和桿弟：平常關、打開先問、附上的就是備份檔 ⑧ 收件沒開時不能選影片（真的傳影片在 sendup.py）
⑥ 打到一半重新載入字還在；360、393、430、深淺色不截斷、按得到、返回鍵不蓋到
用法：NOTE_URL=http://127.0.0.1:埠/reports/ python3 tests/note.py　截圖在 /tmp/golf_tests/note/"""
import os, sys, json, glob, time, struct, atexit, tempfile, subprocess, io
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright
from PIL import Image
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."); B = os.environ.get("NOTE_URL", "http://127.0.0.1:8765/reports/"); O = "/tmp/golf_tests/note/"; os.makedirs(O, exist_ok=True); ok = []; W = tempfile.mkdtemp(); BOX = os.path.join(W, "box"); PORT = 18599
def ck(n, c, x=""): ok.append(bool(c)); print(("OK  " if c else "BAD ") + n, "" if c else x)
u = urlsplit(B); ORG = u.scheme + "://" + u.netloc; srv = [None]
def start():
    srv[0] = subprocess.Popen(["/usr/bin/python3", os.path.join(R, "scripts/sendup/server.py"), BOX, "--origin", ORG, "--port", str(PORT), "--ver-file", os.path.join(R, "VERSION"), "--hours", "1"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); atexit.register(srv[0].kill); time.sleep(1.2)
def stop(): srv[0].terminate(); srv[0].wait()
got = lambda: sorted(glob.glob(BOX + "/*/*_note.json"))
def until(f, s=8):
    t = time.time()
    while time.time() - t < s:
        if f(): return True
        time.sleep(0.2)
    return False
ex = Image.Exif(); ex[0x010e] = "SECRETPLACE"; pic = os.path.join(W, "a.jpg"); Image.new("RGB", (3000, 4000), (200, 60, 60)).save(pic, exif=ex); png = os.path.join(W, "b.png"); Image.new("RGB", (780, 1690), (30, 90, 200)).save(png); txtf = os.path.join(W, "c.png"); open(txtf, "w").write("not a picture")
LAY = """()=>{const bad=[],W=document.documentElement.clientWidth;document.querySelectorAll('.chart *').forEach(e=>{const r=e.getBoundingClientRect(),c=getComputedStyle(e);if(!r.width||e.closest('svg')||c.display==='none')return;if(r.right>W+1||r.left<-1)bad.push('out '+e.className);if(!e.children.length&&e.textContent.trim()&&parseFloat(c.fontSize)<16)bad.push('small '+e.textContent);if((e.tagName==='BUTTON'||e.className==='bksq')&&(r.width<44||r.height<34))bad.push('tap '+e.className)});const g=document.querySelector('.nt-go'),k=document.querySelector('.bksq');if(g&&k&&g.getBoundingClientRect().right>k.getBoundingClientRect().left)bad.push('overlap');if(g&&k&&Math.abs(g.offsetHeight-k.offsetHeight)>1)bad.push('height '+g.offsetHeight+' '+k.offsetHeight);document.querySelectorAll('.nt-k svg').forEach(a=>{if(a.getBoundingClientRect().width>40)bad.push('icon')});document.querySelectorAll('.nt-k button').forEach(a=>{if(a.scrollWidth>a.clientWidth+1)bad.push('cut '+a.textContent)});return bad}"""
with sync_playwright() as p:
    b = p.chromium.launch(); errs = []; hits = []
    def new(w=393, h=760, th="light"):
        c = b.new_context(viewport={"width": w, "height": h}, device_scale_factor=2, color_scheme=th, is_mobile=True, has_touch=True); c.add_init_script("localStorage.setItem('__send','http://127.0.0.1:%d');" % PORT); g = c.new_page(); g.on("pageerror", lambda e: errs.append(str(e)[:200])); g.on("request", lambda r: hits.append(r.url) if "/app/note" in r.url and r.method == "POST" else None); return c, g
    left = lambda g: g.evaluate("MINOTE.left()")
    start(); c, g = new(); g.goto(B + "about.html"); g.wait_for_timeout(700); g.click(".sx-note"); g.wait_for_timeout(300)
    ck("① 進得來、頁籤收起來、沒寫不能送", g.url.endswith("#note") and g.locator(".nt-go").is_disabled() and not g.locator("#ptabs").is_visible()); g.screenshot(path=O + "1.png")
    g.set_input_files("input[type=file]", [pic, png, png, png]); until(lambda: g.locator(".nt-im").count() == 3); ck("① 寫清楚誰會看、一週後刪除", g.inner_text(".nt-w").replace("\u200b", "").split("\n") == ["只有作者和 AI 會看，不公開", "一週後刪除"], g.inner_text(".nt-w")); ck("① 最多三張、鍵變綠寫「圖片 3 張」、只有圖也能送", g.locator(".nt-im").count() == 3 and g.locator(".nt-k button.on").inner_text() == "圖片 3 張" and g.locator(".nt-go").is_enabled()); g.locator(".nt-k button").first.click(); g.wait_for_timeout(200); ck("① 滿了再按：說最多三張", "最多三張" in g.inner_text(".ask-card").replace("\u200b", "")); g.get_by_text("知道了").click(); g.wait_for_timeout(700); g.locator(".nt-im button").nth(2).click(); ck("① 拿掉一張", g.locator(".nt-im").count() == 2)
    g.set_input_files("input[type=file]", [txtf]); g.wait_for_timeout(400); ck("① 不是圖片：說一聲、不加", "讀不到" in g.inner_text("body") and g.locator(".nt-im").count() == 2); g.get_by_text("知道了").click(); g.wait_for_timeout(200)
    T = "第 7 洞按了記錄成績\n地圖沒有跳 <b>&\"😀"; g.fill(".nt-t", T); g.screenshot(path=O + "2.png"); g.click(".nt-go"); g.wait_for_selector(".nt-ok"); g.wait_for_timeout(200); g.screenshot(path=O + "3.png"); ck("② 只有「謝謝你的回報」、勾勾不會太大", g.evaluate("document.querySelector('.nt-ok svg').getBoundingClientRect().width") == 112 and g.inner_text(".nt-ok").strip() == "謝謝你的回報", g.inner_text(".nt-ok"))
    until(lambda: len(got()) == 1); q = json.load(open(got()[0])); st = got()[0][:-len("note.json")]; J = [open(st + f"note_{i}.jpg", "rb").read() for i in (1, 2)]; S = [Image.open(io.BytesIO(x)).size for x in J]
    ck("② 伺服器收到一樣的字、版號", q["text"] == T and q["ver"] == open(os.path.join(R, "VERSION")).read().strip(), q); ck("② 兩張圖：縮小、照片裡的資料沒有出去", S == [(1200, 1600), (738, 1600)] and b"SECRETPLACE" not in J[0], S); ck("② 除錯紀錄有附", open(st + "log_note.txt", encoding="utf-8").read().startswith("mi_golf 除錯紀錄\n")); ck("② 沒開「成績和桿弟」：沒有附", not q["bak"] and not os.path.exists(st + "backup.json")); ck("② 送完手機上不留", until(lambda: left(g) == 0))
    g.click(".bksq"); g.wait_for_timeout(300); ck("② 返回到設定", g.locator(".sx-note").is_visible()); g.click(".sx-note"); g.wait_for_timeout(200); ck("② 再進來是空的", g.input_value(".nt-t") == "" and not g.locator(".nt-im").count())
    stop(); g.fill(".nt-t", "伺服器沒開"); g.locator(".ab-sw").nth(1).click(); g.click(".nt-go"); g.wait_for_selector(".nt-ok"); g.wait_for_timeout(600); ck("③ 收件沒開：畫面一樣、留著", g.inner_text(".nt-ok").strip() == "謝謝你的回報" and left(g) == 1)
    hits.clear(); g.goto(B + "index.html"); g.wait_for_timeout(3500); ck("③ 換頁籤不問", not hits, hits); g.reload(); g.wait_for_timeout(3500); ck("③ 重新載入問一次，還沒開就繼續留", left(g) == 1 and len(got()) == 1)
    start(); g.goto(B + "swing.html"); g.wait_for_timeout(500); g.reload(); g.wait_for_timeout(3500); g.goto(B + "caddie.html"); g.wait_for_timeout(500); g.reload(); g.wait_for_timeout(3500); ck("④ 影片頁、桿弟頁重新載入也不送", len(got()) == 1 and left(g) == 1)
    g.goto(B + "index.html"); g.reload(); ck("③ 開了、重新載入：補送、手機上不留", until(lambda: len(got()) == 2) and until(lambda: left(g) == 0)); q = json.load(open(got()[1])); ck("③ 字對、沒勾就沒有除錯紀錄", q["text"] == "伺服器沒開" and not q["log"], q); g.reload(); g.wait_for_timeout(3200); ck("③ 只有一份", len(got()) == 2)
    stop(); g.goto(B + "about.html#note"); g.wait_for_timeout(500); g.fill(".nt-t", "換版本"); g.click(".nt-go"); g.wait_for_selector(".nt-ok"); g.wait_for_timeout(500); start(); g.evaluate("sessionStorage.setItem('mi-note-q','1')"); g.goto(B + "data.html"); ck("③ 換了版本：打開就補送", until(lambda: len(got()) == 3)); c.close()
    # ⑦ 成績和桿弟：平常關、打開先問、不要就不開；附上的和匯出的備份檔同一份
    c, g = new(); g.goto(B + "about.html"); g.evaluate("()=>{localStorage.setItem('mi-caddie-ref',JSON.stringify({'一號木桿':[205,0,1,'full']}));localStorage.setItem('mi-hist',JSON.stringify({a:'中文😀'}))}"); g.goto(B + "index.html"); g.goto(B + "about.html#note"); g.wait_for_timeout(600); w = g.locator(".ab-sw").first; ck("⑦ 平常關著", w.get_attribute("aria-checked") == "false"); w.click(); g.wait_for_timeout(200); t = g.inner_text(".ask-card").replace("\u200b", ""); g.screenshot(path=O + "4.png"); g.locator(".ask-no").click(); g.wait_for_timeout(700); ck("⑦ 打開先問、寫清楚有位置；按「不要」就不開", "每一桿的位置" in t and w.get_attribute("aria-checked") == "false" and g.locator(".nt-go").is_disabled(), t)
    w.click(); g.wait_for_timeout(200); g.locator(".ask-ok").click(); g.wait_for_timeout(700); ck("⑦ 按「附上」：打開、什麼都不寫也能送", w.get_attribute("aria-checked") == "true" and g.locator(".nt-go").is_enabled()); g.reload(); g.wait_for_timeout(600); ck("⑦ 重新載入還開著", g.locator(".ab-sw").first.get_attribute("aria-checked") == "true"); n0 = len(got()); g.click(".nt-go"); g.wait_for_selector(".nt-ok"); ck("⑦ 送到了", until(lambda: len(got()) == n0 + 1)); st = got()[-1][:-len("note.json")]; q = json.load(open(got()[-1])); bk = json.load(open(st + "backup.json", encoding="utf-8")); ck("⑦ 伺服器收到的就是備份檔", q["bak"] and bk["app"] == "mi-golf-backup" and bk["keys"]["mi-caddie-ref"] == json.dumps({"一號木桿": [205, 0, 1, "full"]}, ensure_ascii=False, separators=(",", ":")) and "中文😀" in bk["keys"]["mi-hist"], list(bk["keys"])); g.click(".bksq"); g.wait_for_timeout(300); g.click(".sx-note"); g.wait_for_timeout(300); ck("⑦ 送完又是關的", g.locator(".ab-sw").first.get_attribute("aria-checked") == "false")
    # ⑧ 收件沒開時點「影片」：說一聲，其他的照樣能送
    stop(); g.fill(".nt-t", "x"); g.locator(".nt-k button").nth(1).click(); g.wait_for_selector(".ask-card", timeout=12000); t = g.inner_text(".ask-card").replace("\u200b", ""); ck("⑧ 收件沒開點影片：說現在不收影片、留在這一頁", "現在不收影片" in t and "其他的可以先送出" in t and g.url.endswith("#note"), t); start(); c.close()
    c, g = new(); g.route("**/about.html*", lambda r: (lambda a: r.fulfill(response=a, body=a.text().replace('"send": "https://', '"send_": "https://')))(r.fetch())); g.goto(B + "about.html"); g.wait_for_timeout(600); ck("⑤ 沒設收件網址：沒有這一列、網址打 #note 也進不去", not g.locator(".sx-note").count() and g.locator(".ab-bag").is_visible()); c.close()
    for w, th in ((360, "light"), (393, "dark"), (430, "light")):
        c, g = new(w, 700, th); g.goto(B + "about.html"); g.wait_for_timeout(500); g.screenshot(path=O + f"{th}{w}_0.png"); g.click(".sx-note"); g.wait_for_timeout(250); bad = g.evaluate(LAY); g.fill(".nt-t", "打到一半"); g.reload(); g.wait_for_timeout(600); ck(f"⑥ {th}{w}：重新載入字還在", g.input_value(".nt-t") == "打到一半"); g.set_input_files("input[type=file]", [png]); until(lambda: g.locator(".nt-im").count() == 1); bad += g.evaluate(LAY); g.screenshot(path=O + f"{th}{w}_1.png"); g.evaluate("scrollTo(0,1e6)"); g.wait_for_timeout(100)
        cov = g.evaluate("()=>document.querySelector('.nt-w').getBoundingClientRect().bottom<=document.querySelector('.nt-go').getBoundingClientRect().top"); ck(f"⑥ {th}{w}：不截斷、按得到、捲到底不被蓋住", not bad and cov, (bad, cov)); c.close()
    ck("沒有程式錯誤", not errs, errs); b.close()
stop(); print("全部通過" if all(ok) else f"{ok.count(False)} 項沒過"); sys.exit(not all(ok))
