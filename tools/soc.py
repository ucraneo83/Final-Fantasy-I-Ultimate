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
STAIRS, GATE, CRATER, OUT, CHEST, R_CHEST = 0x60, 0x61, 0x62, 0x63, 0x64, 0x65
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


# ---- outdoors: the tiles of the NES's world map
GRASS, WATER, SAND, PALM_T, PALM_B = 0x00, 0x17, 0x45, 0x66, 0x67
WOODS, LAKE = ((3, 4, 5), (0x13, 0x14, 0x15), (0x23, 0x24, 0x25)), ((6, 7, 8), (0x16, 0x17, 0x18), (0x26, 0x27, 0x28))


def edges(s, x, y, look):
    u, d, l, r = ((x, y - 1) in s, (x, y + 1) in s, (x - 1, y) in s, (x + 1, y) in s)
    return look[1 if u and d or not u and not d else 0 if d else 2][1 if l and r or not l and not r else 0 if r else 2]


def forest(m, ox, oy, size=64):
    grid = [[(x - ox, y - oy) for x in range(size)] for y in range(size)]
    inside = lambda p: 0 <= p[0] < m.w and 0 <= p[1] < m.h
    lake = {p for r in grid for p in r if inside(p) and m.at(*p) & 0xFFF == 0x102}
    path = {p for r in grid for p in r if inside(p) and m.at(*p) & 0xF == 3}
    wood = {p for r in grid for p in r if p not in lake and p not in path}
    wrap = wood | {(x + dx, y + dy) for x, y in wood for dx in (-size, 0, size) for dy in (-size, 0, size)}
    return [[edges(wrap, *p, WOODS) if p in wood else edges(lake, *p, LAKE) if p in lake else GRASS for p in r] for r in grid]


if __name__ == "__main__":
    import sys
    g = open(sys.argv[1], "rb").read()
    for n in FLOORS:
        m = Map(g, n)
        print(n, m.w, m.h)
