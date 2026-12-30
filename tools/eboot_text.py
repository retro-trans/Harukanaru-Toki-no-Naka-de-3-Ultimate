"""Japanese strings stored in the program itself. usage: eboot_text.py   writes work/source/text/eboot.json and prints a summary"""
import collections, json, os, re
from elfpatch import Program, ROOT

ONE = rb"(?:[\x81-\x84\x88-\x9f\xe0-\xea][\x40-\x7e\x80-\xfc])"; RX = re.compile(rb"(?<=\0)(?:" + ONE + rb"|[\x20-\x7e\n]){1,}(?=\0)")


def strings():
    p = Program(); out = []
    for s in (0, 1):
        for m in RX.finditer(bytes(p.seg[s])):
            b = m.group()
            if not re.search(ONE, b): continue
            try: t = b.decode("cp932")
            except UnicodeDecodeError: continue
            if re.search("[\u3041-\u30ff\u4e00-\u9fff]", t): out.append(dict(id="e%08x" % (p.base[s] + m.start()), size=len(b), jp=t))
    return out


if __name__ == "__main__":
    S = strings(); json.dump(S, open(os.path.join(ROOT, "work/source/text/eboot.json"), "w", encoding="utf8"), ensure_ascii=False, indent=0)
    print("strings", len(S), "characters", sum(len(x["jp"]) for x in S), "unique", len({x["jp"] for x in S}), "of 1-2 characters", sum(len(x["jp"]) < 3 for x in S))
