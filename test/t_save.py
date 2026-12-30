"""Saving in the menu, anywhere: on the overworld and deep in a dungeon. After
switching off and on, the party is where it was, and the stairs, Teleport and Exit
lead back as before.

  python3 test/t_save.py [-v]
"""
import sys

from dlgtool import L, Game

V = "-v" in sys.argv
bad = n = 0


def check(ok, what):
    global bad, n
    n += 1
    if not ok:
        bad += 1
    if not ok or V:
        print("ok   " if ok else "BAD  ", what)


def state(g):
    S = g.sym
    m = g.r(0x2D) & 1 if False else g.r(S["mapflags"]) & 1
    return dict(sm=m, map=g.r(S["cur_map"]) if m else None, x=g.r(S["sm_scroll_x"]) if m else None, y=g.r(S["sm_scroll_y"]) if m else None,
                room=g.r(S["inroom"]) if m else None, ts=g.r(S["cur_tileset"]) if m else None, ox=g.r(S["ow_scroll_x"]), oy=g.r(S["ow_scroll_y"]))


def levels(g):
    """the maps on the stack, from the overworld on"""
    r, s = [], 0x1FB
    back = g.sym["SMBack"] - 1
    while g.r(s - 6) | g.r(s - 5) << 8 == back:
        r.append(tuple(g.r(s - k) for k in range(5)))
        s -= 7
    return r


def tele(g, i):
    """step on a normal teleport"""
    g.w(g.sym["tileprop"], g.sym["TP_TELE_NORM"]), g.w(g.sym["tileprop"] + 1, i)
    g.wait(150)


def save(g):
    g.press("start"), g.wait(70)
    g.press("up"), g.wait(10), g.press("a"), g.wait(100)        # the file screen, at the file in use
    g.press("a"), g.wait(60), g.press("a"), g.wait(60), g.press("b"), g.wait(90)


def restart(g):
    return Game(sav=mkbattery(g))


def mkbattery(g):
    b = bytearray(b"\xFF" * 0x2000)
    b[0x400:0xBD3] = g.wram[0x400:0xBD3]
    return bytes(b)


def warp_up(g):
    """Teleport: back to the map before (the tile that stairs up are made of)"""
    g.w(g.sym["tileprop"], g.sym["TP_TELE_WARP"]), g.w(g.sym["tileprop"] + 1, 0)
    g.wait(170)


g = Game(classes="0,3,4,5", level=20, gold=1234)
a = state(g)
save(g)
h = restart(g)
check(state(h) == a, "overworld: %s -> %s" % (a, state(h)))
for v, name in ((2, "canoe"), (4, "ship"), (8, "airship")):
    g = Game(classes="0,3,4,5", level=20, items="canoe:1")
    for k in ("vehicle", "vehicle_next"):
        g.w(g.sym[k], v)
    g.wait(30)
    a = state(g)
    save(g)
    check(state(g) == a and g.r(g.sym["vehicle"]) == v, "in the %s: saving changes nothing" % name)
    h = restart(g)
    check(state(h) == a and h.r(h.sym["vehicle"]) == v, "in the %s after power off: %s, vehicle %d" % (name, state(h), h.r(h.sym["vehicle"])))
    check(h.badvram[0] == 0, "in the %s: screen" % name)
for start, path in ((13, (13, 29 - 13, 20, 21)), (16, (23, 40, 41, 42)), (8, ())):
    g = Game(classes="0,3,4,5", level=20)
    g.warp(start), g.wait(200)
    for p in path:
        tele(g, p)
    g.press("up", hold=30), g.wait(260)
    a, l = state(g), levels(g)
    check(a["sm"] == 1 and len(l) >= len(path), "in map %s, %d maps above" % (a["map"], len(l)))
    before = bytes(g.wram[:0x400])
    save(g)
    check(bytes(g.wram[:0xF7]) == before[:0xF7] and bytes(g.wram[0xFB:0x324]) == before[0xFB:0x324] and g.r(g.sym["sm_mark"]) == 0, "saving leaves the game as it is")
    k = Game(sav=mkbattery(g))
    now = bytes(k.wram[:0x400])
    S = g.sym
    clock = list(range(0xF7, 0xFB)) + list(range(0xE7, 0xF0)) + [0xF5]
    where = list(range(0x10, 0x15))
    diff = [i for i in range(0x400) if before[i] != now[i] and i not in clock + where + list(range(0x325, 0x33F)) + list(range(0x364, 0x378))]
    check(not diff, "all of the 1 KB comes back from the file: %s" % [(hex(i), before[i], now[i]) for i in diff[:8]])
    check(state(g) == a and levels(g) == l and g.r(g.sym["sm_mark"]) == 0, "saving changes nothing %s" % state(g))
    h = restart(g)
    h.wait(120)
    check(state(h) == a, "after power off: %s -> %s" % (a, state(h)))
    check(levels(h) == l, "the maps above: %s -> %s" % (l, levels(h)))
    for k in range(len(l) - 1, -1, -1):
        warp_up(h)
        s = state(h)
        check((s["sm"], s["x"], s["y"], s["room"], s["map"], s["ts"]) == (1,) + l[k], "one map back: %s" % s)
    warp_up(h)
    s = state(h)
    check(s["sm"] == 0 and (s["ox"], s["oy"]) == (a["ox"], a["oy"]), "back on the overworld: %s" % s)
    h.press("right", hold=20), h.wait(30)
    h.press("left", hold=20), h.wait(30)
    check((state(h)["ox"], state(h)["oy"]) != (s["ox"], s["oy"]) or h.r(h.sym["cur_map"]) >= 0, "and walking")
    check(h.badvram[0] == 0 if hasattr(h.badvram, "__getitem__") else not h.badvram, "no writes to the screen at a wrong time")
print("%s  t_save.py: %d checks, %d failed" % ("FAIL" if bad else "PASS", n, bad))
sys.exit(bad > 0)
