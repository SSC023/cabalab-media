"""Render Cabalab social cards (placas) from a JSON spec.

Usage:
  python3 tools/render_placa.py spec.json            # writes PNGs next to spec paths
Spec: a list of objects:
  {"out": "media/2026-12-07/ig-bankroll.png",
   "format": "ig" | "story",            # ig = 1080x1350, story = 1080x1920
   "kicker": "CABALAB PRO",              # small green label
   "title": "¿Cómo viene tu presupuesto?",
   "body": "Anotás cada jugada y lo ves al toque.",   # optional
   "big": "$19", "big_label": "pago único",          # optional big number block
   "cta": "cabalab.co/herramientas →",
   "mascot": "guino" | "segura" | null,
   "demo": false}                         # true adds "DATOS DE EJEMPLO" badge
Needs: pip install playwright && playwright install chromium (usually present).
"""
import asyncio, base64, json, pathlib, sys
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
body{background:#0A0F0D;color:#F1F3EE;font-family:Inter;overflow:hidden}
.c{position:relative;width:1080px;padding:80px 84px}
.bg{position:absolute;inset:0;background:radial-gradient(70% 50% at 80% 15%,rgba(34,229,139,.17),transparent 70%),#0A0F0D}
.grid{position:absolute;inset:0;background-image:linear-gradient(rgba(143,163,154,.07) 1px,transparent 1px),linear-gradient(90deg,rgba(143,163,154,.07) 1px,transparent 1px);background-size:54px 54px}
.rel{position:relative}
.logo svg{height:60px;width:auto}
.kick{font-family:Outfit;font-weight:600;color:#22E58B;font-size:30px;letter-spacing:.08em;text-transform:uppercase}
h1{font-family:Outfit;font-weight:800;font-size:104px;line-height:.98;letter-spacing:-.02em;margin-top:18px}
.body{font-size:38px;line-height:1.35;color:#C9D3CE;margin-top:30px;max-width:860px}
.card{background:#111815;border:1px solid rgba(143,163,154,.2);border-radius:28px;padding:30px 36px;display:inline-block;margin-top:44px}
.big{font-family:Outfit;font-weight:800;font-size:120px;color:#22E58B;line-height:1}
.bl{font-size:28px;color:#8FA39A;margin-top:6px}
.cta{display:inline-block;background:#22E58B;color:#0A0F0D;font-family:Outfit;font-weight:800;font-size:40px;padding:22px 40px;border-radius:999px}
.foot{position:absolute;left:84px;right:84px;bottom:56px;display:flex;justify-content:space-between;font-size:24px;color:#8FA39A}
.demo{position:absolute;right:84px;top:92px;border:2px solid #FFB547;color:#FFB547;font-family:Outfit;font-weight:600;font-size:22px;padding:8px 16px;border-radius:999px;letter-spacing:.06em}
.m{position:absolute;right:60px;width:300px;height:300px}
.m svg{width:100%;height:100%;display:block}
"""

def html(s):
    h = 1350 if s.get("format", "ig") == "ig" else 1920
    big = f'<div class="card"><div class="big">{s["big"]}</div><div class="bl">{s.get("big_label","")}</div></div>' if s.get("big") else ""
    body = f'<div class="body">{s["body"]}</div>' if s.get("body") else ""
    m = s.get("mascot")
    mascot = f'<div class="m" style="bottom:{230 if h==1350 else 300}px">{MASCOTS[m]}</div>' if m in MASCOTS else ""
    demo = '<div class="demo">DATOS DE EJEMPLO</div>' if s.get("demo") else ""
    top = 150 if h == 1350 else 330
    return f"""<div class="c" style="height:{h}px"><div class="bg"></div><div class="grid"></div>
<div class="rel logo">{LOGO}</div>{demo}
<div class="rel" style="margin-top:{top}px"><div class="kick">{s.get("kicker","")}</div><h1>{s["title"]}</h1>{body}{big}</div>
{mascot}
<div class="rel" style="position:absolute;left:84px;bottom:{140 if h==1350 else 220}px"><span class="cta">{s.get("cta","cabalab.co →")}</span></div>
<div class="foot"><span>+18 · Jugá con responsabilidad</span><span>Cabalab no recibe apuestas</span></div></div>""", h

async def main(spec_path):
    specs = json.loads(pathlib.Path(spec_path).read_text())
    async with async_playwright() as pw:
        b = await pw.chromium.launch(args=["--no-sandbox"])
        for s in specs:
            body, h = html(s)
            pg = await b.new_page(viewport={"width": 1080, "height": h})
            await pg.set_content(f"<html><head><style>{CSS}</style></head><body>{body}</body></html>", wait_until="domcontentloaded")
            await pg.evaluate("document.fonts.ready")
            out = ROOT / s["out"]; out.parent.mkdir(parents=True, exist_ok=True)
            await pg.screenshot(path=str(out), type="png")
            await pg.close(); print("ok", s["out"])
        await b.close()

if __name__ == "__main__":
    asyncio.run(main(sys.argv[1]))
