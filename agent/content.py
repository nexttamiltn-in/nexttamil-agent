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
