"""Run one patched routine in a CPU simulator, with the drawing calls recorded instead of executed.
usage: simulate.py            checks the horizontal text routine with English, Japanese, digits and icons"""
import os, struct, sys
from unicorn import *
from unicorn.arm_const import *
from elfpatch import Program, ROOT
import codec, engine_patch as EP

DRAW, HALF, FULL = 0x810C40B8, 0x810C3E84, 0x810BAC58; STOP = 0x90000000
REGS = [getattr(sys.modules["unicorn.arm_const"], "UC_ARM_REG_R%d" % i) for i in range(4, 12)]


def run(fn, args, stack, mem, table, patched=True):
    p = Program(); patched and EP.apply(p, len(codec.LEADS)); u = Uc(UC_ARCH_ARM, UC_MODE_THUMB); u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A9)
    u.mem_map(0x81000000, 0x3000000); u.mem_map(0x90000000, 0x200000); u.mem_write(0x81000000, bytes(p.seg[0])); u.mem_write(p.base[1], bytes(p.seg[1]))
    u.mem_write(0x90010000, bytes(0x1000) + table); u.mem_write(0x811C4CA0, struct.pack("<I", 0x90010000))
    for a, d in mem.items(): u.mem_write(a, d)
    sp = 0x90100000; u.mem_write(sp, struct.pack("<%dI" % len(stack), *stack)); u.reg_write(UC_ARM_REG_SP, sp); u.reg_write(UC_ARM_REG_LR, STOP | 1)
    for i, v in enumerate(args): u.reg_write([UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3][i], v)
    for i, r in enumerate(REGS): u.reg_write(r, 0xAAAA0000 + i)
    log = []; u.reg_write(UC_ARM_REG_C1_C0_2, 0xF00000); u.reg_write(UC_ARM_REG_FPEXC, 0x40000000)

    def hook(u, a, n, _):
        if a in (DRAW, HALF):
            r = struct.unpack("<4h", u.mem_read(u.reg_read(UC_ARM_REG_R0), 8)); log.append((("half", "draw")[a == DRAW], r, hex(u.reg_read(UC_ARM_REG_R2)), hex(u.reg_read(UC_ARM_REG_R1)), u.reg_read(UC_ARM_REG_R3)))
            u.reg_write(UC_ARM_REG_R0, 1); u.reg_write(UC_ARM_REG_PC, u.reg_read(UC_ARM_REG_LR))
    u.hook_add(UC_HOOK_CODE, hook)
    try: u.emu_start(fn | 1, STOP, count=2000000)
    except UcError as e: print("FAULT", e, "pc", hex(u.reg_read(UC_ARM_REG_PC)), [hex(u.reg_read(r)) for r in REGS])
    kept = all(u.reg_read(r) == 0xAAAA0000 + i for i, r in enumerate(REGS)) and u.reg_read(UC_ARM_REG_SP) == sp
    return log, kept


if __name__ == "__main__":
    from latin_font import Font
    w = Font().build()[1]; ch = codec.Chunks(["Hello there "] * 5); s = ch.encode("Hello there Q") + "В名".encode("cp932") + b"12\0"
    log, kept = run(0x810C4AC4, (0x90001000, 0x90001010, 0x90001020, 0xFFFFFFFF), (0x90001100, 8),
                    {0x90001000: struct.pack("<2h", 100, 50), 0x90001010: struct.pack("<2h", 28, 28), 0x90001020: struct.pack("<2h", 14, 28), 0x90001100: s}, ch.table(w))
    for x in log: print(*x)
    print("registers and stack restored:", kept)
    # Japanese text must be drawn exactly as the original routine draws it
    J = "\u30b2\u30fc\u30e0\u4e2d\u3001\u300c\u30bb\u30fc\u30d6\u300d\u3063\u30c3\uff08\uff09\u3002\u2026\uff01".encode("cp932") + b"12:\0"; out = []
    for q in (False, True):
        m = {0x90001000: struct.pack("<2h", 100, 50), 0x90001010: struct.pack("<2h", 28, 28), 0x90001020: struct.pack("<2h", 14, 28), 0x90001100: J}
        out.append(run(0x810C4AC4, (0x90001000, 0x90001010, 0x90001020, 0xFFFFFFFF), (0x90001100, 8), m, ch.table(w), q)[0])
    for a, b in zip(*out): print("same" if a == b else "DIFFERENT", a, "" if a == b else b)
    print("Japanese drawn as in the original:", out[0] == out[1])
