"""List the widgets on the screen of the running game: drawing routine, class, rectangle. Use it to find the names and places for tools/turn.py. usage: widgets.py"""
import struct
import elf
from trace_draw import slide, v


def rd(a, n=1): return struct.unpack("<%dI" % n, bytes.fromhex(v().debug("memory", address=a, count=4 * n)["hex"]))


def name(t):
    try: return elf.cstr(elf.u32(elf.u32(t - 4) + 4))
    except Exception: return "?"


def walk(n, dep=0):
    c = rd(n + 8)[0]; k = 0
    while c and k < 200:
        w = rd(c, 14); t = w[0] - 0x1000
        try: d = elf.u32(t + 0x2C) & ~1
        except Exception: d = 0
        h = [x - 65536 if x > 32767 else x for y in w[4:14] for x in (y & 0xFFFF, y >> 16)]
        print("  " * dep + "%08x draw %x %s" % (c, d, name(t)), "flags %x" % (h[0] & 0xFFFF), h[2:]); walk(c, dep + 1); c = w[3]; k += 1


if __name__ == "__main__":
    s = slide(); v().pause()
    try:
        L = rd(rd(0x811C49E0 + s)[0] + 0x814)[0]
        for o in (0x94, 0x98): print("list %x" % o); walk(rd(L + o)[0], 1)
    finally: v().resume()
