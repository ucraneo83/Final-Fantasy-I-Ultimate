"""The packed maps (tools/maps.py): each of the 61, loaded by the game, against the original ROM.   python3 test/t_maps.py"""
import os
import struct
import sys

sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), d) for d in ("nes", ".", "../tools")]
from nes import ROOT, Game, L
from maps import N, unrle


def when(g):
    """dots since the start of the frame, frames counted on"""
    return g.frame * 262 * 341 + L.nes_get(g.h, 12) * 341 + L.nes_get(g.h, 13)


def main():
    n = bad = 0
    b = open(os.path.expanduser("~/ff1-roms/ff1.nes"), "rb").read()[16 + 0x10000:16 + 0x1C000]
    g = Game(level=20)
    longest = 0
    for i in range(N):
        for k in range(0x1000, 0x2000):
            g.wram[k] = 0xEE
        g.w(g.sym["cur_map"], i)
        t = when(g)
        g.call("LoadPackedMap")
        longest = max(longest, when(g) - t)
        want = unrle(b, struct.unpack_from("<H", b, 2 * i)[0])
        wrong = [k for k in range(4096) if g.wram[0x1000 + k] != want[k]]
        n += 1
        if wrong:
            bad += 1
            print("FAIL map %02X: %d squares, the first at %d, %d" % (i, len(wrong), wrong[0] & 63, wrong[0] >> 6))
    print("the slowest takes %.1f frames" % (longest / (262 * 341)))
    print("%d checks, %d failed" % (n, bad))
    sys.exit(bad > 0)


if __name__ == "__main__":
    main()
