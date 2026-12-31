"""Build the English game files.
usage: build.py --original      put the unpatched game into the project emulator, for comparisons
       build.py [--install] [--trace]     writes work/build/{eboot.bin,DATA.BIN,EV/...}; --install copies them into the project emulator
Reads translations from work/translation/en/*.json: {record id: {"src": fingerprint, "en": text}}.
In "en": {n} forces a line break, {wN}/{cN...} are kept from the source, everything else is wrapped automatically.
"drop" lists source codes left out on purpose."""
import pickle, collections, glob, hashlib, json, os, re, shutil, struct, sys
import cdar, codec, engine_patch as EP, fself, image_patch, image_text, labels, latin_font, script_text as X, titles
from elfpatch import Program

ROOT = cdar.ROOT; OUT = os.path.join(ROOT, "work/build"); APP = os.path.join(ROOT, "work/emulator/vita3k/portable/fs/ux0/app/PCSG00992")
PH = re.compile(r"(\{[a-z][^}]*\})"); COLS, ROWS = 14, 3
FORM, SLOT = 1452, 2640                                   # forms of address: word FORM + 24 * speaker + person; the English ones are new words from SLOT, and once more with a capital first letter 576 words later
ADDR = SLOT - FORM; BARE = {1301: "Priestess", 1518: "Shirogane", 1697: "Mitachi"}   # words above 999 have no English title
STUB = .15                                                # a last line shorter than this part of the box looks lost
START = re.compile(r"((?:^[-({}\"]*|[.!?]\)?\"? [(\"]?))(\{c23\.k\d+)\}")          # a form of address that begins a sentence ("my brother" needs a capital there); { is a dash, } an ellipsis
VAR_W, VAR_CELLS = 100, 7                                 # room kept for a name filled in while playing


def load():
    T = {}
    F = [f for f in glob.glob(os.path.join(ROOT, "work/translation/en/*.json")) if "program" not in os.path.basename(f)]
    for f in sorted(f for f in F if "titles" not in os.path.basename(f) and (not f.endswith(".en.json") or f[:-8] + ".json" not in F)):         # a clone only has the .en.json copies
        for k, v in json.load(open(f, encoding="utf8")).items(): assert k not in T, "duplicate " + k; T[k] = v
    return T


class Layout:
    def __init__(self, widths, ch, T, names): self.w, self.ch, self.T, self.names, self.who, self.memo, self.sizes = widths, ch, T, names, None, {}, {}; self.free = False      # free: running text, which may use the codes for typed names

    def code(self, q):
        """(pixels, cells) to keep free for a code: titles are known, a form of address depends on the speaker."""
        k = (q, self.free, self.who if q.startswith("{c23") else None)
        if k in self.memo: return self.memo[k]
        m = re.fullmatch(r"\{([cw])(\d+)(?:\.k(\d+))?(?:\.u)?\}", q); r = (VAR_W, VAR_CELLS)
        if m and m[1] == "w" and int(m[2]) in self.T: r = self.size(self.T[int(m[2])])
        elif m and m[1] == "c" and m[3] and m[2] == "23":
            t = int(m[3]) - 21; L = [self.names[s, t] for s in ([self.who] if (self.who, t) in self.names else range(24)) if (s, t) in self.names]
            r = tuple(map(max, zip(*(self.size(x, True) for x in L)))) if L else r
        elif q in ("{c20}", "{c21}"): d = self.size(titles.DEFAULT[1000 if q == "{c20}" else 1001]); r = (max(d[0], 84), max(d[1], 3))       # own names: at most 3 characters
        elif m and m[1] == "c" and int(m[2]) in (6, 9, 18, 19, 36, 37): r = (0, 0)
        self.memo[k] = r; return r

    def size(self, t, free=False): f = self.free; self.free = free; r = self.width(t), self.cells(t); self.free = f; return r

    def width(self, s):
        k = (s, self.who if "{c23" in s else None)
        if k not in self.sizes: self.sizes[k] = self._width(s)
        return self.sizes[k]

    def _width(self, s): return sum(self.code(q)[0] if q.startswith("{") and PH.fullmatch(q) else sum(28 if codec.ICON.match(c) else self.w[ord(c) - 32] for c in q if ord(c) >= 32) for q in PH.split(s))

    def cells(self, s): return sum(self.code(q)[1] if PH.fullmatch(q) else self.ch.cells(q, self.free) for q in PH.split(s) if q)

    def wrap(self, t, maxw=EP.TEXT_W, cols=COLS):
        """Every line as full as possible, each paragraph on its own. A last line of one short word gets more words from the line above."""
        if "{n}" in t: return [x for q in t.split("{n}") for x in self.wrap(q, maxw, cols)]
        out = self._wrap(t, maxw, cols)
        while len(out) > 1 and self.width(out[-1]) < STUB * maxw and " " in out[-2]:
            head, word = out[-2].rsplit(" ", 1); last = word + " " + out[-1]
            if self.width(last) > self.width(head) or self.cells(last) > cols: break
            out[-2:] = [head, last]
        return out

    def _wrap(self, t, maxw, cols):
        out = []
        for para in t.split("{n}"):
            cur = ""
            if self.width(para) <= maxw and self.cells(para) <= cols: out.append(para); continue
            for word in para.split(" "):
                new = cur + " " + word if cur else word
                if cur and (self.width(new) > maxw or self.cells(new) > cols): out.append(cur); cur = word
                else: cur = new
            out.append(cur)
        return out


