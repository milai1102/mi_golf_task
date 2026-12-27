"""電腦版（reports/pc.html）：電腦打開網站只有這一頁介紹＋QR code，其他功能都在手機（使用者 2026-12-25：資料都在手機裡，電腦上沒什麼功能，不能用的東西放在那裡不如不要）。
樣板在 src/web/pc/，誰會被帶到這一頁看 src/web/pc/gate.js（每一頁 <head> 的第一段）。介紹影片：data/config.json 的 intro_videos＝[{"src": "demo/檔名.mp4", "poster": "…", "short": "手機縮圖下面四個字", "title": "…", "len": "1 分 25 秒", "group": "介紹影片"｜"使用說明"}]，影片都是直的，每一組一個標題、組和組並排在最上面那一塊下面，沒有就整塊不出現。"""
import html, os
from .common import ROOT, CFG, SITE_TITLE
from .about import section_about, ABOUT_ON
from .howto import COVER

FEATS = [("howto/preview.jpg", "桿弟", "打完按一下就記好；照你的距離，建議這一洞怎麼打。"),
         ("howto/pc_swing.jpg", "影片", "錄一整段，每一桿自動剪好，畫出球的軌跡。"),
         ("howto/rounds.jpg", "成績", "打完馬上看到這一場壞在哪裡。")]
STEPS = [("掃 QR code", "用手機打開網站"), ("加入主畫面", "之後都從主畫面打開"), ("到球場就能用", "桿弟 → 上場")]

def build(web, ver):
    rd = lambda n: open(os.path.join(web, "pc", n), encoding="utf-8").read()
    e = lambda s: html.escape(str(s))
    vids, sec = CFG.get("intro_videos") or [], {}
    for v in vids: sec.setdefault(v.get("group") or "介紹影片", []).append(v)
    one = lambda v: f'<div class="card"><video src="{e(v["src"])}"' + (f' poster="{e(v["poster"])}"' if v.get("poster") else "") + ' controls playsinline preload="metadata"></video>' + (f'<p class="t">{e(v["title"])}<small>{e(v.get("len", ""))}</small></p>' if v.get("title") else "") + '</div>'
    intro = ('<div class="vgs">' + "".join(f'<div><h2>{e(g)}</h2><section class="vids{" one" if len(v) == 1 else ""}">' + "".join(map(one, v)) + '</section></div>' for g, v in sec.items()) + '</div>\n') if sec else ""
    ab = ""
    if ABOUT_ON:
        d = section_about(None)["data"]; ln = [(d.get("url"), "個人網站"), (d.get("source"), "原始碼")]
        ab = '<h2>關於作者</h2><section class="card ab">' + (f'<img src="{e(d["photo"])}" alt="">' if d.get("photo") else "") + f'<div><b>{e(d.get("name", ""))}' + (f'（{e(d["nick"])}）' if d.get("nick") else "") + f'{e(d.get("suffix", ""))}</b><p>{e(d.get("title", ""))}</p>' + "".join(f'<a href="{e(u)}" target="_blank" rel="noopener">{t}</a>' for u, t in ln if u) + (f'<a data-m="{e(d["m"])}" href="#">寫信給我</a>' if d.get("m") else "") + '</div></section>\n'
    h1 = "".join(f"<span>{e(x)}</span>" for x in ("記成績", "幫你選桿", "錄揮桿自動剪好"))
    out = {"__TITLE__": e(SITE_TITLE), "__LINE__": e(COVER["line"]), "__H1__": h1, "__POINTS__": "".join(f"<li>{e(x)}</li>" for x in COVER["points"]), "__INTRO__": intro,
           "__FEATS__": "".join(f'<div class="card" style="padding:0"><img src="{i}" alt=""><div><b>{t}</b><p>{s}</p></div></div>' for i, t, s in FEATS),
           "__STEPS__": "".join(f'<li class="card"><div><b>{t}</b><span>{s}</span></div></li>' for t, s in STEPS), "__ABOUT__": ab, "__VER__": e(ver), "__QR__": rd("qr.js")}
    s = rd("pc.html")
    for k, v in out.items(): s = s.replace(k, v)
    return s
