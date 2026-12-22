"""Put the header on the linked banks, make the BPS patch and check it.

Usage: python3 -I tools/mkrom.py <banks.bin> <original.nes> <out.nes> [out.bps]

The patch copies the original's data by reference (SourceRead/SourceCopy); it
only stores bytes that are not in the original ROM. It is applied back to the
original and must give the built ROM.
"""
import hashlib
import sys
import zlib


def header(prg):
    # NES 2.0, mapper 4 (MMC3, TNROM): 8 KB battery RAM, 8 KB CHR RAM
    n = len(prg) // 0x4000
    return bytes([0x4E, 0x45, 0x53, 0x1A, n, 0, 0x42, 0x08, 0, 0, 0x70, 0x07, 0, 0, 0, 1])


def vlq(n):
    out = bytearray()
    while True:
        x = n & 0x7F
        n >>= 7
        if n == 0:
            out.append(0x80 | x)
            return bytes(out)
        out.append(x)
        n -= 1


def bps_make(src, dst):
    out = bytearray(b"BPS1" + vlq(len(src)) + vlq(len(dst)) + vlq(0))
    K = 8
    index = {}
    for i in range(len(src) - K + 1):
        index.setdefault(src[i:i + K], []).append(i)
    pend = bytearray()
    i = srcrel = dstrel = 0

    def flush():
        nonlocal pend
        if pend:
            out.extend(vlq((len(pend) - 1) << 2 | 1) + pend)
            pend = bytearray()

    def run(a, j):
        n = 0
        while a + n < len(src) and j + n < len(dst) and src[a + n] == dst[j + n]:
            n += 1
        return n

    while i < len(dst):
        n = run(i, i)
        if n >= 4:
            flush()
            out.extend(vlq((n - 1) << 2 | 0))
            i += n
            continue
        # a run of one byte (fill): one literal, then copied from the target
        r = 1
        while i + r < len(dst) and dst[i + r] == dst[i]:
            r += 1
        if r >= 8:
            pend.append(dst[i])
            flush()
            d = i - dstrel
            out.extend(vlq((r - 2) << 2 | 3) + vlq(abs(d) << 1 | (d < 0)))
            dstrel = i + r - 1
            i += r
            continue
        best, where = 0, 0
        for a in index.get(dst[i:i + K], ())[:64]:
            n = run(a, i)
            if n > best:
                best, where = n, a
        if best >= K:
            flush()
            d = where - srcrel
            out.extend(vlq((best - 1) << 2 | 2) + vlq(abs(d) << 1 | (d < 0)))
            srcrel = where + best
            i += best
            continue
        pend.append(dst[i])
        i += 1
    flush()
    out += zlib.crc32(src).to_bytes(4, "little") + zlib.crc32(dst).to_bytes(4, "little")
    out += zlib.crc32(bytes(out)).to_bytes(4, "little")
    return bytes(out)


def bps_apply(src, p):
    pos = 4

    def num():
        nonlocal pos
        data, shift = 0, 1
        while True:
            x = p[pos]
            pos += 1
            data += (x & 0x7F) * shift
            if x & 0x80:
                return data
            shift <<= 7
            data += shift
    num()
    size = num()
    skip = num()
    pos += skip
    out = bytearray()
    srcrel = dstrel = 0
    while pos < len(p) - 12:
        c = num()
        n, op = (c >> 2) + 1, c & 3
        if op == 0:
            out += src[len(out):len(out) + n]
        elif op == 1:
            out += p[pos:pos + n]
            pos += n
        else:
            d = num()
            d = -(d >> 1) if d & 1 else d >> 1
            if op == 2:
                srcrel += d
                out += src[srcrel:srcrel + n]
                srcrel += n
            else:
                dstrel += d
                for _ in range(n):
                    out.append(out[dstrel])
                    dstrel += 1
    assert len(out) == size
    return bytes(out)


def main():
    prg = open(sys.argv[1], "rb").read()
    src = open(sys.argv[2], "rb").read()
    assert len(prg) == 0x80000, hex(len(prg))
    rom = header(prg) + prg
    open(sys.argv[3], "wb").write(rom)
    print(sys.argv[3], "CRC32 %08X" % zlib.crc32(rom), "SHA-1", hashlib.sha1(rom).hexdigest())
    if len(sys.argv) > 4:
        patch = bps_make(src, rom)
        assert bps_apply(src, patch) == rom, "the patch does not give the ROM back"
        open(sys.argv[4], "wb").write(patch)
        print(sys.argv[4], len(patch), "bytes, applied back: OK")


main()
