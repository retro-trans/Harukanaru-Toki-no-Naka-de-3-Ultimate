"""Horizontal menus. The game's menus are built from vertical columns, right to left. While such a menu is on screen, everything its widgets draw is moved here:
a screen is a set of regions, and each region is either turned (a column becomes a row, the rightmost one on top, the position along the column becomes x) or only
moved and scaled (artwork). Letters, square pictures and the sizes in UPRIGHT stay upright in turned regions, full-screen pictures are left alone. Buttons and touches
are mapped back, so the game itself still thinks in columns.

A menu is recognised by the drawing routine of a widget only it has (MENUS). tools/widgets.py and tools/survey.py show the widgets and coordinates of a screen."""
import struct

F = 256


class R:
    """src: rectangle in the original layout (x0, y0, x1, y1); what has its middle there goes to dst. text: size of letters and upright pictures. up: not turned.
    flip: turned the other way up (the rightmost column at the bottom), for pictures only. mirror: with up, left and right change places (pictures are mirrored too)."""
    def __init__(s, src, dst, text=.9, up=False, flip=False, mirror=False):
        s.src, s.dst, s.up, s.text = src, dst, up, text; x0, y0, x1, y1 = src; X0, Y0, X1, Y1 = dst
        if up: kx, ky = (X1 - X0) / (x1 - x0), (Y1 - Y0) / (y1 - y0); s.m = (kx, 0, X0 - x0 * kx, 0, ky, Y0 - y0 * ky); s.text = text = kx; s.i = (1 / kx, 0, x0 - X0 / kx, 0, 1 / ky, y0 - Y0 / ky); sx = kx
        else: sx, sy = (X1 - X0) / (y1 - y0), (Y1 - Y0) / (x1 - x0); s.m = (0, sx, X0 - y0 * sx, -sy, 0, Y0 + x1 * sy); s.i = (0, -1 / sy, x1 + Y0 / sy, 1 / sx, 0, y0 - X0 / sx)
        if flip: s.m = (0, sx, X0 - y0 * sx, sy, 0, Y0 - x0 * sy); s.i = (0, 1 / sy, x0 - Y0 / sy, 1 / sx, 0, y0 - X0 / sx)
        if mirror: s.m = (-kx, 0, X0 + x1 * kx, 0, ky, Y0 - y0 * ky); s.i = (-1 / kx, 0, x1 + X0 / kx, 0, 1 / ky, y0 - Y0 / ky)
        s.w = struct.pack("<4i6i3i6i4ii", *src, *(round(v * F) for v in s.m), round(F * text), round(F * sx / text), 0 if up else 1, *(round(v * 4096) for v in s.i), *(round(v) for v in dst), 0); assert len(s.w) == 96


class T:
    """A set of regions; the last one takes everything the others do not. panel: regions for large backgrounds (frames of 300 x 300 and more).
    words: regions for texts and smaller frames, when they lie over artwork. pad: buttons turn too. still: widgets in MOVES stay where they are,
    and dialogue windows in the background do not count (battle). tag: number for the widget's own code (speech bubbles: place of the tail).
    first: goes before other menus on screen at the same time.
    over: the same, for a menu that is drawn after the others (it takes over from the second frame on). swap: the left and right buttons change places.
    tag=LIMITS: limits set while the menu draws (lists that scroll) count although there are several regions."""
    def __init__(s, *r, panel=None, words=None, pad=True, still=False, tag=0, first=False, over=False, swap=False): s.over = over; s.swap = swap; s.r, s.panel, s.words, s.pad, s.still, s.tag, s.first = r, T(*panel) if panel else None, T(*words) if words else None, pad, still, tag, first


def wide(r, y1):
    """The same place on screen for things further down the column (to the right, once turned)."""
    x0, y0, x1, y = r.src; X0, Y0, X1, Y1 = r.dst; return R((x0, y0, x1, y1), (X0, Y0, X0 + (X1 - X0) * (y1 - y0) / (y - y0), Y1), r.text)


def ext(r, x0, y0, x1, y1):
    """A turned region with the same scale and place, but for a larger part of the original layout."""
    a, b, c, d = r.src; X0, Y0, X1, Y1 = r.dst; sx, sy = (X1 - X0) / (d - b), (Y1 - Y0) / (c - a); return R((x0, y0, x1, y1), (X0 + (y0 - b) * sx, Y0 + (c - x1) * sy, X0 + (y1 - b) * sx, Y0 + (c - x0) * sy), r.text)


def touch(r):
    """A region for touches only: nothing that is drawn falls into it."""
    r.w = struct.pack("<4i", -1, -1, -1, -1) + r.w[16:]; return r


def one(src, dst, text=.9, up=False, **k): return T(R(src, dst, text, up), **k)


NO, MODAL, LIMITS = 0xFFFF, 0xFFFE, 64
# widgets that stay upright and move as a whole, by drawing routine -> their middle (from the origin of the widget): portrait with element and vigour
MOVES = {0x81094162: (96, 67)}
# shared widgets, by drawing routine
RIBBON, HELP = T(R((915, 0, 960, 388), (0, 2, 420, 37), .9), R((870, 0, 924, 388), (0, 2, 420, 40), .9)), one((0, 0, 64, 544), (84, 466, 960, 504), .86)
BARS = {0x8104EE48: RIBBON, 0x8104EAE8: HELP}
HELP_BAR = round(4096 * .86 / HELP.r[0].m[1])                             # length of a letter in the help bar, measured in the original bar (4096 = unchanged)
# never turned: key guide, prompts, help and notice windows, choices, dialogue, narration, text log, snapshots, dialogs of the system
NONE = {0x8104E108: NO, 0x810ACA3C: MODAL, 0x810ABF50: MODAL, 0x810AB056: MODAL, 0x810A712C: MODAL, 0x810A970C: MODAL, 0x810AD388: MODAL, 0x810CEE6C: NO, 0x810D1C50: NO, 0x810C1790: NO}
OPTIONS = one((185, 10, 777, 506), (70, 44, 890, 464), .86)
# voice of each character: 7 rows and 7 rows + Done
VOICE_PANEL = one((133, 20, 832, 495), (32, 44, 936, 464), .86)
VOICE = T(R((473, 20, 832, 495), (48, 30, 484, 389), .8), R((133, 20, 473, 495), (488, 95, 924, 435), .8))
TITLE = one((301, 138, 659, 400), (349, 84, 611, 442), 1)
EXTRAS = one((330, 138, 631, 349), (328, 66, 632, 412), 1.05)
DOWNLOAD = one((379, 95, 581, 450), (302, 150, 657, 352), 1)
# load and save: the 36 numbers on the left, the data on the right
GRID, DATA = R((556, 19, 890, 492), (40, 52, 474, 456), 1), R((74, 19, 556, 492), (486, 52, 922, 456), .9)
SAVES = T(GRID, DATA, panel=(R((556, 0, 960, 544), (40 + 434 * -19 / 473, 52 - 404 * 70 / 334, 40 + 434 * 525 / 473, 456), 1), R((64, 8, 900, 504), (30, 44, 958, 464))))
# map menu: cards on the left, five elements top right, party below
# (in an event and on the chapter list the same window starts at x = 50 and has only two or three cards: SHORT, chosen in node())
CARDS, FEW, TITLEBAR = R((160, 10, 505, 198), (40, 52, 252, 448), 1.1), R((50, 0, 266, 202), (40, 60, 268, 307), 1.1), R((868, 0, 960, 544), (0, 0, 960, 42), .9)
COMMAND = T(R((520, 20, 780, 206), (674, 52, 934, 238), 1, True), CARDS, TITLEBAR, R((208, 184, 742, 494), (262, 176, 742, 455), .9, True),
            panel=(R((144, 8, 800, 504), (28, 46, 936, 464)),), words=(TITLEBAR, wide(CARDS, 544)))
SHORT = T(TITLEBAR, wide(FEW, 544))
# frame around most pages
def page(x0, y0, x1, y1, top=46): return (R((x0, y0, x1, y1), (30, top, 936, 464)),)


# who? : question, portraits (4 x 3), list of skills; the standing picture has a widget of its own
ASK = R((706, 8, 800, 504), (30, 48, 936, 109), .95)
WHO = T(ASK, R((402, 20, 706, 492), (44, 125, 516, 452), .98), R((160, 20, 402, 260), (536, 108, 856, 362), .95), panel=page(168, 8, 792, 504))
STILL = one((182, 18, 400, 494), (640, 100, 806, 462), 1, up=True)
LR = R((612, 58, 716, 96), (70, 124, 148, 152), 1, True)                   # L and R stay side by side
LEARN = T(ASK, LR, R((160, 8, 726, 504), (40, 98, 926, 460), .84), panel=page(168, 8, 792, 504))
LEVEL = T(ASK, LR, R((600, 8, 726, 504), (40, 98, 926, 178), .86), R((484, 8, 600, 504), (40, 180, 926, 256), .86), R((150, 40, 480, 246), (130, 262, 442, 457), 1, True), R((230, 250, 460, 476), (520, 262, 810, 456), .86), panel=page(168, 8, 792, 504))
# one person: name on top, four tabs, page
NAME = T(R((862, 0, 950, 84), (74, -36, 144, 31), 1, True), R((862, 84, 950, 156), (150, 2, 279, 44), .6), R((866, 385, 946, 500), (800, -2, 904, 47), .85), R((862, 156, 950, 544), (268, 2, 960, 44), .85))
TABS = T(R((792, 20, 854, 494), (40, 47, 760, 83), .85), R((90, 8, 792, 504), (30, 80, 936, 464), .85), panel=page(90, 8, 800, 504, 80), words=(R((792, 20, 854, 494), (60, 47, 780, 83), .85),))
def fact(x0, x1, x, y, end=274): return R((x0, 8, x1, 122), (57, y - (x1 - x) * .85, 182, y + (x - x0) * .85), .9), R((x0, 122, x1, end), (196, y - (x1 - x) * .85, 196 + (end - 122) * 1.1, y + (x - x0) * .85), .9)
FACTS = fact(675, 740, 699, 320, 383) + fact(628, 675, 651, 364) + fact(560, 628, 605, 408)       # label and text, one pair for each row
# left: a card with the portrait and the three values (its frame goes by its middle: a small region of its own), below it role, age and birthday.
# Right: bond with the Priestess (label, honey moon, stars), bond with allies (label, two rows)
PERSON = T(ext(R((550, 272, 752, 486), (72, 106, 434, 282), 1), 641, 374, 661, 384), *FACTS, R((560, 274, 752, 383), (111, 86, 220, 278), 1.05), R((570, 383, 740, 486), (256, 96, 405, 292), .9),
           R((470, 8, 540, 300), (456, 90, 742, 148), .85), R((470, 300, 540, 412), (717, 100, 835, 158), .8), R((470, 412, 540, 486), (841, 100, 902, 158), .82), R((400, 8, 470, 486), (437, 147, 904, 203), .92), R((340, 8, 400, 486), (454, 201, 921, 250), .85), R((80, 8, 340, 486), (437, 252, 904, 492), .92))
