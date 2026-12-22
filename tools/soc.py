"""Soul of Chaos: the floors of Dawn of Souls as NES maps.

The walls and paths come out of the user's own GBA ROM; the caves are drawn with the NES's cave
tiles by the rules that its own caves follow, the places outdoors with the tiles of its world map.
Used by dos_data.py; nothing of the output is committed.
"""
import hashlib
import inspect
import multiprocessing
import os
import pickle
import struct

G_MAPS = 0x21F274          # 32 bytes per map: layout, tileset, kind, names, warps
G_TILESETS = 0x21DC54      # 36 bytes: tiles of a square, pictures, palettes, attributes...
G_FLOORS = 0x217E08        # 12 bytes per map: group, number of entrances and of chest places, their lists
G_OBJECTS, G_WARPS = 0x1E4F40, 0x2160D0      # lists of what is on a map; warps: 8 bytes per map, 20 per warp
# the dungeons.  maps: the entrance, the floors with a fixed depth (fixed), then the others (pool of them; the last
# one of Hellfire Chasm is one of three worlds). chests: how many at each depth, out of the things there (0x2187F8...)
DUNGEONS = [
    # (things: pointers by depth to lists of (type, number, 0, 80) or (gil, 0, 0). last: the chest of the last floor)
    dict(name="Earthgift Shrine", maps=(120, 135, 136, 137, 138, 139), fixed={5: 135}, pool=4,
         chests=(2, 2, 3, 4, 1), things=0x21B3F4, last=0xFC, bosses=(128, 129, 130, 131)),
    dict(name="Hellfire Chasm", maps=(121, 140, 141, 142, 143, 144, 145, 146, 147, 148, 149, 210, 211), fixed={5: 140, 10: 141},
         pool=8, chests=(2, 2, 3, 3, 0, 3, 4, 4, 5, 1), things=0x21B410, last=0xFD, bosses=(132, 134, 135, 136, 133)),
]

# the NES's cave tiles (tileset 2)
VOID, WALL, LEFT, RIGHT, TOPLEFT, TOPRIGHT, DOOR, INSIDE, FLOOR = 0x38, 0x30, 0x32, 0x33, 0x34, 0x35, 0x36, 0x3A, 0x41
# tiles of our own, that look like the ones in LOOKS: next floor (stairs, gate), the crater of a room, out, and
# chests in a corridor and in a room
STAIRS, GATE, CRATER, OUT, CHEST, R_CHEST, SEALED = 0x60, 0x61, 0x62, 0x63, 0x64, 0x65, 0x6A
LAVA, DEEP, R_STAIRS = 0x3D, 0x6B, 0x6C      # lava one can walk over (it hurts), and that one cannot; stairs in a room
DEEP_PAL = 45               # (a map of the base game with blue walls)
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
        att = struct.unpack_from("<512H", g, a)         # (the worlds have 512 squares)
        s.a = [[att[x] for x in r] for r in s.t]

    def at(s, x, y):
        return s.a[y][x] if 0 <= x < s.w and 0 <= y < s.h else 0


def cave(m, ox, oy, size=64):
    """the corridors, walls, doors and rooms of m as an NES cave; (ox, oy) = where its corner goes"""
    F, ROOM, HOT, SEA = set(), set(), set(), set()
    for y in range(m.h):
        for x in range(m.w):
            a = m.at(x, y)
            if a in (3, 0x13):
                F.add((x, y))
                if a == 0x13:
                    HOT.add((x, y))
            elif a == 0x3000:
                SEA.add((x, y))
            elif a & 0xF00 == 0x100 and a >> 12 in (0, 0xF, 0xB):
                ROOM.add((x, y))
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
        low = max((y for y in set(ys) if ys.count(y) > 4), default=None)        # (the doors hang below)
        if low is None:                                             # not a room: a chest or so in a corridor
            F |= piece
            continue
        rooms.append((min(xs), min(ys) + 1, max(xs), low))
    inroom = lambda x, y: any(a <= x <= c and b - 1 <= y <= d for a, b, c, d in rooms)
    F = {p for p in F if not inroom(*p)}
    solid = {(x, d + 1) for a, b, c, d in rooms for x in range(a, c + 1)}      # the wall below a room
    for y in range(m.h):
        for x in range(m.w):
            if (x, y) in F:
                put(x, y, LAVA if (x, y) in HOT else FLOOR)
                continue
            if (x, y) in SEA:
                put(x, y, DEEP)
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


