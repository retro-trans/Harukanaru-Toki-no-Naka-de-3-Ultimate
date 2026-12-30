"""English pages of the electronic manual (sce_sys/manual), drawn over the original pages.
usage: manual.py OUTDIR [PAGE...]     original pages: work/source/original/sce_sys/manual
Pictures of the game are replaced by English ones when work/ui/manual/NAME.png exists (see SHOTS)."""
import functools, glob, os, sys
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
import manual_text as M

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); SRC = os.path.join(ROOT, "work/source/original/sce_sys/manual"); K = 1.5
FD = os.path.join(os.environ.get("WINDIR", "C:/Windows"), "Fonts"); BODY, HEAVY, SERIF = "segoeui.ttf", "seguisb.ttf", "palab.ttf"
GLOW = [(236, 170, 40), (60, 140, 50), (110, 60, 190), (240, 90, 130), (60, 130, 220)]; WHITE = (255, 255, 255)
# page: [(rectangle in page units, picture)]
# page: [(place on the page, picture, part of the picture or None)], in page pixels
def u(*r): return tuple(round(v * 1.5) for v in r)
SHOTS = {4: [((371, 298, 628, 444), "menu", None)], 6: [(u(343, 95, 589, 234), "start", None)], 7: [(u(169, 208, 364, 318), "name", None)],
         10: [((262, 162, 698, 408), "map", None)], 11: [((262, 191, 698, 437), "house", None)], 12: [((264, 159, 695, 403), "event", None)],
         13: [((77, 199, 507, 443), "menu", None)], 14: [((76, 234, 507, 478), "formation", None)], 15: [((262, 152, 693, 396), "people", None)],
         17: [((76, 93, 507, 337), "battle", None), ((532, 200, 640, 308), "battle", (726, 376, 850, 500)), ((776, 200, 884, 308), "battle", (124, 40, 214, 130))],
         18: [(u(409, 63, 588, 203), "chart", (290, 146, 577, 368))], 19: [(u(343, 62, 589, 201), "battle", None)],
         20: [(u(163, 108, 303, 189), "people", None), (u(449, 108, 589, 189), "barriers", None)], 21: [(u(311, 62, 589, 220), "people", None)],
         22: [(u(383, 110, 589, 226), "choice", None)], 23: [(u(382, 128, 589, 243), "history", None)],
         24: [(u(163, 235, 303, 315), "notes", None), (u(448, 150, 589, 229), "history", None)],
         25: [(u(163, 83, 303, 164), "choice2", None), (u(448, 218, 589, 298), "map", None)], 26: [(u(311, 62, 589, 220), "extras", None)]}
# Callouts over the first picture of a page: (points on the page, end point in the picture, shape around the target in the picture)
CALLS = {10: [([(233, 170), (337, 170)], (370, 108), ("box", 350, 108, 456, 170)), ([(233, 268)], (430, 290), ("box", 430, 256, 532, 326)),
              ([(726, 170), (680, 170)], (599, 125), ("box", 553, 116, 599, 162)), ([(726, 352)], (750, 480), ("box", 648, 452, 750, 520))],
         11: [([(233, 199), (332, 199)], (566, 390), None), ([(726, 362)], (820, 400), None)],
         12: [([(726, 168), (643, 168)], (470, 392), None), ([(726, 303), (664, 303)], (520, 512), None), ([(233, 324), (251, 324)], (46, 512), None),
              ([(349, 430), (338, 430), (310, 403)], (95, 512), None), ([(588, 430), (541, 430), (516, 403)], (426, 512), None)],
         13: [([(548, 304), (479, 304)], (770, 120), ("box", 536, 26, 770, 190)), ([(548, 413), (479, 413)], (735, 335), ("oval", 217, 198, 735, 481))],
         14: [([(548, 244), (486, 244)], (780, 60), None), ([(548, 317), (480, 317)], (664, 221), ("arc", 292, 56, 664, 386)), ([(548, 414), (486, 414)], (733, 370), ("oval", 218, 195, 735, 481))],
         15: [([(233, 142), (434, 142)], (441, 66), None), ([(726, 142), (710, 142)], (818, 195), None), ([(726, 287), (710, 287)], (818, 318), None), ([(726, 403), (710, 403)], (818, 440), None),
              ([(233, 403), (323, 403)], (324, 468), None), ([(492, 411)], (512, 461), None)],
         17: [([(291, 354)], (479, 282), ("box", 232, 118, 708, 282)), ([(192, 354), (192, 274)], (188, 330), None), ([(530, 102), (509, 102)], (528, 85), None)]}
