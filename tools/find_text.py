"""Find a byte pattern in the running project emulator's memory (read only) and show what surrounds it.
usage: find_text.py HEXPATTERN [BYTES_BEFORE] [BYTES_SHOWN]"""
import ctypes, sys
from ctypes import wintypes as W
from emu import v
pid = v.status()["pid"]; pat = bytes.fromhex(sys.argv[1]); before = int(sys.argv[2]) if len(sys.argv) > 2 else 32; shown = int(sys.argv[3]) if len(sys.argv) > 3 else 128
K = ctypes.WinDLL("kernel32", use_last_error=True); K.OpenProcess.restype = W.HANDLE


class MBI(ctypes.Structure):
    _fields_ = [("base", ctypes.c_void_p), ("abase", ctypes.c_void_p), ("aprot", W.DWORD), ("part", W.WORD), ("size", ctypes.c_size_t), ("state", W.DWORD), ("prot", W.DWORD), ("type", W.DWORD)]


h = K.OpenProcess(0x410, False, pid); m = MBI(); a = 0; got = ctypes.c_size_t(); K.VirtualQueryEx.argtypes = [W.HANDLE, ctypes.c_void_p, ctypes.POINTER(MBI), ctypes.c_size_t]
K.ReadProcessMemory.argtypes = [W.HANDLE, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
while K.VirtualQueryEx(h, a, ctypes.byref(m), ctypes.sizeof(m)):
    b0, n = m.base or 0, m.size
    if m.state == 0x1000 and m.prot & 0x66 and not m.prot & 0x100:
        for o in range(0, n, 1 << 24):
            k = min((1 << 24) + 512, n - o); buf = ctypes.create_string_buffer(k)
            if not K.ReadProcessMemory(h, b0 + o, buf, k, ctypes.byref(got)): continue
            d = buf.raw[:got.value]; i = -1
            while (i := d.find(pat, i + 1)) >= 0 and i < 1 << 24: print("%x" % (b0 + o + i), d[max(0, i - before):i - before + shown].hex(" ", 2) if i >= before else d[:shown].hex(" ", 2))
    a = b0 + n
K.CloseHandle(h)
