"""Topic signals only: Google Trends India + Google News RSS headlines. We never copy article text."""
import hashlib
import html
import re
import time
import xml.etree.ElementTree as ET
from urllib.parse import quote

import requests

from . import config

UA = {"User-Agent": "Mozilla/5.0 (compatible; NextTamilBot/1.0; +https://nexttamil.in)"}


def _get(url, tries=3):
    last = None
    for i in range(tries):
        try:
            r = requests.get(url, headers=UA, timeout=25)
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


def google_news(query, lang="en", limit=12):
    if lang == "ta":
        params = "hl=ta&gl=IN&ceid=IN:ta"
    elif lang == "world":                      # global (US edition) results for world-level stories
        params = "hl=en-US&gl=US&ceid=US:en"
    else:
        params = "hl=en-IN&gl=IN&ceid=IN:en"
    url = "https://news.google.com/rss/search?q=%s&%s" % (quote(query + " when:2d"), params)
    root = ET.fromstring(_get(url))
    items = []
    for it in root.iter("item"):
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
        traffic, related = "", []
        for ch in list(it):
            name = ch.tag.split("}")[-1]
            if name == "approx_traffic":
                traffic = (ch.text or "").strip()
            elif name == "news_item":
                d = {g.tag.split("}")[-1]: _clean(g.text or "") for g in ch}
                related.append({"title": d.get("news_item_title", ""), "snippet": d.get("news_item_snippet", ""),
                                "source": d.get("news_item_source", ""), "link": d.get("news_item_url", "")})
        out.append({"id": uid(title), "title": title, "traffic": traffic, "related": related[:4],
                    "link": related[0]["link"] if related else "", "source": related[0]["source"] if related else "",
                    "snippet": ""})
        if len(out) >= limit:
            break
    return out


def candidates(mode, seen, want=3):
    """Return up to `want` unseen, safe items for a news/trends mode."""
    if mode["kind"] == "trends":
        try:
            items = google_trends_india()
        except Exception:
            items = google_news("trending India", "en")
        items = [i for i in items if i["related"]] + [i for i in items if not i["related"]]
    else:
        items = google_news(mode["query"], mode.get("lang", "en"))
    out, titles = [], []
    for i in items:
        if i["id"] in seen or blocked(i["title"]) or len(i["title"]) < 12:
            continue
        if any(blocked(r.get("title", "")) for r in i.get("related", [])[:2]):
            continue
        key = re.sub(r"\W+", "", i["title"].lower())[:30]
        if key in titles:
            continue
        titles.append(key)
        out.append(i)
        if len(out) >= want:
            break
    return out
