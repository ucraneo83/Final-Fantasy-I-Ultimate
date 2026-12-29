"""Soul of Chaos: Earthgift Shrine and Hellfire Chasm, played like a player.   python3 test/t_soul.py [part ...] [-v]
parts (e = Earthgift Shrine, h = Hellfire Chasm): efloors*, hfloors* (whole visits: every floor on foot, every chest, a
save on each floor), eboss*, hboss*, efights*, hfights* (every formation, to the end), ewalk*, hwalk* (the battles that
come by themselves), world* (by canoe, ship and airship), folk, erest, hrest"""
from soul import *


def floors(d, n):
    rnd = random.Random(n + 10 * d)
    g, D = visit(d, seed=rnd.randrange(1, 65536)), soc.DUNGEONS[d]
    S = g.sym
    check(g.r(S["cur_map"]) == 0x80 + FIRST[d] and g.r(S["mapflags"]) & 1, "inside")
    order = []
    for depth in range(1, DEPTH[d] + 1):
        check(down(g) and g.r(S["soc_floor"]) == depth, "on foot to floor %d" % depth)
        m = g.r(S["cur_map"])
        order.append(M_(m))
        c, places = chests(g), PLACES[d][(m & 0x7F) - FIRST[d]]
        check(len(c) == min(places, many(M_(m), depth)), "map %d at depth %d: %d chests" % (M_(m), depth, len(c)))
        if depth == 10 or m == 0x81:
            break
        if depth == 5:                              # one of the bosses, or it does not go on
            check(way(g, lambda x, y: (x, y) in stairs(g))[0] is None, "no way on before a boss is beaten")
            k = n % 2
            check(walk(g, [(22, 15), (22, 38)][k], beside=True), "to a boss")
            talk(g)
            for _ in range(2 - k):
                g.wait(400), g.w16(0x6BD3 + 2, 1), win(g), tap(g, "a", 60, "a", 60, "a", 60)
            g.wait(200)
            check(walk(g, lambda x, y: tile(g, x, y) == CRATER) and (g.wait(200) or here(g) == (35, 45)), "by the crater into the closed room %s" % (here(g),))
            continue
        if g.r(S["soc_set"]) == WORLD:
            check(raise_airship(g), "Thule, the palm, the airship")
        got = []
        for i, p in enumerate(c):
            check(go(g, p, beside=True), "a way to the chest at %s" % (p,))
            bag, gil = [g.r(0x6020 + k) for k in range(0xC7)], g.r24(0x601C)       # (a soldier on the way may leave something)
            tap(g, "a", 140, "a", 60)
            new = [k for k in range(0xC7) if g.r(0x6020 + k) != bag[k]]
            can = [thing(d, depth, k) for k in range(max(places, 1))]
            if new:
                check(len(new) == 1 and new[0] in can and g.r(0x6020 + new[0]) == bag[new[0]] + 1, "in it: %s" % [NAMES["I%02X" % k] for k in new])
                got += new
            else:
                check((g.r24(0x601C) - gil,) in can, "in it: %d gil" % (g.r24(0x601C) - gil))
                got.append((g.r24(0x601C) - gil,))
            a = [g.r(0x6020 + k) for k in range(0xC7)], g.r24(0x601C)
            tap(g, "a", 140, "a", 60)
            check(a == ([g.r(0x6020 + k) for k in range(0xC7)], g.r24(0x601C)), "and then it is empty")
            if i == 0:                              # save with one chest open, switch off, go on
                a, M = (SOC(g), here(g), m, state(g)), view(g)
                g = reload(g)
                check((SOC(g), here(g), g.r(S["cur_map"]), state(g)) == a and view(g) == M and window(g), "saved and loaded: the same floor, place and chests")
                b = [g.r(0x6020 + k) for k in range(0xC7)], g.r24(0x601C)
                q = [q for q in DIRS if ((here(g)[0] + DIRS[q][0]) % size(g)[0], (here(g)[1] + DIRS[q][1]) % size(g)[1]) == tuple(p)]
                check(q, "map %d: still beside the chest at %s: %s" % (m, p, here(g)))
                if q:
                    g.press(q[0], hold=2), g.wait(20), tap(g, "a", 140, "a", 60)
                check(b == ([g.r(0x6020 + k) for k in range(0xC7)], g.r24(0x601C)), "the open chest is still open")
        check(len(set(got)) == len(got), "different things")
    pool = [149 if m in soc.WORLDS else m for m in order]
    check(sorted(pool) == sorted(x for x in D["maps"][1:] if x not in (210, 211)) and all(order[k - 1] == m for k, m in D["fixed"].items()), "all floors once, the bosses where they belong: %s" % order)
    check(g.badvram[0] == 0, "no writes to the screen at a wrong time")
    if VERBOSE:
        print("the longest wait for somebody in the way: %d seconds" % longest[0])


