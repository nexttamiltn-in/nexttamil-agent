"""Topic signals: Google Trends India + Google News RSS headlines. We never copy article text.
Also: verified Chennai gold/silver rate (jewellers' associations + GoodReturns cross-check)."""
import datetime as dt
import hashlib
import html
import os
import re
import time
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
from urllib.parse import quote

import requests

from . import config

UA = {"User-Agent": "Mozilla/5.0 (compatible; NextTamilBot/1.0; +https://nexttamil.in)"}
BROWSER_UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
                            "Chrome/124.0 Safari/537.36", "Accept-Language": "en-IN,en;q=0.9"}


class NotReady(Exception):
    """Today's verified data is not published / not confirmed yet. Not an error: the next cron run tries again."""


def _get(url, tries=3, headers=None):
    last = None
    for i in range(tries):
        try:
            r = requests.get(url, headers=headers or UA, timeout=25)
            r.raise_for_status()
            return r.content
        except Exception as e:  # noqa
            last = e
            time.sleep(2 * (i + 1))
    raise last


def _clean(t):
    t = re.sub(r"<[^>]+>", " ", html.unescape(t or ""))
    return re.sub(r"\s+", " ", t).strip()


def uid(*parts):
    return hashlib.sha1("|".join(parts).encode("utf-8")).hexdigest()[:16]


def blocked(text):
    low = (text or "").lower()
    return any(w in low for w in config.BLOCK_WORDS)


def is_fresh(published, when="2d"):
    """True only if the RSS pubDate exists and is inside the `when` window (plus 6 hours)."""
    try:
        t = parsedate_to_datetime(published)
        if t.tzinfo is None:
            t = t.replace(tzinfo=dt.timezone.utc)
        age = dt.datetime.now(dt.timezone.utc) - t
    except (TypeError, ValueError):
        return False
    return dt.timedelta(hours=-6) <= age <= dt.timedelta(days=int(when.rstrip("d")), hours=6)


def google_news(query, lang="en", limit=12, when="2d"):
    if lang == "ta":
        params = "hl=ta&gl=IN&ceid=IN:ta"
    elif lang == "world":                      # global (US edition) results for world-level stories
        params = "hl=en-US&gl=US&ceid=US:en"
    else:
        params = "hl=en-IN&gl=IN&ceid=IN:en"
    url = "https://news.google.com/rss/search?q=%s&%s" % (quote("%s when:%s" % (query, when)), params)
    root = ET.fromstring(_get(url))
    items = []
    for it in root.iter("item"):
        if not is_fresh(it.findtext("pubDate"), when):
            continue
        raw_title = _clean(it.findtext("title"))
        src_el = it.find("source")
        source = (src_el.text or "").strip() if src_el is not None else ""
        title = raw_title
        if source and title.endswith(" - " + source):
            title = title[: -(len(source) + 3)]
        desc_html = html.unescape(it.findtext("description") or "")
        related = []
        for m in re.finditer(r"<a [^>]*>(.*?)</a>(?:&nbsp;|\s)*<font[^>]*>(.*?)</font>", desc_html, re.S):
            rt, rs = _clean(m.group(1)), _clean(m.group(2))
            if rt and rt != title:
                related.append({"title": rt, "source": rs})
        items.append({"id": uid(title), "title": title, "link": it.findtext("link") or "", "source": source,
                      "published": it.findtext("pubDate") or "", "related": related[:6], "snippet": ""})
        if len(items) >= limit:
            break
    return items


def google_trends_india(limit=20):
    root = ET.fromstring(_get("https://trends.google.com/trending/rss?geo=IN"))
    out = []
    for it in root.iter("item"):
        title = _clean(it.findtext("title"))
        published = it.findtext("pubDate") or ""
        if not is_fresh(published):
            continue
        traffic, related = "", []
        for ch in list(it):
            name = ch.tag.split("}")[-1]
            if name == "approx_traffic":
                traffic = (ch.text or "").strip()
            elif name == "news_item":
                d = {g.tag.split("}")[-1]: _clean(g.text or "") for g in ch}
                related.append({"title": d.get("news_item_title", ""), "snippet": d.get("news_item_snippet", ""),
                                "source": d.get("news_item_source", ""), "link": d.get("news_item_url", "")})
        out.append({"id": uid(title), "title": title, "traffic": traffic, "related": related[:4], "published": published,
                    "link": related[0]["link"] if related else "", "source": related[0]["source"] if related else "",
                    "snippet": ""})
        if len(out) >= limit:
            break
    return out


