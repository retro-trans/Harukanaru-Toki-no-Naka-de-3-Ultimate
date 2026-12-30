"""Boot the project emulator once with config overrides and report whether it survives.
usage: emu_try.py SECONDS OUT.png [key=value ...]   (only touches the project copy)"""
import os, re, subprocess, sys, time
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); E = os.path.join(R, "work/emulator/vita3k")
sys.path.insert(0, E)
from vita3k_headless import Vita3K
s = open(os.path.join(R, "work/emulator/config.base.yml"), encoding="utf8").read()
for kv in sys.argv[3:]:
    k, v = kv.split("=", 1); s, n = re.subn(r"(?m)^%s:.*" % re.escape(k), lambda m: k + ": " + v, s); assert n, k
open(os.path.join(E, "portable/config.yml"), "w", encoding="utf8").write(s)
p = subprocess.Popen([E + "/Vita3K.exe", "--headless", "-r", "PCSG00992", "--api-port", "18820"], cwd=E, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
t = time.time(); v = Vita3K(port=18820); st = None
while time.time() - t < float(sys.argv[1]) and p.poll() is None:
    time.sleep(1)
    try: st = v.status()
    except Exception: pass
print(sys.argv[3:], "alive" if p.poll() is None else "DIED", round(time.time() - t, 1), "s", st and st.get("frame"))
if p.poll() is None:
    try: v.screenshot(sys.argv[2])
    except Exception as e: print("shot", e)
    try: v.stop()
    except Exception as e: print("stop", e)
    try: p.wait(8)
    except subprocess.TimeoutExpired: p.kill()
