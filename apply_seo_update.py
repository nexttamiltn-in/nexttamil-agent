"""
Next Tamil agent - SEO update patcher (Dec 2026).
SAFE + ADDITIVE: it only ADDS code. Nothing existing is deleted or renamed.
- Makes a backup copy of every file first (folder: backup_seo_update/)
- Stops and restores everything if an anchor line is not found or a file has a syntax error
- Safe to run twice (it skips files that are already patched)

Run from the repo root (the folder that contains agent/):
    python apply_seo_update.py
"""
import os
import py_compile
import shutil
import sys

ROOT = os.getcwd()
AGENT = os.path.join(ROOT, "agent")
BACKUP = os.path.join(ROOT, "backup_seo_update")
MARK = "SEO_UPDATE_DEC2026"

# ---------------------------------------------------------------- 1) prompts.py : append at the end
PROMPTS_ADD = '''

# ===================== SEO_UPDATE_DEC2026 =====================
# Added from Search Console data. ADDITIVE: nothing above this line was changed.
SPEC = SPEC + """

SEO EXTRA RULES (from Search Console data, Dec 2026). These ADD to the rules above:
- TITLE: keep the focus keyword first. When it is true and still fits the length limit, add a number (e.g. '5 வழிகள்') or the year for topics that change every year (schemes, jobs, OTT, prices, exam dates). Never promise something the article does not give.
- META DESCRIPTION: the first words must answer the reader's search (the key fact, the number of steps, or the result), not an introduction. Do NOT start with 'இந்த கட்டுரையில்' or 'இந்த பதிவில்'.
- HOW-TO / QUESTION topics (Aadhaar, PAN, certificates, government schemes, tech how-tos): the nx-tldr line must answer the question directly in 1-2 lines; one <h2> must be the exact question a reader would Google (in Tamil); use a numbered <ol> for any process; mention documents, time or fees ONLY if they are well-established, otherwise tell readers to check the official website.
- Put the most useful fact in the first 100 words and keep every paragraph to 1-3 sentences.
"""

FIXED_COLUMNS["OTT"]["brief"] += (
    " SEO: this post is REUSED every week at the SAME URL, so write it as the current edition. "
    "The title must start with the focus keyword and end with the month and year taken from TODAY in the form '(Dec 2026)', "
    "staying within 48 characters (shorten the rest if needed). "
    "The hook paragraph must contain 'புதுப்பிக்கப்பட்டது: ' followed by the date from TODAY. "
    "Never write 'last week' or refer to an earlier edition."
)
'''

# ---------------------------------------------------------------- 2) config.py : append at the end
CONFIG_ADD = '''

# ===================== SEO_UPDATE_DEC2026 =====================
# The weekly OTT post always uses this ONE url and is UPDATED every Friday (no new page each week).
# To keep an existing page's ranking, set the GitHub variable OTT_SLUG to that page's slug.
OTT_SLUG = os.environ.get("OTT_SLUG") or "ott-releases-this-week-tamil"
'''

# ---------------------------------------------------------------- 3) main.py : two small anchored inserts
MAIN_ANCHOR_1 = (
    '                if m.get("key") == "GOLD":\n'
    '                    slug = "gold-rate-today-chennai-%s" % today.isoformat()\n'
)
MAIN_NEW_1 = MAIN_ANCHOR_1 + (
    '                elif m.get("key") == "OTT":                      # SEO_UPDATE_DEC2026: one permanent weekly URL\n'
    '                    slug = config.OTT_SLUG\n'
)

MAIN_ANCHOR_2 = '                    r = wp.create_post(payload)\n'
MAIN_NEW_2 = (
    '                    r = None                                         # SEO_UPDATE_DEC2026: update the weekly OTT page instead of making a new one\n'
    '                    if m.get("key") == "OTT" and post_mode != "draft":\n'
    '                        kind_, old_ = wp.find_by_slug(slug)\n'
    '                        if kind_ == "posts" and old_:\n'
    '                            payload["status"] = "publish"\n'
    '                            payload.pop("date_gmt", None)\n'
    '                            r = wp.update_item("posts", old_["id"], payload)\n'
    '                            print("   updated the permanent OTT page (same URL)")\n'
    '                    if r is None:\n'
    '                        r = wp.create_post(payload)\n'
)


def read(p):
    with open(p, encoding="utf-8") as f:
        return f.read()


def write(p, s):
    with open(p, "w", encoding="utf-8", newline="") as f:
        f.write(s)


def main():
    files = {n: os.path.join(AGENT, n) for n in ("prompts.py", "config.py", "main.py")}
    for n, p in files.items():
        if not os.path.exists(p):
            sys.exit("Cannot find %s - run this from the repo root (folder that contains agent/)." % p)
    os.makedirs(BACKUP, exist_ok=True)
    for n, p in files.items():
        shutil.copy2(p, os.path.join(BACKUP, n))
    print("Backup saved in:", BACKUP)

    try:
        pr, cf, mn = read(files["prompts.py"]), read(files["config.py"]), read(files["main.py"])
        done = []
        if MARK not in pr:
            write(files["prompts.py"], pr.rstrip("\n") + "\n" + PROMPTS_ADD)
            done.append("prompts.py")
        if MARK not in cf:
            write(files["config.py"], cf.rstrip("\n") + "\n" + CONFIG_ADD)
            done.append("config.py")
        if MARK not in mn:
            for a in (MAIN_ANCHOR_1, MAIN_ANCHOR_2):
                if mn.count(a) != 1:
                    raise RuntimeError("main.py is different from what I expected (anchor found %d times):\n%s" % (mn.count(a), a))
            mn = mn.replace(MAIN_ANCHOR_1, MAIN_NEW_1).replace(MAIN_ANCHOR_2, MAIN_NEW_2)
            write(files["main.py"], mn)
            done.append("main.py")
        for n, p in files.items():
            py_compile.compile(p, doraise=True)
        print("Patched:", ", ".join(done) if done else "nothing (already patched)")
        print("Syntax check OK. Done.")
    except Exception as e:
        for n, p in files.items():
            shutil.copy2(os.path.join(BACKUP, n), p)
        sys.exit("FAILED - everything restored from backup. Reason: %s" % e)


if __name__ == "__main__":
    main()
