"""Next Tamil daily agent: creates today's posts (9 categories + night extra + priority columns) and schedules them."""
import argparse
import copy
import datetime as dt
import json
import os
import random
import re
import sys
import time
import traceback

from . import config, content, gate, llm, pongal, prompts, quality, sources
from .wp import WP, WPError

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATE_PATH = os.path.join(ROOT, "state", "posted.json")
OUT_DIR = os.path.join(ROOT, "out")
RUN_BUDGET_MIN = int(os.environ.get("RUN_BUDGET_MIN") or 60)
# SEO UPDATE 18 Dec 2026: the weekly OTT post always uses this ONE url and is UPDATED every Friday.
# To keep an old page's ranking, set the GitHub variable OTT_SLUG to that page's slug.
OTT_SLUG = os.environ.get("OTT_SLUG") or "ott-releases-this-week-tamil"
_PENDING = {}       # values that are saved into the state only after the post succeeded (e.g. today's gold rate)

# Gold rate window (IST): published only from 9:40 until before 11:00. Outside it, no gold post.
GOLD_START = (9, 40)
GOLD_CUTOFF = (11, 0)


def _in_gold_window():
    now = dt.datetime.now(config.IST)
    return GOLD_START <= (now.hour, now.minute) < GOLD_CUTOFF


# ---------------------------------------------------------------- state
def load_state():
    try:
        with open(STATE_PATH, encoding="utf-8") as f:
            s = json.load(f)
    except Exception:
        s = {}
    for k, v in (("done", {}), ("seen", []), ("titles", []), ("seeds", {}), ("slot_titles", {})):
        s.setdefault(k, v)
    s.setdefault("gold_last", None)
    return s


def save_state(s):
    s["seen"] = s["seen"][-800:]
    s["titles"] = s["titles"][-400:]
    s["slot_titles"] = {k: v[-40:] for k, v in s["slot_titles"].items()}
    keep = sorted(s["done"])[-120:]
    s["done"] = {k: s["done"][k] for k in keep}
    os.makedirs(os.path.dirname(STATE_PATH), exist_ok=True)
    with open(STATE_PATH, "w", encoding="utf-8") as f:
        json.dump(s, f, ensure_ascii=False, indent=1)


# ---------------------------------------------------------------- planning
def pick_mode(slot, idx, today):
    modes = slot["modes"]
    return modes[(today.toordinal() + idx) % len(modes)]


def pick_seed(mode, state, today, slot_id):
    used = state["seeds"].get(mode["id"], [])
    pool = [s for s in mode["seeds"] if s not in used]
    if not pool:
        state["seeds"][mode["id"]] = []
        pool = list(mode["seeds"])
    return random.Random("%s-%s" % (today, slot_id)).choice(pool)


def recent_titles(state, slot_id):
    own = state["slot_titles"].get(slot_id, [])[-30:]
    return own + [t for t in state["titles"][-15:] if t not in own]


def source_texts(item):
    if not item:
        return []
    out = [item["title"]]
    for r in item.get("related", []):
        out += [r.get("title", ""), r.get("snippet", "")]
    return out


# ---------------------------------------------------------------- writing
def validate(d, floor, src_texts):
    """hard = reject the draft, soft = auto-fixed later."""
    hard, soft = [], []
    for k in ("title", "slug", "focus_keyword", "meta_description", "excerpt", "body_html"):
        if not str(d.get(k) or "").strip():
            hard.append("missing key: " + k)
    if hard:
        return hard, soft
    body = content.sanitize(d["body_html"])
    wc = content.word_count(body)
    if wc < floor:
        hard.append("body far too short (%d words, need at least %d)" % (wc, floor))
    ov = content.overlap(body, src_texts)
    if ov > 2:
        hard.append("copied wording from the sources (%d long matches) - rewrite fully in your own words" % ov)
    if len(d["meta_description"].strip()) < 90:
        hard.append("meta_description too short (need 100-140 characters)")
    bad_title = quality.title_problem(d["title"], content.TITLE_MAX)
    if bad_title:
        hard.append(bad_title)
    kw = d["focus_keyword"].strip().lower()
    if kw not in d["title"].lower():
        soft.append("title")
    if kw not in d["meta_description"].lower():
        soft.append("meta")
    return hard, soft


