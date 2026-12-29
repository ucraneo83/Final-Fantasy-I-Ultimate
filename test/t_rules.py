"""Characters, bag, shops, MP, saves and the bugs of the original that are fixed.
python3 test/t_rules.py [-v] [name of one part]
"""
import random
import struct
from common import *
import mksave

PRG = open(VANILLA, "rb").read()[16:]
GBA = lambda n: open(os.path.join(ROOT, "src/gba", n), "rb").read()
CH = lambda c: 0x6100 + 64 * c
MP = lambda c: 0x6320 + 64 * c
BAG = 0x6020

def world(**k):
    k.setdefault("level", 10)
    return Game(**k)

IDMAP = open(os.path.join(ROOT, "src/gba/idmap.bin"), "rb").read()

def alive(g, n=400):
    """run on: the game must still be running on the map"""
    g.hold(""), g.step(n)
    return g.badvram[0] == 0

def msgs(g, n=20000, until="EnterOverworldLoop"):
    g.untrap() if hasattr(g, "untrap") else None
    g.hits()
    g.trap(until)
    for i in range(n):
        g.hold("a" if i % 10 < 4 else ""), g.step()
        if g.hits():
            g.hold(""), g.step(60)
            return True
    return False

# ---------------------------------------------------------------- new game
def new_game():
    g = Game(sav=False)
    g.step(200), g.press("start"), g.step(60)
    g.trap("EnterOverworldLoop")
    for i in range(12000):
        g.hold({0: "a", 3: "start"}.get(i // 4 % 6, "")), g.step()     # (names of five A's; START and A: go)
        if g.hits():
            break
    g.hold(""), g.step(60)
    start = GBA("start.bin")
    for c in range(4):
        b, r = CH(c), start[16 * (g.r(CH(c)) % 6):]
        check([g.r16(b + 0xC), g.r16(MP(c) + 2)] == [r[0] | r[1] << 8, r[2] | r[3] << 8] and [g.r(b + 0x10 + k) for k in range(5)] == list(r[4:9]) and
              [g.r(b + 0x18), g.r(b + 0x1C)] == [r[12] | 0x80, r[13] | 0x80] and g.r16(b + 0x16) == 14, f"new game: character {c} (class {g.r(b)}) starts as in Dawn of Souls")
    check(not any(g.r(BAG + i) for i in range(0x16, 0xC7)), "new game: the bag is empty")
    check(bytes(g.r(0x60F0 + i) for i in range(4)) == b"FF1\4", "new game: format mark")
    g.press("start"), g.step(80), g.press("b"), g.step(60)
    check(alive(g), "new game: menu opens and closes")

# ---------------------------------------------------------------- growth
def growth():
    exp, lvl = GBA("exp.bin"), GBA("magiclv.bin")
    g = world(level=1)
    g.battle(1), g.step(420)
    for cls in range(12):
        s = Game.clone(g)
        r = GBA("start.bin")[16 * (cls % 6):]
        b = CH(0)
        s.w(b, cls)
        for k in range(5):
            s.w(b + 0x10 + k, r[4 + k])
        s.w16(b + 0xC, r[0]), s.w16(MP(0) + 2, r[2]), s.w(b + 0x27, r[9]), s.w(b + 0x28, r[10]), s.w(b + 0x25, r[11]), s.w(b + 0x26, 0)
        ok, last = True, None
        for lv in range(1, 99):
            need = int.from_bytes(exp[3 * lv - 3:3 * lv], "little")
            for e, up in ((need - 1, 0), (need, 1)):
                s.w16(b + 7, e & 0xFFFF), s.w(b + 9, e >> 16)
                s.call("U_CheckLevel", x=0)
                ok &= (s.p & 1) == up
                if not up:
                    ok &= s.r16(b + 0x16) == 1
            s.call("U_LevelUp", x=0)
            now = [s.r16(b + 0xC), s.r16(MP(0) + 2)] + [s.r(b + 0x10 + k) for k in range(5)]
            ok &= s.r(b + 0x26) == lv and (last is None or all(x >= y for x, y in zip(now, last))) and now[0] <= 999 and now[1] <= 999 and max(now[2:]) <= 99
            last = now
            for sp in range(8):
                s.call("U_SpellOK", a=sp * 8, x=0)
                ok &= (s.p & 1) == (lvl[8 * cls + sp] <= lv + 1)
        s.w16(b + 7, 999999 & 0xFFFF), s.w(b + 9, 999999 >> 16)
        s.call("U_CheckLevel", x=0)
        ok &= not s.p & 1 and s.r16(b + 0x16) == 0
        magic = cls not in (0, 1, 2, 8)
        check(ok and (now[1] > 200) == magic, f"class {cls}: level 1 to 99, HP {now[0]} MP {now[1]} stats {now[2:]}")

def many_levels():
    g = world(level=1, classes="0,3,4,5")
    g.battle(1), g.step(420)
    S = g.sym
    for i in range(9):
        g.w16(S["btl_enemystats"] + 20 * i + 13, 0)
        g.w16(S["btl_enemystats"] + 20 * i + 2, 1)
        g.w16(S["btl_enemystats"] + 20 * i + 9, 255)
    g.w16(S["btl_enemystats"] + 13, 4000)
    for c in range(4):
        g.w16(CH(c) + 0xA, 900), g.w16(CH(c) + 0xC, 900), g.w(S["btl_chstats"] + 0x12 * c + 9, 200)
    check(msgs(g), "several levels: the battle ends")
    check([g.r(CH(c) + 0x26) + 1 for c in range(4)] == [8] * 4, f"several levels in one battle: 1000 EXP = level 8, got {[g.r(CH(c) + 0x26) + 1 for c in range(4)]}")

# ---------------------------------------------------------------- saves
def saves():
    for cls, lv in (("0,1,2,3", 1), ("4,5,6,7", 23), ("8,9,10,11", 50), ("0,2,4,5", 12)):
        kw = dict(classes=cls, level=lv, spells="all", weapons="0:17*,0:29,0:29,1:14,2:3*,3:33,3:36*", armor="0:4*,0:19*,0:28*,0:35*,1:2*,1:5,2:16*,3:15,3:15", items="heal:20,tent:3,lute:1", gold=12345)
        old = mksave.make(**{k: str(v) for k, v in kw.items()})[0x400:0x800]
        g = Game(**kw)
        ok = []
        for c in range(4):
            b = 0x100 + 64 * c
            ok += [bytes(g.r(CH(c) + i) for i in list(range(0, 7)) + list(range(10, 21)) + [0x26]) == bytes(old[b + i] for i in list(range(0, 7)) + list(range(10, 21)) + [0x26])]
            ok += [bytes(g.r(0x6300 + 64 * c + i) for i in range(32)) == old[0x300 + 64 * c:0x320 + 64 * c]]
            e = g.r24(CH(c) + 7)
            x = [0] + [int.from_bytes(GBA("exp.bin")[3 * i:3 * i + 3], "little") for i in range(98)]
            ok += [x[lv - 1] <= e < x[lv] and g.r16(CH(c) + 0x16) == x[lv] - e]
            mp, k = g.r16(MP(c) + 2), int(cls.split(",")[c])
            ok += [(mp > 0) == (k not in (0, 1, 2, 8)) or lv < 5]
        check(all(ok), f"original save, level {lv}, classes {cls}: level, stats, HP, spells kept; EXP and MP fit ({[g.r16(MP(c) + 2) for c in range(4)]} MP)")
        gear = {}
        for c in range(4):
            for k in range(8):
                v = g.r(CH(c) + 0x18 + k)
                if v:
                    gear[(v & 0x7F) + (0x40 if k == 0 else 0x80)] = gear.get((v & 0x7F) + (0x40 if k == 0 else 0x80), 0) + 1
                    ok.append(v & 0x80 and k not in (1, 2, 3))
        want = {}
        for part, off in (("weapons", 0x1B), ("armor", 0x43)):         # (numbers of the NES)
            for it in kw[part].split(","):
                i = int(it.split(":")[1].rstrip("*")) + off
                want[IDMAP[i]] = want.get(IDMAP[i], 0) + 1
        have = {i: g.r(BAG + i) + gear.get(i, 0) for i in range(0x41, 0xC7) if g.r(BAG + i) + gear.get(i, 0)}
        check(all(ok) and have == want and sum(gear.values()) == 9, f"original save: all gear is there, {sum(gear.values())} pieces still on")
        check([g.r(BAG + 0x16), g.r(BAG + 0x25), g.r(BAG + 1), g.r24(0x601C)] == [20, 3, 1, 12345], "original save: items and gold")
    # save at the inn, continue: the same data
    g.w16(CH(0) + 0xA, 5), g.w16(MP(1), 3)
    g.shop(51), g.step(150)
    g.press("a", 3, 120), g.press("a", 3, 200)
    check(g.r16(CH(0) + 0xA) == g.r16(CH(0) + 0xC) and all(g.r16(MP(c)) == g.r16(MP(c) + 2) for c in range(4)), "inn: HP and MP are full")
    a = bytes(g.wram[:0x400])
    h = Game(sav=battery(g))
    b = bytes(h.wram[:0x400])
    diff = [i for i in range(0x400) if a[i] != b[i] and i not in (0xF7, 0xF8, 0xF9, 0xFA, 0xFD, 0xFE, 0xFF)]   # (the time played, the old checksum)
    check(b[0xF0:0xF4] == b"FF1\4" and not diff, f"saved at the inn and continued: the same data (different: {diff[:8]})")

def house():
    g = world(classes="0,3,4,5", level=20, items="house:2", spells="all")
    for c in range(4):
        g.w16(MP(c), 1), g.w16(CH(c) + 0xA, 1)
    g.press("start"), g.step(60), g.press("a"), g.step(60), g.press("a"), g.step(60)
    g.press("a"), g.step(200)
    h = Game(sav=battery(g))
    m = [h.r16(MP(c)) for c in range(4)]
    check(m[1:] == [g.r16(MP(c) + 2) for c in (1, 2, 3)] and m[1] > 1, f"house: the MP are full in the saved game ({m})")

# ---------------------------------------------------------------- bag
def gil_text(g):
    s, a = "", g.sym["dlg_item"]
    while g.r(a):
        c = g.r(a)
        s += chr(48 + c - 0x80) if c < 0x8A else " " if c == 0xFF else chr(97 + c - 0xA4)
        a += 1
    return s

def chests():
    g = world(items="heal:20")
    S = g.sym
    C = open(os.path.join(ROOT, "src/gba/chests.bin"), "rb").read()
    old = PRG[0x3100:0x3200]
    t = [C[i] if C[256 + i] == 255 else 0x100 for i in range(256)]
    same = sum(old[i] < 0x6C and IDMAP[old[i]] == t[i] or old[i] >= 0x6C and t[i] == 0x100 for i in range(256))
    check(same >= 230, "chests: %d of 256 have what they had in the original, the rest what the GBA has" % same)
    ok = True
    for i in range(256):
        g.w(S["game_flags"] + i, 0)
        n = t[i]
        g0, b0 = g.r24(0x601C), g.r(BAG + n) if n < 0x100 else 0
        g.w(0x45, i), g.w(0x7D, 0)
        a, *_ = g.sub("OpenTreasureChest")
        if n < 0x100:
            good = g.r(BAG + n) == b0 + 1 and g.r24(0x601C) == g0
        else:
            good = g.r24(0x601C) == g0 + (C[i] | C[256 + i] << 8) and gil_text(g) == "%d gil" % (C[i] | C[256 + i] << 8)
        good &= a == 0xF0 and g.r(S["game_flags"] + i) & 4 and g.r(0x7D) == (1 if n < 0x16 else 2)
        if not good:
            check(False, f"chest {i:02X}: item {n:02X}, text {a:02X}, sound {g.r(0x7D)}")
        ok &= bool(good)
    check(ok, "all 256 chests give what is in them, gil with the right text")
    i = next(k for k in range(256) if 0x41 <= t[k] < 0xC7)
    g.w(BAG + t[i], 99), g.w(S["game_flags"] + i, 0), g.w(0x45, i)
    a, *_ = g.sub("OpenTreasureChest")
    check(a == 0xF1 and g.r(BAG + t[i]) == 99 and not g.r(S["game_flags"] + i) & 4, "a chest with a 100th piece stays closed")

def smith():
    g = world(items="adamant:1")
    S = g.sym
    n0 = g.r(BAG + 0x41 + 0x26)
    g.sub("Talk_Smith")
    check(g.r(BAG + 0x41 + 0x26) == n0 + 1 and g.r(BAG + 7) == 0, "the smith's Xcalbur goes to the bag")

def shops():
    g = world(classes="0,3,4,5", weapons="0:1,0:2,0:3,0:4,1:5,1:6,1:7,2:8,3:9*", gold=50000)
    bag = lambda: {i: g.r(BAG + i) for i in range(0x41, 0xC7) if g.r(BAG + i)}
    b0 = bag()
    g.shop(1), g.step(150)
    g.press("a", 3, 120), g.press("down", 3, 30), g.press("a", 3, 120), g.press("a", 3, 120)
    b1 = bag()
    check(b1[0x42] == b0.get(0x42, 0) + 1 and g.r24(0x601C) == 49996, "shop: a weapon goes to the bag")
    g.press("b", 3, 60), g.press("down", 3, 30), g.press("a", 3, 120)
    for _ in range(5):
        g.press("down", 3, 60)
    check(g.r(g.sym["u_page"]) == 1, "shop: the list to sell has pages")
    g.press("a", 3, 120), g.press("a", 3, 120)
    b2 = bag()
    gone = [i for i in b1 if b1[i] != b2.get(i, 0)]
    check(len(gone) == 1 and g.r24(0x601C) > 49996, f"shop: sold {gone}, {g.r24(0x601C)} G")
    # sell everything
    for _ in range(60):
        if not bag():
            break
        g.press("a", 3, 90), g.press("a", 3, 90)
    check(not bag(), f"shop: everything can be sold ({bag()})")
    g.step(200)
    g.press("b", 3, 100), g.press("b", 3, 200)
    check(alive(g), "shop: back on the map")

def magic_shop():
    g = world(classes="4,5,3,0", level=2, gold=60000)
    S = g.sym
    g.shop(22), g.step(150)                    # white magic, level 2
    g.press("a", 3, 120), g.press("a", 3, 120)
    check(g.r(0x6304) == 0 and g.r24(0x601C) == 60000, "magic shop: level 2 is too low for a level 2 spell")
    g.shot(OUT + "/magicshop.png")
    g.press("b", 3, 60), g.press("b", 3, 200)
    g.w(CH(0) + 0x26, 2)
    g.shop(22), g.step(200)
    g.press("a", 3, 120), g.press("a", 3, 120), g.press("a", 3, 120)
    check(g.r(0x6304) == 1 and g.r24(0x601C) < 60000, "magic shop: at level 3 it can be learnt")

def equip():
    """random play in the equip screen: nothing appears or disappears, and the numbers are right"""
    g = world()
    S = g.sym
    where = PRG.find(bytes(g.rom(0x10, S["ClassBit"] + i) for i in range(24)), 0x38000, 0x3C000)
    old = PRG.find(struct.pack("<5H", 0x0DE7, 0x028A, 0x0400, 0x02CB, 0x074D), 0x38000, 0x3C000)
    now = lambda i: g.rom(0x10, S["WeaponPermissions"] + 2 * i) | g.rom(0x10, S["WeaponPermissions"] + 2 * i + 1) << 8
    same = all(now(IDMAP[0x1C + i] - 0x41) == PRG[old + 2 * i] | PRG[old + 2 * i + 1] << 8 for i in range(80))
    check(where > 0 and old > 0 and same, "who can equip what: the tables of the original")
    for seed in range(6):
        random.seed(seed)
        g = world(classes=("0,1,2,3", "4,5,6,7", "8,9,10,11")[seed % 3], level=30)
        for i in range(0x41, 0xC7):
            g.w(BAG + i, random.randrange(3))
        n = lambda: [g.r(BAG + i) + sum(1 for c in range(4) for k in range(5) if g.r(CH(c) + (0x18 if k == 0 else 0x1B + k)) == ((i - (0x40 if k == 0 else 0x80)) & 0x7F | 0x80) and (k == 0) == (i < 0x81)) for i in range(0x41, 0xC7)]
        n0 = n()
        g.press("start"), g.step(60), g.press("down"), g.press("down"), g.press("a"), g.step(30), g.press("a"), g.step(150)
        worn = 0
        for _ in range(300):
            g.press(random.choice(["a", "a", "down", "up", "left", "right", "down", "b" if g.r(g.sym["eq_page"] if "eq_page" in g.sym else 0x3AF) != 0xFF else "down"]), 2, random.choice((45, 60)))
        g.step(120)
        for _ in range(6):
            g.press("b", 3, 60)
        ok = n() == n0
        for c in range(4):
            b = CH(c)
            s = [g.r(b + 0x20 + k) for k in range(5)]
            g.sub("U_Recalc", x=64 * c)
            ok &= s == [g.r(b + 0x20 + k) for k in range(5)]
            worn += sum(1 for k in range(8) if g.r(b + 0x18 + k))
        check(ok and alive(g), f"equip screen, 300 random buttons (seed {seed}): all pieces kept, {worn} worn, numbers right")

# ---------------------------------------------------------------- magic
def magic_menu():
    g = world(classes="4,3,5,0", level=20, spells="all")
    S = g.sym
    g.w16(CH(1) + 0xA, 10)
    cost = GBA("mpcost.bin")
    m0 = g.r16(MP(0))
    g.press("start"), g.step(60), g.press("down"), g.press("a"), g.step(20), g.press("a"), g.step(80)
    g.press("a"), g.step(90)                   # CURE
    g.press("right"), g.press("a"), g.step(120)
    check(g.r16(MP(0)) == m0 - cost[0], f"menu: CURE takes {cost[0]} MP")
    hp = g.r16(CH(1) + 0xA) - 10
    lo = 16 + g.r(CH(0) + 0x12)
    check(lo <= hp <= lo + g.r(CH(0) + 0x14) // 2 + 1, f"menu: CURE heals {hp} HP ({lo} + 0 to luck/2)")
    g.press("b"), g.step(100)
    m1 = g.r16(MP(0))
    # a dead target: CUR4 refuses
    g.w(CH(1) + 1, 1), g.w16(CH(1) + 0xA, 0)
    g.w(CH(0) + 0x26, 60), g.w16(MP(0), 500)
    g.w(0x6300 + 6 * 4, 1)
    g.press("up"), g.press("up"), g.step(10)
    g.press("a"), g.step(100), g.press("right"), g.step(10), g.press("a"), g.step(100)
    check(g.r16(CH(1) + 0xA) == 0 and g.r16(MP(0)) == 500, "menu: CUR4 does nothing for the dead, and costs nothing")
    g.press("b"), g.step(100), g.press("b"), g.step(60), g.press("b"), g.step(60)
    check(alive(g), "menu: back on the map")
    # who has all HP, is refused and costs nothing; Curaja leaves the poison; Healara for all, nobody for nothing; Full-Life
    def menu(spell, target, setup):
        g = world(classes="4,3,5,0", level=60, spells="all")
        for c in range(4):
            g.w16(MP(c), 500), g.w16(CH(c) + 0xC, 900), g.w16(CH(c) + 0xA, 900)
            g.w(CH(c) + 0x14, 90)
        setup(g)
        for k in range(32):                        # (the only spell)
            g.w(0x6300 + k, 0)
        g.w(0x6300 + spell // 8 * 4, spell % 8 + 1)
        g.press("start"), g.step(60), g.press("down"), g.press("a"), g.step(20), g.press("a"), g.step(80)
        g.press("a"), g.step(90)
        for _ in range(target):
            g.press("right"), g.step(10)
        g.press("a"), g.step(120)
        return g
    hurt = lambda *who: lambda g: [g.w16(CH(c) + 0xA, 100) for c in who]
    g = menu(0, 1, hurt(2))
    check(g.r16(MP(0)) == 500 and g.r16(CH(1) + 0xA) == 900, "menu: Cure for somebody with all HP: refused, no MP")
    g = menu(48, 1, lambda g: (hurt(1)(g), g.w(CH(1) + 1, 3)))
    check(g.r16(CH(1) + 0xA) == 900 and g.r(CH(1) + 1) == 3 and g.r16(MP(0)) < 500, "menu: Curaja gives all HP, the poison stays")
    g = menu(19, 0, hurt(0, 1, 2))
    got = [g.r16(CH(c) + 0xA) - 100 for c in range(3)]
    check(min(got) > 0 and len(set(got)) > 1 and g.r16(CH(3) + 0xA) == 900 and g.r16(MP(0)) < 500, "menu: Healara, to each another number of HP: %s" % got)
    g = menu(19, 0, lambda g: None)
    check(g.r16(MP(0)) == 500, "menu: Healara when nobody is hurt: refused, no MP")
    for n, want in ((32 + 1, 1), (56, 900)):
        g = menu(n, 1, lambda g: (g.w(CH(1) + 1, 1), g.w16(CH(1) + 0xA, 0)))
        check(g.r(CH(1) + 1) == 0 and g.r16(CH(1) + 0xA) == want and g.r16(MP(0)) < 500, "menu: back from death with spell %d: %d HP" % (n, g.r16(CH(1) + 0xA)))
    check(alive(g), "menu: still going")

def heal_potion():
    g = world(classes="0,3,4,5", level=20, items="heal:3")
    g.w16(CH(0) + 0xA, 10)
    g.press("start"), g.step(60), g.press("a"), g.step(60), g.press("a"), g.step(60), g.press("a"), g.step(100)
    check(g.r16(CH(0) + 0xA) == 60 and g.r(BAG + 0x16) == 2, f"menu: HEAL potion gives 50 HP ({g.r16(CH(0) + 0xA) - 10})")

def class_change():
    g = world(classes="0,1,2,5", level=20, spells="all", weapons="0:4*,3:2*")
    a0 = [g.r(CH(c) + 0x20) for c in range(4)]
    g.sub("DoClassChange")
    check([g.r(CH(c)) for c in range(4)] == [6, 7, 8, 11] and g.r16(MP(0) + 2) == 0, "class change: new classes, Knights start with 0 MP")
    vit = g.r(CH(2) + 0x13)
    check(g.r(CH(2) + 0x20) == g.r(CH(2) + 0x10) // 2 + vit, "class change: the Master's fists follow at once")
    g.battle(1), g.step(420)
    g.call("U_LevelUp", x=0)
    check(g.r16(MP(0) + 2) >= g.r(CH(0) + 0x12) // 4 + 1 - 1, f"class change: a Knight gains MP per level ({g.r16(MP(0) + 2)})")

# ---------------------------------------------------------------- battle
def field(**k):
    g = world(**k)
    g.battle(k.get("f", 1)), g.step(460)
    return g

def turn(g, name, **k):
    """run one battle routine to its end, pressing nothing"""
    g.call(name, cycles=60000000, **k)

def order(g, c, cmd, effect=0xFF, target=0):
    S = g.sym
    g.w(S["btl_charcmdbuf"] + 4 * c, cmd), g.w(S["btl_charcmdbuf"] + 4 * c + 1, effect), g.w(S["btl_charcmdbuf"] + 4 * c + 2, target)
    if cmd == 0x40:
        g.w(S["btl_charcmdconsumetype"] + c, 1), g.w(S["btl_charcmdconsumeid"] + c, effect)
    turn(g, "Battle_DoPlayerTurn", a=0x80 | c)

def fixes():
    base = world(classes="5,4,0,2", level=30, spells="all", weapons="2:20*", items="heal:9,pure:9")
    base.w(base.sym["respondrate"], 7)
    base.battle(0x0B), base.step(460)
    S = base.sym
    ib = lambda g, c, k: g.r(S["btl_chstats"] + 0x12 * c + k)
    en = lambda g, i, k: S["btl_enemystats"] + 20 * i + k
    N = lambda n: n
    new = lambda: Game.clone(base)
    g = new(); a = ib(g, 2, 9); order(g, 0, 0x40, 0x0E, 0x82)
    check(ib(g, 2, 9) == a and added(g, 11) == dict(acc=0, atk=14, eva=0), f"TMPR: attack {a} + {added(g, 11)['atk']}")
    g = new(); a, h = ib(g, 0, 9), ib(g, 0, 5); order(g, 0, 0x40, 0x36, 0x80)
    check((ib(g, 0, 9), ib(g, 0, 5)) == (a, h) and added(g, 9) == dict(acc=10, atk=16, eva=0), f"SABR: attack and accuracy {a}, {h} + {added(g, 9)}")
    g = new(); order(g, 0, 0x40, 0x17, 0xFF)
    check(all(added(g, i)["eva"] == -20 for i in range(9) if base.r(S["btl_enemyIDs"] + i) != 255), f"LOK2: evade {added(g, 0)['eva']}")
    g = new(); g.dice([0] * 50); order(g, 0, 0x40, 0x06, 1)
    check(added(g, 1)["eva"] == -20 and added(g, 0)["eva"] == 0, "LOCK: evade down")
    g = new()
    for i in range(9):
        g.w(S["u_enres"] + i, 0xFF)
    g.dice([0] * 50); order(g, 0, 0x40, 0x3B, 1)
    check(g.r(S["u_enres"] + 1) == 0 and g.r(S["u_enres"]) == 0xFF, "XFER: the resistance of an enemy is gone")
    g.dice([0] * 50); g.w16(en(g, 1, 2), 900); order(g, 0, 0x40, 0x04, 1)
    d1 = 900 - g.r16(en(g, 1, 2))
    g = new(); g.w(S["u_enres"] + 1, 0xFF); g.dice([0] * 50); g.w16(en(g, 1, 2), 900); order(g, 0, 0x40, 0x04, 1)
    d2 = 900 - g.r16(en(g, 1, 2))
    check(d1 > 1.5 * d2 > 0, f"XFER: FIRE does {d1} after it, {d2} before")
    # defeated targets
    g = new()
    for i in range(1, 9):
        g.w(S["btl_enemyIDs"] + i, 255)
    g.w16(en(g, 0, 2), 5000)
    order(g, 2, 0x04, 0, 5)
    check(g.r16(en(g, 0, 2)) < 5000, "FIGHT at a defeated enemy hits a living one")
    h = g.r16(en(g, 0, 2)); order(g, 0, 0x40, 0x04, 5)
    check(g.r16(en(g, 0, 2)) < h, "FIRE at a defeated enemy hits a living one")
    # weapon element: the Flame sword (fire; regenerative, undead) on a weak enemy
    g = new(); g.stop("U_PhysHits")
    seen = []
    for weak in (0, 0x10):
        g = new()
        ptr = g.r16(en(g, 0, 0)); g.prg[0x0C * 0x4000 + (ptr + 0x12 & 0x3FFF)] = weak
        g.trap("U_PhysHits"); order(g, 2, 0x04, 0, 0)
        seen.append((g.r16(S["u_atk"]), g.r16(S["u_hit"])))
    check(seen[1][0] == seen[0][0] + 4 and seen[1][1] == seen[0][1] + 40, f"weapons use their element: attack, chance {seen}")
    # the party is no monster category: HARM of an enemy does nothing to a Master or a wizard
    g = new(); g.w(CH(3), 8), g.w(CH(0), 11)
    hp = [g.r16(CH(c) + 0xA) for c in range(4)]
    g.w(S["btl_attacker"], 0), g.w(S["btl_attacker_alt"], 0), g.w16(0x9A, en(g, 0, 0))
    turn(g, "Enemy_DoMagicEffect", a=0x01)
    check([g.r16(CH(c) + 0xA) for c in range(4)] == hp, "HARM does nothing to the party")
    # an enemy's spell for its whole side includes the caster
    g = new(); g.w(S["btl_attacker"], 0), g.w(S["btl_attacker_alt"], 0), g.w16(0x9A, en(g, 0, 0))
    d = [g.r(en(g, i, 4)) for i in range(2)]
    turn(g, "Enemy_DoMagicEffect", a=0x2A)
    check([g.r(en(g, i, 4)) for i in range(2)] == [d[0] + 12, d[1] + 12], "FOG2 of an enemy: its caster too")
    # sleeping enemies
    n = 0
    for k in range(60):
        g = new() if not k else g
        g.w(en(g, 0, 6), 0x20); g.w(S["btl_rngstate"], k * 4 & 255)
        turn(g, "Battle_DoEnemyTurn", a=0)
        n += g.r(en(g, 0, 6)) & 0x20 == 0
    hpmax = g.rom(0x0C, g.r16(en(g, 0, 0)) + 4)
    check(n == 0, f"a sleeping enemy sleeps through its turn: it woke up there in {n} of 60 (the roll is at the end of the round, test/t_audit.py sleep)")
    # the last enemy is confused and kills itself: the battle ends
    g = new()
    for i in range(1, 9):
        g.w(S["btl_enemyIDs"] + i, 255)
    g.w16(en(g, 0, 2), 1), g.w(en(g, 0, 6), 0x80), g.w(S["btl_rngstate"], 7)
    for k in range(30):
        turn(g, "Battle_DoEnemyTurn", a=0)
        if g.r(S["btl_defender_ailments"]) & 1:    # (it is taken away by the end of the turn: test/t_magic.py confused)
            break
        g.w(en(g, 0, 6), 0x80)
    check(g.r(S["battle_defender_index"]) == 0 and g.r(S["btl_defender_ailments"]) & 1 and g.r(S["battle_defenderisplayer"]) == 0, "a confused enemy that beats itself is reported, so the battle can end")
    # running (Dawn of Souls): a roll below intelligence + agility + luck against one below the average of the monsters
    runno = GBA("runno.bin")
    ids = [base.r(S["btl_enemyIDs"] + i) for i in range(9)]
    ids = [e for e in ids if e != 255]
    avg = max(1, sum(runno[e] for e in ids) // len(ids))
    for smart, luck in ((1, 5), (8, 15), (30, 40), (99, 99)):
        n = 0
        for k in range(100):
            g = new() if not k else g
            g.w(CH(2) + 0x11, smart), g.w(CH(2) + 0x12, smart), g.w(CH(2) + 0x14, luck), g.w(S["btl_result"], 0), g.w(S["btl_rngstate"], k * 5 & 255), g.w(S["btlform_enplt"], 0), g.w(S["btl_strikingfirst"], 0)
            sp = g.sp
            r = L.nes_call(g.h, S["Battle_PlayerTryRun"], 2, 0, 0, 0, 40000000) if L.nes_bankset(g.h, 0x0C) is None else 0
            n += g.r(S["btl_result"]) == 3
            g.sp = sp
        ours = 2 * smart + luck
        want = 100 * sum(a > b for a in range(ours) for b in range(avg)) / (ours * avg)
        check(abs(n - want) < 16, f"run: {ours} against {avg}: {n}% (expected {want:.0f}%)")
    # Black Belts: the defense of an empty body does not depend on the weapon
    b = CH(3)
    g = new(); g.call("U_Recalc", x=0xC0); d = g.r(b + 0x22); g.w(b + 0x18, 0x81); g.call("U_Recalc", x=0xC0)
    check(g.r(b + 0x22) == d > 0, "Black Belt: the same defense with and without a weapon")
    # silence stops spells, not potions
    g = new(); g.w(CH(1) + 1, 0x40), g.w16(CH(1) + 0xA, 10); order(g, 1, 0x08, 0x40, 0x81)
    check(g.r16(CH(1) + 0xA) == 60, f"a silenced character can drink: {g.r16(CH(1) + 0xA)} HP")

def revive():
    g = field(classes="4,0,3,5", level=60 % 50 + 40, spells="all")
    S = g.sym
    g.w(S["respondrate"], 7)
    g.w(CH(1) + 1, 1), g.w16(CH(1) + 0xA, 0), g.w16(MP(0), 500)
    order(g, 0, 0x40, 0x21, 0x81)
    check((g.r(CH(1) + 1), g.r16(CH(1) + 0xA)) == (0, 1), "LIFE in battle: back with 1 HP")
    g.w(CH(1) + 1, 1), g.w16(CH(1) + 0xA, 0)
    order(g, 0, 0x40, 0x38, 0x81)
    check((g.r(CH(1) + 1), g.r16(CH(1) + 0xA)) == (0, g.r16(CH(1) + 0xC)), "LIF2 in battle: back with all HP")
    g.w(CH(1) + 1, 2)
    order(g, 0, 0x40, 0x28, 0x81)
    check(g.r(CH(1) + 1) == 0, "SOFT in battle")
    g.w(CH(1) + 1, 1), g.w16(CH(1) + 0xA, 0)
    order(g, 0, 0x40, 0x30, 0x81)
    check((g.r(CH(1) + 1), g.r16(CH(1) + 0xA)) == (1, 0), "CUR4 does nothing for the dead")

def rounds():
    g = field(classes="4,0,3,5", level=30)
    S = g.sym
    mx = [g.r16(CH(c) + 0xC) for c in range(4)]
    g.w(CH(0) + 1, 4), g.w(CH(1) + 1, 4), g.w16(CH(1) + 0xA, 3), g.w(CH(2) + 1, 2)
    h = [g.r16(CH(c) + 0xA) for c in range(4)]
    for c in range(4):
        g.sub("ApplyPoisonToPlayer", a=c)
    n = [g.r16(CH(c) + 0xA) for c in range(4)]
    check(n == [h[0] - mx[0] // 20, 0, h[2], h[3]] and g.r(CH(1) + 1) == 1, f"poison takes 1/20 of the HP ({h} -> {n}), and can kill")
    # regeneration
    troll = next(i for i in range(128) if g.rom(0x0C, S["data_EnemyStats"] + 20 * i + 0x10) & 0x80)
    ptr = S["data_EnemyStats"] + 20 * troll
    hp = g.rom(0x0C, ptr + 4) | g.rom(0x0C, ptr + 5) << 8
    e = S["btl_enemystats"] + 20 * 7
    for start in (1, hp - 1):
        g.w(S["btl_enemyIDs"] + 7, troll), g.w16(e, ptr), g.w16(e + 2, start)
        g.sub("ApplyRegenToAllEnemies")
        check(g.r16(e + 2) == min(hp, start + hp // 20), f"regeneration: enemy {troll} with {hp} HP: {start} -> {g.r16(e + 2)}")

def colours():
    """the third group of a mixed formation has the palette the data give it"""
    g = field(level=10)
    S = g.sym
    forms = PRG[0x2C400:]
    bad = n = 0
    for f in range(128):
        d = forms[16 * f:16 * f + 16]
        if d[0] >> 4 != 2:
            continue
        for q in range(4):
            if d[6 + q] == 0:
                continue
            n += 1
    # run the generator for all mixed formations
    for f in range(128):
        d = forms[16 * f:16 * f + 16]
        if d[0] >> 4 != 2 or not d[8]:
            continue
        for i in range(16):
            g.w(S["btl_formdata"] + i, d[i])
        for i in range(9):
            g.w(S["btl_enemyIDs"] + i, 255)
        g.ram[0] = 0
        g.stop("DrawFormation_NonFiend")
        L.nes_bankset(g.h, 0x0B)
        s = Game.clone(g)
        s.pc = S["PrepareEnemyFormation_Mix"]
        s.ram[S["prg_bank"]] = 0x0B
        L.nes_stop(s.h, S["DrawFormation_NonFiend"], 0x0B)
        L.nes_run(s.h, 200000)
        for i in range(9):
            if s.r(S["btl_enemyIDs"] + i) == d[4] and d[4] not in (d[2], d[3], d[5]):
                bad += s.r(S["btl_enemygfxplt"] + i) & 1 != d[0xD] >> 5 & 1
    check(bad == 0, f"mixed formations: {bad} monsters of the third group with a wrong palette")

def party_order():
    g = field(classes="0,1,2,3", level=10)
    S = g.sym
    ok = True
    for t in range(256):
        ail = [(t >> 2 * c) & 3 for c in range(4)]
        for c in range(4):
            g.w(CH(c) + 1, ail[c]), g.w(CH(c), c), g.w(MP(c), c)
        g.sub("ReSortPartyByAilment")
        w = {0: 0, 3: 1, 2: 2, 1: 3}
        want = sorted(range(4), key=lambda c: (w[ail[c]], c))
        ok &= [g.r(CH(c)) for c in range(4)] == want == [g.r(MP(c)) for c in range(4)]
    check(ok, "party order after a battle: all 256 combinations of ailments sorted")

def flee():
    g = field(classes="0,1,2,3", level=10)
    S = g.sym
    e = S["btl_enemystats"]
    for lv, mor in ((10, 80), (50, 100), (99, 255), (99, 120)):
        n = 0
        for k in range(100):
            s = Game.clone(g)
            s.w(CH(0) + 0x26, lv - 1), s.w(e + 9, mor), s.w(e + 6, 0), s.w(S["btl_rngstate"], k * 5 & 255), s.w(S["respondrate"], 7)
            L.nes_bankset(s.h, 0x0C)
            s.ram[S["prg_bank"]] = 0x0C
            s.trap("Enemy_DoAi")
            L.nes_call(s.h, S["Battle_DoEnemyTurn"], 0, 0, 0, 0, 8000)
            n += not s.hits()
        want = 100 if mor < lv else sum(mor - lv + r < 80 for r in range(50)) * 2
        check(abs(n - want) <= 8, f"enemy flees: party level {lv}, morale {mor}: {n}% (expected {want}%)")

parts = [new_game, growth, many_levels, saves, house, chests, smith, shops, magic_shop, equip, magic_menu, heal_potion, class_change, fixes, revive, rounds, colours, party_order, flee]
only = [a for a in ARGS if a != "-v"]
for p in parts:
    if not only or p.__name__ in only:
        p()
done()
