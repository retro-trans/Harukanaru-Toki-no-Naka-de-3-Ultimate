"""PS Vita GXT textures: parse and decode to images.
usage: gxt.py FILE OUTDIR"""
import os, struct, sys
import numpy as np
from PIL import Image

TYPES = {0: "swizzled", 0x60000000: "linear", 0x80000000: "tiled", 0xA0000000: "swizzled_any", 0x0C000000: "strided"}


class Gxt:
    def __init__(self, b):
        self.b = b
        m, self.ver, n, self.doff, self.dsize, self.np4, self.np8, _ = struct.unpack_from("<4s7I", b)
        assert m == b"GXT\0" and self.ver == 0x10000003, (m, hex(self.ver))
        self.tex = []
        for i in range(n):
            off, size, pal, flags, typ, fmt, wh, mips = struct.unpack_from("<8I", b, 0x20 + 32 * i)
            self.tex.append(dict(off=off, size=size, pal=pal, flags=flags, type=typ, fmt=fmt & 0xFF000000, swz=fmt & 0xFFFF, w=wh & 0xFFFF, h=wh >> 16, mips=mips))
        end = self.doff + self.dsize
        self.p8 = end - self.np8 * 1024; self.p4 = self.p8 - self.np4 * 64      # palettes close the file, 4bpp ones first

    def palette(self, t):
        n, o = (16, self.p4 + 64 * t["pal"]) if t["fmt"] == 0x94000000 else (256, self.p8 + 1024 * (t["pal"] - self.np4 if t["pal"] >= self.np4 else t["pal"]))
        return np.frombuffer(self.b, np.uint8, n * 4, o).reshape(n, 4)

    def indices(self, i):
        """Raw 4/8-bit index plane of a linear palettised texture."""
        t = self.tex[i]; w, h = t["w"], t["h"]; st = (w + 7) & ~7
        a = np.frombuffer(self.b, np.uint8, t["size"], t["off"])
        if t["fmt"] == 0x94000000:
            a = np.stack([a & 15, a >> 4], 1).reshape(-1)
        return a[:st * h].reshape(h, st)[:, :w]

    def image(self, i):
        t = self.tex[i]; w, h = t["w"], t["h"]
        if t["fmt"] in (0x94000000, 0x95000000) and t["type"] == 0x60000000:
            p = self.palette(t); p = p[:, [2, 1, 0, 3]] if t["swz"] & 0x7000 == 0x1000 else p      # stored B,G,R,A
            if t["swz"] & 0x7000 == 0x5000: p = p[:, [2, 1, 0, 3]].copy(); p[:, 3] = 255                     # no transparency: the fourth byte is not used
            return Image.fromarray(p[self.indices(i)], "RGBA")
        if t["fmt"] == 0x0C000000 and t["type"] == 0x60000000:
            a = np.frombuffer(self.b, np.uint8, ((w + 7) & ~7) * h * 4, t["off"]).reshape(h, -1, 4)[:, :w]
            return Image.fromarray(a.copy(), "RGBA")
        if t["fmt"] == 0x98000000 and t["type"] == 0x60000000:
            a = np.frombuffer(self.b, np.uint8, ((w + 7) & ~7) * h * 3, t["off"]).reshape(h, -1, 3)[:, :w, ::-1] if t["swz"] & 0x7000 == 0x1000 else np.frombuffer(self.b, np.uint8, ((w + 7) & ~7) * h * 3, t["off"]).reshape(h, -1, 3)[:, :w]
            return Image.fromarray(a.copy(), "RGB").convert("RGBA")
        raise ValueError("format %08x type %08x" % (t["fmt"], t["type"]))


if __name__ == "__main__":
    g = Gxt(open(sys.argv[1], "rb").read()); os.makedirs(sys.argv[2], exist_ok=True)
    for i, t in enumerate(g.tex):
        print(i, {k: hex(v) if k in ("off", "size", "type", "fmt", "swz", "flags") else v for k, v in t.items()})
        g.image(i).save(os.path.join(sys.argv[2], "%03d.png" % i))
