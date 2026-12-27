"""Floors that are larger than the memory: blocks of 16 x 16 squares, each in two halves.  A block: the length of its first half,
then both.  A half is a row of tokens for its 128 squares:
$00-$7F a square, $80+n the last one n+1 times more, $90+n as in the row above, n+1 times (the second half knows the last row of the
first), $A0-$FF two tokens each (which can stand for two again): a table for all floors with the same squares."""
from collections import Counter

PAIRS = 0xA0


def half(rows, above):
    """rows: 8 x 16; above: the row over them or None"""
    flat = [v for r in rows for v in r]
    up = [v for r in ([above] if above else [[None] * 16]) + rows[:-1] for v in r]
    n = len(flat)
    # the fewest tokens: from the end
    best, how = [0] * (n + 1), [None] * n
    for i in range(n - 1, -1, -1):
        best[i], how[i] = best[i + 1] + 1, (1, flat[i])
        if i:
            r = 0
            while i + r < n and r < 16 and flat[i + r] == flat[i - 1]:
                r += 1
                if best[i + r] + 1 <= best[i]:
                    best[i], how[i] = best[i + r] + 1, (r, 0x7F + r)
        r = 0
        while i + r < n and r < 16 and flat[i + r] == up[i + r]:
            r += 1
            if best[i + r] + 1 < best[i]:
                best[i], how[i] = best[i + r] + 1, (r, 0x8F + r)
    out, i = [], 0
    while i < n:
        out.append(how[i][1])
        i += how[i][0]
    return out


def blocks(tiles):
    """the places (row by row) of the blocks of a floor in the list of its different ones, and these: (half, half)"""
    where, seen, out = [], {}, []
    for y in range(0, len(tiles), 16):
        for x in range(0, len(tiles[0]), 16):
            b = [list(tiles[y + j][x:x + 16]) for j in range(16)]
            k = bytes(v for r in b for v in r)
            if k not in seen:
                seen[k] = len(out)
                out.append((half(b[:8], None), half(b[8:], b[7])))
            where.append(seen[k])
    return where, out


def pairs(seqs, limit=256 - PAIRS, least=4):
    """token rows (changed in their places); returns the table of pairs"""
    table = []
    count = Counter()
    for s in seqs:
        count.update(zip(s, s[1:]))
    while len(table) < limit and count:
        best = max(count, key=lambda k: (count[k], k))
        n = 0
        for s in seqs:                                  # (aaa has the pair aa only once)
            i = 0
            while i < len(s) - 1:
                if (s[i], s[i + 1]) == best:
                    n += 1
                    i += 1
                i += 1
        if n < least:
            if count[best] < least:
                break
            count[best] = n
            continue
        code = PAIRS + len(table)
        table.append(best)
        for s in seqs:
            if best[0] not in s:
                continue
            r, i = [], 0
            while i < len(s):
                if i + 1 < len(s) and (s[i], s[i + 1]) == best:
                    r.append(code)
                    i += 2
                else:
                    r.append(s[i])
                    i += 1
            if len(r) != len(s):
                count.subtract(zip(s, s[1:]))
                count.update(zip(r, r[1:]))
                s[:] = r
        count = +count
    return table
