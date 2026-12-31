"""AdSense quality checks: incomplete titles and duplicate posts."""
import difflib
import re

_DANGLING = {"for", "of", "the", "and", "to", "in", "with", "a", "மற்றும்", "புதிய", "முக்கிய", "ஒரு", "என்று", "பற்றிய"}


def title_problem(title, limit):
    """Return a reason if the headline is too long or looks cut off, else ""."""
    t = (title or "").strip()
    if len(t) > limit:
        return "title is %d characters; write a COMPLETE headline within %d" % (len(t), limit)
    words = t.split()
    if (not words or re.search(r"[:;,&|\-\u2013\u2014]$|\.\.\.$|\u2026$", t)
            or re.search(r":\s*[\d,]+$", t) or words[-1].lower() in _DANGLING):
        return "title is incomplete (cut off); write it as a finished headline"
    return ""


def _words(s):
    return set(re.findall(r"[a-z0-9\u0b80-\u0bff]+", (s or "").lower()))


def _base(slug):
    return re.sub(r"-\d{1,2}$", "", slug or "")


def duplicate_of(title, slug, existing):
    """existing = [(title, slug), ...]. Return the matching earlier title, or ""."""
    a = _words(title)
    for old, old_slug in existing:
        if old_slug and _base(slug) == _base(old_slug):
            return old or old_slug
        b = _words(old)
        if not a or not b:
            continue
        if (difflib.SequenceMatcher(None, title.lower(), old.lower()).ratio() > 0.65
                or len(a & b) / len(a | b) >= 0.5):
            return old
    return ""
