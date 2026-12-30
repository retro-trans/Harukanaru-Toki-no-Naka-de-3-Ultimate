"""Print Thumb disassembly with string/constant notes. usage: disasm.py START END"""
import sys; sys.path.insert(0, __import__("os").path.dirname(__file__))
import elf
s, e = int(sys.argv[1], 0), int(sys.argv[2], 0)
ls = [x for x in elf.listing() if s <= x[0] < e]
k = dict(elf.constants(ls))
for a, z, m, o in ls:
    n = ""
    if a in k:
        n = " ; %x" % k[a]
        if elf.isptr(k[a]):
            t = elf.cstr(k[a])[:40]
            if t and all(c >= " " for c in t): n += " " + repr(t)
    print("%x %s %s%s" % (a, m, o, n))
