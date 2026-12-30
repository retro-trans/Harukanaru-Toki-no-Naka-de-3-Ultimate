"""English versions of the pictures that hold Japanese lettering (DATA.BIN entry numbers). usage: image_text.py PREVIEW_PREFIX

Upright panels keep their shape: their English is turned 90 degrees clockwise, like the menu labels."""
import json, os, sys
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from cdar import Cdar, ROOT
from gxt import Gxt

FD = os.path.join(os.environ.get("WINDIR", "C:/Windows"), "Fonts")
SERIF, BOLD, HAND, SANS = "pala.ttf", "palab.ttf", "MTCORSVA.TTF", "arialbd.ttf"
GAME = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts", "texgyrepagella-regular.otf")      # the font of the game text: names on the battle badges, next to the heroine's
INK, WHITE, BLACK = (48, 48, 54, 255), (255, 255, 255, 255), (20, 20, 24, 255)

CARDS = {2318: "Continue", 2385: "New Game", 966: "Extras", 691: "Settings", 4179: "Download", 3890: "PlayStation\u00aeStore", 3957: "Product Code"}
DISCS = {380: "Kagetoki", 1174: "Tomomori", 1262: "Atsumori", 1814: "Yuzuru", 1855: "Hakuryuu", 2871: "Benkei", 2960: "Shirogane",
         3499: "Saku", 4389: "Ridvan", 4692: "Masaomi", 4940: "Hinoe", 6234: "Kurou", 4248: "???"}
# entry: (area to clean, middle of the text, lines, size)
MAPS = {6160: ((796, 124, 844, 220), (810, 172), "Kyou|Residence", 21), 4770: ((796, 124, 844, 220), (810, 172), "Kyou|Residence", 21),
        2599: ((796, 124, 846, 234), (817, 178), "Kajiwara|Residence", 16), 1127: ((796, 124, 846, 234), (817, 178), "Kajiwara|Residence", 16),
        1073: ((796, 124, 846, 220), (817, 172), "Katsuura|Inn", 20), 4020: ((796, 204, 844, 272), (817, 240), "Takadachi", 22), 5694: ((796, 204, 844, 272), (817, 240), "Takadachi", 22)}
MARKS = {"1": (3316,), "2": (4656,), "3": (6285,), "4": (4820, 5631), "5": (293, 357, 2379, 2852, 3308, 3491), "6": (746, 1268, 1535, 1967, 2322, 2542, 3012, 3449, 4515, 4585, 4829),
         "7": (9, 88, 249, 811, 1578, 1916, 2259, 3006, 3571, 3840, 5312, 6359), "8": (1526, 4406, 5064, 6083, 6253),
         "End": (1186, 1702, 1763, 2762, 3079, 3642, 3784, 4109, 4331, 4950, 4987, 5472, 5613, 5760, 6120), "Int.": (1359, 4375)}
