"""Minimal GDB-remote client for the project emulator (127.0.0.1:2159).

Addresses in this module are ELF addresses; rt()/st() convert to and from run time
(text is loaded 0x1000 higher; data and bss move by trace_draw.slide(), read from the emulator's log, because it changes with the size of the program).
"""
import os, socket, struct, subprocess, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EMU = os.path.join(ROOT, "work/emulator/vita3k")


def slide(): import trace_draw; return trace_draw.slide()
def rt(a): return a + 0x1000 if a < 0x811BE000 else a + slide()
def st(a): return a - 0x1000 if 0x81001000 <= a < 0x811BE000 + slide() else a - slide() if 0x811BE000 + slide() <= a < 0x8398A000 else a


class Gdb:
    def __init__(self, launch=True):
        self.p = subprocess.Popen([EMU + "/Vita3K.exe", "--headless", "--headless-gdb", "-r", "PCSG00992", "--api-port", "18820"],
                                  cwd=EMU, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) if launch else None
        for _ in range(100):
            try: self.s = socket.create_connection(("127.0.0.1", 2159), 2); break
            except OSError: time.sleep(0.2)
        self.s.settimeout(20)

    def cmd(self, c, timeout=20):
        self.s.settimeout(timeout)
        self.s.sendall(b"$" + c.encode() + b"#%02x" % (sum(c.encode()) & 255))
        d = b""
        while True:
            d += self.s.recv(65536)
            i = d.find(b"$"); j = d.find(b"#", i)
            if i >= 0 and j >= 0 and len(d) >= j + 3:
                self.s.sendall(b"+"); return d[i + 1:j].decode("latin1")

    def mem(self, a, n):
        out = b""
        while n:
            k = min(n, 1024); r = self.cmd("m%x,%x" % (a, k))
            if r.startswith("E"): raise ValueError("unmapped %x" % a)
            out += bytes.fromhex(r); a += k; n -= k
        return out

    def write(self, a, d):
        for i in range(0, len(d), 512):
            assert self.cmd("M%x,%x:%s" % (a + i, len(d[i:i + 512]), d[i:i + 512].hex())) == "OK"

    def regs(self):
        return list(struct.unpack("<17I", bytes.fromhex(self.cmd("g"))[:68]))

    def bp(self, a, on=True): return self.cmd("%s0,%x,2" % ("Z" if on else "z", a))
    def cont(self, timeout=60): return self.cmd("vCont;c", timeout)
    def step(self): return self.cmd("vCont;s")

    def close(self):
        try: self.s.close()
        finally:
            if self.p: self.p.kill(); self.p.wait()
