"""Render the 3-tile Instagram profile mosaic (3 x 1080x1350) as one canvas and split it.
Usage: python3 tools/render_mosaic.py media/2026-12-11
Outputs mosaico-1.jpg (left) .. mosaico-3.jpg (right). Publish order: 1, 2, 3 (3 ends up top-left? no:
the newest post shows first at top-left, so publish RIGHT tile first: 3, then 2, then 1).
"""
import asyncio, base64, pathlib, sys
from PIL import Image
from playwright.async_api import async_playwright

T = pathlib.Path(__file__).resolve().parent
b64 = lambda p: base64.b64encode((T / p).read_bytes()).decode()
FONTS = f"""
@font-face{{font-family:Outfit;font-weight:800;src:url(data:font/woff;base64,{b64('fonts/outfit-latin-800-normal.woff')})}}
@font-face{{font-family:Outfit;font-weight:600;src:url(data:font/woff;base64,{b64('fonts/outfit-latin-600-normal.woff')})}}
@font-face{{font-family:Inter;font-weight:400;src:url(data:font/woff2;base64,{b64('fonts/inter-latin-400-normal.woff2')})}}
"""
LOGO = (T / "brand/cabalab-logo-horizontal-oscuro.svg").read_text()
GUINO = (T / "brand/caba-guino.svg").read_text()

HTML = f"""<html><head><style>{FONTS}
*{{margin:0;box-sizing:border-box}}
body{{width:3240px;height:1350px;overflow:hidden;background:#0A0F0D;color:#F1F3EE;font-family:Inter}}
.c{{position:relative;width:3240px;height:1350px;
 background:radial-gradient(1400px 900px at 1620px 640px,rgba(34,229,139,.22),transparent 65%),#0A0F0D}}
.grid{{position:absolute;inset:0;background-image:linear-gradient(rgba(143,163,154,.08) 1px,transparent 1px),linear-gradient(90deg,rgba(143,163,154,.08) 1px,transparent 1px);background-size:54px 54px}}
.line{{position:absolute;left:0;right:0;top:1150px;height:6px;background:linear-gradient(90deg,transparent,#22E58B 20%,#22E58B 80%,transparent)}}
.t{{position:absolute;top:0;width:1080px;height:1350px;padding:0 110px;display:flex;flex-direction:column;justify-content:center}}
.k{{font-family:Outfit;font-weight:600;color:#22E58B;font-size:40px;letter-spacing:.08em;text-transform:uppercase}}
.h{{font-family:Outfit;font-weight:800;font-size:170px;line-height:.92;letter-spacing:-.03em;margin-top:22px}}
.g{{color:#22E58B}}
.s{{font-size:42px;color:#C9D3CE;margin-top:36px;line-height:1.3}}
.logo svg{{height:96px;width:auto}}
.m svg{{width:640px;height:640px;display:block;margin:0 auto}}
.foot{{position:absolute;bottom:70px;left:110px;right:110px;font-size:26px;color:#8FA39A}}
</style></head><body><div class="c"><div class="grid"></div><div class="line"></div>
<div class="t" style="left:0"><div class="logo">{LOGO}</div><div class="h" style="margin-top:70px">Menos<br>cábala.</div>
<div class="foot">+18 · Jugá con responsabilidad</div></div>
<div class="t" style="left:1080px;align-items:center;text-align:center"><div class="m">{GUINO}</div>
<div class="k" style="margin-top:40px">Fútbol · NBA · Polymarket</div></div>
<div class="t" style="left:2160px"><div class="h"><span class="g">Más<br>datos.</span></div>
<div class="s">Las jugadas del día, gratis.<br>Cabalab Pro para tu IA.</div>
<div class="k" style="margin-top:44px;color:#F1F3EE">cabalab.co · link en la bio</div>
<div class="foot">Cabalab no recibe apuestas</div></div>
</div></body></html>"""

async def main(outdir):
    out = pathlib.Path(outdir); out.mkdir(parents=True, exist_ok=True)
    full = out / "mosaico-full.png"
    async with async_playwright() as p:
        b = await p.chromium.launch(); pg = await b.new_page(viewport={"width": 3240, "height": 1350})
        await pg.set_content(HTML); await pg.wait_for_timeout(300)
        await pg.screenshot(path=str(full)); await b.close()
    im = Image.open(full).convert("RGB")
    for i in range(3):
        im.crop((i * 1080, 0, (i + 1) * 1080, 1350)).save(out / f"mosaico-{i+1}.jpg", quality=92)
    full.unlink()
    print("ok")

asyncio.run(main(sys.argv[1]))
