"""Rasi palan: daily (7:00 AM IST) and weekly (Sunday 10:00 AM IST), Gen Z style.
Run: python -m agent.rasipalan --kind daily|weekly [--dry]"""
import argparse
import datetime as dt
import base64
import html
import json
import math
import os
import random
import re
import sys

from . import config, content, imagegen, llm
from .wp import WP, WPError

CAT = "rasipalan"

RASI = [("♈", "மேஷம்"), ("♉", "ரிஷபம்"), ("♊", "மிதுனம்"), ("♋", "கடகம்"), ("♌", "சிம்மம்"), ("♍", "கன்னி"),
        ("♎", "துலாம்"), ("♏", "விருச்சிகம்"), ("♐", "தனுசு"), ("♑", "மகரம்"), ("♒", "கும்பம்"), ("♓", "மீனம்")]
DAYS = ["திங்கள்", "செவ்வாய்", "புதன்", "வியாழன்", "வெள்ளி", "சனி", "ஞாயிறு"]
FIELDS = [("love", "❤️ Love"), ("career", "💼 Study / Work"), ("money", "💸 Money"), ("tip", "✅ இன்றைய Tip")]
# (card background, border / heading colour)
CARD_COLORS = [("#fff1f2", "#e11d48"), ("#eff6ff", "#2563eb"), ("#f0fdf4", "#16a34a"),
               ("#fefce8", "#a16207"), ("#faf5ff", "#9333ea"), ("#fff7ed", "#ea580c")]

SYSTEM = ("You write a fun Tamil horoscope column for Gen Z readers, for entertainment only. "
          "Write every sentence in Tamil script, in youthful, casual spoken Tamil. "
          "Never write Tamil words in English letters (no Thanglish). "
          "At most one common English word per sentence (vibe, mood, scene, chill, crush, mass). "
          "Good: 'உங்க crush கிட்ட இருந்து surprise message வரலாம்.' "
          "Bad: 'Un crush kitta irunthu surprise message vara chance iruku.' "
          "No Hindi or other languages. Positive, playful, kind. "
          "Never predict illness, death, accidents, breakups, exam results or money gains for sure. "
          "No investment, betting, medical or remedy/pooja advice. Return JSON only.")


# one teasing disclaimer per day (rotates by date)
NOTES = [
    "Stars hint தான் குடுக்கும், exam எழுத வேண்டியது நீங்க தான் 😜",
    "ராசி சொல்லுச்சுன்னு crush-க்கு propose பண்ணிடாதீங்க பா 🙈",
    "Money luck-னு படிச்சதும் cart-ஐ checkout பண்ணாதீங்க 💸",
    "Boss திட்டினா 'என் ராசி அப்படி'னு சொல்லி தப்பிக்க முடியாது 😅",
    "Lucky colour போட்டாலும் alarm snooze பண்ணா late தான் ⏰",
    "Vibe score கம்மியா? Chill, இது mark sheet இல்ல 😎",
    "நல்லது சொன்னா screenshot, இல்லன்னா scroll. அவ்ளோ தான் 📱",
    "கிரகம் மேல பழி போடுறதுக்கு முன்னாடி phone charge பண்ணுங்க 🔋",
    "Love luck super-னாலும் 'seen'-ல விட்டா விட்டது தான் 👀",
    "ராசிபலன் படிச்சாச்சு, இப்போ படிக்க வேண்டியதையும் படிங்க 📚",
    "இன்னைக்கு லக் இருக்கோ இல்லையோ, helmet கண்டிப்பா இருக்கணும் 🛵",
    "Stars busy-ஆ இருந்தாலும் உங்க effort duty-ல இருக்கணும் 💪",
    "Friend ராசி நல்லா இருக்குன்னு treat கேளுங்க, guarantee இல்ல 🍕",
    "Lucky number-ஐ OTP-ல தேடாதீங்க, யாருக்கும் சொல்லவும் செய்யாதீங்க 🔐",
]
BASE_NOTE = "இந்தப் பலன்கள் பொதுவானவை மட்டுமே. முக்கிய முடிவுகளுக்கு இதை நம்ப வேண்டாம்."


# ---------- feature image: astrology background, a new look every day ----------
HOOKS = ["✨ உங்க ராசி என்ன சொல்லுது?", "🔮 இன்னைக்கு யாருக்கு லக்?", "🌙 Stars உங்க பத்தி பேசுது!",
         "😎 இன்னைக்கு உங்க vibe எப்படி?", "💘 Love scene என்ன சொல்லுது?", "💸 Money luck யாருக்கு?",
         "🚀 உங்க ராசி mass-ஆ இருக்கா?"]
