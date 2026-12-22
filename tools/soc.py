"""Soul of Chaos: the floors of Dawn of Souls as NES maps.

The walls and paths come out of the user's own GBA ROM; the caves are drawn with the NES's cave
tiles by the rules that its own caves follow, the places outdoors with the tiles of its world map.
Used by dos_data.py; nothing of the output is committed.
"""
import struct

G_MAPS = 0x21F274          # 32 bytes per map: layout, tileset, kind, names, warps
G_TILESETS = 0x21DC54      # 36 bytes: tiles of a square, pictures, palettes, attributes...
G_FLOORS = 0x217E08        # 12 bytes per map: group, number of entrances and of chest places, their lists
FLOORS = (120, 135, 136, 137, 138, 139)     # the entrance and the floors of Earthgift Shrine

# the NES's cave tiles (tileset 2)
VOID, WALL, LEFT, RIGHT, TOPLEFT, TOPRIGHT, DOOR, INSIDE, FLOOR = 0x38, 0x30, 0x32, 0x33, 0x34, 0x35, 0x36, 0x3A, 0x41
# tiles of our own, that look like the ones in LOOKS: next floor (stairs, gate), the crater of a room, out, and
# chests in a corridor and in a room
STAIRS, GATE, CRATER, OUT, CHEST, R_CHEST, SEALED = 0x60, 0x61, 0x62, 0x63, 0x64, 0x65, 0x6A
R_TOP, R_LEFT, R_FLOOR, R_RIGHT, R_BOTTOM, R_ROCK = (0, 1, 2), 3, 0x2E, 5, (6, 7, 8), 0x13


def lz(g, o):
    n = g[o + 1] | g[o + 2] << 8 | g[o + 3] << 16
    r, o = bytearray(), o + 4
    while len(r) < n:
        f, o = g[o], o + 1
        for b in range(8):
            if len(r) >= n:
                break
            if f << b & 0x80:
                d = ((g[o] & 15) << 8 | g[o + 1]) + 1
                for _ in range((g[o] >> 4) + 3):
                    r.append(r[-d])
                o += 2
            else:
                r.append(g[o])
                o += 1
    return bytes(r[:n])


class Map:
    """a map of the GBA: tiles t[y][x], and what each square is (attribute word)"""
    def __init__(s, g, m):
        lay, ts, s.kind = struct.unpack_from("<3I", g, G_MAPS + 32 * m)
        d = lz(g, lay & 0xFFFFFF)
        s.w, s.h = struct.unpack_from("<2H", d, 4)
        t = struct.unpack_from("<%dH" % (s.w * s.h), d, 8)
        s.t = [t[s.w * y:s.w * (y + 1)] for y in range(s.h)]
        a = struct.unpack_from("<I", g, G_TILESETS + 36 * ts + 16)[0] & 0xFFFFFF
        att = struct.unpack_from("<256H", g, a)
        s.a = [[att[x] for x in r] for r in s.t]

    def at(s, x, y):
        return s.a[y][x] if 0 <= x < s.w and 0 <= y < s.h else 0


