"""The maps of the extra dungeons square by square: can the party get to the same squares as on the GBA?  Ours: the floors of the build and what
their squares are in the game's own memory (one floor of each tileset is entered; that the game shows the floors of the build: t_whole.py).
The GBA's: its maps in the user's ROM.  (The outdoor floors: t_soul.py.)   python3 test/t_squares.py [k/n] [-v]

A GBA square of kind 4 has a railing at its lower edge (seen in the real game): one can step on it from above and the sides, not from below, and
not go down from it.  Here the railings are walls, as on the NES."""
import re
import sys
part = next((a for a in sys.argv[1:] if re.fullmatch(r"\d+/\d+", a)), "1/1")
sys.argv = [sys.argv[0], "none"] + [a for a in sys.argv[1:] if a == "-v"]
from collections import Counter
import t_deep as D
from soul import *
sys.path.insert(0, os.path.join(ROOT, "tools"))
import soc

G = open(os.path.expanduser("~/ff1-roms/ff12dos.gba"), "rb").read()
WAYS = (0x60, 0x61, 0x62, 0x63)                    # stairs, gates, craters, ways out
CUT = {154: 9}                                     # squares that are cut off: dead ends behind a railing, nothing is there

# squares where they differ: on 144 and 147 the NES's cave has one floor for both kinds (bare ground and rubble, where the GBA has no battles)
MIXED = {144: 78, 147: 75, 142: 3, 167: 1, 189: 1, 190: 1, 191: 1, 192: 1, 211: 1, 198: 1}


def flood(starts, step, ends=()):
    """ends: squares that take one away from the floor"""
    seen, todo = set(starts), list(starts)
    while todo:
        p = todo.pop()
        if p in ends:
            continue
        for d in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            q = step(p, d)
            if q and q not in seen:
                seen.add(q)
                todo.append(q)
    return seen


def compare(f, P):
    m, T = soc.Map(G, f["n"]), f["tiles"]
    W, H = len(T[0]), len(T)
    free = [not (a & 1 and (a & 0x1E) not in (2, 4) or a & 0xC0) or t in WAYS for t, (a, b) in enumerate(P)]
    starts = [tuple(p) for p in f["starts"]]
    ends = {tuple(e[:2]) for e in f["exits"]}
    # what one speaks to over a counter, and what changes on the floor: not to be walked on as long as..., or not at all
    aside = {tuple(q[:2]) for q in f["looks"]} | {tuple(q[1:3]) for q in f["squares"]}
    N = flood(starts, lambda p, d: (lambda x, y: (x, y) if free[T[y][x]] else None)((p[0] + d[0]) % W, (p[1] + d[1]) % H), ends | aside)
    solid = {(e[2], e[3]) for e in soc.events(G, f["n"]) if e[0] == 4 and e[1] == 0}       # (graves, furniture: tried in the GBA game)
    ok = lambda x, y: 0 <= x < m.w and 0 <= y < m.h and soc.walkable(m, x, y) and (x, y) not in solid
    some = sorted(N)[::max(1, len(N) // 80)]
    # where our floor lies on the GBA's: what one can get to is free there
    bad, _, ox, oy = min((sum(not ok((x - a) % W, (y - b) % H) for x, y in some), abs(a) + abs(b), a, b) for a in range(-40, 12) for b in range(-40, 12))
    rail = lambda x, y: m.a[y][x] >> 12 == 4
    N, aside, ends = ({((x - ox) % W, (y - oy) % H) for x, y in q} for q in (N, aside, ends))

    def step(p, d):
        q = p[0] + d[0], p[1] + d[1]
        if ok(*q) and not (d[1] == 1 and rail(*p) or d[1] == -1 and rail(*q)):
            return q
    Q = flood([p for p in (((x - ox) % W, (y - oy) % H) for x, y in starts) if ok(*p)], step, ends | aside)
    Q = {(x % W, y % H) for x, y in Q}              # (a few maps are larger than what is used of them)
    tile = lambda p: T[(p[1] + oy) % H][(p[0] + ox) % W]
    # ours has the back row of a room as floor (on the GBA it is the wall behind it), and the front row beside the door
    here = [p for p in N - Q - aside - ends if not (0 <= p[0] < m.w and 0 <= p[1] < m.h and m.a[p[1]][p[0]] >> 12 == 0xF or tile(p) == 0x07)]
    there = [p for p in Q - N - aside - ends if not (p[0] < m.w and p[1] < m.h and rail(*p))]
    return (ox, oy), len(N), len(Q), len(N - Q) - len(here), here, there, tile, m, (N & Q) - aside - ends


FIGHT = lambda P, t: P[t][0] & 2 and P[t][1] & 0x80            # a tile on which battles come
STEPS = open(os.path.join(ROOT, "src/gba/soc_steps.bin"), "rb").read()
NUM = [m for d in soc.DUNGEONS for m in d["maps"]]
def fights(f, P, tile, m, squares):
    """battles come where the GBA has them: on squares with the attributes 2 to 15 (0x5B6A0, 0x5B79A)"""
    if not STEPS[NUM.index(f["n"])]:
        return
    bad = [p for p in squares if tile(p) != soc.INSIDE and bool(FIGHT(P, tile(p))) != (2 <= m.a[p[1]][p[0]] & 0xFF <= 15)]
    check(len(bad) <= MIXED.get(f["n"], 0), "map %d: battles on the same squares as there, but for %d of %d %s" % (f["n"], len(bad), len(squares),
          Counter("%02X/%04X" % (tile(p), m.at(*p)) for p in bad).most_common(5)))


WALLS = {soc.WALL, soc.LEFT, soc.RIGHT, soc.TOPLEFT, soc.TOPRIGHT}
def things(f, tile, m, squares):
    """rocks, crystals and pillars beside the squares one can get to are drawn as such, and the water's edge as water: not as pieces of wall, as in
    the builds 21 to 33 (the user's picture of Earthgift Shrine's entrance)"""
    ts = soc.ts_of(G, f["n"])
    if ts not in soc.ROCKS:
        return
    rock, stand = soc.ROCKS[ts]
    near = {q for x, y in squares for q in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1))} - set(squares)
    near = {q for q in near if m.at(*q) == 0xF000}
    r = [q for q in near if m.t[q[1]][q[0]] in stand]
    w = [q for q in near if m.t[q[1]][q[0]] in soc.SHORES.get(ts, ())]
    bad = [q for q in r if tile(q) != rock] + [q for q in w if tile(q) in WALLS]
    check(not bad, "map %d: %d rocks and pillars and %d squares of water's edge beside the ways, %d drawn as something else %s" % (f["n"], len(r), len(w), len(bad), sorted(bad)[:4]))


