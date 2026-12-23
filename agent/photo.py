"""Licensed cinema feed + photo check. Any doubt = no photo."""
import base64
import html
import json
import os
import re
import xml.etree.ElementTree as ET

import requests

from . import config

UA = {"User-Agent": "NextTamilBot/1.0 (+https://nexttamil.in)"}
PROMPT = ('Check this image. Is there ANY logo, watermark, channel or company mark, website name, social handle, '
          'or overlaid text/caption anywhere, even small, faint or in a corner? Return JSON only: {"clean": true} '
          'only if there is none, otherwise {"clean": false}.')


def feed_items(url, limit=15):
    """Items from YOUR licensed RSS feed, each with its own image."""
    from .sources import _clean, uid
    r = requests.get(url, headers=UA, timeout=25)
    r.raise_for_status()
    items = []
    for it in ET.fromstring(r.content).iter("item"):
        title = _clean(it.findtext("title"))
        desc = it.findtext("description") or ""
        image = ""
        for ch in it:
            tag = ch.tag.split("}")[-1]
            if tag in ("content", "thumbnail", "enclosure") and ch.get("url"):
                if (ch.get("type") or "image").startswith("image"):
                    image = ch.get("url")
                    break
        if not image:
            m = re.search(r"<img[^>]+src=[\"']([^\"']+)", desc)
            image = html.unescape(m.group(1)) if m else ""
        items.append({"id": uid(title), "title": title, "link": it.findtext("link") or "", "source": "",
                      "published": it.findtext("pubDate") or "", "image": image, "snippet": "",
                      "related": [{"title": title, "snippet": _clean(desc)[:600], "source": ""}]})
        if len(items) >= limit:
            break
    return items


def clean_photo(url):
    """Return a data: URI if the photo has no logo / name / watermark, else None."""
    if not url:
        return None
    try:
        r = requests.get(url, headers=UA, timeout=25)
        r.raise_for_status()
        mime = r.headers.get("Content-Type", "").split(";")[0]
        if mime not in ("image/jpeg", "image/png", "image/webp") or not 15_000 < len(r.content) < 8_000_000:
            print("   photo skipped: wrong type or size")
            return None
        data = base64.b64encode(r.content).decode()
    except Exception as e:
        print("   photo download failed:", str(e)[:100])
        return None
    body = {"contents": [{"parts": [{"text": PROMPT}, {"inline_data": {"mime_type": mime, "data": data}}]}],
            "generationConfig": {"responseMimeType": "application/json", "temperature": 0}}
    for model in config.GEMINI_MODELS:
        try:
            g = requests.post("https://generativelanguage.googleapis.com/v1beta/models/%s:generateContent" % model,
                              headers={"x-goog-api-key": os.environ["GEMINI_API_KEY"]}, json=body, timeout=60)
            g.raise_for_status()
            ans = json.loads(g.json()["candidates"][0]["content"]["parts"][0]["text"])
        except Exception as e:
            print("   photo check failed on", model, type(e).__name__)
            continue
        if ans.get("clean") is True:
            return "data:%s;base64,%s" % (mime, data)
        print("   photo skipped: logo / text found")
        return None
    return None
