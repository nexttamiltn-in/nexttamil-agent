"""Branded 4K (3840x2160) feature image (1280x720 design at 3x) rendered with headless Chromium (Tamil shaping + emoji)."""
import base64
import hashlib
import html
import io
import math
import os
import random

from . import config

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOGO = os.path.join(ROOT, "assets", "logo.png")

# (background, sticker corner radius, sticker tilt). __C1__/__C2__ = category colours.
THEMES = [
    # 1. clean gradient + grid (no glow)
    ("repeating-linear-gradient(0deg,#ffffff0b 0 1px,transparent 1px 56px),repeating-linear-gradient(90deg,#ffffff0b 0 1px,transparent 1px 56px),"
     "linear-gradient(135deg,#120e1d 55%,__C1__)", "70px", 6),
    # 2. blue with rings
    ("repeating-radial-gradient(circle at 84% 48%,transparent 0 70px,#ffffff14 70px 73px),linear-gradient(120deg,#06122e,#0d3b8a)", "50%", 0),
    # 3. red diagonal breaking-news stripes
    ("linear-gradient(115deg,transparent 60%,#ffffff17 60% 68%,transparent 68% 72%,#ffffff12 72% 86%,transparent 86%),linear-gradient(135deg,#3a0510,#b3122f)", "28px", -5),
    # 4. green with halftone dots
    ("radial-gradient(#ffffff24 2.5px,transparent 3px) 0 0/30px 30px,linear-gradient(135deg,#022b26,#08735a)", "120px 30px", 4),
    # 5. purple colour blocks
    ("radial-gradient(circle at 100% 100%,__C2__ 0 260px,transparent 262px),radial-gradient(circle at 82% 0,__C1__ 0 190px,transparent 192px),#2b1055", "50% 50% 50% 18%", 8),
    # 6. black with sunburst
    ("linear-gradient(90deg,#111 35%,#111c 55%,transparent 80%),repeating-conic-gradient(from 0deg at 82% 50%,__C1__55 0 8deg,transparent 8deg 20deg),#111", "40px", 0),
]