# ---- Cineulagam (used with their permission: news text only, never their photos) ----
CU_LIST = "https://cineulagam.com/latest"
CU_GALLERY = ("புகைப்பட", "போட்டோ", "ஸ்டில்", "photos", "photoshoot", "stills")     # nothing to say without the photos


def cineulagam_list(days=2):
    """Newest articles first. The number at the end of each link is its publish time."""
    page = _get(CU_LIST, headers=BROWSER_UA).decode("utf-8", "ignore")
    found = {}
    for m in re.finditer(r'<a[^>]+href="((?:https://cineulagam\.com)?/article/[a-z0-9-]+-(\d{10}))[^"]*"[^>]*>(.*?)</a>', page, re.S):
        link, stamp, title = m.group(1), int(m.group(2)), _clean(m.group(3))
        if link.startswith("/"):
            link = "https://cineulagam.com" + link
        if not title or time.time() - stamp > days * 86400 or any(w in title.lower() for w in CU_GALLERY):
            continue
        found[link] = {"id": uid(link), "title": title, "link": link, "source": "Cineulagam",
                       "published": time.strftime("%d %b %Y", time.gmtime(stamp)), "stamp": stamp, "related": [], "snippet": ""}
    return sorted(found.values(), key=lambda i: -i["stamp"])


def cineulagam_text(item):
    """Add the article's paragraphs (facts for the writer and the gate). Images and links are dropped."""
    page = _get(item["link"], headers=BROWSER_UA).decode("utf-8", "ignore")
    page = re.sub(r"(?is)<(script|style|noscript|figure|nav|footer|header)\b.*?</\1>", " ", page)
    paras = [_clean(p) for p in re.findall(r"(?is)<p\b[^>]*>(.*?)</p>", page)]
    text = " ".join(p for p in paras if len(p) > 60)[:2500]
    if len(text) < 200:
        return False
    item["related"] = [{"title": item["title"], "snippet": text, "source": "Cineulagam"}]
    return True


def candidates(mode, seen, want=3):
    """Return up to `want` unseen, safe items for a news/trends mode."""
    if mode.get("feed") == "cineulagam":
        items = cineulagam_list()
    elif mode["kind"] == "trends":
        try:
            items = google_trends_india()
        except Exception:
            items = google_news("trending India", "en")
        items = [i for i in items if i["related"]] + [i for i in items if not i["related"]]
    else:
        items = google_news(mode["query"], mode.get("lang", "en"), when=mode.get("when", "2d"))
    out, titles = [], []
    if mode.get("cinema"):        # cinema: only sexual-crime / porn headlines are skipped
        hard = ("rape", "molest", "porn", "பாலியல்", "வன்கொடுமை")
        blocked_ = lambda t: any(w in (t or "").lower() for w in hard)
    else:
        blocked_ = blocked
    for i in items:
        if i["id"] in seen or blocked_(i["title"]) or len(i["title"]) < 12:
            continue
        if any(blocked_(r.get("title", "")) for r in i.get("related", [])[:2]):
            continue
        key = re.sub(r"\W+", "", i["title"].lower())[:30]
        if key in titles:
            continue
        titles.append(key)
        if mode.get("feed") == "cineulagam":
            try:
                if not cineulagam_text(i):
                    continue
            except Exception as e:
                print("   article not readable:", e)
                continue
        out.append(i)
        if len(out) >= want:
            break
    return out


# =====================================================================================
# CHENNAI GOLD + SILVER RATE  (daily priority post)
#   1. CWJA  (Chennai Wholesale Jewellers Association) - has an "Update Time" stamp -> proves the NEW rate is out
#   2. MJDTA (Madras Jewellers & Diamond Traders' Association) - must show the SAME 22K and silver rate
#   3. GoodReturns Chennai - cross-check (its own methodology, so a small difference is normal)
# Anything that disagrees -> NotReady (nothing is posted; the next cron run tries again).
# =====================================================================================
GOLD_URLS = {
    "cwja": "https://cwja.org.in/",
    "mjdta": "https://thejewellersassociation.org/index.php",
    "gr": "https://www.goodreturns.in/gold-rates/chennai.html",
}
GR_TOLERANCE = float(os.environ.get("GOLD_GR_TOLERANCE") or 0.015)      # 1.5 %
GR_STRICT = (os.environ.get("GOLD_STRICT_GR") or "false").strip().lower() in ("1", "true", "yes", "on")
_NUM = r"(\d[\d,]*(?:\.\d+)?)"


def _plain(url):
    raw = _get(url, tries=3, headers=BROWSER_UA).decode("utf-8", "ignore")
    raw = re.sub(r"(?is)<(script|style|noscript)\b.*?</\1>", " ", raw)
    return _clean(raw)


