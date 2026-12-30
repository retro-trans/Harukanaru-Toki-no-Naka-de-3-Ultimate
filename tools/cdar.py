"""DATA.BIN archive (CDAR v4): header, sorted u32 name hashes, then (offset,size,packed) triples."""
import os, struct, sys, zlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ARC = os.path.join(ROOT, "work/source/original/DATA.BIN")


class Cdar:
    def __init__(self, path=ARC):
        self.f = open(path, "rb"); m, ver, n, self.seed = struct.unpack("<4sIII", self.f.read(16))
        assert m == b"CDAR" and ver == 4
        self.hash = struct.unpack("<%dI" % n, self.f.read(4 * n))
        t = struct.unpack("<%dI" % (3 * n), self.f.read(12 * n))
        self.ent = [t[i:i + 3] for i in range(0, 3 * n, 3)]

    def raw(self, i):
        o, s, p = self.ent[i]; self.f.seek(o); return self.f.read(p or s)

    def data(self, i):
        o, s, p = self.ent[i]; b = self.raw(i); return zlib.decompress(b) if p and p != s else b


def parse(b):
    """Small archive held in memory: (seed, hashes, [(payload as stored, size, packed)])."""
    m, ver, n, seed = struct.unpack_from("<4sIII", b); assert m == b"CDAR" and ver == 4
    h = struct.unpack_from("<%dI" % n, b, 16); t = struct.unpack_from("<%dI" % (3 * n), b, 16 + 4 * n)
    return seed, h, [(b[t[i]:t[i] + (t[i + 2] or t[i + 1])], t[i + 1], t[i + 2]) for i in range(0, 3 * n, 3)]


def build(seed, hashes, ents, align, pad=b"\0"):
    n = len(hashes); pos = 16 + 16 * n; tab = []; out = [struct.pack("<4sIII", b"CDAR", 4, n, seed) + struct.pack("<%dI" % n, *hashes)]; body = []
    for d, s, p in ents:
        g = -pos % align; body.append(pad * g); pos += g; tab += [pos, s, p]; body.append(d); pos += len(d)
    return b"".join(out + [struct.pack("<%dI" % (3 * n), *tab)] + body)


def pack(d):
    z = zlib.compress(d, 6); return (z, len(d), len(z)) if len(z) < len(d) else (d, len(d), len(d))


def patch_archive(out, repl, src=ARC):
    """Copy the big archive and append replaced entries ({index: new bytes}) at its end; only those table rows change."""
    import shutil
    c = Cdar(src); n = len(c.hash); size = os.path.getsize(src); head = 16 + 16 * n; os.makedirs(os.path.dirname(out), exist_ok=True)
    if os.path.exists(out): os.chmod(out, 0o666)
    if os.path.exists(out) and os.path.getsize(out) >= size and open(out + ".base", "rb").read() == b"ok" if os.path.exists(out + ".base") else False:
        with open(out, "r+b") as f: c.f.seek(0); f.write(c.f.read(head)); f.truncate(size)       # our earlier output: only the table and the tail differ
    else: shutil.copyfile(src, out); open(out + ".base", "wb").write(b"ok")
    with open(out, "r+b") as f:
        end = f.seek(0, 2)
        for i, d in sorted(repl.items()):
            z, s, p = pack(d); at = (end + 0xFFF) & ~0xFFF; f.seek(end); f.write(bytes(at - end)); f.write(z); end = at + len(z)
            f.seek(16 + 4 * n + 12 * i); f.write(struct.pack("<3I", at, s, p))


if __name__ == "__main__":
    b = open(os.path.join(ROOT, "work/source/data/1591_40d98a14.bin"), "rb").read(); s, h, e = parse(b)
    r = bytearray(build(s, h, e, 16)); t = struct.unpack_from("<%dI" % (3 * len(h)), b, 16 + 4 * len(h)); pos = 16 + 16 * len(h)
    for i in range(0, len(t), 3): r[pos:t[i]] = b[pos:t[i]]; pos = t[i] + (t[i + 2] or t[i + 1])      # gaps hold leftover memory in the original
    print("nested unchanged rebuild equal (ignoring filler between files):", r == b)
    c = Cdar(); print("big archive: files", len(c.hash), "aligned to 0x800:", all(x[0] % 0x800 == 0 for x in c.ent))
