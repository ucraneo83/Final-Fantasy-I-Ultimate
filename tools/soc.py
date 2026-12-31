"""Soul of Chaos: the floors of Dawn of Souls as NES maps.

The walls and paths come out of the user's own GBA ROM; the caves are drawn with the NES's cave
tiles by the rules that its own caves follow, the places outdoors with the tiles of its world map.
Used by dos_data.py; nothing of the output is committed.
"""
import os
import pickle
import re
import struct
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pack import pack
from rip import OWN_SQUARES, open_chests, own_squares

G_MAPS = 0x21F274          # 32 bytes per map: layout, tileset, kind, names, warps
G_TILESETS = 0x21DC54      # 36 bytes: tiles of a square, pictures, palettes, attributes...
G_FLOORS = 0x217E08        # 12 bytes per map: group, number of entrances and of chest places, their lists
G_OBJECTS, G_WARPS = 0x1E4F40, 0x2160D0      # lists of what is on a map; warps: 8 bytes per map, 20 per warp
# the dungeons.  maps: the entrance, the floors with a fixed depth (fixed), then the others (pool of them; the last one of
# Hellfire Chasm is one of three worlds), then what belongs to another floor (houses...). chests: how many at each depth, out
# of the things there (0x2187F8...)
DUNGEONS = [
    # (things: pointers by depth to lists of (type, number, 0, 80) or (gil, 0, 0). last: the chest of the last floor)
    dict(name="Earthgift Shrine", maps=(120, 135, 136, 137, 138, 139), fixed={5: 135}, pool=4,
         chests=5, things=0x21B3F4, last=0xFC, bosses=(128, 129, 130, 131)),
    dict(name="Hellfire Chasm", maps=(121, 140, 141, 142, 143, 144, 145, 146, 147, 148, 149, 210, 211), fixed={5: 140, 10: 141},
         pool=8, chests=10, things=0x21B410, last=0xFD, bosses=(132, 134, 135, 136, 133)),
    dict(name="Lifespring Grotto", maps=(122, 150, 151, 152, *range(153, 170)), fixed={5: 150, 10: 151, 20: 152}, pool=17,
         chests=20, things=0x21B44C, last=0xFE, bosses=(137, 140, 138, 139)),
    dict(name="Whisperwind Cove", maps=(123, 170, 171, 172, 173, *range(174, 210), 127, 128, *range(124, 127), *range(129, 135)),
         fixed={10: 170, 20: 171, 30: 172, 40: 173}, pool=36, chests=40, things=0x21B53C, last=0xFF, bosses=(141, 142, 143, 144)),
]
SCENE = 118                 # one more floor behind them: soldiers build the bridge north of Cornelia (a scene of the normal game)
G_COUNTS = 0x218400         # for each group of floors: how many chests at each depth
DEPTH = lambda d: max(d["fixed"])

# the NES's dungeon tiles
WALL, LEFT, RIGHT, TOPLEFT, TOPRIGHT, DOOR, INSIDE = 0x30, 0x32, 0x33, 0x34, 0x35, 0x36, 0x3A       # (the same in all sets)
# tiles of our own, that look like the ones in LOOKS: next floor (stairs, gate), the crater of a room, out, and
# chests in a corridor and in a room
STAIRS, GATE, CRATER, OUT, CHEST, R_CHEST, SEALED = 0x60, 0x61, 0x62, 0x63, 0x64, 0x65, 0x6A
O_CHEST, OR_CHEST, OPENED = 0x6D, 0x6E, 0x7A       # opened chests; the pictures of one (tools/rip.py)
STEP = 0x6F                 # a square like the floor on which something happens
LAVA, DEEP, R_STAIRS = 0x3D, 0x6B, 0x6C      # lava one can walk over (it hurts), and that one cannot; stairs in a room
# how the floors look: a set of the NES's own dungeons with the colours of one of its maps, by the GBA's tileset (the same
# dungeon there).  (set, map; void, corridor, water, a room's floor; what these look like: stairs down, stairs up, chest)
STYLES = {
    0x01: ("earth", 2, 13, 0x38, 0x41, 0x6B, 0x2E, 0x24, 0x18, 0x42),       # Cavern of Earth
    0x0D: ("gulg", 2, 34, 0x38, 0x41, 0x6B, 0x2E, 0x24, 0x18, 0x42),        # Mount Gulg
    0x0C: ("giant", 2, 60, 0x38, 0x41, 0x6B, 0x2E, 0x24, 0x18, 0x42),       # Giant's Cave
    0x16: ("ice", 3, 37, 0x3C, 0x49, 0x3D, 0x46, 0x29, 0x18, 0x4B),         # Cavern of Ice
    0x1C: ("fall", 3, 18, 0x3C, 0x49, 0x3D, 0x46, 0x29, 0x18, 0x4B),        # Waterfall Cavern
    0x1D: ("dragon", 3, 16, 0x3C, 0x49, 0x3D, 0x46, 0x29, 0x18, 0x4B),      # Dragon Caves
    0x20: ("marsh", 4, 22, 0x3F, 0x40, 0x6B, 0x2D, 0x20, 0x26, 0x41),       # Marsh Cave
    0x09: ("sunken", 5, 42, 0x3F, 0x55, 0x3C, 0x53, 0x4B, 0x43, 0x56),      # Sunken Shrine
    0x21: ("fortress", 6, 47, 0x3C, 0x4B, 0x38, 0x49, 0x45, 0x41, 0x4C),    # Flying Fortress
    0x0B: ("chaos", 7, 52, 0x3F, 0x5C, 0x3D, 0x55, 0x4B, 0x42, 0x5D),       # Chaos Shrine
}
# what stands on the ground of a cave and is not its wall: rocks, stalagmites, crystals, pillars.  By the GBA's tileset: the square
# of the NES that is drawn (its own; the rock and the Flying Fortress's pillar: tools/rip.py), and the GBA's squares
_ = lambda t: frozenset(int(x, 16) for x in t.split())
ROCKS = {
    0x01: (0x39, _("2A 2B 2C F8 F9 FA FB FE FF")),
    0x0D: (0x39, _("82 83 84 85 86 92 93 9A A6 A7 A8")),
    0x0C: (0x39, _("35 55 60 62 63 6A 73 74 75 76 7E 7F 84 85 86 87 8E 8F 93 94 95 96 97")),
    0x1C: (0x3D, _("16 19 1A 1B 3C 3D 3E 4C 4D 93 94 AA AC AD")),
    0x16: (0x3D, _("1B 1C 42 43 44 69 6A 6B 6D 6E 6F 79 8A 8C 8D 8E 8F 9B 9E AA AB AC AD BE")),
    0x20: (0x39, _("16 17 18 19 1A 1B 2F 3C 3D 3E 44 45 46 93 94 95 96 98 99 AB AC AD")),
    0x09: (0x38, _("1E 1F 2E 2F 3A 3B")),
    0x21: (0x31, _("1F 2F 2A 2B 3A 3B 5E 5F CA CC")),
    0x0B: (0x38, _("29 2A 3A 3B 3F 69 6A E6")),
}
# the Sunken Shrine: squares half water and half floor.  Water, as in the NES's own (it has no wall along the water)
SHORES = {0x09: _("08 0A 0B 0C 0D 0E 0F 1A 1B 2A 2B 2C 32 33 34 35 36 37 42 43 45 46 47 4A 4B 50 51 52 53 54 55 5A 5B 65 66 67 6E 7B 7C 7E 7F E0 E2 E3 E4 E5 E6 F6")}
# what stands in rooms that are not a rectangle (in the others it is every square that is not free)
R_ROCKS = {0x0D: _("0B 0C 0D 0E 0F"), 0x09: _("CB CC CE CF DB DD DE DF EB ED"), 0x1D: _("A5 A7 E1"), 0x0B: _("82 83 8D 8E CF E4")}
POOL, POOLS = 0x0D, {0x09: _("04 05 44 8E 9D 9E 9F AD AE AF BD BE BF FC FD")}       # water in a room (tools/rip.py)
del _
R_TOP, R_LEFT, R_RIGHT, R_BOTTOM, R_ROCK = (0, 1, 2), 3, 5, (6, 7, 8), 0x10
R_QUIET = 4                 # a room's floor without battles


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
        s.n, s.solid = m, set()
        s.t = [t[s.w * y:s.w * (y + 1)] for y in range(s.h)]
        a = struct.unpack_from("<I", g, G_TILESETS + 36 * ts + 16)[0] & 0xFFFFFF
        att = struct.unpack_from("<512H", g, a)         # (the worlds have 512 squares)
        s.a = [[att[x] for x in r] for r in s.t]
        out = Counter(x for r in s.t for x in r if not att[x])
        pit = sum(r.count(2) for r in s.a)                  # (then the ways through the dark are 0)
        s.void = max(out, key=out.get) if sum(out.values()) > pit else -1       # what is outside

    def at(s, x, y):
        return s.a[y][x] if 0 <= x < s.w and 0 <= y < s.h else 0


def cave(m, ox, oy, size, style, ts):
    """the corridors, walls, doors and rooms of m with the NES's tiles; (ox, oy) = where its corner goes"""
    VOID, FLOOR, WATER, R_FLOOR = style[3:7]
    BURNS = {2: LAVA, 3: 0x39}.get(style[1], FLOOR)          # (lava, and the ice that hurts)
    # (the railing of an altar in a room: what stands in it, as the altar itself)
    m.a = [[0xF100 if a & 0xFF00 == 0x4100 else a for a in r] for r in m.a]
    F, ROOM, HOT, SEA = set(), set(), set(), set()
    for y in range(m.h):
        for x in range(m.w):
            a = m.at(x, y)
            if a in (3, 0x13):
                F.add((x, y))
                if a == 0x13:
                    HOT.add((x, y))
            elif a == 0x3000 or a == 0xF000 and m.t[y][x] in SHORES.get(ts, ()):
                SEA.add((x, y))
            elif a & 0xF00 == 0x100 and a >> 12 in (0, 0xF, 0xB):
                ROOM.add((x, y))
    out = [[VOID] * size[0] for _ in range(size[1])]

    def put(x, y, t):
        out[(y + oy) % size[1]][(x + ox) % size[0]] = t
    # rooms: each connected piece. Its upper row is the GBA's wall, the row below it the frame
    left, rooms, odd = set(ROOM), [], []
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
        if any((x, y) not in piece for y in range(min(ys), low + 1) for x in range(min(xs), max(xs) + 1)):
            odd.append(piece)                                       # (not a rectangle)
            continue
        rooms.append((min(xs), min(ys) + 1, max(xs), low))
    odd_ = set().union(*odd) if odd else set()
    inroom = lambda x, y: (x, y) in odd_ or any(a <= x <= c and b - 1 <= y <= d for a, b, c, d in rooms)
    F = {p for p in F if not inroom(*p)}
    # what stands on the ground: the walls go around it (builds 21 to 33 drew it as pieces of wall)
    # (m.solid: the ground looks free there on the GBA, but nobody can step on it)
    ROCK, rocks = ROCKS.get(ts, (WALL, ()))
    stands, todo = set(), list(F | SEA)
    while todo:
        x, y = todo.pop()
        for q in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if q not in stands and m.at(*q) == 0xF000 and (m.t[q[1]][q[0]] in rocks or q in m.solid) and not inroom(*q):
                stands.add(q)
                todo.append(q)
    G = F | stands
    solid = {(x, d + 1) for a, b, c, d in rooms for x in range(a, c + 1)}      # the wall below a room
    solid |= {(x, y + 1) for x, y in odd_ if (x, y + 1) not in odd_}
    for y in range(m.h):
        for x in range(m.w):
            if (x, y) in F:
                put(x, y, BURNS if (x, y) in HOT else FLOOR)
                continue
            if (x, y) in stands:
                put(x, y, ROCK)
                continue
            if (x, y) in SEA:
                put(x, y, WATER)
                continue
            if inroom(x, y):
                continue
            f = lambda dx, dy: (x + dx, y + dy) in G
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
                if m.t[y][x] in POOLS.get(ts, ()):
                    t = POOL
                elif y == b:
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
    for x, y in odd_:                                               # the same for rooms of any shape: by what is next to a square
        a = m.at(x, y)
        thing = lambda x, y: m.t[y][x] in R_ROCKS.get(ts, ())
        inside = lambda dx, dy: (x + dx, y + dy) in odd_ and (m.at(x + dx, y + dy) >> 12 != 0xF or thing(x + dx, y + dy) or m.t[y + dy][x + dx] in POOLS.get(ts, ()))
        if a >> 12 == 0xF and m.t[y][x] in POOLS.get(ts, ()):
            t = POOL
        elif a >> 12 == 0xF and thing(x, y):
            t = R_ROCK
        elif a >> 12 != 0xF:
            t = R_FLOOR if a & 3 or not inside(0, -1) else R_QUIET if inside(0, 1) else R_BOTTOM[1]
            if a & 0xFFF == 0x100 and m.at(x, y + 1) & 0xF00 != 0x100:
                t = DOOR
                put(x, y + 1, INSIDE)
        elif inside(1, 0) and inside(0, 1) or inside(-1, 0) and inside(0, 1) or inside(0, 1):
            t = R_TOP[1]
        elif inside(1, 0):
            t = R_LEFT
        elif inside(-1, 0):
            t = R_RIGHT
        elif inside(0, -1):
            t = R_BOTTOM[1]
        elif inside(1, 1):
            t = R_TOP[0]
        elif inside(-1, 1):
            t = R_TOP[2]
        elif inside(1, -1):
            t = R_BOTTOM[0]
        elif inside(-1, -1):
            t = R_BOTTOM[2]
        else:
            continue
        put(x, y, t)
    # the row above a room and the corners of odd ones stay black: a wall where a corridor runs beside them (builds 21 to 30 had
    # none: one could step out into the black there)
    at = lambda x, y: out[(y + oy) % size[1]][(x + ox) % size[0]]
    for x, y in {(x + a, y + b) for x, y in G for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))} - G:
        if at(x, y) == VOID:
            put(x, y, WALL if (x, y + 1) in G or (x, y - 1) in G else LEFT if (x + 1, y) in G else RIGHT)
    return out, rooms, F


