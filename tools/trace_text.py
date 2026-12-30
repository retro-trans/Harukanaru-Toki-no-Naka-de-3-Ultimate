"""Debug build: log every call to the text drawing routines in a ring buffer.
usage: trace_text.py build        write the traced program into the project emulator
       trace_text.py read        summarise callers seen in the last 256 calls (emulator running)
       build --unique            keep the latest call of every caller instead (then: read --unique)
       trace_text.py restore      put the original program back"""
import collections, json, os, shutil, struct, sys
from elfpatch import Program, ROOT
from fself import make
from trace_draw import slide
APP = os.path.join(ROOT, "work/emulator/vita3k/portable/fs/ux0/app/PCSG00992/eboot.bin")
META = os.path.join(ROOT, "work/emulator/trace.json")
HOOKS = {1: 0x810C46BA, 2: 0x810C4896, 3: 0x810C4AC4, 4: 0x810C4DC0, 5: 0x810C40B8}


UNIQUE = "--unique" in sys.argv                 # one entry per caller instead of the last 256 calls
if UNIQUE: del HOOKS[4], HOOKS[5]


def hook(p, ring, n, va):
    orig = bytes(p.seg[0][va - p.base[0]:][:4]); assert orig[:2] == b"\x2d\xe9", orig.hex()
    c = p.code("push {r0-r5}; mrs r5, apsr\n@r4,0x%x\n" % ring + ("ldr r3,[r4]; add r3,#1; uxtb r3,r3; str r3,[r4]; " if not UNIQUE else "lsrs r3, lr, #1; eor r3, r3, r3, lsr #7; uxtb r3, r3; ") + "add r4,#16; add r4,r4,r3,lsl #4; "
               "movs r3,#%d; str r3,[r4]; str lr,[r4,#4]; ldr r3,[r0]; str r3,[r4,#8]; str r2,[r4,#12]; msr apsr_nzcvq,r5; pop {r0-r5}" % n, "trace")
    q = p.code(orig); assert q == c + len(p.log[-2][2]), 'hook split'; r = p.code("b.w #0x%x" % (va + 4)); assert r == q + 4
    p.org(va, "b.w #0x%x" % c)


def add(p):
    """Add the tracing hooks to a program that already carries other patches."""
    p.caves = []                                         # each hook is made of pieces that must stay next to each other
    ring = p.bss(16 + 256 * 16)
    for n, va in HOOKS.items(): hook(p, ring, n, va)
    json.dump({"ring": ring}, open(META, "w"))


def main(a):
    if a[0] == "restore": shutil.copy(os.path.join(ROOT, "work/source/original/eboot.bin"), APP); return
    if a[0] == "build":
        p = Program(); add(p)
        if os.path.exists(APP): os.chmod(APP, 0o666)
        d = make(p.save(os.path.join(ROOT, "work/source/bin/trace.elf"))); open(APP, "wb").write(d); return
    from emu import v
    ring = json.load(open(META))["ring"] + slide()
    d = b""; v.pause()
    for i in range(0, 4112, 256):
        d += bytes.fromhex(v.debug("memory", address=ring + i, count=min(256, 4112 - i))["hex"])
    v.resume(); C = collections.Counter(); S = {}
    for i in range(256):
        n, lr, pos, x = struct.unpack_from("<4I", d, 16 + 16 * i)
        k = (n, hex(lr - 0x1001)); C[k] += 1; S[k] = struct.pack("<I", pos), x
    if UNIQUE:
        for k in sorted(C):
            if k[0]: print("%x" % HOOKS[k[0]], "from", k[1], struct.unpack("<2h", S[k][0]), "%x" % S[k][1])
        return
    for k, c in C.most_common(): print("%x" % HOOKS.get(k[0], 0), "from", k[1], "x%d" % c, "last pos", struct.unpack("<2h", S[k][0]), "r2=%x" % S[k][1])


if __name__ == "__main__": main(sys.argv[1:])
