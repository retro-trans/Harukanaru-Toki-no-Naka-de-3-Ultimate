"""Press keys one by one and keep a frame after each. Timing goes by display frames, so it also works while the PC is busy (emu.py play goes by the clock and can lose presses).
usage: step.py FOLDER KEYS...   up down left right circle cross triangle square l r start select, "l+r" together, wN = wait N frames, tap:X,Y, stick:left (right, up, down), - = only a picture,
title = skip to the title screen, menu = open the title menu, skip:SECONDS,ANSWERS = message skip, slot:N = from there load save N (NEW = the newest save, where the cursor starts).
Frames go to work/emulator/frames, a sheet of all of them to FOLDER/t.png. Environment: COL columns of the sheet, WF frames to wait after a key (40), MS length of a press (150)."""
import os, sys, time
from PIL import Image, ImageDraw
import emu
v = emu.v; F = "work/emulator/frames/"; n = max([int(x[:-4]) for x in os.listdir(F) if x[:-4].isdigit()] + [0]); im = []
ms, W, C, NEW = (int(os.environ.get(k, d)) for k, d in (("MS", 150), ("WF", 40), ("COL", 3), ("NEW", 6)))


def grab(k):
    global n
    n += 1; p = F + "%04d.png" % n; v.screenshot(p); im.append((k, n, Image.open(p).convert("RGB")))


def plain(*keys):
    for k in keys:
        if k[0] == "w": v.wait_frames(int(k[1:]))
        else: v.press(k, ms=ms); v.wait_frames(18)


def title():
    t = time.time()
    while emu.diff_to(emu.look(), "title") >= 9:
        assert time.time() - t < 54, "no title"
        plain("start")


def at(name, press=None, limit=30, among=("title", "menu", "load", "load_ask", "loaded")):
    """Wait for a known screen (pictures in work/emulator/refs); press a button again and again until it comes."""
    t = time.time(); k = 0
    while time.time() - t < limit:
        q = emu.look(); d, m = min((emu.diff_to(q, x), x) for x in among)
        if m == name and d < 9: return
        if press and k % 6 == 0: v.press(press, ms=ms)
        k += 1; v.wait_frames(10)
    raise SystemExit("not reached: " + name)


def slot(a):
    at("menu", "start"); at("load", "circle"); plain("w60"); d, e = (a - 1) // 6 - (NEW - 1) // 6, (a - 1) % 6 - (NEW - 1) % 6
    plain(*["down" if d > 0 else "up"] * abs(d), *["right" if e > 0 else "left"] * abs(e), "w10"); plain("circle"); at("load_ask"); plain("w20", "up", "w10"); grab("slot %d?" % a)
    plain("circle"); at("loaded"); plain("w30", "circle", "w120")


def skip(seconds, answers):
    """Message skip (R, set to Toggle) for some seconds. A screen that rests: R again, then circle; stop there once `answers` were given. Keeps a frame of every new scene and every stop."""
    from PIL import ImageChops, ImageStat
    far = lambda a, b: sum(ImageStat.Stat(ImageChops.difference(a, b)).mean) / 3
    t = time.time(); last = kept = emu.look(); rest = 0; v.press("r", ms=ms)
    while time.time() - t < seconds:
        v.wait_frames(40); q = emu.look(); rest = rest + 1 if far(q, last) < 1.2 else 0; last = q
        if far(q, kept) > 22: kept = q; grab("scene")
        if rest == 3: v.press("r", ms=ms)
        if rest == 6:
            grab("stop")
            if answers == 0: print("rests"); return
            answers -= 1; rest = 0; v.press("circle", ms=ms); v.wait_frames(40); v.press("r", ms=ms)


def sheet(path):
    w = 1920 // C; h = w * 544 // 960; s = Image.new("RGB", (1920, h * ((len(im) + C - 1) // C)))
    for i, (k, m, q) in enumerate(im): s.paste(q.resize((w, h), Image.LANCZOS), (i % C * w, i // C * h)); ImageDraw.Draw(s).text((i % C * w + 2, i // C * h), "%d %s" % (m, k), fill=(255, 0, 0))
    s.save(path); print(im[0][1], im[-1][1])


if __name__ == "__main__":
    try:
        for k in sys.argv[2:]:
            if k[0] == "w" and k[1:].isdigit(): v.wait_frames(int(k[1:])); continue
            if k == "title": title()
            elif k.startswith("skip:"): skip(*map(int, k[5:].split(",")))
            elif k == "menu": at("menu", "start"); plain("w40")
            elif k.startswith("slot:"): slot(int(k[5:]))
            elif k.startswith("stick:"): v.press(ms=ms, axes=[*{"left": (-1, 0), "right": (1, 0), "up": (0, -1), "down": (0, 1)}[k[6:]], 0, 0])
            elif k.startswith("tap:"): v.tap(*map(int, k[4:].split(",")), ms=ms)
            elif k != "-": v.press(*k.split("+"), ms=ms)
            v.wait_frames(W); grab(k)
    finally:
        if im: sheet(sys.argv[1] + "/t.png")