# light pastel pairs (edge, centre)
PALETTES = [("#d9c8ff", "#faf7ff"), ("#bfe0ff", "#f5fbff"), ("#ffc9de", "#fff6fa"), ("#bdf0e2", "#f4fffb"),
            ("#ffd6b8", "#fff9f4"), ("#e5ccff", "#fdf8ff"), ("#ffe59a", "#fffdf2")]
GOLD = "#e08a00"


def _background(n):
    """SVG sky: stars + one of 4 motifs (zodiac wheel, crescent moon, planet, constellation)."""
    rnd = random.Random(n)
    out = ['<circle cx="%d" cy="%d" r="%.1f" fill="#8b5cf6" opacity="%.2f"/>'
           % (rnd.randrange(1280), rnd.randrange(720), rnd.uniform(.6, 2.6), rnd.uniform(.3, 1)) for _ in range(190)]
    motif = n % 4
    if motif == 0:                                   # zodiac wheel
        for r in (330, 250, 170):
            out.append('<circle cx="640" cy="360" r="%d" fill="none" stroke="%s" stroke-width="2" opacity=".35"/>' % (r, GOLD))
        for i, (sym, _) in enumerate(RASI):
            a = math.radians(i * 30 - 90)
            out.append('<text x="%.0f" y="%.0f" font-size="46" fill="%s" opacity=".7" text-anchor="middle">%s&#xFE0E;</text>'
                       % (640 + 590 * math.cos(a), 376 + 320 * math.sin(a), GOLD, sym))
    elif motif == 1:                                 # crescent moon
        out.append('<mask id="m"><rect width="1280" height="720" fill="#fff"/><circle cx="1130" cy="230" r="120" fill="#000"/></mask>'
                   '<circle cx="1070" cy="270" r="140" fill="%s" opacity=".9" mask="url(#m)"/>' % GOLD)
    elif motif == 2:                                 # ringed planet
        out.append('<circle cx="1080" cy="260" r="100" fill="%s" opacity=".85"/><ellipse cx="1080" cy="260" rx="180" ry="42" '
                   'fill="none" stroke="#8b5cf6" stroke-width="8" opacity=".7" transform="rotate(-18 1080 260)"/>' % GOLD)
    else:                                            # constellations
        for x0 in (60, 920):
            pts = [(x0 + rnd.randrange(300), 160 + rnd.randrange(400)) for _ in range(7)]
            out.append('<polyline points="%s" fill="none" stroke="%s" stroke-width="2" opacity=".55"/>'
                       % (" ".join("%d,%d" % p for p in pts), GOLD))
            out += ['<circle cx="%d" cy="%d" r="6" fill="%s"/>' % (x, y, GOLD) for x, y in pts]
    return '<svg width="1280" height="720" style="position:absolute;left:0;top:0">%s</svg>' % "".join(out)


STICKERS = ["💘", "💸", "🔥", "😎", "🎧", "🍀", "⚡", "🤩", "🛵", "📱", "🌈", "🚀"]
BLOBS = ["#ff7ac6", "#7ce7ff", "#ffe45c", "#b79cff", "#7dffb0", "#ffab76"]


def _fun(n):
    rnd = random.Random(n + 7)
    out = []
    for x, y, size in ((-120, -100, 460), (930, -130, 440), (-100, 470, 400), (940, 440, 480)):
        out.append('<div style="position:absolute;left:%dpx;top:%dpx;width:%dpx;height:%dpx;background:%s;opacity:.75;'
                   'border-radius:46%% 54%% 60%% 40%%/55%% 45%% 55%% 45%%"></div>' % (x, y, size, size, rnd.choice(BLOBS)))
    spots = ((95, 165), (175, 390), (1080, 140), (1010, 385), (1125, 560), (900, 590))
    for (x, y), icon in zip(spots, rnd.sample(STICKERS, len(spots))):
        out.append('<div style="position:absolute;left:%dpx;top:%dpx;width:104px;height:104px;background:#fff;border:4px solid #2a1548;'
                   'border-radius:28px;box-shadow:6px 6px 0 #2a1548;font-size:56px;line-height:96px;text-align:center;'
                   'transform:rotate(%ddeg)">%s</div>' % (x, y, rnd.randint(-16, 16), icon))
    return "".join(out)


ACCENTS = ["#6d28d9", "#1d4ed8", "#be185d", "#0f766e", "#c2410c", "#7e22ce", "#a16207"]


def _box(style, text):
    return '<div style="position:absolute;%s">%s</div>' % (style, text)


