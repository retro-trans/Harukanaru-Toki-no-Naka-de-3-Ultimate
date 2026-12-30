"""Extract translatable text from the event script and rebuild the script with replacements.
usage: script_text.py extract        write work/source/text/script.json (local only) and print counts
       script_text.py check          rebuild with no changes and compare byte for byte
A record is one run of strings and inline codes up to a page/end/choice marker. Placeholders:
  {n} line break  {wN} dictionary word N  {cN} control code N
  {cN.kM} {cN.vM} {cN.iM} control code N with a constant / variable / number as its argument
  {l} source line marker inside a help text (one at the end of a translation takes its number from the source, others are dropped)"""
import bisect, collections, hashlib, json, os, struct, sys
import script as S

OUT = os.path.join(S.ROOT, "work/source/text/script.json")
STOP = {1, 2, 3, 4, 5}                                          # page, end, box, choice end, white diamond
INLINE = {0, 6, 7, 8, 9, 11, 12, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 33, 34, 36, 37}
NT, NS = 0xC, 3840


def heads(h):
    return list(struct.unpack_from("<3840I", h, NT)), list(struct.unpack_from("<912I", h, 0x3C0C)), list(struct.unpack_from("<912I", h, 0x4A4C))


def sections(h):
    """(start, scene number) of the parts of the header area; number 0 is the unnumbered first part."""
    st, sc, sz = heads(h); return sorted([(0, 0)] + [(sc[i], i) for i in range(1, 912) if sz[i] and sc[i] < 0x67000])


def blocks(h):
    """(name, start, end) of every token stream: header entries w0..w2620, section openings and scenes."""
    st, sc, sz = heads(h); P = {st[i]: "w%d" % i for i in range(2621)}
    for a, i in sections(h): P.setdefault(a, "s%03d" % i)
    k = sorted(P) + [0x67000]
    return [(P[a], a, e) for a, e in zip(k, k[1:])] + [("s%03d" % i, sc[i], sc[i] + sz[i]) for i in range(7, 912) if sz[i] and sc[i] >= 0x67000]


ARG = {17, 22, 23, 27, 29, 30}                                  # these codes read the next token
REFS = {"w93", "w101", "w102", "w417", "w2097"}                 # labels that are only a reference to a word above 999, which has no English title
KIND = {0x5B: "k", 0x26: "v", 0x23: "i"}


def inline(T, i, bn="s"):
    _, o, v = T[i]
    if o in (0x20, 0x25) or (o == 0x5D and v in INLINE): return True
    if o in KIND and i and T[i - 1][1] == 0x5D and T[i - 1][2] in ARG: return True
    return o == 0x44 and bn[0] == "w" and i and i + 1 < len(T) and T[i - 1][1] in (0x5D, 0x44) and T[i - 1][2] != 2 and T[i + 1][1] in (0x20, 0x44, 0x25)


def runs(T, bn="s"):
    """Index ranges [a,b) of token runs that contain at least one string."""
    a = 0; n = len(T)
    while a < n:
        if not inline(T, a, bn): a += 1; continue
        b = a
        while b < n and inline(T, b, bn): b += 1
        if any(T[k][1] == 0x20 and T[k][2] for k in range(a, b)) or bn in REFS and any(T[k][1] == 0x25 for k in range(a, b)): yield a, b
        a = b


def template(T):
    s = ""
    for _, o, v in T:
        if o == 0x20: s += v.decode("cp932").replace("{", "｛").replace("}", "｝")
        elif o == 0x25: s += "{w%d}" % v
        elif o in KIND: s = s[:-1] + ".%s%d}" % (KIND[o], v)
        elif o == 0x44: s += "{l}"
        else: s += "{n}" if v == 0 else "{c%d}" % v
    return s


