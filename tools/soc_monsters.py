"""Soul of Chaos: monsters 128-194 of Dawn of Souls in the NES's forms (used by dos_data.py).

Most of them are monsters of the base game in other colours, so the NES's pictures serve; the
three colours of each follow from how the GBA recolours them. Nothing of the output is committed.
"""
import multiprocessing
import struct
from collections import Counter
from soc import lz

G_ENEMY, G_AI, G_AIOF = 0x223F4C, 0x22F17C, 0x22F0B8   # 32 bytes each; 16 bytes each; which one a monster has
G_FORM = 0x2288B4                                      # 20 bytes: kind, cannot run, surprise, music; 4 x (monster, from, to, -)
G_PIC = 0x222604 + 12 * 39                             # 12 bytes per monster: pictures, colours, layout
FIRST, COUNT = 128, 67
NEW_ATTACKS = 11                # Thunder, Scorch, Ray...: number 26 and on
# the NES's 64 colours as red, green, blue
RGB = [int(c, 16) for c in """545454 001E74 081090 300088 440064 5C0030 540400 3C1800 202A00 083A00 004000 003C00 00323C 000000 000000 000000
989698 084CC4 3032EC 5C1EE4 8814B0 A01464 982220 783C00 545A00 287200 087C00 007628 006678 000000 000000 000000
ECEEEC 4C9AEC 787CEC B062EC E454EC EC58B4 EC6A64 D48820 A0AA00 74C400 4CD020 38CC6C 38B4CC 3C3C3C 000000 000000
ECEEEC A8CCEC BCBCEC D4B2EC ECAEEC ECAED4 ECB4B0 E4C490 CCD278 B4DE78 A8E290 98E2B4 A0D6E4 A0A2A0 000000 000000""".split()]
rgb = lambda k: (RGB[k] >> 16, RGB[k] >> 8 & 255, RGB[k] & 255)
gba = lambda v: ((v & 31) * 255 // 31, (v >> 5 & 31) * 255 // 31, (v >> 10 & 31) * 255 // 31)
dist = lambda a, b: 3 * (a[0] - b[0]) ** 2 + 6 * (a[1] - b[1]) ** 2 + 2 * (a[2] - b[2]) ** 2
USABLE = [k for k in range(0x3D) if k & 15 < 13 and k not in (0x20,)] + [0x3D]


# battles against monsters whose numbers here are those of new ones: formations of the NES (Vampire, Astos, White Dragon)
OLD = {0x7C: 0x7C, 0x7D: 0x7D, 0x168: 0x30}


def pic(g, m):
    p = [x & 0xFFFFFF for x in struct.unpack_from("<3I", g, G_PIC + 12 * m)]
    blk = lambda o: lz(g, o) if g[o] == 0x10 else g[o:o + 0x2800]
    return p, blk


def colours(g, m):
    """the 16 colours of monster m, and how many points use each"""
    p, blk = pic(g, m)
    c = blk(p[1])
    pal = [gba(v) for v in struct.unpack_from("<16H", c, 8)]
    b = blk(p[0])
    n = struct.unpack_from("<H", b, 4)[0]
    use = [0] * 16
    for x in b[8:8 + 32 * n]:
        use[x & 15] += 1
        use[x >> 4] += 1
    return pal, use


def recolour(g, new, base, nes):
    """three NES colours for monster new, whose picture the NES draws with the colours nes of monster base"""
    a, use = colours(g, base)
    b, _ = colours(g, new)
    part = [[], [], []]
    for i in range(1, 16):
        if use[i] and sum(a[i]) > 90:
            j = min(range(3), key=lambda j: dist(a[i], rgb(nes[j])))
            part[j].append((use[i], b[i], a[i]))
    out = []
    for j in range(3):
        if part[j]:
            w = sum(x[0] for x in part[j])
            avg = tuple(sum(x[0] * x[1][k] for x in part[j]) / w for k in range(3))
            old = tuple(sum(x[0] * x[2][k] for x in part[j]) / w for k in range(3))
            if dist(avg, old) < 1500:               # not recoloured: the NES's own
                out.append(nes[j])
                continue
            out.append(min((k for k in USABLE if k not in out), key=lambda k: dist(avg, rgb(k))))
        else:
            out.append(nes[j])
    return out


# chosen by eye where the averages of recolour() lose a colour that makes the monster (GBA picture beside ours in the bestiary)
BY_EYE = {
    145: (0x38, 0x21, 0x02), 146: (0x36, 0x16, 0x06), 147: (0x38, 0x21, 0x17), 148: (0x38, 0x27, 0x16), 150: (0x21, 0x28, 0x17),
    151: (0x27, 0x10, 0x00), 154: (0x30, 0x3D, 0x13), 156: (0x30, 0x21, 0x02), 157: (0x3D, 0x16, 0x00), 163: (0x36, 0x00, 0x16),
    164: (0x36, 0x21, 0x1A), 167: (0x37, 0x2C, 0x1C), 168: (0x22, 0x28, 0x02), 170: (0x36, 0x26, 0x06), 172: (0x28, 0x10, 0x00),
    173: (0x3D, 0x22, 0x02), 174: (0x38, 0x27, 0x17), 175: (0x32, 0x22, 0x16), 178: (0x27, 0x3D, 0x1C), 179: (0x16, 0x10, 0x00),
    180: (0x37, 0x27, 0x16), 183: (0x38, 0x27, 0x16), 187: (0x10, 0x00, 0x27), 189: (0x28, 0x22, 0x18), 190: (0x27, 0x22, 0x17),
    192: (0x37, 0x26, 0x16), 194: (0x27, 0x22, 0x02),
}


def build(g, prg, put, element, gear, pictures, encounters, rowof, bosses, fights, chunks):
    """encounters, bosses, fights (battles of the scripts): for each dungeon"""
    u16 = lambda o: struct.unpack_from("<H", g, o)[0]
    stats, inte, agi, drop = bytearray(), bytearray(), bytearray(), bytearray()
    for m in range(FIRST, FIRST + COUNT):
        o = G_ENEMY + 32 * m
        r = g[o:o + 32]
        el = [element(u16(o + k)) for k in (0x10, 0x16, 0x18)]
        stats += r[0:7] + bytes([g[G_AIOF + m]]) + r[8:13] + bytes([r[15], el[0], r[18], r[19], r[20], el[1], el[2]])
        inte.append(r[14])
        agi.append(r[13])
        drop += bytes([gear(r[26], r[27]), r[28]]) if r[28] and r[26] else b"\0\0"
    put("soc_stats.bin", stats)
    put("soc_more.bin", inte + agi + drop)
    # the attack lists after the 44 of the base game; spells and attacks in the NES's numbers
    spell = {0xFF: 0xFF}
    for i in range(32):                             # white, black: 4 per level, in the NES's order
        spell[i + 1], spell[i + 33] = i // 4 * 8 + i % 4, i // 4 * 8 + i % 4 + 4
    ai = bytearray()
    for i in range(44, 0x45):
        b = g[G_AI + 16 * i:G_AI + 16 * i + 16]
        r = bytearray(b)
        for k in range(2, 10):
            r[k] = spell[b[k]]
        for k in range(11, 15):
            # (the same numbers in both, and the same names)
            r[k] = b[k] if b[k] < 26 + NEW_ATTACKS or b[k] == 0xFF else 0xFF
        if all(x == 0xFF for x in r[11:15]):
            r[1] = 0
        ai += r
    put("soc_ai.bin", ai)

    # pictures: which monster of the base game looks the same
    look = {}
    for m in range(128):
        look.setdefault(pic(g, m)[0][0], []).append(m)
    page, pal1 = pictures[0], pictures[1]
    table = prg[0x30F20:0x30F20 + 256]              # the battle palettes
    kind, col = {}, {}
    for m in list(range(128)) + list(range(FIRST, FIRST + COUNT)):
        same = look.get(pic(g, m)[0][0]) if m >= FIRST else [m]
        if same and not page[same[0]] & 0x40:
            b = same[0]
            nes = list(table[4 * pal1[b] + 1:4 * pal1[b] + 4])
            kind[m], col[m] = page[b], nes if m < FIRST else list(BY_EYE.get(m) or recolour(g, m, b, nes))

    # formations: 16 bytes like the NES's, 8 colours, 4 pictures (page + $10 second + $20 large, $FF none)
    forms, index = [], []            # for each dungeon: first its bosses

    def form(n):
        forms, index = lists
        if n in index:
            return index[n]
        r = g[G_FORM + 20 * n:G_FORM + 20 * n + 20]
        if n in OLD:
            forms.extend(bytes([OLD[n]] + 15 * [0] + [0] * 12))
            index[n] = len(forms) // 28 - 1
            return index[n]
        groups = [r[4 + 4 * k:8 + 4 * k] for k in range(4)]
        groups = [x for x in groups if x[0] != 0xFF and x[2]]
        slots, pals, gfx, assign = [0xFF] * 4, [], 0, 0
        ids, qty = [0xFF] * 4, [0] * 4
        for k, x in enumerate(groups):
            m = x[0]
            large = page_of = kind[m]
            large = page_of >> 5 & 1
            place = 2 * large
            if slots[place] not in (0xFF, page_of):
                place += 1
            assert slots[place] in (0xFF, page_of), n
            slots[place] = page_of
            gfx |= (large | (place & 1) << 1) << 2 * k
            c = tuple(col[m])
            if c not in pals:
                if len(pals) < 2:
                    pals.append(c)
                else:
                    c = min(pals, key=lambda p: sum(dist(rgb(a), rgb(b)) for a, b in zip(p, c)))
            if pals.index(c):
                assign |= 0x80 >> k
            ids[k], qty[k] = m - FIRST if m >= FIRST else m, x[1] << 4 | x[2]
            assert m >= FIRST or m >= COUNT, n
        pals += [pals[0]] * (2 - len(pals))
        # nine small ones, four large ones, or both (2 + 6): by the NES's pictures (the GBA has a wolf as a large one)
        sizes = {kind[x[0]] >> 5 & 1 for x in groups}
        forms.extend([(2 if len(sizes) == 2 else sizes.pop()) << 4, gfx, *ids, *qty, 0, 0, r[2], assign | (r[1] & 1), 0, 0])
        forms.extend([0x0F, *pals[0], 0x0F, *pals[1], *slots])
        index[n] = len(forms) // 28 - 1
        return index[n]
    lays, where, shown = bytearray(), [], bytearray()
    flat = [m for b in bosses for m in b]
    bossforms = []
    with multiprocessing.get_context("fork").Pool() as pool:
        drawn = pool.starmap(boss, [(g, m, STARTS) for m in flat])
    for k, m in enumerate(flat):
        tiles, lay, side, pals = drawn[k]
        # the palettes of 4 x 4 blocks of 32 x 32 points from (0, 32) on; the picture starts at (16, 48)
        old, att = prg[0x2D420 + 0xA8:0x2D420 + 0xB8], bytearray()
        for b in range(16):
            v = 0
            for q in range(4):
                x, y = b % 4 * 2 + (q & 1) - 1, b // 4 * 2 + (q >> 1) - 1
                v |= (side[y][x] + 1 if 0 <= x < 7 and 0 <= y < 6 else old[b] >> 2 * q & 3) << 2 * q
            att.append(v)
        where.append(len(tiles))
        chunks.add("SocBoss%d" % k, b"".join(tiles))
        lays += bytes(lay) + att
        bossforms.append(bytes([0x40, 0, m - FIRST, 0xFF, 0xFF, 0xFF, 0x11, 0, 0, 0, 0, 0, 4, 1, 0, 0,
                                0x0F, *pals[0], 0x0F, *pals[1], 0xFE, k, 0xFF, 0xFF]))
        for b in range(16):                 # the same for the bestiary: from (0, 0) on, the picture starts at (16, 16)
            v = 0
            for q in range(4):
                x, y = b % 4 * 2 + (q & 1) - 1, b // 4 * 2 + (q >> 1) - 1
                v |= (side[y][x] + 1 if 0 <= x < 7 and 0 <= y < 6 else 3) << 2 * q
            shown.append(v)
        kind[m], col[m] = 0x80 | k, pals[0]
    put("soc_bossatt.bin", shown)
    # the bestiary: picture (as in soc_gfx, or $80 + boss, $FF = not there yet) and colours
    put("soc_beast.bin", b"".join(bytes([kind.get(m, 0xFF)]) + bytes(col.get(m, (0, 0, 0))) for m in range(FIRST, FIRST + COUNT)))
    put("soc_bosslay.bin", lays)
    names = ["SocBoss%d" % k for k in range(len(flat))]
    put("soc_bosses.inc", "\n".join([".import " + ", ".join(names), "lut_BossTiles: .byte " + ", ".join(map(str, where))] + [
        "lut_Boss%s: .byte " % w + ", ".join(f % n for n in names) for w, f in (("Lo", "<(%s)"), ("Hi", ">(%s)"), ("Bank", "<.BANK(%s)"))]).encode() + b"\n")
    rows, start = [], []
    for b, enc, more in zip(bosses, encounters, fights):
        lists = bytearray().join(bossforms[flat.index(m)] for m in b), {}
        for k, n in enumerate(more):
            who = g[G_FORM + 20 * n + 4]
            if who in b:                                    # (Gilgamesh)
                lists[0].extend(bossforms[flat.index(who)])
                lists[1][n] = len(b) + k
            assert form(n) == len(b) + k, n
        rows += [form(n) for row in enc for n in row]
        start.append(sum(map(len, forms)))
        forms.append(lists[0])
        index.append(lists[1])
        assert len(lists[0]) // 28 <= 255
    put("soc_nums.inc", ("SOC_BOSSES = %d\n.macro SOC_FORMS where\n    .word %s\n.endmacro\n" % (
        len(flat), ", ".join("where+%d" % x for x in start))).encode())
    put("soc_bosspal.bin", b"".join(b[16:24] for b in bossforms))
    put("soc_forms.bin", b"".join(forms))
    put("soc_encounters.bin", bytes(rows))
    put("soc_rowof.bin", bytes(rowof))
    return index, kind, col


# where the search for the colours of a boss starts
STARTS = [((0x1A, 0x2A, 0x3A), (0x17, 0x27, 0x37)), ((0x12, 0x22, 0x32), (0x06, 0x16, 0x26)), ((0x13, 0x23, 0x33), (0x18, 0x28, 0x38)),
          ((0x18, 0x28, 0x38), (0x04, 0x14, 0x24)), ((0x00, 0x10, 0x30), (0x1C, 0x2C, 0x3C))]


# ---- the bosses: the GBA's pictures in the NES's colours, 112 x 96 points like Chaos: 14 x 12 tiles,
# of each 2 x 2 of them one of two palettes of three colours (and black)
W, H = 112, 96


def picture(g, m):
    """the points of monster m (r, g, b or None), cut to what is there"""
    p, blk = pic(g, m)
    b, c, a = blk(p[0]), blk(p[1]), blk(p[2])
    w, h = (a[8], a[9]) if a[8] > 8 else (a[9], a[8])
    n = struct.unpack_from("<H", c, 4)[0]
    pal = [gba(v) for v in struct.unpack_from("<%dH" % n, c, 8)]
    im = [[None] * (8 * w) for _ in range(8 * h)]
    for k, e in enumerate(struct.unpack_from("<%dH" % (w * h), a, 12)):
        d = b[8 + 32 * (e & 0x3FF):40 + 32 * (e & 0x3FF)]
        if len(d) < 32:
            continue
        base = 16 * max((e >> 12) - 1, 0) if n > 16 else 0
        for y in range(8):
            for x in range(8):
                xx, yy = 7 - x if e & 0x400 else x, 7 - y if e & 0x800 else y
                v = d[4 * yy + (xx >> 1)]
                v = v >> 4 if xx & 1 else v & 15
                if v and base + v < n and sum(pal[base + v]) > 100:         # (not the shadow on the ground)
                    im[8 * (k // w) + y][8 * (k % w) + x] = pal[base + v]
    ys = [y for y in range(8 * h) if any(im[y])]
    xs = [x for x in range(8 * w) if any(r[x] for r in im)]
    return [r[xs[0]:xs[-1] + 1] for r in im[ys[0]:ys[-1] + 1]]


def cost(hist, pal):
    return sum(n * min(dist(c, p) for p in pal) for c, n in hist.items())


def best_palette(hist, start):
    """three NES colours for these points: change one at a time while it helps"""
    pal, now = list(start), None
    while True:
        old = now
        for i in range(3):
            rest = [rgb(k) for j, k in enumerate(pal) if j != i] + [(0, 0, 0)]
            near = {c: min(dist(c, p) for p in rest) for c in hist}
            pal[i] = min((k for k in USABLE if k not in pal[:i] + pal[i + 1:]),
                         key=lambda k: sum(n * min(near[c], dist(c, rgb(k))) for c, n in hist.items()))
            now = sum(n * min(near[c], dist(c, rgb(pal[i]))) for c, n in hist.items())
        if old is not None and now >= old:
            return pal, now


# the colours of those where the nearest ones are not the right ones to look at (a brown train became a grey one)
COLOURS = {133: ((0x08, 0x17, 0x37), (0x08, 0x28, 0x38)), 135: ((0x18, 0x28, 0x38), (0x17, 0x27, 0x37)), 137: ((0x16, 0x28, 0x30), (0x00, 0x21, 0x30)),
           131: ((0x17, 0x27, 0x38), (0x17, 0x27, 0x13)), 143: ((0x07, 0x17, 0x10), (0x07, 0x17, 0x37))}


def boss(g, m, starts, colours_=None):
    """(tiles, layout 14 x 12, palette of each 16 x 16 square, two palettes)"""
    im = picture(g, m)
    w, h = len(im[0]), len(im)
    if w > W or h > H + 16:             # larger than the NES's place for it: smaller, each point the most frequent colour there
        f = max(w / W, h / H)
        near = lambda y, x: [c for c in (im[int((y + b / 3) * f)][int((x + a / 3) * f)] for a in range(3) for b in range(3)
                                         if (y + b / 3) * f < h and (x + a / 3) * f < w) if c]
        im = [[max(set(cs), key=cs.count) if len(cs := near(y, x)) > 4 else None for x in range(int(w / f))] for y in range(int(h / f))]
    if len(im) > H:                     # (what does not fit is above: Echidna hangs from the ceiling)
        im = im[len(im) - H:]
    oy, ox = (H - len(im)) // 2 & ~7, max(0, (W - len(im[0])) // 2)
    px = [[None] * W for _ in range(H)]
    for y, r in enumerate(im):
        for x, c in enumerate(r[:W]):
            px[oy + y][ox + x] = c
    cells = {}
    for y in range(H):
        for x in range(W):
            if px[y][x]:
                h = cells.setdefault((x >> 4, y >> 4), {})
                h[px[y][x]] = h.get(px[y][x], 0) + 1
    best, given = None, COLOURS.get(m) if colours_ is None else colours_
    for start in [given] if given else starts:
        pals = [list(p) for p in start]
        last = None
        while True:
            side = {c: min((0, 1), key=lambda k: cost(h, [rgb(x) for x in pals[k]] + [(0, 0, 0)])) for c, h in cells.items()}
            total = 0
            for k in (0, 1):
                hist = {}
                for c, h in cells.items():
                    if side[c] == k:
                        for q, n in h.items():
                            hist[q] = hist.get(q, 0) + n
                if hist:
                    pals[k], e = (pals[k], cost(hist, [rgb(x) for x in pals[k]] + [(0, 0, 0)])) if given else best_palette(hist, pals[k])
                    total += e
            if last is not None and total >= last:
                break
            last = total
        if best is None or total < best[0]:
            best = total, side, [list(p) for p in pals]
    _, side, pals = best
    tiles, index, lay = [], {}, []
    MOST = 0x80 - 0x12
    for ty in range(12):
        for tx in range(14):
            pal = [(0, 0, 0)] + [rgb(k) for k in pals[side.get((tx >> 1, ty >> 1), 0)]]
            a = b = b""
            for y in range(8):
                v = [0 if c is None else min(range(4), key=lambda k: dist(c, pal[k])) for c in px[8 * ty + y][8 * tx:8 * tx + 8]]
                a += bytes([sum((q & 1) << 7 - i for i, q in enumerate(v))])
                b += bytes([sum((q >> 1) << 7 - i for i, q in enumerate(v))])
            t = a + b
            if not any(t):
                lay.append(0)
                continue
            if t not in index:
                index[t] = len(tiles)
                tiles.append(t)
            lay.append(0x12 + index[t])
    if len(tiles) > MOST:               # too many: the most alike become one
        from soc_art import merge
        points = lambda t: bytes((t[y] >> 7 - x & 1) + 2 * (t[8 + y] >> 7 - x & 1) for y in range(8) for x in range(8))
        same = merge(Counter({points(t): lay.count(0x12 + k) for k, t in enumerate(tiles)}), MOST)
        keep = [t for t in tiles if same[points(t)] == points(t)]
        at = {points(t): k for k, t in enumerate(keep)}
        lay = [0x12 + at[same[points(tiles[k - 0x12])]] if k else 0 for k in lay]
        tiles = keep
    return tiles, lay, [[side.get((x, y), 0) for x in range(7)] for y in range(6)], pals
