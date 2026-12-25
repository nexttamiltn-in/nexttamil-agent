"""Pongal 2027 column: one extra post a day, from fresh Tamil news headlines, until END_DATE."""
import datetime as dt
import os

from . import config, prompts, sources

END_DATE = dt.date(2027, 1, 17)          # after this date the column switches itself off
PUBLISH_TIME = "10:00"                   # IST

TOPICS = [
    "பொங்கல் பரிசு தொகுப்பு",
    "பொங்கல் சிறப்பு பேருந்துகள்",
    "பொங்கல் சிறப்பு ரயில் முன்பதிவு",
    "பொங்கல் விடுமுறை அறிவிப்பு",
    "ஜல்லிக்கட்டு 2027 அறிவிப்பு",
]

prompts.FIXED_COLUMNS["PONGAL"] = {
    "key": "PONGAL",
    "label": "PONGAL - Pongal 2027 updates",
    "category": "Trending",
    "when": "daily until Pongal 2027",
    "min_words": 180,
    "brief": (
        "Pongal 2027 update for Tamil Nadu readers. Cover ONLY the one topic in VERIFIED DATA. "
        "VERIFIED DATA is a set of recent news headlines, NOT an official notice: write 'செய்திகளின்படி' "
        "and tell readers to check the official announcement. "
        "Never guess dates, amounts, bus or train counts. If the headlines are about an older year, "
        "or do not contain a useful new fact, return {\"skip\": true}. "
        "Keep the title within 48 characters."
    ),
}

MODE = config.FX("PONGAL")


def register():
    """Add the daily Pongal slot to the plan (ENABLE_PONGAL=false switches it off)."""
    off = os.environ.get("ENABLE_PONGAL", "true").strip().lower() in ("false", "0", "no", "off")
    today = dt.datetime.now(config.IST).date()
    if off or today > END_DATE or any(s["id"] == "pongal-daily" for s in config.SLOTS):
        return
    config.SLOTS.append(config.S("pongal-daily", "trending", PUBLISH_TIME, [MODE], MODE,
                                 fixed_time=PUBLISH_TIME))
    config.OFFICIAL_MODES.add(MODE["id"])          # adds the "check the official website" note


def make(slot, mode, state, today, write):
    """Try today's topic first, then the others. `write` is main.write()."""
    if today > END_DATE:
        raise sources.NotReady("Pongal column has ended")
    start = today.toordinal() % len(TOPICS)
    seen = set(state["seen"])
    for topic in TOPICS[start:] + TOPICS[:start]:
        try:
            items = sources.google_news(topic, "ta", when="3d")
        except Exception as e:
            print("   pongal source failed:", e)
            continue
        items = [i for i in items
                 if i["id"] not in seen
                 and not sources.blocked(i["title"])
                 and ("பொங்கல்" in i["title"] or "ஜல்லிக்கட்டு" in i["title"])]
        for item in items[:2]:
            data = write(slot, mode, item, None, state, today,
                         vdata="TOPIC: %s\n%s" % (topic, prompts._fmt_item(item)))
            if data:
                return mode, item, None, data
            state["seen"].append(item["id"])
    raise sources.NotReady("no fresh Pongal news")


register()
