"""Minimal WordPress REST client (application password auth)."""
import time

import requests

from . import config


class WPError(Exception):
    pass


class WP:
    def __init__(self, site, user, app_password):
        self.api = site.rstrip("/") + "/wp-json/wp/v2"
        self.s = requests.Session()
        self.s.auth = (user, app_password.replace(" ", ""))
        self.s.headers.update({"User-Agent": "NextTamilAgent/2.0"})
        self._cats = {}

    def _req(self, method, path, **kw):
        last = None
        for i in range(3):
            try:
                r = self.s.request(method, self.api + path, timeout=90, **kw)
            except requests.RequestException as e:
                last = str(e)
                time.sleep(4 * (i + 1))
                continue
            if r.status_code in (429, 500, 502, 503, 504):
                last = "HTTP %s" % r.status_code
                time.sleep(5 * (i + 1))
                continue
            if r.status_code >= 400:
                raise WPError("%s %s -> HTTP %s: %s" % (method, path, r.status_code, r.text[:300]))
            return r
        raise WPError("%s %s failed: %s" % (method, path, last))

    def me(self):
        return self._req("GET", "/users/me", params={"context": "edit"}).json()

    def cat_id(self, slug):
        if slug in self._cats:
            return self._cats[slug]
        data = self._req("GET", "/categories", params={"slug": slug, "per_page": 5}).json()
        if not data and slug != config.DEFAULT_CAT:
            return self.cat_id(config.DEFAULT_CAT)       # unsure / missing -> Trending
        if not data:
            raise WPError("Category '%s' not found on the site" % slug)
        self._cats[slug] = data[0]["id"]
        return data[0]["id"]

    def tag_ids(self, names):
        ids = []
        for n in names:
            n = (n or "").strip()
            if not n:
                continue
            try:
                found = self._req("GET", "/tags", params={"search": n, "per_page": 10}).json()
                hit = next((t for t in found if t["name"].lower() == n.lower()), None)
                if hit:
                    ids.append(hit["id"])
                    continue
                ids.append(self._req("POST", "/tags", json={"name": n}).json()["id"])
            except WPError as e:
                msg = str(e)
                if "term_exists" in msg and "term_id" in msg:
                    import re
                    m = re.search(r'"term_id":\s*(\d+)', msg)
                    if m:
                        ids.append(int(m.group(1)))
        return ids

    def upload(self, data, filename, alt, title):
        r = self._req("POST", "/media", data=data, headers={
            "Content-Disposition": 'attachment; filename="%s"' % filename, "Content-Type": "image/jpeg"})
        mid = r.json()["id"]
        try:
            self._req("POST", "/media/%d" % mid, json={"alt_text": alt, "title": title, "caption": ""})
        except WPError:
            pass
        return mid

    def recent(self, cat_id=None, limit=3):
        params = {"per_page": limit, "_fields": "id,link,title", "status": "publish"}
        if cat_id:
            params["categories"] = cat_id
        out = []
        for p in self._req("GET", "/posts", params=params).json():
            out.append({"link": p["link"], "title": p["title"]["rendered"]})
        return out

    def create_post(self, payload):
        return self._req("POST", "/posts", json=payload).json()

    def find_pages(self, slug=None, search=None):
        params = {"per_page": 20, "status": "publish,draft,pending,private", "_fields": "id,link,slug,status,title"}
        if slug:
            params["slug"] = slug
        if search:
            params["search"] = search
        return self._req("GET", "/pages", params=params).json()

    def create_page(self, payload):
        return self._req("POST", "/pages", json=payload).json()

    def all_posts(self):
        out, page = [], 1
        while True:
            try:
                batch = self._req("GET", "/posts", params={"per_page": 100, "page": page, "context": "edit",
                                                           "status": "publish,future,draft,pending,private",
                                                           "_fields": "id,link,title,content"}).json()
            except WPError:
                break
            out += batch
            if len(batch) < 100:
                break
            page += 1
        return out

    def all_titles(self):
        """(title, slug) of every post on the site, for the duplicate check."""
        out, page = [], 1
        while True:
            r = self._req("GET", "/posts", params={"per_page": 100, "page": page, "context": "edit",
                                                   "status": "publish,future,draft,pending,private",
                                                   "_fields": "title,slug"})
            out += [((p.get("title") or {}).get("raw", ""), p.get("slug", "")) for p in r.json()]
            if page >= int(r.headers.get("X-WP-TotalPages") or 1):
                return out
            page += 1

    def update_post(self, post_id, payload):
        return self._req("POST", "/posts/%d" % post_id, json=payload).json()

    # ---- used by the "seofix" mode (works for both posts and pages) ----
    def find_by_slug(self, slug):
        """Return ("posts"|"pages", item) for a published slug, or (None, None)."""
        for kind in ("posts", "pages"):
            data = self._req("GET", "/" + kind, params={"slug": slug, "status": "publish",
                                                        "_fields": "id,link,slug"}).json()
            if data:
                return kind, data[0]
        return None, None

    def update_item(self, kind, item_id, payload):
        return self._req("POST", "/%s/%d" % (kind, item_id), json=payload).json()
