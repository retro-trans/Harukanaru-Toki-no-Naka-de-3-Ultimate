"""List the common UI image table (81308900: image index -> name and size), or make a contact sheet.
usage: ui_table.py [FIRST LAST [SHEET.png]]"""
import json, os, struct, sys
from cdar import Cdar, ROOT
from gxt import Gxt

E = open(os.path.join(ROOT, "work/source/bin/eboot.elf"), "rb").read()
N = {int(k, 16): v for k, v in json.load(open(os.path.join(ROOT, "work/source/names.json"))).items()}
AT = 0x1C3FD4                                             # file offset of the row for ui_bg304_A


def table():
    a = AT
    while struct.unpack_from("<I", E, a - 4)[0] in N: a -= 4
    out = []
    while (h := struct.unpack_from("<I", E, a + 4 * len(out))[0]) in N: out.append(h)
    return a, out


if __name__ == "__main__":
    a, t = table(); c = Cdar(); ix = {h: i for i, h in enumerate(c.hash)}
    lo, hi = (int(x, 0) for x in sys.argv[1:3]) if len(sys.argv) > 2 else (0, len(t) - 1); ims = []
    print("table at file offset %x, rows %d, bubble row %d" % (a, len(t), (AT - a) // 4))
    for k in range(lo, min(hi, len(t) - 1) + 1):
        g = Gxt(c.data(ix[t[k]])); x = g.tex[0]; print(k, ix[t[k]], N[t[k]], x["w"], x["h"]); ims.append((k, g.image(0)))
    if len(sys.argv) > 3:
        from PIL import Image, ImageDraw
        W = 1500; x = y = rh = 0; o = Image.new("RGB", (W, 3000), (90, 110, 140)); d = ImageDraw.Draw(o)
        for k, im in ims:
            if x + im.width > W: x, y, rh = 0, y + rh + 14, 0
            o.paste(im, (x, y + 12), im); d.text((x, y), str(k), fill="yellow"); x += max(im.width, 24) + 6; rh = max(rh, im.height)
        o.crop((0, 0, W, min(3000, y + rh + 16))).save(sys.argv[3])
