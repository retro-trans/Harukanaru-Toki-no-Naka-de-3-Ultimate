"""Patch the game's relocatable program (ELF) safely.

Program(): loads work/source/bin/eboot.elf (decrypted original, never modified).
  p.org(va, asm|bytes)   overwrite original code/data; refuses to touch relocated words unless drop=True
  p.code(asm)            append code to the free tail of the code segment, returns its address
  p.cave(a, b)           hand replaced original code back as space for p.code()
  p.data(bytes) / p.bss(n)   append initialised data / zeroed space to the data segment, returns the address
  p.load(reg, va)        asm text for movw/movt of an address; relocation is added automatically (code() and org())
  p.far(asm|bytes)       the same as code(), but in the grown part of the code segment (GROW bytes; the data segment is moved up to make room)
  p.save(path)
All addresses are ELF addresses. The code tail has 0x8E4 bytes up to the original place of the data segment. What comes after it would have the same
addresses as the data, so it is written with FAR added: far code is assembled there and branches between the two are corrected in asm().
"""
import os, re, struct
from keystone import Ks, KS_ARCH_ARM, KS_MODE_THUMB

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "work/source/bin/eboot.elf")
FAR, GROW = 0x09000000, 0x20000
SIZES = {2: 4, 38: 4, 47: 4, 48: 4, 43: 4, 44: 4, 10: 4, 3: 4, 41: 4, 42: 4, 28: 4, 29: 4}
import capstone
cs = capstone.Cs(capstone.CS_ARCH_ARM, capstone.CS_MODE_THUMB)
ks = Ks(KS_ARCH_ARM, KS_MODE_THUMB)


