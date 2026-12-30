"""Write docs/coverage.md: translated records per scene and per other text source.
usage: coverage.py"""
import collections, glob, json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load = lambda p: json.load(open(os.path.join(ROOT, p), encoding="utf8"))
script, done = load("work/source/text/script.json"), set()
for f in glob.glob(os.path.join(ROOT, "work/translation/en/*.json")):
    if "titles" not in f and "program" not in f: done |= set(json.load(open(f, encoding="utf8")))
total, have, chars = collections.Counter(), collections.Counter(), collections.Counter()
for r in script:
    s = r["id"].split(":")[0]; s = s if s[0] == "s" else "word records"
    total[s] += 1; have[s] += r["id"] in done; chars[s] += len(r["jp"])
titles, tr = load("work/source/text/titles.json"), load("work/translation/en/titles.en.json")
names = [k for k in titles if int(k[1:]) < 1000]
scenes = [s for s in total if s != "word records"]
full = [s for s in scenes if have[s] == total[s]]; part = [s for s in scenes if 0 < have[s] < total[s]]; none = [s for s in scenes if not have[s]]
import re
prog = json.load(open(os.path.join(ROOT, "work/translation/en/program.json"), encoding="utf8")); pics = int(os.environ.get("PICS", 0)) or len(__import__("image_text").images())
T = lambda k: "%d of %d" % (sum(have[s] for s in k), sum(total[s] for s in k))
out = ["# Translation coverage", "", "Written by `tools/coverage.py`. Counts are records in the source, not screens seen in the game.", "",
       "| Source | Translated |", "| --- | --- |",
       "| Script, all records | %d of %d (%.1f%%) |" % (sum(have.values()), len(script), 100 * sum(have.values()) / len(script)),
       "| - scene records (%d scenes) | %s |" % (len(scenes), T(scenes)), "| - word records (dictionary, prompts, forms of address) | %s |" % T(["word records"]),
       "| Names and titles table (pronunciation entries left out: English does not need them) | %d of %d |" % (len(set(tr) & set(names)), len(names)),
       "| Program strings (menus, battle, system) | %d; the other %d candidates are internal labels, debug menus or not text |" % (len(prog), len(load("work/source/text/eboot.json")) - len(prog)),
       "| Interface pictures (`tools/image_text.py`) | %d replaced |" % pics,
       "| Staff credits in the two ending movies (`tools/ending.py`) | complete |",
       "| Manual (`tools/manual.py`) | 44 of 44 pages |",
       "| Home screen text, title, trophies | done; title and trophies are optional files, see `docs/source.md` |", "",
       "Left in Japanese on purpose: title logos, company logos and copyright lines, writing on item and scene art, and the kanji and kana pages of the name entry screen (its ABC page has the English letters).", "",
       "Review state: every record was drafted from the Japanese with its scene. A consistency check covers all records (`tools/review.py`); a second full reading against the Japanese has been done for s007 to s017 only.", "",
       "## Complete scenes (%d)" % len(full), "", "| Scene | Records |", "| --- | --- |", *("| %s | %d |" % (s, total[s]) for s in full), "",
       "## Scenes with name plates only or partly translated (%d)" % len(part), "", "| Scene | Translated |", "| --- | --- |", *("| %s | %d of %d |" % (s, have[s], total[s]) for s in part), "",
       "## Not started", "", "%d scenes, %d records." % (len(none), sum(total[s] for s in none))]
open(os.path.join(ROOT, "docs/coverage.md"), "w", encoding="utf8", newline="\n").write("\n".join(out) + "\n")
print("\n".join(out[4:32])); print("unknown ids", len(done - {r["id"] for r in script}))