def fragments(q): return [y for x in PH.split(q) if x and not PH.fullmatch(x) for y in codec.ICON.split(x) if y and not codec.ICON.match(y)]


def chunks(texts, must, lines, layout, rounds=4):
    """Letter groups for all texts. A dialogue line may hit the 14 cells before it is as wide as the bubble: such lines count more in extra rounds.
    lines: [(text, speaker, widest line, cells per line)]; help windows (15 cells) are few, so they count much more. The choice takes minutes, so it is kept in work/build/chunks.pickle until a text or codec.py changes."""
    key = hashlib.sha256(repr((sorted(texts), sorted(set(must)), sorted(lines, key=repr), rounds)).encode() + open(codec.__file__, "rb").read()).hexdigest(); f = OUT + "/chunks.pickle"
    if os.path.exists(f):
        k, ch = pickle.load(open(f, "rb"))
        if k == key: return ch
    ch = codec.Chunks(texts, must=must); often = collections.Counter(); best = None
    for i in range(rounds + 1):
        L = layout(ch); L.free = True; early = []
        for q, who, w, cols in lines:
            L.who = who
            if ("{" in q or L.cells(q) > cols) and (len(L._wrap(q, w, cols)) > len(L._wrap(q, w, 99)) if cols == EP.C_COLS else L._wrap(q, w, cols)[0] != L._wrap(q, w, 99)[0]): early.append((q, cols))
        print("letter groups, round %d: %d lines end early, %d in help windows" % (i, len(early), sum(c == EP.C_COLS for _, c in early)), flush=True)
        score = sum(20 if c == EP.C_COLS else 1 for _, c in early)
        if best is None or score < best[0]: best = score, ch.id, ch.max
        if i == rounds: break
        often.update(early); C = collections.Counter(ch.base)
        for (q, cols), n in often.items():
            for y in fragments(q): C[y] += (60 if cols == EP.C_COLS else 8) * n
        ch.choose(C)
    ch.id, ch.max = best[1:]
    ch.memo = {}; pickle.dump((key, ch), open(f, "wb")); return ch


def tokens(ch, text, free=False):
    r = []
    for q in PH.split(text):
        if not q: continue
        m = re.fullmatch(r"\{([cw])(\d+)(?:\.([kvi])(\d+))?(\.u)?\}", q)
        if q == "{n}": r.append((0x5D, 0))
        elif q == "{l}": r.append((0x44, None))                                        # rebuild() fills in the number
        elif q in ("{c20}", "{c21}"): r += [(0x25, titles.MARK + titles.HERE), (0x5D, int(m[2]))]
        elif m and m[1] == "w": r.append((0x25, titles.MARK + int(m[2])))
        elif m and m[2] == "23" and m[3]: assert m[3] == "k"; r += [(0x5D, 23), (0x23, ADDR + int(m[4]) - 21 + (576 if m[5] else 0))]      # person as a number, moved on to the English forms
        elif m:
            r.append((0x5D if m[1] == "c" else 0x25, int(m[2])))
            if m[3]: r.append(({"k": 0x5B, "v": 0x26, "i": 0x23}[m[3]], int(m[4])))
        else: b = ch.encode(q, free); r += [(0x20, b[i:i + 254]) for i in range(0, len(b), 254)]
    return r


