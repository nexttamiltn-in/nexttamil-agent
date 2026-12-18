"""HTML sanitising, validation helpers and final article assembly."""
import html
import re
from html.parser import HTMLParser

ALLOWED = {"p", "h2", "h3", "ul", "ol", "li", "strong", "em", "b", "i", "blockquote", "a", "div", "span", "br"}
SKIP = {"script", "style", "iframe", "object", "embed", "form", "input", "svg"}


class _Clean(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out, self.stack, self.skip = [], [], 0

    def handle_starttag(self, tag, attrs):
        if tag in SKIP:
            self.skip += 1
            return
        if tag == "h1":
            tag = "h2"
        if tag not in ALLOWED or self.skip:
            return
        a = ""
        if tag == "a":
            href = dict(attrs).get("href") or ""
            if re.match(r"^(https?://|/)", href.strip(), re.I):
                a = ' href="%s" rel="noopener" target="_blank"' % html.escape(href.strip(), quote=True)
        elif tag in ("div", "span"):
            cls = " ".join(c for c in (dict(attrs).get("class") or "").split() if c.startswith("nx-"))
            if cls:
                a = ' class="%s"' % html.escape(cls, quote=True)
        if tag == "br":
            self.out.append("<br>")
            return
        self.out.append("<%s%s>" % (tag, a))
        self.stack.append(tag)

    def handle_endtag(self, tag):
        if tag in SKIP:
            self.skip = max(0, self.skip - 1)
            return
        if tag == "h1":
            tag = "h2"
        if tag in self.stack:
            while self.stack:
                t = self.stack.pop()
                self.out.append("</%s>" % t)
                if t == tag:
                    break

    def handle_data(self, data):
        if not self.skip:
            self.out.append(html.escape(data, quote=False))

    def result(self):
        while self.stack:
            self.out.append("</%s>" % self.stack.pop())
        return "".join(self.out)


def sanitize(raw):
    p = _Clean()
    p.feed(raw or "")
    p.close()
    return p.result()


def text_of(h):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", h or ""))).strip()


def word_count(h):
    return len(text_of(h).split())


def _toks(t):
    return re.sub(r"[^\w\u0B80-\u0BFF\s]", " ", (t or "").lower()).split()


def overlap(generated_html, source_texts, n=6):
    """Number of n-word sequences copied verbatim from the sources (copyright guard)."""
    src = set()
    for s in source_texts:
        tk = _toks(s)
        for i in range(len(tk) - n + 1):
            src.add(tuple(tk[i:i + n]))
    gt = _toks(text_of(generated_html))
    return sum(1 for i in range(len(gt) - n + 1) if tuple(gt[i:i + n]) in src)


def clean_slug(s, fallback="news"):
    s = re.sub(r"[^a-z0-9]+", "-", (s or "").lower()).strip("-")
    s = "-".join(s.split("-")[:8])
    return s or fallback


def esc(s):
    return html.escape(s or "", quote=True)


def build_html(data, sources, related, health, sensitive, official=False):
    parts = [sanitize(data["body_html"])]
    faq = [f for f in (data.get("faq") or []) if isinstance(f, dict) and f.get("q") and f.get("a")][:3]
    if faq:
        parts.append("<h2>அடிக்கடி கேட்கப்படும் கேள்விகள்</h2>")
        for f in faq:
            parts.append("<h3>%s</h3><p>%s</p>" % (esc(f["q"]), esc(f["a"])))
    if health:
        msg = "⚠️ இந்தக் கட்டுரை பொது விழிப்புணர்வுக்காக மட்டுமே. இது மருத்துவ ஆலோசனைக்கு மாற்று அல்ல; பிரச்சனை இருந்தால் மருத்துவரை அணுகுங்கள்."
        if sensitive:
            msg += " இது வயதுக்கேற்ற, நேரடியான பாலியல் ஆரோக்கிய கல்வி; சந்தேகங்களை நம்பகமான பெரியவர்கள் அல்லது மருத்துவரிடம் பேசுங்கள்."
        parts.append('<div class="nx-disclaimer">%s</div>' % esc(msg))
    if official:
        parts.append('<div class="nx-disclaimer">%s</div>' % esc("ℹ️ இது பொதுத் தகவலுக்காக மட்டுமே. விதிமுறைகள், தேதிகள், கட்டணங்கள் மாறலாம் - பயன்படுத்தும் முன் அதிகாரப்பூர்வ இணையதளம் / அலுவலகத்தில் உறுதி செய்யுங்கள். வேலை, கடன், ஆவணங்கள் பெயரில் யாருக்கும் முன்பணம் அனுப்பாதீர்கள்."))
    import os
    if os.environ.get("SHOW_SOURCE", "").strip().lower() in ("true", "1", "yes"):
        names = []
        for s_ in sources:
            n = (s_.get("source") or "").strip()
            if n and n not in names:
                names.append(n)
        if names:
            parts.append('<p class="nx-source">📰 செய்தி மூலம்: %s</p>' % esc(", ".join(names[:3])))
    if related:
        lis = "".join('<li><a href="%s">%s</a></li>' % (esc(r["link"]), esc(text_of(r["title"]))) for r in related)
        parts.append('<div class="nx-related"><h3>இதையும் படிங்க 👇</h3><ul>%s</ul></div>' % lis)
    return "\n".join(parts)


# ---------- language guard: only Tamil script + plain English letters are allowed ----------
import unicodedata

_TOKEN = re.compile(r"[^\s/|,;:()\[\]{}<>\"'\u201c\u201d\u2018\u2019!?.\u2026\u2013\u2014\-]+")


def _script(ch):
    o = ord(ch)
    if 0x0B80 <= o <= 0x0BFF:
        return "ta"
    if 0x2100 <= o <= 0x214F:
        return None             # SEO UPDATE: letterlike symbols (e.g. the info sign) are icons, not foreign words
    if ch.isascii() and ch.isalpha():
        return "en"
    if ch.isalpha():
        return "other"          # Hindi/Devanagari, other Indian scripts, accented Latin, Arabic, CJK...
    return None


def _scripts(tok):
    return {x for x in map(_script, tok) if x}


def find_bad_tokens(text):
    """Words that mix scripts or use any script other than Tamil / plain English."""
    bad = []
    for tok in _TOKEN.findall(text or ""):
        sc = _scripts(tok)
        if "other" in sc or ("ta" in sc and "en" in sc):
            if tok not in bad:
                bad.append(tok)
    return bad


def _fix_token(tok):
    sc = _scripts(tok)
    if "other" in sc:
        folded = "".join(c for c in unicodedata.normalize("NFKD", tok) if not unicodedata.combining(c))
        if "other" in _scripts(folded):
            return ""                       # Hindi etc.: drop the word
        tok, sc = folded, _scripts(folded)
    if "ta" in sc and "en" in sc:           # Androidல -> Android-ல
        tok = re.sub(r"([A-Za-z0-9])([\u0B80-\u0BFF])", r"\1-\2", tok)
        tok = re.sub(r"([\u0B80-\u0BFF])([A-Za-z])", r"\1-\2", tok)
    return tok


def fix_text(text):
    out = _TOKEN.sub(lambda m: _fix_token(m.group(0)), text or "")
    return re.sub(r"[ \t]{2,}", " ", out)


def fix_html(h):
    """Fix text nodes only - never touch tags or URLs."""
    parts = re.split(r"(<[^>]+>)", h or "")
    return "".join(x if x.startswith("<") else fix_text(x) for x in parts)


def fields_text(d):
    faq = " ".join("%s %s" % (f.get("q", ""), f.get("a", "")) for f in (d.get("faq") or []) if isinstance(f, dict))
    return " ".join([str(d.get(k) or "") for k in ("title", "meta_description", "excerpt", "image_headline")]
                    + [text_of(d.get("body_html", "")), faq, " ".join(map(str, d.get("tags") or []))])


# ---------- SEO title / description guard ----------
# Tamil glyphs are wide, so Google cuts Tamil titles/descriptions earlier than English ones.
TITLE_MAX = 48
DESC_MAX = 140


def trim_title(title, limit=TITLE_MAX):
    """Shorten a long title at a word boundary."""
    title = (title or "").strip()
    if len(title) <= limit:
        return title
    cut = title[:limit + 1]
    cut = cut.rsplit(" ", 1)[0] if " " in cut else title[:limit]
    return cut.rstrip(" :;,-\u2013\u2014|")


def fix_fields(d):
    for k in ("title", "meta_description", "excerpt", "image_headline"):
        if d.get(k):
            d[k] = fix_text(str(d[k])).strip()
    if d.get("title"):
        d["title"] = trim_title(d["title"])
    if d.get("meta_description"):
        d["meta_description"] = trim_title(d["meta_description"], DESC_MAX)
    if d.get("body_html"):
        d["body_html"] = fix_html(d["body_html"])
    if d.get("faq"):
        d["faq"] = [{"q": fix_text(str(f.get("q", ""))), "a": fix_text(str(f.get("a", "")))} for f in d["faq"] if isinstance(f, dict)]
    if d.get("tags"):
        d["tags"] = [t for t in (fix_text(str(t)).strip() for t in d["tags"]) if t]
    return d
