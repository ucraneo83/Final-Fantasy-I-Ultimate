"""Rooms: people outside walk on while the party is in one.   python3 test/t_rooms.py [-v]
In the original they stand still, and one who happens to be at the door locks the party in."""
from common import *
from walk import *


def outside(g):
    """the places of the people outside who walk"""
    m = g.sym["mapobj"]
    return {k: (g.r(m + 16 * k + 2), g.r(m + 16 * k + 3)) for k in range(15) if g.r(m + 16 * k) and not g.r(m + 16 * k + 1) & 0xC0}


g0 = Game(classes="0,3,4,5", level=50)
S, rooms = g0.sym, 0
for e in (17, 29, 7, 3, 19):                    # entrances from the world map
    g = g0.clone()
    g.warp(e), g.wait(200)
    m = g.r(S["cur_map"])
    door = lambda x, y: prop(g, x, y)[0] & 0x1E == 2
    if not walk(g, door):
        continue
    g.wait(30)
    x, y = here(g)
    for _ in range(3):                          # through the door
        if g.r(S["inroom"]) != 0x81:
            g.press("up", hold=10), g.wait(20)
    if g.r(S["inroom"]) != 0x81 or not outside(g):
        continue                                # (a shop, or nobody walks here)
    rooms += 1
    a = outside(g)
    g.wait(900)
    b = outside(g)
    check(sum(a[k] != b[k] for k in a) >= (len(a) + 1) // 2, "map %d: %d of %d people outside have moved" % (m, sum(a[k] != b[k] for k in a), len(a)))
    k, spot = sorted(a)[0], (x, (y + 1) & 63)   # one of them stands at the door
    for o, v in ((2, spot[0]), (3, spot[1]), (4, spot[0]), (5, spot[1])):
        g.w(S["mapobj"] + 16 * k + o, v)
    out = False
    for _ in range(90):
        g.press("down", hold=8), g.wait(16)
        if g.r(S["inroom"]) == 0:
            out = True
            break
    check(out and g.r(S["cur_map"]) == m, "map %d: and one gets out" % m)
    check(g.badvram[0] == 0, "no writes to the screen at a wrong time")
check(rooms >= 2, "%d rooms" % rooms)
done()
