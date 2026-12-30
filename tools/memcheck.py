"""Compare the program loaded in the running emulator with work/build/eboot.elf, allowing for relocated words.
usage: memcheck.py            (emulator running)"""
import bisect, sys
from elfpatch import Program, ROOT
from emu import v

p = Program(ROOT + "/work/build/eboot.elf"); d = bytes(p.seg[0]); live = {o for (s, o), r in p.relocs.items() if s == 0 and r[0]}
m = b""; v.pause()
try:
    for i in range(0, len(d), 4096):
        r = v.debug("memory", address=0x81001000 + i, count=min(4096, len(d) - i)); m += bytes.fromhex(r["hex"])
finally: v.resume()
bad = [i for i in range(min(len(m), len(d))) if m[i] != d[i] and not any(i - k in live for k in range(4))]
runs = []
for i in bad:
    if runs and i - runs[-1][1] < 8: runs[-1][1] = i
    else: runs.append([i, i])
# expected: the emulator fills in the system import stubs and applies its own sound patch (portable/patch)
runs = [r for r in runs if not 0x81165500 <= p.base[0] + r[0] < 0x81167200 and p.base[0] + r[0] not in (0x810CFA9C, 0x810CFB4C)]
print("checked %d bytes, unexpected differences: %d places" % (len(m), len(runs)))
for a, b in runs[:20]: print("%x file %s memory %s" % (p.base[0] + a, d[a & ~1:b + 1].hex()[:60], m[a & ~1:b + 1].hex()[:60]))
