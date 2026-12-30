"""Space for labels in vertical columns, where English is drawn sideways (see engine_patch.vertical).
LIMIT: {word number: pixels at full size}. A longer label is squeezed along the column, down to half its width; build.py reports what still does not fit.
Every label becomes one text cell, because the game copies many of them into buffers made for one to four Japanese characters."""
import math

CELL = 28
_R = [((4, 9), 100), ((10, 20), 150), ((404, 404), 150), ((21, 36), 445), ((406, 406), 445), ((72, 72), 110), ((73, 73), 40), ((101, 101), 246), ((105, 105), 200), ((102, 102), 260), ((417, 417), 84), ((57, 57), 88), ((68, 70), 62), ((74, 74), 270), ((78, 78), 224), ((85, 85), 450), ((86, 90), 445), ((257, 268), 445), ((322, 322), 445), ((378, 379), 445), ((428, 430), 445), ((2123, 2124), 445), ((91, 94), 84), ((95, 97), 84), ((98, 100), 56), ((103, 104), 84),
      ((204, 206), 450), ((208, 216), 450), ((217, 218), 36), ((433, 433), 130), ((219, 220), 56), ((221, 221), 150), ((222, 222), 224), ((223, 223), 84), ((224, 224), 445), ((225, 226), 430), ((227, 240), 260),
      ((241, 242), 40), ((243, 245), 54), ((246, 246), 84), ((247, 250), 84), ((251, 252), 40), ((253, 256), 54), ((299, 299), 84), ((375, 377), 106), ((380, 380), 450), ((388, 388), 445), ((391, 391), 445),
      ((393, 394), 84), ((414, 415), 84), ((425, 427), 106), ((453, 453), 450), ((459, 459), 450), ((464, 464), 310), ((524, 537), 215), ((107, 182), 336), ((465, 465), 400), ((2094, 2095), 76), ((2096, 2096), 115), ((2097, 2097), 76), ((2099, 2102), 76), ((2098, 2098), 465), ((2103, 2103), 230), ((2104, 2105), 168), ((2106, 2106), 230), ((2107, 2110), 76), ((2119, 2121), 230), ((2122, 2122), 68), ((2132, 2138), 445), ((2156, 2157), 230)]
SCROLL = {*range(21, 37), 224, *range(86, 91), *range(257, 269), 322, 378, 379, 388, 391, 406, 428, 429, 430, 2123, 2124, *range(2132, 2139)}      # the help bar: anything too long scrolls
LINE = {*range(191, 204), *range(418, 421), 385, 386, 389, 392, 424, 466, 522, 523, 553, 2125, 2131, 2139}      # also shown in the help bar, at full size: one line however long, it scrolls
LIMIT = {n: px for (a, b), px in _R for n in range(a, b + 1)}


# paragraphs in vertical columns: word range -> (pixels in a column, columns, most cells in all)
SHORT = (228, 2, 30)                                     # battle speech when several people speak at once
PARA = {184: (420, 40, 510), 76: (440, 4, 47), **{n: (365, 2, 30) for n in range(2159, 2640)}}


def paragraph(L, t, room, rows, cells):
    """Lines for a vertical paragraph, squeezed no more than needed; None when it does not fit."""
    for b in range(9):
        w = room * 16 / (16 - b); lines = L.wrap(t, w, 99)
        if len(lines) <= rows and all(L.width(x) <= w for x in lines):
            out = [(chr(min(9 - 1, max(0, squeeze(L.width(x), room) or 0))) if L.width(x) > room else "") + x for x in lines]
            return out if sum(map(L.cells, out)) + len(out) <= cells else None
    return None


def squeeze(width, room):
    """Sixteenths to take off (0 to 8), or None when even half the width is too much."""
    b = 16 - math.floor(16 * min(room / max(width, 1), 1)); return b if b <= 8 else None
