"""What is on the screen while a page opens: opening.py OUT.png BUTTON [SECONDS]. The game is stopped again and again; every new state of the widget list is printed with its picture number."""
import contextlib, io, os, sys, time
import trace_draw as D, widgets as W, emu
from PIL import Image, ImageDraw
v = D.v(); seen = []; pics = []; t = time.time(); v.press(sys.argv[2]); s = D.slide()
while time.time() - t < float((sys.argv + ["2"])[3] if len(sys.argv) > 3 else 2):
    v.pause(); b = io.StringIO()
    try:
        with contextlib.redirect_stdout(b):
            L = W.rd(W.rd(0x811C49E0 + s)[0] + 0x814)[0]
            for o in (0x94, 0x98): W.walk(W.rd(L + o)[0], 1)
        v.screenshot(sys.argv[1]); im = Image.open(sys.argv[1]).convert("RGB")
    finally: v.resume()
    k = [" ".join(l.split()[2:4]) + (" flags " + l.split("flags ")[1].split()[0]) for l in b.getvalue().splitlines() if "draw" in l]
    if not seen or k != seen[-1]: seen.append(k); pics.append(im); print("%d %.2f s" % (len(pics) - 1, time.time() - t), k)
    time.sleep(.03)
o = Image.new("RGB", (1440, 272 * ((len(pics) + 2) // 3))); d = ImageDraw.Draw(o)
for i, x in enumerate(pics): q = (480 * (i % 3), 272 * (i // 3)); o.paste(x.resize((480, 272)), q); d.text(q, str(i), fill=(255, 255, 0))
o.save(sys.argv[1])
