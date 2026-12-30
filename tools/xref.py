"""Find code referencing constants, or branches to an address. usage: xref.py HEXADDR..."""
import sys
import elf
ls = elf.listing(); c = list(elf.constants(ls))
for t in sys.argv[1:]:
    t = int(t, 16)
    print(hex(t), "const", [hex(a) for a, v in c if v in (t, t | 1)][:40],
          "call", [hex(a) for a, _, m, o in ls if m[0] == "b" and o.endswith("#0x%x" % t)][:40])