def _num(s):
    return float(s.replace(",", ""))


def _in(v, lo, hi):
    return v if (v is not None and lo <= v <= hi) else None


def _assoc_parse(text):
    """CWJA / MJDTA both show: '1 Gm Gold 22Kt', '1 Gm Gold 18Kt', '1 Gm Silver'."""
    def grab(pat):
        m = re.search(pat, text, re.I)
        return _num(m.group(1)) if m else None
    return {"p22": _in(grab(r"1\s*Gm\s*Gold\s*22\s*Kt[^\d]{0,15}" + _NUM), 3000, 80000),
            "p18": _in(grab(r"1\s*Gm\s*Gold\s*18\s*Kt[^\d]{0,15}" + _NUM), 2500, 70000),
            "silver": _in(grab(r"1\s*Gm\s*Silver[^\d]{0,15}" + _NUM), 20, 2000)}


def _cwja_stamp(text):
    m = re.search(r"Update Time\s*:?\s*(\d{2})-(\d{2})-(\d{4})\s+(\d{1,2}):(\d{2}):(\d{2})\s*([ap]m)", text, re.I)
    if not m:
        return None
    d, mo, y, hh, mm, ss, ap = m.groups()
    hh = int(hh) % 12 + (12 if ap.lower() == "pm" else 0)
    return dt.datetime(int(y), int(mo), int(d), hh, int(mm), int(ss))


def _gr_parse(text):
    out = {}
    m = re.search(r"Today Gold Price Per Gram in Chennai.*?(?<![\d,])1[\s|]*₹\s*" + _NUM + r"[^₹]{0,30}₹\s*" + _NUM +
                  r"[^₹]{0,30}₹\s*" + _NUM, text, re.S)
    if m:
        out["p24"], out["p22"], out["p18"] = (_num(m.group(i)) for i in (1, 2, 3))
    h = re.search(r"Last 10 Days.*?([A-Z][a-z]{2})\w*\s+(\d{1,2}),\s*(\d{4})", text, re.S)
    if h:
        try:
            out["date"] = dt.datetime.strptime("%s %s %s" % (h.group(1), h.group(2), h.group(3)), "%b %d %Y").date()
        except ValueError:
            pass
    return out


def inr(n):
    """Indian digit grouping: 117250 -> 1,17,250"""
    s = str(int(round(n)))
    if len(s) <= 3:
        return s
    head, tail = s[:-3], s[-3:]
    head = re.sub(r"(\d)(?=(\d\d)+$)", r"\1,", head)
    return head + "," + tail


def _delta(now, before):
    if before is None:
        return ""
    d = round(now - before)
    if d == 0:
        return " (no change from yesterday, yesterday Rs %s)" % inr(before)
    return " (%s by Rs %s from yesterday, yesterday Rs %s)" % ("UP" if d > 0 else "DOWN", inr(abs(d)), inr(before))


