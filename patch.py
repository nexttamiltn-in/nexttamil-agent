"""Run once from the repo root:  python patch.py
Changes agent/sources.py, agent/main.py, agent/prompts.py.
If any expected text is not found, NOTHING is written."""
import sys

files, errors = {}, []


def rep(name, old, new):
    path = "agent/" + name
    if path not in files:
        with open(path, encoding="utf-8") as f:
            files[path] = f.read()
    n = files[path].count(old)
    if n != 1:
        errors.append("%s: expected 1 match, found %d -> %r" % (name, n, old[:60]))
        return
    files[path] = files[path].replace(old, new)


# ---------------- sources.py : reject old or undated news ----------------
rep("sources.py", '''def google_news(query, lang="en", limit=12, when="2d"):''',
'''def is_fresh(published, when="2d"):
    """True only if the RSS pubDate exists and is inside the `when` window (plus 6 hours)."""
    try:
        t = parsedate_to_datetime(published)
        if t.tzinfo is None:
            t = t.replace(tzinfo=dt.timezone.utc)
        age = dt.datetime.now(dt.timezone.utc) - t
    except (TypeError, ValueError):
        return False
    return dt.timedelta(hours=-6) <= age <= dt.timedelta(days=int(when.rstrip("d")), hours=6)


def google_news(query, lang="en", limit=12, when="2d"):''')
rep("sources.py", "import xml.etree.ElementTree as ET\n",
    "import xml.etree.ElementTree as ET\nfrom email.utils import parsedate_to_datetime\n")
rep("sources.py", '''        raw_title = _clean(it.findtext("title"))''',
'''        if not is_fresh(it.findtext("pubDate"), when):
            continue
        raw_title = _clean(it.findtext("title"))''')
rep("sources.py", '''        title = _clean(it.findtext("title"))
        traffic, related = "", []''',
'''        title = _clean(it.findtext("title"))
        published = it.findtext("pubDate") or ""
        if not is_fresh(published):
            continue
        traffic, related = "", []''')
rep("sources.py", '''"traffic": traffic, "related": related[:4],''',
    '''"traffic": traffic, "related": related[:4], "published": published,''')

# ---------------- main.py : fewer posts, drafts, no filler ----------------
# No source = no post (evergreen topics off unless ALLOW_EVERGREEN=true)
rep("main.py", '''        fb = slot["fallback"]
        attempts.append((fb, None, pick_seed(fb, state, today, slot["id"])))
    else:''',
'''        if os.environ.get("ALLOW_EVERGREEN", "").lower() == "true":
            fb = slot["fallback"]
            attempts.append((fb, None, pick_seed(fb, state, today, slot["id"])))
    elif os.environ.get("ALLOW_EVERGREEN", "").lower() == "true":''')
rep("main.py", '''            state["seen"].append(item["id"])
    return None


# ---------------------------------------------------------------- run''',
'''            state["seen"].append(item["id"])
    raise sources.NotReady("no fresh, usable source for this slot")


# ---------------------------------------------------------------- run''')
# Joke column off
rep("main.py", '''    if key == "JOKE":
        data''',
'''    if key == "JOKE":
        if os.environ.get("ALLOW_JOKE", "").lower() != "true":
            raise sources.NotReady("joke column is off")
        data''')
# Max 4 normal posts a day, whatever DAILY_LIMIT says
rep("main.py", '''    if limit.isdigit() and int(limit) > 0 and not only:''',
'''    cap = int(os.environ.get("MAX_POSTS") or 4)
    limit = str(min(int(limit), cap) if limit.isdigit() and int(limit) > 0 else cap)
    if not only:''')
# Do not stretch short drafts
rep("main.py", '''        if wc < target:
            print("   draft has %d words (target %d)" % (wc, target))
            notes.append("Your last draft had only %d words but the target is %d. Return the complete JSON again with a much longer body_html: add more sections, concrete examples, steps and fun facts." % (wc, target))
''', "")
rep("main.py", '''    if wc < target and not item and not fixed:
        data = content.fix_fields(expand(data, target))
''', "")
rep("main.py", '''        target = 380 if item else 480
        floor = 200 if item else 180''',
'''        target = 220 if item else 400
        floor = 160 if item else 250''')
# Everything is a draft for review, except the code-verified gold rate
rep("main.py", '''os.environ.get("POST_MODE", "schedule")''', '''os.environ.get("POST_MODE", "draft")''')
rep("main.py", '''                    if post_mode == "draft":
                        payload["status"] = "draft"
                    elif slot.get("publish_now"):
                        payload["status"] = "publish"            # e.g. gold rate: goes live the moment the new rate is confirmed
''',
'''                    if slot.get("publish_now") and m.get("key") == "GOLD":
                        payload["status"] = "publish"            # verified gold rate goes live at once
                    elif post_mode == "draft":
                        payload["status"] = "draft"
                        if m.get("key") == "OTT":
                            payload["slug"] = slug + "-draft"
                    elif slot.get("publish_now"):
                        payload["status"] = "publish"
''')

# ---------------- prompts.py : facts only, no padding ----------------
rep("prompts.py", '''9. Output ONE JSON object only.''',
'''9. FRESHNESS: compare the source with TODAY. If it is about an event, season or edition that is already over or has been replaced by a newer one, return {"skip": true}. Never present old news as new. Do not add names, winners or season numbers from your own memory.
10. VALUE, NOT PADDING: tell the reader what happened, what it means for them and what to check next, using only supported facts. Never repeat a point to make the article longer. If there is not enough to say, return {"skip": true}.
11. Output ONE JSON object only.''')
rep("prompts.py", '''- Then 3-4 <h2> sections (one h2 must contain the focus keyword), each with short paragraphs; include at least one <ul> list.''',
    '''- Then 2-4 <h2> sections (one h2 must contain the focus keyword), each adding new information, with short paragraphs.''')
rep("prompts.py", '''- Include a fun section such as 'Quick fun fact' or 'Mini quiz' and 2-3 witty Tamil-English lines.''',
    '''- Light wit is fine, but add no filler sections.''')
a = '''        p.append("\\nTASK: write an original article about this story for our readers, using only the facts above plus very well-known background.\\n"'''
b = '''    else:
        p.append("\\nTOPIC AREA: %s" % seed)'''
text = files.get("agent/prompts.py", "")
if text.count(a) == 1 and text.count(b) == 1:
    start, end = text.index(a), text.index(b)
    files["agent/prompts.py"] = text[:start] + '''        p.append("\\nTASK: write an original article about this story using only the facts above.\\n"
                 "LENGTH: about %d Tamil words in body_html if the facts support it. Shorter is better than padding." % min_words)
''' + text[end:]
else:
    errors.append("prompts.py: TASK block not found")

if errors:
    print("NOTHING CHANGED. Send this output to Claude:")
    print("\n".join(errors))
    sys.exit(1)
for path, text in files.items():
    compile(text, path, "exec")
for path, text in files.items():
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    print("updated", path)
