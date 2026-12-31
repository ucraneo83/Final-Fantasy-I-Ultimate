"""Lifespring Grotto and Whisperwind Cove, played like a player.   python3 test/t_deep.py [part ...] [-v]
parts: m<number of the GBA's map> (the floors where something happens: Gilgamesh, the gardens, Bahamut's dragons, the ghosts, the
dwarfs, the fairies, the robot, the beavers, the children, the village with the train, the fair...), p<number> (everybody there
is spoken to), l0-1, l0-2, w0-1 ... w0-4, l1-1... (whole visits, ten floors each: on foot, with every chest), figures (what moves by itself)"""
import random
from collections import Counter
from soul import *

L_, W_ = 2, 3
INDEX = {f["n"]: k for k, f in enumerate(FLOORS)}
TEXTS = open(os.path.join(ROOT, "src/gba/dlg_plain.txt"), encoding="utf-8").read().split("\n\0\n")


def figures(shots=None):
    """what stands still, burns or moves by itself: the pictures it shows, for 100 frames"""
    seen = {}
    for n in (125, 126, 134, 127, 135, 149, 129, 150, 193):
        if n not in INDEX:
            continue
        F = FLOORS[INDEX[n]]
        g = jump(n)
        S = g.sym
        kinds = sorted({p[1] for p in F["people"] if 0x1B <= p[1] <= 0x1D})
        for kind in kinds:
            i, slot = None, None
            for i in [i for i, p in enumerate(F["people"]) if p[1] == kind]:
                h = g.clone()
                travel(h, F["people"][i][2:4], beside=True)
                h.wait(40)
                who = [h.r(S["soc_home"] + k) for k in range(15)]
                if i in who and h.r(S["mapobj"] + 16 * who.index(i)) == kind:
                    slot = who.index(i)
                    break
            if slot is None:
                print("map %d: nobody of kind %02X near" % (n, kind))
                continue
            ok, order, long_ = moves(h, slot)
            seen[kind] = seen.get(kind, 0) + 1
            check(ok, "map %d, person %d, kind %02X: pictures %s for %s frames" % (n, i, kind, order, sorted(long_)))
            if shots is not None:
                h.shot("/tmp/fig_%d_%02X.png" % (n, kind))
    for d in range(4):                                  # the statues of the Fiends
        g = visit(d, orb=0)
        p = next(q for q in floor(g)["people"] if q[1] == 0x1D)
        check(travel(g, p[2:4], beside=True), "to the statue")
        g.wait(40)
        slot = next(i for i in range(15) if g.r(g.sym["mapobj"] + 16 * i) == 0x1D)
        check(moves(g, slot)[0], "the statue of cave %d moves" % d)
    check(set(seen) == {0x1B, 0x1C, 0x1D}, "all kinds were seen: %s" % seen)


def do(g, *b):
    """a script of these bytes (from the memory)"""
    for k, v in enumerate((*b, 0)):
        g.w(0x6CC0 + k, v)
    g.w16(g.sym["soc_ev"], 0x6CC0)


def jump(n, start=0, depth=3, seed=77, **k):
    """on map n of the GBA, as when one comes from the floor above"""
    g = visit(L_ if n < 170 and n > 134 else W_, seed=seed, **k)
    return go_to(g, n, start, depth)


def go_to(g, n, start=0, depth=3):
    S = g.sym
    g.w(S["soc_floor"], depth), g.w16(S["soc_flag"], 0), g.w(S["soc_open"], 0)
    for k in range(8):
        g.w(S["soc_gone"] + k, 0)
    do(g, 12, INDEX[n], start)
    g.wait(260)
    check(g.r(S["cur_map"]) == 0x80 + INDEX[n] and here(g) == tuple(FLOORS[INDEX[n]]["starts"][start]), "on map %d" % n)
    return g


def n_of(g):
    return floor(g)["n"] if floor(g) else 0


def marks(g):
    return {k for k in range(16) if g.r16(g.sym["soc_flag"]) >> k & 1}


def gone(g):
    return {k for k in range(32) if bit(g, "soc_gone", k)}


said = []                                   # the numbers of the texts that were shown


def meet(g, i, yes=True, stop=False):
    """goes to person i of the floor and speaks to them.  Returns who was fought; False = no way"""
    S, began = g.sym, g.frame
    for _ in range(60):
        if g.frame - began > 60000:                     # (a quarter of an hour of the game, and still not there: say who stands where)
            break
        who = [g.r(S["soc_home"] + k) for k in range(15)]
        if i in who:
            p, a = person(g, who.index(i)), here(g)
            d = travel(g, p, beside=True)
            if not d:                               # (they walk about: again a little later)
                g.wait(60)
                continue
            if here(g) != a and calm(g):            # (first the battle, then again to them)
                continue
            if person(g, who.index(i)) == ((here(g)[0] + DIRS[d][0]) % size(g)[0], (here(g)[1] + DIRS[d][1]) % size(g)[1]) and g.r(S["soc_home"] + who.index(i)) == i:
                g.press("a"), g.wait(8)
                if busy(g) or g.r(S["dlg_state"]):
                    return True if stop else finish(g, yes)
        else:
            x, y = floor(g)["people"][i][2:4]
            if not travel(g, lambda a, b: abs(a - x) + abs(b - y) <= 5):
                g.wait(60)
            g.wait(20)
    print("no way to person %d: here %s, there %s, gone %s" % (i, here(g), {g.r(S["soc_home"] + k): person(g, k) for k in range(15)}, sorted(gone(g))))
    return False