def address_refs():
    """Forms of address that are only a reference to another word or to the player's name (not in the text export): {word number: English}"""
    h, d = X.S.load(); st = X.heads(h)[0]; r = {}
    for i in range(FORM, FORM + 576):
        T = [t for t in X.S.tokens(d, st[i], st[i + 1]) if t[1] in (0x20, 0x25)]
        if not T and any(t[1:] == (0x5D, 21) for t in X.S.tokens(d, st[i], st[i + 1])): r[i] = "{c21}"          # only the player's given name
        if len(T) == 1 and T[0][1] == 0x25: r[i] = BARE.get(T[0][2]) or "{w%d}" % T[0][2]
    return r


# {word number: most cells}: key bars (28 with the end mark, 8104DF70) and the yes/no line (18, see prompts() in engine_patch.py)
FIXED = {**{n: 27 for n in [*range(37, 65), *range(408, 414)]}, 395: 17, **{n: 14 for n in range(107, 183)}, 465: 29}


WINDOWS = (2028, 2094)
# The default heroine name is saved, and compared to switch on the voices that say it: it stays as it is, and is only shown in English (engine_patch.vertical)
KEEP = ("w1:0", "w2:0")


def program(S):
    """The patched program: engine changes and its strings."""
    p = Program(); EP.apply(p, len(codec.LEADS))
    for a, d in S: p.org(a, d, note="text")
    if "--trace" in sys.argv: import trace_text; trace_text.add(p)                       # debug builds only
    if "--tracedraw" in sys.argv: import trace_draw; trace_draw.add(p)
    open(OUT + "/eboot.bin", "wb").write(fself.make(p.save(OUT + "/eboot.elf"), 0x210000101CCE03E0)); return p