SKILLS = one((330, 8, 770, 504), (40, 88, 926, 460), .86)
# notes: lines 1 to 8, then 9 to 14
NOTES, NOTEBAR = T(R((421, 8, 757, 504), (40, 90, 484, 456), .84), R((85, 8, 421, 504), (480, 90, 924, 456), .84)), one((110, 446, 782, 486), (904, 92, 930, 456), .9)
# Bond Barriers: chapter plate and title keep their proportions, the light strip behind a row goes across the page
BARRIER = T(R((248, 8, 792, 140), (40, 88, 165, 456), .95), R((248, 140, 792, 200), (207, 88, 264, 456), .95), R((248, 200, 792, 504), (377, 88, 938, 456), .95))
SPELLS = T(R((538, 16, 790, 496), (40, 56, 474, 370), .92), R((176, 16, 538, 496), (484, 56, 926, 456), .9), panel=page(144, 8, 800, 504))
PAIRS = R((410, 16, 876, 496), (40, 54, 500, 456), .9)
COOP = T(PAIRS, R((66, 16, 410, 496), (508, 54, 926, 456), .86), panel=(ext(PAIRS, 560, 0, 960, 544),) + page(66, 8, 894, 504))
# pictures only: these stay as they are, a little smaller, below the name
ITEMS = one((168, 8, 792, 504), (217, 47, 742, 464), 1, up=True, pad=False)
# history runs from left to right: everything is mirrored (image_text.history mirrors the tiles once more); the arrows for more rows go to the middle
HISTORY = T(R((622, 468, 630, 480), (476, 434, 484, 446), 1, True), R((622, 10, 630, 40), (476, 49, 484, 79), 1, True), R((168, 8, 794, 504), (217, 47, 743, 464), 1, True, mirror=True), panel=(R((168, 8, 794, 504), (217, 47, 743, 464), 1, True),), pad=False, swap=True)
FORMATION = T(R((356, 16, 786, 200), (38, 54, 338, 456), .86), R((156, 16, 348, 204), (758, 54, 908, 176), .8), R((160, 184, 800, 504), (344, 172, 928, 464), 1, True), panel=page(144, 8, 800, 504), pad=False)
# people who are not in the formation: a window of its own over the page
RESERVE = one((344, 10, 784, 508), (231, 50, 729, 460), .93, over=True)
# battle: list of commands, between the places of the second and third enemy; list of spells, around its own middle
COMMANDS = one((228, 102, 708, 276), (539, 51, 713, 329), .86, still=True)
CASTS = one((212, 110, 740, 372), (323, 16, 637, 464), .82, still=True)
# whom to answer (three or four rows), above the bubbles
ANSWERS = one((438, 14, 726, 364), (312, 8, 648, 192), .86, still=True)
# turning the formation: name on top, spells on the left, enemies on the right, the wheel below
ROTATE = T(R((200, 186, 756, 500), (318, 172, 830, 461), 1, True), R((756, 8, 822, 504), (40, 50, 926, 88), .9), R((336, 22, 756, 194), (40, 94, 300, 456), .86), R((168, 22, 336, 194), (766, 94, 926, 208), .8),
           panel=(R((740, 0, 830, 512), (30, 46, 936, 90)),) + page(168, 6, 822, 502), pad=False)
# result: power of Ryuujin on the right, bonds below
PENTA, WON, TURNS = R((484, 92, 740, 304), (590, 160, 923, 436), 1.3, True), R((740, 8, 800, 230), (40, 50, 400, 88), .9), R((740, 230, 800, 506), (640, 50, 926, 88), .9)
POWER, BOND, MOON = R((660, 22, 730, 156), (600, 98, 810, 150), .9), R((430, 22, 496, 180), (40, 98, 250, 146), .9), R((180, 440, 231, 506), (880, 415, 930, 460), .9)
RESULT = T(PENTA, WON, TURNS, MOON, POWER, R((430, 0, 496, 200), (40 - 22 * 210 / 158, 98, 40 + 178 * 210 / 158, 146), .9), R((228, 36, 528, 480), (44, 150, 577, 456), 1),
           panel=(R((708, 0, 800, 512), (30, 46, 936, 90)),) + page(180, 10, 792, 506))

# Extras: numbers of pictures, faces and memories; pictures; memories of one person; music
GALLERY = T(ASK, R((402, 20, 706, 492), (44, 125, 516, 452), .98), R((330, 28, 402, 200), (536, 112, 715, 218), .9), R((180, 28, 402, 492), (536, 112, 926, 440), .9), panel=page(168, 8, 792, 504), first=True)
THUMBS = T(R((64, 478, 900, 506), (842, 60, 862, 452), .9), R((-400, 0, 90, 544), (1100, 700, 1700, 1100), 1), R((900, 0, 1400, 544), (1100, 700, 1700, 1100), 1), R((64, 24, 900, 482), (120, 52, 830, 458), .85), panel=(R((64, 8, 900, 518), (104, 46, 876, 464)),))
MEMORIES = T(R((796, 8, 880, 504), (30, 48, 936, 94), .9), R((436, 8, 796, 504), (40, 98, 484, 456), .88), R((76, 8, 436, 504), (488, 98, 930, 456), .88), panel=page(64, 8, 880, 504))
MUSIC = one((0, 0, 64, 544), (84, 466, 960, 504), .86, pad=False)
# name: letters on the left, names top right, the letters typed so far or the kanji below. Birthday
NAMES = T(R((672, 8, 840, 532), (526, 40, 946, 200), .85), R((300, 30, 692, 500), (20, 56, 520, 393), .82), R((116, 30, 300, 500), (532, 230, 946, 400), .85), tag=LIMITS)
BIRTH = one((264, 8, 840, 532), (166, 10, 794, 462), .8)
# cards in a scene: new companion (the card itself stays upright), new skill; after a battle
SAME = lambda *r: R(r, r, 1, True)
# (frame 1.3 times as long: its middle is a region of its own; the lines of text keep their own scale)
JOINS = T(R((436, 246, 456, 266), (449, 305, 469, 325), 1, True), R((505, 410, 560, 470), (663, 372, 718, 432), 1, True), R((470, 237, 484, 289), (437, 285, 505, 297), 1), R((535, 60, 600, 500), (223, 171, 597, 226), .85),
          R((430, 130, 535, 500), (300, 240, 596, 324), .8), R((300, 130, 430, 500), (300, 324, 596, 428), .8), still=True)
SKILL, SKILL2 = one((300, 8, 634, 504), (207, 70, 753, 387), 1, still=True), one((358, 6, 612, 506), (205, 120, 755, 380), 1)
# chapters: list of banners, choice of a chapter, title of a chapter
BANNERS = one((0, 0, 600, 544), (130, 60, 830, 510), 1.05)
# the list where the player chooses: the strips go to the right, the companions on the left and the map stay as they are, the description goes below the question
STRIPS = one((0, 0, 600, 544), (304, 10, 1004, 550), .95)
WHOLE = R((0, 0, 960, 544), (0, 0, 960, 544), 1, True)
CHOOSE = T(ext(STRIPS.r[0], 405, 200, 560, 245), touch(ext(STRIPS.r[0], 278, 0, 600, 478)), WHOLE, words=(R((650, 20, 890, 534), (322, 324, 950, 516), 1),), over=True)
CHAPTER = one((380, 0, 580, 544), (150, 172, 810, 372), 1.1)


def bubble(x, y, h, X, bottom, tail, right=False, sx=.8, sy=.72, text=.85):
    """Speech bubble in battle: above the head of the speaker, the tail (piece number tail of the bubble) pointing down. right: the tail was on the right."""
    s, d = (x, y, x + 162, y + h), (X, bottom - 162 * sy, X + h * sx, bottom); return T(R(s, d, text, flip=right), words=(R(s, d, text),), tag=tail)


def small(x, *a, **k): return bubble(x, 8, 360, *a, sx=.75, sy=.6, text=.8, **k)
def info(x, y): return one((x, y, x + 276, y + 148), (max(8, x + 42), max(8, y - 28), max(8, x + 42) + 192, max(8, y - 28) + 204), .9)


# widgets with several places, by drawing routine: they go by x0 and y1 of their rectangle
PLACED = (0x81031A16, 0x81029C1E)
PLACES = {(620, 524): bubble(620, 28, 496, 397, 290, 6), (810, 512): bubble(810, 16, 496, 539, 307, 9), (220, 512): bubble(220, 16, 496, 113, 285, 1), (408, 524): bubble(408, 28, 496, 262, 245, 3),
          (234, 512): bubble(234, 16, 496, 116, 126, 1), (304, 512): bubble(304, 16, 496, 154, 282, 3),
          (810, 368): small(810, 690, 285, 2), (204, 368): small(204, 290, 285, 2, right=True), (4, 368): small(4, 60, 285, 4, right=True)}
