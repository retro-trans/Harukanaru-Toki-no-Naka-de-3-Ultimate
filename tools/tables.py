"""Dump the script name tables embedded in the program to work/source/tables.json."""
import json, os
import elf


def s(p):
    try: return elf.cstr(p) if elf.isptr(p) else None
    except ValueError: return None


def main():
    t = {}
    t["ctl"] = {}
    for i in range(200):
        r = elf.u32(0x811C31B4 + 20 * i, 5)
        n = s(r[3])
        if n is None or 0x811C31B4 + 20 * i >= 0x811C34AC: break
        t["ctl"][i] = [n, s(r[4]) or "", r[0], r[1], r[2]]
    t["var"] = {i: s(elf.u32(0x811C34AC + 4 * i)) for i in range(0x56)}
    t["kw"] = {i: s(elf.u32(0x811C3604 + 4 * i)) for i in range((0x811C368C - 0x811C3604) // 4)}
    for k, a, e in (("func", 0x811C368C, 0x811C3A2C), ("cmd", 0x811C3A2C, 0x811C3F7C)):
        t[k] = {}
        for i in range((e - a) // 16):
            r = elf.u32(a + 16 * i, 4); t[k][i] = [s(r[2]), s(r[3]) or "", r[0], r[1]]
    t["op"] = {i: s(elf.u32(0x811C3F7C + 4 * i)) for i in range(9)}
    t["const"] = {}
    for i in range((0x811C31B4 - 0x811C051C) // 8):
        v, p = elf.u32(0x811C051C + 8 * i, 2); t["const"][i] = [v, s(p)]
    json.dump(t, open(os.path.join(elf.ROOT, "work/source/tables.json"), "w", encoding="utf8"), ensure_ascii=False, indent=0)
    return t


if __name__ == "__main__":
    t = main()
    for k in ("ctl", "kw", "func", "op"): print(k, {i: (v[0] if isinstance(v, list) else v) for i, v in t[k].items()})
    print("cmd", {i: v[0] for i, v in t["cmd"].items()})
    print("const n", len(t["const"]), [(i, v) for i, v in list(t["const"].items())[:12]])