def build():
    os.makedirs(OUT + "/EV", exist_ok=True); f = latin_font.Font(); font, widths = f.build()
    T = load(); TI = titles.load(); R = {r["id"]: r for r in X.records()}; bad = []
    for k, v in T.items():
        r = R.get(k)
        if not r or r["src"] != v["src"]: bad.append((k, "source changed")); continue
        a, b = (sorted(x for x in PH.findall(s) + codec.ICON.findall(s) if x not in ("{n}", "{l}")) for s in (r["jp"], v["en"]))
        gone = list((collections.Counter(a) - collections.Counter(b) - collections.Counter(v.get("drop", []))).elements())
        extra = list((collections.Counter(b) - collections.Counter(a)).elements())          # a reading-only word (1000 and up) may go, a linked word may be added
        if [x for x in gone if x[:2] != "{w" or int(x[2:-1]) < 1000] or [x for x in extra if x[:2] != "{w" or int(x[2:-1]) not in TI]: bad.append((k, "codes differ", a, b))
        if [q for q in b if q[:2] == "{w" and int(q[2:-1]) >= 1000]: bad.append((k, "word without an English title", b))
    bad += [(k, "plural of a word ending in s", v["en"]) for k, v in T.items() for m in re.finditer(r"\{w(\d+)\}s\b", v["en"]) if TI.get(int(m[1]), "").endswith("s")]
    for i, t in address_refs().items(): T.setdefault("w%d:0" % i, {"en": t})
    P = {k: "".join(q if PH.fullmatch(q) else codec.plain(q) for q in PH.split(v["en"])) for k, v in T.items()}
    P = {k: START.sub(r"\1\2.u}", t) if k[0] == "s" else t for k, t in P.items()}
    short = [t for k, t in P.items() if k in R and R[k]["kind"] == "nameplate"] + list(TI.values()) + list(titles.names(TI).values())
    windowed = lambda k: k[0] == "w" and (WINDOWS[0] <= int(k[1:].split(":")[0]) < WINDOWS[1] or 2140 <= int(k[1:].split(":")[0]) < 2156)      # help text: its words get cells first, or lines end early
    room = lambda k: labels.LIMIT.get(int(k[1:].split(":")[0])) if k[0] == "w" else None
    px = lambda s: sum(28 if codec.ICON.match(c) else widths[ord(c) - 32] for c in s if ord(c) >= 32)
    for k in P:                                                                          # labels: squeeze to their room
        if k in R and room(k) and P[k].strip():
            n0 = int(k[1:].split(":")[0]); size = px(re.sub(r"\{w(\d+)\}", lambda m: TI.get(int(m[1]), "x" * 7), re.sub(r"\{c[^}]*\}", "Nozomi", re.sub(r"\{c3[134][^}]*\}", "00", P[k])))); b = labels.squeeze(size, room(k))
            if n0 in labels.SCROLL and (b is None or b > 5): b = 0
            if n0 not in labels.SCROLL: P[k] = re.sub(r"\{w(\d+)\}", lambda m: TI[int(m[1])], P[k])                # copied into small buffers (24 bytes for w74), where a link to a word is lost
            if b is None: bad.append((k, "label too long: %d pixels for %d" % (size, room(k)), P[k])); b = 8
            if b: P[k] = chr(b) + P[k]
    PRG = {int(k[1:], 16): (codec.plain(v["en"]) if not v.get("raw") else v["en"]) for k, v in json.load(open(next(f for f in (os.path.join(ROOT, "work/translation/en/program%s.json" % x) for x in ("", ".en")) if os.path.exists(f)), encoding="utf8")).items()}
    MENU = titles.menu(TI, px, labels.squeeze)
    whole = list(MENU.values()) + list(titles.ENEMY.values()) + [t for k, t in P.items() if k in R and k[0] == "w" and len(t) <= 40 and not PH.search(t) and not codec.ICON.search(t) and (room(k) and int(k[1:].split(":")[0]) not in FIXED or len(R[k]["jp"]) <= 8)] + [t for t in PRG.values() if len(t) <= 14 and "%" not in t] + list(TI.values())
    CONST = json.load(open(os.path.join(ROOT, "work/source/tables.json"), encoding="utf8"))["const"]; person = {v[1]: v[0] for k, v in CONST.items() if 21 <= int(k) < 80}
    names = {divmod(int(k[1:-2]) - 1452, 24): v for k, v in P.items() if k[0] == "w" and 1452 <= int(k[1:].split(":")[0]) <= 2027}
    NARR = X.narrated() | {k for k, x in R.items() if x["kind"] == "text" and x["speaker"] == "ナレーション"}
    ch = chunks([q for t in list(P.values()) + short + [t for k, t in P.items() if k in R and windowed(k)] * 7 for q in PH.split(t) if q and not PH.fullmatch(q)], must=[w for t in short for w in re.findall(r".{1,14}(?: |$)", t)] + whole + [chr(i) for i in range(1, 9)] + ["voice of ", "Come around, ", "Resound, ", " coop skills", "Delete"],
                lines=[(q, person.get(R[k]["speaker"]), EP.N_W if k in NARR else EP.TEXT_W, COLS) for k, t in P.items() if k[0] == "s" and k in R and R[k]["kind"] not in ("nameplate", "choice") for q in t.split("{n}")] + [(q, 0, EP.C_W, EP.C_COLS) for k, t in P.items() if k in R and windowed(k) for q in t.split("{n}")], layout=lambda ch: Layout(widths, ch, TI, names))
    L = Layout(widths, ch, TI, names); repl = {}; extra = {}; early = []
    for k, t in P.items():
        n = int(k[1:].split(":")[0]) if k[0] == "w" else 0
        if FORM <= n < FORM + 576: extra[n + ADDR] = tokens(ch, t, True) + [(0x5D, 2)]; extra[n + ADDR + 576] = tokens(ch, t[:1].upper() + t[1:], True) + [(0x5D, 2)]; continue                # the Japanese form stays for lines that are still Japanese
        if k not in R or k in KEEP: continue
        L.who = 0 if R[k]["kind"] == "choice" else person.get(R[k]["speaker"]); entry = k[0] == "w" and 631 <= int(k[1:].split(":")[0]) < 1452
        maxw, cols, rows = (EP.D_W, 30, 6) if entry else (EP.PLATE_W - 20, 6, 1) if R[k]["kind"] == "nameplate" else (EP.P_W, EP.P_COLS, EP.P_ROWS) if R[k]["kind"] == "choice" else (EP.TEXT_W, COLS, ROWS)
        if k in NARR: maxw = EP.N_W                                                        # full-screen narration: narrower than the bubble
        if n in FIXED:                                                                     # texts the program copies into a small buffer
            L.free = True
            if L.cells(t) > FIXED[n]: bad.append((k, "too long for its buffer: %d cells of %d" % (L.cells(t), FIXED[n])))
            if "--cells" in sys.argv: print(k, "%d cells of %d" % (L.cells(t), FIXED[n]), ch.split(t))
        window = WINDOWS[0] <= n < WINDOWS[1] or 2140 <= n < 2156; L.free = window or entry or n in FIXED or n in labels.PARA or k[0] == "s" and R[k]["kind"] != "nameplate"                            # help and tutorial windows, sized to their text
        if window: maxw, cols, rows = EP.C_W, EP.C_COLS, 11
        lines = [t] if n in FIXED or n in labels.LINE or room(k) or not t.strip() else L.wrap(t, maxw, cols)                                # key bars and answers have one line only
        if "--line" in sys.argv and k == sys.argv[sys.argv.index("--line") + 1]: print(k, [(x, L.width(x), L.cells(x)) for x in lines], "limits", maxw, cols)
        if "--uneven" in sys.argv and k[0] == "s" and len(lines) > 1 and min(map(L.width, lines)) < .5 * max(map(L.width, lines)): print("uneven", k, " / ".join(lines))
        if n in labels.PARA:
            brief = n >= 2159 and "{n}" not in R[k]["jp"] and len(re.sub(r"\{w[^}]*\}", "xx", re.sub(r"\{c[^}]*\}", "xxx", R[k]["jp"]))) <= 8      # first reactions share the screen in short bubbles
            lines = labels.paragraph(L, t, *(labels.SHORT if brief else labels.PARA[n]))
            if lines is None: lines = [t]; bad.append((k, "does not fit its columns: %d pixels, %d cells" % (L.width(t), L.cells(t)), t))
        if window: early += [(k, q) for q in t.split("{n}") if len(L._wrap(q, maxw, cols)) > len(L._wrap(q, maxw, 99))]
        if window: lines = [x or " " for x in lines]                                         # an empty line needs a character, as in the original
        if entry or window or k[0] == "s":
            if len(lines) > rows: bad.append((k, "too long: %d lines" % len(lines)))
            for x in lines:
                if L.width(x) > maxw or L.cells(x) > cols: bad.append((k, "line too wide", x))
        repl[k] = tokens(ch, "{n}".join(lines), L.free); want = [q for q in PH.findall(T[k]["en"]) if q not in ("{n}", "{l}")]
        if not (room(k) and n not in labels.SCROLL) and (not repl[k] or sum(o in (0x25, 0x5D) and (o, v) != (0x5D, 0) and v != titles.MARK + titles.HERE for o, v in repl[k]) != len(want)): bad.append((k, "codes lost in the build"))
    bad += [("w%d" % i, "form of address without an English version") for i in range(FORM, FORM + 576) if i + ADDR not in extra]
    for b in bad: print("PROBLEM", *b)
    print("help paragraphs with a line more than their width needs: %d" % len(early), *early, sep="\n  ")
    h, s = X.rebuild(repl, extra=extra); open(OUT + "/EV/EVENTHED.DAT", "wb").write(h); open(OUT + "/EV/EVENTSCE.DAT", "wb").write(s)
    S = []; q = Program()
    for a, t in PRG.items():                                                             # strings inside the program: same place, so no longer than the original
        s0, o = q.where(a); old = q.seg[s0][o:q.seg[s0].index(0, o)]; new = t.encode() if "%" in t else b"\n".join(ch.encode(x) for x in t.split("\n"))
        if len(new) > len(old): bad.append(("e%x" % a, "too long: %d bytes for %d" % (len(new), len(old)), t)); continue
        S.append((a, new + bytes(len(old) - len(new))))
    pickle.dump(S, open(OUT + "/strings.pickle", "wb")); p = program(S)
    # fonts and the chunk table live in the nested archive
    seed, hs, ents = cdar.parse(cdar.Cdar().data(1591)); pal = open(os.path.join(ROOT, "work/source/data/font/16_9b3f01b3.bin"), "rb").read(); assert len(pal) == EP.TAB
    ents = list(ents); ents[6] = cdar.pack(font); ents[3] = cdar.pack(latin_font.digits()); ents[16] = cdar.pack(pal + ch.table(widths, lambda enc: titles.table(enc, TI)))
    base = cdar.Cdar(); tab, names_en = titles.pool(ch.encode, MENU, base.data(titles.TAB), len(base.data(titles.POOL)))
    rep = {titles.TAB: titles.foes(ch.encode, tab), titles.POOL: names_en, 1591: cdar.build(seed, hs, ents, 16)}; rep.update({i: image_patch.gxt(im) for i, im in {**image_patch.images(), **image_text.images()}.items()})
    cdar.patch_archive(OUT + "/DATA.BIN", rep)
    if "--install" in sys.argv: cdar.patch_archive(APP + "/DATA.BIN", rep)
    # build ID: everything this build replaces (hashing the whole 575 MB archive each time is slow on a busy disk)
    ident = hashlib.sha256(open(OUT + "/eboot.elf", "rb").read() + h + s + b"".join(struct.pack("<I", i) + bytes(rep[i]) for i in sorted(rep))).hexdigest()[:8]
    open(OUT + "/build_id", "w").write("test-" + ident); print("build test-" + ident)
    print("records translated %d of %d, chunks %d, problems %d, free program space %d bytes" % (len(repl) + len(KEEP) + sum("w%d:0" % (n - ADDR) in R for n in extra if n < SLOT + 576), len(R), len(ch.id), len(bad), p.code_limit - p.tail)); return bad


