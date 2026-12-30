"""Press a button about once a second until a window class is on the screen: until.py CLASS[,CLASS] SECONDS [BUTTON,BUTTON...] (taken in turn). Class names as in widgets.py, or part of one."""
import contextlib, io, sys, time
import trace_draw as D, widgets as W


def shown(name):
    b = io.StringIO(); v = D.v(); v.pause()
    try:
        with contextlib.redirect_stdout(b):
            L = W.rd(W.rd(0x811C49E0 + D.slide())[0] + 0x814)[0]
            for o in (0x94, 0x98): W.walk(W.rd(L + o)[0], 1)
    except Exception as e: return False
    finally: v.resume()
    return name in b.getvalue()


if __name__ == "__main__":
    t = time.time(); keys = (sys.argv[3] if len(sys.argv) > 3 else "circle").split(","); n = 0
    while time.time() - t < float(sys.argv[2]):
        if any(map(shown, sys.argv[1].split(","))): print("shown after %.0f s" % (time.time() - t)); break
        D.v().press(keys[n % len(keys)]); n += 1; time.sleep(.7)
    else: print("not shown")