def cave_set(prg, pal_map=30):
    n, tsa, att = 2, [bytearray(prg[0x1000 + 512 * 2 + 128 * q:0x1080 + 512 * 2 + 128 * q]) for q in range(4)], bytearray(prg[0x500:0x580])
    prop, pal = bytearray(prg[0xA00:0xB00]), bytearray(prg[0x2000 + 0x30 * pal_map:0x2030 + 0x30 * pal_map])
    pal[16:32] = prg[0x2010 + 0x30 * 30:0x2020 + 0x30 * 30]      # (where nobody is there are no colours for people)
    for k, look, a, pr in ((STAIRS, 0x24, None, P_NEXT), (GATE, DOOR, None, P_NEXT), (CRATER, 0x0E, None, P_NEXT), (OUT, 0x18, None, P_NEXT),
                           (CHEST, 0x42, att[FLOOR], P_CHEST), (R_CHEST, 0x42, None, P_CHEST), (SEALED, WALL, None, P_BLOCK), (R_STAIRS, 0x18, None, P_NEXT),
                           (DEEP, LAVA, None, P_BLOCK)):
        for q in range(4):
            tsa[q][k] = tsa[q][look]
        att[k] = att[look] if a is None else a
        prop[2 * k:2 * k + 2] = bytes(pr)
    return bytes(prop) + b"".join(map(bytes, tsa)) + bytes(att) + bytes(pal)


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
    att[GRASS] = 0                      # (the same colour in all palettes; the last one is the text box's)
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


# ---- maps that are larger than 64 x 64
def parts(K, same):
    """how many connected pieces the squares with same(k) make"""
    h, w = len(K), len(K[0])
    seen, n = [[False] * w for _ in range(h)], 0
    for y in range(h):
        for x in range(w):
            if seen[y][x] or not same(K[y][x]):
                continue
            n += 1
            todo = [(x, y)]
            seen[y][x] = True
            while todo:
                a, b = todo.pop()
                for c, d in ((a + 1, b), (a - 1, b), (a, b + 1), (a, b - 1)):
                    if 0 <= c < w and 0 <= d < h and not seen[d][c] and same(K[d][c]):
                        seen[d][c] = True
                        todo.append((c, d))
    return n


def thin(K, T, points, n, ways, narrow=False):
    """takes n columns out of T (rows of anything; K = what kind each square is), a winding line of squares at a
    time, where things are only longer than they need to be. No path opens or closes: what one can walk on (the
    first of ways), what one cannot, and each other of the ways stay in as many pieces. No point is lost.
    narrow: a corridor of two squares or less keeps its width.  Returns K, T, and the points where they are now"""
    count = lambda A: [parts(A, w) for w in ways] + [parts(A, lambda k: not ways[0](k))]
    pieces = count(K)
    points, bad = list(points), {}
    while n:
        h, w = len(K), len(K[0])
        keep = {(x + d, y + e) for x, y in points for d in (-1, 0, 1) for e in (-1, 0, 1)}
        best = [[0] * w for _ in range(h)]
        for y in range(h):
            r = K[y]
            for x in range(w):
                c = 0 if x and r[x - 1] == r[x] or x + 1 < w and r[x + 1] == r[x] else 60
                if x and x + 1 < w and r[x - 1] == r[x] == r[x + 1]:
                    c -= 1
                if narrow and ways[0](r[x]):
                    side = [0 <= x + q < w and ways[0](r[x + q]) for q in (-2, -1, 1, 2)]
                    if not (side[1] and side[2] or side[0] and side[1] or side[2] and side[3]):
                        c += 400
                c += 1 + (100000 if (x, y) in keep else 0) + bad.get((x, y), 0)
                if y:
                    c += min(best[y - 1][x], *(best[y - 1][q] + 2 for q in (x - 1, x + 1) if 0 <= q < w))
                best[y][x] = c
        x = min(range(w), key=lambda q: best[-1][q])
        assert best[-1][x] < 100000, "no line left"
        line = [x]
        for y in range(h - 1, 0, -1):
            x = min((q for q in (x, x - 1, x + 1) if 0 <= q < w), key=lambda q: best[y - 1][q] + (2 if q != x else 0))
            line.append(x)
        line.reverse()
        new = [r[:x] + r[x + 1:] for r, x in zip(K, line)]
        if count(new) != pieces:
            for y, x in enumerate(line):
                bad[x, y] = bad.get((x, y), 0) + 8          # another way, then
            continue
        K, T = new, [r[:x] + r[x + 1:] for r, x in zip(T, line)]
        points = [(x - 1 if x > line[y] else x, y) for x, y in points]
        bad = {}
        n -= 1
    return K, T, points