ARROWS = 5                                                 # pictures of the chapter map without a tile
# Lines of old poems. Every line of a poem is its own picture, so the English keeps the order of the lines.
POEMS = {687: "Out of the darkness", 2315: "into a path of darkness|I must go", 2381: "I am bound to go", 5247: "Shine on me from afar,", 5921: "moon on the mountain's rim",
         1800: "Thinking of him,", 392: "I fell asleep; was it why", 1226: "he came to me?", 3166: "Had I known it for a dream,", 4708: "I would never have woken",
         5538: "The love I feel", 3779: "has no end, though I count", 4095: "On the rocky shore", 614: "the fine sand of the beach", 1034: "might be counted out",
         840: "Longing and longing,", 2506: "now that we meet at last,", 2225: "say tender things,", 5816: "say all the words there are,", 5372: "if this love is to last",
         1053: "On a spring night", 2674: "the darkness is no use:", 2046: "plum blossoms", 5657: "may hide their colour,", 5528: "but never their scent",
         505: "The plain of heaven", 2111: "rumbles beneath his tread;", 2580: "yet even the thunder god,", 5449: "when two are in love,", 5719: "could he part them?",
         4503: "You and I,", 6011: "what manner of thing was it", 5170: "that we once promised?", 3075: "That former life", 1582: "is what I long to know",
         4700: "Now is the end,", 6244: "and our roads must part.", 4935: "In my sorrow,", 2864: "the road I wish to take", 1824: "is the road of life",
         3504: "My lord offers", 5036: "these horses to the gods.", 6150: "Lead them with you,", 1737: "and of a long future", 2975: "show us a sign",
         3262: "To shelter together", 4875: "beneath one tree,", 6341: "to drink from the same stream:", 1905: "all of these", 2799: "are bonds of a former life",
         3032: "In days gone by", 1500: "I likened you to the moon.", 45: "But now, my lady,", 4440: "that light is gone from you,", 3551: "deep in the mountains",
         2988: "In days of old", 1547: "the humble spool of thread", 91: "turned and turned again", 4386: "The past into now:", 3496: "would I could turn it so",
         5484: "Life goes on, age after age, without end;", 3832: "the river moon, year after year, looks the same.", 4149: "I know not whom the moon|on the river awaits;", 565: "I see only the long river|send its waters on"}
