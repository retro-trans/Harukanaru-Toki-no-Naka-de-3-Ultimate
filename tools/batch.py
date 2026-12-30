"""Move text between the script and plain working files for translation.
usage: batch.py export SCENE [A B]       print "number speaker|text" (choice slots that hold no text are skipped)
       batch.py import SCENE FILE        lines "number|English" (or "A-B|English" / "A,B|English" for identical lines);
                                         SCENE "words": "N.K|English" for record K of header entry N; "|~" before the text allows lost codes
       batch.py pull SCENE...            fill lines already translated elsewhere, print the scenes in short form
       batch.py run FILE                 import several scenes, each under a line "== SCENE"
       batch.py plates FILE              lines "original name|English" -> every name plate of the script (plates.json)
       batch.py address                  forms of address (c23 codes): names without -kun/-san/-chan, Lord/Lady for -dono/-sama
       batch.py coverage                 counts per scene and in total"""
import collections, glob, json, os, re, sys
import cdar, codec

ROOT = cdar.ROOT; EN = os.path.join(ROOT, "work/translation/en"); PH = re.compile(r"\{[cw][^}]*\}")
rows = json.load(open(os.path.join(ROOT, "work/source/text/script.json"), encoding="utf8")); by = collections.OrderedDict()
for x in rows: by.setdefault("words" if x["kind"] == "word" else x["id"].split(":")[0], collections.OrderedDict())[x["id"]] = x


def titles():
    import titles as t
    s = json.load(open(os.path.join(ROOT, "work/source/text/titles.json"), encoding="utf8")); e = t.load() if os.path.exists(t.EN) else {}
    return lambda m: ("[%s]" % s.get("t" + m[1], "?") if int(m[1]) >= 1000 else "{w%s=%s}" % (m[1], e.get(int(m[1]), s.get("t" + m[1], "?"))))


def path(s): return os.path.join(EN, s + ".json")
def load(s): return json.load(open(path(s), encoding="utf8")) if os.path.exists(path(s)) else {}


def export(sc, a=0, b=10 ** 6):
    f = titles(); done = load(sc); last = None
    for k, x in by[sc].items():
        n = int(k.split(":")[1]); j = re.sub(r"\{w(\d+)\}", f, x["jp"]).replace("{n}", "/")
        if a <= n <= b: print("%s%d %s|%s%s" % ("*" if k in done else "", n, {"choice": "CHOICE", "nameplate": "PLATE"}.get(x["kind"], x["speaker"]), j, ""))


# short answers whose English depends on the question, so they are never filled in automatically
CONTEXT = {"\u306f\u3044\u3002", "\u3042\u3042\u3002", "\u3046\u3093\u3002", "\u3048\u3048\u3002", "\u3044\u3044\u306e\uff1f", "\u305d\u3046\u304b\u3002", "\u79c1\u304c\uff1f", "\u3042\u308a\u304c\u3068\u3046\u3054\u3056\u3044\u307e\u3059\u3002"}


def memory():
    """(speaker, Japanese) -> the English used for it so far, for lines translated the same way everywhere"""
    m = collections.defaultdict(set)
    for s, r in by.items():
        if s != "words":
            for k, v in load(s).items():
                if k in r and r[k]["jp"] not in CONTEXT: m[r[k]["speaker"], r[k]["jp"]].add(v["en"])
    return {k: next(iter(v)) for k, v in m.items() if len(v) == 1}