def watched(g, look, do):
    """do(); returns what it returns, and what look() says after each frame of it (what stays the same only once)"""
    seen = []

    def step(n=1):
        for _ in range(n):
            e = type(g).step(g, 1)
            x = look()
            if not seen or seen[-1] != x:
                seen.append(x)
        return e
    g.step = g.wait = step
    try:
        return do(), seen
    finally:
        del g.step, g.wait


def steps_of(g, i, do):
    """the same, and the squares that person i has walked at last, until they were gone"""
    S = g.sym
    def place():
        k = next((k for k in range(15) if g.r(S["soc_home"] + k) == i and g.r(S["mapobj"] + 16 * k)), None)
        return None if k is None else (g.r(S["mapobj"] + 16 * k + 2), g.r(S["mapobj"] + 16 * k + 3))
    r, p = watched(g, place, do)
    p = p[:-1] if p and p[-1] is None else p
    p = p[len(p) - p[::-1].index(None):] if None in p else p        # (before that they were too far away to be there)
    turn = lambda a, b: (b - a + 32 & 63) - 32
    return r, [(turn(a[0], b[0]), turn(a[1], b[1])) for a, b in zip(p, p[1:])]


def fought(f, who):
    """is it these who were fought?  (t_whole.py: and perhaps others, who came by themselves on the way)"""
    return f == who or bool(FIGHT[0]) and f is not False and set(who) <= set(f)


def leave_by(g, p):
    """onto the square p, where something begins"""
    m, a = g.r(g.sym["cur_map"]), None
    r = travel(g, tuple(p[:2]))
    g.wait(60)
    finish(g)
    g.wait(160)
    return r


def ways_out(g, kind):
    return [e for e in floor(g)["exits"] if e[2] == kind]


# ---- how each floor is solved: afterwards the party is one floor deeper

def gilgamesh(g):
    k = die(g, 3)
    F = floor(g)
    if k == 0:
        # the seashore mermaid tells of a sword; it lies in the caves (or he comes when one is at the way out)
        doors = [q[1:3] for q in F["squares"]]
        check(marks(g) == {5, 6}, "the doors behind which the way on is are shut")
        i = next(i for i, p in enumerate(F["people"]) if p[5] == soc.SET(3))
        helper = next(i for i, p in enumerate(F["people"]) if p[2:4] == (0x2E + 2, 0x20 + 2))
        h = g.clone()
        travel(h, lambda a, b: abs(a - F["people"][i][2]) + abs(b - F["people"][i][3]) <= 6), h.wait(30)
        check(i not in {h.r(h.sym["soc_home"] + q) for q in range(15) if h.r(h.sym["mapobj"] + 16 * q)}, "nobody is in the hollow yet")
        check(fought(meet(g, helper), []) and marks(g) == {1, 3, 5, 6}, "a mermaid has seen the sword: %s" % marks(g))
    elif k == 1:
        check(marks(g) == {4, 5, 6}, "he is locked in")
        helper = next(i for i, p in enumerate(F["people"]) if p[2:4] == (0x0C + 2, 0x1A + 2))
        check(fought(meet(g, helper, yes=False), []) and 1 not in marks(g), "no: the mermaid does not open")
        check(fought(meet(g, helper), []) and marks(g) == {1, 5, 6}, "yes: she opens the door")
        i = next(i for i, p in enumerate(F["people"]) if p[5] == 0x51)
    else:
        helper = next(i for i, p in enumerate(F["people"]) if p[2:4] == (0x30 + 2, 0x19 + 2))
        check(fought(meet(g, helper), []) and marks(g) == {1, 6}, "the mermaid opens the door")
        i = None
    if i is None:
        check(walk(g, (0x3D + 2, 0x16 + 2)), "a way to where he wants to leave")
        g.wait(30)
        f = finish(g)
    else:
        f = meet(g, i)
    check(fought(f, [9]) and 0 in marks(g) and not {4, 5, 6} & marks(g), "Gilgamesh is beaten, the doors are open: %s %s" % (f, marks(g)))
    return down(g)


def gardens(g):
    for _ in range(4):
        if ways_out(g, 0) and any(way(g, e[:2], alone=True)[0] for e in ways_out(g, 0)):
            return down(g)
        e = next(e for e in ways_out(g, 3) if way(g, e[:2], alone=True)[0])
        a = here(g)
        leave_by(g, e)
        check(here(g) != a, "to the next garden: %s" % (here(g),))
    return False


def one_of_three(g):
    E = ways_out(g, 3)
    k = die(g, 3)
    for i, e in enumerate(E):
        if i != k and way(g, e[:2])[0]:
            d = g.r(g.sym["soc_floor"])
            leave_by(g, e)
            check(g.r(g.sym["soc_floor"]) == d, "stair %d leads nowhere" % (i + 1))
    d = g.r(g.sym["soc_floor"])
    leave_by(g, E[k])
    return g.r(g.sym["soc_floor"]) == d + 1


def bahamut(g):
    S, F = g.sym, floor(g)
    boss = len(F["people"]) - 1
    row = lambda name, n: list(RD(name)[3 * n:3 * n + 3])
    kinds, counts = row("soc_kindrows.bin", die(g, 10)), row("soc_countrows.bin", die(g, 11) % 10 if die(g, 11) != 10 else 0)
    check(way(g, stairs(g)[0])[0] is None, "the door is shut")
    check(fought(meet(g, 0), []) and not gone(g), "before that a dragon only talks")
    check(fought(meet(g, boss), []) and marks(g) == {14}, "Bahamut names the task: %s x %s" % (kinds, counts))
    names = [g.r(S["dlg_item"] + k) for k in range(3)]
    left = {}
    for k, n in zip(kinds, counts):
        left[k] = max(left.get(k, 0), n)
    foes = {0: 66, 1: 67, 2: 68, 3: 106, 4: 107, 5: 25, 6: 26, 7: 43, 8: 44}        # (the number in a battle)
    half = False
    for k, n in left.items():
        for j in range(n):
            f = meet(g, 3 * k + j)
            check(f and f[0] == foes[k] and 3 * k + j in gone(g), "dragon %d is beaten: %s" % (3 * k + j, f))
            if not half and sum(left.values()) > 1:
                half = True
                check(fought(meet(g, boss), []) and 15 not in marks(g), "there are others left")
    check(fought(meet(g, boss), []) and 15 in marks(g), "Bahamut opens the door")
    return down(g)