# ---- outdoors: the tiles of the NES's world map, and our own from $60 on
GRASS, SAND = 0x00, 0x45
WOODS, LAKE = ((3, 4, 5), (0x13, 0x14, 0x15), (0x23, 0x24, 0x25)), ((6, 7, 8), (0x16, 0x17, 0x18), (0x26, 0x27, 0x28))
PALM = 0x66                 # 4 tiles: upper left, upper right, lower left, lower right
WATER_IDS = set(range(0x74, 0x7D)) | {0x84, 0x85, 0x87, 0x88, 0x89, 0x8C, 0x99, 0xBA, 0xBC, 0xDD, 0xDF}


def edges(s, x, y, look):
    u, d, l, r = ((x, y - 1) in s, (x, y + 1) in s, (x - 1, y) in s, (x + 1, y) in s)
    return look[1 if u and d or not u and not d else 0 if d else 2][1 if l and r or not l and not r else 0 if r else 2]


def forest(m, ox, oy, size=(64, 64)):
    grid = [[(x - ox, y - oy) for x in range(size[0])] for y in range(size[1])]
    inside = lambda p: 0 <= p[0] < m.w and 0 <= p[1] < m.h
    lake = {p for r in grid for p in r if inside(p) and m.t[p[1]][p[0]] in WATER_IDS and m.at(*p) & 3 != 3}
    path = {p for r in grid for p in r if inside(p) and m.at(*p) & 3 and p not in lake}
    wood = {p for r in grid for p in r if p not in lake and p not in path}
    near = lambda s: s | {(x + dx, y + dy) for x, y in s for dx in (-size[0], 0, size[0]) for dy in (-size[1], 0, size[1])}
    wood_, lake_ = near(wood), near(lake)
    return [[edges(wood_, *p, WOODS) if p in wood else edges(lake_, *p, LAKE) if p in lake else GRASS for p in r] for r in grid]


def desert(m):
    """100 x 100 squares on the GBA; it goes round, here after 112 (whole blocks)"""
    t = [[SAND] * 112 for _ in range(112)]
    lake = {(x, y) for y in range(30, 34) for x in range(62, 67)} - {(62, 33), (66, 33)}
    for x, y in lake:
        t[y][x] = edges(lake, x, y, LAKE)
    for y in range(m.h):
        for x in range(m.w):
            if m.t[y][x] == 0x97 or (x, y) == (60, 29):
                for n in range(4):
                    t[y + (n >> 1)][x + (n & 1)] = PALM + n
    return t


# ---- the tilesets: $400 bytes like the game has them in its memory at $0400 (properties, four corners,
# palettes), $30 colours; and the pictures of the one outdoors
P_FLOOR, P_BLOCK, P_CHEST, P_NEXT, P_BATTLE = (0, 0), (1, 0), (9, 0), (0x80, 0), (0x0A, 0x80)


SPECIAL = [k for k in range(STAIRS, STEP + 1) if not PALM <= k <= PALM + 3]


def nes_set(prg, style):
    """a set of the NES as the game has it in its memory, with our own squares: properties, four corners, palettes"""
    n = style[1]
    floor, down, up, chest = style[4], *style[7:]
    prop = bytearray(prg[0x800 + 256 * n:0x900 + 256 * n])
    tsa = [bytearray(prg[0x1000 + 512 * n + 128 * q:0x1080 + 512 * n + 128 * q]) for q in range(4)]
    att = bytearray(prg[0x400 + 128 * n:0x480 + 128 * n])
    if n in OWN_SQUARES:
        bank = own_squares(bytearray(prg[:0x4000]))
        prop, att = bank[0x800 + 256 * n:0x900 + 256 * n], bank[0x400 + 128 * n:0x480 + 128 * n]
        tsa = [bank[0x1000 + 512 * n + 128 * q:0x1080 + 512 * n + 128 * q] for q in range(4)]
    for k, look, a, pr in ((STAIRS, down, None, P_NEXT), (GATE, DOOR, None, P_NEXT), (CRATER, 0x0E if n == 2 else down, None, P_NEXT), (OUT, up, None, P_NEXT),
                           (CHEST, chest, att[floor], P_CHEST), (R_CHEST, chest, None, P_CHEST),
                           (O_CHEST, chest, att[floor], P_CHEST), (OR_CHEST, chest, None, P_CHEST), (SEALED, WALL, None, P_BLOCK), (R_STAIRS, up, None, P_NEXT), (STEP, floor, None, P_NEXT),
                           (DEEP, LAVA if n == 2 else 0x3C, None, P_BLOCK)):
        for q in range(4):
            tsa[q][k] = OPENED + q if k in (O_CHEST, OR_CHEST) else tsa[q][look]
        att[k] = att[look] if a is None else a
        prop[2 * k:2 * k + 2] = bytes(pr)
    return prop, tsa, att


def specials(prg, style):
    """what is different from the set in the ROM: 7 bytes for each square of SPECIAL"""
    prop, tsa, att = nes_set(prg, style)
    return b"".join(bytes([prop[2 * k], prop[2 * k + 1], *(tsa[q][k] for q in range(4)), att[k]]) for k in SPECIAL)


def with_chest(prg, tiles):
    """2 KB of pictures: these tiles, and an open chest at its place"""
    assert len(tiles) <= OPENED, len(tiles)
    out = bytearray(b"".join(tiles).ljust(0x800, b"\0"))
    out[16 * OPENED:16 * OPENED + 64] = open_chests(prg[0xC000:0x10000])[0x1000 + 16 * OPENED:0x1040 + 16 * OPENED]
    return bytes(out)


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
    for k, look, pr in ((STAIRS, 0x24, P_NEXT), (CHEST, 0x42, P_CHEST), (O_CHEST, None, P_CHEST)):
        for q in range(4):
            c = prg[0x1000 + 512 * 2 + 128 * q + look] & 0x7F if look else 0
            tsa[q][k] = tile(cave[16 * c:16 * c + 16]) if look else OPENED + q
        att[k] = 0x00
        prop[2 * k:2 * k + 2] = bytes(pr)
    if colours == "desert":
        for n, tiles in enumerate(palm(g)):
            for q in range(4):
                tsa[q][PALM + n] = tile(tiles[q])
            att[PALM + n] = ground
            prop[2 * (PALM + n):2 * (PALM + n) + 2] = bytes(P_FLOOR if n < 2 else P_BLOCK)
    pictures = with_chest(prg, chr_)
    if colours == "forest":
        bg = [0x0F, 0x23, 0x10, 0x30, 0x0F, 0x23, 0x27, 0x37, 0x0F, 0x23, 0x2C, 0x1C, 0x0F, 0x23, 0x14, 0x04]
    else:                               # (no square of the desert has the last colours: they are the text box's)
        bg = [0x0F, 0x17, 0x27, 0x37, 0x0F, 0x1A, 0x27, 0x37, 0x0F, 0x37, 0x31, 0x21, *prg[0x2000 + 0x30 * 30 + 12:0x2010 + 0x30 * 30]]
    sprites = prg[0x2000 + 0x30 * 30 + 16:0x2020 + 0x30 * 30]
    # (the palette numbers are kept for all four corners, as the game wants them)
    att = bytes((a & 3) * 0x55 for a in att)
    return bytes(prop) + b"".join(map(bytes, tsa)) + att + bytes(bg) + sprites + bytes(bg), pictures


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