BOSS = [  # floor, place, door, in the closed room
    [(5, (30, 37), (30, 41), (24, 25)), (5, (18, 37), (18, 41), (24, 25)), (5, (32, 14), (32, 18), (24, 25)), (5, (16, 14), (16, 18), (24, 25))],
    [(5, (22, 15), (22, 21), (35, 45)), (5, (22, 38), (22, 44), (35, 45)), (10, (48, 24), (48, 30), (51, 16)), (10, (22, 24), (22, 30), (51, 16))]]


def boss(d, k):
    g = visit(d, seed=385 + 1000 * (d == 0) + k)
    S = g.sym
    depth, p, door, room = BOSS[d][k]
    check(deep(g, depth) and here(g), "to floor %d" % depth)
    check(walk(g, p, beside=True), "a way to the boss")
    check(objects(g).get(p) in (0x1C, 0x1D) and len(floor(g)["people"]) == (4, 2)[d], "it waits there")
    h = g.clone()
    h.wait(40)
    ok, order, _ = moves(h, next(i for i in range(15) if h.r(S["mapobj"] + 16 * i) and person(h, i) == p))
    check(ok, "and moves as on the GBA: %s" % order)
    if VERBOSE:
        h.shot("/tmp/statue_%d_%d.png" % (d, k))
    bag, own = [g.r(0x6020 + i) for i in range(0xC7)], []
    ids = [[0], [1], [2], [3]][k] if d == 0 else [[4, 5], [6], [7], [8]][k]
    talk(g)
    for j, m in enumerate(ids):
        g.wait(420)
        s, name = STATS[20 * m:20 * m + 20], NAMES["M%02X" % (128 + m)]
        hp = struct.unpack_from("<H", GBA, 0x223F4C + 32 * (128 + m) + 4)[0]
        check(g.r(S["btl_enemyIDs"]) == m and g.r16(0x6BD3 + 2) == s[4] | s[5] << 8 and hp - 700 <= g.r16(0x6BD3 + 2) <= hp, "%s, %d HP" % (name, g.r16(0x6BD3 + 2)))
        check(g.r(S["btlform_norun"]) & 1, "no way to run")
        win(g)
        check(g.r(S["bestiary"] + (128 + m) // 8) >> (m % 8) & 1, "%s is beaten" % name)
        own += [MORE[134 + 2 * m]] * (MORE[135 + 2 * m] > 0)
        if j + 1 < len(ids):
            tap(g, "a", 60, "a", 60, "a", 60)
    new = [(i, g.r(0x6020 + i) - bag[i]) for i in range(0xC7) if g.r(0x6020 + i) != bag[i]]
    check([i for i, _ in new] == sorted(set(own)), "it leaves %s" % [NAMES["I%02X" % i] for i, _ in new])
    check(p not in objects(g) and tile(g, *door) == SEALED and way(g, lambda x, y: tile(g, x, y) in (floor(g)["floor"], 0x3D))[0] is None, "gone, and the door is barred")
    c = [q for q in chests(g) if way(g, q, beside=True)[0] is not None or way(g, q, beside=True)[1]]
    if (d, k) in ((0, 2), (1, 3)):
        check(len(c) == 1 and walk(g, c[0], beside=True), "a way to the chest behind it")
        i = thing(d, depth, 0)
        n = g.r(0x6020 + i)
        tap(g, "a", 140, "a", 60)
        check(g.r(0x6020 + i) == n + 1, "in it: %s" % NAMES["I%02X" % i])
    else:
        check(not c, "no chest here")
    check(walk(g, lambda x, y: tile(g, x, y) == CRATER) == True, "into the crater")
    g.wait(200)
    check(here(g) == room, "the closed room %s" % (here(g),))
    h = reload(g)
    check((SOC(h), here(h), h.r(S["inroom"]), h.r(S["cur_map"])) == (SOC(g), room, 0x81, g.r(S["cur_map"])) and tile(h, *door) == SEALED and not lost(h), "saved there and loaded")
    if depth == 5 and d == 1:
        i = h.clone()
        check(down(i) and i.r(S["soc_floor"]) == 6 and SOC(i)[3:5] == [0, 0], "and on to floor 6")
    check(walk(h, lambda x, y: tile(h, x, y) == CRATER) == True, "and out")
    h.wait(300)
    check(h.r(S["mapflags"]) & 1 == 0 and (h.r(S["ow_scroll_x"]) + 7, h.r(S["ow_scroll_y"]) + 7) == CAVE[d], "in front of the cave")
    h.press("down", hold=10), h.wait(40)
    h.press("up", hold=10), h.wait(200)
    check(h.r(S["cur_map"]) == 0x80 + FIRST[d] and SOC(h)[2:5] == [0, 0, 0], "a new visit begins")
    check(g.badvram[0] == h.badvram[0] == 0, "no writes to the screen at a wrong time")


def fights(d, part, parts):
    g = visit(d, seed=77)
    S = g.sym
    down(g)
    nb = len(soc.DUNGEONS[d]["bosses"])
    for i in range(part, STARTS[d + 1] - STARTS[d], parts):
        o = 28 * (STARTS[d] + i)
        f, h = FORMS[o:o + 28], g.clone()
        h.w(S["btlformation"], i), h.w(S["tileprop"], 0x20), h.wait(420)
        ids = [h.r(S["btl_enemyIDs"] + k) for k in range(9) if h.r(S["btl_enemyIDs"] + k) != 0xFF]
        want = {}
        for k in range(4):
            if f[6 + k]:
                a, b = want.get(f[2 + k], (0, 0))
                want[f[2 + k]] = a + (f[6 + k] >> 4), b + (f[6 + k] & 15)
        nm = lambda m: NAMES["M%02X" % (m + 128 if m < 67 else m)]
        check(ids and all(ids.count(m) <= b and ids.count(m) >= min(a, 9) - (len(want) > 1) for m, (a, b) in want.items()) and set(ids) <= set(want), "formation %d: %s" % (i, [nm(m) for m in ids]))
        gil = 0
        for k, m in [(k, h.r(S["btl_enemyIDs"] + k)) for k in range(9) if h.r(S["btl_enemyIDs"] + k) != 0xFF]:     # (places can be empty)
            s = GBA[0x223F4C + 32 * (m + 128 if m < 67 else m):][:32]
            p = 0x6BD3 + 20 * k
            check(h.r16(p + 2) == s[4] | s[5] << 8 and h.r(S["u_enint"] + k) == s[14], "%s: %d HP, intelligence %d" % (nm(m), h.r16(p + 2), h.r(S["u_enint"] + k)))
            gil += s[2] | s[3] << 8
            if m < 67:                              # what is looked up in its list during the battle: HP, hits, criticals, ailment, weaknesses...
                a = h.r16(p)
                check(bytes(h.r(a + q) for q in range(4, 20)) == RD("soc_stats.bin")[20 * m + 4:20 * m + 20], "%s: its list is whole" % nm(m))
        if i < nb:                                  # (the bosses: `boss`)
            continue
        had = h.r24(0x601C)
        for n in range(9000):
            if n == 2400:                           # (long ones: as good as won)
                for k in range(9):
                    if h.r16(0x6BD3 + 20 * k + 2) > 1:
                        h.w16(0x6BD3 + 20 * k + 2, 1)
            h.hold("a" if n % 10 < 4 else ""), h.step()
            if n % 60 == 59 and h.r24(0x601C) != had and h.bank not in (0x0B, 0x0C):
                break
        h.hold(""), h.wait(260)
        won = h.r24(0x601C) - had
        beasts = {8 * x + y for x in range(25) for y in range(8) if h.r(S["bestiary"] + x) >> y & 1}
        check(0 < won <= gil and beasts <= {m + 128 if m < 67 else m for m in ids} and beasts, "won: %d of %d gil, in the bestiary: %s" % (won, gil, [NAMES["M%02X" % m] for m in beasts]))
        check(h.r(S["cur_map"]) == g.r(S["cur_map"]) and here(h) == here(g) and h.badvram[0] == 0, "and back on the floor")
        check(way(h, lambda x, y: (x, y) in stairs(h), alone=True)[0], "that is still whole")


def starts(part):
    """every formation begins 12 times: how many of whom, never nobody; and they stand where there is room for them"""
    for d in (0, 1):
        g = visit(d, seed=77)
        S = g.sym
        down(g)
        rnd = random.Random(part)
        for i in range(len(soc.DUNGEONS[d]["bosses"]) + part, STARTS[d + 1] - STARTS[d], 6):
            f = FORMS[28 * (STARTS[d] + i):][:28]
            size = [f[1] >> 2 * k & 1 for k in range(4)]
            used = {size[k] for k in range(4) if f[6 + k]}
            check(f[0] >> 4 == (2 if len(used) == 2 else used.pop()), "formation %d: its layout fits the sizes" % i)
            most = {0: (9, 0), 1: (0, 4), 2: (6, 2)}[f[0] >> 4]
            seen, bad = {}, []
            for _ in range(12):
                h = g.clone()
                h.w(S["battlecounter"], rnd.randrange(256)), h.w(S["btl_rngstate"], rnd.randrange(256))
                h.w(S["btlformation"], i), h.w(S["tileprop"], 0x20), h.wait(100)
                ids = [h.r(S["btl_enemyIDs"] + k) for k in range(9) if h.r(S["btl_enemyIDs"] + k) != 0xFF]
                left = list(most)
                for k in range(4):
                    if not f[6 + k]:
                        continue
                    n, lo, hi = ids.count(f[2 + k]), f[6 + k] >> 4, f[6 + k] & 15
                    if f[2:6].count(f[2 + k]) == 1 and not min(lo, left[size[k]]) <= n <= min(hi, left[size[k]]):
                        bad.append(ids)
                    left[size[k]] -= min(n, left[size[k]])
                    seen.setdefault(k, set()).add(n)
                if not ids or not set(ids) <= {f[2 + k] for k in range(4) if f[6 + k]}:
                    bad.append(ids)
            check(not bad, "formation %d: how many: %s %s" % (i, {k: sorted(v) for k, v in seen.items()}, bad[:2]))


def alone(g, water=False):
    """walks up and down (or sails) until a battle comes; its number"""
    S = g.sym
    check(1 <= g.r(S["battlerate"]) <= 6, "there are battles here")
    g.w16(S["u_rnd"], random.randrange(1, 65536)), g.w(S["btl_rngstate"], random.randrange(256))
    g.w(S["btlformation"], 0xEE)
    ok = (lambda q: KINDS[tile(g, *q)] & 0x7F in ((5,) if water else (0, 1, 2, 3))) if g.r(S["soc_set"]) == WORLD else (lambda q: prop(g, *q)[0] & 0xC1 == 0)
    x, y = here(g)
    W, H = size(g)
    there = [d for d, (a, b) in DIRS.items() if ok(((x + a) % W, (y + b) % H))][0]
    back = {"up": "down", "down": "up", "left": "right", "right": "left"}[there]
    for step in range(4000):                      # (at sea 10 in 1024: 700 steps without a battle do happen)
        g.w(S["battlecounter"], 15)                 # (as after a long walk)
        g.press(back if step & 1 else there, hold=8), g.wait(12)
        if g.r(S["btlformation"]) != 0xEE:
            break
    f, met = g.r(S["btlformation"]), set()
    for _ in range(14):                             # (some run away in the first round)
        g.wait(30)
        if _ > 2:
            met |= {g.r(S["btl_enemyIDs"] + k) for k in range(9)} - {0xFF}
    d = g.r(S["soc_dun"])
    o = 28 * (STARTS[d] + f)
    check(met and met <= {FORMS[o + 2 + k] for k in range(4) if FORMS[o + 6 + k]}, "its monsters are there")
    return f


def walk_(d, part):
    """the battles that come by themselves: which ones, and where"""
    g0, seen = visit(d, seed=500 + 3 * part), {}
    S = g0.sym
    for depth in range(1 + part % 2, DEPTH[d] + 1, 2):
        g = g0.clone()
        deep(g, depth)
        m = g.r(S["cur_map"])
        if GBA[soc.G_WARPS + 8 * M_(m) + 6] == 0 and g.r(S["soc_set"]) != WORLD:
            check(g.r(S["battlerate"]) == 0, "map %d: no battles by chance, as on the GBA" % M_(m))
            continue
        for w in (False, True) if g.r(S["soc_set"]) == WORLD else (False,):
            row = ROWOF[m & 0x7F] + (w if g.r(S["soc_set"]) == WORLD else (depth - 1) // 10)
            can = ENC[8 * row:8 * row + 8]
            for _ in range(3 if d else 8):          # (few floors of the first dungeon have battles: three times the same is chance)
                h = g.clone()
                if w:
                    rate = h.r(S["battlerate"])         # (sail() switches the battles off)
                    check(sail(h, (h.r(S["soc_shipx"]), h.r(S["soc_shipy"]))) is not None, "on board"), h.wait(20), h.w(S["battlerate"], rate)
                f = alone(h, w)
                check(f in can, "map %d at depth %d%s: formation %d is one of %s" % (M_(m), depth, " at sea" * w, f, sorted(set(can))))
                seen.setdefault(row, set()).add(f)
    # the rows are the ones of the GBA
    rows, first = soc.encounters(GBA)
    check(list(ROWOF) == first and sum(map(len, rows)) * 8 == len(ENC), "%d rows" % sum(map(len, rows)))
    check(sum(map(len, seen.values())) > len(seen), "many different ones: %s" % seen)


def first_floor(g, seed):
    h = g.clone()
    S = h.sym
    h.w16(S["soc_seed"], seed), h.w(S["soc_floor"], 1), h.sub("FloorMap")
    return h.r(S["cur_map"])


def to_world(k, up=True):
    """up: the airship is already out of the sands"""
    m, g = 0x90 + k, visit(1)
    S = g.sym
    for seed in range(1, 400):
        if first_floor(g, seed) == m:
            break
    g.w16(S["soc_seed"], seed)
    check(down(g) and g.r(S["cur_map"]) == m and g.r(S["soc_set"]) == WORLD, "to world %d" % (k + 1))
    if up:
        g.w(S["soc_flag"], g.r(S["soc_flag"]) | 3)
        g.w(S["soc_airx"], floor(g)["more"][1][0]), g.w(S["soc_airy"], floor(g)["more"][1][1])
    return g, S


def worldchests(k):
    """a way to all five places, and a chest that is opened beside the airship"""
    g, S = to_world(k)
    places = set()                                  # (which of the 5 have a chest depends on the visit)
    f = next(x for x in FLOORS if x["n"] == soc.WORLDS[k])
    for i, (x, y) in enumerate(f["chests"]):
        h = g.clone()
        h.w(S["soc_mask"], h.r(S["soc_mask"]) | 1 << i), h.sub("Dress")
        used = sail(h, (x, y), beside=True)
        check(used is not None and h.badvram[0] == 0, "a way to the place at %s: %s" % ((x, y), used))
        if 8 in used and here(h) == (h.r(S["soc_airx"]), h.r(S["soc_airy"])):
            h.press("a"), h.wait(60)
            check(h.r(S["soc_veh"]) == 0 and h.r(S["dlg_line"]), "A opens it, the airship stays")
    for seed in range(1, 30):
        h = g.clone()
        h.w16(S["soc_seed"], seed), h.sub("ChestMask")
        places |= {i for i in range(5) if h.r(S["soc_here"]) >> i & 1}
    check(places == set(range(5)), "all five are used")


def worldthule(k):
    """Thule, the palm that raises the airship, and the way out without it: not from the second one"""
    g, S = to_world(k, False)
    t, palm = (tuple(o[2:4]) for o in floor(g)["people"])
    check(g.r(S["soc_airx"]) == 0xFF, "no airship yet")
    h = g.clone()
    if sail(h, palm, beside=True) is not None:
        tap(h, "a", 200)
        check(h.r(S["soc_airx"]) == 0xFF and not h.r(S["dlg_state"]), "before Thule has told of it nothing happens at the palm")
    h = g.clone()
    used = sail(h, t, beside=True)
    check(t in objects(h), "he is there")
    check(used is not None, "to Thule: %s" % used)
    colours = bytes(h.r(S["cur_pal"] + k) for k in range(32))
    h.press("a"), h.wait(110)
    box = bytes(h.r(S["cur_pal"] + k) for k in range(4))
    check(box[2:] == b"\x01\x30" and h.r(S["dlg_state"]) and tuple(h.pal[2:4]) == (1, 0x30), "he talks, in a blue box")
    for _ in range(9):
        tap(h, "a", 60)
    check(bytes(h.r(S["cur_pal"] + k) for k in range(32)) == colours and bytes(h.pal[:16]) == colours[:16], "and the map has its colours again")
    check(sail(h, palm, beside=True) is not None and palm in objects(h), "to the palm")
    h.press("a", hold=2)
    shaken = set()
    for _ in range(200):
        h.wait(1)
        shaken.add(h.r(S["move_ctr_x"]) if not hasattr(h, "scroll") else h.scroll[0])
    check((h.r(S["soc_airx"]), h.r(S["soc_airy"])) == tuple(floor(h)["more"][1]) and h.r(S["mapflags"]) & 1, "the airship comes up from the sands")
    check(h.badvram[0] == 0 and here(h) is not None, "no writes to the screen at a wrong time")
    check(h.r(S["dlg_state"]) or h.r(S["soc_ev"] + 1), "that is said, too"), tap(h, "a", 100, "a", 60)
    b = reload(h)
    check(b.r(S["soc_airx"]) == h.r(S["soc_airx"]), "saved and loaded: it is there")
    check(sail(h, (h.r(S["soc_airx"]), h.r(S["soc_airy"]))) is not None, "to the airship"), h.wait(10)
    tap(h, "a", 30)
    check(h.r(S["soc_veh"]) == 8, "and it flies")
    h = g.clone()
    h.w(S["soc_airx"], 0xFF)
    used = sail(h, stairs(g)[0])
    check((used is None) == (k == 1), "the way out without the airship: %s" % used)
    if used:
        h.wait(200)
        check(h.r(S["soc_floor"]) == 2, "on the next floor")
    h = g.clone()
    h.w(S["item_canoe"], 0), h.w(S["has_canoe"], 0)
    W, H = size(g)
    r = [(a, b) for b, q in enumerate(squares(g)) for a, t in enumerate(q) if KINDS[t] & 0x7F == 4]
    for q in r:
        used = sail(h, q, beside=True, air=False)
        if used is not None and 2 not in used:
            p = here(h)
            d = [d for d, (a, b) in DIRS.items() if ((p[0] + a) % W, (p[1] + b) % H) == q][0]
            h.press(d, hold=8), h.wait(30)
            check(here(h) == p, "no river without a canoe")
            break


def worldship(k):
    """on board: its music, no landing at a coast, a save"""
    g, S = to_world(k)
    check(sail(g, (g.r(S["soc_shipx"]), g.r(S["soc_shipy"]))) is not None, "on board")
    g.wait(10)
    check(g.r(S["soc_veh"]) == 4 and g.r(S["dlgmusic_backup"]) == 0x45, "the ship, and its music")
    a = here(g)
    g.w(S["battlerate"], 0)
    for d, (dx, dy) in DIRS.items():
        if KINDS[tile(g, a[0] + dx, a[1] + dy)] & 0x7F in (0, 1, 2, 3, 6):
            g.press(d, hold=6), g.wait(30)
            check(here(g) == a, "no landing at a coast")
            break
    b = reload(g)
    check(state(b) == state(g) and b.r(S["soc_veh"]) == 4, "saved on board and loaded: %s" % (state(b),))
    check(g.badvram[0] == b.badvram[0] == 0, "no writes to the screen at a wrong time")


def worldair(k):
    """the airship: takes off and lands with A, not on the water; nobody attacks it"""
    h, S = to_world(k)
    x = stairs(h)[0]
    check(sail(h, (h.r(S["soc_airx"]), h.r(S["soc_airy"]))) is not None, "to the airship"), h.wait(10)
    tap(h, "a", 30)
    check(h.r(S["soc_veh"]) == 8 and h.r(S["dlgmusic_backup"]) == 0x46, "takes off, with its music")
    h.w(S["battlerate"], 255), h.w(S["btlformation"], 0xEE)
    flown = tried = 0
    for n in range(size(h)[0]):                     # once around the world
        p = here(h)
        h.press("left", hold=4), h.wait(12)
        flown += here(h) != p
        if KINDS[tile(h, *here(h))] & 0x7F in (5, 6) and n % 9 == 8:
            tap(h, "a", 20)
            tried += 1
            check(h.r(S["soc_veh"]) == 8, "no landing on water or rocks")
    check(flown > size(h)[0] - 4 and tried and h.r(S["btlformation"]) == 0xEE, "around the world without a battle (%d squares)" % flown)
    b = reload(h)
    check(state(b) == state(h) and b.r(S["soc_veh"]) == 8, "saved in the air and loaded")
    check(sail(b, x) is not None, "and on")
    b.wait(200)
    check(b.r(S["soc_floor"]) == 2 and b.r(S["soc_veh"]) == 0, "on the next floor, on foot")
    check(h.badvram[0] == b.badvram[0] == 0, "no writes to the screen at a wrong time")


def folk(part):
    """the maze with 32 people (15 at a time) and the ruins with the bats: they walk, and all of them can be talked to"""
    said, who = set(), set()
    g = visit(1)
    S = g.sym
    for seed in range(1 + 7 * part, 400):
        if first_floor(g, seed) == (0x89, 0x8B)[part % 2]:
            break
    g.w16(S["soc_seed"], seed)
    check(down(g), "there")
    o = objects(g)
    check((3, 0)[part % 2] < len(o) <= 15 and len(floor(g)["people"]) == 32, "32 of them, %d near the party" % len(o))
    a = dict(o)
    g.wait(600)
    check(len(set(a) & set(objects(g))) < max(len(o) - 1, 1), "they walk about")
    met, (W, H) = 0, size(g)
    for n in range(15):
        h = g.clone()
        i = 16 * n
        for _ in range((8, 24)[part % 2]):             # (the bats are quick)
            if not h.r(S["mapobj"] + i):
                break
            p = person(h, n)
            if walk(h, p, beside=True):
                d = [d for d, (a, b) in DIRS.items() if ((here(h)[0] + a) % W, (here(h)[1] + b) % H) == person(h, n)]
                if not d:
                    continue
                h.press(d[0], hold=1), h.wait(3)
                h.press("a"), h.wait(110)
                if h.r(S["dlg_line"]):
                    said.add(bytes(h.nt[0:960]))
                    met += 1
                    break
        else:
            continue
        for _ in range(8):
            tap(h, "a", 40)
        check(h.r(S["cur_map"]) == g.r(S["cur_map"]) and h.r(S["mapflags"]) & 1 and h.badvram[0] == 0, "somebody talks")
    check(met >= min(len(o) - 2, (12, 6)[part % 2]), "%d of %d were met" % (met, len(o)))


def door():
    """people outside walk on while the party is in a room (in the original they stand still, and one at the door locks it in)"""
    g = visit(1)
    S = g.sym
    for seed in range(1, 400):
        if first_floor(g, seed) == 0x8B:
            break
    g.w16(S["soc_seed"], seed)
    check(down(g), "in the ruins")
    inside = min((p for p in at(g, (0x3A,)) if way(g, p)[0]), key=lambda p: len(way(g, p)[0]))      # (behind the nearest door)
    check(walk(g, (inside[0], inside[1] - 4)) and g.r(S["inroom"]) == 0x81, "in a room")
    a = objects(g)
    g.wait(900)
    check(len(set(a) & set(objects(g))) < 5, "the bats outside have moved")
    # one of them at the door
    i, p = S["mapobj"] + 16 * next(k for k in range(15) if g.r(S["mapobj"] + 16 * k)), inside
    q = [k & 63 for k in p]
    q = [next(c for c in range(4) if g.r(S["big_w"] + 4 * a + c) == p[a] >> 4) * 16 + (p[a] & 15) for a in (0, 1)]
    for k, v in ((2, q[0]), (3, q[1]), (4, q[0]), (5, q[1])):
        g.w(i + k, v)
    check(way(g, lambda x, y: (x, y) in stairs(g))[0] is None, "one stands at the door")
    check(walk(g, lambda x, y: (x, y) in stairs(g)) and (g.wait(200) or g.r(S["soc_floor"]) == 2), "and one gets out all the same")


def rest(d):
    # before the Fiend is gone: shut, and who stands there says so
    g = visit(d, orb=0)
    S = g.sym
    who = [tuple(p[2:4]) for p in floor(g)["people"]]
    check(len(who) == 2 and walk(g, who[1], beside=True) and way(g, lambda x, y: (x, y) in stairs(g))[0] is None and who[1] in objects(g), "shut: a statue in the way")
    said = {}
    for orb in (0, 1):
        for k, p in enumerate(who):
            h = visit(d, orb=orb)
            check(walk(h, p, beside=True), "to %s" % (p,))
            check((p in objects(h)) == (k == 0 or not orb), "%d %s there" % (k, "is" if p in objects(h) else "is not"))
            if p in objects(h):
                said[orb, k] = talk(h)
        if orb:
            check(way(h, lambda x, y: (x, y) in stairs(h))[0], "the way is open")
    k = 0
    check(said[0, k] != said[1, k], "other words afterwards")
    check(walk(g, lambda x, y: tile(g, x, y) == OUT) == True, "and out again")
    g.wait(200)
    check(g.r(S["mapflags"]) & 1 == 0 and (g.r(S["ow_scroll_x"]) + 7, g.r(S["ow_scroll_y"]) + 7) == CAVE[d], "on the world map")
    # the order of the floors
    D, first = soc.DUNGEONS[d], 0x80 + FIRST[d]
    g, many, at_ = visit(d, seed=1), {}, {}
    if True:
        for seed in range(1, 481):
            g.w16(S["soc_seed"], seed * 131 & 0xFFFF)
            o = []
            for f in range(1, DEPTH[d] + 1):
                g.w(S["soc_floor"], f), g.w(S["cur_map"], first), g.sub("FloorMap"), o.append(M_(g.r(S["cur_map"])))
            check(all(o[f - 1] == m for f, m in D["fixed"].items()) and sorted(149 if m in soc.WORLDS else m for m in o) == sorted(m for m in D["maps"][1:] if m not in (210, 211)), "every floor once: %s" % o)
            many[tuple(o)] = many.get(tuple(o), 0) + 1
            at_.setdefault(1, []).extend(m for m in o if m in soc.WORLDS)
    if d == 0:
        check(len(many) == 24 and max(many.values()) < 60, "the order: %d different" % len(many))
    else:
        check(len(many) > 300 and {at_[1].count(m) > 100 for m in soc.WORLDS} == {True}, "the order: %d different; the worlds: %s" % (len(many), [at_[1].count(m) for m in soc.WORLDS]))
    # the menu: the floor stays as it is
    g = visit(d, seed=99)
    down(g)
    M = view(g)
    a = here(g)
    for n in range(7):
        tap(g, "start", 80, *["down"] * n, "a", 100, "b", 80, "b", 80, "b", 80, "b", 150)
        check(here(g) == a and view(g) == M and window(g) and g.r(S["mapflags"]) & 1, "menu line %d and back" % n)
    # Exit
    h = g.clone()
    names = [k for k, v in NAMES.items() if v == "Emergency Exit"]
    h.w(0x6020 + int(names[0][1:], 16), 1)
    tap(h, "start", 80, "a", 90)
    l = [h.r(S["u_list"] + k) for k in range(h.r(S["cursor_max"]))]
    for _ in range(l.index(int(names[0][1:], 16))):
        tap(h, "down")
    tap(h, "a", 80, "a", 300)
    check(h.r(S["mapflags"]) & 1 == 0 and (h.r(S["ow_scroll_x"]) + 7, h.r(S["ow_scroll_y"]) + 7) == CAVE[d], "Emergency Exit: in front of the cave")


def files():
    # a file of before: no visit in it
    g = Game(classes="0,3,4,5", level=20)
    S = g.sym
    tap(g, "start", 60, "up", "a", 100, "a", 60, "a", 60, "b", 60)
    b = bytearray(battery(g))
    for v in (0x00, 0xFF, 0x5A):
        for k in range(11):
            b[0x400 + 4 + 639 + k] = v
        h = Game(sav=bytes(b))
        check(SOC(h) == [0] * 8 and h.r(S["cur_file"]) == 1, "a file of build 6 (%02X behind it) loads, without a visit" % v)
    # a file of builds 7 and 8, saved in the shrine (its visit has another form): in front of the cave
    g = visit(0, seed=1234)
    down(g)
    tap(g, "start", 80, "up", "a", 110, "a", 80, "a", 60, "b", 120)
    b = bytearray(battery(g))
    b[0x400 + 4 + 639] ^= 0x33
    h = Game(sav=bytes(b))
    h.wait(100)
    check(SOC(h) == [0] * 8 and not h.r(S["mapflags"]) & 1 and (h.r(S["ow_scroll_x"]) + 7, h.r(S["ow_scroll_y"]) + 7) == CAVE[0], "a file of builds 7 and 8 goes on in front of the cave")
    # every map of the base game still loads with its own things
    g = Game(classes="0,3,4,5", level=20)
    g.warp(1), g.wait(200)
    check(len(objects(g)) > 5 and g.r(S["cur_map"]) == 0 and g.badvram[0] == 0, "Cornelia is as before")


ALL = {"files": files, "door": door, "erest": lambda: rest(0), "hrest": lambda: rest(1)}
for k in range(6):
    ALL["starts%d" % k] = lambda k=k: starts(k)
    ALL["hfloors%d" % k] = lambda k=k: floors(1, k)
for k in range(8):
    ALL["hfights%d" % k] = lambda k=k: fights(1, k, 8)
for k in range(4):
    ALL["efloors%d" % k] = lambda k=k: floors(0, k)
    ALL["eboss%d" % k] = lambda k=k: boss(0, k)
    ALL["hboss%d" % k] = lambda k=k: boss(1, k)
    ALL["efights%d" % k] = lambda k=k: fights(0, k, 4)
    ALL["folk%d" % k] = lambda k=k: folk(k)
for k in range(3):
    for n, f in (("chests", worldchests), ("thule", worldthule), ("ship", worldship), ("air", worldair)):
        ALL["world%s%d" % (n, k)] = lambda k=k, f=f: f(k)
for k in range(4):
    ALL["ewalk%d" % k] = lambda k=k: walk_(0, k)
    ALL["hwalk%d" % k] = lambda k=k: walk_(1, k)
if not PARTS:                           # all of them, side by side
    import subprocess
    from concurrent.futures import ThreadPoolExecutor

    def one(p):
        q = subprocess.run([sys.executable, sys.argv[0], p] + (["-v"] if VERBOSE else []), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        print(p.ljust(9), q.stdout.strip(), flush=True)
        return q.returncode != 0
    with ThreadPoolExecutor(6) as ex:
        bad = sum(ex.map(one, ALL))
    print("%s  t_soul.py: %d parts, %d failed" % ("FAIL" if bad else "PASS", len(ALL), bad))
    sys.exit(bad > 0)
for p in PARTS:
    ALL[p]()
    check(not wrong, "the memory of the map differs from the floor %d of %d times: %s" % (len(wrong), looked[0], wrong[:4]))
    if VERBOSE:
        print("looked at the squares around the party %d times" % looked[0])
done()
