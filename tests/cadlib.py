BAG = ["1W", "H", "6i", "8i", "P", "A", "54°"]
async def club(pg, sel="sg", lie=None):
    await pg.click(".cad-add"); await pg.wait_for_timeout(120)
    if lie: await pg.locator(f'.cad-sheet .lies button[data-l="{lie}"]').click()
    if isinstance(sel, int): sel = BAG[sel - 1] if sel <= len(BAG) else BAG[0]
    q = ".cad-sheet .clubs3 button.sg" if sel == "sg" else f'.cad-sheet .clubs3 button[data-c="{sel}"]'
    if await pg.locator(q).count() == 0: q = '.cad-sheet .clubs3 button[data-c="H"]'
    await pg.locator(q).first.click()
    await pg.evaluate("()=>{const b=document.querySelector('.cad-sheet .finbar .ok');if(b&&document.querySelector('.cad-sheet .clubs3'))b.click()}")
ROW = "[document.querySelector('.cad-edit').hidden ? '' : document.querySelector('.cad-edit').textContent, document.querySelector('.cad-add').textContent, document.querySelector('.cad-finb').textContent].join(' | ')"

async def hole(pg, n):
    await pg.click(".cad-hole"); await pg.wait_for_timeout(120)
    await pg.locator(f".cad-sheet .hgrid button:nth-of-type({n})").click()

def fill(D):
    """桿弟頁用球場簡圖時（REPORT.cm，2026-12-18）頁面裡沒有球場資料：照網頁同一套轉法（node scripts/course_model/caddie_dump.js）補回 sec.data、geo，
    測試照舊用索引、像素座標。舊的資料（caddie_src: old）原樣回傳。"""
    import json, os, subprocess
    sec = next((x for x in D.get("sections", []) if x.get("kind") == "caddie"), None)
    if not sec or sec.get("data") or not D.get("cm"): return D
    R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    X = json.loads(subprocess.run(["node", os.path.join(R, "scripts/course_model/caddie_dump.js"), os.path.join(R, "reports/caddie.html")], capture_output=True, text=True, check=True).stdout)
    sec["data"] = X["data"]; D["geo"] = X["geo"]; return D
