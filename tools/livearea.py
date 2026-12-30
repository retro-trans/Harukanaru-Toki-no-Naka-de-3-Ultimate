"""English home screen files: livearea.py OUTDIR  writes OUTDIR/sce_sys/livearea/contents/{template.xml,GATE_TRIAL.PNG} and OUTDIR/optional/param.sfo.

param.sfo only changes the title under the icon. It is optional: a real Vita reads it when the game is installed, so the change may
not show until the home screen database is refreshed. Pictures stay 8-bit palette PNGs of the same size, as the home screen requires."""
import os, struct, sys
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); SRC = os.path.join(ROOT, "work/source/original/sce_sys")
TITLE = "Harukanaru Toki no Naka de 3 Ultimate"
LINE = '%s: on sale February 23!' % TITLE


def picture(name, box, limit, text, font, size, fill, stroke=None, at=None):
    src = Image.open(os.path.join(SRC, "livearea/contents", name)); im = src.convert("RGB"); a = np.asarray(im).copy(); x0, y0, x1, y1 = box
    m = np.zeros(a.shape[:2], np.uint8); p = a[y0:y1, x0:x1].astype(int); m[y0:y1, x0:x1] = limit(p) * 255
    m = cv2.dilate(m, np.ones((3, 3), np.uint8), iterations=2); im = Image.fromarray(cv2.inpaint(a, m, 5, cv2.INPAINT_TELEA)); z = 4
    o = Image.new("RGBA", (im.width * z, im.height * z)); ImageDraw.Draw(o).text(((at or box)[0] * z, (at or box)[1] * z), text, font=ImageFont.truetype(font, size * z), fill=fill, stroke_width=2 * z if stroke else 0, stroke_fill=stroke)
    im = im.convert("RGBA"); im.alpha_composite(o.resize(im.size, Image.LANCZOS)); return im.convert("RGB").quantize(256, dither=Image.Dither.FLOYDSTEINBERG)


def sfo(d):
    d = bytearray(d); k, v, n = struct.unpack("<III", d[8:20])
    for i in range(n):
        e = 20 + 16 * i; a, f, l, m, o = struct.unpack("<HHIII", d[e:e + 16])
        if d[k + a:].split(b"\0")[0] in (b"TITLE", b"STITLE"): t = TITLE.encode() + b"\0"; assert len(t) <= m; d[v + o:v + o + m] = t.ljust(m, b"\0"); d[e + 4:e + 8] = struct.pack("<I", len(t))
    return bytes(d)


if __name__ == "__main__":
    out = sys.argv[1]; c = os.path.join(out, "sce_sys/livearea/contents"); os.makedirs(c, exist_ok=True); os.makedirs(os.path.join(out, "optional"), exist_ok=True)
    t = open(os.path.join(SRC, "livearea/contents/template.xml"), encoding="utf8", newline="").read(); a, b = t.index('<str size="24">') + 15, t.index("</str>")
    open(os.path.join(c, "template.xml"), "w", encoding="utf8", newline="").write(t[:a] + LINE + t[b:])
    any_ = lambda p: np.ones(p.shape[:2], np.uint8)
    picture("GATE_TRIAL.PNG", (8, 7, 72, 30), any_, "Trial", "seguibl.ttf", 17, (190, 20, 24), (255, 255, 255), (12, 4)).save(os.path.join(c, "GATE_TRIAL.PNG"), optimize=True)
    open(os.path.join(out, "optional/param.sfo"), "wb").write(sfo(open(os.path.join(SRC, "param.sfo"), "rb").read())); print("home screen files written")
