"""TEST ONLY: script copy in the project emulator in which save slot 5 (scene 9, text 17) goes on in another scene: text 17 of that scene, then a jump to the wanted place. Stop the emulator first.
usage: scene_test.py SCENE [RECORD: the part this line belongs to, such as s019:0; default the start of the scene]   |   scene_test.py restore"""
import os, struct, sys
import script, script_text
APP = os.path.join(script.ROOT, "work/emulator/vita3k/portable/fs/ux0/app/PCSG00992/EV"); B = os.path.join(script.ROOT, "work/build")
F = {n: bytearray(open(B + "/EV/" + n, "rb").read()) for n in ("EVENTHED.DAT", "EVENTSCE.DAT")}


def scene(base, n):
    h, d = script.load(base); a, z = (struct.unpack_from("<I", h, t + 4 * n)[0] for t in (0x3C0C, 0x4A4C)); return a, list(script.tokens(d, a, a + z))


if sys.argv[1] != "restore":
    n = int(sys.argv[1]); to, new = scene(B, n)
    if len(sys.argv) > 2:                                       # markers keep their order, texts do not keep their length: count markers in the original
        want = next(r for r in script_text.records() if r["id"] == sys.argv[2])["jp"].split("{")[0].encode("cp932"); old = scene(script.ORIG, n)[1]; k = -1
        for p, c, v in old:
            if c == 0x47: k += 1
            if c == 0x20 and v and want.startswith(v[:len(want)]): break
        else: sys.exit("record not found")
        to = [q for q, c, v in new if c == 0x47][k]
        # most lines sit in subroutines (call = 40 20 7E address, then a marker): go to the call of the last one that starts before the record
        calls = [(old[i + 1][2], sum(c == 0x47 for _, c, _ in old[:i])) for i in range(len(old) - 1) if old[i][1:] == (0x40, 32) and old[i + 1][1] == 0x7E]
        sub = max((x for x, _ in calls if x <= p), default=None)
        if sub: m = next(m for x, m in calls if x == sub); marks = [i for i, t in enumerate(new) if t[1] == 0x47]; to = next(new[i][0] for i in range(marks[m], 0, -1) if new[i][1:] == (0x40, 32))
    at = next(p for p, c, v in new if c == 0x47 and v == 17) + 3; h = F["EVENTHED.DAT"]
    for t in (0x3C0C, 0x4A4C): h[t + 36:t + 40] = h[t + 4 * n:t + 4 * n + 4]
    code = b"\x40\x09\x7e" + to.to_bytes(3, "little")
    f, o = ("EVENTHED.DAT", script.HTAB + at) if at < script.HLEN else ("EVENTSCE.DAT", at); F[f][o:o + 6] = code; print("slot 5 goes on at %x" % to)
for n, b in F.items():
    if os.path.exists(APP + "/" + n): os.chmod(APP + "/" + n, 0o666)
    open(APP + "/" + n, "wb").write(b)
