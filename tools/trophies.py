"""Write an English copy of the trophy list: trophies.py OUT.TRP

OPTIONAL. The two text files inside carry a Sony signature that cannot be renewed. The emulator does not check it, but a real
Vita may refuse the changed file (trophies missing, or the game not starting), so it is never part of the default patch."""
import hashlib, os, re, struct, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "work/source/original/sce_sys/trophy/NPWR11890_00/TROPHY.TRP")
ONE = ["Masaomi Arikawa", "Minamoto no Kurou Yoshitsune", "Hinoe", "Musashibou Benkei", "Yuzuru Arikawa", "Kajiwara Kagetoki", "Taira no Atsumori", "Ridvan"]
SHORT = ["Masaomi", "Kurou", "Hinoe", "Benkei", "Yuzuru", "Kagetoki", "Atsumori", "Ridvan", "Saku", "Hakuryuu", "Shirogane", "Tomomori"]
TEXT = ([("White Dragon's Priestess", "Earned every trophy")] + [("Chapter %d Clear" % n, "Cleared Chapter %d of the first fate" % n) for n in range(1, 8)]
        + [("Asura", "Defeated 100 Onryou"), ("Godspeed", "Made 100 swift attacks"),
           ("Defeat Ending", "Saw an ending with only \"The End\" and no credits"), ("Common Ending", "Saw the common ending"), ("Common Sixteenth Night", "Saw the common Sixteenth Night Ending")]
        + [("%s Ending" % s, "Saw one of %s's endings" % ONE[i] if i < 8 else "Saw %s's ending" % ("Taira no Tomomori" if s == "Tomomori" else s)) for i, s in enumerate(SHORT)]
        + [("Sixteenth Night Endings", "Saw all 8 Sixteenth Night Endings"), ("Grand Finale", "Saw the Grand Finale"), ("All CGs", "Collected every CG"),
           ("All Event Spells", "Learned every spell taught in events"), ("All Coop Skills", "Collected every cooperative skill")])
TITLE = ("Harukanaru Toki no Naka de 3 Ultimate", "Trophies for Harukanaru Toki no Naka de 3 Ultimate")


def english(raw):
    esc = lambda s: s.replace("&", "&amp;").replace('"', "&quot;"); t = raw.rstrip(b"\0").decode("utf8")
    t = re.sub(r"<title-name>.*?</title-name>", "<title-name>%s</title-name>" % TITLE[0], t); t = re.sub(r"<title-detail>.*?</title-detail>", "<title-detail>%s</title-detail>" % TITLE[1], t)
    def one(m):
        n, d = map(esc, TEXT[int(m[2])]); return m[1] + re.sub(r"<detail>.*?</detail>", "<detail>%s</detail>" % d, re.sub(r"<name>.*?</name>", "<name>%s</name>" % n, m[3], flags=re.S), flags=re.S)
    t = re.sub(r'(<trophy id="(\d+)")(.*?</trophy>)', one, t, flags=re.S); b = t.encode(); assert len(b) <= len(raw), "%d bytes too long" % (len(b) - len(raw))
    assert not re.search(r"[^\x00-\x7f]", t), "Japanese left"
    return b + b"\n" * (len(raw) - len(b))


def build():
    d = bytearray(open(SRC, "rb").read()); same = lambda x: hashlib.sha1(x[:0x1C] + bytes(20) + x[0x30:]).digest()
    assert same(d) == d[0x1C:0x30], "unknown checksum"
    n, size = struct.unpack(">II", d[0x10:0x18])
    for i in range(n):
        e = 0x40 + i * size; o, l = struct.unpack(">QQ", d[e + 32:e + 48])
        if d[e:e + 32].split(b"\0")[0].endswith(b".SFM"): d[o:o + l] = english(bytes(d[o:o + l]))
    d[0x1C:0x30] = same(d); return bytes(d)


if __name__ == "__main__":
    os.makedirs(os.path.dirname(os.path.abspath(sys.argv[1])), exist_ok=True); open(sys.argv[1], "wb").write(build()); print("written; optional, not signed: see the note in this file")
