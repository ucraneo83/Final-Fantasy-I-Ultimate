"""The people of the extra dungeons: which picture each of the GBA's sprites gets.  Where the NES has the same character it is the
NES's own; the others are made from the GBA's: 16 x 16, black, a colour and a light one (three ways to look, four pictures).
The two palettes of a floor follow from the colours its sprites have on the GBA.  Nothing of the output is committed."""
import struct

from soc_monsters import RGB

G_SPRITES, G_FRAMES, G_TILES, G_PALETTES = 0x21D2F4, 0x21CCE4, 0x21CEC4, 0x21D0AC
SIZE = (((8, 8), (16, 16), (32, 32), (64, 64)), ((16, 8), (32, 8), (32, 16), (64, 32)), ((8, 16), (8, 32), (16, 32), (32, 64)))
MAN, BAT = 0x22, 0x57                       # numbers for the game: somebody, a bat (flaps its wings),
THING, FIRE, TWO = 0x1B, 0x1C, 0x1D        # and what has the same picture all the time or moves by itself (Things in ult_soc.asm)
# GBA sprite: (number, picture of the NES): who says the same line in both games looks like this, and the same figure in other colours
NES = {**{k: (MAN, 7) for k in (0x0D, 0x88, 0x8E)}, **{k: (MAN, 8) for k in range(0x0E, 0x14)}, **{k: (MAN, 13) for k in (0x1A, 0x1C, 0x1D, 0x1E)},
       0x01: (MAN, 1), 0x87: (MAN, 1), 0x8C: (MAN, 1), 0x03: (MAN, 2), 0x14: (MAN, 9), 0x89: (MAN, 9), 0x17: (MAN, 10), 0x8A: (MAN, 10), 0x8D: (MAN, 10),
       0x18: (MAN, 11), 0x8B: (MAN, 11), 0x19: (MAN, 12), 0x21: (MAN, 14), 0x23: (MAN, 15), 0x25: (BAT, 17), 0x29: (MAN, 20), 0x2B: (MAN, 21), 0x2C: (MAN, 21),
       0x2D: (MAN, 22), 0x30: (MAN, 25), 0x35: (MAN, 3), 0x3F: (MAN, 0), 0x45: (MAN, 19), 0x65: (MAN, 23), 0x66: (MAN, 28)}
OWN = (0x42, 0x43, 0x5A, 0x7C, 0x7F, 0x82, 0x81, 0x85, 0x86, 0x8F, 0x91, 0x93, 0xC7, 0x7E, 0x67, 0x68, 0x69, 0x6A)       # made from the GBA's (the last four: statues of the Fiends)
SAME = {0x7D: 0x7C, 0x80: 0x7F, 0x83: 0x81, 0x90: 0x8F, 0x92: 0x91, 0x94: 0x93}        # the same one in other colours
BLACK, COLOUR, LIGHT = 1, 2, 3
THINGS = {**{k: THING for k in (0x85, 0xC7, 0x5A, 0x7E)}, **{k: TWO for k in (0x42, 0x43, 0x67, 0x68, 0x69, 0x6A)}, 0x7C: FIRE}
SHOWN = {THING: (0, 0, 0, 0), FIRE: (0, 1, 3, 4), TWO: (0, 1, 0, 1)}        # (frames of the GBA)
NAMES = [RGB[k] for k in range(64)]


def lum(c):
    return .3 * c[0] + .59 * c[1] + .11 * c[2]