def _stickers(n, spots):
    rnd = random.Random(n + 7)
    return "".join(_box("left:%dpx;top:%dpx;width:100px;height:100px;background:#fff;border:4px solid #2a1548;border-radius:28px;"
                        "box-shadow:6px 6px 0 #2a1548;font-size:54px;line-height:92px;text-align:center;transform:rotate(%ddeg)"
                        % (x, y, rnd.randint(-14, 14)), icon) for (x, y), icon in zip(spots, rnd.sample(STICKERS, len(spots))))


def build_image_html(kind, day):
    n = day.toordinal()
    pale, centre = PALETTES[n % len(PALETTES)]
    ac = ACCENTS[n % len(ACCENTS)]
    logo = '<b>NEXT தமிழ்</b>'
    if os.path.exists(imagegen.LOGO):
        with open(imagegen.LOGO, "rb") as f:
            logo = '<img src="data:image/png;base64,%s" style="height:66px;display:block">' % base64.b64encode(f.read()).decode()
    first = "இன்றைய" if kind == "daily" else "வார"
    date = day.strftime("%d-%m-%Y")
    hook = ('<span style="background:%s;color:#fff;border-radius:99px;padding:6px 30px;font-size:38px;white-space:nowrap">%s</span>'
            % (ac, HOOKS[n % len(HOOKS)]))
    chip = ('<span style="background:#ffd76a;border:4px solid #2a1548;border-radius:14px;padding:4px 26px;font-size:40px;'
            'white-space:nowrap">%s</span>' % date)
    title = "font-size:%dpx;line-height:1.2;white-space:nowrap;"
    bg = "radial-gradient(circle at 50%% 45%%,%s,%s 80%%)" % (centre, pale)
    layout = n % 5
    if layout == 0:          # centred, colour blobs
        art = _background(n) + _fun(n)
        art += _box("left:0;width:1280px;top:130px;text-align:center", hook)
        art += _box("left:0;width:1280px;top:222px;text-align:center;text-shadow:5px 5px 0 #fff;" + title % 124,
                    first + "<br>ராசிபலன்")
        art += _box("left:0;width:1280px;top:560px;text-align:center", chip)
    elif layout == 1:        # left text, big crystal ball on the right
        art = _background(n)
        art += _box("left:760px;top:120px;width:450px;height:450px;border-radius:50%%;background:%s;border:14px solid #fff;"
                    "box-shadow:0 20px 50px #0003;font-size:250px;line-height:420px;text-align:center" % ac, "🔮")
        art += _box("left:60px;top:150px", hook)
        art += _box("left:60px;top:245px;color:%s;" % ac + title % 120, first + "<br>ராசிபலன்")
        art += _box("left:60px;top:550px", chip)
        art += _stickers(n, ((700, 90), (1130, 500), (720, 540)))
    elif layout == 2:        # white card in the middle, bold colour behind
        bg = ac
        art = _box("left:110px;top:135px;width:1060px;height:470px;background:#fff;border:6px solid #2a1548;border-radius:44px;"
                   "box-shadow:18px 18px 0 #2a1548;transform:rotate(-1.5deg)", "")
        art += _box("left:0;width:1280px;top:175px;text-align:center", hook)
        art += _box("left:0;width:1280px;top:265px;text-align:center;color:%s;" % ac + title % 108, first + "<br>ராசிபலன்")
        art += _box("left:0;width:1280px;top:575px;text-align:center", chip)
        art += _stickers(n, ((75, 250), (1110, 190), (1100, 500), (110, 480)))
    elif layout == 3:        # zodiac strip: all 12 signs as tiles
        art = "".join(_box("left:%dpx;top:%dpx;width:88px;height:88px;border-radius:22px;background:%s;color:#fff;"
                           "font-size:50px;line-height:84px;text-align:center" % (58 + i * 98, 500, ac), sym + "&#xFE0E;")
                      for i, (sym, _) in enumerate(RASI))
        art += _box("left:0;width:1280px;top:130px;text-align:center", hook)
        art += _box("left:0;width:1280px;top:235px;text-align:center;text-shadow:5px 5px 0 #fff;" + title % 112,
                    first + ' <span style="color:%s">ராசிபலன்</span>' % ac)
        art += _box("left:0;width:1280px;top:405px;text-align:center", chip)
    else:                    # slanted split: colour panel on the right
        art = _box("left:0;top:0;width:1280px;height:720px;background:%s;clip-path:polygon(68%% 0,100%% 0,100%% 100%%,56%% 100%%)" % ac, "")
        art += _box("left:880px;top:185px;width:300px;font-size:230px;text-align:center", "🌙")
        art += _box("left:55px;top:155px", hook)
        art += _box("left:55px;top:250px;" + title % 116, first + '<br><span style="color:%s">ராசிபலன்</span>' % ac)
        art += _box("left:55px;top:550px", chip)
        art += _stickers(n, ((800, 80), (1120, 480), (810, 500)))
    return """<!doctype html><meta charset="utf-8">
<link href="https://fonts.googleapis.com/css2?family=Baloo+Thambi+2:wght@800&display=swap" rel="stylesheet">
<style>*{margin:0;padding:0;box-sizing:border-box}
body{width:1280px;height:720px;overflow:hidden;position:relative;color:#2a1548;font-weight:800;background:%s;
font-family:'Baloo Thambi 2','Noto Sans Tamil',FreeSans,sans-serif,'Noto Color Emoji'}
.soc,.soc div{display:flex;align-items:center;gap:12px;font-size:28px}.soc svg{width:36px;height:36px;fill:#2a1548;flex:none}</style>
<body>%s
<div style="position:absolute;left:40px;top:30px;background:#fff;color:#c2185b;border-radius:18px;padding:6px 20px;font-size:38px">%s</div>
<div style="position:absolute;left:40px;bottom:22px;background:#fff;border-radius:99px;padding:6px 20px">%s</div></body>""" % (
        bg, art, logo, imagegen._social())


