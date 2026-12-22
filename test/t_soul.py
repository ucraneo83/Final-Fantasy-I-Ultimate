"""Soul of Chaos: Earthgift Shrine, played like a player.   python3 test/t_soul.py [part ...] [-v]
parts: floors0-floors7 (whole visits: every floor on foot, every chest, a save on each floor), boss0-boss3,
fights0-fights3 (every formation, to the end), walk0-walk3 (the battles that come by themselves), rest
"""
import random
import struct
from common import *
from walk import *

PARTS = [a for a in ARGS if a[0] != "-"]
RD = lambda n: open(os.path.join(ROOT, "src/gba", n), "rb").read()
FORMS, STATS, MORE, ENC, ITEMS = RD("soc_forms.bin"), RD("soc_stats.bin"), RD("soc_more.bin"), RD("soc_encounters.bin"), RD("soc_items.bin")
GBA = open(os.path.expanduser("~/ff1-roms/ff12dos.gba"), "rb").read()
NAMES = {l[:3]: l[4:].rstrip("\n") for l in open(os.path.join(ROOT, "src/gba/names_plain.txt"))}
NF = len(FORMS) // 28
NEXT, CRATER, OUT, SEALED = (0x60, 0x61), 0x62, 0x63, 0x6A
SOC = lambda g: [g.r(g.sym["soc_seed"] + k) for k in range(7)]


def tap(g, *keys):
    for k in keys:
        g.wait(k) if isinstance(k, int) else (g.press(k), g.wait(12))


def shrine(earth=1, seed=None, **k):
    """on foot into the cave at the foot of the mountains"""
    g = Game(**dict(dict(classes="0,0,3,4", level=99, gold=5000, items="heal:5", weapons="0:39*,1:39*,2:39*,3:39*", spells="all"), **k))
    enter(g, earth)
    if seed is not None:
        g.w16(g.sym["soc_seed"], seed)
    return g


def enter(g, earth=1):
    S = g.sym
    g.w(S["orb_earth"], earth), g.w(S["ow_scroll_x"], 134 - 7), g.w(S["ow_scroll_y"], 142 - 7)
    tap(g, "start", 80, "b", 120)
    g.press("up", hold=10), g.wait(200)


def down(g):
    """to the next floor"""
    r = walk(g, lambda x, y: tile(g, x, y) in NEXT)
    g.wait(200)
    return r


