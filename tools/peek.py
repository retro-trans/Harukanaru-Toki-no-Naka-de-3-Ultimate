"""Read memory of the running game by the addresses our tools use. usage: peek.py HEX [WORDS]"""
import struct, sys
from trace_draw import slide, v


def words(a, n=1):
    a += slide() if a >= 0x811BE000 and a < 0x8A000000 else 0x1000 if a < 0x8A000000 else 0x1000 - 0x09000000
    return struct.unpack("<%dI" % n, bytes.fromhex(v().debug("memory", address=a, count=4 * n)["hex"]))


if __name__ == "__main__":
    a = int(sys.argv[1], 16); n = int(sys.argv[2]) if len(sys.argv) > 2 else 8; v().pause(); w = words(a, n); v().resume()
    for i in range(0, n, 8): print("%x:" % (a + 4 * i), " ".join("%08x" % x for x in w[i:i + 8]))
