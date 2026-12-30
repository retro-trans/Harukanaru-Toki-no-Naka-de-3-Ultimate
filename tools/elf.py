"""Shared ELF helpers: address mapping, cached Thumb disassembly, pointer/constant xrefs."""
import os, pickle, re, struct
from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ELF = os.path.join(ROOT, "work/source/bin/eboot.elf")
TEXT, TEXT_OFF, TEXT_LEN = 0x81000000, 224, 1824540
DATA, DATA_OFF, DATA_LEN = 0x811BE000, 1824768, 47432
b = open(ELF, "rb").read()


def off(va):
    if TEXT <= va < TEXT + TEXT_LEN: return va - TEXT + TEXT_OFF
    if DATA <= va < DATA + DATA_LEN: return va - DATA + DATA_OFF
    raise ValueError(hex(va))


def va(o):
    return o - TEXT_OFF + TEXT if o < TEXT_OFF + TEXT_LEN else o - DATA_OFF + DATA


def u32(a, n=1):
    v = struct.unpack_from("<%dI" % n, b, off(a)); return v[0] if n == 1 else v


def cstr(a):
    o = off(a); return b[o:b.index(b"\0", o)].decode("cp932", "replace")


def isptr(a):
    return TEXT <= a < TEXT + TEXT_LEN or DATA <= a < DATA + DATA_LEN


def listing():
    """[(addr, size, mnemonic, ops)] for the whole text segment (linear sweep, resyncing on data)."""
    p = ELF + ".dis"
    if os.path.exists(p): return pickle.load(open(p, "rb"))
    md = Cs(CS_ARCH_ARM, CS_MODE_THUMB); md.skipdata = True
    r = [(a, s, m, o) for a, s, m, o in md.disasm_lite(b[TEXT_OFF:TEXT_OFF + TEXT_LEN], TEXT)]
    pickle.dump(r, open(p, "wb")); return r


def constants(ls):
    """Yield (addr, value) for each movw/movt pair, tracked per register."""
    lo = {}
    for a, s, m, o in ls:
        if m in ("movw", "mov.w", "movs", "mov") and "#" in o:
            r, v = o.split(", #", 1)
            try: lo[r] = int(v, 0)
            except ValueError: pass
        elif m == "movt":
            r, v = o.split(", #"); yield a, (int(v, 0) << 16) | (lo.get(r, 0) & 0xFFFF)