def pull(scenes):
    """fill lines identical to translated ones, then print the rest in short form; "=" marks a filled line"""
    m = memory(); f = titles(); seen = {}
    for sc in scenes:
        d = load(sc); r = by[sc]; fill = {}
        for k, x in r.items():
            e = m.get((x["speaker"], x["jp"]))
            if k not in d and e and x["kind"] != "nameplate": d[k] = fill[k] = {"src": x["src"], "en": e}
        if fill: json.dump({k: d[k] for k in r if k in d}, open(path(sc), "w", encoding="utf8"), ensure_ascii=False, indent=1)
        same = collections.OrderedDict()
        for k, x in r.items():
            if x["kind"] != "nameplate": same.setdefault((x["kind"], x["speaker"], x["jp"]), []).append(k)
        def gloss(q):
            t = f(q)
            if t[0] == "{" and "=" in t:
                if q[1] in seen: return "{w%s}" % q[1]
                seen[q[1]] = 1
            return t
        print("== " + sc); last = None
        for (kind, who, jp), L in same.items():
            n = ",".join(k.split(":")[1] for k in L); w = "CHOICE" if kind == "choice" else who or "-"
            t = "=" + d[L[0]]["en"] if L[0] in d else re.sub(r"\{w(\d+)\}", gloss, re.sub(r"\{n\}(\u3000)?", "", jp))
            print("%s%s|%s" % (n, "" if w == last else " " + w, t)); last = w


def run(file):
    """import a file that holds several scenes, each under a line "== SCENE" """
    part = None; tmp = file + ".part"; names = []
    for l in open(file, encoding="utf8"):
        if l.startswith("== "): names.append((l[3:].strip(), [])); continue
        names[-1][1].append(l)
    for sc, L in names:
        open(tmp, "w", encoding="utf8").writelines(L); put(sc, tmp)
    os.remove(tmp)


def put(sc, file):
    d = load(sc); new = 0; dropped = collections.Counter(); bad = []
    for l in open(file, encoding="utf8"):
        l = l.rstrip("\n")
        if not l.strip(): continue
        ns, en = l.split("|", 1); L = []
        if sc == "words": sc2, _, ns = ns.partition("."); ns = ns or "0"
        loose = en[:1] == "~"; en = en[loose:]
        try: [codec.plain(q) for q in PH.split(en)]
        except AssertionError as e: print("PROBLEM", sc, ns, "not written:", e); continue
        for p in ns.split(","): a, _, b = p.partition("-"); L += range(int(a), int(b or a) + 1)
        for n in L:
            k = "w%s:%d" % (sc2, n) if sc == "words" else "%s:%d" % (sc, n); x = by[sc].get(k)
            if x and x["kind"] == "nameplate": continue                       # see plates()
            if not x: bad.append((k, "no such record")); continue
            have, want = collections.Counter(PH.findall(en)), collections.Counter(PH.findall(x["jp"])); gone = []
            for q, c in (have - want).items():
                if q[1] == "c" or int(q[2:-1]) >= 1000: bad.append((k, "code not in the source: " + q))
            for q, c in (want - have).items():
                if q[1] == "w" and int(q[2:-1]) >= 1000: continue
                if q[1] == "c" and not loose: bad.append((k, "code lost: " + q))
                gone += [q] * c; dropped[q] += c
            d[k] = {"src": x["src"], "en": en, **({"drop": gone} if gone else {})}; new += 1
    for b in bad: print("PROBLEM", *b)
    d = {k: d[k] for k in by[sc] if k in d}; json.dump(d, open(path(sc), "w", encoding="utf8"), ensure_ascii=False, indent=1)
    print(sc, "written", new, "now", len(d), "of", len(by[sc]), "left:", [int(k.split(":")[1]) for k in by[sc] if k not in d][:20], "links dropped:", dict(dropped))


def keep(name, d): json.dump(d, open(path(name), "w", encoding="utf8"), ensure_ascii=False, indent=1)


def plates(file):
    M = dict(l.rstrip("\n").split("|") for l in open(file, encoding="utf8") if l.strip()); d = {}; left = collections.Counter()
    for x in rows:
        if x["kind"] == "nameplate":
            n = x["jp"].split("{c11}")[0]
            if n in M: d[x["id"]] = {"src": x["src"], "en": M[n], **({"drop": ["{c11}"]} if "{c11}" in x["jp"] else {})}
            else: left[n] += 1
    keep("plates", d); print(len(d), "plates, unknown:", dict(left))