def gold_chennai(today, last=None):
    """Return {"text": VERIFIED DATA, "meta": {...}, "notes": [...]} or raise NotReady(reason)."""
    notes = []
    # ---- 1. CWJA: must be stamped today ----
    try:
        cw_text = _plain(GOLD_URLS["cwja"])
    except Exception as e:
        raise NotReady("CWJA page not reachable: %s" % str(e)[:100])
    cw = _assoc_parse(cw_text)
    stamp = _cwja_stamp(cw_text)
    if not cw["p22"] or not cw["silver"]:
        raise NotReady("could not read the CWJA 22K / silver rate (page layout changed?)")
    if not stamp:
        raise NotReady("CWJA 'Update Time' not found")
    if stamp.date() != today:
        raise NotReady("CWJA still shows the rate of %s (waiting for today's update)" % stamp.date())
    p22, p18, silver = cw["p22"], cw["p18"], cw["silver"]
    confirmed = ["CWJA %s" % stamp.strftime("%d-%m-%Y %H:%M")]

    # ---- 2. MJDTA: same 22K and silver ----
    try:
        mj = _assoc_parse(_plain(GOLD_URLS["mjdta"]))
        if mj["p22"] and mj["silver"]:
            if abs(mj["p22"] - p22) > 0.5 or abs(mj["silver"] - silver) > 0.5:
                raise NotReady("MISMATCH: CWJA 22K %s / silver %s but MJDTA 22K %s / silver %s" %
                               (inr(p22), inr(silver), inr(mj["p22"]), inr(mj["silver"])))
            confirmed.append("MJDTA")
            p18 = p18 or mj["p18"]
        else:
            notes.append("MJDTA values not readable")
    except NotReady:
        raise
    except Exception as e:
        notes.append("MJDTA not reachable: %s" % str(e)[:80])

    # ---- 3. GoodReturns: cross-check (+ 24K when it is fresh) ----
    p24 = None
    try:
        gr = _gr_parse(_plain(GOLD_URLS["gr"]))
        if gr.get("p22") and gr.get("date") == today:
            diff = abs(gr["p22"] - p22) / p22
            if diff > GR_TOLERANCE:
                raise NotReady("MISMATCH: associations 22K %s but GoodReturns 22K %s (%.1f%% apart)" %
                               (inr(p22), inr(gr["p22"]), diff * 100))
            confirmed.append("GoodReturns")
            p24 = gr.get("p24")
        else:
            notes.append("GoodReturns not updated for today yet (shows %s)" % gr.get("date"))
            if GR_STRICT:
                raise NotReady("GOLD_STRICT_GR is on and GoodReturns has not updated for today yet")
    except NotReady:
        raise
    except Exception as e:
        notes.append("GoodReturns not reachable: %s" % str(e)[:80])
        if GR_STRICT:
            raise NotReady("GOLD_STRICT_GR is on and GoodReturns is not reachable")

    if len(confirmed) < 2:
        raise NotReady("only one source confirmed the rate (%s) - need at least two" % ", ".join(confirmed))

    # ---- sanity vs the last post ----
    prev22 = prev_silver = None
    if last and last.get("p22"):
        if abs(p22 - last["p22"]) / last["p22"] > 0.08:
            raise NotReady("22K moved more than 8%% since the last post (%s -> %s): check manually" %
                           (inr(last["p22"]), inr(p22)))
        if last.get("date") == (today - dt.timedelta(days=1)).isoformat():
            prev22, prev_silver = last["p22"], last.get("silver")

    lines = ["CITY: Chennai", "DATE: %s" % today.strftime("%d %B %Y"),
             "SOURCE: Chennai jewellers' association board rates (CWJA and MJDTA), cross-checked: %s" % ", ".join(confirmed),
             "RATE TIME: %s IST" % stamp.strftime("%d-%m-%Y %I:%M %p"),
             "22 CARAT GOLD:",
             "- 1 gram: Rs %s%s" % (inr(p22), _delta(p22, prev22)),
             "- 8 gram (1 sovereign / pavan): Rs %s (calculated = 8 x 1 gram)" % inr(p22 * 8),
             "- 10 gram: Rs %s (calculated = 10 x 1 gram)" % inr(p22 * 10)]
    if p18:
        lines += ["18 CARAT GOLD:", "- 1 gram: Rs %s" % inr(p18)]
    if p24:
        lines += ["24 CARAT GOLD (GoodReturns Chennai):", "- 1 gram: Rs %s" % inr(p24)]
    lines += ["SILVER:", "- 1 gram: Rs %s%s" % (inr(silver), _delta(silver, prev_silver)),
              "- 1 kg: Rs %s (calculated = 1000 x 1 gram)" % inr(silver * 1000)]
    return {"text": "\n".join(lines), "notes": notes,
            "meta": {"date": today.isoformat(), "p22": p22, "silver": silver}}


# =====================================================================================
# OTT WEEKLY: headlines of the last 7 days (titles / platforms / dates as reported by news sites)
# =====================================================================================
def ott_headlines(want=28):
    queries = [("Tamil movie OTT release this week", "en"),
               ("தமிழ் படங்கள் இந்த வாரம் OTT ரிலீஸ்", "ta"),
               ("Netflix OR Prime Video OR Hotstar OR SonyLIV OR Zee5 OR Aha Tamil new release", "en"),
               ("new Tamil web series OTT release date", "en")]
    lines, keys = [], set()
    for q, lang in queries:
        try:
            items = google_news(q, lang, limit=15, when="7d")
        except Exception:
            continue
        for it in items:
            if blocked(it["title"]) or len(it["title"]) < 12:
                continue
            k = re.sub(r"\W+", "", it["title"].lower())[:30]
            if k in keys:
                continue
            keys.add(k)
            lines.append("- %s [%s, %s]" % (it["title"], it.get("source", ""), (it.get("published") or "")[:16]))
            if len(lines) >= want:
                break
        if len(lines) >= want:
            break
    if len(lines) < 4:
        return None
    return "NEWS HEADLINES FROM THE LAST 7 DAYS (titles, platforms and dates exactly as the news sites reported them; " \
           "not an official list):\n" + "\n".join(lines)
