"""Which function holds an address, who calls it and which class tables point to it. usage: funcs.py HEX..."""
import bisect, os, pickle, re, struct, sys
import elf
P = elf.ELF + ".funcs"


def load():
    if os.path.exists(P): return pickle.load(open(P, "rb"))
    calls = {}; starts = set(); refs = {}
    for a, z, m, o in elf.listing():
        if m == "bl" and o.startswith("#"): t = int(o[1:], 16); calls.setdefault(t, []).append(a); starts.add(t)
    for w in range(elf.TEXT, elf.TEXT + elf.TEXT_LEN - 3, 4):                                  # words that point to code (class tables, call-back tables)
        v = elf.u32(w)
        if v & 1 and 0x81000000 <= v < 0x81165000 and w >= 0x81168000: refs.setdefault(v - 1, []).append(w); starts.add(v - 1)
    for w in range(elf.DATA, elf.DATA + elf.DATA_LEN - 3, 4):
        v = elf.u32(w)
        if v & 1 and 0x81000000 <= v < 0x81165000: refs.setdefault(v - 1, []).append(w); starts.add(v - 1)
    r = sorted(starts), calls, refs; pickle.dump(r, open(P, "wb")); return r


S, C, F = load()
def start(a): return S[bisect.bisect_right(S, a) - 1]


if __name__ == "__main__":
    for a in sys.argv[1:]:
        a = int(a, 16); f = start(a); i = S.index(f)
        print("%x in %x-%x  called from %s  tables %s" % (a, f, S[i + 1], " ".join("%x(%x)" % (c, start(c)) for c in C.get(f, [])[:14]), " ".join("%x" % r for r in F.get(f, [])[:10])))