class Program:
    def __init__(self, path=SRC):
        b = open(path, "rb").read()
        self.eh = bytearray(b[:0x34]); n = struct.unpack_from("<H", b, 44)[0]; po = struct.unpack_from("<I", b, 28)[0]
        self.ph = [list(struct.unpack_from("<8I", b, po + 32 * i)) for i in range(n)]
        self.seg = [bytearray(b[p[1]:p[1] + p[4]]) for p in self.ph]
        self.base = [p[2] for p in self.ph[:2]]
        self.code_limit = self.base[1] - self.base[0]
        self.tail = len(self.seg[0]); self.data0 = len(self.seg[1]); self.bss0 = self.ph[1][5]
        self.caves = []; self.dead = {}; self.extra = bytearray(); self.bss_n = 0; self.new = []; self.log = []
        self.relocs = {}                       # (segment, offset) -> (code, entry location)
        for s in (2, 3): self._parse(s)
        self._varimports()

    def _varimports(self):
        """References to imported variables (the stack guard): the loader writes their address straight into the code."""
        g = lambda f, va: struct.unpack_from(f, self.seg[self.where(va)[0]], self.where(va)[1])
        entry = struct.unpack_from("<I", self.eh, 24)[0]; mi = self.base[entry >> 30] + (entry & 0x3FFFFFFF); a, end = (self.base[entry >> 30] + x for x in g("<2I", mi + 0x2C))
        self.varref = {}                       # address of a patched instruction -> list it belongs to
        self.varlist = {}                      # list address -> entries
        while a < end:
            size, _, _, nf, nv = g("<5H", a)
            if nv:
                table = g("<I", a + (0x28 if size == 0x34 else 0x20))[0]
                for i in range(nv):
                    l = g("<I", table + 4 * i)[0]; n = g("<I", l)[0] >> 4 & 0xFFFFFF; o = l + 4; es = []
                    while o < l + n:
                        w = g("<I", o)[0]; k = {1: 8, 2: 12}[w & 15]; at = self.base[w >> 4 & 15] + g("<I", o + 4)[0]
                        es.append((at, bytes(self.seg[self.where(o)[0]][self.where(o)[1]:][:k]))); self.varref[at] = l; o += k
                    self.varlist[l] = es
            a += size

    def _parse(self, s):
        d, o = self.seg[s], 0
        while o < len(d):
            w = struct.unpack_from("<I", d, o)[0]; f = w & 15
            if f == 0:
                add, off = struct.unpack_from("<II", d, o + 4); code, code2, dist = w >> 8 & 255, w >> 20 & 255, w >> 28; ps = w >> 16 & 15
                self.relocs[ps, off] = (code, s, o, 0)
                if code2: self.relocs[ps, off + dist * 2] = (code2, s, o, 1)
                o += 12
            elif f == 1:
                w2 = struct.unpack_from("<I", d, o + 4)[0]; off = w >> 20 | (w2 & 0x3FF) << 12
                self.relocs[w >> 16 & 15, off] = (w >> 8 & 255, s, o, 0); o += 8
            else: raise ValueError("reloc format %d" % f)

    def where(self, va):
        if va >= self.base[0] + FAR: return 0, va - FAR - self.base[0]
        s = 1 if va >= self.base[1] else 0
        return s, va - self.base[s]

    # address loads are written as "@reg,0xVA" lines and become movw/movt plus a relocation
    def load(self, reg, va): return "@%s,0x%x" % (reg, va)

    def asm(self, text, at):
        out = bytearray(); fix = []; lines = [x.strip() for x in re.split(r"[;\n]", text) if x.strip()]
        plain = []; marks = []
        for l in lines:
            if l[0] == "@":
                r, v = l[1:].split(","); v = int(v, 16)
                plain.append("L_fix%d: movw %s, #0x%x" % (len(marks), r, v & 0xFFFF)); plain.append("movt %s, #0x%x" % (r, v >> 16)); marks.append(v)
            else:                                               # branch targets: keep the real distance between normal and far code
                here = at >= self.base[0] + FAR
                def go(m):
                    t = int(m[0][1:], 16); there = t >= self.base[0] + FAR
                    return "#0x%x" % (t + (FAR if here and not there else -FAR if there and not here else 0))
                plain.append(re.sub(r"#0x8[0-9a-fA-F]{7}\b", go, l) if re.match(r"(\w+:\s*)?(b|cbn?z)", l) else l)
        try: code = bytes(ks.asm("; ".join(plain), at)[0])
        except Exception:
            names = set(re.findall(r"\b([A-Za-z_]\w*):", " ".join(plain)))
            for l in plain:                                 # name the line that does not assemble
                t = re.sub(r"^\w+:\s*", "", l)
                if not t or t.startswith("it") or any(re.search(r"\b%s$" % n, t) for n in names) or re.match(r"\w+(ge|gt|eq|ne)\b", t): continue
                try: ks.asm(t, at)
                except Exception as e: print("bad line:", t, e)
            raise
        code = self._jumps(plain, at, code)
        # find the marked pairs by re-assembling the prefix of each one
        for i, v in enumerate(marks):
            k = next(j for j, l in enumerate(plain) if l.startswith("L_fix%d:" % i))
            labels = {m for l in plain[:k] for m in re.findall(r"\b([A-Za-z_]\w*):", l)}
            pos = self._offset(plain, k, at, code)
            fix.append((at + pos, v))
        return code, fix

    def _jumps(self, plain, at, code):
        """The assembler wraps a jump that is too long for its form without a word: check that every jump arrives at its label.
        It also forgets to move jumps and calls to fixed addresses when it makes an earlier jump longer: those are corrected."""
        ins = list(cs.disasm(code, at)); lab = {}; todo = []; far = []; k = 0
        for l in plain:
            while m := re.match(r"([A-Za-z_]\w*):\s*", l): lab[m[1]] = k; l = l[m.end():]
            if not l: continue
            if l[0] == ".": return code
            m = re.match(r"(b[a-z]*(?:\.w)?|cbn?z)\s+(?:\w+,\s*)?([A-Za-z_]\w*)$", l)
            if m and not re.match(r"bl?x|bic|bf|bkpt", m[1]): todo.append((k, m[2], l))
            m = re.match(r"(b[a-z]*(?:\.w)?)\s+#(0x8[0-9a-fA-F]{7})$", l)
            if m: far.append((k, m[1], int(m[2], 16), l))
            k += 1
        if k != len(ins): raise ValueError("cannot check the jumps: %d lines, %d instructions" % (k, len(ins)))
        for i, name, l in todo:
            if name not in lab: raise ValueError("unknown label: " + l)
            to = ins[lab[name]].address if lab[name] < len(ins) else at + len(code); got = int(ins[i].op_str.split("#")[-1], 16)
            if got != to: raise ValueError("jump too long: %s (%d bytes)" % (l, to - ins[i].address))
        code = bytearray(code); self.shifted = getattr(self, "shifted", 0)
        for i, m, to, l in far:
            q = ins[i]
            if int(q.op_str.split("#")[-1], 16) == to: continue
            d = bytes(ks.asm("%s #0x%x" % (m, to), q.address)[0]); n = list(cs.disasm(d, q.address))[0]
            if len(d) != q.size or int(n.op_str.split("#")[-1], 16) != to: raise ValueError("cannot correct " + l)
            code[q.address - at:q.address - at + len(d)] = d; self.shifted += 1
        return bytes(code)

    def _offset(self, plain, k, at, code):
        probe = plain[:k] + ["Lprobe_%d: b Lprobe_%d" % (k, k)] + plain[k:]
        c2 = bytes(ks.asm("; ".join(probe), at)[0])
        i = c2.find(b"\xfe\xe7")
        cands = [j for j in range(0, len(c2) - 1, 2) if c2[j:j + 2] == b"\xfe\xe7"]
        for j in cands:
            if (code[j] & 0xF0) == 0x40 and code[j + 1] in (0xF2, 0xF6): return j
        raise ValueError("cannot place relocation")

    def _addreloc(self, fix):
        for at, v in fix:
            ps, off = self.where(at); ss, add = self.where(v)
            self.new.append(struct.pack("<III", 0 | ss << 4 | 47 << 8 | ps << 16 | 48 << 20 | 2 << 28, add, off))

    def org(self, va, what, drop=False, size=None, note=""):
        d, fix = self.asm(what, va) if isinstance(what, str) else (bytes(what), []); assert not any(a <= va < b for a, b in getattr(self, "gone", [])), "%x is in reused space" % va
        if size is not None:
            assert len(d) <= size, "%x: %d > %d" % (va, len(d), size)
            d += b"\x00\xbf" * ((size - len(d)) // 2)
        s, o = self.where(va)
        for k in [k for k in self.relocs if k[0] == s and o - 3 <= k[1] < o + len(d)]:
            if not drop: raise ValueError("%x overlaps a relocation at %x" % (va, self.base[s] + k[1]))
            code, rs, ro, half = self.relocs.pop(k); self.dead.setdefault((rs, ro), set()).add(half)
        for at in [at for at in self.varref if va - 3 <= at < va + len(d)]:
            if not drop: raise ValueError("%x overlaps a variable reference at %x" % (va, at))
            l = self.varref.pop(at); self.varlist[l] = [e for e in self.varlist[l] if e[0] != at]; self.varchanged = getattr(self, "varchanged", set()) | {l}
        assert o + len(d) <= len(self.seg[s]); self.log.append((va, bytes(self.seg[s][o:o + len(d)]), d, note))
        self.seg[s][o:o + len(d)] = d; self._addreloc(fix); return len(d)

    def cave(self, a, b, note=""):
        """Original code from a up to b is no longer reached: reuse it for new code."""
        s, o = self.where(a); assert not any(x < b and a < x + len(d) for x, _, d, _ in self.log), "%x: already patched" % a; self.org(a, b"\x00\xbf" * ((b - a) // 2), drop=True, note=note or "unused code"); self.caves.append([a + 3 & ~3, b]); self.gone = getattr(self, "gone", []) + [(a, b)]

    def code(self, text, note=""):
        for c in self.caves:                               # reclaimed space first
            at = c[0]; d, fix = self.asm(text, at) if isinstance(text, str) else (bytes(text), [])
            if at + len(d) <= c[1]:
                s, o = self.where(at); self.seg[s][o:o + len(d)] = d; self._addreloc(fix); self.log.append((at, b"", d, note)); c[0] = at + len(d) + 3 & ~3; return at
        self.tail = self.tail + 3 & ~3; at = self.base[0] + self.tail; d, fix = self.asm(text, at) if isinstance(text, str) else (bytes(text), [])
        if self.tail + len(d) > self.code_limit: raise MemoryError("code space full")
        n = self.tail; self.tail += len(d); self.seg[0] += bytes(max(0, self.tail - len(self.seg[0]))); self.seg[0][n:self.tail] = d
        self._addreloc(fix); self.log.append((at, b"", d, note)); return at

    def far(self, text, note=""):
        n = self.code_limit
        if len(self.seg[0]) < n: self.seg[0] += bytes(n - len(self.seg[0]))           # the original tail stays free for code(): see code()
        while len(self.seg[0]) % 4: self.seg[0] += b"\0"
        at = self.base[0] + FAR + len(self.seg[0]); d, fix = self.asm(text, at) if isinstance(text, str) else (bytes(text), [])
        self.seg[0] += d; assert len(self.seg[0]) <= n + GROW, "far code space full"
        self._addreloc(fix); self.log.append((at, b"", d, note)); return at

    def data(self, d, align=16):
        """Zero-filled at link time inside BSS is not possible for initialised data, so it goes after the BSS."""
        va = self.bss(len(d), align); self.inits = getattr(self, "inits", []) + [(va, bytes(d))]; return va

    def rodata(self, d, note=""):
        """Read-only bytes in the code segment (for small tables)."""
        return self.code(bytes(d), note)

    def bss(self, n, align=16):
        o = (self.bss0 + self.bss_n + align - 1) & ~(align - 1); self.bss_n = o + n - self.bss0; return self.base[1] + o

    def save(self, path):
        assert not getattr(self, "inits", None), "initialised data after BSS needs a file-backed segment; use rodata()"
        for l in getattr(self, "varchanged", ()):                                            # shorten the lists of variable references
            s, o = self.where(l); d = b"".join(e[1] for e in self.varlist[l]); w = struct.unpack_from("<I", self.seg[s], o)[0]
            self.seg[s][o:o + 4 + len(d)] = struct.pack("<I", w & ~(0xFFFFFF << 4) | 4 + len(d) << 4) + d
        # Entries of removed relocations are reused, never blanked: a loader may still act on an entry of type 0.
        free = []; short = next(self.seg[r[1]][r[2]:r[2] + 8] for k, r in self.relocs.items() if struct.unpack_from("<I", self.seg[r[1]], r[2])[0] & 15 == 1)
        for (rs, ro), halves in sorted(self.dead.items()):
            w = struct.unpack_from("<I", self.seg[rs], ro)[0]
            if w & 15 == 1: self.seg[rs][ro:ro + 8] = short; continue                       # harmless repeat of a valid entry
            assert not w >> 20 & 255 or halves == {0, 1}, "only half of a relocated pair was removed"
            free.append((rs, ro))
        spare = self.new[-1] if self.new else None; assert spare or not free
        for rs, ro in free: self.seg[rs][ro:ro + 12] = self.new.pop(0) if self.new else spare
        self.seg[3] += b"".join(self.new); self.new = []; self.dead = {}
        self.ph[1][5] = self.bss0 + self.bss_n
        if len(self.seg[0]) > self.code_limit: self.ph[1][2] = self.base[1] + GROW          # every reference to the data goes through a relocation by segment
        out = bytearray(0x34 + 32 * len(self.ph)); struct.pack_into("<I", self.eh, 28, 0x34)
        for i, p in enumerate(self.ph):
            al = max(p[7], 16)
            while len(out) % al: out += b"\0"
            if i < 2:                                  # keep file offset congruent with the address
                while len(out) % 0x10: out += b"\0"
            p[1] = len(out); p[4] = len(self.seg[i])
            if i == 0: p[5] = p[4]
            out += self.seg[i]
        out[:0x34] = self.eh
        for i, p in enumerate(self.ph): struct.pack_into("<8I", out, 0x34 + 32 * i, *p)
        os.makedirs(os.path.dirname(path), exist_ok=True); open(path, "wb").write(out); return out


if __name__ == "__main__":
    p = Program(); print("relocations", len(p.relocs), "free code", p.code_limit - p.tail)
    a = p.code("push {r0,lr}\n@r0,0x83857a78\n@r1,0x81000100\npop {r0,pc}"); print(hex(a), p.log[-1][2].hex(), [x.hex() for x in p.new])