def cave(m, ox, oy, size=64):
    """the corridors, walls, doors and rooms of m as an NES cave; (ox, oy) = where its corner goes"""
    F, ROOM, DOORS, ROCK = set(), set(), set(), set()
    for y in range(m.h):
        for x in range(m.w):
            a = m.at(x, y)
            if a == 3:
                F.add((x, y))
            elif a & 0xF00 == 0x100 and a >> 12 in (0, 0xF, 0xB):
                ROOM.add((x, y))
            elif a >> 12 == 0xB:
                DOORS.add((x, y))
    out = [[VOID] * size for _ in range(size)]

    def put(x, y, t):
        out[(y + oy) % size][(x + ox) % size] = t
    # rooms: each connected piece. Its upper row is the GBA's wall, the row below it the frame
    left, rooms = set(ROOM), []
    while left:
        todo, piece = [left.pop()], set()
        while todo:
            p = todo.pop()
            piece.add(p)
            for q in ((p[0] + 1, p[1]), (p[0] - 1, p[1]), (p[0], p[1] + 1), (p[0], p[1] - 1)):
                if q in left:
                    left.discard(q)
                    todo.append(q)
        xs, ys = [p[0] for p in piece], [p[1] for p in piece]
        low = max(y for y in ys if ys.count(y) > 2)                 # (the door hangs below)
        rooms.append((min(xs), min(ys) + 1, max(xs), low))
    inroom = lambda x, y: any(a <= x <= c and b - 1 <= y <= d for a, b, c, d in rooms)
    F = {p for p in F if not inroom(*p)}
    solid = {(x, d + 1) for a, b, c, d in rooms for x in range(a, c + 1)}      # the wall below a room
    for y in range(m.h):
        for x in range(m.w):
            if (x, y) in F:
                put(x, y, FLOOR)
                continue
            if inroom(x, y):
                continue
            f = lambda dx, dy: (x + dx, y + dy) in F
            if f(0, 1) or f(0, -1) or (x, y) in solid:
                put(x, y, WALL)
            elif f(1, 0) and not f(-1, 0):
                put(x, y, LEFT)
            elif f(-1, 0):
                put(x, y, RIGHT)
            elif f(1, 1):
                put(x, y, TOPLEFT)
            elif f(-1, 1):
                put(x, y, TOPRIGHT)
            elif f(1, -1) or f(-1, -1):
                put(x, y, WALL)
    for a, b, c, d in rooms:
        for y in range(b, d + 1):
            for x in range(a, c + 1):
                if y == b:
                    t = R_TOP[0 if x == a else 2 if x == c else 1]
                elif y == d:
                    t = R_BOTTOM[0 if x == a else 2 if x == c else 1]
                elif x in (a, c):
                    t = R_LEFT if x == a else R_RIGHT
                else:
                    t = R_FLOOR if m.at(x, y) & 3 or m.at(x, y) in (0x100, 0xB100) else R_ROCK
                put(x, y, t)
        for x in range(a, c + 1):                                   # the door, and the tile that closes the room
            if m.at(x, d + 1) & 0xFFF == 0x100:
                put(x, d + 1, DOOR)
                put(x, d + 2, INSIDE)
    return out, rooms, F


# ---- outdoors: the tiles of the NES's world map, and our own from $60 on
GRASS, SAND = 0x00, 0x45
WOODS, LAKE = ((3, 4, 5), (0x13, 0x14, 0x15), (0x23, 0x24, 0x25)), ((6, 7, 8), (0x16, 0x17, 0x18), (0x26, 0x27, 0x28))
PALM = 0x66                 # 4 tiles: upper left, upper right, lower left, lower right
WATER_IDS = set(range(0x74, 0x7D)) | {0x84, 0x85, 0x87, 0x88, 0x89, 0x8C, 0x99, 0xBA, 0xBC, 0xDD, 0xDF}


def edges(s, x, y, look):
    u, d, l, r = ((x, y - 1) in s, (x, y + 1) in s, (x - 1, y) in s, (x + 1, y) in s)
    return look[1 if u and d or not u and not d else 0 if d else 2][1 if l and r or not l and not r else 0 if r else 2]


def forest(m, ox, oy, size=64):
    grid = [[(x - ox, y - oy) for x in range(size)] for y in range(size)]
    inside = lambda p: 0 <= p[0] < m.w and 0 <= p[1] < m.h
    lake = {p for r in grid for p in r if inside(p) and m.t[p[1]][p[0]] in WATER_IDS and m.at(*p) & 3 != 3}
    path = {p for r in grid for p in r if inside(p) and m.at(*p) & 3 and p not in lake}
    wood = {p for r in grid for p in r if p not in lake and p not in path}
    near = lambda s: s | {(x + dx, y + dy) for x, y in s for dx in (-size, 0, size) for dy in (-size, 0, size)}
    wood_, lake_ = near(wood), near(lake)
    return [[edges(wood_, *p, WOODS) if p in wood else edges(lake_, *p, LAKE) if p in lake else GRASS for p in r] for r in grid]