DOTS = {17: [([(706, 150), (688, 150)], (618, 228)), ([(647, 245), (638, 245)], (610, 262)), ([(767, 245)], (842, 232)), ([(647, 322), (606, 322)], (561, 232)), ([(767, 322), (810, 322)], (835, 262))]}


def callouts(im, n):
    """Draw the lines again that lead from the notes to the places in the pictures."""
    if n not in CALLS: return im
    z = 3; o = Image.new("RGBA", (im.width * z, im.height * z)); d = ImageDraw.Draw(o); x0, y0, x1, y1 = SHOTS[n][0][0]; kx, ky = (x1 - x0) / 960, (y1 - y0) / 544
    at = lambda x, y: (x0 + x * kx, y0 + y * ky); L = [(p, at(*e), s) for p, e, s in CALLS[n]] + [(p, e, None) for p, e in DOTS.get(n, [])]
    for dark in (1, 0):
        c = (60, 40, 10, 210) if dark else (255, 250, 232, 255); w = (4 if dark else 2) * z
        for p, e, s in L:
            d.line([(x * z, y * z) for x, y in p + [e]], fill=c, width=w, joint="curve")
            if s:
                a, b = at(*s[1:3]), at(*s[3:]); r = [v * z for v in a + b]
                if s[0] == "box": d.rectangle(r, outline=c, width=w)
                elif s[0] == "oval": d.ellipse(r, outline=c, width=w)
                else: d.arc(r, 0, 180, fill=c, width=w)
            r = (5.5 if dark else 4.5) * z; d.ellipse((e[0] * z - r, e[1] * z - r, e[0] * z + r, e[1] * z + r), fill=c)
    im = im.convert("RGBA"); im.alpha_composite(o.resize(im.size, Image.LANCZOS)); return im.convert("RGB")


@functools.lru_cache(None)
def font(n, z): return ImageFont.truetype(os.path.join(FD, n), z)


@functools.lru_cache(None)
def page(n): return Image.open(os.path.join(SRC, "%03d.png" % n)).convert("RGB")