def write(slot, mode, item, seed, state, today, vdata=None, note=""):
    """vdata = VERIFIED DATA text for the priority columns (gold, OTT, jobs). Never produced by the AI."""
    fixed = mode.get("kind") == "fixed"
    if fixed:
        target = int(mode.get("min_words", 250))
        floor = int(target * 0.7)
    else:
        target = 200 if item else 400
        floor = 120 if item else 250
    prompt = prompts.build(config.CATS[slot["cat"]]["label"], mode, item, seed, state["titles"][-120:],
                           today.isoformat(), target, data=vdata) + note
    feedback, best = "", None
    for attempt in range(3):
        try:
            data = llm.generate_json(prompts.SYSTEM + mode.get("extra_rules", ""), prompt + feedback)
        except Exception as e:
            if best:
                print("   retry failed:", e)
                break
            raise
        if not isinstance(data, dict):
            feedback = "\n\nReturn a single JSON object."
            continue
        if data.get("skip") and (item or fixed):
            print("   AI skipped this story (sensitive or no verified data)")
            return None
        hard, soft = validate(data, floor, source_texts(item))
        if hard:
            print("   problems:", "; ".join(hard))
            feedback = "\n\nYOUR LAST ANSWER HAD PROBLEMS. Fix them and return the complete JSON again: " + "; ".join(hard)
            if any(h.startswith("body far too short") for h in hard):
                # the model cannot see its last answer, so send it back and ask for an expansion
                feedback += ("\n\nYOUR PREVIOUS body_html:\n%s\n\nDo NOT start again. Keep it and ADD 2 new paragraphs "
                             "(about %d more words) that explain the facts you already have. Do not invent anything."
                             % (data["body_html"], max(60, target - content.word_count(content.sanitize(data["body_html"])))))
            continue
        wc = content.word_count(data["body_html"])
        bad = content.find_bad_tokens(content.fields_text(data))
        cand = content.fix_fields(copy.deepcopy(data)) if bad else data
        rank = (not bad, wc)          # clean first, then length
        if best is None or rank > best[1]:
            best = (cand, rank, soft)
        if not bad:
            break
        print("   words in another language/script:", ", ".join(bad[:8]))
        feedback = ("\n\nThese words are NOT Tamil or English: %s. Rewrite every sentence that contains them "
                    "using ONLY Tamil script and plain English letters (A-Z). Keep every other rule." % ", ".join(bad[:12]))
    if not best:
        return None
    data, rank, soft = best
    data = content.fix_fields(data)
    data["_foreign"] = not rank[0]
    kw = data["focus_keyword"].strip()
    if "title" in soft and len(kw) + len(data["title"]) + 2 <= content.TITLE_MAX:
        data["title"] = "%s: %s" % (kw, data["title"])
    # NOTE: the old fix that glued "<keyword> - " in front of the meta description was removed:
    # it made descriptions look spammy and hurt click-through. The prompt now asks for the keyword.
    return data


def more_seeds(mode, state, today, slot_id):
    """Today's topic first, then two spare topics in case it is rejected."""
    first = pick_seed(mode, state, today, slot_id)
    used = state["seeds"].get(mode["id"], [])
    spare = [s for s in mode["seeds"] if s != first and s not in used]
    return [first] + spare[:2]


def make_fixed(slot, mode, state, today):
    """Priority columns. Gold / OTT / jobs need verified data from code; if it is missing nothing is posted."""
    key = mode["key"]
    if key == "GOLD":
        g = sources.gold_chennai(today, state.get("gold_last"))          # raises sources.NotReady when not confirmed
        for n in g["notes"]:
            print("   note:", n)
        print("   verified data:\n      " + g["text"].replace("\n", "\n      "))
        data = write(slot, mode, None, None, state, today, vdata=g["text"])
        if data:
            _PENDING["gold"] = g["meta"]
            return mode, None, None, data
        return None
    if key == "OTT":
        txt = sources.ott_headlines()
        if not txt:
            raise sources.NotReady("not enough OTT headlines found this week")
        data = write(slot, mode, None, None, state, today, vdata=txt)
        return (mode, None, None, data) if data else None
    if key == "JOBS":
        links = "; ".join("%s %s" % (n, u) for n, u in config.OFFICIAL_JOB_LINKS)
        for jm in config.JOB_NEWS_MODES:
            try:
                items = sources.candidates(jm, set(state["seen"]))
            except Exception as e:
                print("   job source failed:", e)
                continue
            for it in items:
                vd = ("NEWS REPORT (NOT official - the notification itself must be checked on the official site):\n%s\n\n"
                      "OFFICIAL WEBSITES (the only links you may use): %s" % (prompts._fmt_item(it), links))
                d = write(slot, mode, it, None, state, today, vdata=vd)
                if d:
                    return mode, it, None, d
                state["seen"].append(it["id"])
        return None
    if key == "PONGAL":
        return pongal.make(slot, mode, state, today, write)
    if key == "JOKE":
        if os.environ.get("ALLOW_JOKE", "").lower() != "true":
            raise sources.NotReady("joke column is off")
        data = write(slot, mode, None, None, state, today, vdata=None)
        return (mode, None, None, data) if data else None
    return None


