"""The title and the opening film of Dawn of Souls, drawn again within the limits of the NES.

Usage: python3 -I tools/dos_film.py <Final Fantasy (USA).nes> <Dawn of Souls.gba> <font.bin> <outdir>

The pictures come out of the user's own ROMs at build time: the crystal, the logo, the knight and the
storm out of the GBA's, the places of the world map out of the NES's own map. Nothing of the output is
ever committed (src/gba/ is ignored). Needs only Python's own library.

film_title.bin, film_0.bin to film_5.bin   the title and each scene: 4 KB of tiles, name table
film_crystal.bin, film_0hi.bin, film_spr.bin   tiles of table 1: the sprites, the upper clouds
the other film_*.bin   where sprites are and how things move
film.inc   numbers for src/ult_film.asm
"""
import itertools
import math
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pack import pack

# the NES's colours as Mesen shows them
NES = [0x666666, 0x002A88, 0x1412A7, 0x3B00A4, 0x5C007E, 0x6E0040, 0x6C0600, 0x561D00, 0x333500, 0x0B4800, 0x005200,
       0x004F08, 0x00404D, 0, 0, 0, 0xADADAD, 0x155FD9, 0x4240FF, 0x7527FE, 0xA01ACC, 0xB71E7B, 0xB53120, 0x994E00,
       0x6B6D00, 0x388700, 0x0C9300, 0x008F32, 0x007C8D, 0, 0, 0, 0xFFFEFF, 0x64B0FF, 0x9290FF, 0xC676FF, 0xF36AFF,
       0xFE6ECC, 0xFE8170, 0xEA9E22, 0xBCBE00, 0x88D800, 0x5CE430, 0x45E082, 0x48CDDE, 0x4F4F4F, 0, 0, 0xFFFEFF,
       0xC0DFFF, 0xD3D2FF, 0xE8C8FF, 0xFBC2FF, 0xFEC4EA, 0xFEC8C5, 0xF7D8A5, 0xE4E594, 0xCFEF96, 0xBDF4AB, 0xB3F3CC,
       0xB5EBF2, 0xB8B8B8, 0, 0]
RGB = [(c >> 16, c >> 8 & 255, c & 255) for c in NES]
SEEN = (.55, .75, .45)                              # how much red, green and blue count

# Dawn of Souls (offsets in the ROM): packed pictures and their colours
G_TITLE_TILES, G_CRYSTAL, G_KNIGHT, G_LOGO, G_TITLE_PAL = 0x29B0A4, 0x29D35C, 0x29D490, 0x29D604, 0x29DA98
WHITE = 0x30

# our own letters for the line below the logo
LETTERS = {
    "U": """
######..####
.####....##.
.####....##.
.####....##.
.####....##.
.####....##.
.####....##.
.####....##.
.####....##.
.####....##.
.#####..##..
..#######...
...#####....""",
    "L": """
######....
.####.....
.####.....
.####.....
.####.....
.####.....
.####.....
.####.....
.####.....
.####....#
.####...##
.####..###
##########""",
    "T": """
############
##..####..##
#...####...#
....####....
....####....
....####....
....####....
....####....
....####....
....####....
....####....
....####....
...######...""",
    "I": """
######
.####.
.####.
.####.
.####.
.####.
.####.
.####.
.####.
.####.
.####.
.####.
######""",
    "M": """
####.....#####
.####....####.
.####...#####.
.#####..#####.
.#.###.##.###.
.#.######.###.
.#..####..###.
.#..####..###.
.#...##...###.
.#...##...###.
.#........###.
.#........###.
###......#####""",
    "A": """
.....##......
.....###.....
....####.....
....#####....
...##.###....
...#..####...
..##..####...
..#....####..
..#########..
.##.....###..
.#......####.
.#.......###.
###.....#####""",
    "E": """
##########
.####..###
.####...##
.####....#
.####..#..
.####.##..
.########.
.####.##..
.####..#..
.####....#
.####...##
.####..###
##########"""}


def lz(rom, o):
    """GBA LZ77"""
    assert rom[o] == 0x10, "%X" % o
    n = rom[o + 1] | rom[o + 2] << 8 | rom[o + 3] << 16
    o, b = o + 4, bytearray()
    while len(b) < n:
        f, o = rom[o], o + 1
        for i in range(8):
            if f & 0x80 >> i:
                x, y = rom[o], rom[o + 1]
                o, d = o + 2, ((x & 15) << 8 | y) + 1
                for _ in range((x >> 4) + 3):
                    b.append(b[-d])
            else:
                b.append(rom[o])
                o += 1
    return bytes(b[:n])