def fit(kind, T, points, ways, size=64, edge=2, narrow=False):
    """T (and the points) cut to what is there, then thinned to size x size"""
    K = [[kind(v) for v in r] for r in T]
    fill = K[0][0]
    ys = [y for y, r in enumerate(K) if any(k != fill for k in r)]
    xs = [x for x in range(len(K[0])) if any(r[x] != fill for r in K)]
    x0, x1, y0, y1 = max(0, xs[0] - edge), xs[-1] + edge + 1, max(0, ys[0] - edge), ys[-1] + edge + 1
    K, T = [r[x0:x1] for r in K[y0:y1]], [list(r[x0:x1]) for r in T[y0:y1]]
    points = [(x - x0, y - y0) for x, y in points]
    turn = lambda A: [list(r) for r in zip(*A)]
    if len(K[0]) > size:
        K, T, points = thin(K, T, points, len(K[0]) - size, ways, narrow)
    if len(K) > size:
        a, b, c = thin(turn(K), turn(T), [(y, x) for x, y in points], len(K) - size, ways, narrow)
        K, T, points = turn(a), turn(b), [(y, x) for x, y in c]
    return K, T, points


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


# ---- the worlds: three floors that look like the map of the game, with a ship and an airship
KINDS = {"grass": 0x00, "sea": 0x17, "river": 0x44, "sand": 0x45, "marsh": 0x55, "wood": 0x14, "rock": 0x21, "dock": 0x78}
W_KIND = {k: n for n, k in enumerate(("grass", "sand", "marsh", "wood", "river", "sea", "rock", "dock", "other"))}
FOOT = ("grass", "sand", "marsh", "wood", "dock")
WORLDS = (149, 210, 211)


def nes_world(prg):
    b, rows = prg[0x4000:0x8000], []
    for y in range(256):
        o, r = struct.unpack_from("<H", b, 2 * y)[0] - 0x8000, bytearray()
        while len(r) < 256 and b[o] != 0xFF:
            n = 1
            if b[o] & 0x80:
                n = b[o + 1] or 256
            r += bytes([b[o] & 0x7F]) * n
            o += 2 if b[o] & 0x80 else 1
        rows.append(bytes(r[:256]))
    return rows


def world_kinds(g, prg):
    """what each square of the GBA's world map is: its world lies 7 squares up and left of the NES's"""
    nes, w, seen = nes_world(prg), Map(g, 0), {}
    for y in range(w.h):
        for x in range(w.w):
            c = seen.setdefault(w.t[y][x], {})
            k = nes[(y + 7) & 255][(x + 7) & 255]
            c[k] = c.get(k, 0) + 1
    exact = {k: n for n, ks in (("sea", (0x07, 0x16, 0x17, 0x18, 0x27)), ("river", (0x40, 0x41, 0x44, 0x50, 0x51)), ("sand", (0x42, 0x43, 0x45, 0x52, 0x53)),
                                ("marsh", (0x55, 0x62, 0x63, 0x72, 0x73)), ("wood", (3, 4, 5, 0x13, 0x14, 0x15, 0x23, 0x24, 0x25)), ("dock", (0x78,))) for k in ks}

    def kind(k):
        p = prg[2 * k]                  # may not enter: 1 on foot, 2 by canoe, 4 by ship
        return exact.get(k) or ("grass" if not p & 1 else "river" if not p & 2 else "sea" if not p & 4 else "rock")
    return {t: kind(max(c, key=c.get)) for t, c in seen.items()}


def world(a):
    """map n as 64 x 64 squares of these kinds; its points (start, exit, Thule, oasis, chests) where they are now, and
    the docks"""
    g, prg, n = a
    pe, pc = (x & 0xFFFFFF for x in struct.unpack_from("<2I", g, G_FLOORS + 12 * n + 4))
    ev = events(g, n)
    points = [tuple(v >> 4 for v in struct.unpack_from("<2H", g, pe + 4))] + [(e[2], e[3]) for e in ev if e[0] == 1 and e[1] == 0xF9E]
    points += [(e[2], e[3]) for e in ev if e[0] == 2] + [tuple(g[pc + 4 * k:pc + 4 * k + 2]) for k in range(g[G_FLOORS + 12 * n + 2])]
    m = Map(g, n)
    know = world_kinds(g, prg)
    T = [[know.get(v, "grass") for v in r] for r in m.t]
    for y in range(m.h):
        for x in range(m.w):                # (a town, a tower: one can walk there, so it is no rock)
            if T[y][x] == "rock" and m.a[y][x] < 0xF000:
                T[y][x] = {0xC: "marsh", 0xD: "marsh", 0xE: "sand", 6: "wood"}.get(m.a[y][x], "grass")
    docks = [(x, y) for y in range(m.h) for x in range(m.w) if T[y][x] == "dock" and (not x or T[y][x - 1] != "dock")]
    T = [["grass" if v == "dock" else v for v in r] for r in T]
    ways = (lambda k: k in FOOT, lambda k: k == "sea", lambda k: k in FOOT or k == "river")
    K, _, pts = fit(lambda k: k, T, points + docks, ways)
    h, w = len(K), len(K[0])
    K = [r + ["sea"] * (64 - w) for r in K] + [["sea"] * 64] * (64 - h)
    return K, pts[:len(points)], pts[len(points):]