k, n = map(int, part.split("/"))
sets = {}
for f in FLOORS:
    if f["n"] not in soc.WORLDS and f["n"] not in (198, soc.SCENE, 139):      # (139: the desert, that goes round after 112 squares and not after 100)
        sets.setdefault(str(f["set"]), []).append(f)
maps = 0
for s in sorted(sets)[k - 1::n]:
    first = sets[s][0]["n"]
    g = visit(0 if first == 120 or 135 <= first < 140 else 1, seed=77) if first in (120, 121) or 135 <= first < 150 else D.jump(first)
    if first not in (120, 121) and 135 <= first < 150:
        D.go_to(g, first)
    P = [(g.r(g.sym["tileset_prop"] + 2 * t), g.r(g.sym["tileset_prop"] + 2 * t + 1)) for t in range(128)]
    for f in sets[s]:
        shift, a, b, back, here, there, tile, m, both = compare(f, P)
        maps += 1
        word = lambda l: Counter("%02X/%04X" % (tile(p), m.at(*p)) for p in l).most_common(4)
        check(len(here) == 0 and len(there) == CUT.get(f["n"], 0),
              "map %d (shift %s): %d squares, the GBA %d (rooms: %d more); only here %d %s, only there %d %s %s" % (f["n"], shift, a, b, back, len(here), word(here), len(there), word(there), sorted(there)[:4]))
        fights(f, P, tile, m, both)
        things(f, tile, m, both)
if k == 1:                                         # the worlds: no floor of rooms, but the same rule
    for f in FLOORS:
        if f["n"] in soc.WORLDS or f["n"] == 198:
            g, m = D.jump(f["n"]), soc.Map(G, f["n"])
            P = [(g.r(g.sym["tileset_prop"] + 2 * t), g.r(g.sym["tileset_prop"] + 2 * t + 1)) for t in range(128)]
            fights(f, P, lambda p: f["tiles"][p[1]][p[0]], m, [(x, y) for y in range(m.h) for x in range(m.w) if m.a[y][x] < 0xF000])
print("%d maps" % maps)
done()
