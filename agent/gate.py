"""Quality gate: only posts that pass every check are auto-published; the rest stay as drafts."""
import difflib
import re

from . import content, llm, sources

CHECKER = "You are a strict news fact checker. Reply with one JSON object only."

# cinema stories with these words accuse or affect a person: they need two publishers
RISKY = re.compile(r"\b(court|police|arrest\w*|case|fir|complaint|accus\w*|fraud|drugs?|murder|suicide|dead|death|dies|died)\b"
                   r"|நீதிமன்ற|கோர்ட்|போலீஸ்|கைது|வழக்கு|புகார்|மோசடி|கொலை|தற்கொலை|மரணம்|உயிரிழ|காலமானார்", re.I)


def review(data, item, mode, today, old_titles):
    """Return (True, "") to publish, or (False, reason) to keep as draft."""
    try:
        title = data["title"].lower()
        for t in old_titles[-200:]:
            if difflib.SequenceMatcher(None, title, t.lower()).ratio() > 0.65:
                return False, "too similar to an earlier post: " + t

        if mode.get("feed"):
            whole = (data["title"] + " " + data.get("meta_description", "") + " " + data["body_html"]).lower()
            if any(w in whole for w in ("cineulagam", "cine ulagam", "சினிஉலகம்", "சினி உலகம்", "lankasri", "லங்காசிறி")):
                return False, "the source's name is still in the article"

        if mode.get("key") == "OTT":
            return False, "OTT list needs a human check"

        if not item or mode.get("kind") not in ("news", "trends"):
            r = llm.generate_json(CHECKER, (
                "TODAY: %s\n\nARTICLE:\n%s\n\n"
                "This article has no news source. Fail it if ANY of these is true: a fact is wrong or doubtful; "
                "it presents recent news, a rumour, a price or a date you cannot be sure of as fact; "
                "it has broken or meaningless Tamil; it is mostly filler or repetition.\n"
                'Return {"pass": true or false, "problem": "short reason"}')
                % (today.isoformat(), (data["title"] + "\n" + content.text_of(data["body_html"]))[:8000]))
            if isinstance(r, dict) and r.get("pass") is True:
                # main.py publishes this reason, except money, jobs, health and sensitive posts
                return False, "no single news source (needs a human check)"
            return False, "fact check failed: " + str((r or {}).get("problem", ""))[:200]

        lang = "ta" if re.search("[\u0b80-\u0bff]", item["title"]) else "en"
        matches = sources.google_news(item["title"], lang, limit=10, when="2d")
        found = matches + item.get("related", [])
        publishers = {x.get("source", "").strip().lower() for x in found + [item]} - {""}
        cinema = bool(mode.get("cinema"))
        risky = cinema and bool(RISKY.search(item["title"] + " " + data["title"] + " " + content.text_of(data["body_html"])))
        if len(publishers) < 2 and (not cinema or risky):
            return False, "only one publisher reports this"

        src = "\n".join([item["title"]] + ["%s %s" % (x.get("title", ""), x.get("snippet", "")) for x in found])
        article = data["title"] + "\n" + content.text_of(data["body_html"])
        nums = lambda s: {n.replace(",", "") for n in re.findall(r"\d[\d,]*\d", s)}
        unknown = nums(article) - nums(src) - {str(today.year), "14416"}
        if unknown:
            return False, "numbers not found in sources: " + ", ".join(sorted(unknown)[:5])

        extra = ("it is mostly filler or repetition; it gives a reader nothing useful beyond the headline; " if not cinema
                 else "it states or suggests that an accused person is guilty; it gives a suicide method or reason; ")
        r = llm.generate_json(CHECKER, (
            "TODAY: %s\n\nSOURCE TEXT - headlines and article text (the only allowed facts):\n%s\n\nARTICLE:\n%s\n\n"
            "Fail the article if ANY of these is true: a name, event, result, date or claim is not supported by the "
            "source text (a faithful paraphrase or translation counts as supported); it is old or already-over news; %sit states a rumour as fact.\n"
            'Return {"pass": true or false, "problem": "short reason"}') % (today.isoformat(), src, article[:8000], extra))
        if isinstance(r, dict) and r.get("pass") is True:
            return True, ""
        return False, str((r or {}).get("problem", "fact check failed"))[:200]
    except Exception as e:  # any doubt or error means draft
        return False, "check could not run: %s" % str(e)[:100]
