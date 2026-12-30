"""Wrap a patched ELF in an unencrypted SELF (same layout as vita-make-fself), for Vita3K and rePatch.
usage: fself.py IN.elf OUT.bin"""
import struct, sys

HLEN = 0x1000


def make(elf, authid=0x2F00000000000001):
    po = struct.unpack_from("<I", elf, 28)[0]; n = struct.unpack_from("<H", elf, 44)[0]
    ph = [struct.unpack_from("<8I", elf, po + 32 * i) for i in range(n)]
    pad = lambda x: (x + 15) & ~15
    app = 0x80; eh = 0xA0; pho = pad(eh + 0x34); sec = pad(pho + 32 * n); ver = sec + 32 * n; ctl = ver + 16
    h = bytearray(HLEN)
    c5 = struct.pack("<4I", 5, 0x110, 1, 0) + bytes(0x100); c6 = struct.pack("<4I", 6, 0x110, 1, 0) + struct.pack("<I", 1) + bytes(0xFC)
    c7 = struct.pack("<4I", 7, 0x50, 0, 0) + bytes(0x40); c = c5 + c6 + c7
    struct.pack_into("<4sIHHI14Q", h, 0, b"SCE\0", 3, 0xC0, 1, 0x600, HLEN, len(elf), HLEN + len(elf), 0, 4, app, eh, pho, 0, sec, ver, ctl, len(c), 0)
    struct.pack_into("<QIIQQ", h, app, authid, 0, 8, 1 << 48, 0)
    e = bytearray(elf[:0x34]); struct.pack_into("<I", e, 28, 0x34); h[eh:eh + 0x34] = e
    for i, p in enumerate(ph):
        struct.pack_into("<8I", h, pho + 32 * i, *p)
        struct.pack_into("<4Q", h, sec + 32 * i, HLEN + p[1], p[4], 1, 2)          # stored, plain
    struct.pack_into("<4I", h, ver, 1, 0, 16, 0); h[ctl:ctl + len(c)] = c
    return bytes(h) + bytes(elf)


if __name__ == "__main__": open(sys.argv[2], "wb").write(make(open(sys.argv[1], "rb").read()))
