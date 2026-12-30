"""TEST ONLY: put a copy of the built program into the project emulator in which every memory in Extras counts as seen.
Put the real program back with: unlock_test.py restore"""
import os, shutil, struct, sys
from elfpatch import ROOT
from fself import make
APP = os.path.join(ROOT, "work/emulator/vita3k/portable/fs/ux0/app/PCSG00992/eboot.bin"); B = os.path.join(ROOT, "work/build")
if os.path.exists(APP): os.chmod(APP, 0o666)
if sys.argv[1:] == ["restore"]: shutil.copy(B + "/eboot.bin", APP); print("restored"); sys.exit()
d = bytearray(open(B + "/eboot.elf", "rb").read()); po = struct.unpack_from("<I", d, 28)[0]; s = struct.unpack_from("<8I", d, po); o = 0x8103CC2E - s[2] + s[1]
rel = 0x8103CF36 - (0x8103CC30 + 4); assert d[o:o + 2].hex() != "", o
d[o:o + 4] = struct.pack("<HH", 0x2001, 0xE000 | (rel >> 1 & 0x7FF)); 
if "chooser" in sys.argv:                               # the chapter list waits for the player already at the end of Chapter 1
    o = 0x8105837A - s[2] + s[1]; assert d[o + 1] == 0xD0, d[o:o + 2].hex(); d[o:o + 2] = struct.pack("<H", 0xE000 | ((0x810583AE - 0x8105837E) >> 1))
    o = 0x8105B834 - s[2] + s[1]; assert d[o:o + 2].hex() == "8df8", d[o:o + 4].hex(); d[o:o + 4] = bytes.fromhex("00bf00bf")   # and ignores skipping
def put(at, old, new):
    o = at - s[2] + s[1]; old, new = bytes.fromhex(old), bytes.fromhex(new); assert d[o:o + len(old)] == old and len(old) == len(new), (hex(at), d[o:o + len(old)].hex()); d[o:o + len(new)] = new
if "pages" in sys.argv:                                 # everyone who has not joined counts as "not in formation"; all seven Bond Barriers of a person are shown as broken
    put(0x810796BC, "0220", "0120"); put(0x8106B9CA, "b61a", "4e46"); put(0x8106BB88, "80460025", "4ff00208"); o = 0x8106BBA8 - s[2] + s[1]; d[o:o + 4] = bytes.fromhex("aff30080"); o = 0x8106BBAE - s[2] + s[1]; d[o:o + 4] = bytes.fromhex("aff30080")
open(APP, "wb").write(make(bytes(d))); print("test copy installed")