PLACES.update({(x, y + 148): info(x, y) for x, y in ((450, 94), (616, 94), (250, 94), (66, 94), (588, 252), (300, 252), (66, 252), (456, 194), (150, 194))})
BARS.update({0x81030FBE: RESULT, 0x8102F614: RESULT}); NONE[0x810295C8] = NO
BARS[0x8102ECAA] = SKILL2
# panels that are on the screen for a moment before their page: these regions count only while there is no menu
EARLY = {0x8108F8A6: WHO, 0x810B3BE8: WHO}
BATTLE = {0x81064400: NO, 0x8103DDE6: NO, 0x8103E610: NO}
SCENE = {**BATTLE, 0x81047338: NO, 0x810D2056: NO}
MENUS = {0x8102BCE2: (COMMANDS, BATTLE), 0x8102ACC6: (ANSWERS, BATTLE), 0x8102D0BA: (CASTS, BATTLE), 0x8102E426: (CASTS, BATTLE), 0x81025F40: (ROTATE, BATTLE), 0x810B2EBE: (TITLE, {0x810B27A2: NO}), 0x81083200: (EXTRAS, {}), 0x81094CA2: (DOWNLOAD, {}), 0x8107E37E: (OPTIONS, {}), 0x8108019A: (VOICE, {0x8108F8A6: VOICE_PANEL}),
         0x810AF544: (SAVES, {}), 0x8104C794: (COMMAND, {0x810D2056: NO}), 0x8104C795: (SHORT, {0x810D2056: NO}), 0x810AE198: (WHO, {0x810D2056: NO, 0x810A310E: STILL}), 0x810738F2: (LEARN, {0x810D2056: NO}), 0x8107561C: (LEVEL, {0x810D2056: NO}),
         0x81067316: (TABS, {0x810D2056: NO, 0x810668EA: NAME, 0x8106B46C: PERSON, 0x810742E4: SKILLS, 0x8106BEEC: NOTES, 0x8106BD78: BARRIER, 0x8106BD90: NOTEBAR}), 0x8106DFA8: (SPELLS, {0x810D2056: NO}), 0x81071A50: (COOP, {0x810D2056: NO}),
         0x8106E4DE: (ITEMS, {0x810D2056: NO}), 0x8106F0A4: (HISTORY, {0x810D2056: NO}), 0x8108DF40: (FORMATION, {0x810D2056: NO}), 0x8108B0EA: (RESERVE, {0x810D2056: NO, 0x8108DF40: FORMATION, 0x81032464: FORMATION, 0x8108B896: FORMATION, 0x810337A8: FORMATION}),
         0x81085CEC: (GALLERY, {}), 0x81086728: (GALLERY, {}), 0x81088F52: (GALLERY, {}), 0x81081F9C: (THUMBS, {}), 0x81088C54: (MEMORIES, {0x810668EA: NAME}), 0x81087262: (MUSIC, {}),
         0x81057088: (NAMES, {}), 0x81089E0C: (BIRTH, {}), 0x81045C3E: (JOINS, SCENE), 0x81046C96: (SKILL, SCENE), 0x81059432: (BANNERS, {**SCENE, 0x8105DEFA: CHAPTER}), 0x8105BA6E: (CHOOSE, {**SCENE, 0x81059432: STRIPS, 0x8105DEFA: CHAPTER}), 0x8105DEFA: (CHAPTER, SCENE)}
# sparkles at the ends of the cursor follow the regions of the menu, except those placed by these routines: MODAL = unchanged, None = the box with Yes and No, which has its
# own set in memory
SPARKS = {(0x810ACA3C, 0x810ACC48): None, (0x810A4000, 0x810A4700): MODAL, (0x810AB056, 0x810ABA00): MODAL}
# small pictures that are drawn upright in the original (width, height, and how far to move them on screen): save thumbnail, "New" mark.
# Nearly square ones (portraits, elements, stars) stay upright anyway, except parts of frames and arrows (drawn by 0x81051800 to 0x81053400)
UPRIGHT = [(96, 54, -26, 0), (42, 16, 14, -19), (184, 106, 0, 0), (186, 108, 0, 0), (200, 122, 0, 0)]


def tables():
    ts, sc, lists = [], [], []
    def ix(t):
        if t in (NO, MODAL): return t
        if t not in ts:
            ts.append(t)
            ts.extend(x for x in (t.panel, t.words) if x)
        return 0x100 | ts.index(t)
    G = [(a, ix(t)) for a, t in {**BARS, **NONE}.items()] + [(a, 0x1000 | ix(t)) for a, t in EARLY.items()] + [(a, 0x200 | i) for i, a in enumerate(MENUS)] + [(a, 0x400 | i) for i, a in enumerate(MOVES)] + [(a, 0x800) for a in PLACED]
    for d, more in MENUS.values(): sc.append((len(more), ix(d), len(lists), int(d.pad) | d.still * 2 | d.first * 4 | d.over * 8 | d.swap * 16)); lists += [(a, ix(t)) for a, t in more.items()]
    for t in PLACES.values(): ix(t)                                                         # all sets must be known before the offsets are worked out
    size = len(ts)
    x = [(a - 0x81000000, b - 0x81000000, 0xFFFF if t is None else MODAL) for (a, b), t in SPARKS.items()]
    g = b"".join(struct.pack("<2I", a - 0x81000000, c) for a, c in G) + bytes(8); o_t = len(g); o_s = o_t + 4 * len(ts); o_l = o_s + 16 * len(sc)
    s = b"".join(struct.pack("<4I", n, c, o_l + 8 * l, i) for n, c, l, i in sc); l = b"".join(struct.pack("<2I", a - 0x81000000, c) for a, c in lists)
    o_x = o_l + len(l); e = b"".join(struct.pack("<3I", *q) for q in x) + bytes(4); o_u = o_x + len(e); u = b"".join(struct.pack("<I2h", w << 16 | h, x, y) for w, h, x, y in UPRIGHT) + bytes(4); o_m = o_u + len(u); u += b"".join(struct.pack("<2i", *c) for c in MOVES.values())
    o_p = o_u + len(u); u += b"".join(struct.pack("<2HI", x, y, ix(t)) for (x, y), t in PLACES.items()) + bytes(4)
    off = []; d = b""; o_d = o_u + len(u); assert o_d < 4096 and len(ts) < 256
    assert len(ts) == size
    for t in ts: off.append(o_d + len(d)); d += struct.pack("<4i", len(t.r), 16 + 96 * len(t.r) if t.panel else 0, 16 + 96 * len(t.r) + (16 + 96 * len(t.panel.r) if t.panel else 0) if t.words else 0, t.tag) + b"".join(r.w for r in t.r)
    return g + struct.pack("<%dI" % len(off), *off) + s + l + e + u + d, dict(CM=list(MENUS).index(0x8104C794), CF=list(MENUS).index(0x8104C795), OT=o_t, OS=o_s - 16, OX=o_x, OU=o_u, OM=o_m, OP=o_p)


def state(p):
    """+0 regions now in use, +4 menu on screen (number + 1), +8 menu seen in this pass, +0xC / +0x10 a window is open: this pass / the last one (1: as it is,
    2: with Yes and No, turned, 3: list below a card of the map menu, 4: list on the map; p.popup), +0x14 the last rectangle drawn by the widget (x0 y0 x1 y1, halfwords, on screen), +0x1C one region for everything (0: by place),
    +0x20 regions of the last widget that was not a MOVES one, +0x24 regions to go back to after the list below a card. p.moved: set of regions for a widget that moves as a whole"""
    p.yes = p.bss(112); p.moved = p.bss(112); p.popup = p.bss(112); p.side = p.bss(112); p.tag = p.bss(112); p.turn = p.bss(0x40); return p.turn


def base(p):
    if hasattr(p, "pick"): return
    # r0 = x, r1 = y, r4 = regions -> r5 = region; keeps r0, r1
    p.pick = p.far("""
        @r2,0x%x
        ldr r5, [r2, #0x1c]; cmp r5, #0; it ne; bxne lr; ldr r3, [r4]; add.w r5, r4, #16
     l: subs r3, #1; beq out; ldr r2, [r5]; cmp r0, r2; blt n; ldr r2, [r5, #8]; cmp r0, r2; bge n; ldr r2, [r5, #4]; cmp r1, r2; blt n; ldr r2, [r5, #12]; cmp r1, r2; blt out
     n: adds r5, #96; b l
     out: bx lr
    """ % p.turn, "horizontal menus: region")
    # r0 = x, r1 = y, r5 = region -> the place on screen
    p.point = p.far("""
        push {r6}; ldrd r2, r3, [r5, #0x10]; mul r2, r0, r2; mla r2, r1, r3, r2; ldr r3, [r5, #0x18]; add r2, r3
        ldr r3, [r5, #0x1c]; mul r6, r0, r3; ldr r3, [r5, #0x20]; mla r6, r1, r3, r6; ldr r3, [r5, #0x24]; add r6, r3; asrs r0, r2, #8; asrs r1, r6, #8; pop {r6}; bx lr
    """, "horizontal menus: point")


def digits(p, body):
    """Horizontal text (mostly numbers) in a turned region: stays horizontal, its middle goes to the new place. r0 = position, r1 = divisor, r2 = factor, r3 = colour,
    on the stack text and palette; body: the drawing routine."""
    base(p)
    return p.far("""
        @ip,0x%(SC)x
        ldr.w ip, [ip]; cmp.w ip, #0; bne go; b.w #0x%(body)x
     go: push.w {r4,r5,r6,r7,r8,sb,lr}; sub sp, #44; mov r4, ip; mov r6, r0; mov r7, r1; mov r8, r2; mov sb, r3; ldr r5, [sp, #72]; movs r3, #0
     m: ldrb r0, [r5], #1; cmp r0, #0; beq e; cmp r0, #0x20; blt m; cmp r0, #0x81; blt h; cmp r0, #0xa0; blt t; cmp r0, #0xe0; blt h
     t: ldrb r0, [r5], #1; cmp r0, #0; beq e; adds r3, #28; b m
     h: adds r3, #14; b m
     e: ldrsh.w r0, [r8]; muls r0, r3, r0; ldrsh.w r1, [r7]; bl #0x81157d10; str r0, [sp, #8]; ldrsh.w r0, [r8, #2]; movs r1, #28; muls r0, r1, r0; ldrsh.w r1, [r7, #2]; bl #0x81157d10; str r0, [sp, #12]
        @r2,0x%(OG)x
        ldrsh.w r0, [r2]; ldrsh.w r1, [r6]; add r0, r1; ldr r1, [sp, #8]; add.w r0, r0, r1, asr #1; ldrsh.w r1, [r2, #2]; ldrsh.w r3, [r6, #2]; add r1, r3; ldr r3, [sp, #12]; add.w r1, r1, r3, asr #1
        bl #0x%(pk)x; ldr r2, [r5, #0x30]; cmp r2, #0; beq plain; bl #0x%(pt)x
        @r2,0x%(OG)x
        ldrsh.w r3, [r2]; subs r0, r0, r3; ldrsh.w r3, [r2, #2]; subs r1, r1, r3; ldr r5, [r5, #0x28]
        ldr r2, [sp, #8]; muls r2, r5, r2; sub.w r0, r0, r2, asr #9; strh.w r0, [sp, #16]; ldr r2, [sp, #12]; muls r2, r5, r2; sub.w r1, r1, r2, asr #9; strh.w r1, [sp, #18]
        ldrsh.w r0, [r7]; lsls r0, r0, #4; strh.w r0, [sp, #20]; ldrsh.w r0, [r7, #2]; lsls r0, r0, #4; strh.w r0, [sp, #22]
        ldrsh.w r0, [r8]; muls r0, r5, r0; asrs r0, r0, #4; strh.w r0, [sp, #24]; ldrsh.w r0, [r8, #2]; muls r0, r5, r0; asrs r0, r0, #4; strh.w r0, [sp, #26]
        @r2,0x%(SC)x
        movs r0, #0; str r0, [r2]; add r6, sp, #16; add r7, sp, #20; add.w r8, sp, #24
     plain: ldrd r0, r1, [sp, #72]; strd r0, r1, [sp]; mov r0, r6; mov r1, r7; mov r2, r8; mov r3, sb; bl #0x%(body)x
        @r2,0x%(SC)x
        str r4, [r2]; add sp, #44; pop.w {r4,r5,r6,r7,r8,sb,pc}
    """ % dict(SC=p.turn, OG=0x8347839C, pk=p.pick, pt=p.point, body=body), "horizontal menus: numbers")