def checked(slot, mode, item, seed, state, today, data):
    """Run the fact check now; if it fails for a fixable reason, rewrite once using the checker's reason."""
    passed, why = gate.review(data, item, mode, today, state["titles"])
    if not passed and not why.startswith(("only one publisher", "check could not run", "too similar")):
        print("   fact check said:", why, "-> rewriting once")
        llm.DEADLINE = time.monotonic() + 300
        note = ("\n\nA FACT CHECKER REJECTED YOUR ARTICLE: %s\nWrite it again. Remove every claim the source items "
                "do not support. Keep it as long as the supported facts allow. Return the complete JSON." % why)
        try:
            new = write(slot, mode, item, seed, state, today, note=note)
            if new:
                data = new
                passed, why = gate.review(data, item, mode, today, state["titles"])
        except Exception as e:
            print("   rewrite failed:", e)
    data["_gate"] = (passed, why)
    return data


def rejected(slot, m, item, data, state, today, existing):
    """Why this article must not be auto-published ("" = fine). Another story/topic is then tried."""
    old = quality.duplicate_of(data["title"], content.clean_slug(data.get("slug")), existing)
    if old:
        return "duplicate of: " + old
    if data.get("_foreign"):
        return "foreign words remained"
    passed, why = data.get("_gate") or gate.review(data, item, m, today, state["titles"])
    if (not passed and "no single news source" in why and not item and not m.get("health")
            and not m.get("sensitive") and not any(w in slot["id"] for w in ("money", "jobs"))):
        passed = True
    if passed:
        data["_gate"] = (True, "")
        return ""
    return why


def make_article(slot, mode, state, today, existing=()):
    if mode.get("kind") == "fixed":
        return make_fixed(slot, mode, state, today)
    attempts = []
    if mode["kind"] in ("news", "trends"):
        try:
            items = sources.candidates(mode, set(state["seen"]))
        except Exception as e:
            print("   source fetch failed:", e)
            items = []
        ipo = re.compile(r"(?<![a-z])ipos?(?![a-z])", re.I)      # no new IPO story if a recent post was about an IPO
        if any(ipo.search(t) for t in state["titles"][-10:]):
            items = [it for it in items if not ipo.search(it["title"])]
        attempts += [(mode, it, None) for it in items]
        if os.environ.get("ALLOW_EVERGREEN", "").lower() == "true":
            fb = slot["fallback"]
            attempts += [(fb, None, s) for s in more_seeds(fb, state, today, slot["id"])]
    elif os.environ.get("ALLOW_EVERGREEN", "").lower() == "true":
        attempts += [(mode, None, s) for s in more_seeds(mode, state, today, slot["id"])]
    tries = 0
    for m, item, seed in attempts:
        if tries >= 6:                      # protect the free Gemini quota
            break
        tries += 1
        llm.DEADLINE = time.monotonic() + 300
        data = write(slot, m, item, seed, state, today)
        if data:
            if item:
                data = checked(slot, m, item, seed, state, today, data)
            why = rejected(slot, m, item, data, state, today, existing)
            if not why:
                return m, item, seed, data
            print("   not used (%s) -> trying another" % why)
        if item:
            state["seen"].append(item["id"])
    raise sources.NotReady("no fresh, usable source for this slot")


# ---------------------------------------------------------------- busy cinema day
_CINEMA = re.compile(r"tamil (movie|film|actor|actress|cinema)|kollywood|நடிகர்|நடிகை|திரைப்பட", re.I)


