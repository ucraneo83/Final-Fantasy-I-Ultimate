"""What the tests of the extra dungeons share: into a cave, on foot to places, talking, battles"""
import os
import random
import struct
from common import *
from walk import *
from sail import sail, state, KIND
sys.path.insert(0, os.path.join(ROOT, "tools"))
import soc

PARTS = [a for a in ARGS if a[0] != "-"]
RD = lambda n: open(os.path.join(ROOT, "src/gba", n), "rb").read()
GBA = open(os.path.expanduser("~/ff1-roms/ff12dos.gba"), "rb").read()
FORMS, STATS, MORE, ENC, ITEMS = RD("soc_forms.bin"), RD("soc_stats.bin"), RD("soc_more.bin"), RD("soc_encounters.bin"), RD("soc_items.bin")
ROWOF, KINDS = RD("soc_rowof.bin"), RD("soc_kinds.bin")
NAMES = {l[:3]: l[4:].rstrip("\n") for l in open(os.path.join(ROOT, "src/gba/names_plain.txt"))}
# where the formations of each dungeon start, and how many there are
STARTS = [int(x.split("+")[1]) // 28 for x in RD("soc_nums.inc").decode().split(".word")[1].split("\n")[0].split(",")] + [len(FORMS) // 28]
NEXT, CRATER, OUT, SEALED, WORLD = (0x60, 0x61, 0x6C), 0x62, 0x63, 0x6A, 2
SOC = lambda g: [g.r(g.sym["soc_seed"] + k) for k in range(8)]
FIRST = [sum(len(d["maps"]) for d in soc.DUNGEONS[:i]) for i in range(4)]            # the first map of each
CAVE = [(134, 141), (95, 60), (98, 162), (204, 179)]
ORBS = "orb_earth", "orb_fire", "orb_water", "orb_air"
DEPTH = [soc.DEPTH(d) for d in soc.DUNGEONS]
PLACES = [[len(FLOORS[a + i]["chests"]) for i in range(len(d["maps"]))] for a, d in zip(FIRST, soc.DUNGEONS)]       # of chests
M_ = lambda m: FLOORS[m & 0x7F]["n"]                                            # number of the GBA of map m


def many(m, depth):
    """how many chests map m of the GBA has at this depth"""
    p = struct.unpack_from("<I", GBA, soc.G_COUNTS + 4 * GBA[soc.G_FLOORS + 12 * m])[0] & 0xFFFFFF
    return GBA[p + depth - 1] if p else 1 if m in (135, 141, 152, 173) else 0


def tap(g, *keys):
    for k in keys:
        g.wait(k) if isinstance(k, int) else (g.press(k), g.wait(12))


def visit(d, orb=1, seed=None, **k):
    """into the cave of dungeon d, by what brings one there"""
    g = Game(**dict(dict(classes="0,0,3,4", level=99, gold=5000, items="heal:5", weapons="0:39*,1:39*,2:39*,3:39*", spells="all"), **k))
    S = g.sym
    for i, o in enumerate(ORBS):
        g.w(S[o], orb if i == d else 1)
    g.w(S["item_canoe"], 1), g.w(S["item_floater"], 1)
    g.w(S["ow_scroll_x"], CAVE[d][0] - 7), g.w(S["ow_scroll_y"], CAVE[d][1] + 1 - 7)
    if d == 3:                          # (up the river, by canoe: there is no other way)
        g.w(S["has_canoe"], 1), g.w(S["vehicle"], 2), g.w(S["vehicle_next"], 2)
    if d == 2:                          # (by ship)
        g.w(S["vehicle"], 4), g.w(S["vehicle_next"], 4), g.w(S["ship_vis"], 1), g.w(S["ship_x"], CAVE[d][0]), g.w(S["ship_y"], CAVE[d][1] + 1)
    tap(g, "start", 80, "b", 120)
    g.press("up", hold=10), g.wait(200)
    if seed is not None:
        g.w16(S["soc_seed"], seed)
    return g


def at(g, tiles):
    return [(x, y) for y, r in enumerate(squares(g)) for x, t in enumerate(r) if t in tiles]


def flood(g, a, T=None, block=()):
    """all squares one can walk to from a; people are no hindrance, but for those on the squares block"""
    W, H = size(g)
    T, P = T or squares(g), g.sym["tileset_prop"]
    P = [g.r(P + 2 * k) for k in range(128)]
    doors = (2, 4) if g.r(g.sym["item_mystickey"]) else (2,)
    free = [not (p & 1 and (p & 0x1E) not in doors) for p in P]
    seen, todo = {a}, [a]
    while todo:
        x, y = todo.pop()
        for dx, dy in DIRS.values():
            q = (x + dx) % W, (y + dy) % H
            if q not in seen and q not in block and free[T[q[1]][q[0]]]:
                seen.add(q)
                todo.append(q)
    return seen


def still(g):
    """where on this floor somebody is who stays there"""
    return {tuple(p[2:4]) for i, p in enumerate(floor(g)["people"]) if p[4] & 0x40 and holds(g, p[5]) and not bit(g, "soc_gone", i)}


def travel(g, goal, beside=False):
    """to a place (or one of which goal(x, y) is true), also through the doors that lead to other parts of the same floor"""
    ok = goal if callable(goal) else lambda x, y: (x, y) == tuple(goal)
    if beside:
        near = ok
        ok = lambda x, y: any(near(x + a, y + b) for a, b in DIRS.values())
    T, jumps = squares(g), [e for e in floor(g)["exits"] if e[2] in (2, 5)]
    for block in (still(g), ()) if jumps else ((),):        # (first the ways where nobody stands)
        seen, todo = {}, [(here(g), [])]
        while todo:
            p, path = todo.pop(0)
            part = flood(g, p, T, block)
            if any(ok(*q) for q in part):
                for e in path:
                    if not walk(g, e[:2]):
                        return False
                    g.wait(200)
                return walk(g, goal, beside)
            for e in jumps:
                if e[:2] in part and e[:2] not in seen:
                    seen[e[:2]] = 1
                    todo.append((e[3:5], path + [e]))
    return False


def go(g, p, beside=False):
    """to a place, by whatever goes there"""
    if g.r(g.sym["soc_set"]) == WORLD:
        return sail(g, p, beside) is not None
    return walk(g, p, beside)


def stairs(g):
    """the ways to the next floor"""
    return [e[:2] for e in floor(g)["exits"] if e[2] == 0]


def down(g):
    """to the next floor"""
    p = stairs(g)
    r = go(g, p[0]) if len(p) == 1 else walk(g, lambda x, y: (x, y) in p)
    g.wait(200)
    return r


def raise_airship(g):
    """on a world: Thule tells of it, the palm brings it up"""
    for p in [q[2:4] for q in floor(g)["people"]]:
        for _ in range(9):
            if sail(g, tuple(p), beside=True) is None:
                return False
            if not calm(g):
                break
        tap(g, "a", 110)
        for _ in range(9):
            tap(g, "a", 60)
    g.wait(60)
    return g.r(g.sym["soc_airx"]) != 0xFF


def deep(g, n):
    """to floor n without the ones between"""
    g.w(g.sym["soc_floor"], n - 1)
    return down(g)


def chests(g):
    return at(g, (0x64, 0x65))


def reload(g):
    tap(g, "start", 80, "up", "a", 110, "a", 80, "a", 60, "b", 120)
    h = Game(sav=battery(g))
    h.wait(100)
    return h


def talk(g):
    """the words of who stands there"""
    g.press("a"), g.wait(110)
    out = []
    for _ in range(9):
        out.append(b"".join(bytes(g.nt[32 * y:32 * y + 32]) for y in range(30)) + b"".join(bytes(g.nt[0x400 + 32 * y:0x420 + 32 * y]) for y in range(30)))
        n = g.r(g.sym["dlg_state"])
        tap(g, "a", 60)
        if not n:
            break
    return b"".join(out)


def win(g, limit=40000):
    """A until the battle is over"""
    S, had, n = g.sym, bytes(g.r(g.sym["bestiary"] + k) for k in range(25)), 0
    for i in range(limit):
        g.hold("a" if i % 10 < 4 else ""), g.step()
        if i % 60 == 59 and bytes(g.r(S["bestiary"] + k) for k in range(25)) != had and g.bank not in (0x0B, 0x0C):
            break
    g.hold(""), g.wait(300)
    return i


def thing(d, depth, i):
    """what is in chest i at that depth: an item, or (gil,)"""
    row = sum(DEPTH[:d]) + depth - 1
    a, b = ITEMS[20 * row + 2 * i:20 * row + 2 * i + 2]
    return a if b == 0xFF else (1000 * a,) if b == 0xFE else (a | b << 8,)


def moves(h, slot):
    """object number slot, a thing ($1B), a flame ($1C) or one with two pictures ($1D): does it show what it should for 100 frames?"""
    S = h.sym
    kind, pic, runs = h.r(S["mapobj"] + 16 * slot), h.r(S["mapobj_rawid"] + 16 * slot) >> 4, []
    for _ in range(100):
        h.wait(1)
        now = frozenset((h.oam[k + 1] & 15, h.oam[k + 2] & 0xC0) for k in range(0, 256, 4) if h.oam[k] < 0xEF and h.oam[k + 1] >> 4 == pic + 1)
        if runs and runs[-1][0] == now:
            runs[-1][1] += 1
        else:
            runs.append([now, 1])
    whole = [frozenset((4 * q + t, 0) for t in range(4)) for q in range(4)]
    order = [whole.index(r[0]) if r[0] in whole else None for r in runs]
    long_ = {r[1] for r in runs[1:-1]}
    if kind == 0x1B:
        ok = order == [0]
    elif kind == 0x1C:
        ok = None not in order and all((b - a) % 4 == 1 for a, b in zip(order, order[1:])) and long_ == {8} and len(runs) > 10
    else:
        ok = kind == 0x1D and set(order) == {2, 3} and long_ == {16}
    return ok, order, long_


def scores():
    """where the original's driver can be reading in each of its songs: {song: three sets of addresses}, out of the user's NES ROM"""
    P = open(VANILLA, "rb").read()[16:][0x34000:0x38000]
    word, out = lambda a: P[a - 0x8000] | P[a - 0x7FFF] << 8, {}
    for song in range(0x41, 0x59):
        rows = []
        for c in range(3):
            p, seen = word(0x8000 + 8 * (song - 0x41) + 2 * c), set()
            todo = [p]
            while todo:
                p = todo.pop()
                while 0x8000 <= p < 0xC000 and p not in seen:
                    seen.add(p)
                    b = P[p - 0x8000]
                    if b == 0xFF:
                        break
                    if 0xD0 <= b < 0xD8:                    # (back, for good or some times)
                        todo.append(word(p + 1))
                        if b == 0xD0:
                            break
                        p += 3
                    else:
                        p += 2 if b == 0xF8 else 1
            rows.append(seen)
        out[song] = rows
    return out


def playing(g, S_=[]):
    """the songs that can be the one that plays now: of the original ($41...; some share a voice), or the one of Dawn of Souls ($60...)"""
    S = g.sym
    if g.r(S["tune_on"]):
        there = {1: {0x60: "Tune0", 0x61: "Tune1", 0x62: "Tune2", 0x63: "Tune3"}, 2: {0x64: "Tune4", 0x66: "Tune6", 0x68: "Tune8", 0x6A: "TuneA", 0x6B: "TuneB"}}
        return {k for k, at in there[g.r(S["tune_on"])].items() if S[at] == g.r16(S["t_base"])}
    S_ = S_ or S_.append(scores()) or S_
    at = [g.r(0xB0 + 16 * c) | g.r(0xB1 + 16 * c) << 8 for c in range(3)]
    return {k for k, rows in S_[0].items() if all(a in r or not r for a, r in zip(at, rows))}
