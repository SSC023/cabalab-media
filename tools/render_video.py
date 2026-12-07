"""Render a 12-15 s vertical (1080x1920) Cabalab short from a JSON spec. Free, local: Playwright + ffmpeg.

Usage: python3 tools/render_video.py spec.json
Spec (one object):
{"out": "media/2026-12-08/short-jugada.mp4",
 "duration": 13,                          # 12..15
 "kicker": "CHAMPIONS · MAÑANA 17:00",
 "hook": "Barcelona vs. City",
 "hook2": "¿Quién tiene la ventaja real?",
 "line1": "La casa paga", "num1": "2.10",       # scene 2: what the house pays
 "line2": "Lo justo sería", "num2": "1.85",     # scene 2: our fair price  (omit num2 if unknown)
 "verdict": "Hay ventaja real",                 # scene 2 badge
 "reason": "El Barça en casa no perdona.",      # scene 3, one short line
 "cta_top": "Las otras jugadas de hoy",
 "cta": "cabalab.co",
 "cta_sub": "Gratis · link en la bio",
 "mascot": "guino" | "segura",
 "demo": false}
Rules: mascots only guino/segura; no stats jargon; +18 always shown (built in).
"""
import asyncio, base64, json, pathlib, subprocess, sys, tempfile
from playwright.async_api import async_playwright

T = pathlib.Path(__file__).resolve().parent
ROOT = T.parent
FPS = 30
b64 = lambda p: base64.b64encode((T / p).read_bytes()).decode()
FONTS = f"""
@font-face{{font-family:Outfit;font-weight:800;src:url(data:font/woff;base64,{b64('fonts/outfit-latin-800-normal.woff')})}}
@font-face{{font-family:Outfit;font-weight:600;src:url(data:font/woff;base64,{b64('fonts/outfit-latin-600-normal.woff')})}}
@font-face{{font-family:Inter;font-weight:400;src:url(data:font/woff2;base64,{b64('fonts/inter-latin-400-normal.woff2')})}}
@font-face{{font-family:Inter;font-weight:600;src:url(data:font/woff2;base64,{b64('fonts/inter-latin-600-normal.woff2')})}}
"""
LOGO = (T / "brand/cabalab-logo-horizontal-oscuro.svg").read_text()
MASCOTS = {"guino": (T / "brand/caba-guino.svg").read_text(), "segura": (T / "brand/caba-segura.svg").read_text()}