def at_rest(g):
    """the twenty ghosts are spoken to"""
    d = g.r(g.sym["soc_floor"])
    for i in range(20):
        f = meet(g, i)
        check(fought(f, {18: [60], 19: [113]}.get(i, [])) and i in gone(g), "ghost %d has found its rest %s" % (i, f))
        if i == 9:
            leave_by(g, ways_out(g, 3)[0])
            check(g.r(g.sym["soc_floor"]) == d, "too early for the stairs")


def ghosts(g):
    d = g.r(g.sym["soc_floor"])
    if not gone(g):                             # (a whole visit has done it, for the chests)
        at_rest(g)
    check(fought(meet(g, 20), []), "the old one thanks")
    leave_by(g, ways_out(g, 3)[0])
    return g.r(g.sym["soc_floor"]) == d + 1


def dwarfs(g):
    """a chain of trades: ask everybody until nobody has anything new"""
    F = floor(g)
    giant = next(i for i, p in enumerate(F["people"]) if p[2:4] == (0x2F + 2, 0x2D + 2))
    T = [bytearray(r) for r in squares(g)]
    T[F["people"][giant][3]][F["people"][giant][2]] = next(k for k in range(128) if g.r(g.sym["tileset_prop"] + 2 * k) & 0xDF == 1)     # (a wall)
    check(stairs(g)[0] in flood(g, here(g)) and stairs(g)[0] not in flood(g, here(g), T), "the giant stands in the way")
    check(fought(meet(g, giant), []) and giant not in gone(g), "and does not move")
    folk = [i for i in range(len(F["people"])) if i != giant]
    sound = g.trap("U_SocSound")
    heard = lambda: [h[2] for h in g.hits() if h[0] == sound]
    heard()
    notes = 0
    for _ in range(10):
        a = marks(g)
        for i in folk:
            notes += sum(watched(g, lambda: g.oam[0xF1] == 0xF0 and g.oam[0xF0] < 0xF0, lambda: meet(g, i))[1])
        if marks(g) == a:
            break
    check(marks(g) >= set(range(1, 11)), "ten dwarfs have what they wanted: %s" % marks(g))
    hops = heard()
    check(FIGHT[0] or hops == [soc.NOTE] * 9 and notes == 9, "a \"!\" over nine of them, with its sound: %s, seen %d times" % (hops, notes))
    f, way_ = steps_of(g, giant, lambda: meet(g, giant))
    check(fought(f, []) and giant in gone(g), "the giant eats the star ruby and goes")
    check(way_[-10:] == [(1, 0)] * 2 + [(0, -1)] * 8, "he walks: two squares to the right, eight up: %s" % way_[-12:])
    eats = heard()
    check(FIGHT[0] or eats == [soc.VOICE, soc.RUBY, soc.SPARKLE] + [soc.BITE] * 4 + [soc.VOICE], "his voice, the ruby rises and sparkles, four bites, his voice: %s" % eats)
    return down(g)


def fairies(g):
    S = g.sym
    F = floor(g)
    d = g.r(S["soc_floor"])
    sound, kinds = g.trap("U_SocSound"), Counter()
    colours = lambda: {g.pal[k] & 63 for k in range(32) if k < 16 or k & 3}
    power = lambda: [(g.r16(S["ch_curhp"] + 64 * c), g.r16(S["ch_curmp16"] + 64 * c)) for c in range(4)]
    for i in range(1, len(F["people"])):
        a = power()
        g.hits()
        r, seen = watched(g, lambda: {0x30: "white", 0x0F: "dark"}.get(min(colours())) if len(colours()) == 1 else None, lambda: meet(g, i))
        check(fought(r, []), "fairy %d" % i)
        heard = [h[2] for h in g.hits() if h[0] == sound]
        if not FIGHT[0] and heard:
            less = any(x < y for p, q in zip(power(), a) for x, y in zip(p, q))
            more = any(x > y for p, q in zip(power(), a) for x, y in zip(p, q))
            want = {soc.HEALED: "white", soc.HARMED: "dark"}.get(heard[0])
            kinds[want] += 1
            check(len(heard) == 1 and [x for x in seen if x] == [want] and not (less if want == "white" else more), "the screen goes %s and comes back: %s" % (want, seen))
        if 0 in marks(g):
            break
    if 0 not in marks(g):
        meet(g, 0)
    check(0 in marks(g), "one of them has found the stairs")
    print("fairies:", dict(kinds)) if VERBOSE else None
    leave_by(g, ways_out(g, 3)[0])
    return g.r(S["soc_floor"]) == d + 1


def robots(g):
    F, S = floor(g), g.sym
    d = g.r(S["soc_floor"])
    friend = next(i for i, p in enumerate(F["people"]) if p[2:4] == (0x15, 0x12))
    check(fought(meet(g, friend), []) and marks(g) == {1}, "the robot lacks two parts")
    for i in range(len(F["people"])):
        if {4, 5} <= marks(g) | {4 + k - 2 for k in marks(g) if k in (2, 3)}:
            break
        if i not in (friend, friend + 1):
            meet(g, i)
            if len(marks(g) & {4, 5}) == 1 and not marks(g) & {2, 3}:
                check(fought(meet(g, friend), []) and marks(g) & {2, 3}, "the first part is given")
    check(marks(g) & {4, 5} != set(), "the other part")
    check(fought(meet(g, friend), []) and {0, 2, 3} <= marks(g), "it works again")
    leave_by(g, ways_out(g, 3)[0])
    return g.r(S["soc_floor"]) == d + 1