# ---- maps of any size.  Up to 64 x 64 squares in one piece (pack.py); larger ones in blocks of 16 x 16, of which
# 4 x 4 are in the memory at a time (src/ult_soc.asm)
def room(w, h):
    """squares for a floor of w x h: a multiple of 16.  Beyond its edge it begins anew, and 8 squares can be seen"""
    return tuple(max(64, (v + 8 + 15) // 16 * 16) for v in (w, h))


def block(b):
    """16 x 16 squares: first the length of the first half; 0-127 a square, $80 + n the last one n + 1 times again,
    $C0 + n the squares above n + 1 times"""
    out = []
    for half in (0, 128):
        o, i, prev = bytearray(), half, None
        while i < half + 128:
            r = a = 0
            while prev is not None and i + r < half + 128 and b[i + r] == prev and r < 64:
                r += 1
            while i >= 16 and i + a < half + 128 and b[i + a] == b[i + a - 16] and a < 64:
                a += 1
            if max(r, a):
                o.append((0xC0 if a >= r else 0x80) + max(r, a) - 1)
                i += max(r, a)
            else:
                o.append(b[i])
                i += 1
            prev = b[i - 1]
        out.append(o)
    return bytes([len(out[0])]) + out[0] + out[1]


# ---- the worlds: three floors that look like the map of the game, with a ship and an airship
KINDS = {"grass": 0x00, "sea": 0x17, "river": 0x44, "sand": 0x45, "marsh": 0x55, "wood": 0x14, "rock": 0x21, "dock": 0x78}
W_KIND = {k: n for n, k in enumerate(("grass", "sand", "marsh", "wood", "river", "sea", "rock", "dock", "other"))}
FOOT = ("grass", "sand", "marsh", "wood", "dock")
LONE = 198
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


def ring(prg):
    """the 4 tiles of the ring in the sea, the way into Lifespring Grotto: as the GBA's (its square 1), but clear to see on the NES's
    sea: a light ring with dark edges"""
    out = b""
    for q in range(4):
        c = prg[0x100 + 128 * q + 0x17]
        sea, rows = prg[0x8000 + 16 * c:0x8010 + 16 * c], [bytearray(8), bytearray(8)]
        for y in range(8):
            for x in range(8):
                r = ((x + 8 * (q & 1) - 7.5) ** 2 + (y + 8 * (q >> 1) - 7.5) ** 2) ** .5
                v = (sea[y] >> 7 - x & 1) + 2 * (sea[y + 8] >> 7 - x & 1) if r > 7.8 else 0 if r > 6.9 or 3.6 < r < 4.4 else 2 if r >= 4.4 else 3
                rows[0][y] |= (v & 1) << 7 - x
                rows[1][y] |= (v >> 1) << 7 - x
        out += bytes(rows[0] + rows[1])
    return out


BY_ATTRIBUTE = {0x0003: "grass", 0x0002: "grass", 0xF002: "grass", 0x0001: "grass", 0xF001: "wood", 0x0006: "wood", 0x000C: "marsh", 0x000D: "marsh",
                0x000E: "sand", 0xF009: "river", 0x0010: "river", 0xF00F: "sea", 0xF012: "rock", 0x0013: "grass"}


def world(g, prg, n):
    """map n as squares of these kinds, at its own size and the sea around it; its points (start, exit, Thule, oasis,
    chests), and the docks"""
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
    w, h = room(m.w, m.h)
    return [r + ["sea"] * (w - m.w) for r in T] + [["sea"] * w] * (h - m.h), points, docks


def world_tiles(K):
    """the NES's tiles for the kinds"""
    W, H = len(K[0]), len(K)
    who = {k: {(x + a, y + b) for y in range(H) for x in range(W) if K[y][x] == k for a in (-W, 0, W) for b in (-H, 0, H)} for k in KINDS}
    rock = ((0x10, 0x11, 0x12), (0x20, 0x21, 0x22), (0x30, 0x31, 0x33))
    corner = {"river": (0x40, 0x41, 0x50, 0x51), "sand": (0x42, 0x43, 0x52, 0x53), "marsh": (0x62, 0x63, 0x72, 0x73)}
    out = [[KINDS[k] for k in r] for r in K]
    for y in range(H):
        for x in range(W):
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


QUIET = 0x100                   # added to a tile: the same one without battles


def quiet(m, K, t):
    """where battles come on a world is up to the attribute there: only on 2 to 15 (0x5B6A0).  The others: entrances, houses, banks of rivers, harbours"""
    for y in range(m.h):
        for x in range(m.w):
            if m.a[y][x] < 0xF000 and not 2 <= m.a[y][x] & 0xFF <= 15 and K[y][x] in ("grass", "sand", "marsh", "wood", "river"):
                t[y][x] |= QUIET
    return t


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
    new, free = {}, [k for k in range(128) if not STAIRS <= k <= STEP]
    kinds = bytearray([W_KIND["other"]] * 128)
    for k in sorted({k for f in tiles for r in f for k in r}):
        new[k] = n = free.pop(0)
        k, calm = k & 0xFF, k >= QUIET
        for q in range(4):
            c = prg[0x100 + 128 * q + k]
            tsa[q][n] = tile(ow[16 * c:16 * c + 16])
        att[n] = (prg[0x300 + k] & 3) * 0x55 if k != GRASS else 0      # (one green in all four; the last palette is the text box's)
        kind = next(a for a, ks in (("sea", {x for r in LAKE for x in r}), ("wood", {x for r in WOODS for x in r}), ("grass", {0}), ("dock", {0x78}),
                                    ("river", {0x40, 0x41, 0x44, 0x50, 0x51}), ("sand", {0x42, 0x43, 0x45, 0x52, 0x53}),
                                    ("marsh", {0x55, 0x62, 0x63, 0x72, 0x73}), ("rock", set(range(128)))) if k in ks)
        kinds[n] = W_KIND[kind] | (0x80 if kind in FOOT and not prg[2 * k] & 8 else 0)     # (an airship can land)
        if kind != "rock":              # (whether one may go there is up to U_SocTravel)
            prop[2 * n:2 * n + 2] = bytes(P_FLOOR if kind == "dock" or calm else P_BATTLE)
    for q in range(4):
        tsa[q][O_CHEST] = OPENED + q
    att[O_CHEST] = (prg[0x300 + 0x21] & 3) * 0x55
    prop[2 * O_CHEST:2 * O_CHEST + 2] = bytes(P_CHEST)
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
    pictures = with_chest(prg, chr_)
    return bytes(prop) + b"".join(map(bytes, tsa)) + bytes(att) + prg[0x380:0x3A0] + prg[0x380:0x390], pictures, new, kinds


def things(g, gear):
    """what the chests hold: 10 things for each depth (4 or 5 in the first two dungeons, again), (item, FF), gil or (thousands of gil, FE)"""
    out = b""
    for i, d in enumerate(DUNGEONS):
        for k in range(DEPTH(d)):
            o, n = struct.unpack_from("<I", g, d["things"] + 4 * k)[0] & 0xFFFFFF, (4, 5, 10, 10)[i]
            if k + 1 == DEPTH(d):
                o, n = 0x217FB4 + 4 * d["last"], 1
            row = []
            for i_ in range(n if o else 0):
                a, b, c_, c = g[o + 4 * i_:o + 4 * i_ + 4]
                gil = a | b << 8 | c_ << 16
                row.append(bytes([gear(a, b), 0xFF]) if c == 0x80 else bytes([gil // 1000, 0xFE]) if gil > 65535 else bytes([a, b]))
                assert c == 0x80 or gil < 0xFE00 or gil < 256000 and gil % 1000 == 0
            row = row or [b"\0\0"]
            out += b"".join(row[j % len(row)] for j in range(10))
    return out


# the monsters of a floor (0x5B534, from 0x5B85C on): 8 formations for each ten floors.  Some maps have a table of their own, the others go
# by the group of the floor.  A world: on land, at sea; 198, a world without a sea, by its depth (0x5B714).  Compared with the GBA's
# routine by test/gba_compare.py (up to build 30 every floor had another row, and the later ones those of other tables)
ONLAND, ONWATER = 0x217CD4, 0x217CE4


def table(g, m):
    lit = lambda pc: struct.unpack_from("<I", g, (pc + 4 & ~3) + 4 * g[pc])[0] & 0xFFFFFF        # (ldr r2, [pc, n])
    own = {198: 0x5B732, 144: 0x5B89C, 200: 0x5B8A4, 138: 0x5B8AC, 139: 0x5B8B4, 176: 0x5B8BC, 188: 0x5B8C4}
    if m in own:
        return lit(own[m])
    if m < 135:                                             # (entrances, houses)
        return None
    at = struct.unpack_from("<I", g, 0x5B8F0 + 4 * g[G_FLOORS + 12 * m])[0] & 0xFFFFFF
    return lit(at) if at < 0x5B9A8 else None                # (None: no battles)


def encounters(g):
    """for each dungeon its rows of 8 formations; for each floor (of all) the row for depth 1 (a world: land, water)"""
    rows, first = [], []
    for d in DUNGEONS:
        rows.append([])
        for m in d["maps"]:
            t = table(g, m)
            at = [(ONLAND, 0), (ONWATER, 0)] if m in WORLDS else [(t, k) for k in range((DEPTH(d) + 9) // 10)] if t else []
            new = [struct.unpack_from("<8H", g, a + 16 * k) for a, k in at]
            assert all(max(r) < 0x180 for r in new), m
            where = next((i for i in range(len(rows[-1])) if rows[-1][i:i + len(new)] == new), None)
            if where is None:
                where = len(rows[-1])
                rows[-1] += new
            first.append(where + sum(map(len, rows[:-1])))
    return rows, first


NEXT, LEAVE, GOTO, SCRIPT, FLOOR_, OPEN = 0, 1, 2, 3, 4, 5  # what an exit does (GOTO: into a closed room, OPEN: elsewhere)


def warps(g, m):
    """where the ways of map m lead: (map, x, y); map 0: out"""
    p, c = struct.unpack_from("<IH", g, G_WARPS + 8 * m)
    return [(w[0], w[2] >> 4, w[3] >> 4) for w in (struct.unpack_from("<IIHHIhh", g, (p & 0xFFFFFF) + 20 * k) for k in range(c))] if p else []


def walkable(m, x, y):
    a = m.a[y][x]
    if m.kind == 1:                     # (stairs, doors and rubble have 0 as what is outside; 2: a pit)
        return a >> 12 not in (0xF, 3) and a != 2 and (a != 0 or m.t[y][x] != m.void)
    return a >> 12 not in (0xF, 3)


C_WALL, C_FLOOR, C_BATTLE, C_STEP, C_CHEST = range(5)            # what a square of these sets is


def chest_squares(prg, floor, pal):
    """a shut and an open chest (the shapes of the NES's) on this floor square (four tiles of 64 points 0-3) in its colours"""
    from soc_monsters import RGB
    rgb = lambda k: (RGB[k] >> 16, RGB[k] >> 8 & 255, RGB[k] & 255)
    far = lambda a, b: sum(w * (x - y) ** 2 for w, x, y in zip((3, 6, 2), a, b))
    tone = [(0, 0, 0)] + [rgb(k) for k in pal]
    light = max((1, 2, 3), key=lambda k: sum(tone[k]))
    body = min((k for k in (1, 2, 3) if k != light), key=lambda k: far(tone[k], rgb(0x17)))
    ground = [[floor[(y >> 3) * 2 + (x >> 3)][8 * (y & 7) + (x & 7)] for x in range(16)] for y in range(16)]
    raw = [prg[0xD000 + 16 * c:0xD010 + 16 * c] for c in (prg[0x1000 + 512 * 2 + 128 * q + 0x42] & 0x7F for q in range(4))]
    lid = with_chest(prg, [bytes(16)])[16 * OPENED:16 * OPENED + 64]
    out = []
    for tiles in (raw, [lid[16 * q:16 * q + 16] for q in range(4)]):
        im = [[(tiles[(y >> 3) * 2 + (x >> 3)][y & 7] >> 7 - (x & 7) & 1) + 2 * (tiles[(y >> 3) * 2 + (x >> 3)][8 + (y & 7)] >> 7 - (x & 7) & 1) for x in range(16)] for y in range(16)]
        around = {(x, y) for y in range(16) for x in range(16) if (x in (0, 15) or y in (0, 15)) and im[y][x] == 3}
        todo = list(around)
        while todo:
            x, y = todo.pop()
            for q in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if q not in around and 0 <= q[0] < 16 and 0 <= q[1] < 16 and im[q[1]][q[0]] == 3:
                    around.add(q)
                    todo.append(q)
        px = [[ground[y][x] if (x, y) in around else (0, 0, body, light)[im[y][x]] for x in range(16)] for y in range(16)]
        out.append([bytes(px[8 * (q >> 1) + y][8 * (q & 1) + x] for y in range(8) for x in range(8)) for q in range(4)])
    return out


def art(g, prg, group):
    """floors [(f, map, places of stairs)] with the same squares, drawn with the GBA's own: their tiles, and their set as it is in
    the ROM: how many squares, how many pictures, 3 x 3 colours, 5 bytes for each square (four pictures; palette + 4 * what it is),
    the pictures from the second on (the first one is empty)"""
    import soc_art
    A = soc_art.Art(g, lz, ts_of(g, group[0][1].n))
    count, look, grids = Counter(), Counter(), []
    for f, m, steps in group:
        way = lambda a: "battle" if f["battles"] and 2 <= a & 0xFF <= 15 else "way"         # (0x5B79A)
        grids.append([[(m.t[y][x], "step" if (x, y) in steps else way(m.a[y][x]) if walkable(m, x, y) else "wall") for x in range(m.w)] for y in range(m.h)])
        count.update(k for r in grids[-1] for k in r)
        look.update(t for r in m.t for t in r)
    # around a small map: what there is most of at its edge, as a wall (one sees more of a map here than on the GBA)
    around = {}
    for f, m, _ in group:
        edge = Counter(t for y, r in enumerate(m.t) for x, t in enumerate(r) if x in (0, m.w - 1) or y in (0, m.h - 1))
        around[m.n] = edge.most_common(1)[0][0], "wall"
        count[around[m.n]] += 1000
    if group[0][1].n == SCENE:
        import bridge_art
        pals, side, cells = bridge_art.scene(A.square, look)
    else:
        ts = ts_of(g, group[0][1].n)
        chests = any(f["chests"] for f, *_ in group)          # (a shut and an open one: 8 more)
        pals, side, cells = soc_art.reduce({t: A.square(t) for t in look}, look, min(127 - 8 * chests, soc_art.LIMIT.get(ts, 127)), hand=soc_art.HAND.get(ts), dark=ts in soc_art.HOUSES)
    # at most 112 different squares: the rarest become the one that looks most like them (and is the same to walk on)
    free = [k for k in range(128) if not STAIRS <= k <= STEP]
    kinds = [k for k, _ in count.most_common()]
    same = {k: k for k in kinds}
    if len(kinds) > len(free):
        print("set %X: %d squares too many" % (ts_of(g, group[0][1].n), len(kinds) - len(free)))
    if len(kinds) > len(free):
        same = soc_art.squares(kinds, count, pals, side, cells, len(free))
        kinds = [k for k in kinds if same[k] == k]
    kinds.sort(key=lambda k: -count[k])
    num = {k: free[i] for i, k in enumerate(kinds)}
    chr_, index, squares = [bytes(16)], {bytes(64): 0}, b""
    for k in kinds:
        q4 = []
        for c in cells[k[0]]:
            if c not in index:
                index[c] = len(chr_)
                chr_.append(soc_art.planes(c))
            q4.append(index[c])
        squares += bytes([*q4, side[k[0]] | {"wall": C_WALL, "way": C_FLOOR, "battle": C_BATTLE, "step": C_STEP}[k[1]] << 2])
    # the last two: a chest and an open one, on the ground there is most of (where the floors have chests)
    under = Counter(same[grid[y][x]] for (f, m, _), grid in zip(group, grids) for x, y in f["chests"])
    if under:
        k = under.most_common(1)[0][0][0]
        for tiles in chest_squares(prg, cells[k], pals[side[k]]):
            q4 = []
            for c in tiles:
                if c not in index:
                    index[c] = len(chr_)
                    chr_.append(soc_art.planes(c))
                q4.append(index[c])
            squares += bytes([*q4, side[k] | C_CHEST << 2])
    else:
        squares += bytes([0, 0, 0, 0, C_CHEST << 2] * 2)
    assert len(chr_) <= 128, len(chr_)
    blob = bytes([len(kinds) + 2, len(chr_)]) + b"".join(map(bytes, pals)) + squares + b"".join(chr_[1:])
    for (f, m, _), grid in zip(group, grids):
        void = num[same[around[m.n]]]
        w, h = room(m.w, m.h)
        f["tiles"] = [[num[same[q]] for q in r] + [void] * (w - m.w) for r in grid] + [[void] * w for _ in range(h - m.h)]
        if m.n == SCENE:                # (one sees a column more than on the GBA: the last one again, not the grass of its edge)
            f["tiles"] = [r[:m.w] + [r[m.w - 1]] * (w - m.w) for r in f["tiles"]]
        f["num"], f["same"], f["room"], f["floor"], f["art"] = num, same, 0xFF, 0, blob


def np_(c):
    return b"".join(c)
# objects of the NES with the right pictures, by the numbers of the GBA's pictures
DWARF, SEAL, ORB, ELF, BAT, SAILOR = 0x08, 0x17, 0x1B, 0x44, 0x57, 0x28
PEOPLE = {0x01: 0x22, 0x03: 0xBA, 0x0D: 0x43, 0x14: 0x33, 0x17: 0xBB, 0x18: 0x24, 0x25: BAT, 0x45: SAILOR}
STAY, ROOM_ = 0x40, 0x80
OWN = ("forest", "desert", "world")         # sets of our own
SETS = OWN + tuple(v[0] for v in STYLES.values())
ALWAYS, SHINES, DARK = 0xFF, 0x40, 0xC0      # conditions; n: mark n is not set, 0x80 + n: it is
SET = lambda n: 0x80 + n


FIRST_TEXTS = 101           # so many follow the texts of the game in its two banks, the others are in the two from $200 on


def text_number(k):
    return "SOC_TEXT+%d" % k if k < FIRST_TEXTS else "$200+%d" % (k - FIRST_TEXTS)


class Scripts:
    """what happens: lists of commands, for the assembler; and the texts they need"""
    def __init__(s):
        s.lines, s.known, s.texts, s.blocks = [], {}, [], {}

    def text(s, ids, ask=0):
        """the number of the dialogue made of these messages of the GBA; ask: 1 = yes or no, 2 = right or left"""
        key = tuple(ids) if isinstance(ids, (list, tuple)) else (ids,), int(ask)
        if key not in s.texts:
            s.texts.append(key)
        return text_number(s.texts.index(key))

    def row(s, ids):
        """the number of the first of these messages, one after the other"""
        keys = [((k,), 0) for k in ids]
        at = next((i for i in range(len(s.texts)) if s.texts[i:i + len(keys)] == keys), None)
        if at is None:
            at = len(s.texts)
            s.texts += keys
        assert at + len(keys) <= FIRST_TEXTS or at >= FIRST_TEXTS, "texts in a row across the banks"
        return text_number(at)

    def __call__(s, *cmds):
        """commands: a number = say this message; ("name", numbers...); (":", label); labels are words"""
        key = repr(cmds)
        if key in s.known:
            return s.known[key]
        me = s.known[key] = "Ev%d" % len(s.known)
        out = [me + ":"]
        lab = lambda x: "%s_%s" % (me, x)
        N = dict(end=0, battle=2, set=3, clr=4, give=7, leave=10, next=11, place=12, shop=13, draw=14, heal=15, jingle=16, gone=19, side=24, fight=27,
                 home=28, mark=29, unmark=30, wild=31, air=32, sound=33, wait=34, walk=35)
        for c in cmds:
            if isinstance(c, int):
                c = "text", c
            k, v = c[0], c[1:]
            if k == ":":
                out.append(lab(v[0]) + ":")
            elif k == "text":
                out.append("    .byte 1\n    .word %s" % s.text(v[0] if len(v) == 1 else v))
            elif k in ("ask", "which"):                             # message, where to go after a no (after "left")
                out.append("    .byte 1\n    .word %s\n    .byte 9\n    .word %s" % (s.text(v[0], 1 if k == "ask" else 2), lab(v[1])))
            elif k in ("if", "has", "allgone", "check"):
                out.append("    .byte %d, %d\n    .word %s" % ({"if": 5, "has": 17, "allgone": 20, "check": 26}[k], v[0], lab(v[1])))
            elif k == "goto":
                out.append("    .byte 6\n    .word %s" % lab(v[0]))
            elif k in ("rnd", "deal", "switch"):                    # labels here, or whole scripts
                out.append("    .byte %d, %d\n    .word %s" % ({"rnd": 18, "deal": 21, "switch": 22}[k], len(v), ", ".join(x if x[:2] == "Ev" else lab(x) for x in v)))
            elif k == "speak":                                      # messages of the people from number v[0] on
                out.append("    .byte 23\n    .word %s-%d" % (s.row(v[1]), v[0]))
            elif k == "lines":
                out.append("    .byte 25, %d" % v[0] + ("\n    .word " + ", ".join(map(lab, v[1:])) if v[1:] else ""))
            elif k == "gil":
                out.append("    .byte 8, %d, %d, %d" % (v[0] & 255, v[0] >> 8 & 255, v[0] >> 16))
            else:
                out.append("    .byte " + ", ".join(map(str, (N[k], *v))))
        out.append("    .byte 0")
        s.lines += s.shared(out)
        return me

    def shared(s, out):
        """without the parts that stand in another script already, word for word: the ways to them lead there"""
        parts, alias = [], {}
        for l in "\n".join(out).split("\n"):
            if l.endswith(":") and l[0] != " ":
                parts.append([l[:-1]])
            else:
                parts[-1].append(l)
        closed = lambda p: len(p) > 1 and (p[-1] == "    .byte 0" or len(p) > 2 and p[-2] == "    .byte 6")     # (its end, or a way elsewhere)
        keep = []
        for k, p in enumerate(parts):
            body = tuple(p[1:])
            if closed(p) and p[-1] == "    .byte 0":
                if k and closed(parts[k - 1]) and body in s.blocks:
                    alias[p[0]] = s.blocks[body]
                    continue
                s.blocks.setdefault(body, p[0])
            keep.append(p)
        text = "\n".join("\n".join([p[0] + ":"] + p[1:]) for p in keep)
        return [re.sub(r"\bEv\w+", lambda m: alias.get(m[0], m[0]), text)]


G_EVENTS = 0x6A98          # scripts of the events from 0x2328 on
SUB = {}                    # (what a floor's own things do instead)


# sounds of the GBA's scripts: which of ours (lut_Sounds in src/ult_soc.asm): a lock opens, a way opens, a part fits, a bite, a roar, the Titan's
# voice; with a picture: "!" over somebody's head, the star ruby rises (without a sound) and sparkles; healed (white), the opposite (dark)
SOUNDS = {0x67: 0, 0x14E: 1, 0x103: 2, 0x93: 3, 0x12C: 4, 0x92: 5, 0x8E: 6, 0x126: 8, 0xBB: 9}
LOCK, WAY, FITS, BITE, ROAR, VOICE, NOTE, RUBY, SPARKLE, HEALED, HARMED = range(11)
RIGHT_, UP_, LEFT_ = range(3)       # ("walk", direction, squares): who spoke walks; 0 squares: turns there


# the Titan of 183 gets his ruby: it rises from the party to him and sparkles; he turns away for four bites (to the right:
# the figure of the NES has no back), turns back, and walks off
TITAN = {0x2AFC: [("sound", RUBY)], 0x2B0C: [("walk", RIGHT_, 0)], 0x2B20: [("wait", 30)], 0x2B2C: [("wait", 30)], 0x2B38: [("wait", 30)], 0x2B44: [("wait", 65)],
         0x2B54: [("walk", LEFT_, 0)], 0x2B58: [("wait", 40)], 0x2B70: [], 0x2B78: [("walk", RIGHT_, 2)], 0x2B88: [], 0x2BA0: [("walk", UP_, 8)], 0x2BB0: [],
         0x2BE8: [("gone", 0)]}         # (the GBA notes at once that he is gone, but his figure stays until it has walked off)
MAP = [None]                # (the map whose scripts are read)
# commands of the GBA's scenes that need nothing here: closing the box and waiting for a button (every box does so by itself), the "!" (23), the fade
# (1B) and the end of a sound, which come with the sound here; pauses, steps, turns and things that are drawn: TITAN has them for the only scene
# that is made of them, happenings() for the elder of 172.  What is left is the party's own poses and looking around
LEFT_OUT = {0x04, 0x06, 0x09, 0x0B, 0x11, 0x12, 0x13, 0x14, 0x16, 0x18, 0x19, 0x1B, 0x1F, 0x20, 0x21, 0x23, 0x27, 0x2D, 0x2E, 0x2F, 0x30, 0x37, 0x60, 0x75, 0x76}


def gba_script(g, ev_, at, battle, fix=None):
    """the script of the GBA at this address (or of this event) in our commands.  Its pictures and pauses are left out (LEFT_OUT).
    battle: from a formation to its number here; fix {address: commands} instead of what is there"""
    u16, u32 = (lambda o: g[o] | g[o + 1] << 8), (lambda o: struct.unpack_from("<I", g, o)[0] & 0xFFFFFF)
    at = u32(G_EVENTS + 4 * (at - 0x2328)) if 0x2328 <= at < 0x2500 else at
    todo, done, out, L = [at], set(), [], lambda a: "L%X" % a
    while todo:
        o = todo.pop(0)
        if o in done:
            continue
        out.append((":", L(o)))
        while True:
            if o in done:
                out.append(("goto", L(o)))
                break
            done.add(o)
            if out[-1] != (":", L(o)):
                out.append((":", L(o)))
            op, n, a, b = g[o:o + 4]
            assert n >= 4 and n & 3 == 0, "%X" % o
            new = None
            if fix and o in fix:
                new = fix[o]
                if new[-1:] == [("end",)]:
                    out += new
                    break
            elif op == 0x05:
                new = [("text", u16(o + 2))]
            elif op == 0x29 and u16(o + 2) >= 0x100:
                new = [("text", u16(o + 2))]
            elif op == 0x2D and b == 8:
                new = [("set", a)]
            elif op == 0x2D and b == 9:
                new = [("clr", a)]
            elif op == 0x2D and b in (0x0A, 0x0B):                  # go there if the mark is not set (is set)
                new = [("if", a + (0x80 if b == 0x0A else 0), L(u32(o + 4)))]
                todo.append(u32(o + 4))
            elif op in (0xA2, 0x83, 0x8B, 0xA7):
                to = [u32(o + 4 + 4 * k) for k in range(3)]
                out.append(("switch", *map(L, to)))
                todo += to
                break
            elif op == 0x63:
                k = max(i for i, c in enumerate(out) if c[0] == "text")
                out[k] = "which" if a else "ask", out[k][1], L(u32(o + 4))
                todo.append(u32(o + 4))
            elif op == 0x37 and a == 0x02:                          # (the things the dwarfs give: theirs is mark n, and so on)
                new = [("if", 0x80 + b - 0x11 if b > 8 else 0x8A, L(u32(o + 4)))]
                todo.append(u32(o + 4))
            elif op == 0x98:
                new = [("battle", battle(u16(o + 4)))]
            elif op == 0x2B:
                new = [("battle", battle(a - 1))]
            elif op == 0x30 and a == 4:
                new = [("gone", b)]
            elif op == 0x30 and a in (3, 5):
                raise SystemExit("map %s, script at %X: somebody appears, and nothing here does that" % (MAP[0], o))
            elif op == 0x39 and a == 4:
                new = [("heal", b)]
            elif op == 0x11 and a == 0 and u16(o + 4) in SOUNDS:
                new = [("sound", SOUNDS[u16(o + 4)])]
                if new[0][1] == HEALED:                             # (the fade follows: 1B 08, 0 = to black, 2 = to white)
                    assert g[o + 8] == 0x1B and g[o + 10] in (0, 2), "%X" % o
                    new = [("sound", HEALED if g[o + 10] else HARMED)]
            elif op == 0x4C:
                new = [("next",)]
            elif op == 0x00:
                out.append(("end",))
                break
            elif op == 0x11 and a == 0 or op not in LEFT_OUT:       # (a sound, or a command, that nobody has looked at: not in silence)
                raise SystemExit("map %s, script at %X: %s has no place here (SOUNDS, LEFT_OUT)" % (MAP[0], o, g[o:o + n].hex(" ")))
            out += new or []
            o += n
    used = {x for c in out for x in c[1:] if isinstance(x, str) and c[0] != ":"}
    out = [c for c in out if c[0] != ":" or c[1] in used]
    while out and out[-1] == ("end",):
        out.pop()
    return ev_(*out)


CHASM_MSG = (0x35B, 0x35E, 0x357, 0x359, 0x35A, 0x35C, 0x35F, 0x367, 0x366, 0x36A, 0x36B, 0x368, 0x36E, 0x36F, 0x361, 0x360,
             0x362, 0x369, 0x371, 0x370, 0x365, 0x36C, 0x363, 0x36D, 0x372, 0x375, 0x358, 0x373, 0x364, 0x35D, 0x374, 0x376)


def ts_of(g, m):
    return struct.unpack_from("<I", g, G_MAPS + 32 * m + 4)[0]


def events(g, m):
    w = struct.unpack_from("<900H", g, struct.unpack_from("<I", g, G_OBJECTS + 4 * m)[0] & 0xFFFFFF)
    out, i = [], 5
    while w[i] != 0xFFFF:
        n = {2: 8}.get(w[i], 4)
        out.append(w[i:i + n])
        i += n
    return out


LEAVE_ASK = 0x2C7           # (set below: "You can return to the surface here...")
PALETTES = {                # colours of the people where the ones that are found do not do: two times black, a colour, a light one;
    150: ([0x0F, 0x28, 0x36, 0x0F, 0x15, 0x36], {0x1A: 0, 0x1C: 0, 0x1D: 0, 0x1E: 0, 0x85: 2, 0x5A: 2, 0xC7: 2}),       # and the bits
    164: ([0x0F, 0x16, 0x37, 0x0F, 0x13, 0x28], {0x2D: 2, 0x65: 1}),
    131: ([0x0F, 0x16, 0x37, 0x0F, 0x12, 0x37], {0x7F: 0, 0x80: 0, 0x81: 0, 0x82: 0, 0x83: 1}),
    188: ([0x0F, 0x28, 0x30, 0x0F, 0x2C, 0x30], {0x29: 2}),
    200: ([0x0F, 0x17, 0x37, 0x0F, 0x16, 0x36], {0x86: 2, 0x18: 1}),
}
DRAGONS = (0x168, 0x167, 0x16B, 0x169, 0x16A, 0x16C, 0x16D, 0x16F, 0x16E)       # one for each kind (0x213314)
# formations of the scripts, for each dungeon; the bosses before them
FIGHTS = ((), (), (0x109, *DRAGONS), (0x160, 0x170, 0x138, 0x7C, 0x7D))
FAIR = {3: 21, 8: 22, 13: 23, 14: 26, 19: 24, 24: 25, 44: 71, 45: 72, 4: 31, 9: 32, 15: 33, 16: 36, 20: 34, 25: 35, 46: 73, 47: 74,
        48: 7, 49: 17, 50: 67}      # GBA shop: the NES's (tools/dos_data.py)
INN, CLINIC = 58, 44


def happenings(g, n, d, ev, ev_, number):
    """what the events of map n do: exits (x, y, kind, a, b), looks (x, y, script), people (x, y, sprite, stands, condition, script),
    squares (condition, x, y, "shut" or "hidden"), what happens when one comes in.  number: of a map among the floors"""
    dun = DUNGEONS[d]
    MAP[0] = n
    u16s = lambda a, c: struct.unpack_from("<%dH" % c, g, a)

    def battle(k):
        if k in FIGHTS[d]:
            return len(dun["bosses"]) + FIGHTS[d].index(k)
        return dun["bosses"].index({18: 138, 19: 139, 20: 140, 21: 141, 22: 142, 23: 143, 24: 144}[k])
    exits, looks, people, squares, enter = [], [], [], [], 0
    p = struct.unpack_from("<I", g, G_WARPS + 8 * n)[0] & 0xFFFFFF
    W = [(w[0], w[2] >> 4, w[3] >> 4) for w in struct.iter_unpack("<IIHHIhh", g[p:p + 20 * 24])]
    asks = {e[2:4] for e in ev if e[0] == 1 and e[1] == 0x13CC}
    ghosts = lambda k: 0x404 + k
    over = {}                                               # the scripts of events that need more than their own commands
    self_gone = ("gone", 0xFF)
    talk = lambda e: gba_script(g, ev_, e, battle)
    if n == 150:                    # Gilgamesh: a die decides where.  Marks: 0 he is beaten, 1 a mermaid helps, 3 he is in the hollow; 4-6 doors are shut
        won = ("mark", 0), ("unmark", 4), ("unmark", 5), ("clr", 6), ("sound", LOCK), 0x3FF
        over[0x2425] = (("if", 0xD2, "go"), ("goto", "no"), (":", "go"), ("if", 0, "no"), 0x453, ("battle", battle(0x109)), *won, (":", "no"))
        over[0x2420] = (0x451, ("battle", battle(0x109)), *won)
        over[0x2421] = (("if", 0, "no"), ("sound", LOCK), 0x452, ("battle", battle(0x109)), *won, ("end",), (":", "no"), 0x402)
        enter = ev_(("switch", "a", "b", "c"), (":", "a"), ("mark", 5), ("mark", 6), ("end",), (":", "b"), ("mark", 4), ("mark", 5), ("mark", 6), ("end",),
                    (":", "c"), ("mark", 5), ("mark", 6))
        squares += [(SET(4), 0x0D, 0x19, "shut"), (SET(5), 0x2F, 0x18, "shut"), (SET(6), 0x37, 0x18, "shut")]
        opens = lambda k: {0x4E90: [("set", 1), ("clr", k), ("sound", LOCK)], 0x4FE4: [("set", 1), ("clr", k), ("sound", LOCK)]}
        for e, k in ((0x2413, 4), (0x2416, 5)):
            over[e] = gba_script(g, ev_, e, battle, opens(k))
        over[0x241B] = gba_script(g, ev_, 0x241B, battle, {0x5298: [("set", 3)], 0x529C: []})      # (she has seen the sword: only now he is there)
    if n == 157:
        over[0x2349] = (("speak", 0, u16s(0x21359C, 32)),)
    if n == 164:                    # marks: 14 the task is known, 15 done
        dragon = lambda m: (("if", 0x8E, "talk"), ("if", 0x0F, "talk"), ("fight", battle(DRAGONS[0])), self_gone, ("end",), (":", "talk"), m)
        for k, e in enumerate((0x234C, 0x23C3, 0x23C4, 0x23C5, 0x23C6)):
            over[e] = dragon(0x2A7 + k)
        over[0x234B] = (("if", 14, "again"), ("lines", 1), ("text", 0x2A3), ("sound", ROAR), ("set", 14), ("end",), (":", "again"), ("if", 15, "free"), ("check", 1, "left"),
                        0x2A5, ("set", 15), ("jingle", 1), 0x3FF, ("end",), (":", "free"), 0x2A6, ("end",),
                        (":", "left"), ("lines", 2, "one", "two", "three"), (":", "one"), 0x420, ("end",), (":", "two"), 0x41F, ("end",), (":", "three"), 0x2A4)
        squares += [(15, 0x0F, 0x20, "shut")]
    if n == 174:
        over[0x234A] = (("speak", 0, u16s(0x2135DC, 15)), ("battle", battle(0x160)), self_gone)
        over[0x234E] = (0x29A, ("battle", battle(0x170)), 0x29B, self_gone)
        over[0x234F] = (0x29C, ("battle", battle(0x138)), 0x29D, self_gone)
    if n == 176:
        done = ("allgone", 20, "no"), 0x41B, ("end",), (":", "no"), 0x41A
        over[0x233E] = (("speak", 0, u16s(0x213378, 18)), self_gone)
        over[0x233F] = (0x416, ("battle", battle(0x7C)), 0x417, self_gone)
        over[0x2340] = (0x418, ("battle", battle(0x7D)), 0x419, self_gone)
        over[0x2341] = done
        over[0x233D] = (("allgone", 20, "no"), ("next",), (":", "no"))
    if n == 182:
        for k in range(8):
            over[0x2343, k], over[0x2344, k + 8] = ((first_text(g, e), ("shop", FAIR[u16s(a, 8)[k]])) for e, a in ((0x2343, 0x213338), (0x2344, 0x213348)))
        msgs = u16s(0x213358, 16)
        for k in range(16):
            over[0x2345, k + 16] = (msgs[k],) if msgs[k] else ()
        for e, k in ((0x23C8, 50), (0x23C9, 49), (0x23CA, 48)):
            over[e] = (first_text(g, e), ("shop", FAIR[k]))
    if n in (134, 125):
        over[0x23F4] = over[0x233C] = (("shop", INN),)
    if n == 126:
        over[0x138A] = (("shop", CLINIC),)
    keeper = {134: INN, 125: INN, 126: CLINIC}.get(n)           # who stands behind the counter does the same as the counter
    if n == 183:                    # ten dwarfs, each of whom wants what another one has
        over[0] = (("deal", *(gba_script(g, ev_, e, battle) for e in range(0x2363, 0x236D))),)
        over[0x2362] = gba_script(g, ev_, 0x2362, battle, TITAN)
    if n == 188:
        over[0] = (("deal", *(gba_script(g, ev_, e, battle) for e in (*range(0x2351, 0x2360), *range(0x23F9, 0x2401)))),)
        over[0x2361] = (("if", 0x80, "no"), ("next",), (":", "no"))
        squares += [(0, 0x28, 0x1D, "hidden")]
    if n == 193:                    # marks: 1 asked, 2 and 3 the parts are given, 4 and 5 the party has them, 0 done
        part = lambda k: (0x2DA, ("if", 0x81, "no"), ("if", 0, "no"), ("if", 2 + k, "none"), ("if", 4 + k, "none"), ("set", 4 + k), 0x403, (":", "no"), ("end",),
                          (":", "none"), 0x402)
        no = (0x2DA, ("if", 0x81, "no"), ("if", 0, "no"), 0x402, (":", "no"))
        over[0] = (("deal", ev_(*part(0)), ev_(*part(1)), *[ev_(*no)] * 20),)
        over[0x236E] = (("if", 0x81, "first"), ("if", 0, "fine"), ("if", 0x84, "a"), ("goto", "give"), (":", "a"), ("if", 0x85, "b"), ("goto", "give"),
                        (":", "b"), ("if", 0x82, "c"), 0x2D5, ("end",), (":", "c"), ("if", 0x83, "first"), 0x2D5, ("end",),
                        (":", "first"), 0x2D4, ("set", 1), ("end",), (":", "fine"), 0x2D7, ("end",),
                        (":", "give"), ("sound", FITS), 0x41D, ("if", 0x84, "g"), ("clr", 4), ("set", 2), (":", "g"), ("if", 0x85, "h"), ("clr", 5), ("set", 3), (":", "h"),
                        ("if", 0x82, "one"), ("if", 0x83, "one"), ("set", 0), 0x2D6, ("sound", WAY), ("end",), (":", "one"), 0x2D5)
        over[0x236F] = (("if", 0x81, "a"), ("if", 0, "b"), 0x401, ("end",), (":", "a"), 0x2D8, ("end",), (":", "b"), 0x2D9)
        over[0x236D] = (("if", 0x80, "no"), ("next",), (":", "no"))
        squares += [(0, 0x15, 0x14, "hidden")]
    if n == 200:                    # marks: 14 the task is known, 15 done
        beaver = (("if", 0x8E, "talk"), ("if", 0x0F, "talk"), ("if", 0x30, "placed"), ("which", 0x2EA, "left"), ("side", 2), ("end",), (":", "left"), ("side", 1), ("end",),
                  (":", "placed"), ("ask", 0x426, "no"), ("side", 0), (":", "no"), ("end",), (":", "talk"), ("speak", 0, u16s(0x212FE8, 30)))
        over[0x2346] = beaver
        over[0x2347] = (("if", 14, "again"), ("lines", 0), 0x2EB, ("set", 14), ("end",), (":", "again"), ("if", 15, "thanks"), ("lines", 0), ("ask", 0x2EC, "no"), 0x2ED,
                        ("check", 0, "wrong"), ("set", 15), 0x2EE, ("sound", WAY), (":", "thanks"), 0x2F0, (":", "no"), ("end",), (":", "wrong"), 0x2EF, ("home",))
        over[0x2348] = (("if", 0x8F, "no"), ("next",), (":", "no"))
        squares += [(15, 0x18, 0x17, "hidden")]
    if n == 131:                    # hide-and-seek; marks: 1 asked, 2 found, 3 done.  Three lists of three messages for each child
        lists = [u16s(a, 96) for a in (0x2137FC, 0x2138BC, 0x21397C)]
        right = struct.unpack_from("<3I", g, 0x213A3C)
        for k in range(32):
            t = [x[3 * k:3 * k + 3] for x in lists]
            if len({y for x in t for y in x}) == 1:
                over[0x23C1, k] = (t[0][0],)
                continue
            c = [("switch", "a", "b", "c")]
            for i, l in enumerate("abc"):
                c += [(":", l), ("if", 0x83, l + "2"), t[i][2], ("end",), (":", l + "2"), ("if", 0x82, l + "1"), t[i][2], ("end",), (":", l + "1"), ("if", 0x81, l + "0"), t[i][1]]
                c += [("set", 2)] if right[i] == k else []
                c += [("end",), (":", l + "0"), t[i][0], ("end",)]
            over[0x23C1, k] = tuple(c)
    if n == 209:
        over[0x23C2] = (("if", 0x83, "a"), ("end",), (":", "a"), ("if", 0x82, "b"), 0x3A7, 0x3A8, ("sound", WAY), ("set", 3), ("end",), (":", "b"), ("switch", "x", "y", "z"),
                        (":", "x"), 0x3A4, ("goto", "on"), (":", "y"), 0x3A5, ("goto", "on"), (":", "z"), 0x3A6, (":", "on"), ("set", 1))
        over[0x23C7] = (("if", 0x83, "no"), ("next",), (":", "no"))
        squares += [(3, 0x12, 0x06, "hidden")]
    if n == 161:                    # three stairs: only one of them leads on
        for k in range(3):
            over[0x242C + k] = (("if", 0x50 + k, "no"), ("next",), (":", "no"))
    if n == 172:
        over[0x2390] = (("if", 0x81, "a"), 0x2B4, ("end",), (":", "a"), ("if", 0x80, "b"), 0x2AD, ("end",), (":", "b"), 0x2AC, ("walk", UP_, 2), ("walk", LEFT_, 1), ("set", 0))
        squares += [(0, 0x1B, 0x23, "wall")]
    if n == 127:
        over[0x233A] = (0x297, ("battle", battle(23)), ("set", 1), 0x400)
    if n in (170, 171, 173, 151):
        e, m, k = {170: (0x2338, 0x295, 21), 171: (0x2339, 0x296, 22), 173: (0x233B, 0x298, 24), 151: (0x2337, 0x292, 20)}[n]
        over[e] = (m, ("set", 0), ("battle", battle(k)))
    count = -1
    for e in ev:
        t, k, x, y = e[:4]
        if t == 1 and k == 0xF9E:
            sc = {161: over.get({(0x11, 0x16): 0x242C, (0x15, 0x13): 0x242D, (0x0C, 0x0D): 0x242E}.get((x, y))), 176: over.get(0x233D), 188: over.get(0x2361),
                  193: over.get(0x236D), 200: over.get(0x2348), 209: over.get(0x23C7)}.get(n)
            exits.append((x, y, SCRIPT, "<" + ev_(*sc), ">" + ev_(*sc)) if sc else (x, y, NEXT, 0, 0))
        elif t == 1 and 0 < k < 0x100:
            m, u, v = W[k - 1]
            if m == 0 and (x, y) in asks:
                sc = ev_(("ask", first_text(g, 0x13CC), "no"), ("leave",), (":", "no"))
                exits.append((x, y, SCRIPT, "<" + sc, ">" + sc))
            elif m == 0:
                exits.append((x, y, LEAVE, 0, 0))
            elif m == n:
                exits.append((x, y, GOTO, u, v))
            else:
                exits.append((x, y, FLOOR_, number(m), (m, u, v)))
        elif t == 1 and k in over:
            exits.append((x, y, SCRIPT, "<" + ev_(*over[k]), ">" + ev_(*over[k])))
        elif t == 2:
            count += 1
            sc = over.get((k, count), over.get(k))
            if sc is None:
                sc = talk(k) if k >= 0x2328 else ()
            cond = {(150, 0x2420): SET(3), (150, 0x2421): 0x51}.get((n, k), ALWAYS)
            if n in (170, 171, 173, 151):
                cond = 0
            if n == 127:
                cond = 1
            if keeper and not people:
                sc = (("shop", keeper),)
            people.append((x, y, e[4], e[5] == 0 or n == 150 and e[4] in (0x5A, 0xC7), cond, sc if isinstance(sc, str) else ev_(*sc)))
        elif t == 4 and k:
            if n == 172:
                looks.append((x, y, talk(k)))
            elif k in over:
                looks.append((x, y, ev_(*over[k])))
            elif n in (150, 164):
                looks.append((x, y, ev_(0x133)))
    exits = list({e[:2]: e for e in reversed(exits)}.values())[::-1]        # (a stair can have an event of its own as well)
    if n == 127:                    # the train is beaten: the village on the other side is alive
        i = next(i for i, e in enumerate(exits) if e[:2] == (0x25, 0x38))
        a, b = ((number(m), (m, u, v)) for m, u, v in ((172, 27, 36), (128, 27, 36)))
        exits[i] = (0x25, 0x38, SCRIPT, "TRAIN", (a, b))
    if n == 172:                    # the elder steps aside when he has asked for help: he stands in the only way
        i = next(i for i, p in enumerate(people) if p[:2] == (0x1B, 0x28))
        people[i] = (*people[i][:4], 0, people[i][5])
        people.append((0x1A, 0x26, *people[i][2:4], SET(0), people[i][5]))
    if n == 153:                    # five gardens: two ways through them, and dancers in each
        routes = {(0x1B, 0x10): ((0x2E, 0x12), (0x2E, 0x12), (0x52, 9), (0x52, 9)), (0x37, 0x12): ((0x71, 9), (0x94, 9), (0x71, 9), (0x94, 9)),
                  (0x52, 0x11): ((0x71, 9), (0x94, 9), (0x71, 9), (0x94, 9))}
        exits = [(x, y, SCRIPT, "ROUTES", r) for (x, y), r in routes.items()] + [e for e in exits if e[2] == NEXT]
        # the GBA has up to 32 of them in a garden; here so many that four stand side by side at most (the NES shows no more), and
        # they share what there is to say
        o, crowd = 0x5458, [[]]
        while o < 0x5FCC:
            if g[o] == 0x13 and g[o + 1] == 12:             # sprite, number, what it says, place
                if crowd[-1] and not g[o + 3]:
                    crowd.append([])
                e, _, x, y = struct.unpack_from("<4H", g, o + 4)
                crowd[-1].append((x, y, first_text(g, e)))
            o += g[o + 1] if g[o + 1] > 3 and not g[o + 1] & 3 else 4
        assert [len(c) for c in crowd] == [32, 24, 21, 15, 1]
        for all_, step in zip(crowd, (4, 2, 2, 1, 1)):
            here_ = all_[::step]
            for k, (x, y, _) in enumerate(here_):
                m = [all_[i][2] for i in range(len(all_)) if i // step == k]
                people.append((x, y, 0x35, False, ALWAYS, ev_(m[0]) if len(m) == 1 else ev_(("rnd", *["t%d" % i for i in range(len(m))]), *(
                    c for i, q in enumerate(m) for c in ((":", "t%d" % i), q, ("end",))))))
    return exits, looks, people, squares, enter


def first_text(g, e):
    """the first message of event e"""
    bases = ((0x2328, G_EVENTS), (0x1F40, 0x73A0), (0x1388, 0x7788), (0xFA0, 0x7900))
    o = next(struct.unpack_from("<I", g, b + 4 * (e - a))[0] & 0xFFFFFF for a, b in bases if e >= a)
    while g[o] != 5:
        o += g[o + 1]
    return g[o + 2] | g[o + 3] << 8


def floors(g, prg):
    """all floors, as dictionaries.  objects: number, place, flags, condition, script; exits: place, kind, two numbers;
    squares: condition, place, tile; looks: place, script.  And the scripts"""
    out, ev_ = [], Scripts()
    ORB_ = lambda x, y, k, script: (ORB, x, y, STAY | ROOM_, k, script)
    maps = [m for d in DUNGEONS for m in d["maps"]] + [SCENE]
    ways_in = {}                                        # map: the places where one comes in from another floor

    def where(m, x=None, y=None):
        """the number of map m; with a place: that of the start there"""
        if x is None:
            return maps.index(m)
        l = ways_in.setdefault(m, [])
        if (x, y) not in l:
            l.append((x, y))
        return l.index((x, y))
    for n in maps:
        m = Map(g, n)
        ne, nc = g[G_FLOORS + 12 * n + 1], g[G_FLOORS + 12 * n + 2]
        pe, pc = (x & 0xFFFFFF for x in struct.unpack_from("<2I", g, G_FLOORS + 12 * n + 4))
        f = dict(n=n, set="cave", starts=[], exits=[], chests=[], objects=[], squares=[], looks=[], more=[], enter=0, counts=g[G_FLOORS + 12 * n] if n >= 135 else 0, shift=(0, 0))
        if f["counts"] and not struct.unpack_from("<I", g, G_COUNTS + 4 * f["counts"])[0]:
            f["counts"] = 0
        ev = events(g, n)
        assert all(e[0] in (1, 2, 3, 4, 5) for e in ev), "map %d: an entry of an unknown kind" % n        # (a step, a person, a chest, a thing, a shop)
        if n >= 135:
            f["starts"] = [tuple(v >> 4 for v in struct.unpack_from("<2H", g, pe + 12 * k + 4)) for k in range(ne)]
            f["chests"] = [tuple(g[pc + 4 * k:pc + 4 * k + 2]) for k in range(min(nc, 8))]     # (a bit for each)
        f["exits"] = [(e[2], e[3], NEXT, 0, 0) for e in ev if e[0] == 1 and e[1] == 0xF9E]
        ox = oy = 0
        stairs = STAIRS
        if n == 138:
            f["set"], ox, oy = "forest", -2, 0
            t = forest(m, ox, oy, (80, 80))             # (its 67 x 65 squares need the room)
            # 32 soldiers: who speaks to one has a battle of this floor, then he is gone
            f["objects"] = [(0x300 + e[4], e[2], e[3], STAY if e[5] == 0 else 0, ALWAYS, ev_(("wild",), ("gone", 0xFF))) for e in ev if e[0] == 2]
        elif n == 139:
            f["set"] = "desert"
            t = desert(m)
        elif n == SCENE or n >= 122 and n < 210 and n not in range(135, 150):
            t = other(g, prg, f, m, n, ev, ev_, where)
            ox = oy = 0
        elif n in WORLDS:
            f["set"] = "world"
            K, pts, docks = world(g, prg, n)
            W, H = len(K[0]), len(K)
            wood = lambda x, y: K[y % H][x % W] == "wood"
            K = [["grass" if wood(x, y) and not any(wood(x + a, y + b) for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))) else K[y][x]
                  for x in range(W)] for y in range(H)]             # (a tree alone does not look like one)
            for x, y in docks:
                assert K[y + 1][x] == "sea", (n, x, y)
                K[y][x] = "dock"
            f["starts"], f["exits"], thule, oasis, f["chests"] = pts[:1], [(*pts[1], NEXT, 0, 0)], pts[2], pts[3], pts[4:]
            step = lambda p: [((p[0] + a) % W, (p[1] + b) % H) for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))]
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
            # Thule tells of it; then the palm of the oasis brings up the airship (where: in its script, behind 13 0C)
            palm = next(e[1] for e in ev if e[0] == 2 and (e[2], e[3]) == oasis)
            o = struct.unpack_from("<I", g, G_EVENTS + 4 * (palm - 0x2328))[0] & 0xFFFFFF
            while g[o] != 0x13:
                o += g[o + 1]
            air = struct.unpack_from("<2H", g, o + 8)
            assert kind(air) in ("sand", "grass"), (n, air, kind(air))
            f["kinds"], f["more"] = K, [ship, air]
            f["objects"] = [(SAILOR, *thule, STAY, ALWAYS, ev_(0x299, ("set", 0))),
                            (0x37E, *oasis, STAY, ALWAYS, ev_(("if", 0x80, "no"), ("if", 1, "no"), ("set", 1), ("air",), ("jingle", 1), 0x270, (":", "no")))]
            t = quiet(m, K, world_tiles(K))
        else:
            shut = {(e[2], e[3]) for e in ev if e[0] == 4 and e[1] == 0}        # (nobody can step on these: other())
            m.a, m.solid = [[0xF000 if (x, y) in shut else a for x, a in enumerate(r)] for y, r in enumerate(m.a)], shut
            ox, oy = (8, 5) if n < 142 and n != 121 else (0, 0)
            style = STYLES.get(ts_of(g, n), STYLES[0x0D])
            f["set"], f["style"] = style[0], style
            void = {}
            for y in range(m.h):
                for x in range(m.w):
                    if not m.a[y][x]:
                        void[m.t[y][x]] = void.get(m.t[y][x], 0) + 1
            void = max(void, key=void.get)
            # (the outside has the attribute 0; stairs, and the rubble of the ruins, have it too)
            m.a = [[3 if not a and v != void else a for a, v in zip(r, q)] for r, q in zip(m.a, m.t)]
            size = 64, 64
            if m.w > 60 or m.h > 60:                    # only what is there
                xs = [x for x in range(m.w) if any(r[x] for r in m.a)]
                ys = [y for y in range(m.h) if any(m.a[y])]
                ox, oy, size = 4 - xs[0], 4 - ys[0], room(xs[-1] - xs[0] + 1, ys[-1] - ys[0] + 1)
            t, rooms, floor = cave(m, ox, oy, size, style, ts_of(g, n))
            VOID = style[3]
            f["rooms"] = rooms
            if n == 120:
                f["exits"] = [(11, 5, NEXT, 0, 0), (11, 28, LEAVE, 0, 0)]
                f["starts"] = [(11, 26)]
                f["objects"] = [(DWARF, 8, 10, STAY, ALWAYS, ev_(("if", SHINES, "shut"), 0x281, ("end",), (":", "shut"), 0x280)), (SEAL, 11, 6, STAY, DARK, ev_(0x3FB))]
                for y in range(29, m.h + 1):
                    for x in range(m.w):
                        t[y + oy][x + ox] = WALL if y == 29 and 10 <= x <= 12 else VOID
            elif n == 121:
                ox, oy = 0, 0
                f["exits"] = [(11, 5, NEXT, 0, 0), (11, 30, LEAVE, 0, 0)]
                f["starts"] = [(11, 28)]
                f["objects"] = [(ELF, 9, 10, STAY, ALWAYS, ev_(("if", SHINES, "shut"), 0x283, ("end",), (":", "shut"), 0x282)), (SEAL, 11, 6, STAY, DARK, ev_(0x3FC))]
                for y in range(31, m.h + 1):
                    for x in range(m.w):
                        t[y][x] = WALL if y == 31 and 10 <= x <= 12 else VOID
            elif n == 135:
                f["exits"] = [(8, 6, GOTO, 16, 20), (24, 6, GOTO, 16, 20), (10, 29, GOTO, 16, 20), (22, 29, GOTO, 16, 20), (16, 18, LEAVE, 0, 0)]
                f["chests"] = [(25, 9)]
                f["objects"] = [ORB_(x, y, k, ev_(0x288 + k, ("set", k), ("battle", k))) for k, (x, y) in enumerate(((22, 32), (10, 32), (24, 9), (8, 9)))]
                f["squares"] = [(SET(k), x, y, SEALED) for k, (x, y) in enumerate(((22, 36), (10, 36), (24, 13), (8, 13)))]
            elif n == 140:
                f["exits"] = [(14, 8, GOTO, 27, 40), (14, 31, GOTO, 27, 40), (27, 30, LEAVE, 0, 0), (26, 35, NEXT, 0, 0)]
                f["objects"] = [ORB_(14, 10, 0, ev_(0x28C, ("set", 0), ("battle", 0), 0x28D, ("battle", 4))), ORB_(14, 33, 1, ev_(0x28E, ("set", 1), ("battle", 1)))]
                f["squares"] = [(SET(0), 14, 16, SEALED), (SET(1), 14, 39, SEALED)]
            elif n == 141:
                f["exits"] = [(40, 17, GOTO, 43, 11), (14, 17, GOTO, 43, 11), (41, 6, LEAVE, 0, 0)]
                f["chests"] = [(15, 19)]
                f["objects"] = [ORB_(40, 19, 0, ev_(0x28F, ("set", 0), ("battle", 2))), ORB_(14, 19, 1, ev_(0x290, ("set", 1), ("battle", 3)))]
                f["squares"] = [(SET(0), 40, 25, SEALED), (SET(1), 14, 25, SEALED)]
            elif n == 144:
                f["objects"] = None                     # (their places follow below)
            elif n == 142:
                f["objects"] = None
        if f["objects"] is None:                        # the many: the same squares of floor, as far as they still are there
            free = [(x, y) for y in range(m.h) for x in range(m.w) if m.at(x, y) == 3 and all(m.at(x + a, y + b) & 3 == 3 for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)))]
            who = [e for e in ev if e[0] == 2]
            taken, f["objects"] = set(f["starts"] + f["chests"] + [f["exits"][0][:2]]), []
            for k, e in enumerate(who):
                x, y = e[2:4]
                p = min((q for q in free if q not in taken and all(abs(q[0] - a) + abs(q[1] - b) > 2 for a, b in f["starts"] + [f["exits"][0][:2]])),
                        key=lambda q: (q[0] - x) ** 2 + (q[1] - y) ** 2)
                taken.add(p)
                f["objects"].append((PEOPLE[e[4]], *p, 0, ALWAYS, ev_(0x4C if e[4] == 0x25 else CHASM_MSG[k])))
        if "done" not in f:
            mv = lambda x, y: ((x + ox) % len(t[0]), (y + oy) % len(t))
            f["starts"] = [mv(*p) for p in f["starts"]]
            f["chests"] = [mv(*p) for p in f["chests"]]
            f["squares"] = [(c, *mv(x, y), q) for c, x, y, q in f["squares"]]
            f["looks"] = [(*mv(x, y), q) for x, y, q in f["looks"]]
            f["exits"] = [(*mv(x, y), a, *(mv(u, v) if a == GOTO else (u, v))) for x, y, a, u, v in f["exits"]]
            f["objects"] = [(o, *mv(x, y), r, c, e) for o, x, y, r, c, e in f["objects"]]
            for x, y, a, _, _ in f["exits"]:
                if n in (120, 121):
                    t[y][x] = GATE if a == NEXT else OUT
                elif n in (135, 140, 141):
                    t[y][x] = CRATER if a != NEXT else R_STAIRS
                else:
                    t[y][x] = STAIRS
        f["tiles"] = t
        out.append(f)
    finish(g, prg, out)
    # the ways between floors: which start of the other one
    at = {f["n"]: f for f in out}
    for f in out:
        for i, e in enumerate(f["exits"]):
            if e[2] == FLOOR_:
                f["exits"][i] = *e[:4], where(*e[4])
            elif e[3] == "TRAIN":
                (a, p), (b, q) = e[4]
                sc = ev_(("if", 0x81, "still"), ("place", b, where(*q)), ("end",), (":", "still"), ("place", a, 1 + where(*p)))
                f["exits"][i] = *e[:3], "<" + sc, ">" + sc
            elif e[3] == "ROUTES":
                sc = ev_(("switch", *"abcd"), *(c for l, (x, y) in zip("abcd", e[4]) for c in ((":", l), ("place", where(f["n"]), 1 + where(f["n"], x, y)), ("end",))))
                f["exits"][i] = *e[:3], "<" + sc, ">" + sc
    both = {m for m in ways_in if m >= 135}             # the start from the floor above comes first, then those from other maps
    for m, l in ways_in.items():
        f = at[m]
        dx, dy = f["shift"]
        assert m < 135 or len(f["starts"]) == 1, m
        f["starts"] = (f["starts"] if m in both else []) + [(x + dx, y + dy) for x, y in l]
        f["first"] = m in both
    for f in out:
        for i, e in enumerate(f["exits"]):
            if e[2] == FLOOR_ and maps[e[3]] in both:
                f["exits"][i] = *e[:4], e[4] + 1
    dress(g, prg, out)
    return out, ev_


def scene(g, ev, ev_, where):
    """the bridge is built: on the left half of the map it is broken and ten men work on it, on the right half it is done and they look at it.
    Their leader is where else the party is (LEADER: his picture).  Mark 0: the second half.  An odd wait: the hammers are faster (C_Wait)"""
    men = [e for e in ev if e[0] == 2 and e[4] == 0x0D]
    o = struct.unpack_from("<I", g, 0x7788 + 4 * (0x1392 - 0x1388))[0] & 0xFFFFFF
    after = {}                                          # where they stand then: 45 08 number 00 x 00 y 00
    while len(after) < len(men):
        if g[o:o + 2] == b"\x45\x08" and 0 < g[o + 2] <= len(men):
            after[g[o + 2]] = g[o + 4], g[o + 6]
        o += g[o + 1]
    say = ev_()
    people = [(e[2], e[3], e[4], False, 0, say) for e in men] + [(*after[k + 1], e[4], True, SET(0), say) for k, e in enumerate(men)]
    enter = ev_(("if", 0, "done"), ("wait", 90), 0x260, ("wait", 250), ("wait", 251), ("mark", 0), ("place", where(SCENE), 1),
                (":", "done"), ("wait", 100), 0x265, ("wait", 60), 0x266, ("wait", 60), ("leave",))
    return [], [], people, [], enter


def outside(m, places):
    """the squares that can be walked on but not be reached from these places, and that look like none of those that can: the sky around the
    Flying Fortress, the black around the Chaos Shrine"""
    ok = lambda x, y: 0 <= x < m.w and 0 <= y < m.h and walkable(m, x, y)
    near = lambda x, y: [(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)]
    seen = {q for p in places for q in [tuple(p), *near(*p)] if ok(*q)}
    todo = list(seen)
    while todo:
        for q in near(*todo.pop()):
            if q not in seen and ok(*q):
                seen.add(q)
                todo.append(q)
    look = {m.t[y][x] for x, y in seen}
    return {(x, y) for y in range(m.h) for x in range(m.w) if (x, y) not in seen and ok(x, y) and m.t[y][x] not in look}


def other(g, prg, f, m, n, ev, ev_, where):
    """a floor of Lifespring Grotto or Whisperwind Cove; returns its tiles"""
    d = next((i for i, q in enumerate(DUNGEONS) if n in q["maps"]), 0)
    f["exits"], f["looks"], people, squares, f["enter"] = happenings(g, n, d, ev, ev_, where) if n != SCENE else scene(g, ev, ev_, where)
    if n == SCENE:
        f["starts"], f["first"] = [(7, 13), (22, 13)], True
    if n == 123:
        f["exits"] = [e for e in f["exits"] if e[2] != NEXT] + [(11, 6, NEXT, 0, 0)]
    if n < 135 and n in (122, 123):
        f["starts"] = [{122: (11, 18), 123: (11, 39)}[n]]
        f["looks"] = []
        # who tells about it, and what shuts the way
        shut, open_, plate = {122: (0x284, 0x285, 0x3FD), 123: (0x286, 0x287, 0x3FE)}[n]
        people = [(*p[:4], ALWAYS if i == 0 else DARK, ev_(("if", SHINES, "shut"), open_, ("end",), (":", "shut"), shut) if i == 0 else ev_(plate)) for i, p in enumerate(people)]
        seal = people[1]
        people[1] = (seal[0], f["exits"][-1][1] + 1, *seal[2:])
    f["chests"] += [e[2:4] for e in ev if e[0] == 3]
    f["battles"] = table(g, n) is not None
    ts = ts_of(g, n)
    steps = {e[:2] for e in f["exits"]}
    # entries of kind 4 without an event: graves, furniture, statues.  Nobody can step on them (tried in the GBA game; up to build 31 one could)
    solid = {(e[2], e[3]) for e in ev if e[0] == 4 and e[1] == 0} - steps if n != SCENE else set()
    m.a, m.solid = [[0xF000 if (x, y) in solid else a for x, a in enumerate(r)] for y, r in enumerate(m.a)], solid
    if n == LONE:                                       # a world, too, but without ships
        K = [[BY_ATTRIBUTE.get(a, "grass") for a in r] for r in m.a]
        w, h = room(m.w, m.h)
        K = [r + ["sea"] * (w - m.w) for r in K] + [["sea"] * w] * (h - m.h)
        f["set"], f["kinds"], ox, oy = "world", K, 0, 0
        t = quiet(m, K, world_tiles(K))
        for x, y, *_ in f["exits"]:
            t[y][x] = STAIRS
        room_ = lambda x, y: 0
    elif ts in STYLES:
        style = STYLES[ts]
        f["set"], f["style"] = style[0], style
        void = Counter(m.t[y][x] for y in range(m.h) for x in range(m.w) if not m.a[y][x])
        void = max(void, key=void.get)
        m.a = [[3 if not a and v != void else a for a, v in zip(r, q)] for r, q in zip(m.a, m.t)]
        # (what a person or a chest stands on is not floor in the GBA's words: with the squares beside it)
        sky = outside(m, f["starts"] + [e[:2] for e in f["exits"]] + [e[3:5] for e in f["exits"] if e[2] == GOTO] + f["chests"] + [p[:2] for p in people]
                      + [q[1:3] for q in squares] + [q[:2] for q in f["looks"]])
        m.a = [[0 if (x, y) in sky else a for x, a in enumerate(r)] for y, r in enumerate(m.a)]
        size = room(m.w + 4, m.h + 4)
        ox, oy = 2, 2
        t, f["rooms"], _ = cave(m, ox, oy, size, style, ts_of(g, n))
        w, h = size
        look = {"shut": SEALED, "hidden": style[4], "wall": SEALED, "way": style[4]}
        for x, y, a, *_ in f["exits"]:
            q = t[y + oy][x + ox]
            t[y + oy][x + ox] = R_STAIRS if q == style[6] else STAIRS
        f["squares"] = [(c, x + ox, y + oy, look[k]) for c, x, y, k in squares]
        room_ = lambda x, y: ROOM_ if t[y][x] in (style[6], R_CHEST, R_STAIRS) else 0
    else:
        ox = oy = 0
        if f["looks"]:                                  # (counters, a door that is shut: one speaks over them, and does not walk there)
            m.a = [list(r) for r in m.a]
            for x, y, _ in f["looks"]:
                m.a[y][x] = 0xF000
        t, f["late"] = [[0] * 4096] * 4096, (m, steps, squares)     # (its set is made with those of the others: finish)
        room_ = lambda x, y: 0
    f["shift"], f["done"] = (ox, oy), True
    mv = lambda x, y: (x + ox, y + oy)
    f["starts"] = [mv(*p) for p in f["starts"]]
    f["chests"] = [mv(*p) for p in f["chests"]]
    f["looks"] = [(*mv(x, y), q) for x, y, q in f["looks"]]
    f["exits"] = [(*mv(x, y), a if a != GOTO or room_(*mv(u, v)) else OPEN, *(mv(u, v) if a == GOTO else (u, v))) for x, y, a, u, v in f["exits"]]
    f["objects"] = [(0x300 + w, *mv(x, y), (STAY if stands else 0) | room_(x + ox, y + oy), c, e) for x, y, w, stands, c, e in people]
    if n == 200:
        f["more"] = [mv(13, 16), mv(31, 17)]
    return t


def finish(g, prg, out):
    """the floors with art of their own; those with the same squares share a set"""
    groups = {}
    for f in out:
        if "late" in f:
            groups.setdefault(ts_of(g, f["n"]), []).append(f)
    for k, fs in enumerate(groups.values()):
        art(g, prg, [(f, *f["late"][:2]) for f in fs])
        for f in fs:
            m, steps, squares = f.pop("late")
            f["set"] = len(SETS) + k
            f["squares"] = [(c, x, y, f["num"][nearby(m, f, x, y, steps, "wall" if q in ("shut", "wall") else "battle" if f["battles"] else "way")]) for c, x, y, q in squares]
    return [fs[0]["art"] for fs in groups.values()]


def nearby(m, f, x, y, steps, kind):
    """a square of this kind next to (x, y)"""
    for r in range(1, 12):
        for b in range(-r, r + 1):
            for a in range(-r, r + 1):
                if 0 <= x + a < m.w and 0 <= y + b < m.h and (x + a, y + b) not in steps and walkable(m, x + a, y + b) == (kind != "wall"):
                    k = f["same"].get((m.t[y + b][x + a], kind)) or kind == "battle" and f["same"].get((m.t[y + b][x + a], "way"))
                    if k:
                        return k
    raise ValueError((f["n"], x, y))


def dress(g, prg, out):
    """the people as the game has them: records of 8, their pictures and colours"""
    import soc_people
    for f in out:
        old = [e for e in events(g, f["n"]) if e[0] == 2 and e[1]] if f["n"] < 150 or f["n"] > 209 else []
        who = [o[0] if o[0] >= 0x300 else None for o in f["objects"]]
        if f["set"] == "world":
            sprites = {0x45: 1, 0x7E: 1}
            who = [0x45, 0x7E]
        elif None in who:                               # (the first two dungeons: numbers of the NES)
            back = {SEAL: 0x67 + f["n"] - 120, ORB: 0x7C, DWARF: 0x19, ELF: 0x30, BAT: 0x25, SAILOR: 0x45, **{v: k for k, v in PEOPLE.items()}}
            who = [back[o[0]] for o in f["objects"]]
            sprites = Counter(who)
        else:
            who = [o[0] - 0x300 for o in f["objects"]]
            sprites = Counter(who)
        pics, of, pal, bits = soc_people.floor(g, lz, sprites)
        if f["n"] in PALETTES:
            pal, bits = PALETTES[f["n"]]
        first = 6 if f["set"] == "world" else 0
        f["pics"] = tuple([0] * first + [c for _, c in pics] + [0] * (15 - first - len(pics)))
        f["pal"] = pal
        f["people"] = [(of[w] + first << 4 | bits[w], pics[of[w]][0], *o[1:]) for w, o in zip(who, f["objects"])]


def warn(ok, what):
    if not ok:
        print(what)


def ways(f, prop):
    """can one walk from every start to every exit and chest?  (the worlds: test/t_soul.py)"""
    T = f["tiles"]
    ok = lambda p: not (prop[2 * T[p[1]][p[0]]] & 1 and prop[2 * T[p[1]][p[0]]] & 0x1E != 2)
    W, H = len(T[0]), len(T)
    step = lambda p: [((p[0] + a) % W, (p[1] + b) % H) for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))]
    if f["n"] >= 122 and f["n"] < 135 or f["n"] in (153, 164, 150, 209, 182, 193, LONE):         # (linked maps, and floors in parts)
        return
    for s in f["starts"]:
        seen, todo = {s}, [s]
        while todo:
            for q in step(todo.pop()):
                if q not in seen and q not in f["chests"] and ok(q):
                    seen.add(q)
                    todo.append(q)
        inside = {e[3:5] for e in f["exits"] if e[2] == GOTO}
        for e in f["exits"]:
            warn(e[:2] in seen or inside, "floor %d: no way from %s to %s" % (f["n"], s, e))
        for c in f["chests"]:
            warn(any(q in seen for q in step(c)), "floor %d: no way from %s to the chest at %s" % (f["n"], s, c))


