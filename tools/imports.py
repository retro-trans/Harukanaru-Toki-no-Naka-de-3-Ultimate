"""List the program's imported system functions: stub address, library, NID, and name from Vita3K's NID list.
usage: imports.py [HEXADDR...]"""
import os, re, struct, sys
ELF = "work/source/bin/eboot.elf"
NIDS = os.path.join(os.environ.get("VITA3K_SRC", "../Vita3K"), "vita3k/nids/include/nids/nids.inc")      # source code of Vita3K
b = open(ELF, "rb").read()
e_entry, phoff = struct.unpack_from("<II", b, 24)
ph = [struct.unpack_from("<8I", b, phoff + 32 * i) for i in range(2)]
def off(va):
    for p in ph:
        if p[2] <= va < p[2] + p[4]: return va - p[2] + p[1]
    raise ValueError(hex(va))
seg, mi = e_entry >> 30, e_entry & 0x3FFFFFFF
base = ph[seg][2]; mo = ph[seg][1] + mi
exp_top, exp_end, imp_top, imp_end = struct.unpack_from("<4I", b, mo + 0x24)
try: names = {int(n, 16): f for f, n in re.findall(r"NID\((\w+),\s*(0x[0-9A-Fa-f]+)\)", open(NIDS, encoding="utf8").read())}
except OSError: names = {}
out = []
o = ph[seg][1] + imp_top
while o < ph[seg][1] + imp_end:
    size = struct.unpack_from("<H", b, o)[0]; nf = struct.unpack_from("<H", b, o + 6)[0]
    if size == 0x34: lib, _, fn, fe = struct.unpack_from("<IIII", b, o + 0x14)[0:4]
    else: lib, fn, fe = struct.unpack_from("<III", b, o + 0x10)
    name = b[off(lib):].split(b"\0", 1)[0].decode() if lib else "?"
    for i in range(nf):
        nid = struct.unpack_from("<I", b, off(fn) + 4 * i)[0]; a = struct.unpack_from("<I", b, off(fe) + 4 * i)[0]
        out.append((a, name, nid, names.get(nid, "?")))
    o += size
want = {int(x, 16) for x in sys.argv[1:]}
for a, l, n, f in sorted(out):
    if not want or a in want: print("%08x %-22s %08x %s" % (a, l, n, f))