def beavers(g):
    F, S = floor(g), g.sym
    d = g.r(S["soc_floor"])
    man = len(F["people"]) - 1
    h, seen = g.clone(), set()
    for seed in range(0, 65536, 97):                    # (whatever the visit)
        h.w16(S["soc_seed"], seed)
        seen |= {(x, h.sub("Beavers", x=x)[0]) for x in (0, 1)}
    check(seen == {(x, k) for x in (0, 1) for k in range(1, 11)}, "always 1 to 10 for each room: %s" % sorted(seen - {(x, k) for x in (0, 1) for k in range(1, 11)}))
    check(fought(meet(g, man), []) and marks(g) == {14}, "the task")
    left, right = lines_(g)[1], lines_(g)[0]
    check(1 <= left <= 10 and 1 <= right <= 10, "%d to the right, %d to the left" % (right, left))
    side = {}
    todo = [(True, right), (False, left)]
    i = 0
    for yes, count in todo:
        for _ in range(count):
            check(meet(g, i, yes=yes) == [] and bit(g, "soc_side", i), "beaver %d goes %s" % (i, "right" if yes else "left"))
            i += 1
            if i == 1 and right + left > 1:
                check(fought(meet(g, man), []) and marks(g) == {14} and not bit(g, "soc_side", 0), "too few: all come back")
                check(meet(g, 0, yes=yes) == [], "once more")
    check(fought(meet(g, man), []) and 15 in marks(g), "well done")
    leave_by(g, ways_out(g, 3)[0])
    return g.r(S["soc_floor"]) == d + 1


def lines_(g):
    """the numbers in the text that was shown last (dlg_item)"""
    out = []
    for k in range(3):
        t = [g.r(g.sym["dlg_item"] + 18 * k + j) for j in range(17)]
        t = t[:t.index(0)] if 0 in t else t
        n = 0
        for c in t:
            n = n * 10 + c - 0x80 if 0x80 <= c <= 0x89 else 0
        out.append(n)
    return out


F_ = floor


def children(g):
    S = g.sym
    d = g.r(S["soc_floor"])
    check(fought(meet(g, 0), []) and marks(g) == {1}, "a boy looks for his friend")
    out = ways_out(g, 4)[0]
    walk(g, out[:2]), g.wait(200)
    check(n_of(g) == 131, "in the town")
    hair = []                                           # what the boy says about it must be seen
    for q in F_(g)["people"]:
        t = bytes(g.chr[0x1000 + 256 * ((q[0] >> 4) + 1):][:32])
        n = [0] * 4
        for a in (0, 16):
            for y in range(6):                          # (above the eyes)
                for x in range(8):
                    n[(t[a + y] >> x & 1) + 2 * (t[a + 8 + y] >> x & 1)] += 1
        hair.append(("red", "blue")[q[0] & 1] if n[2] > 15 else "black" if n[1] > 3 * n[3] else "fair")
    check([hair[i] for i in (13, 19, 17)] == ["black", "blue", "red"] and hair.count("fair") == len(hair) - 3, "one with black hair, one with blue, one with red: %s" % hair)
    k = (13, 19, 17)[die(g, 3)]
    other_ = (13, 19, 17)[(die(g, 3) + 1) % 3]
    check(fought(meet(g, other_), []) and marks(g) == {1}, "not that one")
    check(fought(meet(g, k), []) and marks(g) == {1, 2}, "there he is")
    back = [e for e in ways_out(g, 4) if maps_(e[3]) == 209]
    check(back and travel(g, back[0][:2]), "back to the house")
    g.wait(200)
    check(n_of(g) == 209 and fought(meet(g, 0), []) and 3 in marks(g), "the boy knows of a stair")
    leave_by(g, ways_out(g, 3)[0])
    return g.r(S["soc_floor"]) == d + 1


def maps_(k):
    return FLOORS[k]["n"]


def train(g):
    S, F = g.sym, floor(g)
    d = g.r(S["soc_floor"])
    elder = next(i for i, p in enumerate(F["people"]) if p[2:4] == (0x1B, 0x28))
    bridge = next(e for e in ways_out(g, 4) if maps_(e[3]) == 127)
    check(bridge[:2] not in flood(g, here(g)), "no way over the bridge yet")
    f, way_ = steps_of(g, elder, lambda: meet(g, elder))
    check(fought(f, []) and marks(g) == {0}, "the undead ask for help")
    x, y = F["people"][elder][2:4]
    there = [k for k in range(15) if g.r(S["soc_home"] + k) == len(F["people"]) - 1]
    check(way_[-3:] == [(0, -1), (0, -1), (-1, 0)] and there and person(g, there[0]) == (x - 1, y - 2), "the elder steps aside: %s" % way_[-4:])
    check(walk(g, bridge[:2]), "over the bridge"), g.wait(200)
    check(n_of(g) == 127, "where the train is")
    f = meet(g, 0)
    check(fought(f, [15]) and 1 in marks(g), "the Phantom Train is beaten: %s" % f)
    check(way(g, stairs(g)[0], alone=True)[0] is None, "from here there is no way on")
    x, y = floor(g)["starts"][0]                            # (another door there asks whether one wants to leave the dungeon)
    leave_by(g, next(e for e in floor(g)["exits"] if e[2] == 3 and abs(e[0] - x) + abs(e[1] - y) < 2))
    check(n_of(g) == 128, "back in the village, it is alive: %d" % n_of(g))
    check(fought(meet(g, 0), []), "they thank")
    gate = max((e for e in ways_out(g, 4) if maps_(e[3]) == 127), key=lambda e: abs(e[1] - here(g)[1]))
    check(walk(g, gate[:2]), "out by the north gate"), g.wait(200)
    check(n_of(g) == 127, "where the way on is: %d" % n_of(g))
    return down(g)


