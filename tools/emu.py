"""Control the project emulator (headless, volume 0, port 18820).
usage: emu.py start | stop | save NAME | load NAME | status
       emu.py play OUT.png STEP...    press each step, then write a contact sheet of the results;
                                  every original frame is kept as work/emulator/frames/NNNN.png (number shown on the sheet)
         STEP: button[+button], tap:X,Y, rear:X,Y, wait:SECONDS, see:SCREEN (wait for a known screen in work/emulator/refs), or '-' (screenshot only)
       emu.py skip OUT.png [SECONDS] [ANSWERS]   turn on message skip (R), keep a frame at every scene change, stop when the screen rests (a choice or menu)
                                  after pressing circle on ANSWERS resting screens
       emu.py mash OUT.png [SECONDS]   press circle about once a second (battles, results), keep a frame at every scene change
       emu.py read OUT.png [SECONDS] [ANSWERS]   read line by line: wait until the text rests, keep every frame, press circle; the sheet shows the text areas.
                                  stops after SECONDS, or at a choice (screen unchanged after two presses) once ANSWERS choices were confirmed
       emu.py ref NAME            remember the current screen under NAME (work/emulator/refs)
       emu.py intro [SCREEN]      from a fresh start: go to the first story scene (or stop at title, menu, name, birthday)
Only ever stops the Vita3K.exe inside this project."""
import json, os, subprocess, sys, time
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); E = os.path.join(R, "work/emulator/vita3k"); PORT = 18820
PIDF = os.path.join(R, "work/emulator/pid"); sys.path.insert(0, E)
from vita3k_headless import Vita3K
v = Vita3K(port=PORT)


def alive():
    try: return v.status()
    except Exception: return None


def stop():
    if alive():
        try: v.stop()
        except Exception: pass
        time.sleep(1.5)
    exe = os.path.normpath(E + "/Vita3K.exe").replace("\\", "\\\\")
    subprocess.run(["powershell", "-NoProfile", "-Command", "Get-CimInstance Win32_Process -Filter \"Name='Vita3K.exe'\" | Where-Object { $_.ExecutablePath -eq '%s' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }" % exe.replace("\\\\", "\\")], capture_output=True)


REF = os.path.join(R, "work/emulator/refs")


def look():
    """The current screen as a 48x27 picture."""
    from PIL import Image
    p = os.path.join(R, "work/emulator/look.png")
    for i in range(40):                                                     # nothing has been drawn right after a start
        try: v.screenshot(p); break
        except RuntimeError: time.sleep(.5)
    return Image.open(p).convert("RGB").resize((48, 27), Image.BOX)


def diff_to(im, name):
    from PIL import Image, ImageChops, ImageStat
    return sum(ImageStat.Stat(ImageChops.difference(im, Image.open(os.path.join(REF, name + ".png")))).mean) / 3