POEMS[2315] = "into a path of darkness"
R, N = 110, 330                                              # credits: where a part and a person start
# entry: [(middle of the line from the left, start from the top, text, size)]
CREDITS = {
    128: [(118, 30, "<Sound Direction>", 16), (118, N, "Yasunori Honda", 15), (88, N, "Hiromi Kikuta", 15), (58, N, "Kaoru Machida", 15)],
    199: [(148, 30, "<Scenario Supervisor>", 16), (115, 245, "Masato Katou", 17), (84, 30, "<Production Cooperation>", 16), (54, 66, "Hakusensha, LaLa Monthly Editorial Department", 15), (26, 66, "Paon Corporation", 15)],
    1415: [(148, 30, "<Animated Movie Production>", 16), (116, 66, "Director", 15), (116, N, "Tomio Yamauchi", 15), (84, 66, "Storyboards", 15), (84, N, "Nobuyasu Furukawa", 15),
           (52, 66, "Animation Character Design", 15), (26, 66, "Chief Animation Director", 15), (39, N, "Kenichi Oonuki", 15)],
    1433: [(135, 30, "<Character Design and Original Artwork>", 16), (76, 220, "Tohko Mizuno", 20)],
    1595: [(148, 64, "In-Between Check", 15), (148, 230, "Manabu Nii", 15), (118, 64, "Background Art", 15), (118, 230, "Studio Loft", 15), (88, 64, "Finishing", 15), (88, 230, "Anivillage, Tensei Douga", 15),
           (58, 64, "Photography", 15), (58, 230, "Kazuki Watanabe", 15), (28, 64, "Special Effects", 15), (28, 230, "Noritaka Murakami, Kayoko Takaya", 15)],
    1669: [(132, 60, "Cloistered Emperor Go-Shirakawa", 15), (132, N, "Yuzuru Fujimoto", 15), (102, 66, "Heike Warrior", 15), (102, N, "Kenichi Mochizuki", 15), (72, 66, "Navy Man", 15), (72, N, "Hajime Kuon", 15), (43, 66, "Navy Man", 15), (43, N, "Takuto Sakura", 15)],
    3086: [(125, 66, "Animation Producer", 15), (125, N, "Muneharu Yamaura", 15), (79, 66, "Production Assistants", 15), (79, N, "Minoru Umehara", 15), (52, N, "Yasushi Inui", 15)],
    3106: [(148, R, "Taira no Tsunemasa", 15), (148, N, "Eiji Hanawa", 15), (118, R, "Taira no Koremori", 15), (118, N, "Yuuki Matsuda", 15), (88, R, "Taira no Tadanori", 15), (88, N, "Naoya Uchida", 15),
           (58, R, "Nii no Ama", 15), (58, N, "Yukari Nozawa", 15), (28, R, "Emperor Antoku", 15), (28, N, "Aya Endou", 15)],
    3335: [(148, 60, "Key Animation", 14), (148, 178, "Michinori Shiga, Yutaka Arai, Takeshi Morita", 14), (122, 178, "Hideaki Matsuoka, Kenji Shimada, Kunihito Takahashi", 14), (97, 178, "Takayuki Kanouchi, Katsumi Shimazaki", 14),
           (66, 178, "Anivillage", 14), (26, 60, "In-Betweens", 14), (26, 178, "Anivillage, Tensei Douga", 14)],
    3369: [(139, 66, "Tama Production Co., Ltd.", 15), (105, 66, "Fontworks Inc.", 15), (70, 66, "Shinichi Imamura", 15), (36, 66, "Yuusuke Yokodera", 15)],
    3469: [(132, 30, "<Cast>", 16), (132, R, "Masaomi Arikawa", 15), (132, N, "Shinichirou Miki", 15), (102, 92, "Minamoto no Kurou Yoshitsune", 15), (102, N, "Tomokazu Seki", 15), (72, R, "Hinoe", 15), (72, N, "Naozumi Takahashi", 15),
           (42, R, "Musashibou Benkei", 15), (42, N, "Kouki Miyata", 15)],
    4484: [(139, 66, "Arts Pro Co., Ltd.", 15), (105, 66, "Asahi Production Co., Ltd.", 15), (70, 66, "Atelier Roke Ltd.", 15), (36, 66, "Think Arts Ltd.", 15)],
    4532: [(132, R, "Yuzuru Arikawa", 15), (132, N, "Shigeru Nakahara", 15), (102, R, "Kajiwara Kagetoki", 15), (102, N, "Kazuhiko Inoue", 15), (72, R, "Taira no Atsumori", 15), (72, N, "Souichirou Hoshi", 15), (42, R, "Ridvan", 15), (42, N, "Akira Ishida", 15)],
    4665: [(148, 64, "Animation Directors", 15), (148, 226, "Katsumi Shimazaki, Masumi Hattori", 15), (123, 226, "Momoko Makiuchi, Naoki Murakami", 15), (93, 64, "Art Director", 15), (93, 226, "Taizaburou Abe", 15),
           (60, 64, "Photography Director", 15), (60, 226, "Kazuhiro Yamada", 15), (28, 64, "Color Design", 15), (28, 226, "Norioki Sakai (Studio Ron)", 15)],
    5077: [(148, R, "Minamoto no Yoritomo", 15), (148, N, "Kouji Ishii", 15), (118, R, "Houjou Masako", 15), (118, N, "Maria Kawamura", 15), (88, R, "Taira no Kiyomori", 15), (88, N, "Yuu Asakawa", 15),
           (58, R, "Fujiwara no Yasuhira", 15), (58, N, "Kousuke Toriumi", 15), (28, R, "Fujiwara no Hidehira", 15), (28, N, "Takehiro Murozono", 15)],
    5181: [(135, 30, "<Planning and Production>", 16), (76, 160, "Ruby Party", 21)],
    5983: [(148, R, "Kajiwara Saku", 15), (148, N, "Houko Kuwashima", 15), (118, R, "Hakuryuu (child)", 15), (118, N, "Ikue Ootani", 15), (88, R, "Hakuryuu (grown)", 15), (88, N, "Ryoutarou Okiayu", 15),
           (58, 84, "Shirogane / Taira no Tomomori", 15), (58, N, "Kenji Hamada", 15), (28, R, "Heroine", 15), (28, N, "Tomoko Kawakami", 15)]}


def font(name, size): return ImageFont.truetype(os.path.join(FD, name), size)