# Social icons: Simple Icons (CC0) - Facebook, Instagram, X, Threads
ICONS = ['M9.101 23.691v-7.98H6.627v-3.667h2.474v-1.58c0-4.085 1.848-5.978 5.858-5.978.401 0 .955.042 1.468.103a8.68 8.68 0 0 1 1.141.195v3.325a8.623 8.623 0 0 0-.653-.036 26.805 26.805 0 0 0-.733-.009c-.707 0-1.259.096-1.675.309a1.686 1.686 0 0 0-.679.622c-.258.42-.374.995-.374 1.752v1.297h3.919l-.386 2.103-.287 1.564h-3.246v8.245C19.396 23.238 24 18.179 24 12.044c0-6.627-5.373-12-12-12s-12 5.373-12 12c0 5.628 3.874 10.35 9.101 11.647Z', 'M12 0C8.74 0 8.333.015 7.053.072 5.775.132 4.905.333 4.14.63c-.789.306-1.459.717-2.126 1.384S.935 3.35.63 4.14C.333 4.905.131 5.775.072 7.053.012 8.333 0 8.74 0 12s.015 3.667.072 4.947c.06 1.277.261 2.148.558 2.913.306.788.717 1.459 1.384 2.126.667.666 1.336 1.079 2.126 1.384.766.296 1.636.499 2.913.558C8.333 23.988 8.74 24 12 24s3.667-.015 4.947-.072c1.277-.06 2.148-.262 2.913-.558.788-.306 1.459-.718 2.126-1.384.666-.667 1.079-1.335 1.384-2.126.296-.765.499-1.636.558-2.913.06-1.28.072-1.687.072-4.947s-.015-3.667-.072-4.947c-.06-1.277-.262-2.149-.558-2.913-.306-.789-.718-1.459-1.384-2.126C21.319 1.347 20.651.935 19.86.63c-.765-.297-1.636-.499-2.913-.558C15.667.012 15.26 0 12 0zm0 2.16c3.203 0 3.585.016 4.85.071 1.17.055 1.805.249 2.227.415.562.217.96.477 1.382.896.419.42.679.819.896 1.381.164.422.36 1.057.413 2.227.057 1.266.07 1.646.07 4.85s-.015 3.585-.074 4.85c-.061 1.17-.256 1.805-.421 2.227-.224.562-.479.96-.899 1.382-.419.419-.824.679-1.38.896-.42.164-1.065.36-2.235.413-1.274.057-1.649.07-4.859.07-3.211 0-3.586-.015-4.859-.074-1.171-.061-1.816-.256-2.236-.421-.569-.224-.96-.479-1.379-.899-.421-.419-.69-.824-.9-1.38-.165-.42-.359-1.065-.42-2.235-.045-1.26-.061-1.649-.061-4.844 0-3.196.016-3.586.061-4.861.061-1.17.255-1.814.42-2.234.21-.57.479-.96.9-1.381.419-.419.81-.689 1.379-.898.42-.166 1.051-.361 2.221-.421 1.275-.045 1.65-.06 4.859-.06l.045.03zm0 3.678c-3.405 0-6.162 2.76-6.162 6.162 0 3.405 2.76 6.162 6.162 6.162 3.405 0 6.162-2.76 6.162-6.162 0-3.405-2.76-6.162-6.162-6.162zM12 16c-2.21 0-4-1.79-4-4s1.79-4 4-4 4 1.79 4 4-1.79 4-4 4zm7.846-10.405c0 .795-.646 1.44-1.44 1.44-.795 0-1.44-.646-1.44-1.44 0-.794.646-1.439 1.44-1.439.793-.001 1.44.645 1.44 1.439z', 'M18.901 1.153h3.68l-8.04 9.19L24 22.846h-7.406l-5.8-7.584-6.638 7.584H.474l8.6-9.83L0 1.154h7.594l5.243 6.932ZM17.61 20.644h2.039L6.486 3.24H4.298Z', 'M12.186 24h-.007c-3.581-.024-6.334-1.205-8.184-3.509C2.35 18.44 1.5 15.586 1.472 12.01v-.017c.03-3.579.879-6.43 2.525-8.482C5.845 1.205 8.6.024 12.18 0h.014c2.746.02 5.043.725 6.826 2.098 1.677 1.29 2.858 3.13 3.509 5.467l-2.04.569c-1.104-3.96-3.898-5.984-8.304-6.015-2.91.022-5.11.936-6.54 2.717C4.307 6.504 3.616 8.914 3.589 12c.027 3.086.718 5.496 2.057 7.164 1.43 1.783 3.631 2.698 6.54 2.717 2.623-.02 4.358-.631 5.8-2.045 1.647-1.613 1.618-3.593 1.09-4.798-.31-.71-.873-1.3-1.634-1.75-.192 1.352-.622 2.446-1.284 3.272-.886 1.102-2.14 1.704-3.73 1.79-1.202.065-2.361-.218-3.259-.801-1.063-.689-1.685-1.74-1.752-2.964-.065-1.19.408-2.285 1.33-3.082.88-.76 2.119-1.207 3.583-1.291a13.853 13.853 0 0 1 3.02.142c-.126-.742-.375-1.332-.75-1.757-.513-.586-1.308-.883-2.359-.89h-.029c-.844 0-1.992.232-2.721 1.32L7.734 7.847c.98-1.454 2.568-2.256 4.478-2.256h.044c3.194.02 5.097 1.975 5.287 5.388.108.046.216.094.321.142 1.49.7 2.58 1.761 3.154 3.07.797 1.82.871 4.79-1.548 7.158-1.85 1.81-4.094 2.628-7.277 2.65Zm1.003-11.69c-.242 0-.487.007-.739.021-1.836.103-2.98.946-2.916 2.143.067 1.256 1.452 1.839 2.784 1.767 1.224-.065 2.818-.543 3.086-3.71a10.5 10.5 0 0 0-2.215-.221z']
HOOKS = ("🔥 மிஸ் பண்ணாதீங்க!", "👀 இதை கவனிச்சீங்களா?", "⚡ உடனே தெரிஞ்சுக்கோங்க", "📢 முக்கிய அப்டேட்")
SAD = ("உயிரிழ", "பலி", "மரணம்", "காலமானார்", "விபத்து", "கொலை", "தற்கொலை", "வெள்ளம்", "நிலநடுக்கம்")  # no hook on these