def gba_tiles(rom, o):
    b = lz(rom, o)[8:]
    return [[[b[t + y * 4 + x // 2] >> 4 * (x & 1) & 15 for x in range(8)] for y in range(8)]
            for t in range(0, len(b) - 31, 32)]


def gba_layer(rom, tiles, o, wide=32):
    """a layer as rows of colour numbers (0 = clear)"""
    b = lz(rom, o)[12:]
    m = struct.unpack("<%dH" % (len(b) // 2), b)
    out = [[0] * wide * 8 for _ in range(len(m) // wide * 8)]
    for i, e in enumerate(m[:len(m) // wide * wide]):
        if e & 1023 >= len(tiles):
            continue
        t = tiles[e & 1023]
        for y in range(8):
            for x in range(8):
                v = t[7 - y if e & 2048 else y][7 - x if e & 1024 else x]
                if v:
                    out[i // wide * 8 + y][i % wide * 8 + x] = v + (e >> 12) * 16
    return out


def gba_colours(rom, o, n):
    return [tuple((c >> s & 31) * 255 // 31 for s in (0, 5, 10)) for c in struct.unpack_from("<%dH" % n, rom, o)]


def far(a, b):
    return sum(((x - y) * w) ** 2 for x, y, w in zip(a, b, SEEN))


def planes(px):
    """8 rows of 8 numbers 0-3 as an NES tile"""
    return bytes(sum((r[x] >> p & 1) << 7 - x for x in range(8)) for p in (0, 1) for r in px)


class Tiles:
    def __init__(self, limit=256):
        self.of, self.list, self.limit = {}, [], limit

    def add(self, t):
        if t not in self.of:
            self.of[t] = len(self.list)
            self.list.append(t)
        return self.of[t]

    def data(self, what=""):
        assert len(self.list) <= self.limit, "%s: %d tiles" % (what, len(self.list))
        return b"".join(self.list).ljust(self.limit * 16, b"\0")


class Screen:
    """32 x 30 tiles: a number 0-3 for every dot, a palette for every 16 x 16 dots"""

    def __init__(self):
        self.px = [[0] * 256 for _ in range(240)]
        self.at = [[0] * 16 for _ in range(15)]

    def text(self, font, s, row, pal, col=None, ink=3):
        col = (32 - len(s)) // 2 if col is None else col
        for i, c in enumerate(s):
            t = font[letter(c)]
            for y in range(8):
                for x in range(8):
                    self.px[row * 8 + y][(col + i) * 8 + x] = ink if t[y][x] == 3 else 0
            self.at[row // 2][(col + i) // 2] = pal

    def make(self, tiles):
        nt = bytearray(tiles.add(planes([r[x:x + 8] for r in self.px[y:y + 8]]))
                       for y in range(0, 240, 8) for x in range(0, 256, 8))
        for y in range(8):
            for x in range(8):
                g = lambda j, i: self.at[min(y * 2 + j, 14)][x * 2 + i]
                nt.append(g(0, 0) | g(0, 1) << 2 | g(1, 0) << 4 | g(1, 1) << 6)
        return bytes(nt)


def letter(c):
    """tile of a letter in the menu font, counted from $80"""
    if c.isdigit():
        return int(c)
    if "A" <= c <= "Z":
        return 0x0A + ord(c) - 65
    if "a" <= c <= "z":
        return 0x24 + ord(c) - 97
    return {" ": 0x7F, "'": 0x3E, ",": 0x3F, ".": 0x40, "-": 0x42, "!": 0x44, '"': 0x47}[c]


def nes_tiles(b):
    return [[[(b[t + y] >> 7 - x & 1) + 2 * (b[t + 8 + y] >> 7 - x & 1) for x in range(8)] for y in range(8)]
            for t in range(0, len(b), 16)]


# ------------------------------------------------------------------------------------------- the title
TOP = 32                                            # the GBA's line 0 on the NES
KNIGHT_X, LOGO_X, CRYSTAL_X, CRYSTAL_Y = 30, 34, 104, 48
BANNER = (40, 120, 176, 24)
P_LOGO, P_BOTH, P_KNIGHT = (0x0F, 0x11, 0x30), (0x0F, 0x21, 0x31), (0x11, 0x21, 0x31)


def title(rom, font, put, inc):
    T, col = gba_tiles(rom, G_TITLE_TILES), gba_colours(rom, G_TITLE_PAL, 0x50)
    s, tiles = Screen(), Tiles()
    tiles.add(bytes(16))
    # the knight: three blues by how dark the drawing is there
    kn = gba_layer(rom, T, G_KNIGHT)
    for y in range(72):
        for x in range(96):
            if kn[y][x]:
                Y, X = TOP + y, KNIGHT_X + x
                if Y >= 64 and X >= 112:            # (there the colours are the logo's)
                    continue
                lev = 1 if kn[y][x] <= 49 else 2 if kn[y][x] <= 53 else 3
                s.px[Y][X] = lev if Y < 64 else max(lev, 2)
    for y in range(TOP // 16, 4):
        for x in range(KNIGHT_X // 16, 9):
            s.at[y][x] = 2
    # the logo; its white rim covers what is behind it
    lo = gba_layer(rom, T, G_LOGO)
    for y in range(48):
        for x in range(185):
            v = lo[y][x]
            if v and not (y >= 24 and x >= 180):     # (without the "TM" beside the Y)
                Y, X = TOP + 32 + y, LOGO_X + x
                over = X >= 112                     # (over the crystal white must be a colour, not a hole)
                s.at[Y // 16][X // 16] = 0 if over else 1
                dark = sum(col[v]) < 384
                s.px[Y][X] = 1 if dark else (3 if over else 0)
    # below it a dark ribbon as on the GBA, with the name of this version in our own letters
    bx, by, bw, bh = BANNER
    bayer = ((0, 8, 2, 10), (12, 4, 14, 6), (3, 11, 1, 9), (15, 7, 13, 5))
    for y in range(bh):
        for x in range(bw):
            edge = y in (0, bh - 1) or x in (0, bw - 1)
            light = 16 * max(0, 1 - abs(x - bw / 2) / (bw * .42)) + 2 * math.sin(y / bh * math.pi)
            s.px[by + y][bx + x] = 3 if edge else 2 if light > bayer[y & 3][x & 3] + 1 else 1
    word = [LETTERS[c].split() for c in "ULTIMATE"]
    gap = 7
    x = bx + (bw - sum(len(w[0]) for w in word) - gap * (len(word) - 1)) // 2
    for w in word:
        for y, r in enumerate(w):
            for i, c in enumerate(r):
                if c == "#":
                    s.px[by + 5 + y][x + i] = 3
                    if r[i + 1:i + 2] != "#" and s.px[by + 6 + y][x + i + 1] != 3:
                        s.px[by + 6 + y][x + i + 1] = 1     # (a shadow)
        x += len(w[0]) + gap
    s.text(font, "PRESS START", 22, 3, 11, ink=3)
    s.text(font, "C 1987 SQUARE  ", 25, 0, 8, ink=1)
    s.text(font, "C 1990 NINTENDO", 26, 0, 8, ink=1)
    nt = bytearray(s.make(tiles))
    put("film_copy.bin", nt[25 * 32:27 * 32])       # (these two lines come last)
    nt[25 * 32:27 * 32] = bytes(64)

    # the crystal: 8 x 16 sprites, two palettes; white lets the background show
    cr = gba_layer(rom, T, G_CRYSTAL)
    deep = [tuple(int(255 * (q / 255) ** 1.7) for q in c) for c in col]     # (a GBA's screen shows them darker)
    pic = [[deep[v] if v else (255, 255, 255) for v in r[96:144]] for r in cr[16:128]]
    cand = (0x31, 0x21, 0x11, 0x12, 0x02, 0x01, 0x3C, 0x2C, 0x22, 0x32)
    seen = sorted({c for r in pic for c in r})
    dist = {c: [far(c, RGB[n]) for n in range(64)] for c in seen}
    pals = list(itertools.combinations(cand, 3))
    boxes = [(y, x) for y in range(0, 112, 16) for x in range(0, 48, 8)]
    cost = []
    for y, x in boxes:
        cnt = {}
        for r in pic[y:y + 16]:
            for c in r[x:x + 8]:
                cnt[c] = cnt.get(c, 0) + 1
        cost.append([sum(n * min(dist[c][WHITE], *(dist[c][q] for q in p)) for c, n in cnt.items()) for p in pals])
    a, b = min(((sum(min(c[a], c[b]) for c in cost), a, b) for a in range(len(pals)) for b in range(a + 1, len(pals))))[1:]
    spr, oam = bytearray(32), bytearray()
    for (y, x), c in zip(boxes, cost):
        k = 0 if c[a] <= c[b] else 1
        p = (WHITE,) + pals[(a, b)[k]]
        px = [[min(range(4), key=lambda i: dist[q][p[i]]) for q in r[x:x + 8]] for r in pic[y:y + 16]]
        if any(map(any, px)):
            oam += bytes((CRYSTAL_Y + y - 1, len(spr) // 16 | 1, 0x20 | k, CRYSTAL_X + x))
            spr += planes(px[:8]) + planes(px[8:])
    bg = b"".join(bytes((WHITE,) + p) for p in (P_LOGO, P_BOTH, P_KNIGHT, (0x01, 0x01, 0x11)))
    sp = b"".join(bytes((WHITE,) + pals[i]) for i in (a, b)) + bytes([WHITE] * 8)
    put("film_title.bin", tiles.data("title") + nt)
    put("film_crystal.bin", bytes(spr).ljust(1280, b"\0"))
    assert len(spr) <= 1280
    put("film_tpal.bin", bg + sp)
    put("film_oam.bin", oam)
    inc.append("TITLE_SPRITES = %d" % (len(oam) // 4))
    # the ripple: how far a line is off, by strength (0-15) and place in the wave (0-31)
    put("film_wave.bin", bytes(int(round(1.1 * n * math.sin(i * math.pi / 16))) & 255 for n in range(16) for i in range(32)))
    # the ribbon slides in: 256 dots to 0 in 64 steps, slower at the end
    put("film_slide.bin", bytes(int(round(255 * (1 - i / 63) ** 2)) for i in range(64)))
    return len(tiles.list)


# ------------------------------------------------------------------------------------------- the film
G_TEXT = (0x1D8E60, 0x1D8E6C, 0x1D8E78, 0x1D8E84, 0x1D8E90, 0x1D8E9C, 0x1D8EA8, 0x1D8EB4)
G_STORM_TILES, G_STORM_MAPS, G_STORM_PAL = 0x436204, (0x4389B0, 0x438C78, 0x438EC4), 0x4387B0
G_BOLT_TILES, G_FOUR_TILES, G_STAR_TILES, G_STAR_MAP, G_STAR_PAL = 0x43540C, 0x442A7C, 0x440CC4, 0x441164, 0x4387B0
G_END_TILES, G_END_MAP, G_END_PAL = 0x443304, 0x444DE0, 0x444DA0
BLACK = 0x0F
PIC_TOP = 16                                        # the first line of the pictures (144 lines)
TEXT_ROWS = {1: (23,), 2: (22, 24), 3: (21, 23, 25)}


def texts(gba, font, put, inc):
    """the eight texts, as rows of tiles; the letters they need get the last tiles of table 0"""
    pages = []
    for o in G_TEXT:
        p, raw = struct.unpack_from("<I", gba, o)[0] & 0xFFFFFF, bytearray()
        while gba[p]:
            raw.append(gba[p])
            p += 1
        t = raw.decode("cp932").translate({0x3000: 32, 0x201C: 34, 0x201D: 34})
        t = "".join(chr(ord(c) - 0xFEE0) if 0xFF01 <= ord(c) <= 0xFF5E else c for c in t)
        pages.append([r.strip() for r in t.split("\n") if r.strip()])
    used = sorted({c for p in pages for r in p for c in r} - {" "})
    first = 256 - len(used)
    glyph = {c: planes([[3 if v == 3 else 0 for v in r] for r in font[letter(c)]]) for c in used}
    out, rows = bytearray(), []
    for p in pages:
        rows.append((len(out) // 32, len(p), TEXT_ROWS[len(p)][0]))
        for r in p:
            assert len(r) <= 30, r
            out += bytes(first + used.index(c) if c != " " else 0 for c in r.center(32))
    put("film_text.bin", out)
    inc.append("FILM_TEXTS = %d" % len(pages))
    inc.append(".macro FILM_TEXT_TABLES\nft_at: .byte %s\nft_rows: .byte %s\nft_top: .byte %s\n.endmacro" %
               tuple(", ".join(str(r[i]) for r in rows) for i in range(3)))
    return first, b"".join(glyph[c] for c in used)


def merge(cells, limit):
    """so many different tiles that few enough are left: the most alike become one. cells: list of 8 x 8 levels 0-3"""
    cnt = {}
    for c in cells:
        cnt[c] = cnt.get(c, 0) + 1
    keys = sorted(cnt, key=lambda c: (-cnt[c], c))
    soft = [[sum(k[y + j][x + i] for j in (0, 1) for i in (0, 1)) for y in range(0, 8, 2) for x in range(0, 8, 2)] for k in keys]
    flat = [sum(k, ()) for k in keys]
    d = []
    for a in range(len(keys)):
        for b in range(a):
            e = sum((p - q) ** 2 for p, q in zip(soft[a], soft[b]))
            if e < 160:
                d.append((e * 2 + sum((p - q) ** 2 for p, q in zip(flat[a], flat[b])), a, b))
    d.sort()
    to = list(range(len(keys)))
    left = len(keys)
    for e, a, b in d:
        if left <= limit:
            break
        if to[a] == a and to[b] == b:               # (the rarer one goes, and nothing that stood in for it)
            to[a] = b
            left -= 1
    assert left <= limit, "%d tiles left of %d" % (left, limit)
    def end(i):
        while to[i] != i:
            i = to[i]
        return i
    return {k: keys[end(i)] for i, k in enumerate(keys)}


def cells(px, x0, y0, w, h):
    return [tuple(tuple(px[y + j][x:x + 8]) for j in range(8)) for y in range(y0, y0 + h, 8) for x in range(x0, x0 + w, 8)]


def sprites816(px, x0, y0, w, h, first, dy=0):
    """a picture of levels 0-3 as 8 x 16 sprites of table 1: tiles, list of (y, tile, x)"""
    data, at = bytearray(), []
    for y in range(0, h, 16):
        for x in range(0, w, 8):
            c = [px[y0 + y + j][x0 + x:x0 + x + 8] for j in range(16)]
            if any(map(any, c)):
                at.append((y + dy, first + len(data) // 16 | 1, x))
                data += planes(c[:8]) + planes(c[8:])
    return bytes(data), at


def storm(gba, first, font, put, inc):
    T, col = gba_tiles(gba, G_STORM_TILES), gba_colours(gba, G_STORM_PAL, 256)
    lum = [sum(c * w for c, w in zip(q, (.3, .59, .11))) for q in col]
    bands = ((0, 56), (56, 40), (96, 40))
    px = [[0] * 256 for _ in range(136)]
    bayer = ((0, 2), (3, 1))
    for (y0, h), o in zip(bands, G_STORM_MAPS):
        l = gba_layer(gba, T, o)
        for y in range(y0, y0 + h):
            for x in range(256):
                v = lum[l[y][x]] if l[y][x] else 0
                v = v * (1.05 if y0 == 0 else 1.25) / 52 + (bayer[y & 1][x & 1] - 1.5) * .16
                px[y][x] = max(0, min(3, int(v + .5)))
    # lightning: two of the GBA's, as sprites
    B = lz(gba, G_BOLT_TILES)[8:]
    bolts, shapes = bytearray(), []
    for part, turned in zip(BOLTS, (True, False)):      # (the GBA shows the first one from the other side)
        c = [[0] * 64 for _ in range(112)]
        for x, y, w, n in part:
            for i in range(w):
                t = B[(n + i) * 32:(n + i) * 32 + 32]
                for j in range(8):
                    for k in range(8):
                        v = t[j * 4 + k // 2] >> 4 * (k & 1) & 15
                        if v and y + j < 112:
                            p = i * 8 + k
                            c[y + j][x + (w * 8 - 1 - p if turned else p)] = 3 if v > 9 else 2 if v > 4 else 1
        d, at = sprites816(c, 0, 0, 64, 112, len(bolts) // 16)
        bolts += d
        shapes.append(at)
    n = len(bolts) // 16
    up, low = cells(px, 0, 0, 256, 56), cells(px, 0, 56, 256, 80)
    mu, ml = merge(up, 256 - n - 1), merge(low, first - 1)
    t1, t0 = Tiles(), Tiles(first)
    for i in range(0, len(bolts), 16):
        t1.of[("bolt", i)] = len(t1.list)
        t1.list.append(bytes(bolts[i:i + 16]))
    zero = planes([[0] * 8] * 8)
    t0.add(zero)
    nt = bytearray(960)
    z1 = t1.add(zero)
    for i in range(64):
        nt[i] = z1                                  # (the rows above the clouds are drawn with table 1)
    for i, c in enumerate(up):
        nt[64 + i] = t1.add(planes(mu[c]))
    for i, c in enumerate(low):
        nt[64 + 224 + i] = t0.add(planes(ml[c]))
    nt += bytes([0] * 40 + [0xFF] * 24)
    put("film_0.bin", t0.data("storm, low") + font + nt)
    put("film_0hi.bin", t1.data("storm, high"))
    out = bytearray()
    for at in shapes:
        out += bytes([len(at)]) + b"".join(bytes(q) for q in at)
    put("film_bolt.bin", out)
    inc.append("BOLT_B = %d" % (1 + 3 * len(shapes[0])))
    return len(set(mu)), len(set(ml)), n


# the GBA's sprites of two of its lightnings: x, y, width in tiles, tile
BOLTS = (((36, 0, 2, 0), (28, 8, 4, 2), (12, 8, 2, 6), (36, 16, 2, 32), (35, 24, 2, 34), (28, 32, 1, 36), (23, 40, 1, 37),
          (15, 48, 2, 38), (7, 48, 1, 40), (28, 56, 2, 64), (0, 56, 1, 8), (34, 64, 1, 66), (27, 72, 2, 67), (27, 80, 1, 69),
          (22, 88, 2, 70), (14, 88, 1, 72), (29, 96, 2, 96), (37, 104, 1, 98), (3, 96, 2, 99), (0, 104, 1, 101)),
         ((5, 0, 4, 143), (5, 8, 4, 175), (3, 16, 1, 147), (0, 24, 1, 179), (21, 16, 2, 148), (37, 16, 1, 150), (38, 24, 2, 180),
          (54, 24, 1, 182), (56, 32, 1, 151), (21, 24, 1, 183), (25, 32, 1, 152), (22, 40, 2, 184), (15, 48, 1, 153),
          (12, 56, 1, 154), (4, 64, 2, 186), (30, 48, 2, 155), (32, 56, 2, 188), (43, 64, 1, 157)))


def places(nes, first, font, put, inc):
    """three places of the NES's own world map: the Mirage Tower, Onrac, the Cave of Earth"""
    prg = nes[16:]
    ts, chars = prg[:0x400], nes_tiles(prg[0x8000:0x9000])
    tsa, attr = [ts[0x100 + i * 128:0x180 + i * 128] for i in range(4)], ts[0x300:0x380]

    def row(y):
        o, out = 0x4000 + (struct.unpack_from("<H", prg, 0x4000 + 2 * y)[0] & 0x3FFF), []
        while prg[o] != 0xFF:
            v, o = prg[o], o + 1
            if v & 0x80:
                out += [v & 0x7F] * (prg[o] or 256)
                o += 1
            else:
                out.append(v)
        return out

    for num, (x0, y0) in ((1, (183, 55)), (2, (53, 52)), (3, (54, 182))):
        s, tiles, part = Screen(), Tiles(first), {}
        tiles.add(bytes(16))
        nt = bytearray(960)
        pal = [[0] * 16 for _ in range(15)]
        for y in range(9):
            r = row(y0 + y)
            for x in range(16):
                m = r[x0 + x & 255]
                a = attr[m] & 3
                a = 1 if a == 3 else a              # (3 is the text's; the forests take the place of the desert)
                part[a] = part.get(a, 0) + 1
                pal[1 + y][x] = a
                for k in range(4):
                    nt[(2 + 2 * y + k // 2) * 32 + 2 * x + k % 2] = tiles.add(planes(chars[tsa[k][m]]))
        for y in range(10, 15):
            pal[y] = [3] * 16
        for y in range(8):
            for x in range(8):
                g = lambda j, i: pal[min(y * 2 + j, 14)][x * 2 + i]
                nt.append(g(0, 0) | g(0, 1) << 2 | g(1, 0) << 4 | g(1, 1) << 6)
        put("film_%d.bin" % num, tiles.data("place %d" % num) + font + nt)
        inc.append("; place %d: %d tiles, palettes %s" % (num, len(tiles.list), part))
        if num == 2:                                # the open sea: its four tiles are moved
            sea = row(56)[70]
            n = [tiles.add(planes(chars[tsa[k][sea]])) for k in range(4)]
            assert n[1] == n[0] + 1 and n[3] == n[2] + 1
            inc += ["SEA_UP = %d" % n[0], "SEA_LOW = %d" % n[2]]
            q = [chars[tsa[0][sea]][y] + chars[tsa[1][sea]][y] for y in range(8)] + \
                [chars[tsa[2][sea]][y] + chars[tsa[3][sea]][y] for y in range(8)]
            out = bytearray()
            for ph in range(8):                     # (2 dots to the left each time, and up and down)
                m = [[q[y + round(1.2 * math.sin(ph * math.pi / 4)) & 15][x + 2 * ph & 15] for x in range(16)] for y in range(16)]
                for j in (0, 8):
                    for i in (0, 8):
                        out += planes([r[i:i + 8] for r in m[j:j + 8]])
            put("film_sea.bin", out)


def four(gba, put, inc):
    """the four crystals (sprites), and the light they become (background)"""
    B, col = lz(gba, G_FOUR_TILES)[8:], None
    order = ((0, 1, 2), (10, 8, 9), (20, 18, 19), (30, 28, 29), (40, 38, 39), (47, 48, 49))
    px = [[0] * 24 for _ in range(48)]
    pal = gba_colours(gba, 0x443204, 16)
    lum = [sum(c * w for c, w in zip(q, (.3, .59, .11))) for q in pal]
    for j, r in enumerate(order):
        for i, n in enumerate(r):
            t = B[n * 32:n * 32 + 32]
            for y in range(8):
                for x in range(8):
                    v = t[y * 4 + x // 2] >> 4 * (x & 1) & 15
                    l = lum[v]
                    px[j * 8 + y][i * 8 + x] = 0 if not v or l < 14 else 1 if l < 75 else 2 if l < 165 else 3
    # the sides steeper, so that they fit in 32 lines: 7 sprites for a crystal, not 9
    top = [next(y for y in range(48) if px[y][x]) for x in range(24)]
    end = [next(y for y in range(47, -1, -1) if px[y][x]) for x in range(24)]
    old, px = px, [[0] * 24 for _ in range(48)]
    for x in range(24):
        a, b, d = top[x], end[x], min(x, 23 - x)
        m = round((7 - d) * .62)
        A, Z = (max(a, 8 + m), min(b, 39 - m)) if d < 8 else (15 - 2 * (d - 4), 32 + 2 * (d - 4))
        for y in range(A, Z + 1):
            px[y][x] = old[a + round((y - A) * (b - a) / (Z - A))][x]
    data, at = b"", []
    for x, y, h in ((8, 0, 48), (0, 8, 32), (16, 8, 32)):
        d, p = sprites816(px, x, y, 8, h, len(data) // 16, y)
        data += d
        at += [(b, t, x) for b, t, _ in p]
    assert len(at) == 7
    star = (0b00010000, 0b00010000, 0b00111000, 0b11111110, 0b00111000, 0b00010000, 0b00010000, 0)
    dot = (0, 0, 0b00010000, 0b00111000, 0b00010000, 0, 0, 0)
    n = len(data) // 16
    for shape in (star, dot):
        p = [[3 if r >> 7 - x & 1 else 0 for x in range(8)] for r in shape]
        data += planes(p) + bytes(16)
    # sand in the wind
    p = [[0] * 8 for _ in range(16)]
    for x in range(8):
        p[7 - x // 2 + 2][x] = 2
    data += planes(p[:8]) + planes(p[8:])
    inc += ["SPR_STAR = %d" % (n | 1), "SPR_DOT = %d" % (n + 2 | 1), "SPR_SAND = %d" % (n + 4 | 1), "FOUR_N = %d" % len(at)]
    put("film_four.bin", b"".join(bytes(q) for q in at))
    # the light
    T, col = gba_tiles(gba, G_STAR_TILES), gba_colours(gba, G_STAR_PAL, 256)
    l = gba_layer(gba, T, G_STAR_MAP)
    s, tiles = Screen(), Tiles()
    tiles.add(bytes(16))
    for y in range(160):
        for x in range(240):
            if l[y][x]:
                v = sum(c * w for c, w in zip(col[l[y][x]], (.3, .59, .11)))
                s.px[40 + y][8 + x] = 0 if v < 24 else 1 if v < 85 else 2 if v < 170 else 3
    nt = s.make(tiles)
    put("film_4.bin", tiles.data("light") + nt)
    put("film_spr.bin", data.ljust(512, b"\0"))
    # the way of the four: apart, then around each other and together (x and y of each, for every frame)
    # The NES shows eight sprites on a line, so up and down go first, left and right a little later, and they meet faster than
    # on the GBA. In each frame the first one is in front of the others
    out = bytearray()
    for t in range(269):
        v = 1 - (1 - min(1, t / 90)) ** 3
        s = min(1, max(0, t - 18) / 24)
        h = (1 - (1 - max(0, t - 18) / 250) ** 3) * s * s * (3 - 2 * s)
        out += bytes(int(q + .5) for q in (116, 92 - 49 * v, 116, 92 + 50 * v, 116 + 93 * h, 92, 116 - 90 * h, 92))
    inc.append("WAY_TURN = %d" % (len(out) // 8))
    for u in range(91):
        k = u / 90
        cx, cy, r = 116 + 53 * k * k, 92 + k, 1 - k ** 2.5
        for i in (0, 1, 3, 2):                      # (up, right, left, down at first)
            a = 2 * math.pi * (i / 4 + max(0, u - 4) / 80)
            out += bytes((max(0, min(239, int(cx + 93 * r * math.sin(a) + .5))), max(0, min(223, int(cy - 50 * r * math.cos(a) + .5)))))
    put("film_way.bin", out)
    inc.append("WAY_N = %d" % (len(out) // 8))
    # sparks: speed of each, in 256ths of a dot, x and y
    out = bytearray()
    for i in range(24):
        a, v = i * 2.39996, 1.1 + (i * 7 % 24) / 11
        out += struct.pack("<hh", int(256 * v * math.cos(a)), int(256 * v * math.sin(a)))
    put("film_spark.bin", b"".join(bytes(out[j::4]) for j in range(4)))


def ending_logo(gba, put, inc):
    """the logo of the first Final Fantasy, at the end of the film: 240 x 86"""
    T, col = gba_tiles(gba, G_END_TILES), gba_colours(gba, G_END_PAL, 256)
    l = gba_layer(gba, T, G_END_MAP)
    s = Screen()
    top, left = 64, 11
    lev = {}
    for v in {q for r in l[:90] for q in r}:
        c = col[v] if v else (255, 255, 255)
        d = [far(c, RGB[n]) for n in (WHITE, 0x0F, 0x11, 0x21)]
        if max(c) - min(c) < 24:                    # (the greys at the edges of the letters are not blue)
            d = d[:2]
        lev[v] = d.index(min(d))
    for y in range(90):
        for x in range(232):
            if x >= 228 and 60 < y < 80:            # (without the "R"; the bar goes on below it)
                continue
            s.px[top + y][left + x] = lev[l[y][x]]
    c = cells(s.px, 0, top, 256, 96)
    m = merge(c, 255)
    tiles = Tiles()
    tiles.add(bytes(16))
    nt = bytearray(1024)
    for i, q in enumerate(c):
        nt[top // 8 * 32 + i] = tiles.add(planes(m[q]))
    put("film_5.bin", tiles.data("logo") + nt)
    inc.append("; logo: %d tiles, %d before" % (len(tiles.list), len(set(c))))


# ------------------------------------------------------------------------------------------- the film's music
G_TUNE = 0xE75FF0                                   # the song: 12 instruments at once
CLOCKS = list(range(25)) + [28, 30, 32, 36, 40, 42, 44, 48, 52, 54, 56, 60, 64, 66, 68, 72, 76, 78, 80, 84, 88, 90, 92, 96]
# which instrument each voice of the NES plays, from one tick to the other: (from, to, instrument, which of its notes
# at the same time, how much higher, sound)
PAD, BELL, HARP, BEAT, BASS, SOFT, DRUM = range(7)
LEAD = ((0, 629, 4, -1, 0, PAD), (629, 924, 2, -1, 0, PAD), (924, 1068, 4, -1, 0, SOFT), (1068, 1454, 0, -1, 0, BELL),
        (1454, 1652, 2, -1, 0, BELL), (1652, 1812, 0, -1, 0, BELL), (1812, 1910, 2, -1, 12, SOFT))
SECOND = ((0, 156, 4, 0, 0, SOFT), (156, 540, 8, -1, 0, BEAT), (540, 629, 2, -1, 0, SOFT), (629, 1068, 8, -1, 0, BEAT),
          (1068, 1748, 10, -1, 0, HARP), (1748, 1910, 7, -1, 0, SOFT))
LOW = ((0, 372, 0, 0, 12, BASS), (372, 924, 3, 0, 12, BASS), (924, 1068, 0, 0, 12, BASS), (1068, 1455, 10, 0, 0, BASS),
       (1455, 1740, 5, 0, 0, BASS), (1740, 1910, 5, 0, 12, BASS))     # (the triangle sounds an octave lower than its number)
DRUMS = ((0, 1910, 11, 0, 0, DRUM),)
BAR, BARS = 96, 1076                                # ticks of a bar; where the bars of the solo begin
HIGH = 84                                           # (instrument 5 plays three notes of the melody too: not for the bass)


def gba_track(rom, p):
    """one instrument of a GBA song: [(tick, note, length)], [(tick, beats per minute)]"""
    t, notes, tempo, back, run, key, tied = 0, [], [], [], 0, 60, {}
    while True:
        c = rom[p]
        if c < 0x80:
            c = run
        else:
            p += 1
            run = c if c >= 0xBD else run
        if c <= 0xB0:
            t += CLOCKS[c - 0x80]
        elif c == 0xB1:
            return notes, tempo
        elif c == 0xB3:                             # (a part that comes more than once)
            back.append(p + 4)
            p = struct.unpack_from("<I", rom, p)[0] & 0xFFFFFF
        elif c == 0xB4:
            p = back.pop() if back else p
        elif c == 0xCE:
            if rom[p] < 0x80:
                key, p = rom[p], p + 1
            if key in tied:
                notes[tied.pop(key)][2] += t
        elif c >= 0xCF:
            more = []
            while rom[p] < 0x80 and len(more) < 3:
                more.append(rom[p])
                p += 1
            key = more[0] if more else key
            n = 0 if c == 0xCF else CLOCKS[c - 0xCF] + (more[2] if len(more) > 2 else 0)
            if c == 0xCF:
                tied[key], n = len(notes), -t
            notes.append([t, key, n])
        elif c in (0xB2, 0xB5, 0xB9, 0xCD):
            raise SystemExit("the film's music: command %02X" % c)
        else:
            if c == 0xBB:
                tempo.append((t, rom[p] * 2))
            p += 1


def tune(gba, put, inc):
    n = gba[G_TUNE]
    tracks = [gba_track(gba, struct.unpack_from("<I", gba, G_TUNE + 8 + 4 * i)[0] & 0xFFFFFF) for i in range(n)]
    # the frame of every tick, as the GBA counts it: beats per minute / 150 ticks in a frame
    speed, at, f = dict(tracks[0][1]), [], 0.0
    bpm = 120
    for t in range(2000):
        bpm = speed.get(t, bpm)
        at.append(f)
        f += 150 / bpm
    out, starts = bytearray(), []
    for voice in (LEAD, SECOND, LOW, DRUMS):
        line = []
        for a, b, tr, which, up, sound in voice:
            chords = {}
            for t, k, d in tracks[tr][0]:
                if t < 1068 and t % 12 == 1:        # (one tick late on the GBA, softened by its samples: on the beat here)
                    t -= 1
                if voice is LOW and k >= HIGH:
                    continue
                if voice is LOW and tr == 10:       # (no bass in the solo: the harp's first note of each bar, held)
                    if (t - BARS) % BAR:
                        continue
                    d = BAR - 6
                if a <= t < b:
                    chords.setdefault(t, []).append((k + up, d))
                elif t < a <= t + d - 24:           # (a long note that is already sounding)
                    chords.setdefault(a, []).append((k + up, t + d - a))
            for t, c in sorted(chords.items()):
                k, d = sorted(c)[which]
                line.append((t, k, d, sound))
        starts.append(len(out))
        now, last = 0, None
        for i, (t, k, d, sound) in enumerate(line):
            end = min(t + d, line[i + 1][0] if i + 1 < len(line) else 9999)
            f0, f1 = round(at[t]), round(at[end])
            if f1 <= f0:
                continue
            for what, m in ((0, f0 - now), (k, f1 - f0)):   # a rest, then the note
                if what and sound != last:
                    out.append(0x80 + sound)
                    last = sound
                first = True
                while m > 0:
                    out += bytes((what if first else (0 if not what else 1), min(m, 255)))    # (1: it goes on)
                    m -= min(m, 255)
                    first = False
            now = f1
        out.append(0xFF)
    put("film_tune.bin", out)
    inc.append(".macro TUNE_STARTS\n .word %s\n.endmacro" % ", ".join("f_tunes+%d" % q for q in starts))
    put("film_pitch.bin", b"".join(struct.pack("<H", min(2047, round(1789773 / (16 * 440 * 2 ** ((k - 69) / 12)) - 1)))
                                   for k in range(28, 100)))
    inc.append("; music: %d bytes, %d frames" % (len(out), now))


PICTURES = ["film_%s.bin" % k for k in ("0", "0hi", "1", "2", "3", "4", "5", "title", "crystal", "spr")]


def main():
    nes, gba, fnt, out = [open(p, "rb").read() for p in sys.argv[1:4]] + [sys.argv[4]]

    def put(name, data):
        open(os.path.join(out, name), "wb").write(bytes(data))
        if name in PICTURES:                        # (these are in the ROM packed: tiles, and the screen by itself)
            for k, part in enumerate((data[:4096], data[4096:])):
                if part:
                    open(os.path.join(out, name[:-4] + ("n.z" if k else ".z")), "wb").write(pack(bytes(part)))

    font, inc = nes_tiles(fnt), []
    title(gba, font, put, inc)
    first, letters = texts(gba, font, put, inc)
    inc.append("; storm: %d + %d tiles, lightning %d; letters from tile %d" % (storm(gba, first, letters, put, inc) + (first,)))
    places(nes, first, letters, put, inc)
    four(gba, put, inc)
    ending_logo(gba, put, inc)
    tune(gba, put, inc)
    open(os.path.join(out, "film.inc"), "w").write("\n".join(inc) + "\n")


if __name__ == "__main__":
    main()
