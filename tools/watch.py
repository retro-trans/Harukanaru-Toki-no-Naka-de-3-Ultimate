"""Skip through a scene and measure every window class that has not been measured yet. Needs a build with --tracedraw.
usage: watch.py SECONDS [circle]   (circle: also press Circle when nothing changes)   -> work/ui/survey/w_CLASS.png and .txt"""
import contextlib, glob, io, os, sys, time
import trace_draw as D, widgets as W, survey as S


def classes():
    b = io.StringIO()
    with contextlib.redirect_stdout(b):
        L = W.rd(W.rd(0x811C49E0 + D.slide())[0] + 0x814)[0]
        for o in (0x94, 0x98): W.walk(W.rd(L + o)[0], 1)
    return [l.split()[3] for l in b.getvalue().splitlines() if " draw " in l]


known = {"15CTransitionBase"}
for f in glob.glob(os.path.join(S.OUT, "*.txt")): known |= {l.split()[3] for l in open(f, encoding="utf8") if " draw " in l and len(l.split()) > 3}
t = time.time(); v = D.v(); v.press("r"); last = None; same = 0
while time.time() - t < float(sys.argv[1]):
    try: v.pause(); c = classes()
    except Exception as e: print(repr(e)[:120], flush=True); c = last or []
    finally: v.resume()
    new = [x for x in c if x not in known]
    if new:
        v.press('r'); time.sleep(.4); n = "w_" + new[0].lstrip("0123456789N"); v.screenshot(os.path.join(S.OUT, n + ".png")); S.shot(n); v.resume(); v.press('r'); known |= set(new); print("%.0f s" % (time.time() - t), n, new, flush=True)
    same = same + 1 if c == last else 0; last = c
    if same > 5 and "circle" in sys.argv: v.press("circle"); same = 0
    time.sleep(.25)