# the white outline is drawn into the logo itself (see _outline), so no CSS shadow is needed
EDGE = "none"

_HEAD = "<div style='left:56px;top:30px'>__LOGOTEXT__</div><div class=p style='right:56px;top:46px;background:%s;color:%s'>__CAT__</div>"
# (body style, content, chip background, chip text, footer colour, hook top)
NEW = [
    ("background:radial-gradient(#0002 4px,transparent 5px) 0 0/36px 36px,#ffd60a",
     "<div style='left:60px;top:160px;width:830px;height:440px;background:#fff;border:6px solid #111;border-radius:36px;box-shadow:18px 18px 0 #111'></div><h1 data-max='310' style='left:105px;top:245px;width:750px;color:#111'>__HEADLINE__</h1><div style='right:50px;top:220px;font-size:270px;transform:rotate(12deg)'>__EMOJI__</div>",
     "#111", "#fff", "#111", 134),
    ("background:linear-gradient(135deg,#ff5ea8,#8b5cf6)",
     "<div style='left:0;width:1280px;top:110px;text-align:center;font-size:160px'>__EMOJI__</div><h1 data-max='240' style='left:100px;top:385px;width:1080px;text-align:center;text-shadow:5px 6px 0 #111'>__HEADLINE__</h1>",
     "#fff", "#8b5cf6", "#111", 290),
    ("background:#1d4ed8",
     "<div style='right:-160px;top:-60px;width:600px;height:860px;background:#ff4d8d;transform:rotate(14deg)'></div><div style='right:70px;top:200px;font-size:250px;transform:rotate(-10deg)'>__EMOJI__</div><h1 data-max='370' style='left:60px;top:245px;width:800px;line-height:1.6'><span>__HEADLINE__</span></h1>",
     "#c6ff3d", "#111", "#c6ff3d", 135),
    ("background:#b6f500",
     "<div style='left:0;top:0;width:1280px;height:330px;background:#5b21b6;clip-path:polygon(0 0,100% 0,100% 70%,0 100%)'></div><div style='left:520px;top:85px;font-size:200px'>__EMOJI__</div><h1 data-max='260' style='left:60px;top:370px;width:1160px;color:#160a30'>__HEADLINE__</h1>",
     "#fff", "#160a30", "#160a30", 262),
    ('background:linear-gradient(135deg,#ff512f,#f09819)',
     "<div style='right:60px;top:160px;width:400px;height:400px;border-radius:50%;background:#fff'></div><div style='right:120px;top:215px;font-size:240px'>__EMOJI__</div><h1 data-max='340' style='left:60px;top:250px;width:730px;text-shadow:4px 5px 0 #0006'>__HEADLINE__</h1>",
     '#fff', '#d9430f', '#fff', 140),
    ('background:linear-gradient(135deg,#00c6fb,#005bea)',
     "<div style='left:40px;top:215px;width:860px;height:400px;background:#fff;border-radius:40px 120px 40px 120px'></div><h1 data-max='310' style='left:95px;top:260px;width:750px;color:#07184a'>__HEADLINE__</h1><div style='right:60px;top:240px;font-size:260px;transform:rotate(-12deg)'>__EMOJI__</div>",
     '#ffe14d', '#111', '#fff', 140),
    ('background:#0b0b14',
     "<div style='right:70px;top:170px;width:370px;height:370px;border:8px solid #fff;border-radius:60px;box-shadow:0 0 0 8px #00f5d4,0 0 0 16px #f72585;transform:rotate(6deg)'></div><div style='right:130px;top:230px;font-size:210px'>__EMOJI__</div><h1 data-max='340' style='left:60px;top:250px;width:700px;'>__HEADLINE__</h1>",
     '#f72585', '#fff', '#00f5d4', 140),
    ('background:linear-gradient(135deg,#fbc2eb,#a6c1ee)',
     "<div style='right:70px;top:210px;font-size:280px;transform:rotate(10deg)'>__EMOJI__</div><h1 data-max='340' style='left:60px;top:250px;width:790px;color:#2a0a4a'>__HEADLINE__</h1>",
     '#2a0a4a', '#fff', '#2a0a4a', 140),
    ('background:#111',
     "<div style='right:0;top:0;width:520px;height:720px;background:#ccff00;clip-path:polygon(25% 0,100% 0,100% 100%,0 100%)'></div><div style='right:70px;top:230px;font-size:240px'>__EMOJI__</div><h1 data-max='340' style='left:60px;top:250px;width:740px;'>__HEADLINE__</h1>",
     '#111', '#ccff00', '#fff', 140),
    ('background:linear-gradient(135deg,#7f00ff,#e100ff)',
     "<div style='left:-100px;top:560px;width:1480px;height:400px;background:#ffd60a;border-radius:50%'></div><div style='right:80px;top:180px;font-size:250px;transform:rotate(-8deg)'>__EMOJI__</div><h1 data-max='310' style='left:60px;top:240px;width:780px;text-shadow:4px 5px 0 #0007'>__HEADLINE__</h1>",
     '#fff', '#7f00ff', '#1b0536', 134),
    ('background:repeating-conic-gradient(from 0deg at 80% 52%,#ffdd00 0 10deg,#ffb700 10deg 20deg)',
     "<div style='left:30px;top:225px;width:810px;height:390px;background:#fff;border:7px solid #111;border-radius:24px;transform:rotate(-1.5deg)'></div><div style='right:70px;top:230px;font-size:260px;transform:rotate(10deg)'>__EMOJI__</div><h1 data-max='340' style='left:70px;top:250px;width:740px;color:#111;'>__HEADLINE__</h1>",
     '#111', '#ffdd00', '#111', 140),
    ('background:linear-gradient(135deg,#ff9a8b,#ff6a88,#ff99ac)',
     "<div style='right:65px;top:155px;width:390px;height:450px;background:#fff;transform:rotate(7deg);box-shadow:0 24px 50px #0006'></div><div style='right:95px;top:190px;width:330px;height:320px;background:linear-gradient(135deg,#43cbff,#9708cc);transform:rotate(7deg)'></div><div style='right:135px;top:240px;font-size:200px;transform:rotate(7deg)'>__EMOJI__</div><h1 data-max='340' style='left:60px;top:250px;width:720px;color:#fff;text-shadow:4px 5px 0 #0005'>__HEADLINE__</h1>",
     '#fff', '#e0245e', '#fff', 140),
    ('background:#e50914',
     "<div style='left:0;top:580px;width:1280px;height:140px;background:#111'></div><div style='left:0;top:568px;width:1280px;height:12px;background:#ffd60a'></div><div style='right:60px;top:110px;font-size:120px'>__EMOJI__</div><h1 data-max='250' style='left:60px;top:255px;width:1140px;color:#fff;'>__HEADLINE__</h1>",
     '#111', '#fff', '#fff', 140),
    ('background:linear-gradient(180deg,#74ebd5,#9face6)',
     "<div style='left:35px;top:230px;width:820px;height:340px;background:#fff;border-radius:60px'></div><div style='left:140px;top:545px;width:80px;height:80px;background:#fff;clip-path:polygon(0 0,100% 0,20% 100%)'></div><div style='right:60px;top:240px;font-size:270px'>__EMOJI__</div><h1 data-max='270' style='left:60px;top:265px;width:730px;color:#10214a;'>__HEADLINE__</h1>",
     '#10214a', '#fff', '#10214a', 140),
    ('background:linear-gradient(180deg,#fdf0d5 0 100%)',
     "<div style='right:0;top:0;width:110px;height:720px;background:#e63946'></div><div style='right:110px;top:0;width:80px;height:720px;background:#f4a261'></div><div style='right:190px;top:0;width:60px;height:720px;background:#2a9d8f'></div><div style='right:40px;top:190px;width:340px;height:340px;border-radius:50%;background:#fff;border:10px solid #14213d'></div><div style='right:105px;top:250px;font-size:200px'>__EMOJI__</div><h1 data-max='340' style='left:60px;top:250px;width:760px;color:#14213d;'>__HEADLINE__</h1>",
     '#14213d', '#fff', '#14213d', 140),
    ('background:linear-gradient(135deg,#0ba360,#3cba92)',
     "<div style='left:35px;top:230px;width:780px;height:380px;background:#ffffff2e;border:3px solid #ffffff80;border-radius:40px'></div><div style='right:60px;top:170px;width:380px;height:380px;border-radius:50%;background:#ffe66d'></div><div style='right:125px;top:235px;font-size:220px'>__EMOJI__</div><h1 data-max='320' style='left:60px;top:260px;width:700px;color:#fff;text-shadow:3px 4px 0 #0005'>__HEADLINE__</h1>",
     '#fff', '#067a46', '#fff', 140),
    ('background:linear-gradient(105deg,#3a1c71 0 62%,#d76d77 62% 80%,#ffaf7b 80%)',
     "<div style='right:50px;top:220px;font-size:260px;transform:rotate(-8deg)'>__EMOJI__</div><h1 data-max='340' style='left:60px;top:250px;width:700px;color:#fff;text-shadow:5px 6px 0 #0006'>__HEADLINE__</h1>",
     '#fff', '#3a1c71', '#fff', 140),
    ('background:#161616',
     "<div style='left:-60px;top:600px;width:1400px;height:34px;background:repeating-linear-gradient(45deg,#ffd60a 0 30px,#111 30px 60px);transform:rotate(-1deg)'></div><div style='right:60px;top:160px;width:390px;height:390px;background:#ffd60a;border-radius:40px;transform:rotate(-5deg)'></div><div style='right:135px;top:235px;font-size:220px'>__EMOJI__</div><h1 data-max='300' style='left:60px;top:265px;width:760px;color:#fff;'>__HEADLINE__</h1>",
     '#ffd60a', '#111', '#fff', 140),
    ('background:radial-gradient(#fff6 8px,transparent 9px) 0 0/64px 64px,#ff4fa3',
     "<div style='left:40px;top:240px;width:1200px;height:360px;background:#fff;border-radius:36px;box-shadow:0 16px 0 #7a1350'></div><div style='right:80px;top:110px;font-size:140px;transform:rotate(14deg)'>__EMOJI__</div><h1 data-max='260' style='left:105px;top:270px;width:1070px;color:#3b0a2a;text-align:center'>__HEADLINE__</h1>",
     '#3b0a2a', '#fff', '#fff', 140),
    ('background:repeating-radial-gradient(circle at 100% 100%,#0077b6 0 70px,#023e8a 70px 140px)',
     "<div style='right:70px;top:210px;font-size:250px'>__EMOJI__</div><h1 data-max='340' style='left:60px;top:250px;width:760px;color:#fff;text-shadow:5px 6px 0 #001233'>__HEADLINE__</h1>",
     '#90e0ef', '#03045e', '#fff', 140),
    ('background:#f1f1f1',
     "<div style='right:50px;top:175px;width:400px;height:400px;background:#6d28d9'></div><div style='right:90px;top:215px;width:400px;height:400px;border:10px solid #111'></div><div style='right:150px;top:270px;font-size:210px'>__EMOJI__</div><h1 data-max='340' style='left:60px;top:250px;width:700px;color:#111;'>__HEADLINE__</h1>",
     '#6d28d9', '#fff', '#111', 140),
    ('background:radial-gradient(circle at 80% 100%,#ffd000,#ff6a00 35%,#c1121f 65%,#370617)',
     "<div style='right:70px;top:190px;font-size:270px;transform:rotate(8deg)'>__EMOJI__</div><h1 data-max='340' style='left:60px;top:250px;width:750px;color:#fff;text-shadow:5px 6px 0 #370617'>__HEADLINE__</h1>",
     '#ffd000', '#370617', '#fff', 140),
    ('background:#0f172a',
     "<div style='left:40px;top:135px;width:1200px;height:230px;border-radius:32px;background:linear-gradient(90deg,#f857a6,#ff5858,#ffb347)'></div><div style='right:90px;top:145px;font-size:165px'>__EMOJI__</div><h1 data-max='220' style='left:60px;top:385px;width:1140px;color:#fff;'>__HEADLINE__</h1>",
     '#f857a6', '#fff', '#fff', 215),
    ('background:linear-gradient(135deg,#e0c3fc,#8ec5fc)',
     "<div style='right:70px;top:150px;width:390px;height:570px;background:#1e1248;border-radius:200px 200px 0 0'></div><div style='right:95px;top:175px;width:340px;height:545px;border:6px solid #ffe14d;border-radius:180px 180px 0 0'></div><div style='right:150px;top:270px;font-size:200px'>__EMOJI__</div><h1 data-max='340' style='left:60px;top:250px;width:720px;color:#1e1248;'>__HEADLINE__</h1>",
     '#1e1248', '#fff', '#1e1248', 140),
]
NEW_PAGE = """<!doctype html><html><head><meta charset="utf-8">
<link href="https://fonts.googleapis.com/css2?family=Anek+Tamil:wght@800&display=swap" rel="stylesheet">
<style>*{margin:0;padding:0;box-sizing:border-box}
body{width:1280px;height:720px;overflow:hidden;position:relative;color:#fff;font:800 30px 'Anek Tamil','Noto Sans Tamil','Noto Color Emoji',sans-serif}
div,h1{position:absolute}h1{font-size:104px;line-height:1.3}
h1 span{background:#c6ff3d;color:#111;padding:2px 16px;-webkit-box-decoration-break:clone}
.p{padding:8px 28px;border-radius:99px;white-space:nowrap}
.soc{position:static;display:flex;align-items:center;gap:14px;font-size:34px}.soc svg{width:40px;height:40px;fill:currentColor}
</style></head><body style="__BODY__">__CONTENT__</body></html>"""


