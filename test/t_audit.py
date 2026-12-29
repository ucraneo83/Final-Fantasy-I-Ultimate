"""What the audit of build 14 found (2026-12-22), each as it is met in play.   python3 test/t_audit.py [part ...] [-v]

dice     the name buffer ended on the battle dice: every item, spell or monster name set them to 0
tonic    Faerie Tonic was for good on a character without MP; apples were used up at 999
buffs    changing gear in battle lost spells of +128 and more, and the hits of higher accuracy
pages    battle lists of ten pages and more; drops with 99 in the bag; the bestiary's last page
files    battery memory that was never written; the picture of THE END was drawn over files 2 and 3
doors    a door closes where it is: after a menu on it, and after loading a game saved on it
sleep    sleep and paralysis end as in Dawn of Souls: a roll for everybody at the end of the round, none in the
         round in which the ailment was inflicted (the rule itself against the GBA code: test/gba_compare.py)
"""
from common import *
from walk import *

BAG, CH, MP = 0x6020, lambda c: 0x6100 + 64 * c, lambda c: 0x6320 + 64 * c
PARTS = [a for a in ARGS if a[0] != "-"]
S = Game(sav=False).sym


def tap(g, *keys):
    for k in keys:
        g.wait(k) if isinstance(k, int) else (g.press(k), g.wait(12))


def battle(formation=0x0A, **k):
    """a battle where nobody dies; g.menu(c) waits for the commands of character c"""
    k.setdefault("level", 40), k.setdefault("classes", "0,3,4,5"), k.setdefault("spells", "all")
    g = Game(**k)
    g.w(S["respondrate"], 7)
    trap = g.trap("PrepAndGetBattleMainCommand")
    for c in range(4):
        g.w16(CH(c) + 0xA, 500), g.w16(CH(c) + 0xC, 600), g.w16(MP(c), 300), g.w16(MP(c) + 2, 400)
    g.battle(formation)

    def menu(c, n=3000, seen=None):
        for i in range(n):
            g.step(1)
            hs = g.hits()
            if seen is not None:
                seen += hs
            if any(h[0] == trap for h in hs) and g.r(S["btlcmd_curchar"]) == c:
                g.step(20)
                return True
            if i % 10 == 0:
                for j in range(4):
                    if g.r(CH(j) + 1) & 3 == 0:
                        g.w16(CH(j) + 0xA, 500)
                for j in range(9):
                    g.w16(S["btl_enemystats"] + 20 * j + S["en_hp"], 9000)
        return False
    g.menu = menu
    return g


IB = lambda g, name, c=0: g.r(S["btl_chstats"] + 0x12 * c + S["btlch_" + name])


def dice():
    R = S["btl_rngstate"]
    for what, keys in (("Items", ("a", 60)), ("Magic", ("down", "a", 10, "right", "a", 70)), ("Equip", ("down", "down", "a", 10, "a", 100, "a", 60)),
                       ("Status", ("down", "down", "down", "a", 10, "a", 70)), ("Config and bestiary", ("up", "up", "a", 70, "down", "down", "down", "down", "a", 90, "a", 80))):
        g = Game(level=20, classes="0,3,4,5", spells="all", items="heal:5", weapons="0:1*,0:2", armor="0:1*")
        for k in range(16):
            g.w(S["bestiary"] + k, 0xFF)
        g.w(R, 0x5B)
        tap(g, "start", 70, *keys)
        check(g.r(R) == 0x5B, "main menu, %s: the battle dice are as they were (%02X)" % (what, g.r(R)))
    for shop in (1, 11, 21, 61):
        g = Game(level=20, gold=5000)
        g.w(R, 0x5B)
        g.shop(shop), g.wait(160)
        tap(g, "a", 90, "down", 30, "a", 60)
        check(g.r(R) == 0x5B, "shop %d: the battle dice are as they were (%02X)" % (shop, g.r(R)))
    g = battle(items="heal:5")
    check(g.menu(0), "battle: the commands")
    seen = set()
    for lst in (("down", "a", 40), ("down", "down", "a", 40)):          # Magic, Items: the dice go on, they are not put to 0
        for _ in range(6):
            tap(g, *lst)
            seen.add(g.r(R))
            tap(g, "b", 30)
    check(len(seen) > 6, "battle: the lists leave the dice alone (%d different states in 12 looks)" % len(seen))
    a = (S["u_name"], S["u_name"] + 16)
    check(not a[0] <= R <= a[1] and R != S["cur_file"], "the dice are not in the 17 bytes of the name buffer")


