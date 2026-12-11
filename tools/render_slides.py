"""Render Cabalab Instagram slides (1080x1350) from a JSON list. Free, local: Playwright.

Usage: python3 tools/render_slides.py spec.json
Each item: {"out": "media/x/slide.png", "kicker": "...", "title": "...", "body": "...",
            "big": "$29", "strike": "$72", "big_label": "...", "rows": [["Casa A","2.10"],...],
            "cta": "cabalab.co", "mascot": "guino"|"segura"|null, "mascot_size": 300,
            "demo": false, "page": "2/6", "align": "left"|"center"}
Content stays inside the central 1012 px so the 3:4 profile grid crop never cuts it.
"""
import asyncio, base64, html, json, pathlib, sys
from playwright.async_api import async_playwright

T = pathlib.Path(__file__).resolve().parent
ROOT = T.parent
b64 = lambda p: base64.b64encode((T / p).read_bytes()).decode()
FONTS = f"""
@font-face{{font-family:Outfit;font-weight:800;src:url(data:font/woff;base64,{b64('fonts/outfit-latin-800-normal.woff')})}}
@font-face{{font-family:Outfit;font-weight:600;src:url(data:font/woff;base64,{b64('fonts/outfit-latin-600-normal.woff')})}}
@font-face{{font-family:Inter;font-weight:400;src:url(data:font/woff2;base64,{b64('fonts/inter-latin-400-normal.woff2')})}}
@font-face{{font-family:Inter;font-weight:600;src:url(data:font/woff2;base64,{b64('fonts/inter-latin-600-normal.woff2')})}}
"""
LOGO = (T / "brand/cabalab-logo-horizontal-oscuro.svg").read_text()
MASCOTS = {"guino": (T / "brand/caba-guino.svg").read_text(), "segura": (T / "brand/caba-segura.svg").read_text()}

CSS = FONTS + """
*{margin:0;box-sizing:border-box}
body{width:1080px;height:1350px;background:#0A0F0D;color:#F1F3EE;font-family:Inter;overflow:hidden}
.c{position:relative;width:1080px;height:1350px;padding:96px 104px;overflow:hidden;
 background:radial-gradient(70% 45% at 85% 12%,rgba(34,229,139,.17),transparent 70%),#0A0F0D}
.grid{position:absolute;inset:0;background-image:linear-gradient(rgba(143,163,154,.07) 1px,transparent 1px),linear-gradient(90deg,rgba(143,163,154,.07) 1px,transparent 1px);background-size:54px 54px}
.top{position:relative;display:flex;justify-content:space-between;align-items:center}
.logo svg{height:52px;width:auto;display:block}
.page{font-family:Outfit;font-weight:600;color:#8FA39A;font-size:26px}
.demo{border:2px solid #FFB547;color:#FFB547;font-family:Outfit;font-weight:600;font-size:22px;padding:6px 16px;border-radius:999px}
.kick{position:relative;font-family:Outfit;font-weight:600;color:#22E58B;font-size:32px;letter-spacing:.07em;text-transform:uppercase;margin-top:84px}
h1{position:relative;font-family:Outfit;font-weight:800;font-size:96px;line-height:.98;letter-spacing:-.02em;margin-top:18px}
h1 em{font-style:normal;color:#22E58B}
.body{position:relative;font-size:40px;line-height:1.35;color:#C9D3CE;margin-top:34px;max-width:860px}
.big{position:relative;margin-top:44px;display:flex;align-items:baseline;gap:26px}
.big b{font-family:Outfit;font-weight:800;font-size:170px;line-height:.9;color:#22E58B}
.big s{font-family:Outfit;font-weight:600;font-size:78px;color:#8FA39A}
.bl{position:relative;font-size:34px;color:#C9D3CE;margin-top:14px}
.rows{position:relative;margin-top:40px}
.row{display:flex;justify-content:space-between;align-items:center;background:#111815;border:1px solid rgba(143,163,154,.22);border-radius:28px;padding:28px 40px;margin-top:18px}
.row span{font-size:40px;color:#C9D3CE}.row b{font-family:Outfit;font-weight:800;font-size:72px}
.row.hi{border-color:#22E58B}.row.hi b{color:#22E58B}
.pill{position:absolute;left:104px;bottom:150px;background:#22E58B;color:#0A0F0D;font-family:Outfit;font-weight:800;font-size:52px;padding:18px 44px;border-radius:999px}
.m{position:absolute;right:84px;bottom:120px}.m svg{width:100%;height:100%;display:block}
.foot{position:absolute;left:104px;right:104px;bottom:62px;font-size:24px;color:#8FA39A}
.center{text-align:center}.center .top{justify-content:center}.center .body{margin-left:auto;margin-right:auto}
.center .big{justify-content:center}
"""

def esc(s): return html.escape(s or "").replace("[[", "<em>").replace("]]", "</em>").replace("\n", "<br>")

def page(it):
    right = ""
    if it.get("demo"): right = '<div class="demo">DATOS DE EJEMPLO</div>'
    elif it.get("page"): right = f'<div class="page">{esc(it["page"])}</div>'
    parts = [f'<div class="top"><div class="logo">{LOGO}</div>{right}</div>']
    if it.get("kicker"): parts.append(f'<div class="kick">{esc(it["kicker"])}</div>')
    if it.get("title"): parts.append(f'<h1 style="font-size:{it.get("title_size",96)}px">{esc(it["title"])}</h1>')
    if it.get("body"): parts.append(f'<div class="body">{esc(it["body"])}</div>')
    if it.get("big"):
        parts.append(f'<div class="big">{"<s>"+esc(it["strike"])+"</s>" if it.get("strike") else ""}<b>{esc(it["big"])}</b></div>')
        if it.get("big_label"): parts.append(f'<div class="bl">{esc(it["big_label"])}</div>')
    if it.get("rows"):
        rs = "".join(f'<div class="row{" hi" if len(r)>2 and r[2] else ""}"><span>{esc(r[0])}</span><b>{esc(r[1])}</b></div>' for r in it["rows"])
        parts.append(f'<div class="rows">{rs}</div>')
    if it.get("cta"): parts.append(f'<div class="pill">{esc(it["cta"])}</div>')
    mk = it.get("mascot")
    if mk:
        assert mk in MASCOTS, "mascot must be guino or segura"
        s = it.get("mascot_size", 300)
        parts.append(f'<div class="m" style="width:{s}px;height:{s}px">{MASCOTS[mk]}</div>')
    parts.append('<div class="foot">+18 · Jugá con responsabilidad · Cabalab no recibe apuestas</div>')
    cls = "c center" if it.get("align") == "center" else "c"
    return f'<html><head><style>{CSS}</style></head><body><div class="{cls}"><div class="grid"></div>{"".join(parts)}</div></body></html>'

async def main(spec):
    items = json.loads(pathlib.Path(spec).read_text())
    async with async_playwright() as p:
        b = await p.chromium.launch()
        pg = await b.new_page(viewport={"width": 1080, "height": 1350})
        for it in items:
            out = ROOT / it["out"]; out.parent.mkdir(parents=True, exist_ok=True)
            await pg.set_content(page(it)); await pg.wait_for_timeout(150)
            await pg.screenshot(path=str(out), type="jpeg" if str(out).endswith(".jpg") else "png", **({"quality": 90} if str(out).endswith(".jpg") else {}))
            print(out)
        await b.close()

if __name__ == "__main__":
    asyncio.run(main(sys.argv[1]))
