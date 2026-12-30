"""Titles of linked words, names, places, items and skills (the name file of DATA.BIN, entries 4004 = tables, 6003 = strings).
usage: titles.py export            write work/source/text/titles.json (local only)
       titles.py import FILE       lines "number|English" -> work/translation/en/titles.json
Numbers 0..999 are real titles ({wN} in the script, with a dictionary entry w(631+N)); 1000 and up only add a reading to kanji.
Dialogue draws the English titles; menus that are still vertical keep the original ones (see engine_patch.titles)."""
import hashlib, json, os, re, struct, sys
import cdar

ROOT = cdar.ROOT; TAB, POOL, FIRST = 4004, 6003, 0x465C
EN = os.path.join(ROOT, "work/translation/en/titles.json")
DEFAULT = {1000: "Kasuga", 1001: "Nozomi", 1090: "Nozomi Kasuga"}                    # shown when the player keeps the default heroine name

# names of the speakers in the text log and on text name plates (at most 6 cells); others use their title
SHORT = {1: "Masaomi", 2: "Kurou", 3: "Hinoe", 4: "Benkei", 5: "Yuzuru", 6: "Kagetoki", 7: "Atsumori", 8: "Ridvan", 9: "Saku", 10: "Hakuryuu", 11: "Shirogane", 12: "Tomomori", 13: "Yoritomo", 14: "Masako",
         15: "Kiyomori", 16: "Tsunemasa", 17: "Tadanori", 18: "Koremori", 20: "Antoku", 21: "Go-Shirakawa", 22: "Yasuhira", 23: "Hidehira", 32: "Rokudai", 76: "Masaomi", 77: "Yuzuru"}
SPEAKER = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 570, 14, 11, 12, 13, 15, 16, 17, 18, 19, 20, 571, 572, 21, 22, 23, 24, 25, 26, 0, 0, 770, 771, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45,
           574, 575, 576, 0, 772, 773, 25, *range(800, 816), 1, 5, 30, 817, 808, 28, 33, 34, 35, 574, 818, 818]          # title of each speaker number (read from the running game)
MARK, HERE = 0x2000, 1999                                    # English records ask for title N as word MARK + N; MARK + HERE says that the next own name is wanted in English
LOG, SIZE = 1002, 1003 + len(SPEAKER)                          # log names follow the 1002 title offsets

# enemies in battle: 120 records of 0x34 bytes in the table file, each starting with a name of at most 13 bytes
FOES, FOE = 0xE987, 0x34
ENEMY = {"犬神": "Inugami", "むささび": "Musasabi", "かまいたち": "Kamaitachi", "風神": "Fuujin", "鬼火": "Onibi", "土蜘蛛": "Tsuchigumo", "ヤタガラス": "Yatagarasu", "火車": "Kasha", "式神": "Shikigami",
         "小鬼": "Kooni", "おろち": "Orochi", "きつね": "Kitsune", "かわほり": "Kawahori", "古鏡": "Kokyou", "天狗": "Tengu", "しょうけら": "Shoukera", "蝶": "Chou", "ミズチ": "Mizuchi", "琵琶精": "Biwa Spirit",
         "化け蟹": "Bakegani", "怨霊武者": "Onryou Warrior", "死霊武者": "Shiryou Musha", "幽霊": "Yuurei", "平家武者": "Heike Warrior", "源氏武者": "Genji Warrior", "荼吉尼天": "Dakiniten", "黒龍": "Kokuryuu",
         "平清盛": "Kiyomori", "平知盛": "Tomomori", "平忠度": "Tadanori", "リズヴァーン": "Ridvan", "還内府": "Kaeri Naifu", "平経正": "Tsunemasa", "平惟盛": "Koremori", "水虎": "Water Tiger", "青龍": "Seiryuu",
         "朱雀": "Suzaku", "白虎": "Byakko", "玄武": "Genbu", "桜花精": "Blossom Spirit", "羅刹女": "Rakshasi", "鉄鼠": "Tesso", "滝夜叉": "Takiyasha", "落ち武者": "Fugitive", "雪女": "Yuki-onna",
         "イツマデ": "Itsumade", "彭侯": "Houkou", "藤原泰衡": "Yasuhira", "時空の幻影": "Time Phantom", "観音": "Kannon"}


def foes(enc, tab):
    tab = bytearray(tab)
    for k in range(120):
        o = FOES + k * FOE; s = tab[o:o + 14].split(b"\0")[0].decode("cp932"); m = re.match(r"\D+", s)[0]; new = enc(ENEMY[m])
        assert len(new) <= 13, (s, len(new)); tab[o:o + 14] = new + bytes(14 - len(new))
    return bytes(tab)


def names(T): return {LOG + k: SHORT.get(k) or T[t][0].upper() + T[t][1:] for k, t in enumerate(SPEAKER) if t in T}


def source():
    c = cdar.Cdar(); t = c.data(TAB); p = c.data(POOL); z = lambda o: p[o:p.index(0, o)].decode("cp932")
    return [z(struct.unpack_from("<H", t, FIRST + 4 * k)[0]) for k in range(2000)]


def fingerprint(s): return hashlib.sha1(s.encode()).hexdigest()[:10]


def load(): return {int(k[1:]): v["en"] for k, v in json.load(open(EN if os.path.exists(EN) else EN[:-5] + ".en.json", encoding="utf8")).items()}


