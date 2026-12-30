"""Pack the current build as a numbered test package in work/output (local testing only: it holds game data, never publish it).
usage: package.py VERSION        e.g. 0.1.0"""
import hashlib, os, re, sys, zipfile
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); B = R + "/work/build"; O = R + "/work/output"
NOTE = """Harukanaru Toki no Naka de 3 Ultimate (PCSG00992) - English test build {v} ({b})

For local testing only. It holds game data: do not share this file.

rePatch/PCSG00992   files that replace the game's own (made for the rePatch plugin on a Vita, or copy over app/PCSG00992 in Vita3K)
optional            English home screen title (param.sfo) and trophies (TROPHY.TRP). A real Vita may refuse the trophy file.

NOT TESTED ON A REAL VITA. Keep a copy of your save data first.
If an ending movie does not play, remove the "movie" folder to get the original ones back.
"""


def files():
    for d, _, fs in os.walk(B):
        for f in sorted(fs):
            p = os.path.join(d, f); r = os.path.relpath(p, B).replace("\\", "/")
            if r in ("build_id", "DATA.BIN.base", "eboot.elf"): continue
            yield p, r if r.startswith("optional/") else "rePatch/PCSG00992/" + r


if __name__ == "__main__":
    v = sys.argv[1]; assert re.fullmatch(r"0\.\d+\.\d+", v), "version must be 0.x.y"
    b = open(B + "/build_id").read().strip(); out = "%s/haruka3-en-%s.zip" % (O, v); assert not os.path.exists(out), out + " exists"
    L = list(files())
    with zipfile.ZipFile(out + ".part", "w", zipfile.ZIP_STORED) as z:
        z.writestr("README.txt", NOTE.format(v=v, b=b))
        for p, r in L: z.write(p, r)
    with zipfile.ZipFile(out + ".part") as z:
        for p, r in L:
            h = hashlib.sha256()
            with z.open(r) as f:
                while c := f.read(1 << 22): h.update(c)
            assert h.digest() == hashlib.sha256(open(p, "rb").read()).digest(), r
    os.replace(out + ".part", out); print(out, os.path.getsize(out), "bytes,", len(L), "files, build", b)