def pravoka(g):
    d = g.r(g.sym["soc_floor"])
    for e in ways_out(g, 4):
        if maps_(e[3]) == 125:
            check(walk(g, e[:2]), "into the inn"), g.wait(200)
            check(n_of(g) == 125, "in the inn")
            return down(g)


def giant_boss(k, foe):
    def f(g):
        i = 0
        if way(g, stairs(g)[0])[0] is None if stairs(g) else False:
            check(fought(meet(g, i), [foe]), "beaten")
        return down(g) if stairs(g) else True
    return f


SOLVE = {150: gilgamesh, 153: gardens, 161: one_of_three, 164: bahamut, 172: train, 175: pravoka, 176: ghosts, 183: dwarfs, 188: fairies, 193: robots,
         200: beavers, 209: children}


def special(n):
    """floor n alone, with several dice"""
    fixed = {150: 5, 151: 10, 152: 20, 170: 10, 171: 20, 172: 30, 173: 40}
    for seed in (77, 1234, 4711) if n in (150, 153, 161, 209) else (77,):
        g = jump(n, depth=fixed.get(n, 3), seed=seed)
        if n == 150:                        # (its first script)
            g = visit(L_, seed=seed)
            g.w(g.sym["soc_floor"], 4)
            check(down(g) and n_of(g) == 150, "to the fifth floor")
        d = g.r(g.sym["soc_floor"])
        check(SOLVE[n](g) and g.r(g.sym["soc_floor"]) == d + 1, "map %d is done: floor %d" % (n, g.r(g.sym["soc_floor"])))
        check(not marks(g) and not gone(g) or n_of(g) == 150, "and forgotten")
        check(g.badvram[0] == 0, "no writes to the screen at a wrong time")


def houses():
    """the houses: every counter, tombstone, shelf... that says or sells something; everybody inside talks"""
    for n in (124, 125, 126, 129, 130, 132, 133, 134, 128, 172):
        g = jump(n)
        S, F, did = g.sym, floor(g), []
        for x, y, *_ in F["looks"]:
            h = g.clone()
            if not travel(h, (x, y), beside=True):
                continue
            h.w24(0x601C, 5000) if hasattr(h, "w24") else None
            h.w(S["shop_id"], 0), h.w(S["shop_type"], 0xFF)     # (both are set when a shop opens)
            h.press("a"), h.wait(30)
            hit = bool(busy(h) or h.r(S["dlg_line"]))
            shop = 0
            for _ in range(40):
                if h.r(S["shop_type"]) != 0xFF:
                    shop = h.r(S["shop_id"])
                    break
                h.press("a", hold=2), h.wait(12)
                if floor(h) and not busy(h) and h.r(S["shop_type"]) == 0xFF:
                    break
            for _ in range(14):
                h.press("b"), h.wait(30)
            h.wait(100)
            check(hit and floor(h) and h.badvram[0] == 0, "map %d, %s: %s" % (n, (x, y), "shop %d" % shop if shop else "a text"))
            did.append(shop)
        want = {125: soc.INN, 134: soc.INN, 126: soc.CLINIC}.get(n)
        check(want is None or want in did, "map %d: %s %s" % (n, did, want))


def sleep():
    """a night in the inn of a dungeon: paid, healed, saved; and one is brought back to life in the clinic"""
    for n in (125, 134):
        g = jump(n)
        S = g.sym
        for c in range(4):
            g.w16(S["ch_curhp"] + 64 * c, 50)
        gil, at_ = g.r24(0x601C), here(g)
        check((travel(g, floor(g)["looks"][0][:2], beside=True) and (g.press("a"), g.wait(10)) and busy(g)), "to the innkeeper of map %d" % n)
        for _ in range(60):
            g.press("a", hold=2), g.wait(12)
            if g.bank == 0x0E:
                break
        g.wait(120)
        for _ in range(24):
            if floor(g) and not busy(g) and g.bank not in (0x0E,) and g.r24(0x601C) < gil:
                break
            g.press("a"), g.wait(60)
        for _ in range(6):
            g.press("b"), g.wait(40)
        g.wait(200)
        check(gil - g.r24(0x601C) == 1000 and all(g.r16(S["ch_curhp"] + 64 * c) == g.r16(S["ch_maxhp"] + 64 * c) for c in range(4)), "a night for %d gil, everybody is well" % (gil - g.r24(0x601C)))
        check(floor(g) and n_of(g) == n and g.badvram[0] == 0, "still in the inn")
        h = Game(sav=battery(g))
        h.wait(150)
        check(h.r24(0x601C) == g.r24(0x601C) and h.r16(S["ch_curhp"]) == h.r16(S["ch_maxhp"]) and h.badvram[0] == 0, "switched off and loaded: %s" % ("map %d" % n_of(h) if floor(h) else "on the world at %s" % ((h.r(S["ow_scroll_x"]) + 7, h.r(S["ow_scroll_y"]) + 7),)))
        d = [d for d in DIRS if (h.press(d, hold=12), h.wait(20))]
        check(h.badvram[0] == 0, "and it goes on")
    g = jump(126)
    S = g.sym
    g.w(S["ch_ailments"] + 64, 1), g.w16(S["ch_curhp"] + 64, 0)
    gil = g.r24(0x601C)
    check((travel(g, floor(g)["looks"][0][:2], beside=True) and (g.press("a"), g.wait(10)) and busy(g)), "to the clinic")
    for _ in range(40):
        g.press("a"), g.wait(40)
        if g.r(S["ch_ailments"] + 64) == 0:
            break
    check(g.r(S["ch_ailments"] + 64) == 0 and g.r16(S["ch_curhp"] + 64) > 0, "alive again for %d gil" % (gil - g.r24(0x601C)))
    for _ in range(12):
        g.press("b"), g.wait(40)
    check(floor(g) and n_of(g) == 126 and g.badvram[0] == 0, "and out of the clinic")