def worlds(g, prg, where):
    """the three worlds.  They take half a minute, so they are kept until the code for them changes"""
    code = "".join(inspect.getsource(f) for f in (lz, Map, parts, thin, fit, nes_world, world_kinds, world))
    key = hashlib.sha1(code.encode() + hashlib.sha1(g).digest() + hashlib.sha1(prg).digest()).hexdigest()
    name = os.path.join(where, "soc_worlds.pkl")
    if os.path.exists(name):
        k, r = pickle.load(open(name, "rb"))
        if k == key:
            return r
    with multiprocessing.get_context("fork").Pool(3) as p:
        r = dict(zip(WORLDS, p.map(world, [(g, prg, n) for n in WORLDS])))
    pickle.dump((key, r), open(name, "wb"))
    return r


def world_tiles(K):
    """the NES's tiles for the kinds"""
    who = {k: {(x + a, y + b) for y in range(64) for x in range(64) if K[y][x] == k for a in (-64, 0, 64) for b in (-64, 0, 64)} for k in KINDS}
    rock = ((0x10, 0x11, 0x12), (0x20, 0x21, 0x22), (0x30, 0x31, 0x33))
    corner = {"river": (0x40, 0x41, 0x50, 0x51), "sand": (0x42, 0x43, 0x52, 0x53), "marsh": (0x62, 0x63, 0x72, 0x73)}
    out = [[KINDS[k] for k in r] for r in K]
    for y in range(64):
        for x in range(64):
            k = K[y][x]
            if k in ("wood", "sea", "rock"):
                out[y][x] = edges(who[k], x, y, {"wood": WOODS, "sea": LAKE, "rock": rock}[k])
            elif k in corner:
                s = who[k] | who["sea"] if k == "river" else who[k]
                u, d, l, r = (x, y - 1) in s, (x, y + 1) in s, (x - 1, y) in s, (x + 1, y) in s
                for q, (a, b) in enumerate(((u, l), (u, r), (d, l), (d, r))):
                    if not a and not b and (d if q < 2 else u) and (r if q in (0, 2) else l):
                        out[y][x] = corner[k][q]
    return out


def world_set(prg, tiles):
    """the tileset for them.  Returns the set, its pictures, the new numbers of the tiles, and the kinds by new number"""
    ow, cave = prg[0x8000:0x9000], prg[0xD000:0xD800]
    chr_, index = [bytes(16)], {}

    def tile(b):
        if b not in index:
            index[b] = len(chr_)
            chr_.append(b)
        return index[b]
    tsa, att, prop = [bytearray(128) for _ in range(4)], bytearray(128), bytearray(P_BLOCK * 128)
    new, free = {}, [k for k in range(128) if not STAIRS <= k <= R_STAIRS]
    kinds = bytearray([W_KIND["other"]] * 128)
    for k in sorted({k for f in tiles for r in f for k in r}):
        new[k] = n = free.pop(0)
        for q in range(4):
            c = prg[0x100 + 128 * q + k]
            tsa[q][n] = tile(ow[16 * c:16 * c + 16])
        att[n] = (prg[0x300 + k] & 3) * 0x55 if k != GRASS else 0      # (one green in all four; the last palette is the text box's)
        kind = next(a for a, ks in (("sea", {x for r in LAKE for x in r}), ("wood", {x for r in WOODS for x in r}), ("grass", {0}), ("dock", {0x78}),
                                    ("river", {0x40, 0x41, 0x44, 0x50, 0x51}), ("sand", {0x42, 0x43, 0x45, 0x52, 0x53}),
                                    ("marsh", {0x55, 0x62, 0x63, 0x72, 0x73}), ("rock", set(range(128)))) if k in ks)
        kinds[n] = W_KIND[kind] | (0x80 if kind in FOOT and not prg[2 * k] & 8 else 0)     # (an airship can land)
        if kind != "rock":              # (whether one may go there is up to U_SocTravel)
            prop[2 * n:2 * n + 2] = bytes(P_FLOOR if kind == "dock" else P_BATTLE)
    for n, k, pr in ((STAIRS, 0x2F, P_NEXT), (CHEST, None, P_CHEST)):
        for q in range(4):
            if k is None:
                c = prg[0x1000 + 512 * 2 + 128 * q + 0x42] & 0x7F
                tsa[q][n] = tile(cave[16 * c:16 * c + 16])
            else:
                c = prg[0x100 + 128 * q + k]
                tsa[q][n] = tile(ow[16 * c:16 * c + 16])
        att[n] = (prg[0x300 + (k or 0x21)] & 3) * 0x55
        prop[2 * n:2 * n + 2] = bytes(pr)
    assert len(chr_) <= 128, len(chr_)
    return bytes(prop) + b"".join(map(bytes, tsa)) + bytes(att) + prg[0x380:0x3A0] + prg[0x380:0x390], b"".join(chr_).ljust(0x800, b"\0"), new, kinds


