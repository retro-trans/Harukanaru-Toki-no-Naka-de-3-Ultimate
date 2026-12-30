"""Unpack what the other tools read from your own decrypted copy of the game (PCSG00992, 01.00).
usage: prepare.py        needs work/source/original (the game folder) and work/source/bin/eboot.elf (the program as a decrypted ELF)
Writes work/source/data, names.json, tables.json and text. All of it stays on your PC."""
import json, os, re, subprocess, sys, zlib
import cdar
from cdar import ROOT

S = os.path.join(ROOT, "work/source")

if __name__ == "__main__":
    for f in ("original/DATA.BIN", "original/EV/EVENTHED.DAT", "original/EV/EVENTSCE.DAT", "bin/eboot.elf"):
        if not os.path.exists(os.path.join(S, f)): sys.exit("missing: work/source/" + f)
    os.makedirs(S + "/data/font", exist_ok=True); os.makedirs(S + "/text", exist_ok=True)
    b = cdar.Cdar().data(1591); open(S + "/data/1591_40d98a14.bin", "wb").write(b); names = {}
    for i, (h, (p, size, packed)) in enumerate(zip(*cdar.parse(b)[1:])):
        d = zlib.decompress(p) if packed and packed != size else p
        open(S + "/data/font/%02d_%08x.bin" % (i, h), "wb").write(d)
        if h == 0x59D80AB6: names = {x.decode(): n.decode("cp932").replace("\\\\", "\\") for x, n in re.findall(rb'0x([0-9a-f]{8})U,"([^"]*)"', d)}
    json.dump(names, open(S + "/names.json", "w"), indent=0); print("file names", len(names))
    for c in (["tables.py"], ["script_text.py", "extract"], ["titles.py", "export"], ["eboot_text.py"]):
        r = subprocess.run([sys.executable, "-X", "utf8", os.path.join(ROOT, "tools", c[0]), *c[1:]], stdout=subprocess.PIPE, encoding="utf8"); print(*c, "ok" if not r.returncode else "FAILED")
        if r.returncode: sys.exit(1)
