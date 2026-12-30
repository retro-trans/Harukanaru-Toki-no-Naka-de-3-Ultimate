"""Measure screens: do the steps, then store picture, widgets and every distinct draw of the last frames. Needs a build with --tracedraw.
usage: survey.py NAME STEPS... [:: NAME STEPS...]   -> work/ui/survey/NAME.png and NAME.txt (steps as in emu.py play)"""
import contextlib, io, os, struct, subprocess, sys
import trace_draw as D, widgets as W
from elfpatch import ROOT
OUT = os.path.join(ROOT, "work/ui/survey"); os.makedirs(OUT, exist_ok=True)


def shot(name):
    b = io.StringIO()
    with contextlib.redirect_stdout(b):
        s = D.slide(); D.v().pause(); L = W.rd(W.rd(0x811C49E0 + s)[0] + 0x814)[0]
        for o in (0x94, 0x98): print("list %x" % o); W.walk(W.rd(L + o)[0], 1)
        seen = set()
        for e in D.read()[-700:]:
            n, lr, x0, y0, x1, y1, c, tw, th = struct.unpack_from("<2I4hI2H", e); uv = struct.unpack_from("<4f", e, 24); lr -= 0x1001; k = (n, lr, x0, y0, x1, y1)
            if not n or lr == 0x810C438A or k in seen: continue
            seen.add(k)
            if n < 4: print("%s %x (%d,%d)-(%d,%d) %dx%d c=%08x tex %dx%d uv %s" % (" RQV"[n], lr, x0, y0, x1, y1, x1 - x0, y1 - y0, c, tw, th, " ".join("%d" % round(u * q) for u, q in zip(uv, (tw, th, tw, th)))))
            else: print("text %x (%d,%d) %s" % (lr, x0, y0, "sideways digits horizontal".split()[n - 4]))
    open(os.path.join(OUT, name + ".txt"), "w", encoding="utf8").write(b.getvalue())


if __name__ == "__main__":
    for part in " ".join(sys.argv[1:]).split(" :: "):
        name, *steps = part.split(); subprocess.run([sys.executable, os.path.join(ROOT, "tools/emu.py"), "play", os.path.join(OUT, name + ".all.png"), *steps, "-"], stdout=subprocess.DEVNULL)
        from PIL import Image
        im = Image.open(os.path.join(OUT, name + ".all.png")); im.load(); os.remove(os.path.join(OUT, name + ".all.png")); D.v().screenshot(os.path.join(OUT, name + ".png")); shot(name)
        t = open(os.path.join(OUT, name + ".txt"), encoding="utf8").read(); print(name, " ".join(l.split()[3] for l in t.splitlines() if " draw " in l and l.startswith("  ") and l[2] != " "))
