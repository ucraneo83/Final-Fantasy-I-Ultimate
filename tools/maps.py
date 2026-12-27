"""The 61 maps of the original (64 x 64 squares each), packed (pack.py): 44 KB become 26.
python3 tools/maps.py <nes rom> <out>        out/maps_0.bin, maps_1.bin: a bank each; maps.inc: where they are
"""
import multiprocessing
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pack import pack

N = 61


def unrle(b, o):
    out = bytearray()
    while b[o] != 0xFF:
        n = 1
        if b[o] & 0x80:
            n, o = b[o + 1] or 256, o + 1
            out += bytes([b[o - 1] & 0x7F]) * n
        else:
            out.append(b[o])
        o += 1
    assert len(out) == 4096
    return bytes(out)


def main():
    b, out = open(sys.argv[1], "rb").read()[16 + 0x10000:16 + 0x1C000], sys.argv[2]
    maps = [unrle(b, struct.unpack_from("<H", b, 2 * i)[0]) for i in range(N)]
    with multiprocessing.get_context("fork").Pool(2) as p:
        z = p.map(pack, maps)
    banks, ptr = [bytearray(2 * N), bytearray()], []
    for d in z:                                     # (in order: the first bank as far as it goes)
        k = 0 if len(banks[0]) + len(d) <= 0x4000 and not banks[1] else 1
        ptr.append((k, len(banks[k])))
        banks[k] += d
    first = sum(1 for k, _ in ptr if k == 0)
    for i, (k, o) in enumerate(ptr):
        struct.pack_into("<H", banks[0], 2 * i, 0x8000 + o)
    for k in range(2):
        assert len(banks[k]) <= 0x4000
        open(os.path.join(out, "maps_%d.bin" % k), "wb").write(banks[k])
    open(os.path.join(out, "maps.inc"), "w").write("MAPS_FIRST = %d        ; so many are in the first bank\n" % first)
    print("maps: %d + %d bytes" % tuple(map(len, banks)))


if __name__ == "__main__":
    main()