def text(s, size, fill, name=SERIF, stroke=0, edge=None, lead=1.0, align="center"):
    """Lines separated by | as a tight picture. Drawn four times too large and reduced, for clean small letters."""
    k = 4; f = font(name, size * k); L = s.split("|"); a, d = f.getmetrics(); h = int((a + d) * lead); w = max(int(f.getlength(l)) for l in L); m = (stroke + 1) * k
    im = Image.new("RGBA", (w + 2 * m, h * len(L) + 2 * m), (edge or fill)[:3] + (0,)); d = ImageDraw.Draw(im)
    for i, l in enumerate(L):
        x = m + ((w - f.getlength(l)) / 2 if align == "center" else 0); d.text((x, m + i * h), l, font=f, fill=fill, stroke_width=stroke * k, stroke_fill=edge)
    im = im.resize((im.width // k, im.height // k), Image.BOX); b = im.getbbox(); return im.crop((b[0], 0, b[2], im.height))


def fit(s, w, h, size, fill, low=9, **o):
    """Largest text up to `size` that fits in w x h."""
    while True:
        t = text(s, size, fill, **o); b = t.getbbox()
        if b[2] - b[0] <= w and b[3] - b[1] <= h: return t.crop(b)
        size -= 1; assert size >= low, (s, w, h)


def side(im): return im.transpose(Image.ROTATE_270)


def put(im, t, cx, cy): im.alpha_composite(t, (max(0, round(cx - t.width / 2)), max(0, round(cy - t.height / 2)))); return im


def clean(im, box, dark=None, grow=2, whole=False, r=4):
    """Rebuild the background under the lettering inside box. dark(rgb) picks the letters; whole=True takes the box itself."""
    a = np.asarray(im).copy(); x0, y0, x1, y1 = box; m = np.zeros(a.shape[:2], np.uint8)
    if whole: m[y0:y1, x0:x1] = 255
    else:
        p = dark(a[y0:y1, x0:x1].astype(int)).astype(np.uint8); m[y0:y1, x0:x1] = cv2.dilate(p, np.ones((2 * grow + 1,) * 2, np.uint8)) * 255
    a[..., :3] = cv2.inpaint(a[..., :3].copy(), m, r, cv2.INPAINT_TELEA); return Image.fromarray(a)


lum = lambda a: a[..., :3].sum(-1) / 3


def card(im, s, paper):
    """Main menu card: the paper of a free part of the Settings card replaces the lettering."""
    a = np.asarray(im).copy(); H = a.shape[0]; x0, x1 = 24, 54; free = paper[:, x0:x1, :3]
    ink = (lum(a.astype(int)) < 215) & (a[..., 3] > 250); ink[:, :x0] = ink[:, x1:] = False
    m = cv2.dilate(ink.astype(np.uint8), np.ones((7, 7), np.uint8)) > 0; m[:, :x0] = m[:, x1:] = False
    tile = np.concatenate([free, free[::-1]] * (H // 40 + 1))[:H]; a[:, x0:x1, :3][m[:, x0:x1]] = tile[m[:, x0:x1]]
    im = Image.fromarray(a); t = fit(s, H - 90, 34, 27, (74, 44, 110, 255)); return put(im, side(t), im.width / 2, H / 2)


def squeeze(s, w, size, least, **o):
    """Text no wider than w: letters may get narrower down to `least` before they get smaller."""
    while True:
        t = text(s, size, **o); t = t.crop(t.getbbox())
        if t.width * least <= w: return t.resize((min(w, t.width), t.height), Image.LANCZOS)
        size -= 1


def mark(im, s):
    """Numbered tile of the chapter map. The tile is the only solid 28-pixel square of the picture."""
    a = np.asarray(im).copy(); al = (a[..., 3] > 200).astype(np.int32); c = np.pad(al.cumsum(0).cumsum(1), ((1, 0), (1, 0))); n = 25
    q = c[n:, n:] - c[:-n, n:] - c[n:, :-n] + c[:-n, :-n]; ys, xs = np.nonzero(q == q.max()); y, x = int(round(ys.mean())), int(round(xs.mean())); assert q.max() > .97 * n * n, q.max()
    box = a[y + 1:y + n - 1, x + 1:x + n - 1]; l = lum(box.astype(int)); top = np.percentile(l, 75, 0); ref = np.array([top[max(0, k - 4):k + 5].max() for k in range(len(top))])
    ink = cv2.dilate((l < np.where(top < ref - 30, ref, top) - 25).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0                # (strokes as high as the tile are found from the columns beside them)
    # the tile's shading runs from left to right and is mirrored, so clean pixels of the same column replace the letter
    good = [k for k in range(box.shape[1]) if (~ink[:, k]).sum() >= 3]; col = np.array([np.median(box[~ink[:, k], k, :3], 0) for k in good])
    # columns that are all letter take the shade between their neighbours
    for k in range(box.shape[1]): box[ink[:, k], k, :3] = [np.interp(k, good, col[:, j]) for j in range(3)]
    im = Image.fromarray(a); t = fit(s, 23, 21, 21 if len(s) == 1 else 13, (44, 44, 50, 255), name=BOLD, low=8); return put(im, t, x + n / 2, y + n / 2)


def history(c, out):
    """Pictures of the chapter map. The map is drawn mirrored (turn.HISTORY) so that it runs from left to right; its tiles and faces are mirrored here, so they come out right."""
    N = {int(k, 16): v for k, v in json.load(open(os.path.join(ROOT, "work/source/names.json"))).items()}; n = arrows = 0
    for i, h in enumerate(c.hash):
        if not N.get(h, "").startswith("50ui\\ui_ic_history"): continue
        im = (out[i] if i in out else Gxt(c.data(i)).image(0)).convert("RGBA"); a = np.asarray(im).copy(); al = (a[..., 3] > 200).astype(np.int32); k = np.pad(al.cumsum(0).cumsum(1), ((1, 0), (1, 0))); q = k[25:, 25:] - k[:-25, 25:] - k[25:, :-25] + k[:-25, :-25]
        ys, xs = np.nonzero(q == q.max()); y, x = int(ys.mean() + 12) // 46 * 46, int(xs.mean() + 12) // 48 * 48; n += 1
        if q.max() < .97 * 625: assert q.max() < 200, (i, q.max()); arrows += 1; continue                # only a line
        t = a[y:y + 46, x + 8:x + 40].copy(); solid = (t[..., 3] > 200).sum(0) > 20; e = 0 if solid[0] and solid[-1] else 2; b = a[y + 7:y + 39, x + 8 + e:x + 40 - e]; b[:] = b[:, ::-1].copy(); out[i] = Image.fromarray(a)
    assert (n, arrows) == (77, ARROWS), (n, arrows)


def credits(c):
    A = {i: np.asarray(Gxt(c.data(i)).image(0)) for i in CREDITS}; S = np.stack([a[..., :3] for a in A.values()]).astype(int)
    bg = np.sort(S, 0)[2].astype(np.uint8); bg = np.where(lum(bg.astype(int))[..., None] > lum(cv2.medianBlur(bg, 5).astype(int))[..., None] + 6, cv2.medianBlur(bg, 5), bg)
    col = S.reshape(len(S), 544, -1, 3); ink = np.zeros((544, 3))                # the letters are shaded from top to bottom
    for y in range(544): p = col[:, y].reshape(-1, 3); ink[y] = p[np.argsort(p.sum(1))[-12:]].mean(0)
    ys = [y for y in range(544) if ink[y].sum() > 330]; ink = np.stack([np.interp(range(544), ys, ink[ys, k]) for k in range(3)], 1)
    k = np.ones(25) / 25; ink = np.stack([np.convolve(np.pad(ink[:, i], 12, "edge"), k, "valid") for i in range(3)], 1); out = {}
    for i, L in CREDITS.items():
        m = Image.new("L", (182, 544)); used = []
        for x, y, s, z in L:
            t = side(text(s, z, WHITE, name=BOLD)); assert y + t.height <= 540, (i, s, y + t.height)
            assert all(abs(x - u) > 14 or y >= v + 6 for u, v in used), (i, s, used); used.append((x, y + t.height)); m.paste(t.getchannel("A"), (round(x - t.width / 2), y), t.getchannel("A"))
        f = np.asarray(m)[..., None] / 255; a = A[i].copy(); a[..., :3] = bg * (1 - f) + ink[:, None] * f; out[i] = Image.fromarray(a)
    return out


def poem(im, s):
    w, h = im.width, im.height; best = None
    V = [s]
    if "|" not in s and " " in s: k = min((k for k in range(len(s)) if s[k] == " "), key=lambda k: abs(2 * k - len(s))); V.append(s[:k] + "|" + s[k + 1:])
    for v in V:
        for z in range(34, 11, -1):
            t = text(v, z, (24, 22, 26, 255), name=HAND, lead=.92, align="left"); b = t.getbbox()
            if b[2] - b[0] <= h - 8 and b[3] - b[1] <= w - 4: break
        if best is None or z > best[0] + 5: best = (z, t.crop(b))
    o = Image.new("RGBA", im.size, (24, 22, 26, 0)); t = side(best[1]); o.alpha_composite(t, ((w - t.width) // 2, 4)); return o


def images():
    c = Cdar(); src = lambda i: Gxt(c.data(i)).image(0).convert("RGBA"); pa = np.asarray(src(691))[225:255]; out = {i: card(src(i), s, pa) for i, s in CARDS.items()}
    for i, s in DISCS.items(): im = Image.new("RGBA", (54, 58), (20, 20, 24, 0)); out[i] = put(im, squeeze(s, 54, 19, .7, fill=WHITE, name=GAME), 27, 29)
    for i, (box, (x, y), s, z) in MAPS.items():
        im = clean(src(i), box, lambda a: (lum(a) < 135) | (a.min(-1) > 214) | (a[..., 2] - a[..., 1] > 45), 3); t = text(s, z, (58, 38, 150, 255), name=BOLD, stroke=2, edge=(248, 246, 255, 255), lead=.95); out[i] = put(im, t, x, y)
    for s, L in MARKS.items():
        for i in L: out[i] = mark(src(i), s)
    history(c, out)
    for i, s in POEMS.items(): out[i] = poem(src(i), s)
    out.update(credits(c))
    # save list: bar with the two icons, and the damaged entry
    im = src(757); a = np.asarray(im).copy(); a[:, 35:183] = a[:, 181:182]; a[:, 213:] = a[:, 181:182]; im = Image.fromarray(a)
    for x, s in ((36, "Quick Save"), (214, "Locked")): t = text(s, 20, WHITE, name=BOLD, stroke=2, edge=BLACK); im.alpha_composite(t, (x, 23 - t.height // 2))
    out[757] = im
    im = Image.new("RGBA", (96, 54), (70, 70, 72, 255)); g = np.asarray(im).copy(); g[..., :3] = (np.linspace(62, 112, 96)[None, :, None] * np.linspace(1, .8, 54)[:, None, None]).astype(np.uint8); im = Image.fromarray(g).resize((384, 216)); d = ImageDraw.Draw(im)
    d.line((0, 0, 384, 216), fill=(8, 8, 8, 255), width=14); d.line((0, 216, 384, 0), fill=(8, 8, 8, 255), width=14); d.rectangle((0, 0, 383, 215), outline=(20, 20, 22, 255), width=8); im = im.resize((96, 54), Image.BOX)
    out[1616] = put(im, text("Damaged|Data", 18, WHITE, name=BOLD, stroke=2, edge=BLACK, lead=.85), 48, 27)
    # confirm prompt, small icons, battle tags
    im = src(2039); a = np.asarray(im).copy(); a[8:44, 36:94, :3] = np.median(a[14:40, 95:97, :3].reshape(-1, 3), 0); a[12:40, 36:94, 3] = np.median(a[14:40, 95:97, 3]); im = Image.fromarray(a); out[2039] = put(im, text("Select", 21, (70, 62, 68, 255), name=BOLD), 65, 26)
    for i, s, ink in ((3780, "B", (70, 52, 30, 255)), (4096, "M", (28, 72, 62, 255))):
        im = src(i); a = np.asarray(im).copy(); p = a[5:25, 4:24]; p[..., :3] = np.median(a[13:17, 1:3, :3].reshape(-1, 3), 0); out[i] = put(Image.fromarray(a), text(s, 20, ink, name=BOLD), 14, 15)
    out[1399] = put(Image.new("RGBA", (28, 30), (20, 24, 24, 0)), text("No", 17, (172, 229, 215, 255), name=BOLD, stroke=2, edge=BLACK), 14, 15)
    for i, s, ink in ((4398, "With You", (84, 20, 150, 255)), (2027, "Quick", (10, 36, 140, 255))):
        im = src(i); a = np.asarray(im).copy(); H = a.shape[0]
        ys, xs = np.nonzero(a[..., 3] > 250); y0, y1, x0, x1 = ys.min() + 5, ys.max() - 4, xs.min() + 4, xs.max() - 3
        for y in range(y0, y1): a[y, x0 + 3:x1 - 3, :3] = np.median(np.concatenate([a[y, x0 - 2:x0 + 1, :3], a[y, x1 - 1:x1 + 2, :3]]), 0)
        out[i] = put(Image.fromarray(a), side(fit(s, y1 - y0 - 4, 34, 27, ink, name=BOLD, stroke=2, edge=WHITE)), (x0 + x1) / 2, (y0 + y1) / 2)
    # name and birthday entry
    ink = lambda a: lum(a) < 150
    im = src(4131); im = clean(im, (122, 18, 154, 182), lambda a: lum(a) < 165, 3); out[4131] = im; put(im, side(text("Enter Name", 21, INK)), 137, 100)
    for y, s in ((128, "Last"), (239, "First")): im2 = clean(im, (70, y - 15, 99, y + 15), ink, 2); im.paste(im2); put(im, side(text(s, 14, INK, name=BOLD)), 85, y)
    im = src(5610); im = clean(im, (122, 18, 154, 210), lambda a: lum(a) < 165, 3); put(im, side(text("Enter Birthday", 21, INK)), 137, 115)
    for y0, y1, s in ((72, 164, "Birthday"), (222, 286, "Element")): im = clean(im, (70, y0, 98, y1), ink, 2); put(im, side(text(s, 17 if y1 - y0 > 70 else 15, INK, name=BOLD)), 84, (y0 + y1) / 2)
    out[5610] = im
    im = src(5506); im = clean(im, (367, 44, 396, 364), lambda a: lum(a) < 190, 3); im = clean(im, (94, 258, 121, 374), lambda a: lum(a) < 190, 3)
    put(im, side(text("Please enter the reading", 21, INK)), 381, 204); put(im, side(text("Choose Kanji", 18, INK)), 107, 316)
    disc = im.crop((92, 229, 122, 259)).rotate(-90); hole = Image.new("L", (30, 30), 0); ImageDraw.Draw(hole).ellipse((2, 2, 27, 27), fill=255); im.paste(disc, (92, 229), hole); out[5506] = im      # the button stands upright once the picture is turned
    for i, x, w in ((5476, 129, "Month"), (3851, 238, "Day")):
        out[i] = put(clean(src(i), (x - 14, 69, x + 15, 98), lambda a: lum(a) < 135, 2), side(text(w, 13, INK, name=BOLD)), x, 83)
    out[387] = put(clean(src(387), (71, 66, 103, 298), lambda a: lum(a) < 125, 3), side(text("Enter Password", 21, INK)), 86, 170)
    # element chart
    im = src(2000); im = clean(im, (246, 20, 289, 166), lambda a: lum(a) < 135, 2)
    for b in ((21, 58, 50, 88), (21, 160, 50, 190)): im = clean(im, b, lambda a: lum(a) < 150, 2)
    for b in ((136, 26, 167, 53), (55, 88, 85, 116), (219, 88, 246, 116), (84, 174, 115, 197), (190, 170, 219, 197)): im = clean(im, b, whole=True, r=6)
    put(im, text("Five Elements", 18, (62, 66, 76, 255), name=BOLD), 76, 26)
    for x, y, s, col in ((151, 40, "Wood", (96, 214, 246)), (62, 101, "Water", (206, 170, 250)), (238, 101, "Fire", (255, 140, 100)), (97, 184, "Metal", (140, 226, 120)), (207, 184, "Earth", (246, 210, 96))): put(im, text(s, 15, col + (255,), name=BOLD, stroke=2, edge=BLACK), x, y)
    for y, s in ((75, "Strong"), (175, "Weak")): put(im, text(s, 13, (62, 66, 76, 255), name=BOLD), 36, y)
    out[2000] = im
    # the end, and the notice shown at the start
    for i, x, y in ((1283, 126, 450), (5493, 126, 138)):
        im = src(i); a = np.asarray(im).copy(); p = a[y - 40:y + 40, x - 40:x + 40]; p[...] = a[2, 2]; out[i] = put(Image.fromarray(a), text("The End", 30, (158, 150, 166, 255)), x, y)
    im = Image.new("RGBA", (960, 544), (0, 0, 0, 255)); d = ImageDraw.Draw(im); f = font(SANS, 34); w = f.getlength("Notice"); d.text((480 - w / 2, 70), "Notice", font=f, fill=(238, 50, 28, 255)); d.line((480 - w / 2, 112, 480 + w / 2, 112), fill=(238, 50, 28, 255), width=2)
    t = text("The law forbids changing game software without the|permission of the rights holder, and distributing it|over the internet without that permission.||Downloading files that you know are distributed illegally|is also against the law, and does not count as|copying for private use.||Thank you for your understanding and cooperation.", 23, WHITE, name="arial.ttf", lead=1.08, align="left")
    im.alpha_composite(t, (480 - t.width // 2, 140)); out[5310] = im
    return out


if __name__ == "__main__":
    O = images(); p = sys.argv[1]; small = [i for i in O if i not in CREDITS and i not in POEMS and i not in MAPS and O[i].width < 900 and i not in sum(MARKS.values(), ())]
    def sheet(name, ids, w, h, n, s=1, f=lambda i: O[i], bg=(120, 90, 90)):
        o = Image.new("RGB", (w * n, h * -(-len(ids) // n)), bg)
        for k, i in enumerate(ids): im = f(i); im = im.resize((int(im.width * s), int(im.height * s)), Image.LANCZOS); o.paste(im, (k % n * w, k // n * h), im)
        o.save(p + name + ".png")
    sheet("ui", [i for i in small if O[i].width <= 146], 160, 420, 11); sheet("wide", [i for i in small if O[i].width > 146] + [5310], 480, 560, 4)
    sheet("maps", list(MAPS), 480, 400, 4, 2, lambda i: O[i].crop((720, 90, 960, 290))); sheet("marks", list(sum(MARKS.values(), ())), 150, 100, 13, 2, lambda i: O[i].crop((0, max(0, O[i].height - 50), 75, O[i].height)))
    sheet("poems", list(POEMS), 70, 360, 26, 1, bg=(235, 225, 215)); sheet("cred", list(CREDITS), 280, 820, 6, 1.5, lambda i: O[i].convert("RGB").convert("RGBA")); print(len(O), "pictures")
