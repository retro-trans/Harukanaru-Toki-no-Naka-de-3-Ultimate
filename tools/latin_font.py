"""Draw the proportional Latin glyphs and the half-width digits from TeX Gyre Pagella (tools/fonts, GUST Font License).

ASCII c (0x20-0x7E) goes to the unused font code 0x8820 + c, in a cell of 28x28 with 16 shades; build() gives the advances in font pixels.
"{" holds the dash and "}" the ellipsis (see codec.plain). The game's own letters stay where they are.
usage: latin_font.py PREVIEW.png"""
import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from gxt import Gxt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONT = os.path.join(ROOT, "work/source/data/font/06_33e26e91.bin"); DIGITS = os.path.join(ROOT, "work/source/data/font/03_25936376.bin")
FACE = os.path.join(ROOT, "tools/fonts/texgyrepagella-regular.otf")
SIZE, BASE, LEFT, Z = 26, 22, 1, 8          # letter size, base line, room at the left of the cell for the tail of j, oversampling
BELOW = 28 - BASE                           # rows under the base line; longer tails are shortened to fit
DARK = .8                                   # under 1: thin strokes come out darker
OWN = {"{": "\u2014"}                       # the ellipsis is made of three full stops


def ink(s, size=SIZE, wide=40, step=None):
    """(cell of 28 rows with values 0..1, advance) of a character or a short text."""
    f = ImageFont.truetype(FACE, size * Z); adv = f.getlength(s) / Z; low = max(f.getbbox(s, anchor="ls")[3] / Z, 0)
    im = Image.new("L", (wide * Z, 60 * Z)); d = ImageDraw.Draw(im); w = round(adv); x = (LEFT + (w - adv) / 2) * Z
    d.text((x, 30 * Z), s, font=f, fill=255, anchor="ls")
    up = im.crop((0, (30 - BASE) * Z, wide * Z, 30 * Z)).resize((wide, BASE), Image.BOX); n = max(low, BELOW)
    dn = im.crop((0, 30 * Z, wide * Z, round((30 + n) * Z))).resize((wide, BELOW), Image.BOX)
    return (np.vstack([np.asarray(up), np.asarray(dn)]) / 255.0) ** DARK, w


def page(code):
    h, l = code >> 8, code & 255
    k = 0x184 if h <= 0x84 else 0x18B if h == 0x87 else 0x18C if h <= 0x9F else 0x24C
    return 3 * h + (l >> 6) - k, l & 63


class Font:
    def __init__(self): self.b = bytearray(open(FONT, "rb").read()); self.g = Gxt(self.b)

    def get(self, code):
        p, i = page(code); a = self.g.indices(p); y, x = (i >> 4) * 28, (i & 15) * 28
        return a[y:y + 28, x:x + 28].copy()

    def put(self, code, cell):
        p, i = page(code); t = self.g.tex[p]; y0, x0 = (i >> 4) * 28, (i & 15) * 28
        for y in range(28):
            o = t["off"] + (y0 + y) * 224 + x0 // 2; r = cell[y]
            self.b[o:o + 14] = (r[0::2] | r[1::2] << 4).astype(np.uint8).tobytes()

    def build(self):
        w = bytearray(95)
        for c in range(0x20, 0x7F): assert not self.get(0x8820 + c).any(), "slot %x in use" % c
        for c in range(0x20, 0x7F):
            if c == 0x7D:                                                   # three full stops, closer together than the font's own ellipsis
                a, n = ink("."); step = n; o = np.zeros_like(a)
                for k in range(3): o[:, k * step:] = np.maximum(o[:, k * step:], a[:, :a.shape[1] - k * step])
                a, n = o, 3 * step
            else: a, n = ink(OWN.get(chr(c), chr(c)))
            assert not (a[:, 28:] > .1).any(), "too wide: " + chr(c)
            self.put(0x8820 + c, np.rint(a[:, :28] * 15).astype(np.uint8)); w[c - 0x20] = n + (chr(c) in " '")
        up = self.get(0x845A)                                               # stick with an arrow up, down, up and down (name screen only): the fields are side by side now
        for code, k in ((0x845A, "left"), (0x845C, "right"), (0x845E, "both")):
            head = np.rot90(up[6:12, 11:18]); stem = np.repeat(np.rot90(up[13:14, 11:18]), 3, 1); a = self.get(code); a[:, 11:] = 0      # 7 rows, 6 and 3 columns
            arrow = np.hstack([head, head[:, ::-1]] if k == "both" else [head, stem]); arrow = arrow[:, ::-1] if k == "right" else arrow
            a[10:17, 12:12 + arrow.shape[1]] = arrow; self.put(code, a)
        self.w = bytes(w); return bytes(self.b), self.w


def digits():
    """The half-width set: 13 cells of 14x28 (0-9, +, -, Lv) in the shades of the original."""
    b = bytearray(open(DIGITS, "rb").read()); g = Gxt(b); t = g.tex[0]; al = g.palette(t)[:, 3].astype(int); used = np.unique(g.indices(0))
    out = np.zeros((28, 14 * 13 + 40))
    for i, s in enumerate(list("0123456789+-") + ["Lv"]):
        a, n = ink(s, 13 if s == "Lv" else SIZE); x = 14 * i + (14 - n) // 2 - LEFT; k = max(0, -x)
        a = a[:, k:k + 14 + LEFT]; x += k; out[:, x:x + a.shape[1]] = np.maximum(out[:, x:x + a.shape[1]], a)
    near = used[np.abs(al[used][None, :] - (np.arange(256)[:, None])).argmin(1)]                 # alpha -> palette entry
    st = (t["w"] + 7) & ~7; px = near[np.rint(out[:, :182] * 255).astype(int)].astype(np.uint8)
    for y in range(28): b[t["off"] + y * st:t["off"] + y * st + 182] = px[y].tobytes()
    return bytes(b)


def draw(f, text):
    im = np.zeros((28, sum(f.w[ord(c) - 32] for c in text) + 28), np.uint8); x = 0
    for c in text:
        a = f.get(0x8820 + ord(c)); im[:, x:x + 28] = np.maximum(im[:, x:x + 28], a); x += f.w[ord(c) - 32]
    return im


if __name__ == "__main__":
    f = Font(); f.build(); print(dict(zip(map(chr, range(32, 127)), f.w)))
    L = ["The quick brown fox jumps over the lazy dog. 0123456789", "\"I'll protect you, Nozomi!\" (Kurou) What}? Yes; no: ok{wait", "ABCDEFGHIJKLMNOPQRSTUVWXYZ abcdefghijklmnopqrstuvwxyz", "#$%&*+-/<=>@[\\]^_`|~ !? ,. ;: 50% (well-known) 7/17"]
    ims = [draw(f, t) for t in L]; d = Gxt(bytearray(digits())); ims.append((d.palette(d.tex[0])[d.indices(0)][..., 3] // 17)); W = max(i.shape[1] for i in ims); o = np.zeros((30 * len(ims), W), np.uint8)
    for k, i in enumerate(ims): o[30 * k:30 * k + 28, :i.shape[1]] = i
    Image.fromarray(255 - o * 17).resize((W * 2, o.shape[0] * 2), 0).save(sys.argv[1])