def fair():
    """the fair (map 182): 16 shops of magic, three counters, and people who only talk"""
    g = jump(182)
    S, F = g.sym, floor(g)
    for i in range(32):
        h = g.clone()
        check(meet(h, i, stop=True) is True, "a way to %d" % i)
        if i > 15:
            finish(h)
            check(floor(h) and h.badvram[0] == 0, "%d talks" % i)
            continue
        for _ in range(60):                             # (what is said first, then the shop)
            h.press("a", hold=2), h.wait(12)
            if h.bank == 0x0E or h.r(S["entering_shop"]):
                break
        h.wait(120)
        check(h.r(S["shop_id"]) in soc.FAIR.values(), "%d has shop %d" % (i, h.r(S["shop_id"])))
        for _ in range(12):
            h.press("b"), h.wait(40)
        h.wait(120)
        check(floor(h) and here(h) == here(h) and not busy(h) and h.badvram[0] == 0, "and back at the fair")
        p = here(h)
        check(any(walk(h.clone(), q) for q in [((p[0] + a) % size(h)[0], (p[1] + b) % size(h)[1]) for a, b in DIRS.values()]), "the party goes on")


def folk(n):
    """everybody on map n says something, once"""
    g = jump(n)
    F = floor(g)
    quiet = [i for i in range(len(F["people"])) if holds(g, F["people"][i][5]) and i not in gone(g) and meet(g, i) is False]
    check(not quiet, "all %d people answer; not: %s" % (len(F["people"]), quiet))
    check(g.badvram[0] == 0, "no writes to the screen at a wrong time")


def visit_(d, seed, first, last):
    """floors first to last of one visit of dungeon d, one after the other: on foot, every chest, whatever a floor asks for"""
    rnd = random.Random(seed + 100 * d)
    g, D = visit(d, seed=rnd.randrange(1, 65536)), soc.DUNGEONS[d]
    S = g.sym
    if first > 1:
        g.w(S["soc_floor"], first - 1)
    order = []
    ok = down(g)
    for depth in range(first, last + 1):
        check(ok and g.r(S["soc_floor"]) == depth, "on floor %d" % depth)
        if not ok:
            return
        m = g.r(S["cur_map"])
        order.append(M_(m))
        n = M_(m)
        check(D["fixed"].get(depth, n) == n, "map %d" % n)
        places = PLACES[d][(m & 0x7F) - FIRST[d]]
        c = [q for i, q in enumerate(floor(g)["chests"]) if g.r(S["soc_mask"]) >> i & 1]
        check(len(c) == min(places, many(n, depth)), "map %d: %d chests" % (n, len(c)))
        got = []
        if n in (152, 173):                                     # (who is in the way)
            check(meet(g, n == 152) == [{152: 139, 173: 144}[n] - 128], "the boss is beaten")
        if n == 176 and c:                                      # (they wander about in the narrow way to a chest)
            at_rest(g)
        world = g.r(S["soc_set"]) == WORLD
        for p in c:
            bag, gil = [g.r(0x6020 + k) for k in range(0xC7)], g.r24(0x601C)
            t = go(g, p, beside=True) if world else travel(g, p, beside=True)
            if not t and n in SPECIAL_CHESTS:
                continue
            bag, gil = [g.r(0x6020 + k) for k in range(0xC7)], g.r24(0x601C)       # (guards may leave something)
            check(t, "map %d: a way to the chest at %s" % (n, p))
            tap(g, "a", 140, "a", 60)
            new = [k for k in range(0xC7) if g.r(0x6020 + k) != bag[k]]
            can = [thing(d, depth, k) for k in range(max(places, 1))]
            it = new[0] if new else (g.r24(0x601C) - gil,)
            check(it in can and len(new) < 2, "in it: %s" % (NAMES["I%02X" % it] if new else "%d gil" % it[0]))
            got.append(it)
        check(len(got) == len(set(got)), "different things: %s" % got)
        if depth % 7 == 3 and c:                                # save, switch off, go on
            a, M = (SOC(g), here(g), m), view(g)
            g = reload(g)
            check((SOC(g), here(g), g.r(S["cur_map"])) == a and view(g) == M and window(g), "saved and loaded: the same floor, place and chests")
        if depth == last:
            break
        ok = down(g) if world else SOLVE.get(n, travel_down)(g)
    check(len(set(order)) == len(order), "every floor another one: %s" % order)
    check(g.badvram[0] == 0, "no writes to the screen at a wrong time")