def records():
    h, d = S.load(); C = json.load(open(os.path.join(S.ROOT, "work/source/tables.json"), encoding="utf8")); const = C["const"]
    name = lambda v: (const.get(str(v)) or ["?", "?"])[-1]; R = []
    for bn, a, e in blocks(h):
        T = list(S.tokens(d, a, e)); line = spk = face = None; k = 0; last = 0
        for x, y in runs(T, bn):
            for i in range(last, x):
                _, o, v = T[i]
                if o == 0x44: line = v; spk = face = None
                if o == 0x5D and v == 13 and i + 1 < len(T) and T[i + 1][1] == 0x5B: spk = name(T[i + 1][2])
                if o == 0x5D and v == 14 and i + 1 < len(T) and T[i + 1][1] == 0x5B: face = name(T[i + 1][2])
            last = y; end = T[y] if y < len(T) else (0, 0, None); p = T[x - 1] if x else (0, 0, None); j = template(T[x:y])
            kind = "word" if bn[0] == "w" else "choice" if end[1:] == (0x5D, 4) else "nameplate" if p[1:] == (0x5D, 10) else "text"
            R.append(dict(id="%s:%d" % (bn, k), kind=kind, line=line, speaker=spk, face=face, end=end[2] if end[1] == 0x5D else None, src=hashlib.sha1(j.encode()).hexdigest()[:10], jp=j)); k += 1
    return R


def encode_token(o, v):
    if o == 0x20: assert len(v) < 256, "string too long"; return bytes([o, len(v)]) + v
    if o in S.U8: return bytes([o, v])
    if o in S.U16: return bytes([o, v & 255, v >> 8])
    if o == 0x7E: return bytes([o]) + v.to_bytes(3, "little")
    return bytes([o])


FREE = (2621, 3840)                                             # word numbers the game does not use


def narrated():
    """Records shown in the full-screen narration window by the narration mode of the script (command 81 on, 82 off). Lines of the speaker "narration" (100) go there as well."""
    h, d = S.load(); r = set()
    for bn, a, e in blocks(h):
        T = list(S.tokens(d, a, e)); on = [t[1:] for t in T]
        if (0x5C, 81) not in on: continue
        for k, (x, y) in enumerate(runs(T, bn)):
            last = [t for t in on[:x] if t[0] == 0x5C and t[1] in (81, 82)]
            if last and last[-1][1] == 81: r.add("%s:%d" % (bn, k))
    return r