def desert(m, size=64):
    """100 x 100 squares on the GBA: the empty sand between things is less, what stands together stays so.
    Returns the map and the function that says where a place of the GBA is now"""
    k = size / m.w
    trunk = [(x, y) for y in range(m.h) for x in range(m.w) if m.t[y][x] == 0x97]
    groups = []
    for p in trunk:
        near = [q for q in groups if any(abs(a - p[0]) <= 5 and abs(b - p[1]) <= 5 for a, b in q)]
        groups = [q for q in groups if q not in near] + [[p] + [r for q in near for r in q]]
    out = [[SAND] * size for _ in range(size)]
    lake = {(x, y) for x in range(39, 44) for y in range(19, 23)} - {(39, 22), (43, 22)}
    for x, y in lake:
        out[y][x] = edges(lake, x, y, LAKE)
    palms = [(36, 17), (57, 21)]
    for q in groups:
        cx, cy = sum(a for a, _ in q) / len(q), sum(b for _, b in q) / len(q)
        palms += [(round(cx * k + a - cx), round(cy * k + b - cy)) for a, b in q]
    for x, y in palms:
        for n in range(4):
            out[(y + (n >> 1)) % size][(x + (n & 1)) % size] = PALM + n
    free = lambda x, y: out[y % size][x % size] == SAND

    def place(x, y):
        x, y = round(x * k), round(y * k)
        for d in range(9):
            for dy in range(-d, d + 1):
                for dx in range(-d, d + 1):
                    if free(x + dx, y + dy) and free(x + dx, y + dy + 1):
                        return (x + dx) % size, (y + dy) % size
    return out, place


# ---- the tilesets: $400 bytes like the game has them in its memory at $0400 (properties, four corners,
# palettes), $30 colours; and the pictures of the one outdoors
P_FLOOR, P_BLOCK, P_CHEST, P_NEXT, P_BATTLE = (0, 0), (1, 0), (9, 0), (0x80, 0), (0x0A, 0x80)


def cave_set(prg):
    n, tsa, att = 2, [bytearray(prg[0x1000 + 512 * 2 + 128 * q:0x1080 + 512 * 2 + 128 * q]) for q in range(4)], bytearray(prg[0x500:0x580])
    prop, pal = bytearray(prg[0xA00:0xB00]), prg[0x2000 + 0x30 * 30:0x2030 + 0x30 * 30]
    for k, look, a, pr in ((STAIRS, 0x24, None, P_NEXT), (GATE, DOOR, None, P_NEXT), (CRATER, 0x0E, None, P_NEXT), (OUT, 0x18, None, P_NEXT),
                           (CHEST, 0x42, att[FLOOR], P_CHEST), (R_CHEST, 0x42, None, P_CHEST), (SEALED, WALL, None, P_BLOCK)):
        for q in range(4):
            tsa[q][k] = tsa[q][look]
        att[k] = att[look] if a is None else a
        prop[2 * k:2 * k + 2] = bytes(pr)
    return bytes(prop) + b"".join(map(bytes, tsa)) + bytes(att) + pal


def outdoor_set(prg, g, colours):
    """the world map's tiles that are used, stairs and a chest of the caves, a palm of the GBA"""
    ow, cave = prg[0x8000:0x9000], prg[0xD000:0xD800]
    chr_, index = [bytes(16)], {}

    def tile(b):
        if b not in index:
            index[b] = len(chr_)
            chr_.append(b)
        return index[b]
    tsa, att, prop = [bytearray(128) for _ in range(4)], bytearray(128), bytearray(P_BLOCK * 128)
    for k in [GRASS, SAND] + [x for l in (WOODS, LAKE) for r in l for x in r]:
        for q in range(4):
            c = prg[0x100 + 128 * q + k]
            tsa[q][k] = tile(ow[16 * c:16 * c + 16])
        att[k] = prg[0x300 + k]
    for k in (GRASS, SAND):
        prop[2 * k:2 * k + 2] = bytes(P_BATTLE)
    ground = prg[0x300 + (GRASS if colours == "forest" else SAND)]
    for k, look, pr in ((STAIRS, 0x24, P_NEXT), (CHEST, 0x42, P_CHEST)):
        for q in range(4):
            c = prg[0x1000 + 512 * 2 + 128 * q + look] & 0x7F
            tsa[q][k] = tile(cave[16 * c:16 * c + 16])
        att[k] = 0x00
        prop[2 * k:2 * k + 2] = bytes(pr)
    if colours == "desert":
        for n, tiles in enumerate(palm(g)):
            for q in range(4):
                tsa[q][PALM + n] = tile(tiles[q])
            att[PALM + n] = ground
            prop[2 * (PALM + n):2 * (PALM + n) + 2] = bytes(P_FLOOR if n < 2 else P_BLOCK)
    assert len(chr_) <= 128, len(chr_)
    if colours == "forest":
        bg = [0x0F, 0x23, 0x10, 0x30, 0x0F, 0x23, 0x27, 0x37, 0x0F, 0x23, 0x2C, 0x1C, 0x0F, 0x23, 0x14, 0x04]
    else:
        bg = [0x0F, 0x17, 0x27, 0x37, 0x0F, 0x1A, 0x27, 0x37, 0x0F, 0x37, 0x31, 0x21, 0x0F, 0x1A, 0x29, 0x19]
    sprites = prg[0x2000 + 0x30 * 30 + 16:0x2020 + 0x30 * 30]
    # (the palette numbers are kept for all four corners, as the game wants them)
    att = bytes((a & 3) * 0x55 for a in att)
    return bytes(prop) + b"".join(map(bytes, tsa)) + att + bytes(bg) + sprites + bytes(bg), b"".join(chr_).ljust(0x800, b"\0")


