"""Runs the routine that puts a message into the rows of the dialogue bubble (810A527E) in a CPU simulator, with lines shorter than, as long as and longer than a row."""
import os, sys, struct, itertools
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, "tools")
import codec, engine_patch as EP
from elfpatch import Program, FAR
from unicorn import *
from unicorn.arm_const import *
p = Program(); EP.apply(p, len(codec.LEADS)); u = Uc(UC_ARCH_ARM, UC_MODE_THUMB); base = p.base[0]; code = bytes(p.seg[0])
u.mem_map(base, 0x4000000); u.mem_write(base, code); u.mem_map(base + FAR, 0x200000); u.mem_write(base + FAR, code)
OBJ, STK, END = 0xA0000000, 0xB0000000, 0xC0000000
for a in (OBJ, STK, END): u.mem_map(a, 0x20000)
R = [UC_ARM_REG_R4, UC_ARM_REG_R5, UC_ARM_REG_R6, UC_ARM_REG_R7, UC_ARM_REG_R8, UC_ARM_REG_R9, UC_ARM_REG_R10, UC_ARM_REG_R11]; n = 0
for sizes in itertools.chain.from_iterable(itertools.product((1, 7, 13, 14), repeat=k) for k in (1, 2, 3)):
    want = []; T = b""; ids = []; c = 0
    for i, m in enumerate(sizes):
        row = [0x8861 + c + j for j in range(m)]; want.append(row); c += m; T += (b"\n\0" if i else b"") + b"".join(struct.pack(">H", x) for x in row)
        ids += ([0] if i else []) + [30000 + x - 0x8800 for x in row]
    TXT, A, B, I, D = OBJ + 0x4000, OBJ + 0x5000, OBJ + 0x5100, OBJ + 0x5200, OBJ + 0x5400
    u.mem_write(OBJ, bytes(0x6000)); u.mem_write(TXT, T); u.mem_write(I, struct.pack("<%dH" % len(ids), *ids)); u.mem_write(D, struct.pack("<%dH" % len(ids), *ids))
    sp = STK + 0x10000; u.mem_write(sp, struct.pack("<2I", I, D)); u.reg_write(UC_ARM_REG_SP, sp); u.reg_write(UC_ARM_REG_LR, END | 1)
    for x, v in zip((UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3), (OBJ, TXT, A, B)): u.reg_write(x, v)
    for x in R: u.reg_write(x, 0x11110000)
    u.emu_start(0x810A527F, END, count=100000); assert u.reg_read(UC_ARM_REG_PC) == END and u.reg_read(UC_ARM_REG_SP) == sp and all(u.reg_read(x) == 0x11110000 for x in R)
    for i in range(3):
        g = bytes(u.mem_read(OBJ + 0x166 + 28 * i, 28)); got = []
        for j in range(0, 28, 2):
            if not g[j]: break
            got.append(g[j] << 8 | g[j + 1])
        assert got == (want[i] if i < len(want) else []), (sizes, i, got)
        for off in (0x112, 0xBE):
            d = struct.unpack("<14H", bytes(u.mem_read(OBJ + off + 28 * i, 28))); assert all(d[j] == 30000 + x - 0x8800 for j, x in enumerate(got)), (sizes, i, "ids")
    assert struct.unpack("<I", bytes(u.mem_read(OBJ + 0x2A4, 4)))[0] == c; assert bytes(u.mem_read(OBJ + 0x1BA, 84)) == bytes(84); n += 1
print("%d messages: every line in its own row, no empty rows" % n)