def common(S, k, ok):
    """Per pixel, the colour that most pages share: the tightest group of k values, skipping lettering (ok = usable values)."""
    l = S.astype(np.int32); key = l[..., 0] * 3 + l[..., 1] * 4 + l[..., 2] * 2; key = np.where(ok, key, 100000 + np.arange(len(S))[:, None, None] * 5000); o = np.argsort(key, 0); v = np.take_along_axis(key, o, 0)
    w = v[k - 1:] - v[:len(S) - k + 1]; b = w.argmin(0); pick = np.take_along_axis(o, (b + k // 2)[None], 0)[0]
    return np.take_along_axis(S, pick[None, ..., None], 0)[0], np.take_along_axis(w, b[None], 0)[0]


@functools.lru_cache(None)
def paper():
    S = np.stack([np.asarray(page(n)) for n in range(3, 45)]); h, w = S.shape[1:3]; dark = np.zeros((h, w), bool); dark[:100, :300] = True; dark[:40] = True
    ok = (S.min(-1) < 172) & ((S.max(-1) > 90) | dark); ok[25:, 140:, :420] = False       # the character pages share their labels at the left
    a, spread = common(S, 5, ok); m = spread > 40; q = a.copy()
    for k in range(3):                                                      # what does not match its surroundings is still lettering
        b = cv2.medianBlur(q, 31); m |= (np.abs(q.astype(int) - b) .max(-1) > 34); m[:40] = False; m[:100, :215] = spread[:100, :215] > 40
        q = cv2.inpaint(a, cv2.dilate(m.astype(np.uint8), np.ones((3, 3), np.uint8)) * 255, 4, cv2.INPAINT_TELEA)
    return q


@functools.lru_cache(None)
def corner():
    """Top right corner without the section name: compare one page of every section."""
    S = np.stack([np.asarray(page(n))[:40] for n in (4, 11, 17, 21, 41)]); a = np.where(np.arange(960)[None, :, None] < 846, S.min(0), S.max(0)).astype(np.uint8)
    b = cv2.medianBlur(a, 7); a[:, 838:890] = b[:, 838:890]; return a


def box(e): return tuple(round(v * K) for v in e[1:5])


def wrap(t, f, w):
    out = []
    for part in t.split("|"):
        line = ""
        for q in part.split(" "):
            if line and f.getlength(line + " " + q) > w: out.append(line); line = q
            else: line = line + " " + q if line or q == "" else q
        out.append(line)
    return out


def fit(t, w, h, name, top, low=9, lead=1.0):
    for z in range(top, low - 1, -1):
        f = font(name, z); a, d = f.getmetrics(); lh = (a + d) * lead * (.94 if name != SERIF else 1); L = wrap(t, f, w)
        if lh * len(L) <= h + 3 and max(map(f.getlength, L)) <= w: return f, L, lh
    raise AssertionError("does not fit: " + t[:60])


def write(im, b, t, name, top, fill, align="left", shadow=None, glow=None, valign="top", low=9, lead=1.0):
    x0, y0, x1, y1 = b; f, L, lh = fit(t, x1 - x0, y1 - y0, name, top, low, lead); y = y0 if valign == "top" else y0 + (y1 - y0 - lh * len(L)) / 2
    at = [(x0 if align == "left" else x0 + (x1 - x0 - f.getlength(l)) / 2, y + i * lh, l) for i, l in enumerate(L)]
    if shadow or glow:
        m = Image.new("L", im.size); d = ImageDraw.Draw(m)
        for x, yy, l in at: d.text((x + (1 if shadow else 0), yy + (1 if shadow else 0)), l, font=f, fill=255, stroke_width=1 if shadow else 3, stroke_fill=255)
        m = m.filter(ImageFilter.GaussianBlur(1.5 if shadow else 4)).point(lambda v: min(255, int(v * (1.1 if shadow else 1.6)))); im.paste(shadow or glow, (0, 0), m)
    d = ImageDraw.Draw(im)
    for x, yy, l in at: d.text((x, yy), l, font=f, fill=fill)
    return f.size


def repaint(im, b, hat=cv2.MORPH_TOPHAT, limit=28, size=19, grow=3, r=5):
    """Remove small light (or dark) lettering and its shadow, and close the gaps from the surroundings."""
    x0, y0, x1, y1 = b; a = np.asarray(im).copy(); p = 30; X0, Y0 = max(0, x0 - p), max(0, y0 - p); q = a[Y0:y1 + p, X0:x1 + p]
    h = cv2.morphologyEx(q.max(-1) if hat == cv2.MORPH_BLACKHAT else q.min(-1), hat, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (size, size)))
    m = np.zeros(h.shape, np.uint8); m[y0 - Y0:y1 - Y0, x0 - X0:x1 - X0] = (h > limit)[y0 - Y0:y1 - Y0, x0 - X0:x1 - X0]; m = cv2.dilate(m, np.ones((2 * grow + 1,) * 2, np.uint8))
    a[Y0:y1 + p, X0:x1 + p] = cv2.inpaint(q.copy(), m * 255, r, cv2.INPAINT_TELEA); im.paste(Image.fromarray(a))


def fill(im, b, f):
    a = np.asarray(im).copy(); x0, y0, x1, y1 = b; a[y0:y1, x0:x1] = f(a[y0:y1, x0:x1]); im.paste(Image.fromarray(a))


def flat(p): return np.median(p.reshape(-1, 3), 0).astype(np.uint8)


def white(p): l = p.sum(-1); v = np.median(p[l >= np.percentile(l, 60)], 0); return v.astype(np.uint8)


def draw(n):
    sec, L = M.P[n]; im = page(n).copy(); red = paper()
    if sec is not None:
        a = np.asarray(im).copy(); a[8:34, 788:902] = corner()[8:34, 788:902] if n != 30 else a[8:34, 788:902]; im = Image.fromarray(a)
        if n == 30: repaint(im, (788, 6, 902, 34), size=15, grow=3)
        write(im, (762 if n != 33 else 784, 7, 850, 29), M.TABS[sec], HEAVY, 15, WHITE, "center", shadow=(0, 0, 0), valign="mid")
        for i, t in enumerate(M.TABS):
            cx = round((103 + 108.6 * i) * K)
            if i == sec: fill(im, (cx - 58, 498, cx + 54, 528), lambda p: np.where((p.sum(-1) > 90)[..., None], 0, p)); write(im, (cx - 78, 496, cx + 78, 530), t, SERIF, 20, (250, 236, 150), "center", valign="mid")
            else: repaint(im, (cx - 62, 505, cx + 62, 535), cv2.MORPH_BLACKHAT, 18, 15, 2, 4); write(im, (cx - 78, 502, cx + 78, 536), t, SERIF, 17, (130, 60, 30), "center", valign="mid")
    # first clear everything, then write
    for e in L:
        k, b = e[0][0], box(e); x0, y0, x1, y1 = b
        if k == "T" and sec is not None or k == "P": fill(im, b, lambda p: red[y0:y0 + p.shape[0], x0:x0 + p.shape[1]])
        elif k == "T": fill(im, b, lambda p: p[:, :1])
        elif k == "H":                                                      # the old heading glows beyond its bar: draw the plain part of the bar again
            c = x0 + int((x1 - x0) * .62) + 20 if x1 - x0 > 190 else x1 - 3; fill(im, (x0 + 22, y0 - 9, c, y1 + 10), lambda p: red[y0 - 9:y1 + 10, x0 + 22:c]); d = ImageDraw.Draw(im); d.rectangle((x0 + 22, y0 + 1, c, y1 - 2), fill=(0, 0, 0)); d.line((x0 + 22, y0 + 1, c, y0 + 1), fill=(168, 122, 40)); d.line((x0 + 22, y1 - 2, c, y1 - 2), fill=(168, 122, 40))
        elif k == "L": fill(im, (x0, y0, x1, y1 + 1), lambda p: np.where((p.sum(-1) > 60)[..., None], 0, p))
        elif k == "W": fill(im, b, lambda p: np.where((p.min(-1) < white(p).min() - 12)[..., None], white(p), p))
        elif k == "C": fill(im, b, flat)
        elif k in "IS":
            if k == "S" and n < 42: fill(im, (x0 - 8, y0, 262, y1 + 6), lambda p: red[y0:y1 + 6, 470:470 + p.shape[1]])        # no picture there: plain paper, without the old glow
            repaint(im, b, limit=26 if k == "I" else 30, size=19 if k == "I" else 45, grow=3 if k == "I" else 5)
    for (x0, y0, x1, y1), name, part in SHOTS.get(n, []):
        f = Image.open(os.path.join(ROOT, "work/ui/manual", name + ".png")).convert("RGB"); f = (f.crop(part) if part else f).resize((x1 - x0, y1 - y0), Image.LANCZOS); m = Image.new("L", f.size, 255)
        if n == 17:                                                         # the round signs lie over the corners of the small pictures
            for cx in (553, 863): ImageDraw.Draw(m).ellipse((cx - 21 - x0, 317 - 21 - y0, cx + 21 - x0, 317 + 21 - y0), fill=0)
        im.paste(f, (x0, y0), m)
    im = callouts(im, n)
    for e in L:
        k, b, t = e[0], box(e), e[5]; z = e[6] if len(e) > 6 else 0; x0, y0, x1, y1 = b
        if k == "T": write(im, (x0, y0 - 4, x1, y1 + 6), t, SERIF, min(z, next(q for q in range(40, 9, -1) if font(SERIF, q).getlength(t) <= x1 - x0)), (255, 250, 230), "left" if sec is not None else "center", glow=GLOW[sec] if sec is not None else None, valign="mid")
        elif k == "P": write(im, b, t, HEAVY, z or 20, WHITE, shadow=(70, 0, 0))
        elif k == "P^": write(im, (x0 - 12, y0, x1 + 12, y1), t, HEAVY, z, WHITE, "center", shadow=(70, 0, 0), valign="mid")
        elif k == "H": write(im, (x0 + 24, y0 - 3, x1 - 30, y1 + 3), t, SERIF, 20, (255, 246, 205), valign="mid")
        elif k == "L": write(im, (x0 + 2, y0 - 3, x1 - 2, y1 + 3), t, SERIF, z or 16, (255, 240, 190), "center", valign="mid")
        elif k == "L<": write(im, b, t, BODY, z, WHITE)
        elif k[0] == "W": write(im, (x0 + 3, y0 - 1, x1 - 1, y1 + 1), t, HEAVY, z or 14, (20, 20, 24), valign="mid" if k == "W<" else "top", lead=.95)
        elif k == "C": write(im, (x0 + 1, y0 - 2, x1 - 1, y1 + 2), t, HEAVY, z or 15, WHITE, "center", valign="mid", low=8)
        elif k == "C<":
            h, _, body = t.partition("|"); write(im, (x0, y0, x1, y0 + 30), h, SERIF, 20, WHITE); write(im, (x0, y0 + 32, x1, y1), body, HEAVY, z, WHITE)
        elif k[0] == "I" and ";" in t:
            a, v = t.split(";"); f = font(SERIF if n == 1 else HEAVY, z); dots = "."
            X = x1 - f.getlength(v) if n == 1 else x0 + 92; free = X - 8 - (x0 + f.getlength(a) + 6); s = a
            write(im, (x0, y0, x0 + int(f.getlength(a)) + 2, y1), a, SERIF if n == 1 else HEAVY, z, WHITE, shadow=(60, 0, 0), valign="mid"); d = ImageDraw.Draw(im)
            for x in range(int(x0 + f.getlength(a) + 8), int(X - 6), 6 if n == 1 else 5): d.ellipse((x, (y0 + y1) / 2 + 3, x + 1.6, (y0 + y1) / 2 + 4.6), fill=WHITE)
            write(im, (int(X), y0, int(X) + 260, y1), v, SERIF if n == 1 else HEAVY, z, WHITE, shadow=(60, 0, 0), valign="mid")
        elif k[0] == "I": write(im, b, t, SERIF if n == 1 and z > 16 else HEAVY, z, WHITE, "left", shadow=(60, 0, 0), valign="mid" if y1 - y0 < 40 else "top")
        elif k == "S":
            a, v = t.split(";"); g = (30, 60, 130) if n not in (28, 31, 34, 32, 36) else (120, 40, 60)
            write(im, (x0, y0, x1, y0 + 28), a, SERIF, 18, WHITE, glow=g); write(im, (x0, y0 + 30, x1, y1), v, SERIF, 40, WHITE, glow=g, lead=.92, low=14)
        elif k == "Q":
            w, h = x1 - x0, y1 - y0; o = Image.new("RGBA", (w, h)); d = ImageDraw.Draw(o); d.rounded_rectangle((0, 0, w - 1, h - 1), 9, fill=(252, 244, 228, 255), outline=(176, 120, 50, 255), width=2)
            s = Image.new("RGBA", (h, w)); f, Q, lh = fit(t, h - 24, w - 12, "palabi.ttf", z); d = ImageDraw.Draw(s); y = (w - lh * len(Q)) / 2
            for i, l in enumerate(Q): d.text(((h - f.getlength(l)) / 2, y + i * lh), l, font=f, fill=(60, 24, 40, 255))
            o.alpha_composite(s.transpose(Image.ROTATE_270)); im.paste(o, (x0, y0), o)
    return im


if __name__ == "__main__":
    out = sys.argv[1]; os.makedirs(out, exist_ok=True); bad = 0
    for n in [int(x) for x in sys.argv[2:]] or sorted(M.P):
        try: draw(n).save(os.path.join(out, "%03d.png" % n), optimize=True)
        except AssertionError as e: print("PROBLEM page", n, e); bad += 1
    print("pages done, problems:", bad)