def rebuild(repl, h=None, d=None, extra=None):
    """repl: {record id: [(op, value), ...]}; extra: {free word number: [(op, value), ...]} are new words. Returns (EVENTHED bytes, EVENTSCE bytes)."""
    if h is None: h, d = S.load()
    st, sc, sz = heads(h); used = set(); part = {}; amap = {}
    for bn, a, e in blocks(h):
        T = list(S.tokens(d, a, e)); new = []; pos = 0; R = list(runs(T, bn)); cut = {x: (y, "%s:%d" % (bn, k)) for k, (x, y) in enumerate(R)}; i = 0; m = {}
        while i < len(T):
            m[T[i][0]] = pos
            if i in cut and cut[i][1] in repl:
                y, rid = cut[i]; used.add(rid)
                N = list(repl[rid]); at_ = []
                for q in range(1, len(N) + 1):                                         # source line markers at the end take their numbers from the source
                    if N[-q][0] != 0x44 and N[-q] != (0x5D, 0): break
                    if N[-q][0] == 0x44: assert T[y - q][1] == 0x44, "line marker moved: " + rid; N[-q] = tuple(T[y - q][1:])
                for o, v in N: b = encode_token(o, v); at_.append(pos); new.append((None, b)); pos += len(b)
                q = 1
                while q < min(y - i, len(N)) and tuple(T[y - q][1:]) == tuple(N[-q]): m[T[y - q][0]] = at_[-q]; q += 1   # closing codes kept by the translation stay valid jump targets
                for q in range(i, y): m.setdefault(T[q][0], None)                      # nothing may jump anywhere else inside a replaced run
                i = y; continue
            b = encode_token(*T[i][1:]); new.append((T[i], b)); pos += len(b); i += 1
        full = pos
        while new and new[-1][0] and new[-1][0][1] == 0x7F: pos -= 1; new.pop()          # padding is recreated by the layout
        m[e] = full; amap[bn] = m; part[bn] = (new, pos)
    assert not set(repl) - used, "unknown records %s" % list(set(repl) - used)[:5]
    B = blocks(h); base = {}; at = 0; top = 0x67000; out = bytearray(b"\x7f" * len(d)); w = [b for b in B if b[1] < 0x67000]
    secs = dict(sections(h)); snew = {}; xat = {}; xnum = {}
    for bn, a, e in w:
        if a == 0x3F000: assert at <= a, "first header part too large: %x" % at; at = a
        if a in secs:
            if a >= 0x3F000 and a % 0x800 == 0: at = (at + 0x7FF) & ~0x7FF
            snew[secs[a]] = at
        base[bn] = at; at += part[bn][1]
        if bn == "w2158":                                                               # last word of the first part: the new words follow it, equal ones share their bytes
            for n, t in sorted((extra or {}).items()):
                assert FREE[0] <= n < FREE[1] and not st[n]; b = b"".join(encode_token(*x) for x in t)
                if b not in xat: xat[b] = at; at += len(b)
                xnum[n] = xat[b]
            assert at <= 0x3F000, "no room for the new words: %x" % at
    assert at <= 0x67000, "second header part too large: %x" % at
    for bn, a, e in B[len(w):]:
        base[bn] = top; top += (part[bn][1] + 0x7FF) & ~0x7FF
    order = sorted(B, key=lambda b: b[1]); starts = [b[1] for b in order]
    def move(t):
        bn, a, e = order[bisect.bisect_right(starts, t) - 1]; q = amap[bn].get(t); assert q is not None, "jump into a replaced run: %x" % t
        return base[bn] + min(q, part[bn][1])
    if top > len(out): out += b"\x7f" * (top - len(out))
    del out[top:]
    for bn, a, e in B:
        p = base[bn]
        for t, b in part[bn][0]:
            if t and t[1] == 0x7E and t[2] < len(d): b = bytes([0x7E]) + move(t[2]).to_bytes(3, "little")
            out[p:p + len(b)] = b; p += len(b)
    for b, p in xat.items(): out[p:p + len(b)] = b
    hh = bytearray(h); sl = sorted((v, k) for k, v in snew.items()) + [(0x67000, None)]
    for i in range(2621): struct.pack_into("<I", hh, NT + 4 * i, base["w%d" % i])
    for n, p in xnum.items(): struct.pack_into("<I", hh, NT + 4 * n, p)
    for (v, i), (v2, _) in zip(sl, sl[1:]):
        if i: struct.pack_into("<I", hh, 0x3C0C + 4 * i, v)
        struct.pack_into("<I", hh, 0x4A4C + 4 * i, v2 - v)
    for bn, a, e in B[len(w):]:
        i = int(bn[1:]); struct.pack_into("<I", hh, 0x3C0C + 4 * i, base[bn]); struct.pack_into("<I", hh, 0x4A4C + 4 * i, (part[bn][1] + 0x7FF) & ~0x7FF)
    struct.pack_into("<I", hh, 0x3C0C, top)
    return bytes(hh) + bytes(out[:0x67000]), b"\x7f" * 0x67000 + bytes(out[0x67000:])


if __name__ == "__main__":
    if sys.argv[1] == "extract":
        R = records(); os.makedirs(os.path.dirname(OUT), exist_ok=True); json.dump(R, open(OUT, "w", encoding="utf8"), ensure_ascii=False, indent=0)
        print(len(R), collections.Counter(r["kind"] for r in R), "characters", sum(len(r["jp"]) for r in R), "scenes", len({r["id"].split(":")[0] for r in R}))
    else:
        a, b = rebuild({}); oa = open(S.ORIG + "/EV/EVENTHED.DAT", "rb").read(); ob = open(S.ORIG + "/EV/EVENTSCE.DAT", "rb").read()
        for n, x, y in (("EVENTHED", a, oa), ("EVENTSCE", b, ob)):
            df = [i for i in range(min(len(x), len(y))) if x[i] != y[i]]; print(n, "equal" if x == y else "DIFFERENT", len(x), len(y), len(df), [hex(i) for i in df[:8]])