def _social():
    return '<div class="soc">%s<span>/nexttamil</span></div>' % "".join(
        '<svg viewBox="0 0 24 24"><path d="%s"/></svg>' % p for p in ICONS)


TEMPLATE = """<!doctype html><html><head><meta charset="utf-8">
<link href="https://fonts.googleapis.com/css2?family=Anek+Tamil:wght@500;700;800&display=swap" rel="stylesheet">
<style>
*{margin:0;padding:0;box-sizing:border-box}
html,body{width:1280px;height:720px;overflow:hidden}
body{position:relative;color:#fff;font-family:'Anek Tamil','Noto Sans Tamil','Noto Color Emoji',sans-serif;background:#0d0a16}
.bg{position:absolute;inset:0;background:__BG__}
.wrap{position:absolute;inset:0;padding:44px 56px;display:flex;flex-direction:column}
.top{display:flex;justify-content:space-between;align-items:center}
.logo{height:110px;display:flex;align-items:center}
.logo img{height:104px;width:auto;max-width:440px;object-fit:contain;display:block;filter:__EDGE__}
.wm{font-size:44px;font-weight:800;background:linear-gradient(135deg,#ff2e63,#ff8a00);-webkit-background-clip:text;background-clip:text;color:transparent}
.chip{background:linear-gradient(135deg,__C1__,__C2__);font-weight:800;font-size:31px;padding:10px 28px;border-radius:999px;border:3px solid rgba(255,255,255,.4)}
.mid{flex:1;display:flex;align-items:center}
.txt{width:770px}
.bar{width:120px;height:11px;border-radius:11px;background:linear-gradient(90deg,__C1__,#ffd23f);margin-bottom:24px}
h1{font-size:__FS__px;line-height:1.3;font-weight:800;display:-webkit-box;-webkit-line-clamp:4;-webkit-box-orient:vertical;overflow:hidden}
.sticker{position:absolute;right:78px;top:178px;width:340px;height:340px;border-radius:__RAD__;background:linear-gradient(135deg,__C1__,__C2__);border:9px solid #fff;transform:rotate(__ROT__deg);display:flex;align-items:center;justify-content:center;font-size:190px;line-height:1}
.bot{display:flex;justify-content:space-between;align-items:center}
.btn{background:#ffd23f;color:#17101f;font-weight:800;font-size:30px;padding:14px 34px;border-radius:999px}
.soc{display:flex;align-items:center;gap:14px;font-size:34px;font-weight:800}
.soc svg{width:40px;height:40px;fill:currentColor}
</style></head><body>
<div class="bg"></div>
<div class="sticker">__EMOJI__</div>
<div class="wrap">
 <div class="top"><div class="logo">__LOGO__</div><div class="chip">__CAT__</div></div>
 <div class="mid"><div class="txt"><div class="bar"></div><h1 data-max="380">__HEADLINE__</h1></div></div>
 <div class="bot"><div class="btn">மேலும் அறிய கிளிக் செய்யவும் ▶</div>
  __SOCIAL__</div>
</div></body></html>"""


