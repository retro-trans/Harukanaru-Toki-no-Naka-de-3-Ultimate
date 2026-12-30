"""English versions of interface images. usage: image_patch.py PREVIEW.png"""
import struct, sys
import numpy as np
from PIL import Image
from cdar import Cdar
from gxt import Gxt
from latin_font import Font, draw
import engine_patch as EP

BUBBLES = {5718: "heroine", 3988: "others"}
NAMES = {4445: "Masaomi Arikawa", 6051: "Kurou Yoshitsune", 5156: "Hinoe", 3070: "Musashibou Benkei", 1618: "Yuzuru Arikawa",
         164: "Kajiwara Kagetoki", 1465: "Taira no Atsumori", 4593: "Ridvan", 3270: "Kajiwara Saku", 1633: "Hakuryuu", 3404: ""}


BARS = (3443, 4556, 160, 1388); GLOW = 3396                # choice cards and the glow around the selected one


def nine(im, w, h, m):
    """Resize without touching the borders (m pixels on each side)."""
    W, H = im.size; o = Image.new("RGBA", (w, h)); X = ((0, m, 0, m), (m, W - m, m, w - m), (W - m, W, w - m, w)); Y = ((0, m, 0, m), (m, H - m, m, h - m), (H - m, H, h - m, h))
    for a, b, c, d in X:
        for e, f, g, k in Y: o.paste(im.crop((a, e, b, f)).resize((d - c, k - g), Image.LANCZOS), (c, g))
    return o


def bar(im):
    """Choice card turned into a wide bar: same border and shadow, picture enlarged and cropped instead of squashed."""
    im = im.transpose(Image.TRANSPOSE); m = 8; o = nine(im, EP.PW, EP.PH, m); w = EP.PW - 2 * m; h = EP.PH - 2 * m
    pic = im.crop((m, m, im.width - m, im.height - m)); pic = pic.resize((w, pic.height * w // pic.width), Image.LANCZOS); y = (pic.height - h) // 2
    # blend the picture in over the first 10 pixels so that no edge shows; the plain border colours come from the card's quiet left end
    a = np.minimum(np.arange(1, w + 1), np.arange(w, 0, -1))[None, :]; b = np.minimum(np.arange(1, h + 1), np.arange(h, 0, -1))[:, None]
    edge = Image.fromarray((np.clip(np.minimum(a, b) / 10, 0, 1) * 255).astype(np.uint8)); o.paste(pic.crop((0, y, w, y + h)), (m, m), edge); return o


def gxt(im):
    """One 8-bit linear texture with a B,G,R,A palette, like the originals."""
    q = im.convert("RGBA").quantize(256, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE); a = np.asarray(q); h, w = a.shape; st = (w + 7) & ~7
    pal = np.frombuffer(q.palette.tobytes(), np.uint8).reshape(-1, 4); p = np.zeros((256, 4), np.uint8); p[:len(pal)] = pal[:, [2, 1, 0, 3]]
    b = np.zeros((h, st), np.uint8); b[:, :w] = a; d = b.tobytes(); d += bytes(-len(d) % 64)      # the palette must start on a 64-byte boundary
    size = len(d) + 1024; body = d + p.tobytes()
    return struct.pack("<4s7I", b"GXT\0", 0x10000003, 1, 0x40, size, 0, 1, 0) + struct.pack("<8I", 0x40, st * h, 0, 0, 0x60000000, 0x95001000, w | h << 16, 1) + body


def plate(im):
    """Upright name plate made horizontal and as wide as needed. The originals end in 6 empty pixels, which must go first."""
    im = im.transpose(Image.ROTATE_90); return im.crop((0, 0, im.getbbox()[2], im.height)).resize((EP.PLATE_W, 46), Image.LANCZOS)


def images():
    c = Cdar(); src = lambda i: Gxt(c.data(i)).image(0); f = Font(); f.build(); out = {}
    for i in BUBBLES: out[i] = src(i).transpose(Image.ROTATE_90).resize((EP.W, EP.H), Image.LANCZOS)
    for i in BARS: out[i] = bar(src(i))
    out[GLOW] = nine(src(GLOW).transpose(Image.TRANSPOSE), EP.PW + 2 * EP.PM - 6, EP.PH + 2 * EP.PM - 6, 30)
    blank = src(3404)
    for i, name in NAMES.items():
        # keep each plate's own border colour: rotate, widen, and cover the old name with the blank plate's paper
        im = plate(src(i)); paper = plate(blank)
        im.paste(paper.crop((5, 2, EP.PLATE_W - 5, 43)), (5, 2))
        if name:
            t = draw(f, name); w = t.any(0).nonzero()[0][-1] + 1; m = Image.fromarray(t[:, :w] * 17)
            assert w <= EP.PLATE_W - 20, (name, w)
            im.paste((48, 48, 52, 255), ((EP.PLATE_W - w) // 2, 8), m)
        out[i] = im
    return out


if __name__ == "__main__":
    O = images(); o = Image.new("RGBA", (760, 1200), (90, 110, 140, 255)); y = 0; k = 0
    for i, im in O.items():
        if i in BUBBLES or i in BARS or i == GLOW: o.alpha_composite(im, (0, y)); y += im.height + 5
        else: o.alpha_composite(im, (k % 3 * 252, y + k // 3 * 52)); k += 1
    o.convert("RGB").save(sys.argv[1])