def build_prompt(kind, label):
    length = "one short punchy sentence (max 18 words)" if kind == "daily" else "two or three short sentences"
    period = "day" if kind == "daily" else "week"
    return ("Write the %s rasi palan for %s.\n"
            'Return {"intro": "2 catchy lines", "signs": [exactly 12 objects in this order: %s]}.\n'
            'Each object: {"vibe": "3-5 word mood title", "love": "", "career": "", "money": "", "tip": "", '
            '"score": number 1-10, "color": "lucky colour in Tamil", "number": lucky number 1-9}.\n'
            "love, career, money, tip: %s each. Every sign must read differently; do not repeat jokes or phrases. "
            "intro, vibe, love, career, money and tip must be in Tamil script, never in Thanglish. "
            "Talk about this %s only.") % (kind, label, ", ".join(n for _, n in RASI), length, period)


def clean(x):
    return html.escape(content.fix_text(str(x or "")).strip())


def valid(d):
    signs = d.get("signs") if isinstance(d, dict) else None
    if not isinstance(signs, list) or len(signs) != 12:
        return False
    need = ["vibe", "color", "number", "score"] + [k for k, _ in FIELDS]
    if not all(isinstance(s, dict) and all(str(s.get(k) or "").strip() for k in need) for s in signs):
        return False
    if not all(str(s["number"]).strip() in list("123456789") for s in signs):
        return False
    return not content.find_bad_tokens(json.dumps(d, ensure_ascii=False).replace('"', " "))


def tamil_enough(d):
    """Reject Thanglish drafts: English letters must stay a small part of the text."""
    parts = [str(d.get("intro") or "")]
    parts += [str(s[k]) for s in d["signs"] for k in ("vibe", "love", "career", "money", "tip")]
    text = " ".join(parts)
    latin = len(re.findall(r"[A-Za-z]", text))
    tamil = len(re.findall(r"[\u0B80-\u0BFF]", text))
    return tamil > 0 and latin <= 0.2 * (latin + tamil)


def generate(kind, label):
    for _ in range(3):
        d = llm.generate_json(SYSTEM, build_prompt(kind, label), temperature=0.95)
        if valid(d) and tamil_enough(d):
            return d
        print("   draft rejected (missing signs, wrong words or Thanglish), trying again")
    raise SystemExit("Could not get a clean rasi palan from Gemini")


def build_body(kind, d, day):
    out = ["<p>%s</p>" % clean(d.get("intro"))]
    out.append("<p>%s</p>" % " | ".join('<a href="#r%d">%s %s</a>' % (i, e, n) for i, (e, n) in enumerate(RASI, 1)))
    for i, ((emoji, name), s) in enumerate(zip(RASI, d["signs"]), 1):
        bg, line = CARD_COLORS[(i - 1) % len(CARD_COLORS)]
        out.append('<div style="background-color:%s;border-left:8px solid %s;border-radius:14px;'
                   'padding:18px 20px;margin:0 0 28px 0">' % (bg, line))
        out.append('<h2 id="r%d" style="color:%s;margin-top:0">%s %s</h2>' % (i, line, emoji, name))
        out.append('<p style="color:#1f2937"><strong>%s</strong></p>' % clean(s["vibe"]))
        for key, title in FIELDS:
            if key == "tip" and kind == "weekly":
                title = "✅ இந்த வார Tip"
            out.append('<p style="color:#1f2937"><strong>%s:</strong> %s</p>' % (title, clean(s[key])))
        out.append('<p style="color:#1f2937"><strong>⚡ Vibe score:</strong> %s/10 | 🎨 %s | 🔢 %s</p>'
                   % (clean(s["score"]), clean(s["color"]), clean(s["number"])))
        out.append("</div>")
    out.append("<p><em>%s<br>%s</em></p>" % (NOTES[day.toordinal() % len(NOTES)], BASE_NOTE))
    return "\n".join(out)


