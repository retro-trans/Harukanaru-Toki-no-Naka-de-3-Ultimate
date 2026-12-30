"""Readable listing of one scene. usage: dump_scene.py SCENE [MAXTOKENS] [SKIP]"""
import json, os, struct, sys
import script

T = json.load(open(os.path.join(script.ROOT, "work/source/tables.json"), encoding="utf8"))


def scenes(h):
    return list(zip(struct.unpack("<912I", h[0x3C0C:0x3C0C + 3648]), struct.unpack("<912I", h[0x4A4C:0x4A4C + 3648])))


def words(h, d):
    """Dictionary words / fixed strings by id (first string run of each entry)."""
    off = struct.unpack("<3840I", h[0xC:0x3C0C]); r = {}
    for i in range(2621):
        r[i] = b"".join(v for _, c, v in script.tokens(d, off[i], off[i + 1] or len(d)) if c == 0x20).decode("cp932")
    return r


def show(c, v):
    k = lambda t: (T[t].get(str(v)) or ["?"])
    if c == 0x20: return "“" + v.decode("cp932") + "”"
    if c == 0x25: return "«w%d»" % v
    if c == 0x5B: return "#" + str(k("const")[1] if len(k("const")) > 1 else "?") + "(%d)" % v
    if c == 0x5D: return "[" + k("ctl")[0] + "]"
    if c == 0x23: return "%d" % (v if v < 32768 else v - 65536)
    if c == 0x26: return "$" + str(T["var"].get(str(v)))
    if c == 0x40: return "\n    KW." + str(T["kw"].get(str(v)))
    if c == 0x24: return "g%d" % v
    if c == 0x45: return "\n    FN45." + k("func")[0]
    if c == 0x46: return "FN46.%d" % v
    if c == 0x5C: return "\n    CMD." + k("cmd")[0]
    if c == 0x3F: return "op" + str(T["op"].get(str(v)))
    if c == 0x44: return "\nL%d:" % v
    if c == 0x47: return "\n    TEXT#%d " % v
    if c == 0x7E: return "->%x" % v
    return "<%02x%s>" % (c, "" if v is None else ":%x" % v)


if __name__ == "__main__":
    h, d = script.load(); a, n = scenes(h)[int(sys.argv[1])]
    m = int(sys.argv[2]) if len(sys.argv) > 2 else 400; s = int(sys.argv[3]) if len(sys.argv) > 3 else 0
    t = [x for x in script.tokens(d, a, a + n) if x[1] != 0x7F]
    print(len(t), "tokens"); print(" ".join(show(c, v) for _, c, v in t[s:s + m]))