def add(p):
    SC = p.turn; blob, k = tables(); B = p.far(blob, "horizontal menus: tables"); k.update(SC=SC, B=B, YN=p.yes, OG=0x8347839C)
    base(p); k["pk"] = p.pick; k["pt"] = p.point; k["MV"] = p.moved; k["PO"] = p.popup; k["SD"] = p.side
    # r0 = rectangle (x0 y0 x1 y1, halfwords), r4 = regions -> the same on screen, at sp + 0 of the caller (the whole screen when there are several regions)
    k["ar"] = p.far("""
        push {r5,r6,r7,r8,sb,lr}; mov r6, r0; add r7, sp, #24; ldr r0, [r4]; cmp r0, #1; beq ok; ldr r0, [r4, #12]; cmp r0, #64; bne all
     ok: ldrsh.w r0, [r6]; ldrsh.w r1, [r6, #4]; subs r2, r1, r0; cmp.w r2, #900; blt n; ldrsh.w r2, [r6, #2]; ldrsh.w r3, [r6, #6]; subs r3, r3, r2; cmp.w r3, #500; bge all
     n: ldrsh.w r0, [r6]; ldrsh.w r1, [r6, #4]; adds r0, r0, r1; asrs r0, r0, #1; ldrsh.w r1, [r6, #2]; ldrsh.w r2, [r6, #6]; adds r1, r1, r2; asrs r1, r1, #1; bl #0x%(pk)x; ldrsh.w r0, [r6]; ldrsh.w r1, [r6, #2]; bl #0x%(pt)x; bl lim; mov r8, r0; mov sb, r1; ldrsh.w r0, [r6, #4]; ldrsh.w r1, [r6, #6]; bl #0x%(pt)x; bl lim
        cmp r0, r8; bge a; mov r2, r0; mov r0, r8; mov r8, r2
     a: cmp r1, sb; bge b; mov r2, r1; mov r1, sb; mov sb, r2
     b: strh.w r8, [r7]; strh.w sb, [r7, #2]; strh r0, [r7, #4]; strh r1, [r7, #6]; pop {r5,r6,r7,r8,sb,pc}
     all: movs r0, #0; str r0, [r7]; movw r0, #960; movt r0, #544; str r0, [r7, #4]; pop {r5,r6,r7,r8,sb,pc}
     lim: cmp r0, #0; it lt; movlt r0, #0; cmp r1, #0; it lt; movlt r1, #0; cmp.w r0, #960; it gt; movwgt r0, #960; cmp.w r1, #544; it gt; movwgt r1, #544; bx lr
    """ % k, "horizontal menus: area")
    # drawing one widget: r4 = widget, r0 = its place on screen (x0 y0 x1 y1, halfwords). "free": badges in battle (174 wide, low on the screen) go 22 up, clear of the help line
    node = p.far("""
        push {r4,r5,r6,r7,r8,lr}; sub sp, #8; mov r8, r0; mov r5, r4; ldr r0, [r5]; ldr r7, [r0, #0x2c]
        @r1,0x81000000
        subs r1, r7, r1; bic r1, r1, #1
        @r4,0x%(SC)x
        @r2,0x%(B)x
        mov r3, r2
     g: ldr r0, [r3], #8; cmp r0, #0; beq got; cmp r0, r1; bne g; ldr r0, [r3, #-4]
     got: tst.w r0, #0x8000; bne nm; tst.w r0, #0x200; beq nm; uxtb r0, r0; cmp r0, #%(CM)d; bne nf; ldrsh.w r6, [r5, #0x24]; cmp r6, #100; it lt; movlt r0, #%(CF)d
     nf: adds r0, #1; ldr r6, [r4, #8]; cmp r6, #0; bne had; ldr r6, [r4, #4]; cmp r6, #0; beq new; addw r3, r2, #%(OS)d; add.w r3, r3, r6, lsl #4; ldr r3, [r3, #12]; tst.w r3, #8; bne put
     new: str r0, [r4, #4]; b put
     had: addw r3, r2, #%(OS)d; add.w r3, r3, r6, lsl #4; ldr r3, [r3, #12]; tst.w r3, #4; bne keep
     put: str r0, [r4, #8]
     keep: movs r0, #0
     nm: movw r6, #0xfffe; cmp r0, r6; bne nd; movs r6, #1; str r6, [r4, #0xc]; movw r0, #0xffff
     nd: movs r6, #0; ldr.w ip, [r4, #4]; cmp.w ip, #0; bne sc; cmp r0, #0; beq st; b lx
     sc: lsrs r6, r0, #12; cmp r6, #1; it eq; moveq r0, #0; addw r3, r2, #%(OS)d; add.w r3, r3, ip, lsl #4; ldr.w ip, [r3]; ldr.w lr, [r3, #8]; add lr, r2
     l: subs.w ip, ip, #1; bmi lx; ldr r6, [lr], #8; cmp r6, r1; bne l; ldr r0, [lr, #-4]
     lx: movw r6, #0xffff; cmp r0, r6; beq none; tst.w r0, #0x400; bne move; tst.w r0, #0x800; bne place; cmp r0, #0; it eq; ldreq r0, [r3, #4]; uxtb r0, r0; add.w r6, r2, r0, lsl #2; ldr.w r6, [r6, #%(OT)d]; add r6, r2; b last
     place: ldrh.w r0, [r8]; ldrh.w r1, [r8, #6]; orr.w r1, r0, r1, lsl #16; addw r6, r2, #%(OP)d
     pl: ldr r0, [r6], #8; cmp r0, #0; beq none; cmp r0, r1; bne pl; ldr r0, [r6, #-4]; uxtb r0, r0; add.w r6, r2, r0, lsl #2; ldr.w r6, [r6, #%(OT)d]; add r6, r2; b last
     free: ldrsh.w r0, [r8]; ldrsh.w r1, [r8, #4]; subs r1, r1, r0; cmp r1, #174; bne fr; ldrsh.w r0, [r8, #2]; cmp.w r0, #300; blt fr; subs r0, #22; strh.w r0, [r8, #2]; ldrh.w r0, [r8, #6]; subs r0, #22; strh.w r0, [r8, #6]
     fr: movs r6, #0; str r6, [sp]; movw r0, #960; movt r0, #544; str r0, [sp, #4]; mov r0, sp; bl #0x810c1b2a; b both
     move: ldr.w ip, [r4, #4]; cmp.w ip, #0; beq free; ldr r6, [r3, #12]; tst.w r6, #2; bne free; ldr r6, [r4, #0x20]; cmp r6, #0; beq free; uxtb r0, r0; add.w r2, r2, r0, lsl #3; addw r2, r2, #%(OM)d; ldrd r0, r1, [r2]; ldrsh.w r2, [r8]; add r0, r2; ldrsh.w r2, [r8, #2]; add r1, r2
        push {r0,r1,r4,r5}; mov r4, r6; bl #0x%(pk)x; bl #0x%(pt)x; ldr r3, [r5, #0x28]
        @r6,0x%(MV)x
        movs r2, #1; str r2, [r6]; str r3, [r6, #0x20]; str r3, [r6, #0x30]; str r3, [r6, #0x38]; mov.w r2, #256; str r2, [r6, #0x3c]
        ldr r2, [sp]; muls r2, r3, r2; rsb r2, r2, r0, lsl #8; str r2, [r6, #0x28]; ldr r2, [sp, #4]; muls r2, r3, r2; rsb r2, r2, r1, lsl #8; str r2, [r6, #0x34]; pop {r0,r1,r4,r5}; b st
     none: movs r6, #0
     last: str r6, [r4, #0x20]
     st: mov r0, r8; cmp r6, #0; bne turned; bl #0x810c1b2a; b both
     turned: mov ip, r4; mov r4, r6; mov r6, ip; bl #0x%(ar)x; mov ip, r4; mov r4, r6; mov r6, ip; mov r0, sp; bl #0x810c1b2a
     both: mov r0, r8; bl #0x810c214c; str r6, [r4]; movs r0, #0; str r0, [r4, #0x14]; str r0, [r4, #0x18]; str r0, [r4, #0x1c]; mov r0, r5; blx r7; movs r0, #0; str r0, [r4]; add sp, #8; pop.w {r4,r5,r6,r7,r8,pc}
    """ % k, "horizontal menus: widget")
    p.org(0x810DB0F0, "add r0, sp, #4; bl #0x%x; b #0x810db106" % node, size=0x810DB106 - 0x810DB0F0, note="horizontal menus: widget")
    # limits set while a widget draws (scrolling help text)
    for va, back in ((0x810C1B2A, "push {r4,lr}; sub sp, #0x18; b.w #0x810c1b2e"), (0x810C1B7C, "push.w {r4,r5,r6,r7,r8,lr}; b.w #0x810c1b80")):
        c = p.far("""
        @r1,0x%x
        ldr r2, [r1]; cbnz r2, turn
     old: %s
     turn: push {r4,r5,r6,lr}; sub sp, #8; mov r5, r1; mov r6, r2; mov r4, r2; bl #0x%x; movs r0, #0; str r0, [r5]; mov r0, sp; ldrh r1, [r0]; cmp r1, #8; it gt; subgt r1, #5; strh r1, [r0]; bl old; str r6, [r5]; add sp, #8; pop {r4,r5,r6,pc}
        """ % (SC, back, k["ar"]), "horizontal menus: limits")
        p.org(va, "b.w #0x%x" % c, note="horizontal menus: limits")
    root = p.far("""
        @r1,0x%(SC)x
        movs r3, #0; ldr r2, [r1, #8]; str r2, [r1, #4]; str r3, [r1, #8]; ldr r2, [r1, #0xc]; str r2, [r1, #0x10]; str r3, [r1, #0xc]; b.w #0x810ba0d4
    """ % k, "horizontal menus: start of a pass")
    p.org(0x810BB032, "bl #0x%x" % root, note="horizontal menus: start of a pass")

    # frames made of nine pieces: r0 = x, r1 = y, r2 = width, r3 = height, on the stack picture, colour, flags (0x40 / 0x80: size of the picture), pieces. All pieces go by the middle of the frame
    frame = p.far("""
        @ip,0x%(SC)x
        ldr.w ip, [ip]; cmp.w ip, #0; bne go
     old: push.w {r4,r5,r6,r7,r8,sb,sl,fp,lr}; b.w #0x81051f96
     go: push.w {r4,r5,r6,r7,r8,lr}; sub sp, #32; mov r4, ip; strd r0, r1, [sp, #16]; strd r2, r3, [sp, #24]; ldr r6, [sp, #64]; tst.w r6, #0x80; it ne; movne.w r3, #496
        @r7,0x%(OG)x
        ldrsh.w r5, [r7]; add r0, r5; add.w r0, r0, r2, asr #1; ldrsh.w r5, [r7, #2]; add r1, r5; add.w r1, r1, r3, asr #1
        cmp.w r2, #300; blt small; cmp.w r3, #300; blt small; ldr r5, [r4, #4]; add r4, r5; b big
     small: ldr r5, [r4, #8]; add r4, r5
     big: bl #0x%(pk)x
        @r6,0x%(SC)x
        str r5, [r6, #0x1c]; ldrd r0, r1, [sp, #56]; strd r0, r1, [sp]; ldrd r0, r1, [sp, #64]; strd r0, r1, [sp, #8]; ldrd r0, r1, [sp, #16]; ldrd r2, r3, [sp, #24]; bl old
        movs r1, #0; str r1, [r6, #0x1c]; add sp, #32; pop.w {r4,r5,r6,r7,r8,pc}
    """ % k, "horizontal menus: frames")
    p.org(0x81051F92, "b.w #0x%x" % frame, note="horizontal menus: frames")

    # the other routine for frames of nine pieces: r0 = its parameters, first the rectangle (x0 y0 x1 y1, halfwords, from the origin of the widget)
    frame = p.far("""
        @ip,0x%(SC)x
        ldr.w ip, [ip]; cmp.w ip, #0; bne go
     old: push.w {r4,r5,r6,r7,r8,sb,sl,fp,lr}; b.w #0x8109ec4c
     go: push {r0,r4,r5,r6,r7,lr}; mov r4, ip
        @r6,0x%(OG)x
        ldrsh.w r1, [r0]; ldrsh.w r2, [r0, #4]; subs r3, r2, r1; adds r1, r1, r2; asrs r1, r1, #1; ldrsh.w r5, [r6]; adds r1, r1, r5; ldrsh.w r2, [r0, #2]; ldrsh.w r5, [r0, #6]; subs r7, r5, r2; adds r2, r2, r5; asrs r2, r2, #1; ldrsh.w r5, [r6, #2]; adds r2, r2, r5
        cmp.w r3, #300; bge big; cmp.w r7, #300; bge big; ldr r5, [r4, #8]; b in
     big: ldr r5, [r4, #4]
     in: add r4, r5; mov r0, r1; mov r1, r2; bl #0x%(pk)x
        @r6,0x%(SC)x
        str r5, [r6, #0x1c]; ldr r0, [sp]; bl old; movs r1, #0; str r1, [r6, #0x1c]; pop {r0,r4,r5,r6,r7,pc}
    """ % k, "horizontal menus: frames, second routine")
    p.org(0x8109EC48, "b.w #0x%x" % frame, note="horizontal menus: frames, second routine")
    battle(p, k); tag(p, k)

    k["q"] = p.far("mov ip, sp; push.w {r0,r1,r2,r3}; b.w #0x81160cf6", "horizontal menus: four corners, unchanged")
    # list below a card of the map menu (r0 = its rectangle, r4 = regions of the menu): until the cards are drawn everything goes
    # to the right of the card, at its height if there is room
    k["ls"] = p.far("""
        push.w {r4,r5,r6,r7,r8,lr}; mov r6, r0; ldr r0, [r6]; ldr r1, [r6, #8]; subs r7, r1, r0; adds r0, r0, r1; asrs r0, r0, #1; mov r8, r0; movs r1, #100; bl #0x%(pk)x; bl #0x%(pt)x
        mov r4, r1; mov r0, r8; movs r1, #200; bl #0x%(pt)x; movs r2, #230; muls r7, r2, r7; asrs r7, r7, #9; add.w r1, r7, #48; cmp r4, r1; it lt; movlt r4, r1; rsb.w r1, r7, #462; cmp r4, r1; it gt; movgt r4, r1
        @r5,0x%(PO)x
        movs r2, #0; movs r3, #28
     z: subs r3, #1; str.w r2, [r5, r3, lsl #2]; bne z
        movs r2, #1; str r2, [r5]; str r2, [r5, #0x40]; mov.w r2, #320; str r2, [r5, #0x24]; ldr r3, [r6, #4]; muls r2, r3, r2; rsb r2, r2, r0, lsl #8; str r2, [r5, #0x28]
        movs r2, #230; rsbs r3, r2, #0; str r3, [r5, #0x2c]; mul r2, r8, r2; add.w r2, r2, r4, lsl #8; str r2, [r5, #0x34]; movs r2, #240; str r2, [r5, #0x38]; movw r2, #341; str r2, [r5, #0x3c]
        movw r2, #4559; rsbs r3, r2, #0; str r3, [r5, #0x48]; mul r2, r4, r2; add.w r2, r2, r8, lsl #12; str r2, [r5, #0x4c]; movw r2, #3277; str r2, [r5, #0x50]; ldr r3, [r6, #4]; muls r2, r0, r2; rsb r2, r2, r3, lsl #12; str r2, [r5, #0x58]
        mov.w r2, #960; str r2, [r5, #0x64]; mov.w r2, #544; str r2, [r5, #0x68]
        @r1,0x%(SC)x
        ldr r2, [r1]; str r2, [r1, #0x24]; str r5, [r1]; movs r2, #3; str r2, [r1, #0xc]; mov r0, r5; pop.w {r4,r5,r6,r7,r8,pc}
    """ % k, "horizontal menus: list below a card")
    lc = p.far("""
        @r0,0x%(SC)x
        @r1,0x%(PO)x
        ldr r5, [r0]; cmp r5, r1; bne out; ldr r5, [r0, #0x24]; str r5, [r0]
     out: ldr.w r5, [sb, #0x168]; bx lr
    """ % k, "horizontal menus: cards after the list")
    p.org(0x8104D5AC, "bl #0x%x" % lc, note="horizontal menus: cards after the list")
    # list on the map (Go inside, Go outside): turns around its middle; r0 to r3 = x, y, width, height
    lm = p.far("""
        push {r0,r1,r2,r3,r4,r5,r6,lr}; add.w r0, r0, r2, asr #1; add.w r1, r1, r3, asr #1
        @r5,0x%(PO)x
        movs r4, #0; movs r6, #28
     z: subs r6, #1; str.w r4, [r5, r6, lsl #2]; bne z
        movs r4, #1; str r4, [r5]; str r4, [r5, #0x40]; mov.w r4, #256; str r4, [r5, #0x24]; rsb.w r4, r4, #0; str r4, [r5, #0x2c]; subs r4, r0, r1; lsls r6, r4, #8; str r6, [r5, #0x28]
        adds r6, r0, r1; lsls r6, r6, #8; str r6, [r5, #0x34]; movs r6, #243; str r6, [r5, #0x38]; movw r6, #270; str r6, [r5, #0x3c]; mov.w r6, #4096; str r6, [r5, #0x50]; rsb.w r6, r6, #0; str r6, [r5, #0x48]; mul r4, r4, r6; str r4, [r5, #0x58]
        adds r4, r0, r1; lsls r4, r4, #12; str r4, [r5, #0x4c]; asrs r3, r3, #1; asrs r2, r2, #1; subs r4, r0, r3; str r4, [r5, #0x5c]; adds r4, r0, r3; str r4, [r5, #0x64]; subs r4, r1, r2; str r4, [r5, #0x60]; adds r4, r1, r2; str r4, [r5, #0x68]
        @r1,0x%(SC)x
        str r5, [r1]; movs r2, #4; str r2, [r1, #0xc]; pop.w {r0,r1,r2,r3,r4,r5,r6,lr}; b.w #0x810523b8
    """ % k, "horizontal menus: list on the map")
    p.org(0x810632E4, "bl #0x%x" % lm, note="horizontal menus: list on the map")
    lm = p.far("""
        @r0,0x%(SC)x
        movs r1, #0; str r1, [r0]; ldr r0, [sp, #0x244]; ldrb.w r0, [r0, #0xa7]; cmp r0, #0; bx lr
    """ % k, "horizontal menus: end of the list on the map")
    p.org(0x81063716, "bl #0x%x; nop; nop" % lm, note="horizontal menus: end of the list on the map")
    # rectangles: r1 = x0 y0 x1 y1 (whole numbers), r2 = the same corners of the picture
    rect = p.far("""
        @ip,0x%(SC)x
        ldr.w ip, [ip]; cmp.w ip, #0; bne turn
     old: mov ip, sp; push.w {r0,r1,r2,r3}; b.w #0x811584da
     turn: push.w {r4,r5,r6,r7,r8,sb,sl,fp,lr}; sub sp, #68; mov r4, ip; mov r6, r1; mov r7, r2; mov r8, r0; mov sb, r3
        @r3,0x8104d018
        sub.w r3, lr, r3; cmp r3, #1; beq islist; movw ip, #0x3ed; cmp r3, ip; beq islist; movw ip, #0x56b; cmp r3, ip; bne nolist
     islist: mov r0, r6; bl #0x%(ls)x; mov r4, r0
     nolist:
        ldr r0, [r6]; ldr r1, [r6, #8]; ldr r2, [r6, #4]; ldr r3, [r6, #12]; subs.w fp, r1, r0; subs.w sl, r3, r2; cmp.w fp, #900; blt go; cmp.w sl, #500; blt go
        mov r0, r8; mov r1, r6; mov r2, r7; mov r3, sb; add sp, #68; pop.w {r4,r5,r6,r7,r8,sb,sl,fp,lr}; b old
     go: adds r0, r0, r1; asrs r0, r0, #1; adds r1, r2, r3; asrs r1, r1, #1; bl #0x%(pk)x
        ldr r2, [r5, #0x30]; cmp r2, #0; beq corners
        @r2,0x%(SC)x
        ldr r2, [r2, #0x1c]; cmp r2, #0; bne corners; str r2, [sp, #64]; cmp.w fp, #300; bge corners; cmp fp, sl; beq up; subs.w r2, fp, sl; it mi; rsbmi r2, r2, #0; lsls r2, r2, #3; cmp r2, fp; bgt list
        @r3,0x81051800
        ldr r2, [sp, #100]; subs r2, r2, r3; cmp.w r2, #0x1c00; bhs up
     list: orr.w r2, sl, fp, lsl #16
        @r3,0x%(B)x
        addw r3, r3, #%(OU)d
     u: ldr ip, [r3], #8; cmp.w ip, #0; beq corners; cmp ip, r2; bne u; ldr r2, [r3, #-4]; str r2, [sp, #64]; b up
     corners: ldrd r0, r1, [r6]; bl #0x%(pt)x; strd r0, r1, [sp]; ldr r0, [r6, #8]; ldr r1, [r6, #4]; bl #0x%(pt)x; strd r0, r1, [sp, #8]
        ldr r0, [r6]; ldr r1, [r6, #12]; bl #0x%(pt)x; strd r0, r1, [sp, #16]; ldrd r0, r1, [r6, #8]; bl #0x%(pt)x; strd r0, r1, [sp, #24]
        @r2,0x%(SC)x
        strh r0, [r2, #0x18]; strh r1, [r2, #0x1a]; ldrd r0, r1, [sp]
        ldr r3, [sp, #24]; cmp r3, r0; itt lt; strhlt r0, [r2, #0x18]; movlt r0, r3; ldr r3, [sp, #28]; cmp r3, r1; itt lt; strhlt r1, [r2, #0x1a]; movlt r1, r3; strh r0, [r2, #0x14]; strh r1, [r2, #0x16]; b uv
     up: ldrd r0, r1, [r6]; add.w r0, r0, fp, asr #1; add.w r1, r1, sl, asr #1; bl #0x%(pt)x; ldrsh.w r2, [sp, #64]; add r0, r2; ldrsh.w r2, [sp, #66]; add r1, r2; ldr r2, [r5, #0x28]; mul r3, r2, sl; asrs r3, r3, #8; mul r2, r2, fp; asrs r2, r2, #8; sub.w r0, r0, r2, asr #1; sub.w r1, r1, r3, asr #1; adds r2, r2, r0; adds r3, r3, r1
        strd r0, r1, [sp]; strd r2, r1, [sp, #8]; strd r0, r3, [sp, #16]; strd r2, r3, [sp, #24]
     uv: ldrd r0, r1, [r7]; ldrd r2, r3, [r7, #8]; strd r0, r1, [sp, #32]; strd r2, r1, [sp, #40]; strd r0, r3, [sp, #48]; strd r2, r3, [sp, #56]
        mov r0, r8; mov r1, sp; add r2, sp, #32; mov r3, sb; bl #0x%(q)x; add sp, #68; pop.w {r4,r5,r6,r7,r8,sb,sl,fp,pc}
    """ % k, "horizontal menus: rectangle")
    p.org(0x811584D4, "b.w #0x%x; nop" % rect, note="horizontal menus: rectangle")
    # filled rectangles, also used for outlines: r0 to r3 = x0 y0 x1 y1, on the stack the colour
    fill = p.far("""
        @ip,0x%(SC)x
        ldr.w ip, [ip]; cmp.w ip, #0; bne turn
     old: push.w {r4,r5,r6,r7,r8,sb,sl,fp,lr}; b.w #0x8115aa1c
     turn: push {r4,r5,r6,r7,lr}; sub sp, #20; mov r4, ip
        @r5,0x%(OG)x
        ldrsh.w r6, [r5]; add r0, r6; add r2, r6; ldrsh.w r6, [r5, #2]; add r1, r6; add r3, r6; strd r0, r1, [sp, #4]; strd r2, r3, [sp, #12]; adds r0, r0, r2; asrs r0, r0, #1; adds r1, r1, r3; asrs r1, r1, #1; bl #0x%(pk)x
        ldrd r0, r1, [sp, #4]; bl #0x%(pt)x; mov r6, r0; mov r7, r1; ldrd r0, r1, [sp, #12]; bl #0x%(pt)x; mov r2, r0; mov r3, r1; mov r0, r6; mov r1, r7
        cmp r0, r2; blt a; mov r6, r0; mov r0, r2; mov r2, r6; cmp r0, r2; it eq; addeq r2, #1
     a: cmp r1, r3; blt b; mov r6, r1; mov r1, r3; mov r3, r6; cmp r1, r3; it eq; addeq r3, #1
     b:
        @r5,0x%(OG)x
        ldrsh.w r6, [r5]; subs r0, r0, r6; subs r2, r2, r6; ldrsh.w r6, [r5, #2]; subs r1, r1, r6; subs r3, r3, r6
        ldr r6, [sp, #40]; str r6, [sp]; bl old; add sp, #20; pop {r4,r5,r6,r7,pc}
    """ % k, "horizontal menus: filled rectangle")
    p.org(0x8115AA18, "b.w #0x%x" % fill, note="horizontal menus: filled rectangle")
    # white outline of a picture in the gallery, drawn line by line: sl, r7 and sb, r8 = its corners
    c = p.far("""
        push {r0,r1,r2,r3,r4,r5,r6,lr}; sxth.w sb, sb; sxth.w r8, r8
        @r4,0x%(SC)x
        ldr r4, [r4]; cmp r4, #0; beq o; add.w r0, sl, sb; asrs r0, r0, #1; add.w r1, r7, r8; asrs r1, r1, #1; bl #0x%(pk)x
        mov r0, sl; mov r1, r8; bl #0x%(pt)x; mov r6, r0; mov r4, r1; mov r0, sb; mov r1, r7; bl #0x%(pt)x; mov sl, r6; mov r7, r4; mov sb, r0; mov r8, r1
     o: pop {r0,r1,r2,r3,r4,r5,r6,pc}
    """ % k, "horizontal menus: outline of a picture")
    p.org(0x81082486, "bl #0x%x; nop; nop" % c, note="horizontal menus: outline of a picture")
    # four free corners (r1 = x y x y x y x y), with one colour or with one for each corner
    for va, back, note in ((0x81160CF0, "mov ip, sp; push.w {r0,r1,r2,r3}; b.w #0x81160cf6", "four corners"), (0x8115C460, "push.w {r4,r5,r6,r7,r8,lr}; b.w #0x8115c464", "coloured corners")):
        c = p.far("""
        @ip,0x%x
        ldr.w ip, [ip]; cmp.w ip, #0; bne turn
     old: %s
     turn: push.w {r0,r1,r2,r3,r4,r5,r6,r7,r8,lr}; sub sp, #32; mov r4, ip; mov r6, r1; ldr r0, [r6]; ldr r1, [r6, #24]; adds r0, r0, r1; asrs r0, r0, #1; ldr r1, [r6, #4]; ldr r2, [r6, #28]; adds r1, r1, r2; asrs r1, r1, #1; bl #0x%x
        mov r7, sp; mov.w r8, #4
     n: ldrd r0, r1, [r6], #8; bl #0x%x; strd r0, r1, [r7], #8; subs.w r8, r8, #1; bne n
        ldrd r0, r1, [sp, #32]; ldrd r2, r3, [sp, #40]; mov r1, sp; bl old; add sp, #32; add sp, #16; pop.w {r4,r5,r6,r7,r8,pc}
        """ % (SC, back, k["pk"], k["pt"]), "horizontal menus: " + note)
        p.org(va, "b.w #0x%x%s" % (c, "; nop" if va == 0x81160CF0 else ""), note="horizontal menus: " + note)

    # place of an effect: r0 = effect, r1 = x y z w in units of 1.5 pixels from the middle of the screen, y up
    fx = p.far("""
        push {r0,r1,r2,r4,r5,r6,lr}; sub sp, #20
        @r3,0x%(B)x
        mov r6, r3; addw r3, r3, #%(OX)d
        @r0,0x81000000
        ldr r5, [sp, #44]; subs r5, r5, r0
     l: ldr r0, [r3], #12; cmp r0, #0; beq menu; cmp r5, r0; blo l; ldr r0, [r3, #-8]; cmp r5, r0; bhs l; ldr r0, [r3, #-4]; movw r3, #0xffff; cmp r0, r3; beq yn
     no: add sp, #20; pop.w {r0,r1,r2,r4,r5,r6,lr}
     old: push {r4,r5,r6,r7,lr}; sub sp, #0x14; b.w #0x810c6744
     menu:
        @r3,0x%(SC)x
        ldr r4, [r3]; cmp r4, #0; bne have; ldr r0, [r3, #0x10]; cmp r0, #3; beq list; ldr r3, [r3, #4]; cmp r3, #0; beq no; addw r4, r6, #%(OS)d; add.w r4, r4, r3, lsl #4; ldr r0, [r4, #4]; uxtb r0, r0; add.w r4, r6, r0, lsl #2; ldr.w r4, [r4, #%(OT)d]; add r4, r6; b have
     list:
        @r4,0x%(PO)x
        b have
     yn:
        @r4,0x%(YN)x
     have: vldmia r1, {s0, s1, s2, s3}; vstmia sp, {s0, s1, s2, s3}; vmov.f32 s4, #1.5; vmul.f32 s0, s0, s4; vmul.f32 s1, s1, s4; vcvt.s32.f32 s0, s0; vcvt.s32.f32 s1, s1
        vmov r0, s0; add.w r0, r0, #480; vmov r1, s1; rsb.w r1, r1, #272; bl #0x%(pk)x; bl #0x%(pt)x
        sub.w r0, r0, #480; rsb.w r1, r1, #272; vmov s0, r0; vmov s1, r1; vcvt.f32.s32 s0, s0; vcvt.f32.s32 s1, s1; vmov.f32 s4, #1.5; vdiv.f32 s0, s0, s4; vdiv.f32 s1, s1, s4; vstmia sp, {s0, s1}
        ldr r0, [sp, #20]; ldr r2, [sp, #28]; mov r1, sp; bl old; add sp, #32; pop {r4,r5,r6,pc}
    """ % k, "horizontal menus: sparkles")
    p.org(0x810C6740, "b.w #0x%x" % fx, note="horizontal menus: sparkles")
    # prompts: the box with Yes and No (r4 + 0x4a0 / 0x4a4 = its place; it covers x - 12 to x + 98, y - 12 to y + 160) is turned and goes to the middle of the screen, a little below
    # its window (p.low, from the caption window): X = y + 416 - y0, Y = top + x0 + 98 - x
    k["LOW"] = p.low
    yes = p.far("""
        push {r4,r5,r6,lr}; bl #0x810abf50; ldr.w r0, [r4, #0x498]; cmp r0, #0; beq plain; ldr.w r0, [r4, #0x4a0]; ldr.w r1, [r4, #0x4a4]
        @r2,0x%(LOW)x
        ldr r6, [r2]; adds r6, #22; movw r2, #430; cmp r6, r2; it gt; movgt r6, r2
        @r2,0x%(YN)x
        movs r3, #0; movs r4, #28
     z: subs r4, #1; str.w r3, [r2, r4, lsl #2]; bne z
        movs r3, #1; str r3, [r2]; str r3, [r2, #0x40]; mov.w r3, #256; str r3, [r2, #0x24]; str r3, [r2, #0x38]; str r3, [r2, #0x3c]; rsb.w r3, r3, #0; str r3, [r2, #0x2c]
        movw r4, #416; subs r4, r4, r1; adds r5, r0, r6; adds r5, #98; lsls r3, r4, #8; str r3, [r2, #0x28]; lsls r3, r5, #8; str r3, [r2, #0x34]
        mov.w r3, #4096; str r3, [r2, #0x50]; rsb.w r3, r3, #0; str r3, [r2, #0x48]; lsls r3, r5, #12; str r3, [r2, #0x4c]; rsbs r3, r4, #0; lsls r3, r3, #12; str r3, [r2, #0x58]
        movw r3, #404; str r3, [r2, #0x5c]; adds r3, #172; str r3, [r2, #0x64]; mov r3, r6; str r3, [r2, #0x60]; adds r3, #110; str r3, [r2, #0x68]
        @r1,0x%(SC)x
        str r2, [r1]; movs r3, #2; str r3, [r1, #0xc]
     plain: pop {r4,r5,r6,pc}
    """ % k, "horizontal menus: Yes and No")
    p.org(0x810ACA52, "bl #0x%x" % yes, note="horizontal menus: Yes and No")
    # the d-pad (r4 + 0x654, bits 4 to 7: up right down left) turns with the menu: down is the next column, right is further down in the column
    pad = p.far("""
        push {r1,r2}
        @r1,0x%(SC)x
        ldr r2, [r1, #0x10]; cmp r2, #2; beq go; cmp r2, #3; beq go; mov r0, r2; ldr r2, [r1, #4]; cmp r2, #0; beq out
        @r1,0x%(B)x
        addw r1, r1, #%(OS)d; add.w r1, r1, r2, lsl #4; ldr r2, [r1, #12]; tst.w r2, #16; bne swap; tst.w r2, #1; beq out; cmp r0, #0; beq go; tst.w r2, #2; beq out
     go: ldr.w r0, [r4, #0x654]; and r1, r0, #0xf0; bic r0, r0, #0xf0; lsls r2, r1, #1; and r2, r2, #0xe0; orrs r0, r2; lsrs r2, r1, #3; and r2, r2, #0x10; orrs r0, r2; str.w r0, [r4, #0x654]; b out
     swap: cmp r0, #0; bne out; ldr.w r0, [r4, #0x654]; and r1, r0, #0xa0; bic r0, r0, #0xa0; lsls r2, r1, #2; and r2, r2, #0x80; orrs r0, r2; lsrs r2, r1, #2; and r2, r2, #0x20; orrs r0, r2; str.w r0, [r4, #0x654]
     out: pop {r1,r2}; ands r0, r3, #0x100; b.w #0x810bb604
    """ % k, "horizontal menus: buttons")
    p.org(0x810BB600, "b.w #0x%x" % pad, note="horizontal menus: buttons")
    # touches on the front (sp + 0x20: number at + 12, from + 16 on 16 bytes each with x and y at + 2 and + 4, two units per pixel); the bottom line and the back button stay
    touch = p.far("""
        push.w {r4,r5,r6,r7,r8,lr}
        @r1,0x%(SC)x
        @r4,0x%(YN)x
        ldr r3, [r1, #0x10]; cmp r3, #2; beq go; cmp r3, #3; blt none
        @r4,0x%(PO)x
        b go
     none: ldr r2, [r1, #4]; cmp r2, #0; beq out
        @r5,0x%(B)x
        addw r4, r5, #%(OS)d; add.w r4, r4, r2, lsl #4; cmp r3, #0; beq ok; ldr r2, [r4, #12]; tst.w r2, #2; beq out
     ok: ldr r4, [r4, #4]; uxtb r4, r4; add.w r4, r5, r4, lsl #2; ldr.w r4, [r4, #%(OT)d]; add r4, r5
     go: ldr r5, [sp, #0x44]; add r6, sp, #0x48; cmp r5, #8; bhi out
     one: subs r5, #1; bmi out; ldrsh.w r7, [r6, #2]; asrs r7, r7, #1; ldrsh.w r8, [r6, #4]; asr.w r8, r8, #1
        cmp.w r8, #506; bge next; cmp.w r8, #464; blt in; cmp r7, #88; blt next
     in: ldr r3, [r4]; add.w r2, r4, #16
     reg: subs r3, #1; bmi next; ldr r0, [r2, #0x4c]; cmp r7, r0; blt nr; ldr r0, [r2, #0x54]; cmp r7, r0; bge nr; ldr r0, [r2, #0x50]; cmp r8, r0; blt nr; ldr r0, [r2, #0x58]; cmp r8, r0; blt hit
     nr: adds r2, #96; b reg
     hit: ldrd r0, r1, [r2, #0x34]; muls r0, r7, r0; mla r0, r8, r1, r0; ldr r1, [r2, #0x3c]; add r0, r1; asrs r0, r0, #12; movw r1, #959; bl lim; strh r0, [r6, #2]
        ldrd r0, r1, [r2, #0x40]; muls r0, r7, r0; mla r0, r8, r1, r0; ldr r1, [r2, #0x48]; add r0, r1; asrs r0, r0, #12; movw r1, #543; bl lim; strh r0, [r6, #4]
     next: adds r6, #16; b one
     lim: cmp r0, #0; it lt; movlt r0, #0; cmp r0, r1; it gt; movgt r0, r1; lsls r0, r0, #1; bx lr
     out: pop.w {r4,r5,r6,r7,r8,lr}; add r0, sp, #0x20; add r1, sp, #0xb0; b.w #0x810d9dd0
    """ % k, "horizontal menus: touch")
    p.org(0x810D9DCC, "b.w #0x%x" % touch, note="horizontal menus: touch")


