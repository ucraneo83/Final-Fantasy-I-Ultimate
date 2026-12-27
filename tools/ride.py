"""The ride in the barrel from Onrac to the Sunken Shrine, as on the GBA ("Into the Depths"): from the light at the surface down to the
ruins, with bubbles and shoals of fish.  Needs numpy.   ride.py <Dawn of Souls.gba> <outdir>; nothing of the output is committed."""
import os
import struct
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np

import soc_art
from dos_film import lz
from pack import pack

LIGHT, RUINS, PICS, COLOURS = 0x4634AC, 0x4638B0, 0x45EF64, 0x45EE74          # two layers of 32 x 32, their pictures, colours
THINGS, THING_PICS, THING_COLOURS = 0x4658C0, 0x463DE8, 0x463D68               # bubbles and fish: frames, pictures, colours
TILES = 176                 # pictures of the background at most (number 0 is the first)
u = struct.unpack_from


def colours(g, o):
    return [((c & 31) * 255 // 31, (c >> 5 & 31) * 255 // 31, (c >> 10 & 31) * 255 // 31) for c in u("<256H", lz(g, o), 8)]


def layer(g, o, pal, tiles):
    out, solid = np.zeros((256, 256, 3)), np.zeros((256, 256), bool)
    for k, e in enumerate(u("<1024H", lz(g, o), 12)):
        t = tiles[32 * (e & 0x3FF):32 * (e & 0x3FF) + 32]
        for y in range(8):
            for x in range(8):
                v = t[4 * (7 - y if e & 0x800 else y) + ((7 - x if e & 0x400 else x) >> 1)] >> 4 * ((7 - x if e & 0x400 else x) & 1) & 15
                if v:
                    out[k // 32 * 8 + y, k % 32 * 8 + x], solid[k // 32 * 8 + y, k % 32 * 8 + x] = pal[16 * (e >> 12) + v], True
    return out, solid


def picture(g):
    """256 x 480: the light, and below it the ruins"""
    pal, tiles = colours(g, COLOURS), lz(g, PICS)[8:]
    a, _ = layer(g, LIGHT, pal, tiles)
    b, solid = layer(g, RUINS, pal, tiles)
    b[~solid] = a[255, 0]
    return np.concatenate([a[:240], b[16:]])


# the colour behind everything, and three more for the light, the ruins, the rocks, the ruins' shadows
BACK, SETS = 0x01, ((0x11, 0x21, 0x30), (0x1C, 0x2C, 0x3C), (0x0F, 0x00, 0x04), (0x0F, 0x1C, 0x2C))
STEPS = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16 + 1 / 32


def background(g):
    """(tiles, two nametables with their attributes, 16 colours)"""
    im = picture(g)
    X = im * soc_art.WEIGHT
    pals = [[BACK, *p] for p in SETS]
    look, off = [], []
    for p in pals:
        d = np.stack([((X - soc_art.SEEN[c]) ** 2).sum(2) for c in p])
        look.append(d.argmin(0).astype(np.uint8)), off.append(d.min(0))
    # the open water gets darker in steps of a pattern (16 rows for each)
    a, b = soc_art.SEEN[0x11], soc_art.SEEN[BACK]
    for y in range(96, 240):
        f = np.clip(((X[y, 0] - b) * (a - b)).sum() / ((a - b) ** 2).sum(), 0, 1)
        for x in range(256):
            look[0][y, x], off[0][y, x] = (1 if f > STEPS[y & 3, x & 3] else 0), 0
    # the light: three steps of blue to white, mixed in the same pattern where they meet
    lum = im[:96] @ np.array([.3, .59, .11])
    steps = [float(soc_art.NES[c] @ np.array([.3, .59, .11])) for c in SETS[0]]
    for y in range(96):
        for x in range(256):
            v, k = lum[y, x] - 6, 0
            while k < 2 and v > steps[k + 1]:
                k += 1
            f = 0 if k == 2 else (v - steps[k]) / (steps[k + 1] - steps[k])
            f = (f - .5) * 1.7 + .5                         # (narrow mixed edges: fewer different pictures)
            look[0][y, x], off[0][y, x] = 1 + k + (f > STEPS[y & 3, x & 3]), -1
    number, tiles = {}, []
    side = np.zeros((30, 16), int)
    use, four = Counter(), {}
    for y in range(30):
        for x in range(16):
            at = slice(16 * y, 16 * y + 16), slice(16 * x, 16 * x + 16)
            k = side[y, x] = min(range(4), key=lambda k: off[k][at].sum())
            c = look[k][at]
            four[x, y] = [c[8 * (q >> 1):8 * (q >> 1) + 8, 8 * (q & 1):8 * (q & 1) + 8].tobytes() for q in range(4)]
            use.update(four[x, y])
    same = soc_art.merge(use, TILES)
    nt = [bytearray(0x400), bytearray(0x400)]
    for (x, y), ts in four.items():
        n, row = nt[y // 15], y % 15
        for q, t in enumerate(ts):
            t = same[t]
            if t not in number:
                number[t] = len(tiles)
                tiles.append(soc_art.planes(t))
            n[64 * row + 32 * (q >> 1) + 2 * x + (q & 1)] = number[t]
        n[0x3C0 + 8 * (row >> 1) + (x >> 1)] |= int(side[y, x]) << 2 * (2 * (row & 1) + (x & 1))
    return tiles, nt, [c for p in pals for c in p]


# ---- the bubbles and the fish
SPRITES = ((0x21, 0x2C, 0x30), (0x0F, 0x1C, 0x2C))              # colours of the bubbles, of the fish
FRAMES = (("Tiny", 14, 0), ("Small", 0, 0), ("Large", 7, 0), ("Shoal", 21, 1), ("Fish0", 25, 1), ("Fish1", 27, 1))


def things(g):
    """(pictures for sprites, {name: [(dx, dy, tile, palette)]})"""
    f, t, pal = lz(g, THINGS), lz(g, THING_PICS)[8:], colours(g, THING_COLOURS)
    size = (((8, 8), (16, 16), (32, 32), (64, 64)), ((16, 8), (32, 8), (32, 16), (64, 32)), ((8, 16), (8, 32), (16, 32), (32, 64)))
    first = u("<4H", f, 4)[2]
    tiles, out = [bytes(16)], {}
    for name, k, p in FRAMES:
        o, px = 2 * u("<H", f, 2 * first + 2 * k)[0], {}
        for j in range(u("<H", f, o)[0]):
            a, b, c = u("<3H", f, o + 2 + 6 * j)
            w, h = size[a >> 14][b >> 14]
            x0, y0 = (b & 511) - (512 if b & 256 else 0), (a & 255) - (256 if a & 128 else 0)
            for y in range(h):
                for x in range(w):
                    q = 32 * ((c & 1023) + (y >> 3) * (w >> 3) + (x >> 3)) + 4 * (y & 7) + (x & 7) // 2
                    v = t[q] >> 4 * (x & 1) & 15
                    if v:
                        px[x0 + (w - 1 - x if b & 0x1000 else x), y0 + (h - 1 - y if b & 0x2000 else y)] = pal[16 * (c >> 12) + v]
        near = lambda c: 1 + min(range(3), key=lambda i: ((np.array(c) * soc_art.WEIGHT - soc_art.SEEN[SPRITES[p][i]]) ** 2).sum())
        x0, y0 = min(x for x, _ in px), min(y for _, y in px)
        out[name] = []
        for y in range(0, max(y for _, y in px) - y0 + 1, 8):
            for x in range(0, max(x for x, _ in px) - x0 + 1, 8):
                cell = [near(px[x0 + x + i, y0 + y + j]) if (x0 + x + i, y0 + y + j) in px else 0 for j in range(8) for i in range(8)]
                if any(cell):
                    c = soc_art.planes(cell)
                    if c not in tiles:
                        tiles.append(c)
                    out[name].append((x, y, tiles.index(c), p))
    return tiles, out


def main():
    g, where = open(sys.argv[1], "rb").read(), sys.argv[2]
    put = lambda n, d: open(os.path.join(where, n), "wb").write(d)
    tiles, nt, pal = background(g)
    more, what = things(g)
    assert len(tiles) <= TILES and len(more) <= 48, (len(tiles), len(more))
    a = pack(b"".join(tiles).ljust(4096, b"\0"))
    b = pack(bytes(nt[0] + nt[1]) + b"".join(more).ljust(2048, b"\0"))
    put("ride_pics.z", a), put("ride_names.z", b)
    put("ride_pal.bin", bytes(pal + [c for p in SPRITES for c in (BACK, *p)] * 2))
    inc = ["; the bubbles and the fish (tools/ride.py): how many sprites; then x, y, picture, colours of each"]
    for n, l in what.items():
        inc += ["Rd%s: .byte %d" % (n, len(l))] + ["  .byte %d, %d, $%02X, %d" % q for q in l]
    put("ride.inc", ("\n".join(inc) + "\n").encode())
    print("the ride: %d + %d pictures, %d + %d bytes; sprites %s" % (len(tiles), len(more), len(a), len(b), {n: len(l) for n, l in what.items()}))


if __name__ == "__main__":
    main()