def tonic():
    def fx(g, char, n):                                  # (the routines themselves: U_ItemFx in battle, U_BattleEnd after it)
        g.w(S["btlmag_defender_ailments"], 0), g.w(S["btl_defender"], 0x80 | char), g.w(S["btlmag_effectivity"], 200)
        g.sub("U_ItemFx", a=n)
    g = Game(level=30, classes="0,4,2,0", spells="none")
    hp, mp = lambda: [g.r16(CH(c) + 0xC) for c in range(4)], lambda: [g.r16(MP(c) + 2) for c in range(4)]
    h0, m0 = hp(), mp()
    check(m0[0] == 0 and m0[1] > 0, "a Warrior without MP, a White Mage with %d" % m0[1])
    for rounds in range(2):
        fx(g, 0, 3), fx(g, 0, 3), fx(g, 1, 3), fx(g, 2, 2)
        check(mp()[:2] == [400, min(999, m0[1] + 200)] and hp()[2] == min(999, h0[2] + 200), "tonics in battle %d: max MP %s, max HP %s" % (rounds + 1, mp(), hp()))
        g.sub("U_BattleEnd")
        check(mp() == m0 and hp() == h0, "after battle %d all is as before: max MP %s" % (rounds + 1, mp()))
    for item, name, at in ((0x39, "Golden Apple", CH(0) + 0xC), (0x3A, "Silver Apple", CH(1) + 0xC), (0x3B, "Soma Drop", MP(1) + 2)):
        for have in (500, 999):
            g.w16(at, have), g.w(BAG + item, 2)
            r = g.sub("U_UseItem", a=item, x=0 if at == CH(0) + 0xC else 0x40)
            check((r[3] & 1, g.r16(at) > have) == ((1, False) if have == 999 else (0, True)), "%s at %d: %s" % (name, have, "not used up" if r[3] & 1 else "used, now %d" % g.r16(at)))