def battle(p, k):
    """Speech bubbles and names in battle."""
    # text of a bubble, and the moon after it: the second set of regions of the bubble (pictures may be turned the other way)
    c = p.far("""
        push {r4,r5}
        @r4,0x%(SC)x
        ldr r5, [r4]; cmp r5, #0; beq o; push {r3}; ldr r3, [r5, #8]; add r5, r3; adds r5, #16; str r5, [r4, #0x1c]; pop {r3}
     o: pop {r4,r5}; b.w #0x810a132c
    """ % k, "battle: text of a bubble")
    p.org(0x81031CC6, "bl #0x%x" % c, note="battle: text of a bubble")
    # number of the piece with the tail, and its place (pieces of 26 after a corner of 54)
    for va, n, mul, was in ((0x81158948, 4, 0, "movs r0, #10"), (0x81158978, 4, 1, "movw r0, #314"), (0x811589D4, 4, 0, "movs r0, #6"), (0x811589DC, 4, 1, "movs r0, #210")):
        c = p.far("""
        @r0,0x%x
        ldr r0, [r0]; cmp r0, #0; beq o; ldr r0, [r0, #12]; %s bx lr
     o: %s; bx lr
        """ % (k["SC"], "movs r1, #26; muls r0, r1, r0; adds r0, #54;" if mul else "", was), "battle: tail of a bubble")
        p.org(va, "b.w #0x%x" % c, note="battle: tail of a bubble")
    # names on the badges (r0 = place): in one row around (x + dx, y + dy), at most 2 * half wide
    for va, after, dx, dy, half, size, rest in ((0x81090B14, 0x81090B18, -32, -14, 75, 218, "ldr r0, [r5, #0x64]; cmp.w r0, #0x12c"), (0x8109296A, 0x8109296E, 10, 38, 50, 185, "ldrsh.w r0, [r6]")):
        c = p.far("""
        push {r0,r1,r2,r3,r4,r5}
        @r5,0x%(SC)x
        ldr r1, [r5]; cmp r1, #0; bne o
        @r4,0x%(OG)x
        ldrsh.w r1, [r0]; ldrsh.w r2, [r4]; add r1, r2; add.w r1, r1, #%(dx)d; ldrsh.w r2, [r0, #2]; ldrsh.w r3, [r4, #2]; add r2, r3; add.w r3, r2, #%(dy)d
        @r4,0x%(SD)x
        cmp r3, #12; it lt; movlt r3, #12; lsls r0, r3, #8; str r0, [r4, #0x34]; sub.w r0, r3, #14; strh r0, [r5, #0x16]; add.w r0, r3, #14; strh r0, [r5, #0x1a]
        sub.w r0, r1, #%(half)d; strh r0, [r5, #0x14]; adds r0, #1; lsls r0, r0, #8; movs r3, #%(size)d; muls r2, r3, r2; subs r0, r0, r2; str r0, [r4, #0x28]; add.w r0, r1, #%(half)d; strh r0, [r5, #0x18]
        str r3, [r4, #0x24]; str r3, [r4, #0x38]; mov.w r0, #256; str r0, [r4, #0x3c]; movs r0, #1; str r0, [r4]; str r0, [r4, #0x40]; str r4, [r5]
     o: pop {r0,r1,r2,r3,r4,r5}; b.w #0x810c46ba
        """ % dict(k, dx=dx, dy=dy, half=half, size=size), "battle: name on a badge")
        p.org(va, "bl #0x%x" % c, note="battle: name on a badge")
        c = p.far("""
        @r0,0x%(SC)x
        @r1,0x%(SD)x
        ldr r2, [r0]; cmp r2, r1; bne o; movs r2, #0; str r2, [r0]
     o: """ % k + rest + "; bx lr", "battle: after the name")
        p.org(after, "bl #0x%x%s" % (c, "; nop" if va == 0x81090B14 else ""), note="battle: after the name")



