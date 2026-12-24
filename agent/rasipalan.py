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
import sys

from . import config, content, imagegen, llm
from .wp import WP, WPError

CAT = "rasipalan"

RASI = [("♈", "மேஷம்"), ("♉", "ரிஷபம்"), ("♊", "மிதுனம்"), ("♋", "கடகம்"), ("♌", "சிம்மம்"), ("♍", "கன்னி"),
        ("♎", "துலாம்"), ("♏", "விருச்சிகம்"), ("♐", "தனுசு"), ("♑", "மகரம்"), ("♒", "கும்பம்"), ("♓", "மீனம்")]
DAYS = ["திங்கள்", "செவ்வாய்", "புதன்", "வியாழன்", "வெள்ளி", "சனி", "ஞாயிறு"]
FIELDS = [("love", "❤️ Love"), ("career", "💼 Study / Work"), ("money", "💸 Money"), ("tip", "✅ இன்றைய Tip")]

SYSTEM = ("You write a fun Tamil horoscope column for Gen Z readers, for entertainment only. "
          "Write in Tamil script with everyday spoken-style words and a few common English words in English letters "
          "(vibe, mood, scene, chill, crush). No Hindi or other languages. Positive, playful, kind. "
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
PALETTES = [("#0b0630", "#4c1d95"), ("#020617", "#1e40af"), ("#1a0326", "#9d174d"), ("#02201f", "#0f766e"),
            ("#1c0a00", "#9a3412"), ("#12002b", "#6d28d9"), ("#190016", "#be185d")]
GOLD = "#ffd76a"


def _background(n):
    """SVG sky: stars + one of 4 motifs (zodiac wheel, crescent moon, planet, constellation)."""
    rnd = random.Random(n)
    out = ['<circle cx="%d" cy="%d" r="%.1f" fill="#fff" opacity="%.2f"/>'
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
                   'fill="none" stroke="#fff" stroke-width="8" opacity=".7" transform="rotate(-18 1080 260)"/>' % GOLD)
    else:                                            # constellations
        for x0 in (60, 920):
            pts = [(x0 + rnd.randrange(300), 160 + rnd.randrange(400)) for _ in range(7)]
            out.append('<polyline points="%s" fill="none" stroke="%s" stroke-width="2" opacity=".55"/>'
                       % (" ".join("%d,%d" % p for p in pts), GOLD))
            out += ['<circle cx="%d" cy="%d" r="6" fill="%s"/>' % (x, y, GOLD) for x, y in pts]
    return '<svg width="1280" height="720" style="position:absolute;left:0;top:0">%s</svg>' % "".join(out)


def build_image_html(kind, day):
    n = day.toordinal()
    c1, c2 = PALETTES[n % len(PALETTES)]
    logo = '<b>NEXT தமிழ்</b>'
    if os.path.exists(imagegen.LOGO):
        with open(imagegen.LOGO, "rb") as f:
            logo = '<img src="data:image/png;base64,%s" style="height:66px;display:block">' % base64.b64encode(f.read()).decode()
    big = "இன்றைய<br>ராசிபலன்" if kind == "daily" else "வார<br>ராசிபலன்"
    return """<!doctype html><meta charset="utf-8"><style>*{margin:0;padding:0;box-sizing:border-box}
body{width:1280px;height:720px;overflow:hidden;position:relative;color:#fff;font-weight:800;
background:radial-gradient(circle at 50%% 45%%,%s,%s 80%%);font-family:'Noto Sans Tamil',FreeSans,sans-serif,'Noto Color Emoji'}
.c{position:absolute;left:0;width:1280px;text-align:center}
.soc,.soc div{display:flex;flex-direction:row;align-items:center;gap:12px;fill:#fff;color:#fff;font-size:30px}.soc svg{width:38px;height:38px;fill:#fff;flex:none}</style><body>%s
<div style="position:absolute;left:44px;top:34px;background:#fff;color:#c2185b;border-radius:18px;padding:8px 20px;font-size:38px">%s</div>
<div class=c style="top:128px"><span style="background:#ff1744;border-radius:99px;padding:8px 34px;font-size:40px;box-shadow:0 8px 24px #0006">%s</span></div>
<div class=c style="top:228px;font-size:112px;line-height:1.35;text-shadow:6px 6px 0 #0009">%s</div>
<div class=c style="top:555px"><span style="background:%s;color:#17101f;border-radius:14px;padding:6px 30px;font-size:42px">%s</span></div>
<div class=soc style="position:absolute;left:44px;bottom:24px">%s</div></body>""" % (
        c2, c1, _background(n), logo, HOOKS[n % len(HOOKS)], big, GOLD, day.strftime("%d-%m-%Y"), imagegen._social())


def build_prompt(kind, label):
    length = "one short punchy sentence (max 18 words)" if kind == "daily" else "two or three short sentences"
    period = "day" if kind == "daily" else "week"
    return ("Write the %s rasi palan for %s.\n"
            'Return {"intro": "2 catchy lines", "signs": [exactly 12 objects in this order: %s]}.\n'
            'Each object: {"vibe": "3-5 word mood title", "love": "", "career": "", "money": "", "tip": "", '
            '"score": number 1-10, "color": "lucky colour in Tamil", "number": lucky number 1-9}.\n'
            "love, career, money, tip: %s each. Every sign must read differently; do not repeat jokes or phrases. "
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
    return not content.find_bad_tokens(json.dumps(d, ensure_ascii=False).replace('"', " "))


def generate(kind, label):
    for _ in range(3):
        d = llm.generate_json(SYSTEM, build_prompt(kind, label), temperature=0.95)
        if valid(d):
            return d
        print("   draft rejected (missing signs or wrong words), trying again")
    raise SystemExit("Could not get a clean rasi palan from Gemini")


def build_body(kind, d, day):
    out = ["<p>%s</p>" % clean(d.get("intro"))]
    out.append("<p>%s</p>" % " | ".join('<a href="#r%d">%s %s</a>' % (i, e, n) for i, (e, n) in enumerate(RASI, 1)))
    for i, ((emoji, name), s) in enumerate(zip(RASI, d["signs"]), 1):
        out.append('<h2 id="r%d">%s %s: %s</h2>' % (i, emoji, name, clean(s["vibe"])))
        for key, title in FIELDS:
            if key == "tip" and kind == "weekly":
                title = "✅ இந்த வார Tip"
            out.append("<p><strong>%s:</strong> %s</p>" % (title, clean(s[key])))
        out.append("<p><strong>⚡ Vibe score:</strong> %s/10 | 🎨 %s | 🔢 %s</p>"
                   % (clean(s["score"]), clean(s["color"]), clean(s["number"])))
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
