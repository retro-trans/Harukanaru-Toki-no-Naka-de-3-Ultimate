"""Log every picture and text the game draws, in order. usage: build.py --install --tracedraw, then trace_draw.py [N] (emulator running): prints the last frame; trace_draw.py --chain HEX...: who called.
Each line: what, caller, corners on screen, colour, size of the picture, part of the picture used."""
import json, os, struct, sys
from elfpatch import ROOT, FAR
META = os.path.join(ROOT, "work/emulator/trace_draw.json"); N = 1024; DEEP = 128                 # DEEP: words of the stack kept with every draw


def add(p):
    R = p.bss(32 + N * 48); T = R + 16; K = p.bss(N * 4 * DEEP)
    head = "push {r0-r7}; mrs r7, apsr\n@r4,0x%x\nldr r5,[r4]; adds r6, r5, #1; ubfx r6, r6, #0, #10; str r6,[r4]; push {r4,r5}\n@r6,0x%x\nadd r6,r6,r5,lsl #%d; add r4, sp, #40; add.w r5, r4, #%d\nk: ldr r7,[r4],#4; str r7,[r6],#4; cmp r4, r5; blo k; pop {r4,r5}; mrs r7, apsr; add r5,r5,r5,lsl #1; add r4,r4,r5,lsl #4; adds r4,#32; movs r5,#%%d; strd r5,lr,[r4]; " % (R, K, 9, 4 * DEEP)
    tail = "\n@r5,0x%x\nldr r5,[r5]; str r5,[r4,#20]; msr apsr_nzcvq,r7; pop {r0-r7}; " % T
    def hook(va, n, body, orig, size):
        c = p.far(head % n + body + tail + orig + "; b.w #0x%x" % (va + size), "trace"); p.org(va, "b.w #0x%x" % c, size=size)
    rect = "ldr r5,[r1]; ldr r6,[r1,#4]; bfi r5,r6,#16,#16; str r5,[r4,#8]; ldr r5,[r1,#%d]; ldr r6,[r1,#%d]; bfi r5,r6,#16,#16; str r5,[r4,#12]; str r3,[r4,#16]; ldr r5,[r2]; str r5,[r4,#24]; ldr r5,[r2,#4]; str r5,[r4,#28]; ldr r5,[r2,#%d]; str r5,[r4,#32]; ldr r5,[r2,#%d]; str r5,[r4,#36]"
    hook(0x811584D4, 1, rect % (8, 12, 8, 12), "mov ip, sp; push.w {r0,r1,r2,r3}", 6)
    hook(0x81160CF0, 2, rect % (24, 28, 24, 28), "mov ip, sp; push.w {r0,r1,r2,r3}", 6)
    hook(0x8115C460, 3, rect % (24, 28, 24, 28), "push.w {r4, r5, r6, r7, r8, lr}", 4)
    c = p.far("cbz r2, z; push {r0,r1}\n@r0,0x%x\nldr r1,[r2,#0x1e]; str r1,[r0]; pop {r0,r1}\nz: push.w {r4, r5, r6, r7, r8, sb, sl, fp, lr}; b.w #0x81128a4c" % T, "trace"); p.org(0x81128A48, "b.w #0x%x" % c)
    txt = "ldr r5,[r0]; str r5,[r4,#8]; ldr r5,[sp,#36]; str r5,[r4,#12]; str r3,[r4,#16]"
    for n, va in ((4, 0x810C46BA), (5, 0x810C4896), (6, 0x810C4AC4)):
        d = bytes(p.seg[0][va - p.base[0]:][:4]); w = struct.unpack("<I", d)[0]
        if n < 6 and d[1] >> 3 == 0x1E and d[3] & 0xD0 == 0x90:                             # already a b.w to our own routine: go there afterwards
            h, l = struct.unpack("<2H", d); s = h >> 10 & 1; j1 = l >> 13 & 1; j2 = l >> 11 & 1; o = s << 24 | (1 ^ j1 ^ s) << 23 | (1 ^ j2 ^ s) << 22 | (h & 0x3FF) << 12 | (l & 0x7FF) << 1
            o -= (o & 1 << 24) << 1; to = va + 4 + o; c = p.far(head % n + txt + tail + "; b.w #0x%x" % to, "trace"); p.org(va, "b.w #0x%x" % c)
        elif n == 6 and d == bytes.fromhex("2de9f04f"): hook(va, n, txt, "push.w {r4,r5,r6,r7,r8,sb,sl,fp,lr}", 4)
        else: print("trace: no hook at %x (%s)" % (va, d.hex()))
    json.dump({"ring": R, "stack": K}, open(META, "w"))


def slide():
    """Distance between the data addresses used by our tools and the running program (from the emulator's log)."""
    t = [l for l in open(os.path.join(ROOT, "work/emulator/vita3k/portable/vita3k.log"), encoding="utf8", errors="replace") if "Loaded module segment 1 @" in l and "eboot.bin" in l][-1]
    return int(t.split("@ [0x")[1][:8], 16) - 0x811BE000


def v():
    from emu import v as x
    return x


def read(hold=0):
    a = json.load(open(META))["ring"] + slide(); n = 32 + N * 48; d = b""; v().pause()
    for i in range(0, n, 4096): d += bytes.fromhex(v().debug("memory", address=a + i, count=min(4096, n - i))["hex"])
    hold or v().resume(); k = read.k = struct.unpack_from("<I", d)[0]; return [d[32 + 48 * ((k + i) % N):][:48] for i in range(N)]


def chain(i):
    """Return addresses found on the stack of draw i, as "address(start of its function)"."""
    import elf, funcs
    d = bytes.fromhex(v().debug("memory", address=json.load(open(META))["stack"] + slide() + i * 4 * DEEP, count=4 * DEEP)["hex"]); o = []
    for w in struct.unpack("<%dI" % DEEP, d):
        a = w - 0x1001
        if w & 1 and 0x81038000 <= a < 0x81160000:
            h, l = struct.unpack("<2H", elf.b[elf.off(a - 4):][:4])
            if (h & 0xF800 == 0xF000 and l & 0xC000 == 0xC000) or l & 0xFF87 == 0x4780: o.append("%x(%x)" % (a, funcs.start(a)))
    return o


def main(a):
    if "--chain" in a:                                                                      # call chain of the last draw made by each caller given
        E = read(1); want = {int(x, 16) for x in a if x != "--chain"}; seen = set()
        for i in range(N - 1, -1, -1):
            lr = struct.unpack_from("<I", E[i], 4)[0] - 0x1001
            if lr in want and lr not in seen: seen.add(lr); print("%x:" % lr, " ".join(chain((read.k + i) % N)))
        v().resume(); return
    E = read(); K = [e[:16] for e in E]; per = next((q for q in range(8, N) if K[-q:] == K[-2 * q:-q]), None) or int(a[0] if a else 300)
    print("frame of %d draws" % per)
    for e in E[-per:]:
        n, lr, x0, y0, x1, y1, c, tw, th = struct.unpack_from("<2I4hI2H", e); uv = struct.unpack_from("<4f", e, 24); lr -= 0x1001
        if n in (1, 2, 3): print("%s %x  (%d,%d)-(%d,%d) %dx%d  c=%08x  tex %dx%d  uv %s" % (" RQV"[n], lr, x0, y0, x1, y1, x1 - x0, y1 - y0, c, tw, th, " ".join("%d" % round(u * s) for u, s in zip(uv, (tw, th, tw, th)))))
        elif n: print("%s %x  (%d,%d)" % ("text", lr, x0, y0), "sideways digits horizontal".split()[n - 4])


if __name__ == "__main__": main(sys.argv[1:])