NAME = {"将臣": "Masaomi", "九郎": "Kurou", "弁慶": "Benkei", "譲": "Yuzuru", "景時": "Kagetoki", "敦盛": "Atsumori", "朔": "Saku", "知盛": "Tomomori", "頼朝": "Yoritomo", "政子": "Masako",
        "清盛": "Kiyomori", "経正": "Tsunemasa", "忠度": "Tadanori", "惟盛": "Koremori", "泰衡": "Yasuhira", "秀衡": "Hidehira", "梶原": "Kajiwara", "安徳": "Antoku", "後白河": "Go-Shirakawa", "時子": "Tokiko",
        "平\u3000時子": "Taira no Tokiko", "藤原": "Fujiwara", "言仁": "Tokihito", "{w1518}": "Shirogane", "{w3}": "{w3}", "{w12}": "{w12}", "{w8}": "{w8}", "{w473}": "{w473}", "{w693}": "{w693}", "{w249}": "{w249}",
        "{w253}": "{w253}", "{w268}": "{w268}", "{c21}": "{c21}", "{w18}": "Ama Gozen", "{w478}": "{w478}"}
WHOLE = {"私": "I", "俺": "I", "僕": "I", "オレ": "I", "我": "I", "余": "I", "わし": "I", "それがし": "I", "先生": "Sensei", "リズ先生": "Rid-sensei", "帝": "His Majesty", "兄上": "my brother", "兄さん": "Masaomi", "尼君": "Ama Gozen",
         "父上": "Father", "母上": "Mother", "伯父上": "Uncle", "お祖父様": "Grandfather", "お祖母様": "Grandmother", "{c20}先輩": "{c20}-senpai", "お嬢さん": "young lady", "弓兵": "the archer", "若造": "whelp", "梶原の妹": "Kajiwara's sister",
         "梶原の妹姫": "Kajiwara's sister", "北条の娘": "the Houjou girl", "九郎の師匠殿": "Kurou's master", "{w1301}様": "Lady Priestess", "{w1301}殿": "Lady Priestess", "{w245}の{w1301}": "{w245} Priestess", "{w379}の者": "{w379}", "{w379}の方": "{w379}",
         "{w245}の若造": "{w245} whelp", "{w48}の若造": "{w48} whelp", "{w253}殿": "{w253}", "{w268}様": "{w268}", "{w249}殿": "{w249}", "{w18}君": "Ama Gozen", "{w18}様": "Ama Gozen", "{w478}殿": "{w478}", "{w473}様": "{w473}"}


def address():
    d = {}; left = {}
    for k, x in by["words"].items():
        w = int(k[1:].split(":")[0]); j = x["jp"]
        if not 1452 <= w <= 2027 or not k.endswith(":0"): continue
        m = re.fullmatch(r"(.+?)(殿|様|くん|さん|ちゃん)?", j); n = NAME.get(m[1])
        e = WHOLE.get(j) or (n and (("Lady " if n in ("Saku", "Masako", "{w12}") else "Lord ") + n if m[2] in ("殿", "様") else n))
        lost = [q for q in re.findall(r"\{w\d+\}", j) if e and q not in e]
        if e: d[k] = {"src": x["src"], "en": e, **({"drop": lost} if lost else {})}
        else: left[k] = j
    keep("address", d); print(len(d), "forms of address, unknown:", left)


def coverage():
    done = set()
    for f in glob.glob(EN + "/*.json"):
        if not f.endswith(".en.json") and not f.endswith("titles.json"): done |= set(json.load(open(f, encoding="utf8")))
    t = 0
    for s, r in by.items():
        n = sum(k in done for k in r); t += n
        if n: print(s, "%d/%d" % (n, len(r)))
    print("total %d of %d records" % (t, len(rows)))


if __name__ == "__main__":
    a = sys.argv
    if a[1] == "export": export(a[2], *map(int, a[3:5]))
    elif a[1] == "import": put(a[2], a[3])
    elif a[1] == "pull": pull(a[2:])
    elif a[1] == "run": run(a[2])
    elif a[1] == "plates": plates(a[2])
    elif a[1] == "address": address()
    else: coverage()
