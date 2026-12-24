"""Run once from the repo root:  python patch2.py
Adds agent/gate.py and calls it from agent/main.py before publishing."""
import sys

GATE = r'''"""Quality gate: only posts that pass every check are auto-published; the rest stay as drafts."""
import difflib
import re

from . import content, llm, sources

CHECKER = "You are a strict news fact checker. Reply with one JSON object only."


def review(data, item, mode, today, old_titles):
    """Return (True, "") to publish, or (False, reason) to keep as draft."""
    try:
        if not item or mode.get("kind") not in ("news", "trends"):
            return False, "no single news source (needs a human check)"

        title = data["title"].lower()
        for t in old_titles[-200:]:
            if difflib.SequenceMatcher(None, title, t.lower()).ratio() > 0.65:
                return False, "too similar to an earlier post: " + t

        lang = "ta" if re.search("[\u0b80-\u0bff]", item["title"]) else "en"
        matches = sources.google_news(item["title"], lang, limit=10, when="2d")
        found = matches + item.get("related", [])
        publishers = {x.get("source", "").strip().lower() for x in found + [item]} - {""}
        if len(publishers) < 2:
            return False, "only one publisher reports this"

        src = "\n".join([item["title"]] + ["%s %s" % (x.get("title", ""), x.get("snippet", "")) for x in found])
        article = data["title"] + "\n" + content.text_of(data["body_html"])
        nums = lambda s: {n.replace(",", "") for n in re.findall(r"\d[\d,]*\d", s)}
        unknown = nums(article) - nums(src) - {str(today.year)}
        if unknown:
            return False, "numbers not found in sources: " + ", ".join(sorted(unknown)[:5])

        r = llm.generate_json(CHECKER, (
            "TODAY: %s\n\nSOURCE HEADLINES (the only allowed facts):\n%s\n\nARTICLE:\n%s\n\n"
            "Fail the article if ANY of these is true: a name, event, result, date or claim is not supported by the "
            "headlines; it is old or already-over news; it is mostly filler or repetition; it gives a reader nothing "
            "useful beyond the headline; it states a rumour as fact.\n"
            'Return {"pass": true or false, "problem": "short reason"}') % (today.isoformat(), src, article[:8000]))
        if isinstance(r, dict) and r.get("pass") is True:
            return True, ""
        return False, str((r or {}).get("problem", "fact check failed"))[:200]
    except Exception as e:  # any doubt or error means draft
        return False, "check could not run: %s" % str(e)[:100]
'''

with open("agent/main.py", encoding="utf-8") as f:
    main = f.read()
if "gate.review" in main:
    sys.exit("Already applied. Nothing to do.")

imp = "from . import config, content, llm, prompts, sources\n"
anchor = '''                    if m.get("key") == "OTT" and post_mode != "draft":'''
if main.count(imp) != 1 or main.count(anchor) != 1:
    sys.exit("NOTHING CHANGED: expected text not found. Send this output to Claude.")

main = main.replace(imp, "from . import config, content, gate, llm, prompts, sources\n")
main = main.replace(anchor, '''                    if m.get("key") != "GOLD" and payload["status"] != "draft":
                        passed, why = gate.review(data, item, m, today, state["titles"])
                        if not passed:
                            print("   HELD AS DRAFT:", why)
                            payload["status"] = "draft"
                            payload.pop("date_gmt", None)
                            if m.get("key") == "OTT":
                                payload["slug"] = slug + "-draft"
                    if m.get("key") == "OTT" and payload["status"] != "draft":''')

compile(GATE, "agent/gate.py", "exec")
compile(main, "agent/main.py", "exec")
with open("agent/gate.py", "w", encoding="utf-8") as f:
    f.write(GATE)
with open("agent/main.py", "w", encoding="utf-8") as f:
    f.write(main)
print("updated agent/gate.py")
print("updated agent/main.py")
