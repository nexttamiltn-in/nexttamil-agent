"""Run once from the project root:  python apply.py"""
def sub(path, old, new):
    s = open(path, encoding="utf-8").read()
    if new in s:
        return
    assert s.count(old) == 1, "%s: line not found: %s" % (path, old)
    open(path, "w", encoding="utf-8").write(s.replace(old, new))

sub("agent/main.py", "from .imagegen import ImageMaker", "from .youth import ImageMaker")
sub("agent/main.py", 'img = maker.render(cat_slug, data.get("image_headline") or title, data.get("image_emoji"))',
    'pic = photo.clean_photo((item or {}).get("image")) if cat_slug == "buzz" else None\n'
    '                        img = maker.render(cat_slug, data.get("image_headline") or title, data.get("image_emoji"), pic)')
sub("agent/main.py", "from . import config, content, llm, prompts, sources", "from . import config, content, llm, photo, prompts, sources")
sub("agent/sources.py", 'items = google_news(mode["query"], mode.get("lang", "en"), when=mode.get("when", "2d"))',
    'if mode.get("feed"):\n'
    '            from .photo import feed_items\n'
    '            items = feed_items(mode["feed"])\n'
    '        else:\n'
    '            items = google_news(mode["query"], mode.get("lang", "en"), when=mode.get("when", "2d"))')

BLOCK = '''
# ---- licensed cinema feed (with photos) ----
if os.environ.get("CINEMA_FEED_URL"):
    _lic = N("buzz-licensed", "Cinema news", "", brief="Tamil cinema news. Use only facts present in the source.")
    _lic["feed"] = os.environ["CINEMA_FEED_URL"]
    for _s in SLOTS:
        if _s["id"] == "buzz-movies":
            _s["modes"] = [_lic]
'''
with open("agent/config.py", encoding="utf-8") as f:
    done = "CINEMA_FEED_URL" in f.read()
if not done:
    with open("agent/config.py", "a", encoding="utf-8") as f:
        f.write(BLOCK)
print("Done")