def cutoff():
    """a reset in the middle of a scene, with the whole battery memory as it is then: the scene does not go on after loading"""
    g = reload(jump(183))
    g.wait(60)
    S = g.sym
    g.w(S["soc_evobj"], next(g.r(S["soc_home"] + k) for k in range(15) if g.r(S["soc_home"] + k) != 0xFF))
    for k, v in enumerate((34, 200, 35, 0, 5, 0)):          # a long pause, five steps
        g.w(0x6CC0 + k, v)
    g.w16(S["soc_ev"], 0x6CC0), g.wait(20)
    check(busy(g) and g.r(S["soc_wait"]) > 100, "a scene is going on: %d" % g.r(S["soc_wait"]))
    h = Game(sav=bytes(g.wram[:0x2000]))
    a = here(h)
    check(not busy(h) and h.r(S["soc_wait"]) == 0 and h.r(S["cur_map"]) == g.r(S["cur_map"]), "loaded on the same floor, and nothing goes on")
    h.press("right", hold=20), h.wait(20)
    check(here(h) != a, "the party walks: %s, %s" % (a, here(h)))


def soldiers():
    """the forest of Earthgift Shrine: 32 soldiers, each of them one of the floor's battles"""
    import soc_monsters
    g = go_to(visit(0, seed=77), 138)
    who = lambda n: {GBA[soc_monsters.G_FORM + 20 * n + 4 + 4 * k] for k in range(4) if GBA[soc_monsters.G_FORM + 20 * n + 6 + 4 * k]}
    rows, first = soc.encounters(GBA)
    here_ = [who(n) for n in rows[0][first[soc.DUNGEONS[0]["maps"].index(138)]]]
    check(len(floor(g)["people"]) == 32, "32 soldiers")
    met = []
    while len(met) < 4:                         # always the nearest one: some stand in the only way
        there = {person(g, k): g.r(g.sym["soc_home"] + k) for k in range(15) if g.r(g.sym["soc_home"] + k) != 0xFF}
        i = min(there, key=lambda p: len(way(g, p, True)[0] or 999 * " "))
        i = there[i]
        f = meet(g, i)
        met.append({x + 128 if x < 67 else x for x in f or ()})
        check(met[-1] in here_ and i in gone(g), "soldier %d: %s, then he is gone" % (i, [NAMES.get("M%02X" % x) for x in met[-1]]))
    check(len({tuple(sorted(x)) for x in met}) > 1, "not always the same battle")
    b = reload(g)
    check(gone(b) == gone(g), "saved and loaded: they stay away")
    check(g.badvram[0] == 0, "no writes to the screen at a wrong time")


def bosses(n):
    """the bosses of a floor: who is fought, with which music and numbers; then he is gone and the way on is open"""
    foes = {151: [140], 152: [138, 139], 170: [141], 171: [142], 173: [144]}[n]
    d = 2 if n < 170 else 3
    for i, m in enumerate(foes):
        g = go_to(visit(d, seed=77), n, depth={151: 10, 152: 20, 170: 10, 171: 20, 173: 40}[n])
        S = g.sym
        check(meet(g, i, stop=True) is True, "a way to %s" % NAMES["M%02X" % m])
        for _ in range(4000):
            g.wait(1)
            if g.bank in (0x0B, 0x0C) and g.r(S["btl_enemyIDs"]) == m - 128 and playing(g) == {0x61 + g.r(S["soc_dun"]) % 2}:
                break
            if g.r(S["dlg_state"]) or _ % 40 == 39:
                g.press("a")
        check(g.r(S["btl_enemyIDs"]) == m - 128 and playing(g) == {0x61 + g.r(S["soc_dun"]) % 2}, "%s is fought, with the music of his dungeon's bosses" % NAMES["M%02X" % m])
        p = g.r16(0x6BD3)
        check(bytes(g.r(p + q) for q in range(4, 20)) == RD("soc_stats.bin")[20 * (m - 128) + 4:20 * (m - 128) + 20], "with his numbers")
        g.wait(300)
        if "-v" in sys.argv:
            g.shot("/tmp/boss_%d.png" % m)
        check(finish(g) == [m - 128] and floor(g) and (i in gone(g) or not holds(g, floor(g)["people"][i][5])), "beaten, and gone")
        check(g.badvram[0] == 0, "no writes to the screen at a wrong time")
        if stairs(g):
            check(down(g) and g.r(S["soc_floor"]) == {151: 11, 170: 11, 171: 21}[n], "and on")
        else:
            out = [e for e in floor(g)["exits"] if travel(g.clone(), e[:2])]
            check(out, "a way out: %s" % [e[:3] for e in out])


def giants():
    """Omega and Shinryu have 35000 HP: a blow takes what it shows and no more, and a spell without damage takes nothing (up to
    build 28 more than 32767 HP counted as less than nothing: they fell at the first hit, and at any spell)"""
    from fighter import Fighter
    for m in (10, 11):
        g = visit(2, seed=77, classes="6,8,10,11", level=99, spells="all")
        S, name, hp = g.sym, NAMES["M%02X" % (128 + m)], 0x6BD3 + 2
        i = next(i for i in range(STARTS[3] - STARTS[2]) if FORMS[28 * (STARTS[2] + i) + 2] == m and FORMS[28 * (STARTS[2] + i) + 6])
        g.w(S["btlformation"], i), g.w(S["tileprop"], 0x20)
        f, seen, plan = Fighter(g), [], {}
        class Enough(Exception):
            pass
        def act(c):
            now = g.r16(hp)
            if not seen or seen[-1] != now:
                seen.append(now)
            plan[c] = plan.get(c, 0) + 1
            if plan[c] > 2:                         # (round 1: only the black mage's Slow and the white mage's Fear; round 2: blows)
                raise Enough
            if plan[c] == 1:
                return f.cast(c, "Slow") if c == 3 else f.cast(c, "Fear") if c == 2 else f.use(c, "Potion", c)
            return f.attack(c)
        f.act = act
        try:
            f.fight()
            check(False, "%s fell in the first two rounds: %s" % (name, seen))
            continue
        except Enough:
            pass
        check(len(seen) == 2 and seen[0] == 35000, "%s: 35000 HP, and as many after Slow and Fear: %s" % (name, seen))
        check(20000 < seen[-1] < 35000, "after four blows %d are left" % seen[-1])


