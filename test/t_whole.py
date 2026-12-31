"""One game with everything in it: the whole story and all that is optional, played from New Game to THE END.

  python3 test/t_whole.py [first part [last part]] [-v]        (pictures: SHOTS=dir)

The story is that of test/t_story.py; between its chapters the party goes into every map of the normal game, opens every chest,
speaks to everybody, enters every shop, solves the 15 Puzzle, and plays the four dungeons of Soul of Chaos with every floor, chest
and boss.  Every battle is fought through the menus (test/fighter.py), nobody is healed but by spells, items and beds.  After each
part the game is saved, switched off and loaded (build/tests/whole/*.sav): a run can go on from there.

What the harness gives, once, after the first save: the numbers of a level 50 party and the EXP for level 99 (the first battle raises
it there), a Masamune each, 24 spells for each mage, gil, and things to heal with."""
import json
import time
import hero
import t_story as T
from hero import *
from walk import FIGHT, finish
from soul import *
import t_deep as D
from sail import route

OUTW = os.path.join(ROOT, "build/tests/whole")
os.makedirs(OUTW, exist_ok=True)
T0 = time.time()
CLASSES = [0, 2, 4, 5]                      # Warrior, Monk, White Mage, Black Mage (t_story.py has the others)
STOCK = {"Phoenix Down": 40, "Dry Ether": 60, "Elixir": 30, "Megalixir": 20, "X-Potion": 60, "Remedy": 20, "Gold Needle": 20}
MISSED = []
T.Player, T.PROMOTED, T.OUTD = Hero, [6, 8, 10, 11], OUTW
T.log = lambda *a: print("%6.0fs " % (time.time() - T0), *a, flush=True) if VERBOSE else None
log = T.log
CH64 = lambda c: 0x6100 + 64 * c


def new_party():
    g = Game(sav=False)
    S = g.sym
    g.step(300), g.press("start"), g.step(100), g.press("a"), g.step(150)
    for c, n in enumerate((0, 1, 2, 2)):                # the classes: B, from Warrior, Thief, Monk, Red Mage on
        for _ in range(n):
            g.press("b"), g.step(30)
        g.press("select"), g.step(30), g.press(("right", "down", "left", "up")[c] if c != 1 else "down"), g.step(30)
        if c == 1:
            g.press("left"), g.step(30)
    got = [g.r(S["ptygen"] + 16 * c) for c in range(4)]
    for c in range(4):                                  # (whichever way the cursor went: each has the class that is wanted)
        while g.r(S["ptygen"] + 16 * c) != CLASSES[c]:
            for _ in range(8):
                if g.r(S["char_index"]) == 16 * c:
                    break
                g.press("right" if (g.r(S["char_index"]) ^ 16 * c) & 16 else "down"), g.step(30)
            g.press("b"), g.step(30)
    g.press("start"), g.step(60), g.press("a"), g.step(60)
    p = Hero(g, log=log)
    p.settle()
    check([g.r(CH64(c)) for c in range(4)] == CLASSES, "a new party: Warrior, Monk, White Mage, Black Mage")
    check(g.r24(0x601C) == 500 and not any(g.r(0x6020 + k) for k in range(0xC7)) and len({bytes(g.r(CH64(c) + 2 + k) for k in range(4)) for c in range(4)}) == 4, "500 gil, an empty bag, four names")
    return p