def tag(p, k):
    """Name of a place on the map: the tag turns, and goes to the right of the place, or to the left of it at the edge of the screen."""
    # on the stack: +0x24 x and +0x26 y of the tag, +0x28 and +0x2A the place on the map; r8 = widget (+0x58, +0x5A what the map has scrolled), r4 = picture of the tag
    c = p.far("""
        push {r0,r2,r3,r4,r5,r6,r7,lr}
        @r5,0x%(SC)x
        @r6,0x%(TG)x
        ldr r0, [r5]; cmp r0, #0; bne o; movs r2, #64; movs r3, #190; cbz r4, s; ldr r0, [r4, #12]; ldr r0, [r0]; ldrh r2, [r0, #0x1e]; ldrh r3, [r0, #0x20]
     s: movs r7, #230; ldrsh.w r0, [sp, #0x44]; adds r0, r0, r2; muls r0, r7, r0; muls r2, r7, r2; asrs r2, r2, #8; muls r3, r7, r3; asrs r3, r3, #8
        ldrsh.w r1, [sp, #0x4a]; ldrsh.w r4, [r8, #0x5a]; subs r1, r1, r4; sub.w r1, r1, r2, asr #1; cmp r1, #4; it lt; movlt r1, #4; rsb.w r4, r2, #500; cmp r1, r4; it gt; movgt r1, r4
        add.w r0, r0, r1, lsl #8; str r0, [r6, #0x34]
        ldrsh.w r1, [sp, #0x48]; ldrsh.w r4, [r8, #0x58]; subs r1, r1, r4; add.w r0, r1, #46; adds r4, r0, r3; cmp.w r4, #956; ble f; subs r0, r1, r3; subs r0, #46
     f: ldrsh.w r1, [sp, #0x46]; muls r1, r7, r1; lsls r0, r0, #8; subs r0, r0, r1; str r0, [r6, #0x28]; str r7, [r6, #0x24]; str r7, [r6, #0x38]; rsbs r7, r7, #0; str r7, [r6, #0x2c]
        mov.w r0, #256; str r0, [r6, #0x3c]; movs r0, #1; str r0, [r6]; str r0, [r6, #0x40]; movs r0, #0; str r0, [r5, #0x14]; str r0, [r5, #0x18]; str r6, [r5]
     o: ldrsh.w r1, [sp, #0x44]; ldrsh.w ip, [sp, #0x46]; ldr r4, [sp, #12]; cmp r4, #0; pop {r0,r2,r3,r4,r5,r6,r7,lr}; push {lr}; mov lr, ip; pop {pc}
    """ % dict(k, TG=p.tag), "map: tag of a place")
    for va in (0x81063BAE, 0x81063EEE): p.org(va, "bl #0x%x; nop; nop" % c, note="map: tag of a place")
    c = p.far("""
        push {r2,r3,r4}
        @r2,0x%(SC)x
        @r3,0x%(TG)x
        ldr r4, [r2]; cmp r4, r3; bne o; movs r4, #0; str r4, [r2]
     o: ldr r0, [r0]; cmp r0, r1; pop {r2,r3,r4}; bx lr
    """ % dict(k, TG=p.tag), "map: after the tag")
    # tags of enemies: the text starts after the picture of the element
    t = p.far("""
        push {r0,r1,r2,r3}
        @r0,0x%(SC)x
        @r1,0x%(TG)x
        ldr r2, [r0]; cmp r2, r1; bne o; ldrsh.w r2, [r0, #0x14]; adds r2, #36; strh r2, [r0, #0x14]
     o: pop {r0,r1,r2,r3}; b.w #0x810c46ba
    """ % dict(k, TG=p.tag), "map: text of an enemy tag")
    p.org(0x81064302, "bl #0x%x" % t, note="map: text of an enemy tag")
    p.org(0x810643E8, "bl #0x%x" % c, note="map: after the tag")