def main(a):
    if a[0] == "start":
        stop()
        subprocess.Popen([E + "/Vita3K.exe", "--headless", "-r", "PCSG00992", "--api-port", str(PORT), *a[1:]], cwd=E,
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=0x00000208)
        for _ in range(40):
            time.sleep(.5)
            if alive(): break
        print("started" if alive() else "no answer")
    elif a[0] == "stop": stop(); print("stopped")
    elif a[0] == "status": print(json.dumps(alive())[:600])
    elif a[0] == "save": print(v.save_state(a[1]))
    elif a[0] == "load": print(v.load_state(a[1]))
    elif a[0] == "ref": os.makedirs(REF, exist_ok=True); look().save(os.path.join(REF, a[1] + ".png")); print("saved", a[1])
    elif a[0] == "intro":
        # what to press on each known screen (anything else, such as logos and help pages: circle after the menu, start before it)
        KEY = dict(title="start", menu="circle", name="start", name_ok="circle", birthday="circle", birthday_ok="circle"); seen = ""; t = time.time(); goal = (a + ["class"])[1]
        while time.time() - t < 50:
            now = min(((diff_to(im, n), n) for im in [look()] for n in list(KEY) + ["class"]))
            if now[0] < 9:
                if now[1] == goal: print(goal, "after %.0f s" % (time.time() - t)); return
                seen = now[1]
            if now[1] == "menu" and now[0] < 9 and os.path.exists(os.path.join(E, "portable/fs/ux0/user/00/savedata/PCSG00992/DATA.BIN")):
                v.press("right"); time.sleep(.4); v.press("right"); time.sleep(.4); v.press("right"); time.sleep(.4); v.press("right"); time.sleep(.4); v.press("left"); time.sleep(.4)     # cursor starts on Continue once a save exists
            v.press(KEY[now[1]] if now[0] < 9 else "circle" if seen not in ("", "title") else "start"); time.sleep(0.8)
        print("stopped at", now); sys.exit(1)
    elif a[0] == "skip":
        from PIL import Image, ImageChops, ImageDraw, ImageStat
        F = os.path.join(R, "work/emulator/frames"); num = max([int(x.split(".")[0]) for x in os.listdir(F)] + [0]); keep = []; t = rest = time.time(); last = kept = None; v.press("r"); again = 0; ans = int((a + ["45", "0"])[3]) if len(a) > 3 else 0
        while time.time() - t < float((a + ["45"])[2]) and time.time() - rest < (9 if ans else 5):
            time.sleep(.7); p = os.path.join(R, "work/emulator/look.png"); v.screenshot(p); im = Image.open(p).convert("RGB"); sm = im.resize((48, 27), Image.BOX); df = lambda x: 99 if x is None else sum(ImageStat.Stat(ImageChops.difference(sm, x)).mean) / 3
            if df(last) > 2.2: rest = time.time(); again = 0
            elif time.time() - rest > 2 + 2 * again and again < 1: v.press("r"); again += 1             # R is a toggle: it may have been on already
            if ans and time.time() - rest > 4:
                if len(keep) < 24 and df(kept) > 4: num += 1; im.save(os.path.join(F, "%04d.png" % num)); keep.append((num, im)); kept = sm
                v.press("circle"); ans -= 1; rest = time.time(); again = 0
            last = sm
            if df(kept) > 14 and len(keep) < 24: num += 1; im.save(os.path.join(F, "%04d.png" % num)); keep.append((num, im)); kept = sm
        num += 1; im.save(os.path.join(F, "%04d.png" % num)); keep.append((num, im)); o = Image.new("RGB", (1440, 272 * ((len(keep) + 2) // 3))); d = ImageDraw.Draw(o)
        for i, (k, x) in enumerate(keep): q = (480 * (i % 3), 272 * (i // 3)); o.paste(x.resize((480, 272)), q); d.rectangle((*q, q[0] + 30, q[1] + 12), fill=(0, 0, 0)); d.text((q[0] + 3, q[1]), "%04d" % k, fill=(255, 255, 0))
        o.save(a[1]); print("rested" if time.time() - rest >= 5 else "time is up", "after %.0f s, last frame %04d" % (time.time() - t, num))
    elif a[0] == "mash":
        from PIL import Image, ImageChops, ImageDraw, ImageStat
        F = os.path.join(R, "work/emulator/frames"); num = max([int(x.split(".")[0]) for x in os.listdir(F)] + [0]); keep = []; t = time.time(); kept = None
        while time.time() - t < float((a + ["45"])[2]):
            p = os.path.join(R, "work/emulator/look.png"); v.screenshot(p); im = Image.open(p).convert("RGB"); sm = im.resize((48, 27), Image.BOX)
            if (kept is None or sum(ImageStat.Stat(ImageChops.difference(sm, kept)).mean) / 3 > 9) and len(keep) < 29: num += 1; im.save(os.path.join(F, "%04d.png" % num)); keep.append((num, im)); kept = sm
            v.press("circle"); time.sleep(.9)
        num += 1; im.save(os.path.join(F, "%04d.png" % num)); keep.append((num, im)); o = Image.new("RGB", (1440, 272 * ((len(keep) + 2) // 3))); d = ImageDraw.Draw(o)
        for i, (k, x) in enumerate(keep): q = (480 * (i % 3), 272 * (i // 3)); o.paste(x.resize((480, 272)), q); d.rectangle((*q, q[0] + 30, q[1] + 12), fill=(0, 0, 0)); d.text((q[0] + 3, q[1]), "%04d" % k, fill=(255, 255, 0))
        o.save(a[1])
    elif a[0] == "read":
        from PIL import Image, ImageChops, ImageDraw, ImageStat
        F = os.path.join(R, "work/emulator/frames"); num = max([int(x.split(".")[0]) for x in os.listdir(F)] + [0]); keep = []; t = time.time(); p = os.path.join(R, "work/emulator/look.png"); BOX = (100, 340, 860, 500)
        df = lambda x, y: 99 if x is None or y is None else sum(ImageStat.Stat(ImageChops.difference(x, y)).mean) / 3
        def rest(limit=2.2):
            last = None; q = time.time(); same = 0
            while True:
                v.screenshot(p); im = Image.open(p).convert("RGB"); c = im.crop(BOX); same = same + 1 if df(c, last) < .35 else 0; last = c
                if same >= 2 or time.time() - q > limit: return im
                time.sleep(.12)
        prev = None; stuck = 0; ans = int((a + ["45", "0"])[3]) if len(a) > 3 else 0
        while time.time() - t < float((a + ["45"])[2]):
            im = rest(); c = im.crop(BOX)
            if df(c, prev) > .5: num += 1; im.save(os.path.join(F, "%04d.png" % num)); keep.append((num, im)); stuck = 0
            else: stuck += 1
            prev = c
            if stuck >= 12:
                if not ans: break
                ans -= 1; stuck = 0
            v.press("circle"); time.sleep(.25)
        if keep:
            W, H = 440, 150; o = Image.new("RGB", (W * 3, H * ((len(keep) + 2) // 3))); d = ImageDraw.Draw(o)
            for i, (k, x) in enumerate(keep): q = (W * (i % 3), H * (i // 3)); o.paste(x.crop((60, 270, 940, 512)).resize((W, 121 + 29)), q); d.rectangle((*q, q[0] + 30, q[1] + 12), fill=(0, 0, 0)); d.text((q[0] + 3, q[1]), "%04d" % k, fill=(255, 255, 0))
            o.save(a[1])
        print("frames", len(keep), "last", num, "after %.0f s" % (time.time() - t), "stopped at a still screen" if stuck >= 12 else "")
    elif a[0] == "play":
        from PIL import Image
        from PIL import ImageDraw
        im = []; F = os.path.join(R, "work/emulator/frames"); os.makedirs(F, exist_ok=True); num = max([int(x.split(".")[0]) for x in os.listdir(F)] + [0])
        for k in a[2:]:
            if k.startswith("wait:"): time.sleep(float(k[5:])); continue
            if k.startswith("see:"):                                          # until this known screen is shown (loading time varies a lot)
                t = time.time()
                while diff_to(look(), k[4:]) > {"see:menu": 2.4, "see:slot1": 6, "see:newest": 6}.get(k, 1.5):
                    if time.time() - t > 100: print("never saw", k[4:]); sys.exit(1)
                    time.sleep(.5)
                continue
            if k.startswith("tap:"): v.tap(*map(int, k[4:].split(",")))
            elif k.startswith("rear:"): v.tap(*map(int, k[5:].split(",")), rear=True)
            elif k != "-": v.press(*k.split("+"))
            time.sleep(1.0); num += 1; p = os.path.join(F, "%04d.png" % num); v.screenshot(p); im.append((num, Image.open(p).convert("RGB")))
        n = len(im); c = 1 if n == 1 else 2; w, h = (960, 544) if n < 3 else (640, 363)
        o = Image.new("RGB", (w * c, h * ((n + c - 1) // c)))
        d = ImageDraw.Draw(o)
        for i, (k, x) in enumerate(im):
            q = (w * (i % c), h * (i // c)); o.paste(x.resize((w, h)), q); d.rectangle((*q, q[0] + 30, q[1] + 12), fill=(0, 0, 0)); d.text((q[0] + 3, q[1]), "%04d" % k, fill=(255, 255, 0))
        o.save(a[1])


if __name__ == "__main__": main(sys.argv[1:])
