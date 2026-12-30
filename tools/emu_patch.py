"""Write the Vita3K-only boot fix to the project emulator's patch folder.

Vita3K reports its own (PC-side) structure sizes from sceNgsRackGetRequiredMemorySize, so the
sound library's area (0xD3F0 bytes inside a static object) overflows by 0x5EE0 and wipes the object
after it. This gives that area its own malloc'd memory. Real consoles do not need it, and it must
never go into the game patch itself.
"""
import os
from keystone import Ks, KS_ARCH_ARM, KS_MODE_THUMB
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CAVE, SITE, MALLOC = 0x810CFA9C, 0x810CFB4C, 0x811668F0     # CAVE = exception cleanup code, not reached
ks = Ks(KS_ARCH_ARM, KS_MODE_THUMB)
asm = lambda s, a: bytes(ks.asm(s, a)[0])
cave = asm("push {r3, lr}; add.w r0, r3, #16; blx #0x%x; add.w r2, r0, #15; bic r2, r2, #15; pop {r3, pc}" % MALLOC, CAVE)
assert CAVE + len(cave) <= 0x810CFADC
site = asm("bl #0x%x" % CAVE, SITE); assert len(site) == 4
out = os.path.join(R, "work/emulator/vita3k/portable/patch/PCSG00992.txt")
with open(out, "w", newline="\n") as f:
    f.write("# Vita3K only: sound memory size fix (tools/emu_patch.py)\n[eboot.bin]\n")
    for a, d in ((CAVE, cave), (SITE, site)):
        f.write("0:0x%X %s\n" % (a - 0x81000000, " ".join("0x%02X" % x for x in d)))
print(open(out).read())