PAGE = """<html><head><style>%(fonts)s
*{margin:0;box-sizing:border-box}
body{width:1080px;height:1920px;background:#0A0F0D;color:#F1F3EE;font-family:Inter;overflow:hidden;position:relative}
#bg{position:absolute;inset:0;background:radial-gradient(70%% 45%% at 75%% 20%%,rgba(34,229,139,.2),transparent 70%%),#0A0F0D}
#grid{position:absolute;inset:-60px;background-image:linear-gradient(rgba(143,163,154,.08) 1px,transparent 1px),linear-gradient(90deg,rgba(143,163,154,.08) 1px,transparent 1px);background-size:60px 60px}
.logo{position:absolute;left:80px;top:110px}.logo svg{height:64px;width:auto}
.demo{position:absolute;right:80px;top:118px;border:2px solid #FFB547;color:#FFB547;font-family:Outfit;font-weight:600;font-size:24px;padding:8px 18px;border-radius:999px}
.sc{position:absolute;left:80px;right:80px;top:470px}
.kick{font-family:Outfit;font-weight:600;color:#22E58B;font-size:40px;letter-spacing:.07em;text-transform:uppercase}
.h{font-family:Outfit;font-weight:800;font-size:150px;line-height:.95;letter-spacing:-.025em;margin-top:24px}
.h2{font-family:Outfit;font-weight:600;font-size:64px;line-height:1.1;margin-top:40px;color:#C9D3CE}
.row{background:#111815;border:1px solid rgba(143,163,154,.22);border-radius:36px;padding:40px 48px;margin-top:34px;display:flex;justify-content:space-between;align-items:center}
.rl{font-size:48px;color:#C9D3CE}.rn{font-family:Outfit;font-weight:800;font-size:110px}
.badge{display:inline-block;margin-top:44px;background:#22E58B;color:#0A0F0D;font-family:Outfit;font-weight:800;font-size:58px;padding:22px 44px;border-radius:999px}
.reason{font-family:Outfit;font-weight:800;font-size:112px;line-height:1;letter-spacing:-.02em}
.m{position:absolute;width:420px;height:420px}.m svg{width:100%%;height:100%%;display:block}
.pill{display:inline-block;background:#22E58B;color:#0A0F0D;font-family:Outfit;font-weight:800;font-size:110px;padding:30px 70px;border-radius:999px;margin-top:40px}
.sub{font-size:48px;color:#C9D3CE;margin-top:36px}
.foot{position:absolute;left:0;right:0;bottom:120px;text-align:center;font-size:30px;color:#8FA39A}
#bar{position:absolute;left:0;bottom:0;height:10px;background:#22E58B}
</style></head><body>
<div id="bg"></div><div id="grid"></div>
<div class="logo">%(logo)s</div>%(demo)s
<div class="sc" id="s1"><div class="kick">%(kicker)s</div><div class="h">%(hook)s</div><div class="h2">%(hook2)s</div></div>
<div class="sc" id="s2"><div class="row" id="r1"><span class="rl">%(line1)s</span><span class="rn">%(num1)s</span></div>%(row2)s<div class="badge" id="vb">%(verdict)s</div></div>
<div class="sc" id="s3"><div class="reason">%(reason)s</div></div>
<div class="m" id="mas">%(mascot)s</div>
<div class="sc" id="s4" style="text-align:center"><div class="h2" style="margin-top:0;color:#F1F3EE">%(cta_top)s</div><div class="pill" id="pill">%(cta)s</div><div class="sub">%(cta_sub)s</div></div>
<div class="foot">+18 · Jugá con responsabilidad · Cabalab no recibe apuestas</div>
<div id="bar"></div>
<script>
const D=%(dur)s;
const cl=(x)=>Math.max(0,Math.min(1,x));
const eo=(x)=>1-Math.pow(1-cl(x),3);
const back=(x)=>{x=cl(x);const c=1.7;return 1+(c+1)*Math.pow(x-1,3)+c*Math.pow(x-1,2)};
// scene windows (fractions of D)
const W={s1:[0,.22],s2:[.22,.55],s3:[.55,.75],s4:[.75,1.01]};
function vis(id,t){const [a,b]=W[id].map(f=>f*D);const i=eo((t-a)/0.35), o=cl((b-t)/0.25);const k=Math.min(i,o);const el=document.getElementById(id);
 el.style.opacity=k; el.style.transform=`translateY(${(1-i)*60}px)`; return [a,b];}
window.renderAt=function(t){
 document.getElementById('grid').style.transform=`translateY(${(t*12)%%60}px)`;
 vis('s1',t);const [a2]=vis('s2',t);vis('s3',t);const [a4]=vis('s4',t);
 const r1=document.getElementById('r1');r1.style.transform=`translateX(${(1-eo((t-a2-.1)/.4))*-120}px)`;
 const r2=document.getElementById('r2');if(r2){r2.style.opacity=eo((t-a2-.7)/.35);r2.style.transform=`translateX(${(1-eo((t-a2-.7)/.4))*120}px)`}
 const vb=document.getElementById('vb');const s=back((t-a2-1.4)/.45);vb.style.transform=`scale(${s})`;vb.style.opacity=cl((t-a2-1.4)/.15);
 const m=document.getElementById('mas');const a3=W.s3[0]*D;
 if(t<a3){m.style.opacity=0}else if(t<a4){const k=back((t-a3)/.5);m.style.opacity=cl((t-a3)/.2);m.style.left='600px';m.style.top='1120px';m.style.transform=`scale(${k}) rotate(${(1-k)*-20}deg)`}
 else{m.style.opacity=1;m.style.left='330px';m.style.top='1150px';m.style.transform=`scale(${1+0.04*Math.sin(t*6)})`}
 const p=document.getElementById('pill');p.style.transform=`scale(${t>a4?back((t-a4-.25)/.45)*(1+0.03*Math.sin((t-a4)*7)):0})`;
 document.getElementById('bar').style.width=(t/D*100)+'%%';
};
</script></body></html>"""

def build(s):
    row2 = f'<div class="row" id="r2"><span class="rl">{s["line2"]}</span><span class="rn" style="color:#22E58B">{s["num2"]}</span></div>' if s.get("num2") else ""
    m = s.get("mascot", "guino")
    if m not in MASCOTS:
        raise SystemExit("mascot must be guino or segura")
    return PAGE % dict(fonts=FONTS, logo=LOGO, demo='<div class="demo">DATOS DE EJEMPLO</div>' if s.get("demo") else "",
        kicker=s.get("kicker", ""), hook=s["hook"], hook2=s.get("hook2", ""), line1=s.get("line1", ""), num1=s.get("num1", ""),
        row2=row2, verdict=s.get("verdict", ""), reason=s.get("reason", ""), mascot=MASCOTS[m],
        cta_top=s.get("cta_top", "Las jugadas de hoy"), cta=s.get("cta", "cabalab.co"), cta_sub=s.get("cta_sub", "Gratis · link en la bio"),
        dur=s.get("duration", 13))

async def main(spec_path):
    s = json.loads(pathlib.Path(spec_path).read_text())
    dur = float(s.get("duration", 13)); assert 12 <= dur <= 15, "duration must be 12-15 s"
    out = ROOT / s["out"]; out.parent.mkdir(parents=True, exist_ok=True)
    n = int(dur * FPS)
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", str(FPS), "-i", "-",
        "-f", "lavfi", "-i", "anullsrc=channel_layout=stereo:sample_rate=44100",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "96k",
        "-shortest", "-movflags", "+faststart", str(out)], stdin=subprocess.PIPE)
    async with async_playwright() as pw:
        b = await pw.chromium.launch(args=["--no-sandbox"])
        pg = await b.new_page(viewport={"width": 1080, "height": 1920})
        await pg.set_content(build(s), wait_until="domcontentloaded")
        await pg.evaluate("document.fonts.ready")
        for i in range(n):
            await pg.evaluate(f"renderAt({i / FPS})")
            ff.stdin.write(await pg.screenshot(type="jpeg", quality=92))
        await b.close()
    ff.stdin.close(); ff.wait()
    print("ok", s["out"], f"{dur}s", f"{out.stat().st_size // 1024} KB")

if __name__ == "__main__":
    asyncio.run(main(sys.argv[1]))