def _outline(im, height=330):
    """Sharpen-size the logo and add a smooth, solid white outline (no blur, no glow)."""
    from PIL import Image, ImageChops

    im = im.resize((max(1, round(im.width * height / im.height)), height), Image.LANCZOS)
    r = max(4, round(height * 0.028))
    big = Image.new("RGBA", (im.width + 2 * r, im.height + 2 * r), (255, 255, 255, 0))
    big.paste(im, (r, r))
    alpha = big.getchannel("A")
    mask = alpha.copy()
    for i in range(48):
        t = 2 * math.pi * i / 48
        moved = Image.new("L", big.size, 0)
        moved.paste(alpha, (round(r * math.cos(t)), round(r * math.sin(t))))
        mask = ImageChops.lighter(mask, moved)
    edge = Image.new("RGBA", big.size, (255, 255, 255, 0))
    edge.putalpha(mask)
    edge.alpha_composite(big)
    return edge


def _logo_src():
    """Logo as a data URI, with the empty space cut off and the white background made transparent."""
    with open(LOGO, "rb") as f:
        raw = f.read()
    try:
        from PIL import Image, ImageDraw

        im = Image.open(io.BytesIO(raw)).convert("RGBA")
        w, h = im.size
        edge = [(x, y) for x in range(w) for y in (0, h - 1)] + [(x, y) for y in range(h) for x in (0, w - 1)]
        for p in edge:
            r, g, b, a = im.getpixel(p)
            if a and min(r, g, b) > 230:
                ImageDraw.floodfill(im, p, (255, 255, 255, 0), thresh=40)
        box = im.getchannel("A").point(lambda a: 255 if a > 20 else 0).getbbox()
        if box:
            im = im.crop(box)
        im = _outline(im)
        buf = io.BytesIO()
        im.save(buf, "PNG")
        raw = buf.getvalue()
    except Exception as e:  # never stop a post because of the logo
        print("logo fix skipped:", e)
    return "data:image/png;base64," + base64.b64encode(raw).decode()