SPECIAL_CHESTS = {172, 153}                 # (in parts of the floor where one does not come on every visit)


def travel_down(g):
    """by the first stair there is a way to"""
    for p in stairs(g):
        if travel(g, p):
            g.wait(200)
            return True
    return False


def outside():
    """around a map that is smaller than its room it looks as at its edge, and one cannot walk there"""
    import soc
    base = {}
    for f in FLOORS:
        if not isinstance(f["set"], int) or f["n"] not in INDEX:
            continue
        m = soc.Map(GBA, f["n"])
        T_ = f["tiles"]
        if (m.w, m.h) == (len(T_[0]), len(T_)):
            continue
        w = L_ if 134 < f["n"] < 170 else W_
        if w not in base:
            base[w] = visit(w, seed=77)
        g = go_to(base[w].clone(), f["n"])
        if f["n"] == soc.SCENE:                 # the bridge: its last column goes on (the water beside it); nobody walks there (t_scenes bridge)
            check(all(r[x] == r[m.w - 1] for r in T_[:m.h] for x in range(m.w, len(r))), "map %d: its last column goes on" % f["n"])
            continue
        look = lambda k: [g.r(g.sym[n] + k) for n in ("tsa_ul", "tsa_ur", "tsa_dl", "tsa_dr", "tsa_attr")]
        edge = [(x, y) for y in range(m.h) for x in range(m.w) if x in (0, m.w - 1) or y in (0, m.h - 1)]
        most = Counter(m.t[y][x] for x, y in edge).most_common(1)[0][0]
        want = {tuple(look(T_[y][x])) for x, y in edge if m.t[y][x] == most}
        out = {T_[y][x] for y in range(len(T_)) for x in range(len(T_[0])) if x >= m.w or y >= m.h}
        check(len(out) == 1 and tuple(look(*out)) in want, "map %d: around it as at its edge: %s, %s" % (f["n"], [look(k) for k in out], sorted(want)[:3]))
        check(all(g.r(g.sym["tileset_prop"] + 2 * k) & 1 for k in out), "and no way there")


def pictures():
    """the tiles of every floor are the ones made for it: when one comes, and after the menu.  (In builds
    31 to 34 those of the outdoor floors were read from 76 bytes too early: scrambled, with nothing wrong in the maps)"""
    nes = open(os.path.expanduser("~/ff1-roms/ff1.nes"), "rb").read()[16:]
    own, base, kinds = RD("soc_chr.bin"), {}, Counter()
    import rip                                      # (its caves have a rock of ours, its Flying Fortress the pillar of the Chaos Shrine)
    rocks = rip.rocks(bytearray(nes[0xC000:0x10000]), nes[0xC000:0x10000])
    for f in FLOORS:
        w = L_ if 134 < f["n"] < 170 else W_
        if w not in base:
            base[w] = visit(w, seed=77)
        g = go_to(base[w].clone(), f["n"])
        S = g.sym
        used = sorted({t for r in f["tiles"] for t in r})
        shown = sorted({g.r(S[c] + k) for k in used for c in ("tsa_ul", "tsa_ur", "tsa_dl", "tsa_dr")})
        if f["art"]:
            b = f["art"]
            want, kind = bytes(16) + b[11 + 5 * b[0]:], "own drawings"
            check(len(want) == 16 * b[1], "map %d: %d pictures" % (f["n"], b[1]))
        elif f["set"] in soc.OWN:
            k = soc.OWN.index(f["set"])
            want, kind = own[2048 * k:2048 * k + 2048], f["set"]
        else:
            n = next(v[1] for v in soc.STYLES.values() if v[0] == f["set"])
            want, kind = rocks[2048 * n:2048 * n + 2048], "NES"
        kinds[kind] += 1

        def wrong():
            return [t for t in shown if t < 128 and bytes(g.chr[16 * t:16 * t + 16]) != want[16 * t:16 * t + 16]]
        check(len(shown) > 2 and not wrong(), "map %d (%s): each of its %d tiles is the right one: wrong %s" % (f["n"], kind, len(shown), wrong()[:12]))
        if kinds[kind] == 1 or kind in soc.OWN:
            g.press("start"), g.wait(80), g.press("b"), g.wait(120)
            check(not wrong(), "map %d: and after the menu: wrong %s" % (f["n"], wrong()[:12]))
    check(set(kinds) == {"own drawings", "NES", *soc.OWN} and sum(kinds.values()) == len(FLOORS), "every kind of floor: %s" % dict(kinds))


def main():
    for part in PARTS or ["m%d" % n for n in SOLVE]:
        if part[0] == "m":
            special(int(part[1:]))
        elif part[0] == "b":
            bosses(int(part[1:]))
        elif part == "soldiers":
            soldiers()
        elif part == "cutoff":
            cutoff()
        elif part[0] in "lw":                   # l0-1 = the first visit, floors 1-10; -2: 11-20...
            a, b = part[1:].split("-")
            visit_("..lw".index(part[0]), int(a), 10 * int(b) - 9, 10 * int(b))
        elif part == "sleep":
            sleep()
        elif part == "giants":
            giants()
        elif part == "outside":
            outside()
        elif part == "pictures":
            pictures()
        elif part == "houses":
            houses()
        elif part == "fair":
            fair()
        elif part == "figures":
            figures([] if "-v" in sys.argv else None)
        elif part[0] == "p":
            folk(int(part[1:]))
    check(not wrong, "the memory of the map is the floor, everywhere (%d times); wrong: %s" % (looked[0], wrong[:4]))
    done()


if __name__ == "__main__":
    main()
