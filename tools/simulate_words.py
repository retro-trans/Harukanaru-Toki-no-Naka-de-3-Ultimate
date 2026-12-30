"""Run the patched word reader and append routines in a CPU simulator.
usage: simulate_words.py     with the letter groups of the last build: checks linked words, own names and Japanese words; compares Japanese with the original program"""
import os, pickle, struct
from unicorn import *
from unicorn.arm_const import *
from elfpatch import Program
import codec, engine_patch as EP, titles
from latin_font import Font

EV, TABLE, STOP = 0x90180000, 0x90011000, 0x90000000; OWN = 0x812EB016


def machine(patched, table):
    p = Program(); patched and EP.apply(p, len(codec.LEADS)); u = Uc(UC_ARCH_ARM, UC_MODE_THUMB); u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A9)
    u.mem_map(0x81000000, 0x3000000); u.mem_map(0x90000000, 0x200000); u.mem_write(0x81000000, bytes(p.seg[0])); u.mem_write(p.base[1], bytes(p.seg[1]))
    u.mem_write(TABLE, table); u.mem_write(0x811C4CA0, struct.pack("<I", TABLE - 0x1000)); return u


def text(u, a, n=200): return bytes(u.mem_read(a, n)).split(b"\0")[0]


def call(u, fn, *a):
    u.reg_write(UC_ARM_REG_SP, 0x90170000); u.reg_write(UC_ARM_REG_LR, STOP | 1)
    for r, v in zip((UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2), a): u.reg_write(r, v)
    def strlen(u, at, n, _):
        if at == 0x81166930: u.reg_write(UC_ARM_REG_R0, len(text(u, u.reg_read(UC_ARM_REG_R0)))); u.reg_write(UC_ARM_REG_PC, u.reg_read(UC_ARM_REG_LR))
    h = u.hook_add(UC_HOOK_CODE, strlen); u.emu_start(fn | 1, STOP, count=200000); u.hook_del(h); assert u.reg_read(UC_ARM_REG_SP) == 0x90170000, "stack"
    return u.reg_read(UC_ARM_REG_R0)


if __name__ == "__main__":
    T = titles.load(); w = Font().build()[1]; ch = pickle.load(open(os.path.join(titles.ROOT if hasattr(titles, "ROOT") else ".", "work/build/chunks.pickle"), "rb"))[1]; tab = ch.table(w, lambda enc: titles.table(enc, T)); ok = True
    jp = "\u6625\u65e5".encode("cp932"), "\u671b\u7f8e".encode("cp932"), "\u82b1\u5b50".encode("cp932")
    def message(u, *parts):
        """parts: ('w', number) as the game's word handler does it, or ('own', address)"""
        u.mem_write(EV, bytes(0x1000))
        for k, x in parts:
            if k == "w":
                s = call(u, struct_target(u, 0x810386B8), 0x812ED470, x) if x >= 0x2000 else None
                if s is None: src = b"\x89\x46\x8e\xa1\x90\xec"; u.mem_write(EV + 0x228, src + b"\0"); cid = 30000 + 3000 + x
                else: call(u, struct_target(u, 0x810386C4), EV + 0x228, 0x190, s); cid = 9000 + x
                call(u, 0x810391D4, EV, EV + 0x228, cid)
            else: call(u, 0x810391D4, EV, x, 0)
        n = struct.unpack("<i", u.mem_read(EV + 0x214, 4))[0]; return bytes(u.mem_read(EV + 0x3E0, 2 * n)), struct.unpack("<%dH" % n, u.mem_read(EV + 0x890, 2 * n))
    def struct_target(u, a):
        h, l = struct.unpack("<2H", u.mem_read(a, 4)); s = h >> 10 & 1; i1 = 1 - ((l >> 13 & 1) ^ s); i2 = 1 - ((l >> 11 & 1) ^ s)
        o = s << 24 | i1 << 23 | i2 << 22 | (h & 0x3FF) << 12 | (l & 0x7FF) << 1; return a + 4 + (o - (1 << 25) if s else o)
    e, o = machine(True, tab), machine(False, tab)
    for u in (e, o): u.mem_write(OWN, jp[0] + b"\0" * 4 + jp[1] + b"\0" * 4)
    def check(name, got, want):
        global ok; ok &= got == want; print("ok  " if got == want else "BAD ", name, "" if got == want else (got, want))
    bad = 0
    for n, t in T.items():
        s = ch.encode(t); r = message(e, ("w", 0x2000 + n)); bad += r[0] != s or r[1][0] != 30000 + len(s) // 2 * 1000 + n
    check("all %d English words, text and link number" % len(T), bad, 0)
    check("Japanese word", message(e, ("w", 108)), message(o, ("w", 108)))
    check("Japanese line, own names", message(e, ("own", OWN), ("own", OWN + 8)), message(o, ("own", OWN), ("own", OWN + 8)))
    M = ("w", 0x2000 + titles.HERE)
    check("English line, own names", message(e, M, ("own", OWN + 8), M, ("own", OWN))[0], ch.encode("Nozomi") + ch.encode("Kasuga"))
    check("only the next name is English", message(e, M, ("own", OWN + 8), ("own", OWN + 8))[0], ch.encode("Nozomi") + jp[1])
    e.mem_write(OWN + 8, jp[2] + b"\0\0"); check("typed name stays", message(e, M, ("own", OWN + 8))[0], jp[2])
    print("all as expected" if ok else "PROBLEMS")