def boost(p):
    g = p.g
    d = Game(level=50, classes=",".join(map(str, CLASSES)), weapons="0:39*,1:39*,2:39*,3:39*", armor="0:32*,0:40*,1:32*,1:40*,2:32*,3:32*")
    X = open(os.path.join(ROOT, "src/gba/exp.bin"), "rb").read()
    top = int.from_bytes(X[3 * 97:3 * 98], "little")
    for c in range(4):
        name = [g.r(CH64(c) + 2 + k) for k in range(4)]
        for k in range(64):
            g.w(CH64(c) + k, d.r(CH64(c) + k)), g.w(0x6300 + 64 * c + k, d.r(0x6300 + 64 * c + k))
        for k in range(4):
            g.w(CH64(c) + 2 + k, name[k])
        g.w16(CH64(c) + 7, top & 0xFFFF), g.w(CH64(c) + 9, top >> 16)
        n = {}
        for x in (WHITE if CLASSES[c] == 4 else BLACK if CLASSES[c] == 5 else ()):
            k = S_[x]
            g.w(0x6300 + 64 * c + 4 * (k // 8) + n.get(k // 8, 0), k + 1)
            n[k // 8] = n.get(k // 8, 0) + 1
    for k, v in enumerate((900000).to_bytes(3, "little")):
        g.w(0x601C + k, v)
    for x, n in STOCK.items():
        g.w(BAG + I_[x], n)
    g.w(p.S["respondrate"], 7)


def armour(p):
    """before the strongest: what one wears by then (from chests and shops), put on by the game's own "Optimal" """
    for n in ("Dragon Mail", "Aegis Shield", "Diamond Armlet", "White Robe", "Black Robe", "Protect Cloak"):
        p.g.w(BAG + I_[n], max(1, p.g.r(BAG + I_[n])))
    p.best_gear()
    log("defence, evasion: %s" % [(p.g.r(CH64(c) + 0x22), p.g.r(CH64(c) + 0x23)) for c in range(4)])


T.boost, T.rest = boost, lambda p: p.care()


def through(p):
    """saved, switched off, loaded"""
    sav = p.save()
    q = Hero(T.Load(sav=sav), log=log)
    q.settle()
    return q


# ---------------------------------------------------------------- the normal game, all of it
TOWNS1 = [8, 24, 0]                         # Castle Cornelia, its second floor, the town
FAR = [m for m in range(61) if m not in (33, 34, 35)]


def seen_all(p, maps, **k):
    m = p.tour(maps, **k)
    MISSED.extend(m)
    for x in m:
        log("missed:", x)


def a1(p):
    """the story to the bridge; Cornelia and its castle"""
    T.c1(p)
    seen_all(p, TOWNS1)


def a2(p):
    """Pravoka to Elfheim, and everybody there"""
    T.c2(p)
    seen_all(p, [1, 20, 2, 9, 19])


def a3(p):
    """the Earth orb; Melmond"""
    T.c3(p)
    seen_all(p, [3, 21])


def a4(p):
    """the Fire orb; Crescent Lake"""
    T.c4(p)
    seen_all(p, [4])


def a5(p):
    """the airship, the class change"""
    T.c5(p)


def a6(p):
    """the Water orb, Lufenia"""
    T.c6(p)


def a7(p):
    """the Wind orb; then every map of the world, every chest, everybody, every shop"""
    T.c7(p)
    p.best_gear()
    seen_all(p, list(range(0, 52)) + [60])


def puzzle(p):
    """the 15 Puzzle, on the ship, solved with the pad"""
    import t_puzzle_play as Z
    g, S = p.g, p.S
    p.leave() if p.on_map() else None
    p.ow_go({(x, y) for x in range(256) for y in range(256) if p.w.owprop[p.w.ow[y][x]][0] & 7 == 3 and 105 < x < 130}, any_vehicle=SHIP)
    check(p.r("vehicle") == SHIP, "on the ship")
    Z.keys(g)
    check(Z.asked(g), "the puzzle")
    n = Z.count(g)
    g.press("a", 3, 90)
    check(Z.solve(g), "solved")
    g.step(60)
    check(Z.count(g) == (n[0] + 1, n[1] + 1), "one more game played and won")
    for _ in range(6):
        if Z.asked(g):
            break
        g.press("a", 3, 60)
    g.press("b", 3, 260)
    p.settle()


# ---------------------------------------------------------------- Soul of Chaos
def cave(p, d):
    """over the world into the cave of dungeon d"""
    p.leave() if p.on_map() else None
    x, y = CAVE[d]
    p.ow_go({(x, y + 1)}, any_vehicle=SHIP if d == 2 else False)
    p.care()
    p.g.press("up", hold=10), p.g.wait(200)
    check(p.r("cur_map") == 0x80 + FIRST[d] and p.on_map(), "in %s" % soc.DUNGEONS[d]["name"])
    Hero.notes["maps"].add(p.r("cur_map"))


def out_of(p):
    """from the last floor back to the world"""
    g = p.g
    for _ in range(6):
        if not g.r(p.S["mapflags"]) & 1:
            p.stack = []
            p.settle()
            return True
        if walk(g, lambda x, y: tile(g, x, y) == CRATER):
            g.wait(300), finish(g)
            continue
        for e in floor(g)["exits"]:
            if e[2] in (1, 3) and travel(g, tuple(e[:2])):
                g.wait(200), finish(g), g.wait(100)
                break
        else:
            return False
    return False


HOSTILE = {138: 32, 164: 27, 174: 15}       # soldiers, dragons, guards: each of them a battle
WHO = {0: [0, 1, 2, 3], 1: [0, 1], 2: [0, 1], 3: [0]}


def delve(p, d, pick, all_=True):
    """one visit of dungeon d: with all_ every chest and everybody, else straight down; pick = which boss, where there are several"""
    g, S = p.g, p.S
    cave(p, d)
    DD, foes = soc.DUNGEONS[d], set()
    ok = travel_down_(g)
    for depth in range(1, DEPTH[d] + 1):
        check(ok and g.r(S["soc_floor"]) == depth, "%s, floor %d" % (DD["name"], depth))
        if not ok:
            return p
        m = g.r(S["cur_map"])
        n = M_(m)
        Hero.notes["maps"].add(m)
        log("floor %d: map %d" % (depth, n))
        world = g.r(S["soc_set"]) == WORLD
        # (one of the worlds has no Thule and no airship; on another the stairs are on an island, where only the airship goes)
        if world and floor(g)["people"] and (all_ or route(g, stairs(g)[0])[0] is None):
            check(raise_airship(g), "Thule, the palm, the airship")
        F = floor(g)
        boss = [i for i, q in enumerate(F["people"]) if q[1] in (0x1C, 0x1D)] if n in (135, 140, 141, 151, 152, 170, 171, 173) else []
        if boss:
            p = keep(p)
            g = p.g
            p.care()
            i = boss[pick % len(boss)]
            f = D.meet(g, i)
            check(f, "a boss of floor %d is beaten: %s" % (depth, [NAMES["M%02X" % (x + 128 if x < 67 else x)] for x in f or ()]))
            foes |= {x + 128 for x in f or ()}
            if n in (135, 140, 141) and walk(g, lambda x, y: tile(g, x, y) == CRATER):
                g.wait(250)
        if all_ or boss:                                # (what lies behind another boss is for another visit)
            looted = 0
            c = [q for k, q in enumerate(floor(g)["chests"]) if g.r(S["soc_mask"]) >> k & 1 and not g.r(S["soc_open"]) >> k & 1]
            if n == 176 and c:
                D.at_rest(g)
            for q in c:
                for _ in range(9):
                    t = go(g, q, beside=True) if world else travel(g, q, beside=True)
                    if not t or not calm(g):
                        break
                if not t:
                    if n not in D.SPECIAL_CHESTS and n not in (135, 140, 141):
                        MISSED.append(("chest", n, q, "no way"))
                    continue
                had = g.r(S["soc_open"])
                tap(g, "a", 140, "a", 60)
                looted += g.r(S["soc_open"]) != had
                while g.r(S["soc_open"]) != had and ("chest", n, q, "no way") in MISSED:
                    MISSED.remove(("chest", n, q, "no way"))
            Hero.notes["chests"] |= {(d, depth, k) for k in range(looted)}
            if all_ and n not in HOSTILE and n not in D.SOLVE and not boss and not world:
                for i, q in enumerate(F["people"]):
                    if holds(g, q[5]) and not bit(g, "soc_gone", i):
                        r = D.meet(g, i)
                        if r is False:
                            MISSED.append(("person", n, i, "no way"))
                        else:
                            Hero.notes["people"].add((n, i))
        if min(p.fighter.hp(c) for c in range(4)) < 500:
            p.care()
        if depth == DEPTH[d]:
            break
        if depth % 5 == 0:
            p = keep(p)
            g = p.g
        if n in D.SOLVE:
            Hero.notes["people"].add((n, "solved"))
        ok = down(g) if world else D.SOLVE.get(n, travel_down_)(g)
        if not ok or g.r(S["soc_floor"]) != depth + 1:
            log("NOT DOWN from floor %d (map %d): here %s, objects %s, marks %s, gone %s, ways %s, battles %d" % (depth, n, here(g), objects(g), D.marks(g), D.gone(g), floor(g) and floor(g)["exits"], p.battles))
            g.shot("%s/notdown_%d.png" % (OUTW, n))
            open("%s/notdown_%d.sav" % (OUTW, n), "wb").write(battery(g))
            g.wait(120)
            ok = g.r(S["soc_floor"]) == depth + 1 or (D.leave_by(g, D.ways_out(g, 3)[0]) if D.ways_out(g, 3) else travel_down_(g)) and g.r(S["soc_floor"]) == depth + 1
            log("a second try: %s, floor %d" % (ok, g.r(S["soc_floor"])))
    check(out_of(p), "back on the world")
    log("beaten there: %s" % sorted(foes))
    return p


def travel_down_(g):
    return D.travel_down(g)


def keep(p):
    """saved on the floor, switched off, loaded: it goes on there"""
    g = p.g
    a = SOC(g), here(g), g.r(p.S["cur_map"])
    h = reload(g)
    check((SOC(h), here(h), h.r(p.S["cur_map"])) == a, "saved and loaded: the same floor and place")
    q = Hero(h, log=log)
    return q


def visits(d, n):
    def f(p):
        if d >= 2:
            armour(p)
        for k in range(n):
            p = delve(p, d, k, all_=k == 0)
        return p
    f.__doc__ = "%s: %d visit%s" % (soc.DUNGEONS[d]["name"], n, "s" if n > 1 else "")
    return f


# ---------------------------------------------------------------- the end
def past(p):
    """the past: every chest there, the four Fiends again, Chaos, THE END; Game Clear data, and the new game after it"""
    g, S = p.g, p.S
    p.care()
    p.talk(0xCA, "the black crystal")
    p.step_on(lambda a, b: a & 0x1E == 0x16, "the plate of the past")
    p.use_key_item("lute")
    seen_all(p, range(52, 60), people=False)
    p.best_gear()
    p = through(p)
    g = p.g
    p.care()
    p.talk(0x18, "Garland in the past")
    p.talk(0x19, "Garland in the past")
    p.care()
    end = g.trap("DrawFancyTheEndGraphic")
    p.talk(0x1A, "Chaos", settle=False)
    chaos, n = False, 0
    for n in range(90000):
        if g.bank in (0x0B, 0x0C) and not chaos:
            p.battle()
            chaos = True
        g.hold("a" if n % 10 < 3 else ""), g.step()
        if any(h[0] == end for h in g.hits()):
            break
    check(chaos and n < 89999, "Chaos is beaten, THE END")
    g.hold(""), g.step(3000)
    beaten = bytes(g.r(S["bestiary"] + k) for k in range(25))
    for k in ("a", 200, "a", 60, "down", "a", 60, "a", 200, "a", 300):      # Game Clear data into another file
        g.step(k) if isinstance(k, int) else (g.press(k), g.step(20))
    open(OUTW + "/clear.sav", "wb").write(battery(g))
    return "end"


PARTS_ = [a1, a2, puzzle, a3, visits(0, 4), a4, a5, visits(1, 2), a6, visits(2, 2), a7, visits(3, 1), past]


CHESTS = open(os.path.join(ROOT, "src/gba/chests.bin"), "rb").read()             # what is in them; $FF: a thing, else gil


def bag_full(p, c):
    """chest c holds a thing of which the party has 99: then it stays closed, as it should"""
    return CHESTS[256 + c] == 0xFF and p.g.r(p.S["items"] + CHESTS[c]) >= 99


def open_(p):
    """what was missed and has not been seen on a later visit either"""
    N = Hero.notes
    return [x for x in dict.fromkeys(MISSED) if not (x[0] == "person" and (x[1], x[2]) in N["people"] or x[0] == "shop" and x[2] in N["shops"]
            or x[0] == "chest" and isinstance(x[2], int) and x[1] < 61 and (p.g.r(p.S["game_flags"] + x[2]) & 4 or bag_full(p, x[2])))]


def notes_save():
    json.dump({k: sorted(map(repr, v)) for k, v in Hero.notes.items()}, open(OUTW + "/notes.json", "w"))
    json.dump([list(map(str, x)) for x in MISSED], open(OUTW + "/missed.json", "w"))
    json.dump([looked[0], list(map(str, wrong))], open(OUTW + "/wrong.json", "w"))


def notes_load():
    try:
        for k, v in json.load(open(OUTW + "/notes.json")).items():
            Hero.notes[k] = {eval(x) for x in v}
        MISSED.extend(tuple(int(v) if v.isdigit() else v for v in x) for x in json.load(open(OUTW + "/missed.json")))
        k, w = json.load(open(OUTW + "/wrong.json"))
        looked[0] += k
        wrong.extend(w)
    except FileNotFoundError:
        pass


if __name__ == "__main__":
    nums = [int(a) for a in ARGS if a.isdigit()]
    first, last = (nums + [1])[0], nums[1] if len(nums) > 1 else len(PARTS_)
    import common
    import copy
    import traceback
    tries = {}

    def begin_part(n, late=0):
        """the party as it was before part n, a little later"""
        if n == 1:
            return new_party()
        q = Hero(T.Load(sav=open("%s/p%02d.sav" % (OUTW, n - 1), "rb").read()), log=log)
        q.settle()
        q.g.step(1 + 17 * late)
        return q
    if first > 1:
        notes_load()
    p, n = begin_part(first), first
    while n <= last:
        f = PARTS_[n - 1]
        # (a part that fails is played again from its save, up to three times: this player makes mistakes when a battle comes at a bad
        # moment.  Each failure is said, and why; a fault of the game would come back each time)
        before = common.fails, common.passes, copy.deepcopy(Hero.notes), list(MISSED), len(wrong)
        why, r = [], None
        tries[n] = tries.get(n, 0) + 1
        try:
            log("==== part %d: %s%s" % (n, f.__doc__, " (try %d)" % tries[n] if tries[n] > 1 else ""))
            r = f(p)
            p = r if isinstance(r, Hero) else p
            bad = p.g.badvram[0]
            check(bad == 0, "part %d (%s): no writes to the screen at a wrong time (%d)" % (n, f.__doc__, bad))
            check(Fighter.blow[0] <= 9999, "no boss lost more than 9999 HP at once: %d of %d (%s)" % (Fighter.blow[0], Fighter.blow[2], Fighter.blow[1]))
            check(not Fighter.astray, "each command went to the one who was meant: %s" % Fighter.astray[:4])
            if r != "end":
                p = through(p)
                open("%s/p%02d.sav" % (OUTW, n), "wb").write(battery(p.g))
                check(p.r("cur_file") == 1, "part %d is saved and goes on" % n)
        except (Stuck, Lost) as e:
            why.append(str(e))
        except Exception:
            why.append(traceback.format_exc()[-700:])
        if why or common.fails > before[0]:
            print("part %d, try %d, did not come to its end: %s" % (n, tries[n], "; ".join(why) or "%d checks failed" % (common.fails - before[0])), flush=True)
            p.g.shot("%s/stuck_p%d_%d.png" % (OUTW, n, tries[n]))
            if tries[n] < 3:
                common.fails, common.passes = before[:2]
                Hero.notes.clear(), Hero.notes.update(before[2])
                MISSED[:], Fighter.astray[:] = before[3], []
                del wrong[before[4]:]
                Fighter.blow = 0, None, 0
                p = begin_part(n, tries[n])
                continue
            check(False, "part %d failed three times" % n)
            break
        MISSED[:] = open_(p)
        if n == 11 and MISSED:                          # (every map has been seen: where somebody stood in the way, once more)
            again = sorted({x[1] for x in MISSED if x[0] in ("chest", "person", "shop") and isinstance(x[1], int) and x[1] < 61})
            log("once more to", again)
            MISSED[:] = [x for x in MISSED if x[1] not in again] + p.tour(again)
            MISSED[:] = open_(p)
        notes_save()
        n += 1
    print("tries of each part:", " ".join("%d:%d" % x for x in tries.items()))
    check(not wrong, "the memory of the map is the floor, everywhere (%d times); wrong: %s" % (looked[0], wrong[:4]))
    N = Hero.notes
    check(not MISSED, "nothing was missed: %s" % MISSED[:9])
    print("maps %d, chests %d, people %d, shops %d, monsters %d, missed %d" % (len(N["maps"]), len(N["chests"]), len(N["people"]), len(N["shops"]), len(N["foes"]), len(MISSED)))
    done()
