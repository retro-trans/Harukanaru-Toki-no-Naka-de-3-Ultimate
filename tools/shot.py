"""Archive captured frames in the current playtest gallery.
usage: shot.py STAGE FRAME SCREEN ROUTE [BUG RESULT NOTE] [-- FRAME SCREEN ROUTE ...]"""
import os, subprocess, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); G = os.path.expanduser("~/.claude/skills/playtest-retro-trans-game/scripts/gallery.py")
run = os.path.join(R, open(os.path.join(R, "work/playtests/current")).read().strip()); build = open(os.path.join(run, "build")).read().strip(); a = sys.argv[1:]; stage = a.pop(0)
for g in " ".join(x.replace(" ", "\1") for x in a).split(" -- "):
    f, screen, route, *b = [x.replace("\1", " ") for x in g.split(" ")]
    c = [sys.executable, G, run, "add", os.path.join(R, "work/emulator/frames/%04d.png" % int(f)), "--stage", stage, "--screen", screen, "--build", build, "--route", route]
    if b: c += ["--bug", b[0], "--result", b[1], "--note", b[2]]
    r = subprocess.run(c, capture_output=True, text=True); print(f, screen, "ok" if not r.returncode else r.stderr[-300:])
