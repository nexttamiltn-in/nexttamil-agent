"""Run once from the project folder:  python apply_fix.py"""
import shutil

PATH = "agent/main.py"

NEW_WRITE = '''feedback, best = "", None
    for attempt in range(3):
        try:
            data = llm.generate_json(prompts.SYSTEM, prompt + feedback)
        except Exception as e:
            if best:
                print("   retry failed:", e)
                break
            raise
        if not isinstance(data, dict):
            feedback = "\\n\\nReturn a single JSON object."
            continue
        if data.get("skip") and (item or fixed):
            print("   AI skipped this story (sensitive or no verified data)")
            return None
        hard, soft = validate(data, floor, source_texts(item))
        if hard:
            print("   problems:", "; ".join(hard))
            feedback = "\\n\\nYOUR LAST ANSWER HAD PROBLEMS. Fix them and return the complete JSON again: " + "; ".join(hard)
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
        feedback = ("\\n\\nThese words are NOT Tamil or English: %s. Rewrite every sentence that contains them "
                    "using ONLY Tamil script and plain English letters (A-Z). Keep every other rule." % ", ".join(bad[:12]))
    if not best:
        return None
    data, rank, soft = best
    data = content.fix_fields(data)
    data["_foreign"] = not rank[0]
'''

OLD_GATE = 'passed, why = gate.review(data, item, m, today, state["titles"])\n'
NEW_GATE = OLD_GATE + '''                        # publish evergreen posts that are held only for having no news source
                        if (not passed and "no single news source" in why and not item
                                and not m.get("health") and not m.get("sensitive")
                                and not any(w in slot["id"] for w in ("money", "jobs"))):
                            passed = True
'''

OTT_LINE = '                    if m.get("key") == "OTT" and payload["status"] != "draft":\n'
FOREIGN = '''                    if data.get("_foreign") and m.get("key") != "GOLD":
                        print("   HELD AS DRAFT: foreign words remained after retries")
                        payload["status"] = "draft"
                        payload.pop("date_gmt", None)
                        if m.get("key") == "OTT":
                            payload["slug"] = slug + "-draft"
'''

with open(PATH, encoding="utf-8") as f:
    code = f.read()

if '"_foreign"' in code:
    raise SystemExit("Already patched.")

start_mark = 'feedback, best = "", None'
end_mark = "data = content.fix_fields(data)\n"
for mark in (start_mark, end_mark, OLD_GATE, OTT_LINE):
    if code.count(mark) != 1:
        raise SystemExit("main.py is different, nothing changed. Could not match: " + mark.strip())

a = code.index(start_mark)
b = code.index(end_mark) + len(end_mark)
code = code[:a] + NEW_WRITE + code[b:]
code = code.replace(OLD_GATE, NEW_GATE)
code = code.replace(OTT_LINE, FOREIGN + OTT_LINE)
compile(code, PATH, "exec")

shutil.copy(PATH, PATH + ".bak")
with open(PATH, "w", encoding="utf-8") as f:
    f.write(code)
print("Done. Backup saved as agent/main.py.bak")
