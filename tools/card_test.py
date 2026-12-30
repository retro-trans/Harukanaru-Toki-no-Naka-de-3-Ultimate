"""TEST ONLY: script copy in the project emulator in which scene 9 (right after save slot 5) shows the item cards: shown, received, lost.
With "people" as 4th word and characters instead of items (26 = Yuzuru, 21 = Nozomi), a changed program shows the companion and the skill card instead; with "spells", the notice of a new spell.
Put the real script and program back with: card_test.py restore"""
import os, shutil, struct, sys
import script, dump_scene
B = os.path.join(script.ROOT, "work/build/EV"); APP = os.path.join(script.ROOT, "work/emulator/vita3k/portable/fs/ux0/app/PCSG00992/EV"); N = ("EVENTHED.DAT", "EVENTSCE.DAT")
for n in N:
    if os.path.exists(APP + "/" + n): os.chmod(APP + "/" + n, 0o666)
    shutil.copy(B + "/" + n, APP)
EB = os.path.dirname(APP) + "/eboot.bin"; os.chmod(EB, 0o666); shutil.copy(os.path.dirname(B) + "/eboot.bin", EB)
if "people" in sys.argv:
    from fself import make
    p = bytearray(open(os.path.dirname(B) + "/eboot.elf", "rb").read()); s = struct.unpack_from("<8I", p, struct.unpack_from("<I", p, 28)[0])
    for va, kind, msg in ((0x81042BB0, 3, 0x191), (0x81042B54, 2, 0x190)):        # received -> companion, lost -> skill
        o = va - s[2] + s[1]; assert p[o:o + 2] == b"\0\x20", p[o:o + 6].hex(); p[o:o + 6] = struct.pack("<HHH", 0x2000 | kind, 0xF240, 0x1100 | msg & 0xFF)
    open(EB, "wb").write(make(bytes(p)))
if "spells" in sys.argv:
    from fself import make; from keystone import Ks, KS_ARCH_ARM, KS_MODE_THUMB
    p = bytearray(open(os.path.dirname(B) + "/eboot.elf", "rb").read()); s = struct.unpack_from("<8I", p, struct.unpack_from("<I", p, 28)[0]); k = Ks(KS_ARCH_ARM, KS_MODE_THUMB)
    for va in (0x81042BB0, 0x81042B54):
        o = va - s[2] + s[1]; assert p[o:o + 2] == b"\0\x20", p[o:o + 6].hex(); end = 12; c = bytes(k.asm("mov r0, r4; nop; nop; nop; bl #0x8103ac1e", va)[0]); assert len(c) == end, len(c); p[o:o + end] = c
    open(EB, "wb").write(make(bytes(p)))
if sys.argv[1:] == ["restore"]: print("restored"); sys.exit()
h, d = script.load(os.path.dirname(B)); scene = int(sys.argv[1]); after = int(sys.argv[2]); items = list(map(int, sys.argv[3].split(",")))
a, n = dump_scene.scenes(h)[scene]; t = [x for x in script.tokens(d, a, min(a + n, len(d))) if x[1] != 0x7F]
on = 0; done = []; cmds = [(28, 2), (29, 2), (27, 1)]
for i, (p, c, v) in enumerate(t):
    if c == 0x47 and v >= after: on = 1
    if not on or c != 0x5C or not cmds: continue
    k = 0
    while t[i + 1 + k][1] == 0x5B: k += 1
    f = [x for x in cmds if x[1] == k]
    if not f or v not in (11, 12, 13, 14, 15, 16, 30, 32, 34, 45, 46, 7): continue
    cmds.remove(f[0]); it = items[len(done) % len(items)]; vals = [f[0][0], it] + [3] * (k - 1); done.append((v, vals))
    for off, val, w in [(p + 1, vals[0], 1)] + [(t[i + 1 + j][0] + 1, vals[1 + j], 2) for j in range(k)]:
        f0, o = (N[0], script.HTAB + off) if off < script.HLEN else (N[1], off)
        with open(APP + "/" + f0, "r+b") as q: q.seek(o); q.write(val.to_bytes(w, "little"))
print("changed", done)
