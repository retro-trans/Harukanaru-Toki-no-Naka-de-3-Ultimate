"""Write the copies of the translation files that may be committed: ID and English only.
usage: strip_jp.py [--write]      without --write it only reports"""
import glob, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JP = re.compile("[\u3041-\u30ff\u3400-\u9fff\uff10-\uff9d]")
bad = 0
for f in sorted(glob.glob(os.path.join(ROOT, "work/translation/*/*.json"))):
    if f.endswith(".en.json"): continue
    d = {k: {x: v[x] for x in ("src", "en", "drop") if x in v} for k, v in json.load(open(f, encoding="utf8")).items()}
    left = [k for k, v in d.items() if JP.search(v["en"])]; bad += len(left)
    print(os.path.relpath(f, ROOT), "records", len(d), "with Japanese left", left[:5])
    if "--write" in sys.argv and not left: json.dump(d, open(f[:-5] + ".en.json", "w", encoding="utf8"), ensure_ascii=False, indent=1)
sys.exit(bool(bad))
