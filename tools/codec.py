"""English text -> game text. Each 2-byte cell holds one letter or a short run of letters ("chunk").
Letters are 0x8840 + (ASCII - 0x20); chunks use the font's unassigned codes. The chunk table is stored after the palettes."""
import collections, re, struct
import name_codes
from engine_patch import TAB, WID, OFF

LEADS = [0x85, 0x86] + list(range(0xEB, 0xFD)); NOT = (0x0A, 0x25)
CODES = [l << 8 | t for l in LEADS for t in range(1, 256) if t not in NOT]   # the game searches battle talk for a line break byte by byte, the print routine for "%"
UNI = {"\u2019": "'", "\u2018": "'", "\u201c": '"', "\u201d": '"', "\u2014": "{", "\u2013": "-", "\u2026": "}", "\u00a0": " ", "\u014d": "ou", "\u016b": "uu"}


ICON = re.compile("([\u0400-\u04ff])")                      # button pictures sit on the Cyrillic codes; write them as in the source


def plain(s):
    """Typographic characters to font slots: the em dash and the ellipsis live in the unused { and } slots."""
    s = s.replace("...", "\u2026"); s = "".join(UNI.get(c, c) for c in s)
    bad = [c for c in s if not (0 < ord(c) < 9 or ord(c) == 10) and not 0x20 <= ord(c) < 0x7F and not ICON.match(c)]; assert not bad, "no glyph for %r in %r" % (bad, s); return s


# The codes made for typed names (every pair of letters and some groups of three) are drawn wherever text is: running text may use them as well.
FREE = name_codes.codes()


class Chunks:
    # Fixed cells for the default heroine name (saves made by builds up to test-e2003097 may contain them).
    KEEP = {"Kasuga": len(CODES) - 1, "Nozomi": len(CODES) - 2}

    def __init__(self, texts=(), size=len(CODES) - 2, maxlen=14, rounds=4, must=()):
        """must: runs that always get a code (text with little room, such as name plates)."""
        self.id = {}; self.max = 1; self.memo = {}; C = collections.Counter(q for t in texts for q in ICON.split(t) if q and not ICON.match(q)); size = min(size, len(CODES) - len(self.KEEP)); must = set(must) - set(self.KEEP)
        self.args = size, maxlen, must; self.base = C
        for r in range(rounds if C else 0): self.choose(C)

    def choose(self, C):
        """One round over {text: weight}: choose runs by cells saved, counted with the runs in use."""
        size, maxlen, must = self.args; cnt = collections.Counter()
        for t, n in C.items():
            cut = self._split(t, True) if self.id else re.findall(r"\S+ ?| ", t); b = [0]
            for x in cut: b.append(b[-1] + len(x))
            for i in range(len(b) - 1):
                for j in range(i + 1, min(i + 4, len(b))):
                    if 2 <= b[j] - b[i] <= maxlen: cnt[t[b[i]:b[j]]] += n
            for w in re.finditer(r"\S+ ?", t):
                s = w.group()
                for i in range(len(s)):
                    for j in range(i + 2, min(len(s), i + 6) + 1): cnt[s[i:j]] += n * .25
        few = sorted((k for k in cnt if k not in FREE), key=lambda k: (-cnt[k] * (len(k) - 1), k))[:12 * size]                # the likely ones, then by cells saved over pairs
        best = sorted(few, key=lambda k: (-cnt[k] * (len(self._split(k, True, {})) - 1), k))[:size - len(set(must))]; best += sorted(set(must) - set(best)); self.id = {**{k: i for i, k in enumerate(sorted(set(best) - set(self.KEEP)))}, **self.KEEP}; self.max = max(map(len, self.id), default=1); self.memo = {}

    def _split(self, t, free=False, own=None):
        own = self.id if own is None else own; free = FREE if free else {}
        if t in own: return [t]
        n = len(t); cost = [0] * (n + 1); nx = [1] * n; m = max(self.max if own else 0, 3 if free else 0)
        for i in range(n - 1, -1, -1):
            cost[i] = 1 + cost[i + 1]
            for l in range(2, min(m, n - i) + 1):
                if 1 + cost[i + l] < cost[i] and (t[i:i + l] in own or t[i:i + l] in free): cost[i] = 1 + cost[i + l]; nx[i] = l
        o = []; i = 0
        while i < n: o.append(t[i:i + nx[i]]); i += nx[i]
        return o

    def split(self, t, free=False): return [c for q in ICON.split(t) if q for c in ([q] if ICON.match(q) else self._split(q, free))]

    def cells(self, t, free=False):
        if (t, free) not in self.memo: self.memo[t, free] = len(self.split(t, free))
        return self.memo[t, free]

    def encode(self, t, free=False):
        return b"".join(c.encode("cp932") if ICON.match(c) else struct.pack(">H", CODES[self.id[c]] if c in self.id else FREE[c] if len(c) > 1 else 0x8820 + ord(c)) for c in self.split(t, free))

    def table(self, widths, titles=None):
        """Bytes placed at TAB in the palette file; titles(encode) gives the title table."""
        lead = bytearray(256); off = [0] * (len(LEADS) * 256); pool = bytearray(b"\0")
        for i, l in enumerate(LEADS): lead[l] = i + 1
        for s, i in self.id.items():
            c = CODES[i]; off[LEADS.index(c >> 8) * 256 + (c & 255)] = len(pool); pool += s.encode() + b"\0"
        assert len(pool) < 65536, "chunk pool too large"
        w = bytes(widths) + bytes(OFF - WID - len(widths))
        if titles: pool += bytes(-len(pool) % 4); lead[:4] = struct.pack("<I", len(lead) + len(w) + 2 * len(off) + len(pool)); pool += titles(self.encode)
        return bytes(lead) + w + struct.pack("<%dH" % len(off), *off) + bytes(pool)
