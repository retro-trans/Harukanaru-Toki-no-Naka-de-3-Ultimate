"""Runs the name routines of the patched program in a CPU simulator: type every test name letter by letter, read it back, delete it, join it with the other name."""
import os, sys
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, "tools")
import codec, engine_patch as EP, name_codes as NC
from elfpatch import Program, FAR
from unicorn import *
from unicorn.arm_const import *
p = Program(); EP.apply(p, len(codec.LEADS)); at = {}
for a, _, d, note in p.log: at.setdefault(note, []).append(a)
u = Uc(UC_ARCH_ARM, UC_MODE_THUMB); base = p.base[0]; code = bytes(p.seg[0])
# added code follows the original; addresses above FAR stand for it and are put right by relocations in the real file: here its data is there twice
u.mem_map(base, 0x4000000); u.mem_write(base, code); u.mem_map(base + FAR, 0x200000); u.mem_write(base + FAR, code)
for k in at: at[k] = [a - FAR if a >= base + FAR else a for a in at[k]]
OBJ, STK = 0xA0000000, 0xB0000000
u.mem_map(OBJ, 0x100000); u.mem_map(STK, 0x20000); u.mem_map(0xC0000000, 0x1000)
sound = [0]
def hook(uc, a, size, _):
    if a == 0x810D0A60: sound[0] += 1; uc.reg_write(UC_ARM_REG_PC, uc.reg_read(UC_ARM_REG_LR))
u.hook_add(UC_HOOK_CODE, hook, begin=0x810D0A60, end=0x810D0A62)
def call(note, *r, k=0):
    for x, v in zip((UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3), r): u.reg_write(x, v & 0xFFFFFFFF)
    u.reg_write(UC_ARM_REG_SP, STK + 0x10000); u.reg_write(UC_ARM_REG_LR, 0xC0000001); keep = [0x11110000 + i for i in range(8)]
    R = [UC_ARM_REG_R4, UC_ARM_REG_R5, UC_ARM_REG_R6, UC_ARM_REG_R7, UC_ARM_REG_R8, UC_ARM_REG_R9, UC_ARM_REG_R10, UC_ARM_REG_R11]
    for x, v in zip(R, keep): u.reg_write(x, v)
    u.emu_start(at[note][k] | 1, 0xC0000000, count=20_000_000)
    assert u.reg_read(UC_ARM_REG_PC) == 0xC0000000, note; assert u.reg_read(UC_ARM_REG_SP) == STK + 0x10000, note
    assert [u.reg_read(x) for x in R] == keep, note; v = u.reg_read(UC_ARM_REG_R0); return v - (v >> 31 << 32)
K = OBJ + 0x47800
def idx(v=None):
    if v is not None: u.mem_write(K - 4, v.to_bytes(4, "little"))
    return int.from_bytes(u.mem_read(K - 4, 4), "little")
runs = NC.table()
def text(b):
    o = ""
    for i in range(0, len(b) - 1, 2):
        l, t = b[i], b[i + 1]
        if not l: break
        if l == 0x88 and t >= 0x40: o += chr((l << 8 | t) - 0x8820)
        else: j = NC.LEADS.index(l) * 256 + t * 4; o += runs[j:j + 4].rstrip(b"\0").decode()
    return o
def cells(first, k): return b"".join(bytes(u.mem_read(K - 18 + 2 * (first + i), 2))[::-1] for i in range(k))
bad = []; most = 0
for names, first, k in ((NC.FAMILY, 0, 3), (NC.GIVEN, 3, 4)):
    for s in [x.capitalize() for x in names] + ["O'Brien", "Anne-Lou", "ABCDEFGH", "Zqxwvkjx"]:
        u.mem_write(K - 18, bytes(14)); idx(first); got = ""
        for c in s:
            q = sound[0]; r = call("names: add a letter", OBJ, 0x8820 + ord(c)); assert r == 1
            if sound[0] == q: got += c
            else: break
            assert text(cells(first, k)) == got, (s, got, text(cells(first, k))); assert first <= idx() < first + k
        if got != s: bad.append((s, got))
        assert len(got) >= min(len(s), 2 * k) or not s.isalpha() or s.isupper(), (s, got)
        r = call("names: letters of a field", K - 18 + 2 * first, k, OBJ); assert r == len(got)
        while got:
            got = got[:-1]; u.mem_write(OBJ, got.encode() + b"\0"); assert call("names: letters to cells", OBJ, OBJ + 32, k) == 1
            assert text(b"".join(bytes(u.mem_read(OBJ + 32 + 2 * i, 2))[::-1] for i in range(k))) == got
u.mem_write(K - 18, (0x8250).to_bytes(2, "little") + bytes(12)); idx(1); assert call("names: add a letter", OBJ, 0x8861) == 0      # beside other characters: as in the original
assert call("names: add a letter", OBJ, 0x82A0) == 0
print("%d names typed; too long: %s" % (len(NC.FAMILY + NC.GIVEN), bad))

# both names together
def put(a, t, k):
    u.mem_write(OBJ, t.encode() + b"\0"); call("names: letters to cells", OBJ, OBJ + 32, k); b = b"".join(bytes(u.mem_read(OBJ + 32 + 2 * i, 2))[::-1] for i in range(k)); u.mem_write(a, b.rstrip(b"\0") + b"\0"); return len(b.rstrip(b"\0"))
for f, g in (("Smith", "Anna"), ("Rodriguez", "Elizabeth"), ("O'Brien", "Mary-Ann"), ("Li", "Bo")):
    a = put(0x812EB016, f, 3); b = put(0x812EB01E, g, 4); assert a <= 6 and b <= 8
    r = call("names: full name") & 0xFFFFFFFF; got = text(bytes(u.mem_read(r, 40)) + bytes(2)); assert got == g + " " + f, got
u.mem_write(0x812EB016, "山田".encode("cp932") + b"\0"); u.mem_write(0x812EB01E, "花子".encode("cp932") + b"\0"); assert call("names: full name") == 0          # Japanese names stay as they are
print("full names: fine")