def _font_size(text):
    n = len(text)
    return 96 if n <= 20 else 84 if n <= 32 else 72 if n <= 46 else 62 if n <= 62 else 54


def build_html(cat_slug, headline, emoji, design=0):
    cat = config.CATS.get(cat_slug, config.CATS[config.DEFAULT_CAT])
    headline = (headline or "").strip()[:90] or config.SITE_NAME
    logo, logotext = '<span class="wm">NEXT தமிழ்</span>', "NEXT தமிழ்"
    if os.path.exists(LOGO):
        src = _logo_src()
        logo = '<img src="%s" alt="">' % src
        logotext = ('<img src="%s" alt="" style="height:88px;max-width:420px;object-fit:contain;display:block;'
                    'filter:%s">' % (src, EDGE))
    values = {"__C1__": cat["c1"], "__C2__": cat["c2"], "__FS__": str(_font_size(headline)), "__EDGE__": EDGE,
              "__LOGO__": logo, "__LOGOTEXT__": logotext, "__SOCIAL__": _social(),
              "__CAT__": html.escape("%s %s" % (cat["emoji"], cat["label"])),
              "__EMOJI__": html.escape((emoji or cat["emoji"]).strip()[:4]),
              "__HEADLINE__": html.escape(headline)}
    design %= len(THEMES) + len(NEW)
    if design < len(THEMES):
        bg, radius, tilt = THEMES[design]
        out = TEMPLATE.replace("__BG__", bg).replace("__RAD__", radius).replace("__ROT__", str(tilt))
    else:
        body, content, chip_bg, chip_fg, foot, hook_top = NEW[design - len(THEMES)]
        content += _HEAD % (chip_bg, chip_fg)  # after the shapes, so it stays on top
        if not any(word in headline for word in SAD):
            content += ("<div class=p style='left:60px;top:%dpx;background:#ff1744;font-size:42px;transform:rotate(-3deg);"
                        "box-shadow:6px 6px 0 #111'>%s</div>" % (hook_top, random.choice(HOOKS)))
        content += "<div style='left:60px;bottom:30px;color:%s'>__SOCIAL__</div>" % foot
        out = NEW_PAGE.replace("__BODY__", body).replace("__CONTENT__", content)
    for k, v in values.items():  # headline is last, so its text is never re-substituted
        out = out.replace(k, v)
    return out


