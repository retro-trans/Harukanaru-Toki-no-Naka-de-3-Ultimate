"""Event-script bytecode: tokenizer shared by the extractor, importer and checks.

Address space (flat, 24-bit): 0..0x67000 lives in EVENTHED.DAT at +0x6800,
0x67000.. lives in EVENTSCE.DAT at the same offset. Grammar from eboot 0x81038330.
"""
import os, struct

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ORIG = os.path.join(ROOT, "work/source/original")
HTAB, HLEN = 0x6800, 0x67000
U8 = {0x24, 0x26, 0x3F, 0x40, 0x5C}
U16 = {0x23, 0x25, 0x3B, 0x3C, 0x44, 0x45, 0x46, 0x47, 0x5B, 0x5D}


def load(base=ORIG):
    h = open(base + "/EV/EVENTHED.DAT", "rb").read()
    s = open(base + "/EV/EVENTSCE.DAT", "rb").read()
    return h[:HTAB], h[HTAB:HTAB + HLEN] + s[HLEN:]


def tokens(d, a, end):
    """Yield (addr, opcode, operand). String operand is bytes; no-op bytes have operand None."""
    while a < end:
        c = d[a]
        if c == 0x20:
            n = d[a + 1]; yield a, c, d[a + 2:a + 2 + n]; a += 2 + n
        elif c in U8: yield a, c, d[a + 1]; a += 2
        elif c in U16: yield a, c, d[a + 1] | d[a + 2] << 8; a += 3
        elif c == 0x7E: yield a, c, int.from_bytes(d[a + 1:a + 4], "little"); a += 4
        else: yield a, c, None; a += 1
