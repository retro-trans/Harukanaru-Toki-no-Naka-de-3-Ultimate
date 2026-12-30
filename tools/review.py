"""Consistency review of the whole translation: review.py [CHECK [COUNT]]   (no CHECK: only the totals)
Finds likely problems for a person to read; a hit is not always an error."""
import collections, glob, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
J = {r["id"]: r for r in json.load(open(os.path.join(ROOT, "work/source/text/script.json"), encoding="utf8"))}
E = {}
for f in glob.glob(os.path.join(ROOT, "work/translation/en/*.json")):
    if not re.search(r"\.en\.json$|titles|program", f): E.update({k: v["en"] for k, v in json.load(open(f, encoding="utf8")).items() if k in J})
plain = lambda t: re.sub(r"\s+", " ", re.sub(r"\{[nl]\}", " ", t))
code = lambda t: re.sub(r"\{[^}]*\}", "", plain(t)); mark = lambda t: re.sub(r"\{w\d+\}|\{c2[013][^}]*\}|\{c3[134][^}]*\}", "X", plain(t))
NAME = {"将臣": "Masaomi", "九郎": "Kurou", "ヒノエ": "Hinoe", "弁慶": "Benkei", "景時": "Kagetoki", "敦盛": "Atsumori", "リズヴァーン": "Ridvan", "白龍": "Hakuryuu|White Dragon|Dragon", "知盛": "Tomomori", "重衡": "Shigehira",
        "惟盛": "Koremori", "経正": "Tsunemasa", "政子": "Masako", "頼朝": "Yoritomo|brother", "清盛": "Kiyomori", "泰衡": "Yasuhira", "怨霊": "Onryou", "八葉": "Hachiyou", "平家": "Heike", "源氏": "Genji", "熊野": "Kumano", "平泉": "Hiraizumi", "鎌倉": "Kamakura", "逆鱗": "scale", "龍神": "Ryuujin", "黒龍": "Kokuryuu|Black Dragon|Dragon", "福原": "Fukuhara", "壇ノ浦": "Dan-no-ura|Dan no Ura|Dannoura", "屋島": "Yashima", "一ノ谷": "Ichi-no-tani|Ichi no Tani|Ichinotani", "宇治": "Uji", "神子": "Priestess"}
C = collections.defaultdict(list)
for k, e in E.items():
    j = J[k]["jp"]; a, b = code(j), code(e)
    if not b.strip(): continue
    if re.search(r"[\u3040-\u30ff\u4e00-\u9fff]", b): C["japanese"].append(k)
    if re.search(r"\b(\w+) \1\b", b) and not re.search(r"\b(had had|that that|very very|no no|ha ha|bye bye|knock knock)\b", b, re.I): C["double word"].append(k)
    if re.search(r" [,.!?;:]|,,|\(\s|\s\)", re.sub(r"\{[^}]*\}", "", mark(e))): C["spacing"].append(k)
    if re.search(r"[āēīōūÀ-ÿ]|\b(Kyo|Kuro|Hakuryu|Onryo|Hachiyo|Ryujin|Kokuryu|Yoshitune|Rizvan|Riduan|Lizvarn|Mikoto|Miko)\b", b): C["spelling"].append(k)
    if b.count("(") != b.count(")") and a.count("（") == a.count("）") or b.count('"') % 2 and a.count("「") == a.count("」"): C["brackets"].append(k)
    if a.count("（") and a.lstrip().startswith("（") and "(" not in b: C["thought marks"].append(k)
    if a.rstrip().endswith(("？", "?")) and "?" not in b: C["question"].append(k)
    n = len(re.sub(r"[…ー―、。！？「」（）\s]", "", a)); m = len(re.sub(r"[^A-Za-z0-9]", "", b))
    if n >= 8 and m < n * 1.05: C["short"].append(k)
    if n and m > 24 and m > n * 5.2: C["long"].append(k)
    for x, y in NAME.items():
        if x in a and not re.search(y, plain(e)): C["name " + y].append(k)
    if re.search(r"\b(TODO|XXX|FIXME)\b", b): C["note"].append(k)
if __name__ == "__main__":
    if len(sys.argv) < 2: print(len(E), "records;", ", ".join("%s %d" % (k, len(v)) for k, v in C.items()))
    else:
        L = C[sys.argv[1]]; q = int(sys.argv[2]) if len(sys.argv) > 2 else 40; s = max(1, len(L) // q)
        for k in L[::s][:q]: print(k, "|", plain(J[k]["jp"]), "|", plain(E[k]))