# shrink a long headline until it fits its space
FIT = """() => { const h = document.querySelector('h1'); let s = parseFloat(getComputedStyle(h).fontSize);
h.style.display = 'block'; while (h.offsetHeight > +h.dataset.max && s > 40) h.style.fontSize = (s -= 2) + 'px'; }"""


class ImageMaker:
    """Keeps one headless browser open for all posts of the day."""

    def __enter__(self):
        from playwright.sync_api import sync_playwright
        self._pw = sync_playwright().start()
        self._browser = self._pw.chromium.launch(args=["--no-sandbox"])
        # same 1280x720 design, drawn at 3x = 3840x2160 (4K)
        self._page = self._browser.new_page(viewport={"width": 1280, "height": 720}, device_scale_factor=3)
        self._bag, self._last = [], None
        return self

    def __exit__(self, *a):
        try:
            self._browser.close()
            self._pw.stop()
        except Exception:
            pass

    def use_bag(self, bag):
        """Unused designs carried over from earlier runs."""
        self._bag = bag

    def _pick(self):
        """Random order; every design is used once before any repeats."""
        if not self._bag:
            # extend in place, so the list saved in the state file stays the same object
            self._bag.extend(random.sample(range(len(THEMES) + len(NEW)), len(THEMES) + len(NEW)))
            if self._bag[-1] == self._last:
                self._bag.reverse()
        self._last = self._bag.pop()
        return self._last

    def render(self, cat_slug, headline, emoji):
        self._page.set_content(build_html(cat_slug, headline, emoji, self._pick()), wait_until="load", timeout=60000)
        try:
            self._page.evaluate("document.fonts.ready.then(() => true)")
        except Exception:
            pass
        self._page.wait_for_timeout(400)
        self._page.evaluate(FIT)
        return self._page.screenshot(type="jpeg", quality=93)
