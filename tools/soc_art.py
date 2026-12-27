"""Floors whose squares only the extra dungeons have: the GBA's own pictures, reduced to a set of the NES: at most 118 tiles of
8 x 8, three palettes of three colours and black (one for each square of 16 x 16; the fourth is the text box's).
Needs numpy.  Used by soc.py; nothing of the output is committed."""
import struct
from collections import Counter

import numpy as np

from pack import pack                       # noqa: F401  (the same folder)
from soc_monsters import RGB

G_MAPS, G_TILESETS = 0x21F274, 0x21DC54
NES = np.array([[c >> 16, c >> 8 & 255, c & 255] for c in RGB], float)
USE = [k for k in range(0x3D) if k & 15 < 13 and k != 0x20]
WEIGHT = np.array([3, 6, 2.0]) ** .5        # (how much the eye sees of red, green, blue)
SEEN = NES * WEIGHT


class Art:
    """the pictures of a GBA tileset"""
    def __init__(s, g, lz, ts):
        p = [x & 0xFFFFFF for x in struct.unpack_from("<9I", g, G_TILESETS + 36 * ts)]
        s.sq, s.pic = struct.unpack_from("<4096H", lz(g, p[0]), 12), lz(g, p[1])
        s.pic = s.pic[8:] if len(s.pic) % 32 == 8 else s.pic[len(s.pic) % 32:]
        pal = struct.unpack_from("<128H", g, p[2] + 8)
        s.pal = np.array([[(c & 31) * 8, (c >> 5 & 31) * 8, (c >> 10 & 31) * 8] for c in pal], float)

    def square(s, k):
        """16 x 16 x 3: the ground, and what is drawn over it"""
        out = np.zeros((16, 16, 3))
        for layer in (0, 16):
            c = (k >> 4) * 32 + (k & 15) + layer
            x, y = c % 32 * 2, c // 32 * 2
            for j in range(2):
                for i in range(2):
                    e = s.sq[(y + j) * 64 + x + i]
                    b = np.frombuffer(s.pic[32 * (e & 0x3FF):32 * (e & 0x3FF) + 32], np.uint8)
                    if len(b) < 32:
                        continue
                    px = np.stack([b & 15, b >> 4], 1).reshape(8, 8)
                    px = px[:, ::-1] if e & 0x400 else px
                    px = px[::-1] if e & 0x800 else px
                    at = out[8 * j:8 * j + 8, 8 * i:8 * i + 8]
                    at[px > 0] = s.pal[px[px > 0] + 16 * (e >> 12 & 7)]
        return out


def reduce(pictures, count, limit=112, groups=3, must=(), seed=1):
    """pictures {number: 16 x 16 x 3}, count {number: how often}: (palettes, {number: palette}, {number: 4 tiles 8 x 8 of 0-3})
    must: colours (r, g, b) that deserve more weight"""
    ids = sorted(pictures)
    X = np.stack([pictures[t].reshape(256, 3) * WEIGHT for t in ids])
    w = np.array([count[t] for t in ids], float) ** .5
    for c in must:                                          # (water that would turn grey...)
        near = ((X - np.array(c) * WEIGHT) ** 2).sum(2).mean(1) < 9000
        w[near] *= 6
    rng, black, best = np.random.default_rng(seed), SEEN[0x0F], None
    for _ in range(5):
        feat = X.mean(1)
        centre = feat[rng.choice(len(ids), groups, p=w / w.sum(), replace=len(ids) < groups)]
        side = ((feat[:, None] - centre[None]) ** 2).sum(2).argmin(1)
        pals = [None] * groups
        for _ in range(12):
            for p in range(groups):
                at = np.where(side == p)[0]
                if not len(at):
                    pals[p] = pals[p] or [0x00, 0x10, 0x30]
                    continue
                P, q = X[at].reshape(-1, 3), np.repeat(w[at], 256)
                P = P[rng.choice(len(P), min(5000, len(P)), p=q / q.sum())]
                D, dark = ((P[:, None] - SEEN[USE][None]) ** 2).sum(2), ((P - black) ** 2).sum(1)
                cur = pals[p] or [int(k) for k in rng.choice(USE, 3, replace=False)]
                for _ in range(3):
                    for i in range(3):
                        rest = np.minimum.reduce([dark] + [D[:, USE.index(k)] for j, k in enumerate(cur) if j != i])
                        cur[i] = USE[int(np.minimum(rest[:, None], D).sum(0).argmin())]
                pals[p] = cur
            err = np.stack([np.minimum.reduce([((X - SEEN[k]) ** 2).sum(2) for k in [0x0F] + p]).sum(1) for p in pals])
            new = err.argmin(0)
            if (new == side).all():
                break
            side = new
        total = (err.min(0) * w).sum()
        if best is None or total < best[0]:
            best = total, side.copy(), [list(p) for p in pals]
    _, side, pals = best
    cells, use = {}, Counter()
    for i, t in enumerate(ids):
        P = np.stack([SEEN[k] for k in [0x0F] + pals[side[i]]])
        px = ((X[i][:, None] - P[None]) ** 2).sum(2).argmin(1).reshape(16, 16).astype(np.uint8)
        cells[t] = [px[8 * (q >> 1):8 * (q >> 1) + 8, 8 * (q & 1):8 * (q & 1) + 8].tobytes() for q in range(4)]
        for c in cells[t]:
            use[c] += count[t]
    same = merge(use, limit)
    return pals, {t: int(side[i]) for i, t in enumerate(ids)}, {t: [same[c] for c in cells[t]] for t in ids}


def merge(use, limit):
    """tiles {bytes: how often}: which one each becomes, so that at most limit are left: the most alike first"""
    tiles = list(use)
    if len(tiles) <= limit:
        return {t: t for t in tiles}
    T, n = np.stack([np.frombuffer(b, np.uint8) for b in tiles]), np.array([use[b] for b in tiles], float)
    D = (T[:, None] != T[None]).sum(2) + np.abs(T[:, None].astype(int) - T[None]).sum(2) * .5
    np.fill_diagonal(D, 1e9)
    alive, to = np.ones(len(tiles), bool), np.arange(len(tiles))
    for _ in range(len(tiles) - limit):
        C = D * np.minimum(n[:, None], n[None]) ** .5
        C[~alive], C[:, ~alive] = 1e18, 1e18
        a, b = divmod(int(C.argmin()), len(tiles))
        a, b = (b, a) if n[a] < n[b] else (a, b)
        alive[b] = False
        to[to == b] = a
        n[a] += n[b]
    return {tiles[i]: tiles[to[i]] for i in range(len(tiles))}


def planes(cell):
    """64 values 0-3 as an NES tile"""
    r = [cell[8 * y:8 * y + 8] for y in range(8)]
    return bytes(sum((v >> p & 1) << 7 - x for x, v in enumerate(q)) for p in (0, 1) for q in r)
