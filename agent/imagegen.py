"""Branded 1280x720 feature image rendered with headless Chromium (perfect Tamil shaping + emoji)."""
import base64
import html
import os

from . import config

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOGO = os.path.join(ROOT, "assets", "logo.png")

TEMPLATE = """<!doctype html><html><head><meta charset="utf-8">
<link href="https://fonts.googleapis.com/css2?family=Anek+Tamil:wght@500;700;800&display=swap" rel="stylesheet">
<style>
*{margin:0;padding:0;box-sizing:border-box}
html,body{width:1280px;height:720px;overflow:hidden}
body{position:relative;color:#fff;font-family:'Anek Tamil','Noto Sans Tamil','Noto Color Emoji',sans-serif;background:#0d0a16}
.bg{position:absolute;inset:0;background:
 radial-gradient(760px 560px at 96% 4%,__C1__8c,transparent 62%),
 radial-gradient(700px 560px at -4% 106%,__C2__73,transparent 60%),
 linear-gradient(135deg,#171224,#0d0a16)}
.grid{position:absolute;inset:0;background-image:linear-gradient(rgba(255,255,255,.045) 1px,transparent 1px),linear-gradient(90deg,rgba(255,255,255,.045) 1px,transparent 1px);background-size:56px 56px;-webkit-mask-image:linear-gradient(135deg,#000,transparent 72%);mask-image:linear-gradient(135deg,#000,transparent 72%)}
.dot{position:absolute;border-radius:50%}
.d1{width:26px;height:26px;background:#ffd23f;left:790px;top:120px}
.d2{width:16px;height:16px;background:#fff;opacity:.7;left:870px;top:640px}
.d3{width:60px;height:60px;border:8px solid __C2__;opacity:.8;left:1130px;top:560px}
.wrap{position:absolute;inset:0;padding:44px 56px;display:flex;flex-direction:column}
.top{display:flex;justify-content:space-between;align-items:center}
.logo{background:#fff;border-radius:20px;padding:8px 18px;height:80px;display:flex;align-items:center;box-shadow:0 10px 30px rgba(0,0,0,.35)}
.logo img{height:62px;width:auto;display:block}
.wm{font-size:44px;font-weight:800;background:linear-gradient(135deg,#ff2e63,#ff8a00);-webkit-background-clip:text;background-clip:text;color:transparent}
.chip{background:linear-gradient(135deg,__C1__,__C2__);font-weight:800;font-size:31px;padding:10px 28px;border-radius:999px;border:3px solid rgba(255,255,255,.4);box-shadow:0 10px 30px rgba(0,0,0,.4)}
.mid{flex:1;display:flex;align-items:center}
.txt{width:770px}
.bar{width:120px;height:11px;border-radius:11px;background:linear-gradient(90deg,__C1__,#ffd23f);margin-bottom:24px}
h1{font-size:__FS__px;line-height:1.3;font-weight:800;display:-webkit-box;-webkit-line-clamp:4;-webkit-box-orient:vertical;overflow:hidden;text-shadow:0 5px 28px rgba(0,0,0,.55)}
.sticker{position:absolute;right:78px;top:178px;width:340px;height:340px;border-radius:70px;background:linear-gradient(135deg,__C1__,__C2__);border:9px solid #fff;transform:rotate(6deg);box-shadow:0 24px 60px rgba(0,0,0,.5);display:flex;align-items:center;justify-content:center;font-size:190px;line-height:1}
.bot{display:flex;justify-content:space-between;align-items:center}
.btn{background:#ffd23f;color:#17101f;font-weight:800;font-size:30px;padding:14px 34px;border-radius:999px;box-shadow:0 10px 30px rgba(255,210,63,.3)}
.soc{display:flex;align-items:center;gap:14px;font-size:27px;font-weight:700}
.soc .f{width:48px;height:48px;border-radius:50%;background:#1877f2;display:grid;place-items:center;font:800 32px Arial,sans-serif;line-height:1}
.soc small{display:block;font-size:19px;font-weight:500;opacity:.8}
</style></head><body>
<div class="bg"></div><div class="grid"></div><div class="dot d1"></div><div class="dot d2"></div><div class="dot d3"></div>
<div class="sticker">__EMOJI__</div>
<div class="wrap">
 <div class="top"><div class="logo">__LOGO__</div><div class="chip">__CAT__</div></div>
 <div class="mid"><div class="txt"><div class="bar"></div><h1>__HEADLINE__</h1></div></div>
 <div class="bot"><div class="btn">மேலும் அறிய கிளிக் செய்யவும் ▶</div>
  <div class="soc"><div class="f">f</div><div>__FB__<small>nexttamil.in</small></div></div></div>
</div></body></html>"""


def _font_size(text):
    n = len(text)
    return 96 if n <= 20 else 84 if n <= 32 else 72 if n <= 46 else 62 if n <= 62 else 54


def build_html(cat_slug, headline, emoji):
    cat = config.CATS.get(cat_slug, config.CATS[config.DEFAULT_CAT])
    if os.path.exists(LOGO):
        with open(LOGO, "rb") as f:
            logo = '<img src="data:image/png;base64,%s" alt="">' % base64.b64encode(f.read()).decode()
    else:
        logo = '<span class="wm">NEXT தமிழ்</span>'
    headline = (headline or "").strip()[:90] or config.SITE_NAME
    out = TEMPLATE
    for k, v in {"__C1__": cat["c1"], "__C2__": cat["c2"], "__FS__": str(_font_size(headline)), "__LOGO__": logo,
                 "__CAT__": html.escape("%s %s" % (cat["emoji"], cat["label"])), "__HEADLINE__": html.escape(headline),
                 "__EMOJI__": html.escape((emoji or cat["emoji"]).strip()[:4]), "__FB__": html.escape(config.FB_HANDLE)}.items():
        out = out.replace(k, v)
    return out


class ImageMaker:
    """Keeps one headless browser open for all posts of the day."""

    def __enter__(self):
        from playwright.sync_api import sync_playwright
        self._pw = sync_playwright().start()
        self._browser = self._pw.chromium.launch(args=["--no-sandbox"])
        self._page = self._browser.new_page(viewport={"width": 1280, "height": 720})
        return self

    def __exit__(self, *a):
        try:
            self._browser.close()
            self._pw.stop()
        except Exception:
            pass

    def render(self, cat_slug, headline, emoji):
        self._page.set_content(build_html(cat_slug, headline, emoji), wait_until="load", timeout=60000)
        try:
            self._page.evaluate("document.fonts.ready.then(() => true)")
        except Exception:
            pass
        self._page.wait_for_timeout(400)
        return self._page.screenshot(type="jpeg", quality=88)
