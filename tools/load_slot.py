"""Restart the project emulator and load a save: load_slot.py SLOT (1 to 36). Waits for each screen to rest, so a slow start does not lose key presses."""
import sys, time, subprocess; import emu
from PIL import ImageChops, ImageStat
LIST = "SelectPlayData"; v = emu.v; slot = int(sys.argv[1])
def rest(still=1.2, limit=20, thr=1.5):
    t = q = time.time(); last = None
    while time.time() - t < limit:
        im = emu.look()
        if last is None or sum(ImageStat.Stat(ImageChops.difference(im, last)).mean) / 3 > thr: q = time.time()
        elif time.time() - q > still: return
        last = im; time.sleep(.2)
def press(*k):
    for x in k: v.press(x, ms=150); v.wait_frames(36)        # by game frames: a busy PC lost presses timed by the clock
import until


def opened(name, limit=25):
    t = time.time()
    while time.time() - t < limit:
        if until.shown(name): return True
        time.sleep(.5)
    return False


for i in range(3):
    subprocess.run([sys.executable, emu.__file__, "start"], stdout=subprocess.DEVNULL)
    try: emu.main(["intro", "title"])
    except (TimeoutError, OSError, SystemExit) as e: print("again:", e); continue
    press("start"); time.sleep(2); rest(); press("circle")
    if not opened(LIST): print("no list"); continue
    time.sleep(3); rest(2.5)
    r, c = divmod(slot - 1, 6); r0, c0 = divmod((int(sys.argv[2]) if len(sys.argv) > 2 else 5) - 1, 6)          # the cursor starts on the newest save
    press(*(["down"] * ((r - r0) % 6)), *((["right"] * (c - c0)) if c > c0 else ["left"] * (c0 - c)))
    press("circle"); rest(); press("up", "circle"); time.sleep(5); rest(2); press("circle"); time.sleep(4); rest(2)
    if not until.shown(LIST): print("loaded", slot); break
    print("still in the list")