if __name__ == "__main__":
    if "--original" in sys.argv:
        cdar.patch_archive(APP + "/DATA.BIN", {})
        for n in ("eboot.bin", "EV/EVENTHED.DAT", "EV/EVENTSCE.DAT"): d = os.path.join(APP, n); os.chmod(d, 0o666); shutil.copyfile(os.path.join(ROOT, "work/source/original", n), d)
        print("original game installed in the project emulator"); sys.exit()
    if "--engine" in sys.argv:                                                           # only the program, with the strings of the last full build (a few seconds)
        p = program(pickle.load(open(OUT + "/strings.pickle", "rb"))); print("program only; %d calls corrected, free space %d bytes, far code %d bytes" % (getattr(p, "shifted", 0), p.code_limit - p.tail, max(0, len(p.seg[0]) - p.code_limit)))
        if "--install" in sys.argv: d = os.path.join(APP, "eboot.bin"); os.chmod(d, 0o666); shutil.copyfile(OUT + "/eboot.bin", d)
        sys.exit()
    bad = build()
    if "--install" in sys.argv:
        for n in ("eboot.bin", "EV/EVENTHED.DAT", "EV/EVENTSCE.DAT"):
            d = os.path.join(APP, n); assert os.path.exists(d), d; os.chmod(d, 0o666); shutil.copyfile(os.path.join(OUT, n), d)
        for d0, F in [(d0, F) for q in ("/sce_sys", "/movie") for d0, _, F in os.walk(OUT + q)]:      # manual, home screen, ending movies (tools/manual.py, livearea.py, ending.py)
            for n in F: d = os.path.join(APP, os.path.relpath(os.path.join(d0, n), OUT)); assert os.path.exists(d), d; os.chmod(d, 0o666); shutil.copyfile(os.path.join(d0, n), d)
        print("installed in the project emulator")