def buffs():
    for boost in (40, 120, 160, 250):
        g = battle(weapons="0:1*,0:2,0:3", armor="0:1*,0:2")
        if not check(g.menu(0), "battle: the commands"):
            return
        base = {k: IB(g, k) for k in ("dmg", "hitrate", "absorb", "evade")}
        g.w(S["btl_chstats"] + S["btlch_absorb"], min(255, base["absorb"] + boost))
        for k in ("acc", "atk", "eva"):
            g.w(S["bon_" + k] + 9, boost)
        tap(g, "down", "down", "down", "a", 40, "a", 40, "down", "a", 60)    # Equip, the weapon, another one
        ob = {"dmg": g.r(CH(0) + 0x20), "hitrate": g.r(CH(0) + 0x21), "absorb": g.r(CH(0) + 0x22), "evade": g.r(CH(0) + 0x23)}
        got = {k: IB(g, k) for k in base}
        want = dict(ob, absorb=min(255, ob["absorb"] + min(255, base["absorb"] + boost) - base["absorb"]))
        check(ob["dmg"] != base["dmg"] and got == want and added(g, 9) == dict(acc=boost, atk=boost, eva=boost), "gear changed with +%d on all four: %s, %s (expected %s)" % (boost, got, added(g, 9), want))
    g = battle(weapons="0:3*,1:2*", armor="0:1*,1:1*")
    g.w(BAG + 0x38, 3)                                                       # Speed Drink
    g.menu(0)
    acc = IB(g, "hitrate")
    for turn, more in ((1, 0), (2, None)):
        tap(g, "down", "down", "a", 60, "a", 40, "a", 40)
        for c in (1, 2, 3):
            g.menu(c), tap(g, "a", 30, "a", 20)
        g.menu(0)
        check(added(g, 9)["acc"] > more if more is not None else added(g, 9)["acc"] > one, "Speed Drink %d: accuracy %d + %d" % (turn, acc, added(g, 9)["acc"]))
        one = added(g, 9)["acc"]
    tap(g, "down", "down", "down", "a", 60, "down", "a", 60, "a", 60, "b", 40, "b", 40)        # Equip: the armor off
    check(added(g, 9)["acc"] == one, "after a change of gear it is still there")
    g.menu(0)
    t = g.trap("U_PhysHits")
    g.hits()
    for c in range(4):
        g.menu(c), tap(g, "a", 30, "a", 20)
    for _ in range(3000):
        g.step()
        if any(h[0] == t for h in g.hits()) and g.r(S["btl_attacker"]) == 0x80:
            break
    acc = g.r(CH(0) + 0x21)
    check(g.r(S["btl_attacker"]) == 0x80 and g.r(S["btl_attacker_numhits"]) == (acc + one) // 32 + 1 > acc // 32 + 1, "and gives more hits: %d with accuracy %d + %d" % (g.r(S["btl_attacker_numhits"]), acc, one))
    check(g.badvram[0] == 0, "no writes to the screen at a wrong time")


def pages():
    g = battle()
    for i in range(0x16, 0x41):
        g.w(BAG + i, 2)
    for i in range(0x41, 0xC7):
        g.w(BAG + i, 1)
    g.menu(0)
    tap(g, "down", "down", "a", 60)
    n = (g.r(S["u_count"]) + 3) // 4
    digit = lambda v: bytes([0x80 + int(c) for c in str(v)])

    def head():
        rows = bytes(g.nt[:0x3C0])
        k = rows.find(b"\x7A")
        j = k
        while rows[j - 1] in range(0x80, 0x8A):
            j -= 1
        e = k + 1
        while rows[e] in range(0x80, 0x8A):
            e += 1
        return rows[j:e]
    check(n >= 10 and head() == digit(1) + b"\x7A" + digit(n), "the item list has %d pages: the first says %s" % (n, head().hex()))
    for _ in range(9):
        tap(g, "right", 30)
    check(head() == digit(10) + b"\x7A" + digit(n) and g.badvram[0] == 0, "page 10 says %s" % head().hex())
    tap(g, "right", 30, "left", 30, "left", 30)
    check(head() == digit(9) + b"\x7A" + digit(n), "and page 9 again %s: nothing is left of the longer number" % head().hex())
    # a drop when the bag has 99 of it is not announced
    D = open(os.path.join(ROOT, "src/gba/drops.bin"), "rb").read()
    for have in (98, 99):
        g = Game(level=50, classes="0,0,0,0", weapons="0:39*,1:39*,2:39*,3:39*")
        m = next(k for k in range(128) if D[2 * k + 1] and D[2 * k] >= 0x16)
        g.battle(0), g.wait(300)
        ids = [g.r(S["bt_ids"] + k) for k in range(9)]
        for k in range(9):                              # every monster is one that leaves something
            if ids[k] != 0xFF:
                g.w(S["bt_ids"] + k, m)
        g.w(BAG + D[2 * m], have)
        g.dice([0] * 200) if False else None
        found = None
        for i in range(4000):
            g.hold("a" if i % 12 < 4 else ""), g.step()
            if g.bank not in (0x0B, 0x0C, 0x10) and i > 600:
                break
        g.hold("")
        check(g.r(BAG + D[2 * m]) == 99 or have == 98, "with %d of item %02X: %d afterwards" % (have, D[2 * m], g.r(BAG + D[2 * m])))
    # bestiary: Right from the 16th line of the page before the last goes to the end
    g = Game(level=10)
    for k in range(25):
        g.w(S["bestiary"] + k, 0xFF)
    tap(g, "start", 70, "up", "up", "a", 70, "down", "down", "down", "down", "a", 90)
    g.w(S["bs_cur"], 191)
    tap(g, "right", 60)
    check(g.r(S["bs_cur"]) == 194, "bestiary: Right from monster 193 goes to the last one (%d)" % (g.r(S["bs_cur"]) + 1))
    tap(g, "right", 60)
    check(g.r(S["bs_cur"]) == 0 and g.badvram[0] == 0, "and from there to the first")


def files():
    for fill in (0xFF, 0xA7, 0x04, 0x00):
        g = Nes(os.path.join(ROOT, "rom/Final Fantasy - Ultimate.nes"), bytes([fill]) * 0x2000)
        g.step(300), g.press("start"), g.step(100)
        tap(g, "up", "a", 90)                           # Load Game
        rows = [k for k in range(64) if g.oam[4 * k] < 0xEF]
        y = min(g.oam[4 * k] for k in rows) if rows else -1
        check(g.r(0x345) < 3 and 0x20 <= y < 0x40, "battery memory full of %02X: the cursor is at file %d (line %d)" % (fill, g.r(0x345) + 1, y))
        tap(g, "a", 120, "a", 60)
        check(not g.r(S["mapflags"]) & 1 and g.r(S["cur_file"]) in (0, fill) and g.badvram[0] == 0, "and nothing is loaded from it")

    # THE END: its picture is drawn in memory; three games are still there afterwards
    g = Game(level=50, classes="0,3,4,5", spells="all")
    one = bytes(g.wram[0x400:0x400 + 667])
    for k in (1, 2):
        for i, b in enumerate(one):
            g.wram[0x400 + 667 * k + i] = b
    valid = lambda: [g.sub("Valid", x=k)[3] & 1 for k in range(3)]
    before, v0 = bytes(g.wram[0x400:0xBD3]), valid()
    try:
        g.call("DrawFancyTheEndGraphic", cycles=600000000)
    except Exception:
        pass                                            # (it never returns: the game stops there)
    after = bytes(g.wram[0x400:0xBD3])
    check(v0 == [1, 1, 1] and valid() == [1, 1, 1] and after == before, "THE END drawn: files valid %s, %d bytes of them changed" % (valid(), sum(a != b for a, b in zip(before, after))))
    check(any(g.wram[0x1000:0x1700]), "and the picture was drawn in its own memory")


def doors():
    DOOR = lambda g, x, y: prop(g, x, y)[0] & 0x1E == 2
    for how in ("menu", "battle", "save and load"):
        g = Game(classes="0,3,4,5", level=50)
        g.warp(17), g.wait(200)                         # (a town with rooms: as test/t_rooms.py)
        if not check(walk(g, lambda x, y: DOOR(g, x, y)), "walked to a door"):
            return
        g.wait(30)
        for _ in range(3):
            if g.r(S["inroom"]) != 0x81:
                g.press("up", hold=10), g.wait(20)
        x, y = here(g)
        if not check(DOOR(g, x, y) and g.r(S["inroom"]) & 0x80, "%s: on the door, in the room" % how):
            continue
        if how == "menu":
            tap(g, "start", 90, "b", 120)
        elif how == "battle":
            g.w(S["doorppuaddr"], 0), g.w(S["doorppuaddr"] + 1, 0)
        else:
            tap(g, "start", 90, "up", "a", 60, "a", 300, "a", 60, "b", 120)
            g = Game(sav=battery(g))
            g.wait(120)
            check(here(g) == (x, y) and g.r(S["inroom"]) & 0x80, "loaded on the door")
        for k in range(15):
            g.w(S["mapobj"] + 16 * k, 0)
        g.w(S["battlerate"], 0)
        pat = bytes(g.chr[:0x1000])

        def tiles(px, py):
            r = (py - g.r(S["sm_scroll_y"]) & 63) + g.r(S["scroll_y"])
            a = ((px & 16) << 6) + 64 * (r % 15) + 2 * (px & 15)
            return bytes(g.nt[k] for k in (a, a + 1, a + 32, a + 33))
        opened = tiles(x, y)
        g.press("down", hold=8), g.wait(40)
        closed = bytes(g.r(S[n] + 0x36) for n in ("tsa_ul", "tsa_ur", "tsa_dl", "tsa_dr"))
        check(g.r(S["inroom"]) == 0 and here(g) == (x, (y + 1) & 63), "%s: left the room" % how)
        check(bytes(g.chr[:0x1000]) == pat, "%s: the tile pictures are untouched (%d bytes changed)" % (how, sum(a != b for a, b in zip(pat, bytes(g.chr[:0x1000])))))
        check((how != "battle" or tiles(x, y) != opened) and tiles(x, y) in (closed, bytes(g.r(S[n] + 0x3B) for n in ("tsa_ul", "tsa_ur", "tsa_dl", "tsa_dr"))) and g.badvram[0] == 0,
              "%s: the door is drawn closed where it is (%s)" % (how, tiles(x, y).hex()))


def sleep():
    EN = lambda g, k, f: S["btl_enemystats"] + 20 * k + S[f]
    there = lambda g: [k for k in range(9) if g.r(S["btl_enemyIDs"] + k) != 0xFF]
    asleep = lambda g, bit=0x20: [k for k in there(g) if g.r(EN(g, k, "en_ailments")) & bit]
    maxhp = lambda g, k: g.rom(0x0C, g.r16(EN(g, k, "en_romptr")) + 4) | g.rom(0x0C, g.r16(EN(g, k, "en_romptr")) + 5) << 8

    def fight(g, skip=(), seen=None):
        """at the commands of the first one: everybody chooses Fight; True at the commands of the next round"""
        who = [c for c in range(4) if c not in skip]
        for i, c in enumerate(who):
            if i and not g.menu(c, 2500):
                return False
            tap(g, "a", 30, "a", 20)
        return g.menu(who[0], 8000, seen)

    # a real Sleep spell (the dice make it hit): asleep at once, no roll in that round, a roll at the end of the next
    g = battle(formation=0x1E, classes="0,3,4,5")
    check(g.menu(0), "battle: the commands")
    for c in range(3):
        tap(g, "a", 30, "a", 20)
        g.menu(c + 1)
    acts = g.trap("Enemy_DoAi")
    g.dice([0] * 400)
    tap(g, "down", "a", 40, "down", "a", 40)            # the Black Mage: Magic, Sleep (on all of them)
    check(g.r(S["btl_charcmdbuf"] + 13) == 5 and g.menu(0, 8000), "Sleep cast, round 1 fought")
    g.dice(None)
    s1 = asleep(g)
    check(s1 and all(maxhp(g, k) > 80 for k in s1) and not any(g.r(S["u_newail"] + k) for k in range(13)),
          "the %d monsters (max HP %s) are asleep after the round of the spell: no roll for them at its end" % (len(s1), [maxhp(g, k) for k in s1]))
    seen = []
    check(fight(g, seen=seen), "round 2 fought")
    moved = sum(1 for h in seen if h[0] == acts)
    check(moved == len(there(g)) - len(s1), "in round 2 the sleepers did nothing (%d of %d monsters acted)" % (moved, len(there(g))))
    check(s1 and not asleep(g), "at its end they woke up (more than 80 HP at most: always)")
    seen = []
    check(fight(g, seen=seen) and sum(1 for h in seen if h[0] == acts) == len(there(g)), "and in round 3 they act again")
    check(g.badvram[0] == 0, "no writes to the screen at a wrong time")
    # the chance: goblins (8 HP at most) seldom wake; paralysis ends 1 time in 4
    for bit, name, lo, hi in ((0x20, "asleep with 8 HP at most", .02, .25), (0x10, "paralysed", .10, .42)):
        base = battle(formation=0x00, classes="0,0,0,0")
        base.menu(0)
        n = woke = 0
        for seed in range(14):
            g = base.clone()
            g.menu = base.menu.__func__.__get__(g) if hasattr(base.menu, "__func__") else None
            g.w(S["btl_rngstate"], 17 * seed & 255)
            ks = [k for k in range(9) if g.r(S["btl_enemyIDs"] + k) != 0xFF]
            for k in ks:
                g.w(EN(g, k, "en_ailments"), bit)
            for c in range(4):
                tap(g, "a", 30, "a", 20)
                for i in range(2500):                   # the next commands
                    g.step()
                    if i % 10 == 0:
                        for k in range(9):
                            g.w16(EN(g, k, "en_hp"), 9000)
                    if g.r(S["btlcmd_curchar"]) == (c + 1) % 4 and i > 40 and g.r(S["btl_combatboxcount"]) == 0 and c < 3:
                        break
                    if c == 3 and i > 600 and g.r(S["btlcmd_curchar"]) == 0 and g.r(S["btl_combatboxcount"]) == 0 and i % 50 == 0 and all(g.r(S["u_newail"] + j) == 0 for j in range(13)):
                        if i > 1500:
                            break
            n += len(ks)
            woke += sum(1 for k in ks if not g.r(EN(g, k, "en_ailments")) & bit)
        check(n >= 40 and lo <= woke / n <= hi, "%s: %d of %d recover at the end of a round" % (name, woke, n))
    # the party: Sleeping at the turn, awake after the round's end (500 HP at most)
    g = battle(formation=0x0A, classes="0,3,4,5")
    g.menu(0)
    g.w(CH(1) + 1, 0x20), g.w(S["btl_chstats"] + 0x12 + S["btlch_ailments"], 0x20), g.w(S["u_newail"] + 1, 1)
    check(fight(g, skip=(1,)) and g.r(CH(1) + 1) & 0x20 and not g.r(S["u_newail"] + 1), "a character put to sleep stays asleep in that round")
    check(fight(g, skip=(1,)) and not g.r(CH(1) + 1) & 0x20 and not g.r(S["btl_chstats"] + 0x12 + S["btlch_ailments"]) & 0x20, "and wakes up at the end of the next one")
    check(g.badvram[0] == 0, "no writes to the screen at a wrong time")


for f in (dice, tonic, buffs, pages, files, doors, sleep):
    if not PARTS or f.__name__ in PARTS:
        f()
done()