# where there is room for floors, sets and pictures: bank, bytes (the assembler says if it was too much)
ROOM_IN = {0x1A: 16340, 0x1B: 16370, 0x06: 15180, 0x15: 6040, 0x05: 6055, 0x13: 6290, 0x16: 5800, 0x14: 0, 0x2A: 1190, 0x1C: 7240, 0x0A: 0x1B00, 0x10: 1580,
           0x1D: 3780, 0x1E: 3520, 0x19: 12700, 0x18: 7900, 0x12: 1440, 0x0C: 1130, 0x0F: 1130, 0x0B: 1220, 0x17: 840, 0x04: 480, 0x0E: 660}


def rows(plane):
    """8 rows of a picture: a bit for each (1 = a new one), and the new ones"""
    new = [k for k in range(8) if plane[k] != (plane[k - 1] if k else 0)]
    return bytes([sum(128 >> k for k in new)] + [plane[k] for k in new])


class Chunks:
    """pieces of data for wherever there is room, with a label each"""
    def __init__(s):
        s.all = []

    def add(s, label, data):
        s.all.append((label, bytes(data)))

    def out(s, put):
        room, lines, blob, missing, names = dict(ROOM_IN), [], bytearray(), 0, []
        for label, data in sorted(s.all, key=lambda c: -len(c[1])):
            bank = max((b for b in room if room[b] >= len(data)), key=lambda b: (room[b] >= 8000, -room[b]), default=None)
            if bank is None:
                missing += len(data)
                continue
            room[bank] -= len(data)
            this = [".export %s" % label, '%s: .incbin "gba/soc_chunks.bin", %d, %d' % (label, len(blob), len(data))]
            if bank == 0x0A:                                # (between the names: src/data_banks.asm)
                names += this
            else:
                lines += ['.segment "BANK_%02X"' % (bank & 0x1F)] + this
            blob += data
        assert not missing, "%d bytes too much of %d; left: %s" % (missing, sum(len(c[1]) for c in s.all), room)
        put("soc_chunks.bin", blob)
        put("soc_names.inc", "\n".join(names + ["    .res %d, $FF" % room[0x0A], ""]).encode())
        put("soc_chunks.inc", "\n".join(lines).encode() + b"\n")
        print("floors and sets: %d bytes; room left: %s" % (len(blob), " ".join("%02X:%d" % x for x in room.items())))