def things(g, gear):
    """what the chests hold: 5 things for each depth, (item, FF) or gil"""
    out = b""
    for d in DUNGEONS:
        for k, n in enumerate(d["chests"]):
            o, row = struct.unpack_from("<I", g, d["things"] + 4 * k)[0] & 0xFFFFFF, []
            if k == len(d["chests"]) - 1:
                o, n = 0x217FB4 + 4 * d["last"], 1
            elif n:
                n = 4 if d is DUNGEONS[0] else 5
            for i in range(n):
                a, b, _, c = g[o + 4 * i:o + 4 * i + 4]
                row.append(bytes([gear(a, b), 0xFF]) if c == 0x80 else bytes([a, b]))
            out += b"".join(row).ljust(10, b"\xFF")
    return out


# the monsters of a floor: 8 formations for each depth, where they are in the GBA's ROM (code 0x5B85C)
GROUP3, GROUP9, FOREST, SANDS, RUINS, LAST, ONLAND, ONWATER = 0x217CF4, 0x217DB4, 0x217C54, 0x217F34, 0x217C04, 0x217DF4, 0x217CD4, 0x217CE4
ENCOUNTERS = {120: GROUP3, 135: LAST, 136: GROUP3, 137: GROUP3, 138: FOREST, 139: SANDS, 121: GROUP3, 140: GROUP9, 141: GROUP9, 142: GROUP3,
              143: GROUP3, 144: RUINS, 145: GROUP9, 146: GROUP9, 147: GROUP9, 148: GROUP9}


def encounters(g):
    """for each dungeon its rows of 8 formations; for each floor (of all) the row for depth 1 (a world: land, water)"""
    rows, first = [], []
    for d in DUNGEONS:
        rows.append([])
        for m in d["maps"]:
            at = [(ONLAND, 0), (ONWATER, 0)] if m in WORLDS else [(ENCOUNTERS[m], k) for k in range(len(d["chests"]))]
            new = [struct.unpack_from("<8H", g, a + 16 * k) for a, k in at]
            where = next((i for i in range(len(rows[-1])) if rows[-1][i:i + len(new)] == new), None)
            if where is None:
                where = len(rows[-1])
                rows[-1] += new
            first.append(where + sum(map(len, rows[:-1])))
    return rows, first


NEXT, LEAVE, GOTO = 0, 1, 2
# objects of the NES with the right pictures, by the numbers of the GBA's pictures
DWARF, SEAL, ORB, ELF, BAT, SAILOR = 0x08, 0x17, 0x1B, 0x44, 0x57, 0x28
PEOPLE = {0x01: 0x22, 0x03: 0xBA, 0x0D: 0x43, 0x14: 0x33, 0x17: 0xBB, 0x18: 0x24, 0x25: BAT, 0x45: SAILOR}
STAY, ROOM_ = 0x40, 0x80
SETS = ("cave", "forest", "desert", "volcano", "deep", "world")
CHASM_MSG = (0x35B, 0x35E, 0x357, 0x359, 0x35A, 0x35C, 0x35F, 0x367, 0x366, 0x36A, 0x36B, 0x368, 0x36E, 0x36F, 0x361, 0x360,
             0x362, 0x369, 0x371, 0x370, 0x365, 0x36C, 0x363, 0x36D, 0x372, 0x375, 0x358, 0x373, 0x364, 0x35D, 0x374, 0x376)


def events(g, m):
    w = struct.unpack_from("<900H", g, struct.unpack_from("<I", g, G_OBJECTS + 4 * m)[0] & 0xFFFFFF)
    out, i = [], 5
    while w[i] != 0xFFFF:
        n = {2: 8}.get(w[i], 4)
        out.append(w[i:i + n])
        i += n
    return out