def cinema_busy():
    """True when several of today's Google Trends are Tamil cinema stories."""
    try:
        items = sources.google_trends_india()
    except Exception as e:
        print("cinema trend check failed:", e)
        return False
    n = sum(1 for it in items
            if _CINEMA.search(" ".join([it["title"]] + [r.get("title", "") for r in it.get("related", [])])))
    print("Tamil cinema stories in today's trends:", n)
    return n >= int(os.environ.get("CINEMA_BUSY") or 2)


# ---------------------------------------------------------------- run
def schedule_times(slots, now, today):
    """Slot publish times in IST; anything already past is pushed to 'soon' with 20-minute spacing.
    Priority columns with a fixed_time keep their exact time (they do not push the other posts)."""
    out, earliest = {}, now + dt.timedelta(minutes=4)
    for s in slots:
        h, m = map(int, s["time"].split(":"))
        t = dt.datetime.combine(today, dt.time(h, m), tzinfo=config.IST)
        if s.get("fixed_time") or s.get("publish_now"):
            out[s["id"]] = max(t, now + dt.timedelta(minutes=4))
            continue
        t = max(t, earliest)
        out[s["id"]] = t
        earliest = t + dt.timedelta(minutes=20)
    return out


def active_slots(only=None, today=None):
    wd = (today or dt.datetime.now(config.IST).date()).weekday()
    slots = []
    for s in config.SLOTS:
        env = s.get("optional_env")
        if env and os.environ.get(env, "true").strip().lower() in ("false", "0", "no", "off"):
            continue
        if "days" in s and wd not in s["days"]:
            continue
        if s.get("own_run") and only != s["id"]:          # e.g. gold-rate runs only from its own workflow
            continue
        if only and s["id"] != only:
            continue
        slots.append(s)
    fixed = [s for s in slots if s.get("fixed_time") or s.get("publish_now")]
    normal = [s for s in slots if s not in fixed]
    limit = os.environ.get("DAILY_LIMIT", "").strip()
    cap = int(os.environ.get("MAX_POSTS") or 4)
    limit = str(min(int(limit), cap) if limit.isdigit() and int(limit) > 0 else cap)
    if not only:          # e.g. DAILY_LIMIT=10 keeps the 10 core slots (priority columns are extra)
        keep = sorted(normal, key=lambda s: (s.get("pri", 2), s["time"]))[: int(limit)]
        normal = [s for s in normal if s in keep]
    normal = sorted(normal, key=lambda s: config.ORDER.index(s["id"]) if s["id"] in config.ORDER else 99)
    _spread(normal)
    for s in fixed:
        s["time"] = s.get("fixed_time") or s["time"]
    return normal + fixed