def plan(kind, now):
    today = now.date()
    if kind == "daily":
        day = today + dt.timedelta(days=1) if now.hour >= 20 else today
        when = dt.datetime.combine(day, dt.time(7, 0), tzinfo=config.IST)
        label = "%s (%s)" % (day.strftime("%d-%m-%Y"), DAYS[day.weekday()])
        title = "இன்றைய ராசிபலன் %s: உங்க vibe என்ன? 🔮" % label
        slug = "today-rasi-palan-%s" % day.isoformat()
    else:
        day = today + dt.timedelta(days=(6 - today.weekday()) % 7)      # this or next Sunday
        when = dt.datetime.combine(day, dt.time(10, 0), tzinfo=config.IST)
        label = "%s - %s" % (day.strftime("%d-%m-%Y"), (day + dt.timedelta(days=6)).strftime("%d-%m-%Y"))
        title = "வார ராசிபலன் %s: இந்த வாரம் உங்க scene என்ன? ✨" % label
        slug = "weekly-rasi-palan-%s" % day.isoformat()
    return when, label, title, slug


def category_id(wp):
    found = wp._req("GET", "/categories", params={"slug": CAT}).json()
    if found:
        return found[0]["id"]
    try:
        return wp._req("POST", "/categories", json={"name": "ராசிபலன்", "slug": CAT}).json()["id"]
    except WPError as e:
        print("   could not create category, using Trending:", e)
        return wp.cat_id(config.DEFAULT_CAT)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--kind", choices=["daily", "weekly"], required=True)
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()
    now = dt.datetime.now(config.IST)
    when, label, title, slug = plan(a.kind, now)

    wp = None
    if not a.dry:
        wp = WP(config.SITE_URL, os.environ["WP_USER"], os.environ["WP_APP_PASSWORD"])
        old = wp._req("GET", "/posts", params={"slug": slug, "status": "publish,future,draft,pending,private"}).json()
        if old:
            print("Already created:", old[0].get("link"))
            return 0

    data = generate(a.kind, label)
    body = build_body(a.kind, data, when.date())
    img = None
    try:
        with_maker = imagegen.ImageMaker().__enter__()
        try:
            page = with_maker._page
            page.set_content(build_image_html(a.kind, when.date()), wait_until="load", timeout=60000)
            page.evaluate("document.fonts.ready.then(() => true)")
            img = page.screenshot(type="jpeg", quality=90)
        finally:
            with_maker.__exit__()
    except Exception as e:
        print("   image failed:", e)

    if a.dry:
        os.makedirs("out", exist_ok=True)
        with open("out/%s.html" % slug, "w", encoding="utf-8") as f:
            f.write("<!doctype html><meta charset=utf-8><h1>%s</h1>%s" % (title, body))
        if img:
            with open("out/%s.jpg" % slug, "wb") as f:
                f.write(img)
        print("Preview saved:", slug)
        return 0

    name = "இன்றைய ராசிபலன்" if a.kind == "daily" else "வார ராசிபலன்"
    desc = "%s %s: மேஷம் முதல் மீனம் வரை 12 ராசிகளுக்கும் love, career, money, lucky colour & number எளிய தமிழில்." % (name, label)
    payload = {"title": title, "slug": slug, "content": body, "excerpt": desc,
               "categories": [category_id(wp)], "tags": wp.tag_ids([name, "ராசிபலன்", "rasi palan"]),
               "meta": {"nx_focus_keyword": name, "nx_meta_description": desc,
                        "rank_math_focus_keyword": name, "rank_math_description": desc}}
    if img:
        payload["featured_media"] = wp.upload(img, "%s.jpg" % slug, title, title)
    if os.environ.get("RASI_MODE", "").strip().lower() == "draft":
        payload["status"] = "draft"
    elif when > now:
        payload["status"] = "future"
        payload["date_gmt"] = when.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S")
    else:
        payload["status"] = "publish"
    r = wp.create_post(payload)
    print("%s: %s" % (r.get("status"), r.get("link")))
    return 0


if __name__ == "__main__":
    sys.exit(main())