def palm(g):
    """the palm of the GBA's desert, 32 x 32 points, in the colours black, green, brown, sand"""
    p = [x & 0xFFFFFF for x in struct.unpack_from("<5I", g, G_TILESETS + 36 * 0x2B)]
    sq, pic = struct.unpack_from("<4096H", lz(g, p[0]), 12), lz(g, p[1])[8:]
    pal = struct.unpack_from("<128H", g, p[2] + 8)
    img = [[None] * 48 for _ in range(48)]
    for r, row in enumerate(((0x86, 0x87, 0x88), (0x96, 0x97, 0x98), (0xA6, 0xA7, 0xA8))):
        for c, k in enumerate(row):
            for layer in (0, 32):
                for q in range(4):
                    e = sq[(k & 15) * 2 + (q & 1) + layer + 64 * ((k >> 4) * 2 + (q >> 1))]
                    for y in range(8):
                        for x in range(8):
                            b = pic[32 * (e & 0x3FF) + 4 * (7 - y if e & 0x800 else y) + ((7 - x if e & 0x400 else x) >> 1)]
                            v = b >> 4 if (7 - x if e & 0x400 else x) & 1 else b & 15
                            if v:
                                img[16 * r + 8 * (q >> 1) + y][16 * c + 8 * (q & 1) + x] = pal[16 * (e >> 12 & 7) + v]

    def ink(c):
        r, gr, b = c & 31, c >> 5 & 31, c >> 10
        if r + gr + b > 66 or r > 20 and gr > 18 and b > 10:
            return 3
        if gr > r + 3:
            return 0 if gr < 11 else 1
        return 2 if r + gr + b > 26 else 0
    px = [[ink(c) if c is not None else 3 for c in r] for r in img]
    rows = [r for r in range(48) if any(v != 3 for v in px[r])]
    top, left = max(0, rows[-1] - 31), 8
    out = []
    for n in range(4):
        out.append([])
        for q in range(4):
            y0, x0 = top + 16 * (n >> 1) + 8 * (q >> 1), left + 16 * (n & 1) + 8 * (q & 1)
            b = [[px[min(47, y0 + y)][x0 + x] for x in range(8)] for y in range(8)]
            out[-1].append(bytes(sum((b[y][x] & 1) << 7 - x for x in range(8)) for y in range(8)) + bytes(sum((b[y][x] >> 1) << 7 - x for x in range(8)) for y in range(8)))
    return out


# ---- all of it
def rle(t):
    out, i = bytearray(), 0
    while i < len(t):
        j = i
        while j < len(t) and t[j] == t[i] and j - i < 256:
            j += 1
        out += bytes([t[i]]) if j - i == 1 else bytes([t[i] | 0x80, j - i & 0xFF])
        i = j
    return bytes(out) + b"\xFF"


NEXT, LEAVE, GOTO = 0, 1, 2
DWARF, SEAL, ORB = 0x08, 0x17, 0x1B                # objects of the NES with the right pictures