def _spread(slots):
    """Evenly spread the posts between START_TIME and END_TIME (IST)."""
    if not slots:
        return
    sh, sm = map(int, config.START_TIME.split(":"))
    eh, em = map(int, config.END_TIME.split(":"))
    a, b, n = sh * 60 + sm, eh * 60 + em, len(slots)
    for i, s in enumerate(slots):
        mins = a if n == 1 else a + round(i * (b - a) / (n - 1))
        s["time"] = "%02d:%02d" % (mins // 60, mins % 60)


def check():
    ok = True
    for k in ("WP_URL", "WP_USER", "WP_APP_PASSWORD", "GEMINI_API_KEY"):
        have = bool(os.environ.get(k))
        print("%-16s %s" % (k, "OK" if have else "MISSING"))
        ok &= have
    if not ok:
        return 1
    try:
        wp = WP(config.SITE_URL, os.environ["WP_USER"], os.environ["WP_APP_PASSWORD"])
        me = wp.me()
        print("WordPress login OK as:", me.get("name"), "| roles:", me.get("roles"))
        print("Author bio set:", "yes" if (me.get("description") or "").strip() else "NO - add it in Users > Profile")
        for slug in config.CATS:
            try:
                print("  category %-12s id=%s" % (slug, wp.cat_id(slug)))
            except WPError as e:
                print("  category", slug, "MISSING", e)
    except Exception as e:
        print("WordPress check FAILED:", e)
        return 1
    try:
        d = llm.generate_json("Reply with JSON only.", 'Return {"ok": true}')
        print("Gemini OK:", d)
    except Exception as e:
        print("Gemini check FAILED:", e)
        return 1
    try:
        t = sources.google_trends_india()
        print("Google Trends OK: %d items, top = %s" % (len(t), t[0]["title"] if t else "-"))
    except Exception as e:
        print("Google Trends failed (will fall back to Google News):", e)
    return 0


def run_goldcheck():
    """Show what the gold parser reads from the 3 websites. No WordPress, no Gemini needed."""
    today = dt.datetime.now(config.IST).date()
    print("Today (IST):", today)
    try:
        g = sources.gold_chennai(today, load_state().get("gold_last"))
    except sources.NotReady as e:
        print("NOT READY / NOT CONFIRMED:", e)
        return 0
    for n in g["notes"]:
        print("note:", n)
    print(g["text"])
    return 0


def _late(now):
    """From 10:50 IST, 'not ready' is reported as a failure (red workflow)."""
    return (now.hour, now.minute) >= (10, 50)


def run_goldgate():
    """Cheap pre-check used by the workflow BEFORE the heavy steps (browser install). Writes go=true/false to $GITHUB_OUTPUT."""
    now = dt.datetime.now(config.IST)
    today = now.date()
    state = load_state()

    def out(v):
        path = os.environ.get("GITHUB_OUTPUT")
        if path:
            with open(path, "a", encoding="utf-8") as f:
                f.write("go=%s\n" % v)
    if "%s:gold-rate" % today in state["done"]:
        print("Gold post for %s is already published - nothing to do." % today)
        out("false")
        return 0
    if not _in_gold_window():
        print("Outside the 9:40-11:00 IST window - no gold post now.")
        out("false")
        return 0
    try:
        sources.gold_chennai(today, state.get("gold_last"))
    except sources.NotReady as e:
        print("NOT READY:", e)
        out("false")
        return 1 if _late(now) else 0              # still not confirmed at the last check -> make the workflow go red
    except Exception as e:
        print("gold pre-check error (the full run will report it):", e)
        out("true")
        return 0
    print("New rate confirmed by the sources - running the agent.")
    out("true")
    return 0


def run(mode_name, only, force):
    dry = mode_name == "dry_run"
    state = load_state()
    now = dt.datetime.now(config.IST)
    today = now.date()
    if now.hour >= 20 and not (only and only in [s["id"] for s in config.SLOTS if s.get("own_run")]):
        today = today + dt.timedelta(days=1)     # the nightly run (23:00 IST) plans TOMORROW's posts
    slots = active_slots(only, today)
    todo = [s for s in slots if force or dry or ("%s:%s" % (today, s["id"])) not in state["done"]]
    if not todo:
        print("Nothing to do - all %d slots for %s are already done." % (len(slots), today))
        return 0
    print("Plan for %s: %d post(s) -> %s" % (today, len(todo), ", ".join(s["id"] for s in todo)))
    todo.sort(key=lambda s: s["time"])
    times = schedule_times(todo, now, today)
    todo.sort(key=lambda s: s["cat"] != "buzz")      # write cinema first; publish times stay the same
    wp = None
    if not dry:
        wp = WP(config.SITE_URL, os.environ["WP_USER"], os.environ["WP_APP_PASSWORD"])
        wp.me()
    existing = wp.all_titles() if wp else []      # stops the run if the list cannot be read
    post_mode = os.environ.get("POST_MODE", "draft").strip().lower()   # schedule | draft
    os.makedirs(OUT_DIR, exist_ok=True)
    made, failed, waiting = 0, [], []
    swap = ("buzz-tv", "joke-weekly")          # on a busy cinema day these give way to cinema news
    busy = any(s["id"] in swap for s in todo) and cinema_busy()
    run_start = time.monotonic()
    try:
        from .imagegen import ImageMaker
        maker = ImageMaker().__enter__()
        maker.use_bag(state.setdefault("design_bag", []))
    except Exception as e:
        print("!! image engine failed to start:", e)
        maker = None
    try:
        for n, slot in enumerate(todo):
            if time.monotonic() - run_start > RUN_BUDGET_MIN * 60:
                rest = [s["id"] for s in todo[n:]]
                print("\nTime budget (%d min) used. Not started:" % RUN_BUDGET_MIN, ", ".join(rest), "-> run the workflow again to finish them.")
                failed.extend(rest)
                break
            llm.DEADLINE = time.monotonic() + 300      # max 5 minutes per post
            key = "%s:%s" % (today, slot["id"])
            idx = config.SLOTS.index(slot)
            mode = pick_mode(slot, idx, today)
            if busy and slot["id"] in swap:
                mode = next(x for s in config.SLOTS for x in s["modes"] if x["id"] == "cine-actors")
                slot = dict(slot, cat="buzz", fallback=config.BUZZ_FUN)
            print("\n[%d/%d] %s (%s) -> %s" % (n + 1, len(todo), slot["id"], slot["time"], mode["label"]))
            if mode.get("key") == "GOLD" and not dry and not _in_gold_window():
                print("   SKIPPED: outside the 9:40-11:00 IST window")
                continue
            try:
                _PENDING.clear()
                res = make_article(slot, mode, state, today, existing)
                if not res:
                    raise sources.NotReady("no usable article produced")
                m, item, seed, data = res
                fixed = m.get("kind") == "fixed"
                title = data["title"].strip()
                slug = content.clean_slug(data.get("slug"))
                if m.get("key") == "GOLD":
                    slug = "gold-rate-today-chennai-%s" % today.isoformat()
                elif m.get("key") == "OTT":                      # SEO UPDATE: one permanent weekly URL
                    slug = OTT_SLUG
                cat_slug = slot["cat"] if slot["cat"] in config.CATS else config.DEFAULT_CAT
                if fixed:
                    srcs = []
                else:
                    srcs = [item] + [{"source": r.get("source"), "link": r.get("link")} for r in item.get("related", []) if r.get("link")] if item else []
                related = []
                if wp:
                    cid = wp.cat_id(cat_slug)
                    related = wp.recent(cid, 3)
                    if len(related) < 3:
                        related += [r for r in wp.recent(None, 4) if r not in related][: 3 - len(related)]
                html_final = content.build_html(data, srcs, related, m.get("health", False), m.get("sensitive", False), m["id"] in config.OFFICIAL_MODES)
                img = None
                if maker:
                    try:
                        img = maker.render(cat_slug, data.get("image_headline") or title, data.get("image_emoji"))
                    except Exception as e:
                        print("   image failed:", e)
                if dry:
                    with open(os.path.join(OUT_DIR, "%s.json" % slot["id"]), "w", encoding="utf-8") as f:
                        json.dump({"slot": slot["id"], "category": cat_slug, "mode": m["label"], "data": data,
                                   "html": html_final}, f, ensure_ascii=False, indent=1)
                    if img:
                        with open(os.path.join(OUT_DIR, "%s.jpg" % slot["id"]), "wb") as f:
                            f.write(img)
                    print("   preview saved:", title)
                else:
                    # writing may have run past 11:00, so check again just before publishing
                    if m.get("key") == "GOLD" and not _in_gold_window():
                        print("   SKIPPED: article was ready only after 11:00 IST")
                        continue
                    media_id = wp.upload(img, "%s.jpg" % slug, title, title) if img else None
                    payload = {"title": title, "slug": slug, "content": html_final, "excerpt": data["excerpt"].strip(),
                               "categories": [wp.cat_id(cat_slug)], "tags": wp.tag_ids((data.get("tags") or [])[:5]),
                               "meta": {"nx_focus_keyword": data["focus_keyword"].strip(),
                                        "nx_meta_description": data["meta_description"].strip(),
                                        "rank_math_focus_keyword": data["focus_keyword"].strip(),
                                        "rank_math_description": data["meta_description"].strip()}}
                    if media_id:
                        payload["featured_media"] = media_id
                    if slot.get("publish_now") and m.get("key") == "GOLD":
                        payload["status"] = "publish"            # verified gold rate goes live at once
                    elif post_mode == "draft":
                        payload["status"] = "draft"
                        if m.get("key") == "OTT":
                            payload["slug"] = slug + "-draft"
                    elif slot.get("publish_now"):
                        payload["status"] = "publish"
                    else:
                        payload["status"] = "future"
                        payload["date_gmt"] = times[slot["id"]].astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S")
                    r = None                                     # SEO UPDATE: the weekly OTT page is UPDATED instead of making a new one
                    if m.get("key") != "GOLD" and payload["status"] != "draft":
                        passed, why = data.get("_gate") or gate.review(data, item, m, today, state["titles"])
                        if not passed:
                            print("   HELD AS DRAFT:", why)
                            payload["status"] = "draft"
                            payload.pop("date_gmt", None)
                            if m.get("key") == "OTT":
                                payload["slug"] = slug + "-draft"
                    if data.get("_foreign") and m.get("key") != "GOLD":
                        print("   HELD AS DRAFT: foreign words remained after retries")
                        payload["status"] = "draft"
                        payload.pop("date_gmt", None)
                        if m.get("key") == "OTT":
                            payload["slug"] = slug + "-draft"
                    if m.get("key") == "OTT" and payload["status"] != "draft":
                        kind_, old_ = wp.find_by_slug(slug)
                        if kind_ == "posts" and old_:
                            payload["status"] = "publish"
                            payload.pop("date_gmt", None)
                            r = wp.update_item("posts", old_["id"], payload)
                            print("   updated the permanent OTT page (same URL)")
                    if r is None:
                        r = wp.create_post(payload)
                    if "nx_focus_keyword" not in (r.get("meta") or {}):
                        print("   NOTE: focus keyword NOT saved - install/activate the NextTamil Bridge plugin v1.1 (Plugins page)")
                    if "rank_math_focus_keyword" not in (r.get("meta") or {}):
                        print("   NOTE: Rank Math fields NOT saved - the plugin has not registered them for the REST API")
                    state["done"][key] = {"title": title, "url": r.get("link"), "id": r.get("id"), "status": r.get("status"),
                                          "when": payload.get("date_gmt", payload["status"])}
                    existing.append((title, slug))
                    state["titles"].append(title)
                    state["slot_titles"].setdefault(slot["id"], []).append(title)
                    if item:
                        state["seen"].append(item["id"])
                    if seed:
                        state["seeds"].setdefault(m["id"], []).append(seed)
                    if m.get("key") == "GOLD" and _PENDING.get("gold"):
                        state["gold_last"] = _PENDING["gold"]
                    save_state(state)
                    print("   %s: %s" % (r.get("status"), r.get("link")))
                made += 1
            except sources.NotReady as e:
                # not an error: the new data is not out / not confirmed yet. The next cron run tries again.
                print("   NOT READY:", e)
                if _late(now) and slot.get("publish_now"):
                    failed.append(slot["id"])               # still not ready at the last check -> make the workflow go red
                else:
                    waiting.append(slot["id"])
            except Exception as e:
                failed.append(slot["id"])
                print("   FAILED:", e)
                traceback.print_exc()
                if not dry:
                    save_state(state)
            time.sleep(5)   # stay inside the free-tier rate limit
    finally:
        if maker:
            maker.__exit__()
        if not dry:
            save_state(state)
    if dry:
        write_preview()
    print("\nDone. created=%d waiting=%s failed=%s" % (made, waiting or "none", failed or "none"))
    return 1 if failed else 0


def run_pages():
    from . import pages
    wp = WP(config.SITE_URL, os.environ["WP_USER"], os.environ["WP_APP_PASSWORD"])
    print("Logged in as:", wp.me().get("name"))
    made, skipped = pages.create_all(wp)
    for x in made:
        print("CREATED :", x)
    for x in skipped:
        print("SKIPPED :", x)
    print("Done. created=%d skipped=%d" % (len(made), len(skipped)))
    return 0


def run_audit(fix):
    wp = WP(config.SITE_URL, os.environ["WP_USER"], os.environ["WP_APP_PASSWORD"])
    print("Logged in as:", wp.me().get("name"))
    posts = wp.all_posts()
    print("Checking %d posts word by word..." % len(posts))
    flagged = fixed = 0
    for p in posts:
        raw_c = (p.get("content") or {}).get("raw") or ""
        raw_t = (p.get("title") or {}).get("raw") or ""
        bad = content.find_bad_tokens(raw_t + " " + content.text_of(raw_c))
        if not bad:
            continue
        flagged += 1
        print("\n%s\n   words: %s" % (p.get("link"), ", ".join(bad[:15])))
        if fix:
            new_c, new_t = content.fix_html(raw_c), content.fix_text(raw_t).strip()
            if new_c != raw_c or new_t != raw_t:
                wp.update_post(p["id"], {"content": new_c, "title": new_t})
                fixed += 1
                print("   -> fixed")
    print("\nDone. posts with foreign words: %d | fixed: %d | clean: %d" % (flagged, fixed, len(posts) - flagged))
    return 0


def run_seofix():
    """Apply seo_fixes.json: set the Rank Math SEO title + meta description on existing posts/pages by slug."""
    path = os.path.join(ROOT, "seo_fixes.json")
    with open(path, encoding="utf-8") as f:
        fixes = json.load(f)
    wp = WP(config.SITE_URL, os.environ["WP_USER"], os.environ["WP_APP_PASSWORD"])
    print("Logged in as:", wp.me().get("name"))
    ok = bad = 0
    for fx in fixes:
        kind, p = wp.find_by_slug(fx["slug"])
        if not p:
            print("NOT FOUND:", fx["slug"])
            bad += 1
            continue
        meta = {"rank_math_title": fx["seo_title"], "rank_math_description": fx["meta_description"]}
        r = wp.update_item(kind, p["id"], {"meta": meta})
        saved = (r.get("meta") or {}).get("rank_math_description") == fx["meta_description"]
        print("%s [%s]: %s" % ("UPDATED" if saved else "NOT SAVED (Rank Math field not registered for REST)", kind, p["link"]))
        if saved:
            ok += 1
        else:
            bad += 1
    print("\nDone. updated=%d problems=%d" % (ok, bad))
    return 1 if bad else 0


def write_preview():
    rows = []
    for f in sorted(os.listdir(OUT_DIR)):
        if f.endswith(".json"):
            d = json.load(open(os.path.join(OUT_DIR, f), encoding="utf-8"))
            img = f[:-5] + ".jpg"
            rows.append('<section style="max-width:760px;margin:30px auto;font-family:sans-serif"><h2>%s - %s</h2>%s%s</section>' % (
                d["category"], d["data"]["title"], '<img src="%s" style="width:100%%">' % img if os.path.exists(os.path.join(OUT_DIR, img)) else "", d["html"]))
    with open(os.path.join(OUT_DIR, "index.html"), "w", encoding="utf-8") as f:
        f.write("<!doctype html><meta charset=utf-8><title>Preview</title>" + "".join(rows))


def main():
    try:
        sys.stdout.reconfigure(line_buffering=True)    # show the log live in GitHub Actions
        sys.stderr.reconfigure(line_buffering=True)
    except Exception:
        pass
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", default=os.environ.get("MODE", "live"),
                    choices=["live", "dry_run", "check", "pages", "audit", "fixposts", "seofix", "goldcheck", "goldgate"])
    ap.add_argument("--only", default=os.environ.get("ONLY", "").strip() or None)
    ap.add_argument("--force", action="store_true", default=os.environ.get("FORCE", "").lower() == "true")
    a = ap.parse_args()
    if a.mode == "check":
        sys.exit(check())
    if a.mode == "goldcheck":
        sys.exit(run_goldcheck())
    if a.mode == "goldgate":
        sys.exit(run_goldgate())
    if a.mode in ("audit", "fixposts"):
        missing = [k for k in ("WP_USER", "WP_APP_PASSWORD") if not os.environ.get(k)]
        if missing:
            sys.exit("Missing secrets: %s" % ", ".join(missing))
        sys.exit(run_audit(a.mode == "fixposts"))
    if a.mode == "seofix":
        missing = [k for k in ("WP_USER", "WP_APP_PASSWORD") if not os.environ.get(k)]
        if missing:
            sys.exit("Missing secrets: %s" % ", ".join(missing))
        sys.exit(run_seofix())
    if a.mode == "pages":
        missing = [k for k in ("WP_USER", "WP_APP_PASSWORD") if not os.environ.get(k)]
        if missing:
            sys.exit("Missing secrets: %s" % ", ".join(missing))
        sys.exit(run_pages())
    if a.mode == "live":
        missing = [k for k in ("WP_USER", "WP_APP_PASSWORD", "GEMINI_API_KEY") if not os.environ.get(k)]
        if missing:
            sys.exit("Missing secrets: %s" % ", ".join(missing))
    elif not os.environ.get("GEMINI_API_KEY"):
        sys.exit("Missing secret: GEMINI_API_KEY")
    sys.exit(run(a.mode, a.only, a.force))


if __name__ == "__main__":
    main()