def floors(g, prg, small):
    """all floors, as dictionaries.  objects: number, place, flags, text"""
    out = []
    for n in [m for d in DUNGEONS for m in d["maps"]]:
        m = Map(g, n)
        ne, nc = g[G_FLOORS + 12 * n + 1], g[G_FLOORS + 12 * n + 2]
        pe, pc = (x & 0xFFFFFF for x in struct.unpack_from("<2I", g, G_FLOORS + 12 * n + 4))
        f = dict(n=n, set="cave", starts=[], exits=[], chests=[], objects=[], seals=[], more=[], boss=0)
        ev = events(g, n)
        if n >= 135:
            f["starts"] = [tuple(v >> 4 for v in struct.unpack_from("<2H", g, pe + 12 * k + 4)) for k in range(ne)]
            f["chests"] = [tuple(g[pc + 4 * k:pc + 4 * k + 2]) for k in range(nc)]
        f["exits"] = [(e[2], e[3], NEXT, 0, 0) for e in ev if e[0] == 1 and e[1] == 0xF9E]
        ox = oy = 0
        stairs = STAIRS
        if n == 138:
            f["set"], ox, oy = "forest", -2, 0
            t = forest(m, ox, oy)
        elif n == 139:
            f["set"] = "desert"
            t, place = desert(m)
            f["starts"], f["chests"] = [place(*p) for p in f["starts"]], [place(*p) for p in f["chests"]]
        elif n in WORLDS:
            f["set"] = "world"
            thule, oasis = ((e[2], e[3]) for e in ev if e[0] == 2)
            K, pts, docks = small[n]
            wood = lambda x, y: K[y % 64][x % 64] == "wood"
            K = [["grass" if wood(x, y) and not any(wood(x + a, y + b) for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))) else K[y][x]
                  for x in range(64)] for y in range(64)]           # (a tree alone does not look like one)
            for x, y in docks:
                assert K[y + 1][x] == "sea", (n, x, y)
                K[y][x] = "dock"
            f["starts"], f["exits"], thule, oasis, f["chests"] = pts[:1], [(*pts[1], NEXT, 0, 0)], pts[2], pts[3], pts[4:]
            step = lambda p: [((p[0] + a) % 64, (p[1] + b) % 64) for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))]
            kind = lambda p: K[p[1]][p[0]]
            sea, todo = set(), [(docks[0][0], docks[0][1] + 1)]
            while todo:                                 # the open sea: where the docks are
                p = todo.pop()
                if kind(p) == "sea" and p not in sea:
                    sea.add(p)
                    todo += step(p)
            seen, todo, ship = {f["starts"][0]}, [f["starts"][0]], None
            while ship is None:                         # the ship: the first place of it that one comes to
                p = todo.pop(0)
                for q in step(p):
                    if q in sea:
                        ship = ship or q
                    elif q not in seen and (kind(q) in FOOT or kind(q) == "river"):
                        seen.add(q)
                        todo.append(q)
            f["kinds"], f["more"] = K, [ship, oasis]
            f["objects"] = [(SAILOR, *thule, STAY, "HELL_THULE")]
            t = world_tiles(K)
        else:
            ox, oy = (8, 5) if n < 142 and n != 121 else (0, 0)
            f["set"] = "cave" if n < 140 and n != 121 else "deep" if n in (142, 143) else "volcano"
            void = {}
            for y in range(m.h):
                for x in range(m.w):
                    if not m.a[y][x]:
                        void[m.t[y][x]] = void.get(m.t[y][x], 0) + 1
            void = max(void, key=void.get)
            # (the outside has the attribute 0; stairs, and the rubble of the ruins, have it too)
            m.a = [[3 if not a and v != void else a for a, v in zip(r, q)] for r, q in zip(m.a, m.t)]
            if m.w > 60 or m.h > 60:
                pts = f["starts"] + [f["exits"][0][:2]] + f["chests"]
                open_ = lambda a: a & 3 == 3 or a == 0x100
                m.a, _, pts = fit(lambda a: a, m.a, pts, (open_,), narrow=True)
                m.w, m.h = len(m.a[0]), len(m.a)
                k = len(f["starts"])
                f["starts"], f["exits"], f["chests"] = pts[:k], [(*pts[k], NEXT, 0, 0)], pts[k + 1:]
            t, rooms, floor = cave(m, ox, oy)
            f["rooms"] = rooms
            if n == 120:
                f["exits"] = [(11, 5, NEXT, 0, 0), (11, 28, LEAVE, 0, 0)]
                f["starts"] = [(11, 26)]
                f["objects"] = [(DWARF, 8, 10, STAY, "SHRINE_SHUT"), (SEAL, 11, 6, STAY, "SHRINE_SEAL")]
                for y in range(29, m.h):
                    for x in range(m.w):
                        t[y + oy][x + ox] = WALL if y == 29 and 10 <= x <= 12 else VOID
            elif n == 121:
                ox, oy = 0, 0
                f["exits"] = [(11, 5, NEXT, 0, 0), (11, 30, LEAVE, 0, 0)]
                f["starts"] = [(11, 28)]
                f["objects"] = [(ELF, 9, 10, STAY, "HELL_SHUT"), (SEAL, 11, 6, STAY, "HELL_SEAL")]
                for y in range(31, m.h):
                    for x in range(m.w):
                        t[y][x] = WALL if y == 31 and 10 <= x <= 12 else VOID
            elif n == 135:
                f["exits"] = [(8, 6, GOTO, 16, 20), (24, 6, GOTO, 16, 20), (10, 29, GOTO, 16, 20), (22, 29, GOTO, 16, 20), (16, 18, LEAVE, 0, 0)]
                f["chests"] = [(25, 9)]
                f["objects"] = [(ORB, x, y, STAY | ROOM_, "SHRINE_BOSS%d" % (k + 1)) for k, (x, y) in enumerate(((22, 32), (10, 32), (24, 9), (8, 9)))]
                f["seals"] = [(22, 36), (10, 36), (24, 13), (8, 13)]
            elif n == 140:
                f["exits"] = [(14, 8, GOTO, 27, 40), (14, 31, GOTO, 27, 40), (27, 30, LEAVE, 0, 0), (26, 35, NEXT, 0, 0)]
                f["objects"] = [(ORB, 14, 10, STAY | ROOM_, "HELL_BOSS1"), (ORB, 14, 33, STAY | ROOM_, "HELL_BOSS2")]
                f["seals"], f["boss"] = [(14, 16), (14, 39)], 0
            elif n == 141:
                f["exits"] = [(40, 17, GOTO, 43, 11), (14, 17, GOTO, 43, 11), (41, 6, LEAVE, 0, 0)]
                f["chests"] = [(15, 19)]
                f["objects"] = [(ORB, 40, 19, STAY | ROOM_, "HELL_BOSS3"), (ORB, 14, 19, STAY | ROOM_, "HELL_BOSS4")]
                f["seals"], f["boss"] = [(40, 25), (14, 25)], 2
            elif n == 144:
                f["objects"] = None                     # (their places follow below)
            elif n == 142:
                f["objects"] = None
        if f["objects"] is None:                        # the many: the same squares of floor, as far as they still are there
            free = [(x, y) for y in range(m.h) for x in range(m.w) if m.at(x, y) == 3 and all(m.at(x + a, y + b) & 3 == 3 for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)))]
            who = [e for e in ev if e[0] == 2]
            xs, ys = [e[2] for e in who], [e[3] for e in who]
            taken, f["objects"] = set(f["starts"] + f["chests"] + [f["exits"][0][:2]]), []
            for k, e in enumerate(who):
                x = (e[2] - min(xs)) * (m.w - 8) / (max(xs) - min(xs)) + 4
                y = (e[3] - min(ys)) * (m.h - 8) / (max(ys) - min(ys)) + 4
                p = min((q for q in free if q not in taken and all(abs(q[0] - a) + abs(q[1] - b) > 2 for a, b in f["starts"] + [f["exits"][0][:2]])),
                        key=lambda q: (q[0] - x) ** 2 + (q[1] - y) ** 2)
                taken.add(p)
                f["objects"].append((PEOPLE[e[4]], *p, 0, "HELL_BAT" if e[4] == 0x25 else "HELL_FOLK%d" % (k + 1)))
        mv = lambda x, y: ((x + ox) % 64, (y + oy) % 64)
        f["starts"] = [mv(*p) for p in f["starts"]]
        f["chests"] = [mv(*p) for p in f["chests"]]
        f["seals"] = [mv(*p) for p in f["seals"]]
        f["exits"] = [(*mv(x, y), a, *(mv(u, v) if a == GOTO else (0, 0))) for x, y, a, u, v in f["exits"]]
        f["objects"] = [(o, *mv(x, y), r, s) for o, x, y, r, s in f["objects"]]
        for x, y, a, _, _ in f["exits"]:
            if n in (120, 121):
                t[y][x] = GATE if a == NEXT else OUT
            elif n in (135, 140, 141):
                t[y][x] = CRATER if a != NEXT else R_STAIRS
            else:
                t[y][x] = STAIRS
        f["tiles"] = t
        out.append(f)
    return out