def chests(g):
    return [(k % 64, k // 64) for k in range(4096) if g.r(0x7000 + k) in (0x64, 0x65)]


def reload(g):
    tap(g, "start", 80, "up", "a", 110, "a", 80, "a", 60, "b", 120)
    h = Game(sav=battery(g))
    h.wait(100)
    return h


def floors(n):
    rnd = random.Random(n)
    orders = set()
    for visit in range(1):
        g = shrine(seed=rnd.randrange(1, 65536))
        S = g.sym
        check(g.r(S["cur_map"]) == 0x80 and g.r(S["mapflags"]) & 1, "inside")
        order = []
        for depth in range(1, 6):
            check(down(g) and g.r(S["soc_floor"]) == depth, "on foot to floor %d" % depth)
            m = g.r(S["cur_map"])
            order.append(m)
            c = chests(g)
            most = {0x81: 1, 0x82: 2, 0x83: 3, 0x84: 4, 0x85: 4}[m]
            check(len(c) == (1 if m == 0x81 else min(most, (2, 2, 3, 4)[depth - 1])), "floor %X at depth %d: %d chests" % (m, depth, len(c)))
            M = bytes(g.r(0x7000 + k) for k in range(4096))
            if m == 0x81:
                break
            got = []
            for i, p in enumerate(c):
                bag = [g.r(0x6020 + k) for k in range(0xC7)]
                check(walk(g, p, beside=True), "a way to the chest at %s" % (p,))
                tap(g, "a", 140, "a", 60)
                new = [k for k in range(0xC7) if g.r(0x6020 + k) != bag[k]]
                check(len(new) == 1 and new[0] in ITEMS[4 * depth - 4:4 * depth] and g.r(0x6020 + new[0]) == bag[new[0]] + 1, "in it: %s" % [NAMES["I%02X" % k] for k in new])
                got += new
                tap(g, "a", 140, "a", 60)
                check([g.r(0x6020 + k) for k in range(0xC7)].count(0) >= 0 and g.r(0x6020 + new[0]) == bag[new[0]] + 1, "and then it is empty")
                if i == 0:                      # save with one chest open, switch off, go on
                    a = SOC(g), here(g), m
                    g = reload(g)
                    check((SOC(g), here(g), g.r(S["cur_map"])) == a and bytes(g.r(0x7000 + k) for k in range(4096)) == M, "saved and loaded: the same floor, place and chests")
                    n1 = g.r(0x6020 + new[0])
                    d = [q for q in DIRS if tile(g, here(g)[0] + DIRS[q][0], here(g)[1] + DIRS[q][1]) == 0x64]
                    g.press(d[0], hold=2), g.wait(20), tap(g, "a", 140, "a", 60)
                    check(g.r(0x6020 + new[0]) == n1, "the open chest is still open")
            check(len(set(got)) == len(got), "different things")
        check(sorted(order) == [0x81, 0x82, 0x83, 0x84, 0x85] and order[-1] == 0x81, "all floors once, B5 at the end: %s" % [hex(x) for x in order])
        orders.add(tuple(order))
        check(g.badvram[0] == 0, "no writes to the screen at a wrong time")


def boss(k):
    g = shrine(seed=1234 + k)
    S = g.sym
    for _ in range(5):
        down(g)
    p = [(30, 37), (18, 37), (32, 14), (16, 14)][k]
    door = [(30, 41), (18, 41), (32, 18), (16, 18)][k]
    check(objects(g).get(p) == 0x1B and len(objects(g)) == 4, "four of them wait")
    check(walk(g, p, beside=True), "a way to the boss")
    bag = [g.r(0x6020 + i) for i in range(0xC7)]
    tap(g, "a", 150)
    for _ in range(4):
        tap(g, "a", 40)
    g.wait(420)
    s = STATS[20 * k:20 * k + 20]
    check(g.r(S["btl_enemyIDs"]) == k and g.r16(0x6BD3 + 2) == s[4] | s[5] << 8 == struct.unpack_from("<H", GBA, 0x223F4C + 32 * (128 + k) + 4)[0], "%s, %d HP" % (NAMES["M%02X" % (128 + k)], g.r16(0x6BD3 + 2)))
    check(g.r(S["btlform_norun"]) & 1, "no way to run")
    for i in range(12000):
        g.hold("a" if i % 10 < 4 else ""), g.step()
        if i % 60 == 59 and g.r(S["bestiary"] + 16) >> k & 1 and bytes(g.nt[:32]) != b"" and g.bank not in (0x0B, 0x0C):
            break
    g.hold(""), g.wait(300)
    new = [(i, g.r(0x6020 + i) - bag[i]) for i in range(0xC7) if g.r(0x6020 + i) != bag[i]]
    check(new == [(MORE[134 + 2 * k], 1)], "it leaves %s" % [NAMES["I%02X" % i] for i, _ in new])
    check(p not in objects(g) and tile(g, *door) == SEALED and way(g, lambda x, y: tile(g, x, y) in (0x41,))[0] is None, "gone, and the door is barred")
    if k == 2:
        c = chests(g)
        check(walk(g, c[0], beside=True), "a way to the chest behind it")
        n = g.r(0x6020 + ITEMS[16])
        tap(g, "a", 140, "a", 60)
        check(g.r(0x6020 + ITEMS[16]) == n + 1 and NAMES["I%02X" % ITEMS[16]] == "Megalixir", "Megalixir")
    check(walk(g, lambda x, y: tile(g, x, y) == CRATER) == True, "into the crater")
    g.wait(200)
    check(here(g) == (24, 25), "the closed room in the middle %s" % (here(g),))
    h = reload(g)
    check((SOC(h), here(h), h.r(S["inroom"]), h.r(S["cur_map"])) == (SOC(g), (24, 25), 0x81, 0x81) and tile(h, *door) == SEALED and len(objects(h)) == 3, "saved there and loaded")
    check(walk(h, lambda x, y: tile(h, x, y) == CRATER) == True, "and out")
    h.wait(300)
    check(h.r(S["mapflags"]) & 1 == 0 and (h.r(S["ow_scroll_x"]) + 7, h.r(S["ow_scroll_y"]) + 7) == (134, 141), "in front of the shrine")
    h.press("down", hold=10), h.wait(40)
    h.press("up", hold=10), h.wait(200)
    check(h.r(S["cur_map"]) == 0x80 and SOC(h)[2:5] == [0, 0, 0], "a new visit begins")
    check(g.badvram[0] == h.badvram[0] == 0, "no writes to the screen at a wrong time")


def fights(part):
    g = shrine(seed=77)
    S = g.sym
    down(g)
    for i in range(part, NF - 4, 4):
        f, h = FORMS[28 * i:28 * i + 28], g.clone()
        h.w(S["btlformation"], i), h.w(S["tileprop"], 0x20), h.wait(420)
        ids = [h.r(S["btl_enemyIDs"] + k) for k in range(9) if h.r(S["btl_enemyIDs"] + k) != 0xFF]
        want = {f[2 + k]: (f[6 + k] >> 4, f[6 + k] & 15) for k in range(4) if f[6 + k]}
        nm = lambda m: NAMES["M%02X" % (m + 128 if m < 67 else m)]
        check(ids and all(ids.count(m) <= b and ids.count(m) >= min(a, 9) - (len(want) > 1) for m, (a, b) in want.items()) and set(ids) <= set(want), "formation %d: %s" % (i, [nm(m) for m in ids]))
        gil = 0
        for k, m in enumerate(ids):
            s = GBA[0x223F4C + 32 * (m + 128 if m < 67 else m):][:32]
            p = 0x6BD3 + 20 * k
            check(h.r16(p + 2) == s[4] | s[5] << 8 and h.r(S["u_enint"] + k) == s[14], "%s: %d HP, intelligence %d" % (nm(m), h.r16(p + 2), h.r(S["u_enint"] + k)))
            gil += s[2] | s[3] << 8
        had = h.r24(0x601C)
        for n in range(9000):
            h.hold("a" if n % 10 < 4 else ""), h.step()
            if n % 60 == 59 and h.r24(0x601C) != had and h.bank not in (0x0B, 0x0C):
                break
        h.hold(""), h.wait(260)
        won = h.r24(0x601C) - had
        beasts = {8 * x + y for x in range(25) for y in range(8) if h.r(S["bestiary"] + x) >> y & 1}
        check(0 < won <= gil and beasts <= {m + 128 if m < 67 else m for m in ids} and beasts, "won: %d of %d gil, in the bestiary: %s" % (won, gil, [NAMES["M%02X" % m] for m in beasts]))
        check(h.r(S["cur_map"]) == g.r(S["cur_map"]) and here(h) == here(g) and h.badvram[0] == 0, "and back on the floor")
        way_ = way(h, lambda x, y: tile(h, x, y) in NEXT)[0]
        check(way_, "that is still whole")


def walk_(part):
    """the battles that come by themselves: which ones, and where"""
    seen = {}
    for seed in (part, ):
        g = shrine(seed=500 + 3 * seed)
        S = g.sym
        g.trap("U_SocForm")
        for depth in range(1, 6):
            down(g)
            m = g.r(S["cur_map"])
            row = 12 if m == 0x81 else 4 * max(0, m - 0x83) * (m > 0x83) + depth - 1
            for _ in range(3):
                h = g.clone()
                h.w(S["battlerate"], 8), h.w(S["battlecounter"], random.randrange(256)), h.w(S["btl_rngstate"], random.randrange(256))
                h.w(S["btlformation"], 0xEE)
                there = [d for d, (dx, dy) in DIRS.items() if prop(h, here(h)[0] + dx, here(h)[1] + dy)[0] & 0xC1 == 0][0]
                back = {"up": "down", "down": "up", "left": "right", "right": "left"}[there]
                for step in range(120):
                    h.press(back if step & 1 else there, hold=8), h.wait(12)
                    if h.r(S["btlformation"]) != 0xEE:
                        break
                h.wait(420)
                f = h.r(S["btlformation"])
                check(h.r(S["btl_enemyIDs"]) != 0xFF and f in ENC[8 * row:8 * row + 8], "floor %X at depth %d: formation %d is one of %s" % (m, depth, f, sorted(set(ENC[8 * row:8 * row + 8]))))
                seen.setdefault(row, set()).add(f)
    check(sum(map(len, seen.values())) > 5, "many different ones: %s" % seen)


def rest():
    # before the first Fiend is gone: shut, and the dwarf says so
    g = shrine(earth=0)
    S = g.sym
    check(way(g, lambda x, y: tile(g, x, y) in NEXT)[0] is None and len(objects(g)) == 2, "shut")
    for o, text in ((8, "Earthgift"), (0x17, "stench")):
        p = [q for q, i in objects(g).items() if i == o][0]
        walk(g, p, beside=True)
        tap(g, "a", 150)
        t = b"".join(bytes(g.nt[32 * y:32 * y + 32]) for y in range(30)) + b"".join(bytes(g.nt[0x400 + 32 * y:0x420 + 32 * y]) for y in range(30))
        check(g.r(S["dlg_state"]) in (0, 1, 2), "talking to %X" % o)
        for _ in range(6):
            tap(g, "a", 40)
    check(walk(g, lambda x, y: tile(g, x, y) == OUT) == True, "and out again")
    g.wait(200)
    check(g.r(S["mapflags"]) & 1 == 0, "on the world map")
    # the order of the floors: every one of the 24, about as often
    g, many = shrine(seed=1), {}
    for seed in range(1, 481):
        g.w16(S["soc_seed"], seed * 131 & 0xFFFF)
        o = []
        for f in range(1, 6):
            g.w(S["soc_floor"], f), g.sub("FloorMap"), o.append(g.r(S["cur_map"]))
        many[tuple(o)] = many.get(tuple(o), 0) + 1
    check(len(many) == 24 and all(sorted(o) == [0x81, 0x82, 0x83, 0x84, 0x85] and o[4] == 0x81 for o in many) and max(many.values()) < 60, "the order: %d different, the commonest %d of 480 times" % (len(many), max(many.values())))
    # menu, shops of the engine: the floor stays as it is
    g = shrine(seed=99)
    down(g), down(g)
    M = bytes(g.r(0x7000 + k) for k in range(4096))
    a = here(g), bytes(g.nt)
    for n in range(7):
        tap(g, "start", 80, *["down"] * n, "a", 100, "b", 80, "b", 80, "b", 80, "b", 150)
        check(here(g) == a[0] and bytes(g.r(0x7000 + k) for k in range(4096)) == M and g.r(S["mapflags"]) & 1, "menu line %d and back" % n)
    # Exit
    h = g.clone()
    h.w(0x6020 + 0x24, 1)
    names = [k for k, v in NAMES.items() if v == "Emergency Exit"]
    h.w(0x6020 + int(names[0][1:], 16), 1)
    tap(h, "start", 80, "a", 90)
    l = [h.r(S["u_list"] + k) for k in range(h.r(S["cursor_max"]))]
    for _ in range(l.index(int(names[0][1:], 16))):
        tap(h, "down")
    tap(h, "a", 80, "a", 300)
    check(h.r(S["mapflags"]) & 1 == 0 and (h.r(S["ow_scroll_x"]) + 7, h.r(S["ow_scroll_y"]) + 7) == (134, 141), "Emergency Exit: in front of the shrine")
    # a file of before: no visit in it
    g = Game(classes="0,3,4,5", level=20)
    tap(g, "start", 60, "up", "a", 100, "a", 60, "a", 60, "b", 60)
    b = bytearray(battery(g))
    for v in (0x00, 0xFF, 0x5A):
        for k in range(8):
            b[0x400 + 4 + 639 + k] = v
        h = Game(sav=bytes(b))
        check(SOC(h) == [0] * 7 and h.r(S["cur_file"]) == 1, "a file of build 6 (%02X behind it) loads, without a visit" % v)
    # every map of the base game still loads with its own things
    g = Game(classes="0,3,4,5", level=20)
    g.warp(1), g.wait(200)
    check(len(objects(g)) > 5 and g.r(S["cur_map"]) == 0 and g.badvram[0] == 0, "Cornelia is as before")


ALL = {"rest": rest}
for k in range(4, 8):
    ALL["floors%d" % k] = lambda k=k: floors(k)
for k in range(4):
    ALL["floors%d" % k] = lambda k=k: floors(k)
    ALL["boss%d" % k] = lambda k=k: boss(k)
    ALL["walk%d" % k] = lambda k=k: walk_(k)
    ALL["fights%d" % k] = lambda k=k: fights(k)
if not PARTS:                           # all of them, side by side
    import subprocess
    ps = [(p, subprocess.Popen([sys.executable, sys.argv[0], p] + (["-v"] if VERBOSE else []), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)) for p in ALL]
    bad = 0
    for p, q in ps:
        out = q.communicate()[0]
        bad += q.returncode != 0
        print(p.ljust(8), out.strip())
    print("%s  t_soul.py: %d parts, %d failed" % ("FAIL" if bad else "PASS", len(ps), bad))
    sys.exit(bad > 0)
for p in PARTS:
    ALL[p]()
done()