def text(p, V, hstr, side):
    """Rows of text in a turned region: continues the sideways routine (engine_patch.vertical), which has filled the state at V in the original layout
    (+4 x, +8 y, +0xC column width, +0x10 height of 28 units); r5 = text, r7 = most characters, r8 = colour, sb = column width. side: where that routine goes on for other regions."""
    base(p)
    k = dict(SC=p.turn, h=hstr, pk=p.pick, OG=0x8347839C, side=side, PO=p.popup)
    return p.far("""
        ldr r0, [r4, #0x10]; str r0, [sp, #8]
     line:
        @r2,0x%(OG)x
        ldr r0, [r4, #4]; ldrsh.w r3, [r2]; add r0, r3; add.w r0, r0, sb, asr #1; ldr r1, [r4, #8]; ldrsh.w r3, [r2, #2]; add r1, r3; adds r1, #6
        @r2,0x%(SC)x
        push {r4,r5}; ldr r4, [r2]; ldr r3, [r4, #8]; add r4, r3; bl #0x%(pk)x; mov r6, r5; pop {r4,r5}; ldr r2, [r6, #0x30]; cmp r2, #0; bne row; ldr r0, [sp, #8]; str r0, [r4, #0x10]; str.w sb, [r4, #0xc]; b.w #0x%(side)x
     row: ldr r0, [r4, #4]; ldr r1, [r4, #8]; ldr r2, [r4, #0x24]; ldr r3, [r4, #0x28]; strd r0, r1, [r4, #0x24]; cmp r0, r2; bne go; cmp r1, r3; ble go
        ldr r2, [r4, #0x2c]; adds r2, #6; cmp r1, r2; it lt; movlt r1, r2
     go:
        @r2,0x%(OG)x
        ldrsh.w r3, [r2]; add r0, r3; ldrsh.w r3, [r2, #2]; add r1, r3; add.w r0, r0, sb, asr #1
        ldr r2, [r6, #0x14]; muls r1, r2, r1; ldr r2, [r6, #0x18]; add r1, r2; asrs r1, r1, #8; ldr r2, [r6, #0x1c]; muls r2, r0, r2; ldr r3, [r6, #0x24]; add r2, r3; asrs r2, r2, #8
        ldr r3, [r6, #0x28]; mul r0, r3, sb; asrs r0, r0, #8; str r0, [r4, #0xc]; sub.w r2, r2, r0, asr #1
        @r3,0x%(OG)x
        ldrsh.w r0, [r3]; subs r1, r1, r0; str r1, [r4, #4]; ldrsh.w r0, [r3, #2]; subs r2, r2, r0; str r2, [r4, #8]
        ldr r3, [r6, #0x28]; ldr r0, [sp, #8]; muls r0, r3, r0; asrs r0, r0, #8; str r0, [r4, #0x10]; movs r0, #16; str r0, [r4, #0x14]; movs r0, #2; str r0, [r4]; ldr r0, [r6, #0x2c]; str r0, [r4, #0x30]
        @r3,0x%(SC)x
        ldr r0, [r3]; str r0, [r4, #0x34]; movs r0, #0; str r0, [r3]; ldrsh.w r0, [r3, #0x14]; ldrsh.w r1, [r3, #0x18]; subs r1, r1, r0; cmp r1, #40; blt put; cmp r1, #230; bgt put
        ldr r0, [r3, #0xc]; cmp r0, #3; bne mid; ldr r0, [r4, #0x34]
        @r1,0x%(PO)x
        cmp r0, r1; beq put
     mid:        movs r0, #0; movs r1, #0; mov r2, r5; mov r3, r8; str r7, [sp]; str r0, [sp, #4]; bl #0x%(h)x
        ldr r1, [r4, #0x10]; muls r0, r1, r0; ldr r1, [r4, #0x14]; muls r0, r1, r0; mov.w r1, #448; bl #0x81157d10; movs r1, #16; str r1, [r4, #0x14]
        @r3,0x%(SC)x
        @ip,0x%(OG)x
        ldrsh.w lr, [ip]; ldr r1, [r4, #4]; add r1, lr; ldrsh.w r2, [r3, #0x14]; subs r1, r1, r2; cmn.w r1, #4; blt put; ldrsh.w r1, [r3, #0x18]; ldr r2, [r4, #4]; add r2, lr; cmp r2, r1; bge put
        ldrsh.w ip, [ip, #2]; ldr r2, [r4, #8]; add r2, ip; adds r2, #6; ldrsh.w ip, [r3, #0x16]; cmp r2, ip; blt put; ldrsh.w ip, [r3, #0x1a]; cmp r2, ip; bge put
        ldrsh.w r2, [r3, #0x14]; adds r1, r1, r2; subs r1, r1, r0; asrs r1, r1, #1; sub.w r1, r1, lr; str r1, [r4, #4]
     put: str r7, [sp]; movs r0, #1; str r0, [sp, #4]; movs r0, #0; movs r1, #0; mov r2, r5; mov r3, r8; bl #0x%(h)x
        mov r5, r1; ldr r1, [r4, #0x10]; muls r0, r1, r0; ldr r1, [r4, #0x14]; muls r0, r1, r0; mov.w r1, #448; bl #0x81157d10
        @r3,0x%(OG)x
        ldrsh.w r3, [r3]; add r0, r3; ldr r1, [r4, #4]; add r0, r1; lsls r0, r0, #8; ldr r1, [r6, #0x18]; subs r0, r0, r1; ldr r1, [r6, #0x14]; bl #0x81157d10
        @r3,0x%(OG)x
        ldrsh.w r3, [r3, #2]; subs r0, r0, r3; str r0, [r4, #0x2c]
        @r3,0x%(SC)x
        ldr r0, [r4, #0x34]; str r0, [r3]; movs r0, #0; str r0, [r4]; str r0, [r4, #0x30]
        ldr r0, [r4, #0x28]; str r0, [r4, #8]; ldr r0, [r4, #0x24]; sub.w r0, r0, sb; str r0, [r4, #4]; ldrb r0, [r5, #-1]; cmp r0, #10; beq.w line
        add sp, #12; pop.w {r4,r5,r6,r7,r8,sb,pc}
    """ % k, "horizontal menus: text")