def ways(f, prop):
    """can one walk from every start to every exit and chest?  (the worlds: test/t_soul.py)"""
    T = f["tiles"]
    ok = lambda p: not (prop[2 * T[p[1]][p[0]]] & 1 and prop[2 * T[p[1]][p[0]]] & 0x1E != 2)
    step = lambda p: [((p[0] + a) % 64, (p[1] + b) % 64) for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))]
    for s in f["starts"]:
        seen, todo = {s}, [s]
        while todo:
            for q in step(todo.pop()):
                if q not in seen and q not in f["chests"] and ok(q):
                    seen.add(q)
                    todo.append(q)
        inside = {e[3:5] for e in f["exits"] if e[2] == GOTO}
        for e in f["exits"]:
            assert e[:2] in seen or inside, "floor %d: no way from %s to %s" % (f["n"], s, e)
        for c in f["chests"]:
            assert any(q in seen for q in step(c)), "floor %d: no way from %s to the chest at %s" % (f["n"], s, c)


def build(g, prg, put, where):
    fl = floors(g, prg, worlds(g, prg, where))
    for f in fl:
        if f["set"] != "world":
            ways(f, {"cave": cave_set(prg), "forest": outdoor_set(prg, g, "forest")[0], "desert": outdoor_set(prg, g, "desert")[0]}.get(f["set"], cave_set(prg)))
    seas = [f for f in fl if f["set"] == "world"]
    ws, wc, new, kinds = world_set(prg, [f["tiles"] for f in seas])
    for f in seas:
        f["tiles"] = [[new.get(k, k) if k not in (STAIRS,) or (x, y) != f["exits"][0][:2] else k for x, k in enumerate(r)] for y, r in enumerate(f["tiles"])]
    a, b = outdoor_set(prg, g, "forest"), outdoor_set(prg, g, "desert")
    put("soc_sets.bin", cave_set(prg) + a[0] + b[0] + cave_set(prg, 33) + cave_set(prg, DEEP_PAL) + ws)
    put("soc_chr.bin", a[1] + b[1] + wc)
    put("soc_kinds.bin", kinds)
    inc = ["; the floors of Soul of Chaos (tools/soc.py)", "lut_SocFloors:"] + ["  .word SocFloor%d" % k for k in range(len(fl))]
    row = lambda *v: "  .byte " + ", ".join(x if isinstance(x, str) else "$%02X" % x for x in v)
    maps = [bytearray()]
    for k, f in enumerate(fl):
        p = rle([x for r in f["tiles"] for x in r])
        if len(maps[-1]) + len(p) > 0x3F00:
            maps.append(bytearray())
        inc += ["SocFloor%d:                     ; GBA map %d" % (k, f["n"]), "  .word $8000 + %d" % len(maps[-1]),
                row(0x19 + len(maps) - 1, SETS.index(f["set"]), f["boss"])]
        maps[-1] += p
        for name in ("starts", "exits", "chests", "objects", "seals", "more"):
            inc += [row(len(f[name])) + "                       ; " + name] + [row(*("DLGX_" + x if isinstance(x, str) else x for x in r)) for r in f[name]]
    assert len(maps) <= 2
    for k in range(2):
        put("soc_maps%d.bin" % k, maps[k] if k < len(maps) else b"\xFF")
    # the dungeons
    first, things, cols = 0, bytearray(), {}
    for d in DUNGEONS:
        depth = max(d["fixed"])
        q = [0] * 16
        for k, (at, m) in enumerate(sorted(d["fixed"].items())):
            q[at - 1] = first + 1 + k
        for name, v in (("First", first), ("Pool", first + 1 + len(d["fixed"])), ("PoolN", d["pool"]), ("Depth", depth), ("Row", len(things) // 5)):
            cols.setdefault(name, []).append(v)
        first += len(d["maps"])
        d["row"] = len(things) // 5
        for k in range(depth):
            things += bytes([q[k], d["chests"][k], 0, 0, 0])
    for name, v in cols.items():
        inc += ["lut_Dun%s: " % name + row(*v)]
    nxt = ["$%02X" % (0x80 + v) for v in cols["First"][1:]]
    put("soc_dun.inc", ("SOC_DUNGEONS = %d\n.macro SOC_NEXT\n    .byte %s\n.endmacro\n" % (len(DUNGEONS), ", ".join(nxt))).encode())
    put("soc_floors.inc", "\n".join(inc).encode() + b"\n")
    put("soc_depths.bin", b"".join(bytes(things[5 * k:5 * k + 2]) for k in range(len(things) // 5)))
    return fl