def table(enc, T):
    """SIZE offsets (0 = none) and the strings; enc turns English into game text."""
    T = {**T, **DEFAULT, **names(T)}; off = [0] * SIZE; b = bytearray()
    for k, s in sorted(T.items()): off[k] = 2 * SIZE + len(b); b += enc(s) + b"\0"
    assert 2 * SIZE + len(b) < 65536 and all(len(enc(T[k])) <= 12 for k in T if LOG <= k < 1090); return struct.pack("<%dH" % SIZE, *off) + bytes(b)


# Menus have little room for names: shorter forms used there only, and the room in pixels
MENU = {476: "Ryuujin Priestess", 477: "White Priestess", 478: "Black Priestess", 49: "Kinokawa", 52: "Mikusa", 500: "Heaven Seiryuu", 501: "Earth Seiryuu", 502: "Heaven Suzaku", 503: "Earth Suzaku", 504: "Heaven Byakko", 505: "Earth Byakko", 506: "Heaven Genbu", 507: "Earth Genbu",
        2: "Minamoto no Yoshitsune", 20: "Emperor Go-Shirakawa", 195: "Dark Blessing", 196: "Light Blessing", 212: "Resist Element", 213: "Formation Def.", 208: "Formation Atk.", 219: "Headlong", 220: "Cloud Vanish", 209: "Four Gods",
        162: "Gouzanze Mantra", 163: "Gundari Mantra", 164: "Daiitoku Mantra", 165: "Kongou Yasha Mantra"}
# places on the map card (square on the map)
MENU.update({60: "Shimogamo", 71: "Nagaoka Shrine", 76: "Wakamiya Ave.", 77: "Hidden Inari", 78: "Tsurugaoka", 80: "Kajiwara house", 83: "Imakumano", 96: "Shionomisaki", 115: "Mikusa summit"})
# names above 999 that the menus do show: chapter titles (in two parts), short skill names in battle, rooms of the house: {number: (name, room)}
HIGH = {1277: (" Pilgrimage", 150), 1278: (" Incident", 150), 1160: ("Atonement", 270), 1289: ("Eternal Recurrence", 270),
        1086: ("Purify", 68), 1087: ("Counter", 68), 1088: ("Bullet", 68), 1089: ("Power Atk", 68), 1090: ("Conceal", 68), 1091: ("Requiem", 68),
        1510: ("Gate", 150), 1511: ("Room 1", 150), 1512: ("Veranda", 150), 1513: ("Garden", 150), 1514: ("Room 2", 150), 1515: ("Earthen floor", 150), 1516: ("Room 3", 150)}
ROOM = [(1, 45, 300), (46, 56, 100), (57, 136, 150), (530, 539, 150), (137, 166, 210), (167, 225, 135), (226, 299, 300), (476, 480, 135), (500, 507, 135)]


def menu(T, width, squeeze):
    """Names for the menus, squeezed to their room (see labels.py)."""
    M = {k: v[:1].upper() + v[1:] for k, v in {**T, **{k: v for k, v in MENU.items() if k in T}}.items()}       # in a list every name starts with a capital
    for a, b, room in ROOM:
        for k in range(a, b + 1):
            if k in M:
                q = squeeze(width(M[k]), room); assert q is not None, ("name too long for the menus", k, M[k], width(M[k]), room)
                if q: M[k] = chr(q) + M[k]
    for k, (s, room) in HIGH.items():
        q = squeeze(width(s), room); assert q is not None, ("name too long for the menus", k, s, width(s), room); M[k] = (chr(q) if q else "") + s
    return M


def pool(enc, T, tab, size):
    """The game's own name file in English, for the menus: (tables, strings). Most names from 1000 on were kanji with a reading and are left empty; the menus use the ones in HIGH."""
    tab = bytearray(tab); b = bytearray(2)
    for k in range(2000):
        o = 0
        if k in T and (k < 1000 or k in HIGH): o = len(b); b += enc(T[k]) + b"\0"
        struct.pack_into("<2H", tab, FIRST + 4 * k, o, 0)
    places = {struct.unpack_from("<H", tab, 0x2F7E + 2 * 2 * i)[0] for i in range(16 * 20)} - {0}       # names on the map card
    assert not [k for k in places if k not in T], ("places without an English name", [k for k in places if k not in T])
    assert len(b) <= size; return bytes(tab), bytes(b) + bytes(size - len(b))


if __name__ == "__main__":
    src = source()
    if sys.argv[1] == "export":
        json.dump({"t%d" % k: s for k, s in enumerate(src) if s.strip("\u3000")}, open(os.path.join(ROOT, "work/source/text/titles.json"), "w", encoding="utf8"), ensure_ascii=False, indent=0)
    else:
        d = json.load(open(EN, encoding="utf8")) if os.path.exists(EN) else {}
        for l in open(sys.argv[2], encoding="utf8"):
            if l.strip(): k, s = l.rstrip("\n").split("|", 1); d["t" + k] = {"src": fingerprint(src[int(k)]), "en": s}
        left = [k for k in range(1000) if src[k].strip("\u3000") and "t%d" % k not in d]
        json.dump(d, open(EN, "w", encoding="utf8"), ensure_ascii=False, indent=1); print(len(d), "titles, missing:", [(k, src[k]) for k in left])
