"""Youthful light designs for all 9 categories, mixed with the old dark design."""
import base64
import datetime as dt
import html
import os

from . import config, imagegen

# background, text, accent, text-on-accent, layout
THEMES = {
    "trending":    ("linear-gradient(135deg,#fff3ec,#ffd9d0)", "#2b0b12", "#ff2e63", "#fff", "split"),
    "buzz":        ("linear-gradient(135deg,#ff2e93,#7b2ff7)", "#fff", "#ffe14d", "#2a0a4a", "split"),
    "tech-drop":   ("linear-gradient(135deg,#e8fbff,#cfe0ff)", "#0b1b4d", "#1f5bff", "#fff", "card"),
    "play":        ("#c6ff3d", "#08361f", "#ff5a1f", "#fff", "slant"),
    "campus":      ("linear-gradient(135deg,#ffe45c,#ffc93c)", "#14214d", "#14214d", "#fff", "card"),
    "money-talks": ("linear-gradient(135deg,#dcffe9,#a8f0c6)", "#06351f", "#067a46", "#fff", "slant"),
    "whats-next":  ("linear-gradient(135deg,#20d6c7,#3b82f6)", "#fff", "#fff", "#0b2a6b", "slant"),
    "decoded":     ("linear-gradient(135deg,#efe6ff,#d8ccff)", "#24104f", "#6d3df5", "#fff", "split"),
    "spotlight":   ("linear-gradient(135deg,#ffe3ef,#ffd0b5)", "#4a0d2e", "#ec4899", "#fff", "card"),
}

PAGE = """<!doctype html><meta charset="utf-8">
<link href="https://fonts.googleapis.com/css2?family=Anek+Tamil:wght@700;800&display=swap" rel="stylesheet">
<style>*{margin:0;padding:0;box-sizing:border-box}
body{width:1280px;height:720px;overflow:hidden;position:relative;background:__BG__;color:__INK__;font-family:'Anek Tamil','Noto Sans Tamil',FreeSans,sans-serif,'Noto Color Emoji';font-weight:800}
div,h1{position:absolute}
h1{line-height:1.35;font-size:__FS__px;display:-webkit-box;-webkit-line-clamp:__LINES__;-webkit-box-orient:vertical;overflow:hidden}
mark{background:__ACC__;color:__ON__;border-radius:10px;padding:0 10px}
.pill{background:__ACC__;color:__ON__;border-radius:99px;padding:10px 32px;font-size:30px;white-space:nowrap}
.logo{left:50px;top:40px;background:#fff;color:#ff2e63;border-radius:18px;padding:8px 20px;font-size:40px;box-shadow:0 8px 24px #0003}
.logo img{height:60px;display:block}
.art{display:flex;align-items:center;justify-content:center;background:#fff;overflow:hidden;font-size:170px}
.art img{width:100%;height:100%;object-fit:cover}
</style><body>__BODY__</body>"""

BODY = {
    "split": """<div class="art" style="right:60px;top:80px;width:480px;height:540px;border-radius:40px;border:14px solid #fff;transform:rotate(4deg);box-shadow:0 24px 50px #0004">__ART__</div>
<div class="logo">__LOGO__</div><div class="pill" style="left:50px;top:165px">__CAT__</div>
<h1 style="left:50px;top:265px;width:660px">__HEAD__</h1><div class="pill" style="left:50px;bottom:40px">முழுசா படிங்க 👉</div>""",
    "slant": """<div class="art" style="left:620px;top:0;width:660px;height:720px;clip-path:polygon(22% 0,100% 0,100% 100%,0 100%)">__ART__</div>
<div class="logo">__LOGO__</div><div class="pill" style="left:50px;top:165px">__CAT__</div>
<h1 style="left:50px;top:265px;width:590px">__HEAD__</h1><div class="pill" style="left:50px;bottom:40px">முழுசா படிங்க 👉</div>""",
    "card": """<div class="art" style="left:40px;top:40px;width:1200px;height:390px;border-radius:36px">__ART__</div>
<div class="logo" style="left:70px;top:65px">__LOGO__</div><div class="pill" style="right:70px;top:70px">__CAT__</div>
<div style="left:40px;top:400px;width:1200px;height:285px;background:#fff;border-radius:36px;box-shadow:0 18px 50px #0003"></div>
<h1 style="left:80px;top:420px;width:1120px;color:#17101f">__HEAD__</h1><div class="pill" style="right:80px;bottom:52px">முழுசா படிங்க 👉</div>""",
}


def build_youth(cat_slug, headline, emoji, photo=None):
    slug = cat_slug if cat_slug in THEMES else config.DEFAULT_CAT
    bg, ink, acc, on, layout = THEMES[slug]
    cat = config.CATS[slug]
    headline = (headline or "").strip()[:90] or config.SITE_NAME
    first, _, rest = headline.partition(" ")
    head = "<mark>%s</mark> %s" % (html.escape(first), html.escape(rest))
    art = '<img src="%s" alt="">' % photo if photo else html.escape((emoji or cat["emoji"]).strip()[:4])
    logo = "NEXT தமிழ்"
    if os.path.exists(imagegen.LOGO):
        with open(imagegen.LOGO, "rb") as f:
            logo = '<img src="data:image/png;base64,%s" alt="">' % base64.b64encode(f.read()).decode()
    size = 52 if len(headline) > 62 else 58
    out = PAGE.replace("__BODY__", BODY[layout])
    for k, v in (("__BG__", bg), ("__INK__", ink), ("__ACC__", acc), ("__ON__", on), ("__FS__", str(size)),
                 ("__LINES__", "3" if layout == "card" else "5" if size == 52 else "4"), ("__LOGO__", logo),
                 ("__CAT__", html.escape("%s %s" % (cat["emoji"], cat["label"]))), ("__ART__", art), ("__HEAD__", head)):
        out = out.replace(k, v)
    return out


class ImageMaker(imagegen.ImageMaker):
    """Alternates old and new designs. A post with a photo always uses the new one."""

    def __enter__(self):
        self._n = dt.date.today().toordinal()
        return super().__enter__()

    def render(self, cat_slug, headline, emoji, photo=None):
        self._n += 1
        if photo or self._n % 2:
            page = build_youth(cat_slug, headline, emoji, photo)
        else:
            page = imagegen.build_html(cat_slug, headline, emoji)
        self._page.set_content(page, wait_until="load", timeout=60000)
        self._page.evaluate("document.fonts.ready.then(() => true)")
        self._page.wait_for_timeout(400)
        return self._page.screenshot(type="jpeg", quality=88)
