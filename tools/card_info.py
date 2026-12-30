"""Picture sizes and kind of the info card (CEvInfoWindow) that is on the screen now."""
import contextlib, io
import trace_draw as D, widgets as W
s = D.slide(); v = D.v(); v.pause()
try:
    b = io.StringIO()
    with contextlib.redirect_stdout(b):
        L = W.rd(W.rd(0x811C49E0 + s)[0] + 0x814)[0]
        for o in (0x94, 0x98): W.walk(W.rd(L + o)[0], 1)
    for l in b.getvalue().splitlines():
        if "draw 81045c3e" not in l: continue
        w = int(l.split()[0], 16); print(l.split()[:4], "pictures +38 +3c", end=" ")
        for o in (0x38, 0x3C):
            p = W.rd(w + o)[0]
            if not p: print("none", end=" "); continue
            q = W.rd(W.rd(W.rd(p + 4)[0] + 0xC)[0])[0]; a = W.rd(q + 0x1C)[0]; c = W.rd(q + 0x20)[0]; print("%dx%d" % (a >> 16, c & 0xFFFF), end=" ")
        print("| words +140..+158", ["%x" % W.rd(w + o)[0] for o in range(0x140, 0x15C, 4)])
finally: v.resume()