def shrine(g, prg):
    """the floors of Earthgift Shrine: dictionaries"""
    out = []
    for n in FLOORS:
        m = Map(g, n)
        ne, nc = g[G_FLOORS + 12 * n + 1], g[G_FLOORS + 12 * n + 2]
        pe, pc = (x & 0xFFFFFF for x in struct.unpack_from("<2I", g, G_FLOORS + 12 * n + 4))
        f = dict(n=n, set=0, starts=[], exits=[], chests=[], objects=[], seals=[])
        if n >= 135:
            f["starts"] = [tuple(v >> 4 for v in struct.unpack_from("<2H", g, pe + 12 * k + 4)) for k in range(ne)]
            f["chests"] = [tuple(g[pc + 4 * k:pc + 4 * k + 2]) for k in range(nc)]
        ox = oy = 0
        if n == 138:
            f["set"], ox, oy = 1, -2, 0
            t = forest(m, ox, oy)
            f["exits"] = [(8, 46, NEXT, 0, 0)]
        elif n == 139:
            f["set"] = 2
            t, place = desert(m)
            f["starts"], f["chests"] = [place(*p) for p in f["starts"]], [place(*p) for p in f["chests"]]
            f["exits"] = [(36, 20, NEXT, 0, 0)]
        else:
            ox, oy = 8, 5
            t, rooms, floor = cave(m, ox, oy)
            f["exits"] = {120: [(11, 5, NEXT, 0, 0), (11, 28, LEAVE, 0, 0)], 136: [(18, 6, NEXT, 0, 0)], 137: [(6, 7, NEXT, 0, 0)],
                          135: [(8, 6, GOTO, 16, 20), (24, 6, GOTO, 16, 20), (10, 29, GOTO, 16, 20), (22, 29, GOTO, 16, 20), (16, 18, LEAVE, 0, 0)]}[n]
            if n == 120:
                f["starts"] = [(11, 26)]
                f["objects"] = [(DWARF, 8, 10, 0), (SEAL, 11, 6, 0)]
                for y in range(29, m.h):
                    for x in range(m.w):
                        t[y + oy][x + ox] = WALL if y == 29 and 10 <= x <= 12 else VOID
            if n == 135:
                f["chests"] = [(25, 9)]
                f["objects"] = [(ORB, 22, 32, 0x80), (ORB, 10, 32, 0x80), (ORB, 24, 9, 0x80), (ORB, 8, 9, 0x80)]
                f["seals"] = [(22, 36), (10, 36), (24, 13), (8, 13)]
        mv = lambda x, y: ((x + ox) % 64, (y + oy) % 64)
        f["starts"] = [mv(*p) for p in f["starts"]]
        f["chests"] = [mv(*p) for p in f["chests"]]
        f["seals"] = [mv(*p) for p in f["seals"]]
        f["exits"] = [(*mv(x, y), a, *(mv(u, v) if a == GOTO else (0, 0))) for x, y, a, u, v in f["exits"]]
        f["objects"] = [(o, *mv(x, y), r) for o, x, y, r in f["objects"]]
        for x, y, a, _, _ in f["exits"]:
            t[y][x] = {120: GATE if a == NEXT else OUT, 135: CRATER}.get(n, STAIRS)
        f["tiles"] = t
        out.append(f)
    return out


def build(g, prg, put):
    floors = shrine(g, prg)
    a, b = outdoor_set(prg, g, "forest"), outdoor_set(prg, g, "desert")
    put("soc_sets.bin", cave_set(prg) + a[0] + b[0])
    put("soc_chr.bin", a[1] + b[1])
    inc = ["; the floors of Soul of Chaos (tools/soc.py)", "lut_SocFloors:"] + ["  .word SocFloor%d" % k for k in range(len(floors))]
    row = lambda *v: "  .byte " + ", ".join("$%02X" % x for x in v)
    maps = b""
    for k, f in enumerate(floors):
        inc += ["SocFloor%d:                     ; GBA map %d" % (k, f["n"]), "  .word soc_maps + %d" % len(maps), row(f["set"])]
        maps += rle([x for r in f["tiles"] for x in r])
        for name, rows in (("starts", f["starts"]), ("exits", f["exits"]), ("chests", f["chests"]), ("objects", f["objects"]), ("seals", f["seals"])):
            inc += [row(len(rows)) + "                       ; " + name] + [row(*r) for r in rows]
    put("soc_maps.bin", maps)
    put("soc_floors.inc", "\n".join(inc).encode() + b"\n")
    return floors