# the music of the GBA's floors as the NES has it: castle, world, sea shrine, ice, town, houses, Matoya's cave, Temple of Fiends, marsh, earth, sky castle...
TRACK = {0x03: 0x48, 0x04: 0x44, 0x05: 0x4C, 0x06: 0x4A, 0x07: 0x47, 0x08: 0x4F, 0x09: 0x4F, 0x0A: 0x45, 0x0B: 0x4E, 0x0C: 0x4B, 0x0F: 0x49, 0x10: 0x4D,
         0x14: 0x52, 0x16: 0x64, 0x1E: 0x68, 0x1F: 0x66}


def build(g, prg, put, where):
    # when battles start: the row of each floor (0x2160D0); on a world the squares decide
    put("soc_steps.bin", bytes(1 if m in WORLDS or m == LONE else g[G_WARPS + 8 * m + 6] for d in DUNGEONS for m in d["maps"]) + b"\0")
    fl, ev_ = floors(g, prg)
    pickle.dump(ev_.texts, open(os.path.join(where, "soc_texts.pkl"), "wb"))        # (for dos_text.py)
    for f in fl:
        if "art" in f:
            prop = bytearray(P_BLOCK * 128)
            for (_, kind), k in f["num"].items():
                prop[2 * k:2 * k + 2] = bytes({"wall": P_BLOCK, "step": P_NEXT}.get(kind, P_FLOOR))
            prop[2 * CHEST:2 * CHEST + 2] = bytes(P_CHEST)
            ways(f, prop)
        elif f["set"] != "world":
            ways(f, nes_set(prg, f["style"])[0] if "style" in f else outdoor_set(prg, g, f["set"])[0])
    seas = [f for f in fl if f["set"] == "world"]
    ws, wc, new, kinds = world_set(prg, [f["tiles"] for f in seas])
    for f in seas:
        f["tiles"] = [[new.get(k, k) if k not in (STAIRS,) or (x, y) != f["exits"][0][:2] else k for x, k in enumerate(r)] for y, r in enumerate(f["tiles"])]
    a, b = outdoor_set(prg, g, "forest"), outdoor_set(prg, g, "desert")
    put("soc_sets.bin", a[0] + b[0] + ws)
    styles = list(STYLES.values())
    put("soc_special.bin", b"".join(specials(prg, v) for v in {v[1]: v for v in styles}.values()))
    order = list({v[1]: v for v in styles})
    arts = len({f["set"] for f in fl if "art" in f})
    world = nes_world(prg)
    # the square of the world map one enters each dungeon by has its backdrop for the battles
    way_in = {13: 13, 34: 14, 60: 60, 37: 15, 18: 18, 16: 16, 22: 22, 42: 12, 47: 47, 52: 12}
    tele = {prg[0x2C40 + k]: k for k in range(31, -1, -1)}

    def backdrop(m):
        for r in world:
            for t in r:
                if prg[2 * t + 1] & 0x80 and prg[0x2C40 + (prg[2 * t + 1] & 0x3F)] == m:
                    return t
        return 0x6E
    row = lambda *v: "  .byte " + ", ".join("$%02X" % x for x in v)
    put("soc_styles.inc", "\n".join(["; %s" % ", ".join(SETS), "SOC_OWN = %d            ; sets of our own; then the NES's" % len(OWN), "SOC_SPECIAL = %d" % len(SPECIAL),
        "lut_StyleSet:  ; the set of the NES (its pictures and music)", row(2, 2, 2, *(v[1] for v in styles), *[2] * arts),
        "lut_StyleMap:  ; the map whose colours it has", row(0, 0, 0, *(v[2] for v in styles), *[0] * arts),
        "lut_StyleOwn:  ; its place in soc_special", row(0, 0, 0, *(order.index(v[1]) for v in styles), *[0] * arts),
        "lut_StyleRoom: ; the floor of a room", row(0xFF, 0xFF, 0xFF, *(v[6] for v in styles), *[0xFF] * arts),
        "lut_SetTile:   ; the square of the world map with the right backdrop", row(0x14, 0x45, 0, *(backdrop(way_in[v[2]]) for v in styles), *[0x14] * arts),
        "lut_Class:     ; the properties of a wall, a floor, one with battles, a stair, a chest", row(*P_BLOCK, *P_FLOOR, *P_BATTLE, *P_NEXT, *P_CHEST),
        "lut_BoxPal:", row(*prg[0x2000 + 0x30 * 30 + 12:0x2010 + 0x30 * 30]), "lut_Special:", row(*SPECIAL), "lut_People:    ; colours for people (most dungeons have none)", row(*prg[0x2010 + 0x30 * 30:0x2020 + 0x30 * 30])]).encode() + b"\n")
    put("soc_chr.bin", a[1] + b[1] + wc)
    put("soc_kinds.bin", kinds)
    people, shown, u32 = [], {}, lambda o: struct.unpack_from("<I", g, o)[0]
    inc = ["; the floors of Soul of Chaos (tools/soc.py)", "lut_SocFloors:"] + ["  .word SocFloor%d" % k for k in range(len(fl))]
    row = lambda *v: "  .byte " + ", ".join(x if isinstance(x, str) else "$%02X" % x for x in v)
    import soc_pack
    chunks, packed = Chunks(), {}
    for k in dict.fromkeys(f["set"] if isinstance(f["set"], int) else SETS.index(f["set"]) for f in fl):
        same = [i for i, f in enumerate(fl) if (f["set"] if isinstance(f["set"], int) else SETS.index(f["set"])) == k]
        halves = []
        for i in same:
            packed[i] = soc_pack.blocks(fl[i]["tiles"])
            halves += [h for b in packed[i][1] for h in b]
        table = soc_pack.pairs(halves)
        chunks.add("SocPairs%d" % k, bytes([a for a, _ in table]).ljust(96, b"\0") + bytes([b for _, b in table]))
    for k, f in enumerate(fl):
        t = f["tiles"]
        big = [len(t[0]) // 16, len(t) // 16]
        where, body, at = packed[k][0], bytearray(), []
        for a, b in packed[k][1]:
            assert max(len(a), len(b)) <= 128, f["n"]
            at.append(len(body))
            body += bytes([len(a), *a, *b])
        # (the places of the blocks count from here on, like the blocks themselves)
        chunks.add("SocMap%d" % k, b"".join(struct.pack("<H", 2 * len(where) + at[b]) for b in where) + body)
        inc += ["SocFloor%d:                     ; GBA map %d" % (k, f["n"]), "  .word SocMap%d" % k, "  .byte <.BANK(SocMap%d)" % k,
                row(f["set"] if isinstance(f["set"], int) else SETS.index(f["set"]), len(f["objects"]), *big),
                "  .word SocPeople%d, SocPics%d" % (k, k), row(*f["pal"]), "  .word %s, %s" % ("SocCount%d" % f["counts"] if f["counts"] else 0, f["enter"] or 0),
                row(TRACK[g[G_WARPS + 8 * f["n"] + 4]])]
        assert len(f["objects"]) < 255 and len(f["chests"]) <= 8 and len(f["squares"]) < 64, f["n"]
        for name in ("starts", "exits", "chests", "squares", "looks", "more"):
            inc += [row(len(f[name]) | (0x80 if name == "starts" and f.get("first") else 0)) + "                       ; " + name] + [row(*(y for x in r for y in (["<" + x, ">" + x] if isinstance(x, str) and x[0] not in "<>" else [x]))) for r in f[name]]
        if f["pics"] not in shown:
            shown[f["pics"]] = k
            inc += ["SocPics%d:" % k, row(*f["pics"])]
        else:
            inc += ["SocPics%d = SocPics%d" % (k, shown[f["pics"]])]
        people += ["SocPeople%d:" % k] + [row(*(y for x in r for y in (["<" + x, ">" + x] if isinstance(x, str) and x[0] not in "<>" else [x]))) for r in f["people"]]
    for c in sorted({f["counts"] for f in fl if f["counts"]}):
        inc += ["SocCount%d:" % c, row(*g[u32(G_COUNTS + 4 * c) & 0xFFFFFF:][:40])]
    inc += ['.segment "BANK_1D"         ; what happens there'] + ev_.lines + ['.segment "BANK_1E"         ; the people'] + people + ['.segment "BANK_0F"']
    put("soc_floors.pkl", pickle.dumps([{k: f[k] for k in ("n", "set", "starts", "exits", "chests", "objects", "squares", "looks", "more", "people", "tiles", "n")} | {"room": f["style"][6] if "style" in f else 0xFF, "floor": f["style"][4] if "style" in f else 0, "art": f.get("art")} for f in fl]))      # (for the tests)
    arts = {f["set"]: f["art"] for f in fl if "art" in f}
    for k, b in sorted(arts.items()):
        n = 11 + 5 * b[0]
        chunks.add("SocArt%d" % k, bytes(b[:n]) + b"".join(rows(b[o:o + 8]) for o in range(n, len(b), 8)))
    inc += ["SOC_ART = %d              ; the first set with art of its own" % len(SETS)]
    for name, of in (("SocPairs", range(len(SETS) + len(arts))), ("SocArt", sorted(arts))):
        for what, sign in (("Lo", "<(%s)"), ("Hi", ">(%s)"), ("Bank", "<.BANK(%s)")):
            inc += ["lut_%s%s: .byte " % (name, what) + ", ".join(sign % (name + str(k)) for k in of)]
    inc += [".import " + ", ".join(c[0] for c in chunks.all)]
    # the maps of the original where Dawn of Souls plays The Ruined Castle (PLACES: which of its maps each of them is)
    import dos_text
    put("map_tracks.bin", bytes(0x66 if g[G_WARPS + 8 * p + 4] == 0x1F else 0 for p in dos_text.PLACES))
    import soc_people
    put("soc_people.bin", b"".join(soc_people.picture(g, lz, k) for k in soc_people.OWN))
    put("soc_kindrows.bin", bytes(u32(0x213224 + 4 * k) for k in range(30)))
    put("soc_countrows.bin", bytes(u32(0x21329C + 4 * k) for k in range(30)))
    put("soc_ring.bin", ring(prg))
    # the dungeons
    first, things, cols = 0, bytearray(), {}
    for d in DUNGEONS:
        depth = max(d["fixed"])
        q = [0] * 40
        for k, (at, m) in enumerate(sorted(d["fixed"].items())):
            q[at - 1] = first + 1 + k
        for name, v in (("First", first), ("Pool", first + 1 + len(d["fixed"])), ("PoolN", d["pool"]), ("Depth", depth), ("Row", len(things) // 5)):
            cols.setdefault(name, []).append(v)
        first += len(d["maps"])
        d["row"] = len(things) // 5
        for k in range(depth):
            things += bytes([q[k], 1 if k + 1 == depth else 0, 0, 0, 0])
    for name, v in cols.items():
        inc += ["lut_Dun%s: " % name + row(*v)]
    nxt = ["$%02X" % (0x80 + v) for v in cols["First"][1:]]
    put("soc_dun.inc", ("SOC_LONE = %d\nSOC_SCENE = %d\nSOC_DUNGEONS = %d\n.macro SOC_NEXT\n    .byte %s\n.endmacro\n" % (
        next(k for k, f in enumerate(fl) if f["n"] == LONE), next(k for k, f in enumerate(fl) if f["n"] == SCENE), len(DUNGEONS), ", ".join(nxt))).encode())
    put("soc_floors.inc", "\n".join(inc).encode() + b"\n")
    put("soc_depths.bin", b"".join(bytes(things[5 * k:5 * k + 2]) for k in range(len(things) // 5)))
    return chunks
