"""How often battles start (ult_steps.asm), with the game's own random numbers.   python3 test/t_steps.py [-v]

odds    the average number of steps to a battle and the share of each group, against the tables of the GBA
walk    walking on the world map and in the Marsh Cave: steps to the battle, its group, the counter after it and on entering
The rule itself is compared with the GBA code in test/gba_compare.py monsters.
"""
import struct
from common import *

PARTS = [a for a in ARGS if a[0] != "-"] or ["odds", "walk"]
GBA = lambda n: open(os.path.join(ROOT, "src/gba", n), "rb").read()
ODDS = [struct.unpack_from("<16H", GBA("stepodds.bin"), 32 * r) for r in range(6)]
WEIGHT = [GBA("groupodds.bin").count(k) for k in range(8)]


def mean(row):
    p, e = 1.0, 0.0
    for k in range(1, 4000):
        c = ODDS[row][min(k, 15) - 1] / 1024
        e, p = e + k * p * c, p * (1 - c)
    return e


def area(x, y):
    return GBA("groups.bin")[8 * (y // 32 * 8 + x // 32):][:8]


def grass(x, y):
    rom = open(VANILLA, "rb").read()[16:]
    p, r = 0x4000 + struct.unpack_from("<H", rom, 0x4000 + 2 * y)[0] - 0x8000, []
    while rom[p] != 0xFF:
        t = rom[p]
        p += 1
        if t & 0x80:
            r += [t & 0x7F] * (rom[p] or 256)
            p += 1
        else:
            r.append(t)
    return r[x] == 0


def odds():
    g = Game(level=10)
    S = g.sym
    where = {0: (0x14, 0, 0), 1: (0x14, 1, 1), 2: (0x00, 1, 1), 3: (0x55, 1, 1), 4: (0x44, 1, 1), 5: (0x17, 1, 1)}
    d = GBA("deepwood.bin")
    where[0] = (0x14, d[len(d) // 3], d[0])
    groups = GBA("groups.bin")
    for row, (t, x, y) in where.items():
        n, steps, hits, got = 0, 0, 0, {}
        g.w(S["battlecounter"], 0)
        for k in range(26000):
            if k % 7 == 0:
                g.w(S["framecounter"], g.r(S["framecounter"]) + 16 & 255)      # (a step takes 16 frames)
            g.call("U_StepOW", a=t, x=x, y=y)
            steps += 1
            if g.p & 1:
                hits, got[g.a] = hits + 1, got.get(g.a, 0) + 1
                g.w(S["framecounter"], g.r(S["framecounter"]) + 37 & 255)
        m, w = steps / hits, mean(row)
        check(abs(m - w) < 3.2 * w / hits ** .5, "row %d: a battle every %.1f steps (GBA %.1f), %d battles" % (row, m, w, hits))
        a = {4: groups[512:520], 5: groups[528:536]}.get(row, groups[8 * (y // 32 * 8 + x // 32):][:8])
        want = {}
        for q, c in zip(a, WEIGHT):
            want[q] = want.get(q, 0) + c / 64
        far = max(abs(got.get(q, 0) / hits - c) for q, c in want.items())
        check(set(got) <= set(want) and far < 3.5 * (.25 / hits) ** .5, "row %d: the groups come as often as they should (%.3f off at most)" % (row, far))


def walk():
    y, x = next((y, x) for y in range(150, 200) for x in range(120, 200) if len(set(area(x, y))) > 4 and all(grass(x + k, y) for k in range(-1, 3)))
    base = Game(level=10, x=x - 7, y=y - 7)
    S = base.sym
    at = base.r(S["ow_scroll_x"]) + 7 & 255, base.r(S["ow_scroll_y"]) + 7 & 255
    check(at == (x, y), "standing at %s (%s)" % (at, (x, y)))
    begin, ow, sm = (base.trap(t) for t in ("PrepBattleVarsAndEnterBattle_L", "U_StepOW", "U_StepSM"))
    n, seen = [], set()
    for seed in range(60):
        g = base.clone()
        g.w(S["u_rnd"], seed * 41 + 7 & 255), g.w(S["u_rnd"] + 1, seed * 89 + 3 & 255), g.w(S["battlecounter"], 0), g.w(S["framecounter"], seed * 57 & 255)
        g.hits()
        steps = 0
        for i in range(6000):
            g.hold("left" if i // 32 % 2 else "right"), g.step()
            h = [t[0] for t in g.hits()]
            steps += h.count(ow)
            if begin in h:
                break
        else:
            check(False, "seed %d: no battle in 6000 frames" % seed)
            continue
        n.append(steps), seen.add(g.r(S["btlformation"]))
        if g.r(S["battlecounter"]):
            check(False, "seed %d: the count goes on after the battle began" % seed)
    m = sum(n) / len(n)
    check(abs(m - mean(2)) < 6.5, "walking on grass: %d battles after %d to %d steps, %.1f on average (GBA %.1f)" % (len(n), min(n), max(n), m, mean(2)))
    check(seen <= set(area(x, y)) and len(seen) > 2, "groups %s of the area's %s" % (sorted(map(hex, seen)), sorted(map(hex, set(area(x, y))))))
    # entering a map: the count starts, and its row is there
    rows, bad, maps = GBA("mapsteps.bin"), [], set()
    for e in range(1, 32):
        g = base.clone()
        g.w(S["battlecounter"], 9), g.warp(e), g.step(200)
        m = g.r(S["cur_map"])
        if m & 0x80:                                    # (an extra dungeon: test/t_soul.py)
            continue
        maps.add(m)
        if g.r(S["battlecounter"]) or g.r(S["battlerate"]) != rows[m + 1]:
            bad.append((e, m, g.r(S["battlecounter"]), g.r(S["battlerate"])))
    check(not bad and len(maps) > 15 and any(rows[m + 1] for m in maps), "%d maps entered from the world: the count starts, the row is right %s" % (len(maps), bad))
    # in a dungeon: there and back, up to the battle
    e = next(e for e in range(1, 32) if (lambda g: (g.warp(e), g.step(200), g.r(S["cur_map"]) < 61 and rows[g.r(S["cur_map"]) + 1])[2])(base.clone()))
    g0 = base.clone()
    g0.warp(e), g0.step(240)
    m, groups = g0.r(S["cur_map"]), GBA("mapgroups.bin")
    met = set()
    for seed in range(30):
        g = g0.clone()
        g.w(S["u_rnd"], seed * 73 + 9 & 255), g.w(S["framecounter"], seed * 57 & 255), g.w(S["battlecounter"], 14), g.hits()
        for i in range(5000):
            g.hold(("left", "right", "up", "down")[(i // 48 + seed) % 4]), g.step()
            h = [t[0] for t in g.hits()]
            if g.r(S["cur_map"]) != m or ow in h:  # (out of the map again)
                break
            if begin in h:
                met.add(g.r(S["btlformation"]))
                break
    check(len(met) > 1 and met <= set(groups[8 * m:8 * m + 8]), "map %d: groups %s of %s" % (m, sorted(map(hex, met)), sorted(map(hex, set(groups[8 * m:8 * m + 8])))))


for f in (odds, walk):
    if f.__name__ in PARTS:
        f()
done()