def frames(g, lz, k):
    """the pictures of sprite k: dictionaries (x, y): (r, g, b), (0, 0) in the middle, at the feet of a small one y = 7"""
    u = struct.unpack_from
    f, t, p = (v & 255 for v in u("<3I", g, G_SPRITES + 12 * k))
    fa, ta, pa = (u("<I", g, b + 4 * v)[0] & 0xFFFFFF for b, v in ((G_FRAMES, f), (G_TILES, t), (G_PALETTES, p)))
    pic = (lz(g, ta) if g[ta] == 0x10 else g[ta:ta + 0x3000])[8:]
    pal = [((c & 31) * 255 // 31, (c >> 5 & 31) * 255 // 31, (c >> 10 & 31) * 255 // 31) for c in u("<16H", g, pa + 8)]
    count, _, at, _ = u("<4H", g, fa + 4)
    out = []
    for i in range(count):
        o, im = fa + 2 * u("<H", g, fa + 2 * at + 2 * i)[0], {}
        for j in range(u("<H", g, o)[0]):
            a, b, t = u("<3H", g, o + 2 + 6 * j)
            w, h = SIZE[a >> 14][b >> 14]
            x, y = (b & 0x1FF) - (512 if b & 0x100 else 0), (a & 255) - (256 if a & 128 else 0)
            for yy in range(h):
                for xx in range(w):
                    q = 32 * (t + (yy >> 3) * (w >> 3) + (xx >> 3)) + 4 * (yy & 7) + (xx & 7) // 2
                    v = pic[q] >> 4 * (xx & 1) & 15 if q < len(pic) else 0
                    if v:
                        im[x + (w - 1 - xx if b & 0x1000 else xx), y + (h - 1 - yy if b & 0x2000 else yy)] = pal[v]
        out.append(im)
    return out


# the children who play hide-and-seek: one looks for the kid with the black, blue or red hair, so these must differ from all others.
# Their hair (the colours in which two of them differ) in the two palettes of the floor, [black, red, pale] and [black, blue, pale]:
HAIR = {0x7F: LIGHT, 0x82: BLACK, 0x81: COLOUR}


def colours(g, k):
    a = struct.unpack_from("<I", g, G_PALETTES + 4 * (struct.unpack_from("<3I", g, G_SPRITES + 12 * k)[2] & 255))[0] & 0xFFFFFF
    return [((c & 31) * 255 // 31, (c >> 5 & 31) * 255 // 31, (c >> 10 & 31) * 255 // 31) for c in struct.unpack_from("<16H", g, a + 8)]


def ways(g, k):
    """frames of sprite k: down, up, two to the left; from its animations on the GBA (they are not in the same order everywhere)"""
    u = struct.unpack_from
    f = u("<I", g, G_SPRITES + 12 * k)[0] & 255
    fa = u("<I", g, G_FRAMES + 4 * f)[0] & 0xFFFFFF
    n, at = u("<H", g, fa + 6)[0], u("<H", g, fa + 10)[0]
    out = []
    for i in (0, 1, 2) if n >= 4 else (0, 0, 0):            # (two numbers, how many frames, and for each: number, duration)
        a = fa + 2 * u("<H", g, fa + 2 * at + 2 * i)[0]
        out.append([u("<H", g, a + 6 + 4 * j)[0] for j in range(u("<H", g, a + 4)[0])])
    return out[0][0], out[1][0], out[2][0], out[2][-1]


def small(im):
    """16 x 16 of a picture: as it is, or the larger ones at half the size"""
    if not im:
        return {}
    xs, ys = [x for x, _ in im], [y for _, y in im]
    w, h = max(xs) - min(xs) + 1, max(ys) - min(ys) + 1
    if w <= 16 and h <= 16:
        x0, y0 = min(-8, min(xs)) if max(xs) <= 7 else max(xs) - 15, min(ys) if h == 16 else max(ys) - 15
        return {(x - x0, y - y0): c for (x, y), c in im.items()}
    s = max(w, h) / 16                                      # (the most frequent colour of what comes together)
    out = {}
    for y in range(16):
        for x in range(16):
            cs = [im.get((min(xs) + int((x + a / 4) * s - (16 * s - w) / 2), min(ys) + int((y + b / 4) * s - (16 * s - h)))) for a in range(4) for b in range(4)]
            cs = [c for c in cs if c]
            if len(cs) >= 7:
                out[x, y] = max(set(cs), key=cs.count)
    return out


def shades(im):
    """which of the three each colour of a picture becomes"""
    cs = sorted({c for c in im.values()}, key=lum)
    n = {c: sum(v == c for v in im.values()) for c in cs}
    dark = [c for c in cs if lum(c) < 48] or cs[:1]
    rest = [c for c in cs if c not in dark]
    if len(rest) < 2:
        return {**{c: BLACK for c in dark}, **{c: COLOUR for c in rest}}
    best = None                                             # the split with the least difference inside the two
    for i in range(1, len(rest)):
        e = 0
        for part in (rest[:i], rest[i:]):
            m = sum(lum(c) * n[c] for c in part) / sum(n[c] for c in part)
            e += sum(n[c] * (lum(c) - m) ** 2 for c in part)
        if best is None or e < best[0]:
            best = e, i
    return {**{c: BLACK for c in dark}, **{c: COLOUR for c in rest[:best[1]]}, **{c: LIGHT for c in rest[best[1]:]}}


def picture(g, lz, k):
    """256 bytes: 4 ways to look (down, up, left standing, left walking) x 4 tiles"""
    f = frames(g, lz, k)
    pick = SHOWN[THINGS[k]] if k in THINGS else ways(g, k)
    allc = {}
    for i in pick:
        for p, c in small(f[i]).items():
            allc[p + (i,)] = c
    sh, out = shades(allc), b""
    if k in HAIR:
        mine, other = colours(g, k), colours(g, 0x83)       # (the others: line, skin, white and grey, blue clothes)
        for i, c in enumerate(mine):
            sh[c] = (0, BLACK, LIGHT, LIGHT, BLACK, LIGHT, LIGHT, LIGHT, COLOUR, BLACK, COLOUR, COLOUR, COLOUR, 0, 0, 0)[i] if c == other[i] else \
                HAIR[k] if i < 15 or HAIR[k] == COLOUR else BLACK
    for i in pick:
        im = small(f[i])
        for q in range(4):
            r = [[sh[im[8 * (q & 1) + x, 8 * (q >> 1) + y]] if (8 * (q & 1) + x, 8 * (q >> 1) + y) in im else 0 for x in range(8)] for y in range(8)]
            out += bytes(sum((v >> p & 1) << 7 - x for x, v in enumerate(row)) for p in (0, 1) for row in r)
    return out


def looks(g, lz, k):
    """(colour, light) of the upper and of the lower half of sprite k, and how many points"""
    im = small(frames(g, lz, k)[SHOWN[THINGS[k]][0] if k in THINGS else ways(g, k)[0]])
    sh, out = shades(im), []
    for top in (True, False):
        r = []
        for want in (COLOUR, LIGHT):
            cs = [c for (x, y), c in im.items() if (y < 8) == top and sh[c] == want] or [c for c in im.values() if sh[c] == want] or [(128, 128, 128)]
            r.append(tuple(sum(c[i] for c in cs) / len(cs) for i in range(3)))
        out.append(r)
    return out


def nearest(c, among):
    rgb = lambda k: (RGB[k] >> 16, RGB[k] >> 8 & 255, RGB[k] & 255)
    return min(among, key=lambda k: sum(w * (a - b) ** 2 for w, a, b in zip((3, 6, 2), c, rgb(k))))


MIDDLE = [k for k in range(0x01, 0x2D) if k & 15 not in (0, 13, 14, 15)] + [0x00, 0x10]
PALE = [0x30, 0x36, 0x37, 0x38, 0x3A, 0x3B, 0x3C, 0x31, 0x32, 0x33, 0x34, 0x35, 0x39, 0x20, 0x27, 0x28, 0x2A, 0x2B, 0x2C, 0x10]


def floor(g, lz, sprites):
    """sprites {number: how many}: the pictures, [(sprite, number, code)] (code $80 + n: one of OWN), the 6 colours, and the low
    bits of the record for each: 1 = the upper half has the second palette, 2 = the lower one the first"""
    pics, of = [], {}
    for k in sprites:
        o = SAME.get(k, k)
        num, code = NES[k] if k in NES else (THINGS.get(o, MAN), 0x80 + OWN.index(o))
        if (num, code) not in pics:
            pics.append((num, code))
        of[k] = pics.index((num, code))
    assert len(pics) <= 15, len(pics)
    halves = [(c, l, n) for k, n in sprites.items() for c, l in looks(g, lz, k)]
    best, d = None, lambda a, b: sum(w * (x - y) ** 2 for w, x, y in zip((3, 6, 2), a, b))
    cs = [h[0] for h in halves] or [(200, 80, 40)]
    for i, a in enumerate(cs):
        for b in cs[i:]:
            e = sum(n * min(d(c, a), d(c, b)) for c, _, n in halves)
            if best is None or e < best[0]:
                best = e, a, b
    _, a, b = best
    pal = []
    for this, other in ((a, b), (b, a)):
        mine = [h for h in halves if d(h[0], this) <= d(h[0], other)] or halves or [(this, (255, 220, 180), 1)]
        n = sum(h[2] for h in mine)
        mean = lambda i: tuple(sum(h[i][j] * h[2] for h in mine) / n for j in range(3))
        pal += [0x0F, nearest(mean(0), MIDDLE), nearest(mean(1), PALE)]
    bits = {}
    for k in sprites:
        (t, _), (l, _) = looks(g, lz, k)
        bits[k] = (1 if d(t, b) < d(t, a) else 0) | (2 if d(l, a) < d(l, b) else 0)
    return pics, of, pal, bits
