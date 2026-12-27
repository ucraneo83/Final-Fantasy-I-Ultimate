"""Packed data for the NES: small, and quick to unpack (Unpack in src/ult_film.asm).

$00-$3F      n: n + 1 bytes follow
$40-$7F      n, b: b, n - $40 + 3 times
$80-$FF      %1LLLHHHH, low byte: L + 3 bytes again, from place $HLL on; L = 7: 10 + the byte behind it
At most 4096 bytes in one piece: the places are 12 bits.
"""


def matches(b):
    """the longest earlier piece like the one at each place: (length, place)"""
    out, heads = [(0, 0)] * len(b), {}
    for i in range(len(b) - 2):
        k = b[i:i + 3]
        room, bl, bp = min(len(b) - i, 255), 0, 0
        for j in reversed(heads.get(k, [])[-96:]):
            n = 3
            while n < room and b[j + n] == b[i + n]:
                n += 1
            if n > bl:
                bl, bp = n, j
            if n == room:
                break
        out[i] = bl, bp
        heads.setdefault(k, []).append(i)
    return out


def pack(b):
    b = bytes(b)
    n = len(b)
    assert n <= 4096
    near, run = matches(b), [1] * (n + 1)
    for i in range(n - 2, -1, -1):
        run[i] = run[i + 1] + 1 if b[i] == b[i + 1] else 1
    cost, how, lit = [0] * (n + 1), [None] * n, (0, 0)
    for i in range(n - 1, -1, -1):                  # (.1: of two ways of the same size the one with fewer pieces)
        if i + 1 < n and how[i + 1][0] == 0 and how[i + 1][1] < 64 and lit[0] + 1 < 2.1 + cost[i + 1]:
            lit = lit[0] + 1, lit[1] + 1            # (one byte more in front of the ones that follow)
        else:
            lit = 2.1 + cost[i + 1], 1
        best = lit[0], 0, lit[1], 0
        r = min(run[i], 66)
        if r >= 3:
            best = min(best, (2.1 + cost[i + r], 1, r, 0))
        far, p = near[i]
        for k in {far, *range(3, min(far, 9) + 1)} if far else ():
            best = min(best, ((2.1 if k < 10 else 3.1) + cost[i + k], 2, k, p))
        cost[i], how[i] = best[0], best[1:]
    out, i = bytearray(), 0
    while i < n:
        kind, k, p = how[i]
        if kind == 0:
            out += bytes([k - 1]) + b[i:i + k]
        elif kind == 1:
            out += bytes([0x40 | k - 3, b[i]])
        else:
            out += bytes([0x80 | min(k - 3, 7) << 4 | p >> 8, p & 255]) + (bytes([k - 10]) if k >= 10 else b"")
        i += k
    assert unpack(out, n) == b
    return bytes(out)


def unpack(d, n):
    out, i = bytearray(), 0
    while len(out) < n:
        t, i = d[i], i + 1
        if t < 0x40:
            out += d[i:i + t + 1]
            i += t + 1
        elif t < 0x80:
            out += bytes([d[i]]) * (t - 0x3D)
            i += 1
        else:
            p, k, i = (t & 15) << 8 | d[i], (t >> 4 & 7) + 3, i + 1
            if k == 10:
                k, i = 10 + d[i], i + 1
            for q in range(k):
                out.append(out[p + q])
    return bytes(out)
