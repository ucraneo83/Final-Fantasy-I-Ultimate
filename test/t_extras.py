"""Three save files, key items, forgetting a spell, automatic names, the bestiary and
who acts first.   python3 test/t_extras.py [part ...] [-v]
"""
import random
from common import *

BAG = 0x6020
CH = lambda c: 0x6100 + 64 * c
PARTS = [a for a in ARGS if a[0] != "-"]
SIZE, KEPT = 667, 643


def tap(g, *keys):
    for k in keys:
        g.wait(k) if isinstance(k, int) else (g.press(k), g.wait(12))


def battery(g):
    b = bytearray(b"\xFF" * 0x2000)
    b[0x400:0xBD3] = g.wram[0x400:0xBD3]
    return b


def boot(sav):
    """to the title screen"""
    g = Nes(os.path.join(ROOT, "rom/Final Fantasy - Ultimate.nes"), bytes(sav))
    g.step(150)
    if g.r(SY["cur_file"]) == 0:
        pass
    g.press("start"), g.step(100)
    return g


def load(sav, n):
    """file n (0-2) from the title screen, like a player"""
    g = Game(sav=False)
    h = Game.__new__(Game)
    h.__dict__.update({k: v for k, v in g.__dict__.items() if k not in ("h",)}) if False else None
    g = Game(sav=bytes(sav)) if n == 0 else None
    if g is None:
        class Other(Game):
            def go_on(s):
                s.step(120), s.press("start"), s.step(60), s.press("start"), s.step(60)
                for _ in range(n):
                    s.press("down"), s.step(12)
                s.press("a"), s.step(200)
        g = Other(sav=bytes(sav))
    return g


SY = Game(sav=False).sym


from dlgtool import tilemap
D = tilemap()
NAMES = {l[:3]: l[4:].rstrip("\n") for l in open(os.path.join(ROOT, "src/gba/names_plain.txt"))}


def row(g, y, nt=0):
    return bytes(g.nt[nt + 32 * y:nt + 32 * y + 32])


def screen(g):
    return [row(g, y) for y in range(30)]


def find(g, name):
    t = bytes(D.tiles(name))
    return [(y, r.index(t)) for y, r in enumerate(screen(g)) if t in r]


def files():
    random.seed(4)
    games = []
    g = Game(classes="0,3,4,5", level=10, gold=111, spells="all")
    sav = battery(g)
    check(bytes(sav[0x400:0x402]) == bytes([0x9E, 0x84]), "a save of the original game became file 1")
    for n in range(3):
        g = Game(classes=("0,3,4,5", "1,2,8,9", "6,7,10,11")[n], level=10 + 15 * n, gold=1000 * (n + 1), spells="all")
        g.wram[0x400:0xBD3] = sav[0x400:0xBD3]
        for i in range(0x20, 0xE7):
            g.w(0x6000 + i, random.randrange(100))
        for i in range(256):
            g.w(0x6200 + i, random.randrange(8))
        for i in range(25):
            g.w(SY["bestiary"] + i, random.randrange(256))
        if n == 2:
            g.warp(13), g.wait(200)
        now = bytes(g.wram[:0x400]), bytes(g.wram[SY["bestiary"] - 0x6000:][:25])
        tap(g, "start", 60, "up", "a", 100)
        for _ in range(n):
            tap(g, "down")
        if n:
            tap(g, "a", 60)
        else:
            tap(g, "a", 60)
        tap(g, "a", 60, "b", 60)
        check(g.r(SY["cur_file"]) == n + 1 and g.badvram[0] == 0, "saved to file %d" % (n + 1))
        games.append(now)
        sav = battery(g)
    for n in range(3):
        g = load(sav, n)
        a, b = games[n][0], bytes(g.wram[:0x400])
        skip = set(range(0xF5, 0x100)) | set(range(0xE7, 0xF0)) | set(range(0x10, 0x15)) | set(range(0x325, 0x33F)) | set(range(0x364, 0x378))     # (the place in a map)
        d = [hex(i) for i in range(0x400) if a[i] != b[i] and i not in skip]
        check(not d and games[n][1] == bytes(g.wram[SY["bestiary"] - 0x6000:][:25]) and g.r(SY["cur_file"]) == n + 1, "file %d comes back whole: %s" % (n + 1, d[:8]))
        check((g.r(SY["mapflags"]) & 1) == (n == 2), "file %d: the right place" % (n + 1))
    # a damaged file is empty; the others are still there
    bad = bytearray(sav)
    bad[0x400 + SIZE + 300] ^= 4
    g = load(bad, 1)
    check(g.r(SY["cur_file"]) not in (1, 2, 3), "a damaged file can't be loaded")
    g = load(bad, 2)
    check(g.r(SY["cur_file"]) == 3, "but the one after it can")
    # overwriting asks first
    g = load(sav, 0)
    g.w(0x601C, 77), g.w(0x601D, 0)
    tap(g, "start", 60, "up", "a", 100, "down", "a", 60)
    check(bytes(g.wram[0x400:0xBD3]) == bytes(sav[0x400:0xBD3]), "another file: nothing is written before the answer")
    tap(g, "b", 60, "b", 100, "b", 100)
    check(bytes(g.wram[0x400:0xBD3]) == bytes(sav[0x400:0xBD3]) and g.r(SY["cur_file"]) == 1, "B: nothing happens")
    tap(g, "start", 60, "up", "a", 100, "down", "a", 60, "a", 60)
    check(bytes(D.tiles("77 G")) in bytes(screen(g)[14]), "and the box shows what was just saved")
    tap(g, "a", 60, "b", 60)
    check(g.r(SY["cur_file"]) == 2 and bytes(g.wram[0x400:0x400 + SIZE]) == bytes(sav[0x400:0x400 + SIZE]) and g.r24(0x6400 + SIZE + 4 + 0x1C) % 65536 == 77, "A: only that file is replaced")
    # the inn saves to the file in use
    g = load(sav, 2)
    g.w(SY["tileprop"], SY["TP_TELE_EXIT"]), g.wait(300)
    old = bytes(g.wram[0x400:0xBD3])
    g.w(0x601C, 200), g.w(0x601D, 0), g.w(0x601E, 0)
    g.shop(51), g.wait(150), tap(g, "a", 90, "a", 200)
    new = bytes(g.wram[0x400:0xBD3])
    check(new[:2 * SIZE] == old[:2 * SIZE] and new[2 * SIZE:] != old[2 * SIZE:], "the inn saves to the file in use")
    # a new game with three full files: the inn does not take one of them
    g = load(sav, 0)
    g.w(SY["cur_file"], 0)
    g.shop(51), g.wait(150), tap(g, "a", 90, "a", 200)
    check(bytes(g.wram[0x400:0xBD3]) == bytes(sav[0x400:0xBD3]), "a new game and no empty file: the inn does not overwrite one")
    for n in (1, 2):
        s = bytearray(sav)
        s[0x400 + n * SIZE] = 0
        g = load(s, 0)
        g.w(SY["cur_file"], 0)
        g.shop(51), g.wait(150), tap(g, "a", 90, "a", 200)
        check(g.r(SY["cur_file"]) == n + 1, "a new game: the inn takes the empty file %d" % (n + 1))
    # nothing to load: the cursor is on New Game
    g = Nes(os.path.join(ROOT, "rom/Final Fantasy - Ultimate.nes"), bytes(0x2000))
    g.step(200), g.press("start"), g.step(80)
    check(g.r(SY["cursor"]) == 1, "no file: the cursor is on New Game")


def inn():
    """through the door of the inn in Cornelia, like a player"""
    g = Game(classes="0,3,4,5", level=10, gold=1000)
    g.warp(1), g.wait(200)
    town = g.r(SY["cur_map"])
    M = [g.r(0x7000 + k) for k in range(4096)]
    prop = lambda k: (g.r(SY["tileset_prop"] + 2 * k), g.r(SY["tileset_prop"] + 2 * k + 1))
    doors = [(k % 64, k // 64) for k, m in enumerate(M) if prop(m & 0x7F)[0] == 3 and 51 <= prop(m & 0x7F)[1] <= 60]
    check(len(doors) >= 1, "an inn in map %d: %s" % (town, doors))
    x, y = doors[0]
    g.w(SY["sm_scroll_x"], (x - 7) & 63), g.w(SY["sm_scroll_y"], (y - 7 + 1) & 63)
    g.w(SY["sm_player_x"], x), g.w(SY["sm_player_y"], (y + 1) & 63)
    tap(g, "start", 80, "b", 120)                       # (the menu: the map is drawn again there)
    g.press("up", hold=8), g.wait(200)
    s = screen(g)
    check(any(bytes(D.tiles("Inn")) in bytes(r) for r in s), "in the inn")
    tap(g, "a", 90)
    check(bytes(D.tiles("30 gil")) in b"".join(bytes(r) for r in screen(g)), "30 gil, in one line")
    tap(g, "a", 200)
    check(g.r24(0x601C) == 970, "the inn takes 30 gil")
    tap(g, "a", 60, "b", 200)
    h = Game(sav=bytes(battery(g)))
    h.wait(100)
    out = lambda q: (q.r(SY["ow_scroll_x"]), q.r(SY["ow_scroll_y"]))
    check(h.r(SY["mapflags"]) & 1 == 0 and out(h) == out(g) and h.r24(0x601C) == 970, "loaded: outside of the town, as in the original: %s" % (out(h),))
    h.press("down", hold=12), h.wait(60)
    check(out(h) != out(g) and h.badvram[0] == 0, "and one can walk")
    # Save in the menu, at the same door: the exact place
    at = lambda q: (q.r(SY["mapflags"]) & 1, q.r(SY["cur_map"]), q.r(SY["sm_scroll_x"]), q.r(SY["sm_scroll_y"]))
    tap(g, "start", 80, "up", "a", 100, "a", 60, "a", 60, "b", 120)
    h = Game(sav=bytes(battery(g)))
    h.wait(100)
    check(at(h) == at(g) and at(h)[:2] == (1, town), "Save in the menu: the same place in the town: %s" % (at(h),))


def keyitems():
    g = Game(items="lute:1,crown:1,heal:5")
    tap(g, "start", 60, "a", 90)
    l = lambda: [g.r(SY["u_list"] + k) for k in range(g.r(SY["cursor_max"]))]
    check(l() == [0x16], "the items")
    tap(g, "select", 90)
    check(l() == [1, 2], "SELECT: the key items")
    check(any(bytes(D.tiles("instrument")) in bytes(r) for r in screen(g)), "and what the Lute is")
    tap(g, "select", 90)
    check(l() == [0x16], "SELECT: the items again")
    g.w(BAG + 0x16, 0)
    tap(g, "b", 60, "a", 90)
    check(l() == [1, 2] and g.badvram[0] == 0, "no items: the key items are shown at once")


def forget():
    g = Game(classes="5,3,4,0", level=50, spells="all")
    sp = lambda: [g.r(0x6300 + k) for k in range(32)]
    old = sp()
    tap(g, "start", 60, "down", "a", "a", 90, "right", 20, "select", 60, "b", 60)
    check(sp() == old, "forget: B keeps it")
    tap(g, "select", 60, "a", 90)
    check(sp() == [old[0], old[2], 0] + old[3:], "forget: gone, and the next one moves up")
    tap(g, "down", "down", "right", "select", 60, "a", 90)
    g.wait(30)
    now = sp()
    check(sum(1 for x in now if x) == sum(1 for x in old if x) - 2 and g.badvram[0] == 0, "forget: another one")


def names():
    ok = set(open(os.path.join(ROOT, "src/gba/autonames.bin"), "rb").read()[4 * k:4 * k + 4] for k in range(25))
    none, seen = b"\xFF" * 4, set()
    for t in range(4):
        g = Game(sav=False)
        n = lambda: [bytes(g.r(SY["ptygen"] + 16 * c + 2 + k) for k in range(4)) for c in range(4)]
        g.step(300 + 7 * t), g.press("start"), g.step(100)
        tap(g, "a", 150)
        at, cls = lambda: g.r(SY["char_index"]) >> 4, lambda: [g.r(SY["ptygen"] + 16 * c) for c in range(4)]
        check(n() == [none] * 4 and at() == 0, "no names before SELECT")
        for k, to in (("right", 1), ("down", 3), ("left", 2), ("up", 0), ("left", 1), ("up", 3), ("right", 2), ("down", 0)):
            old = cls()
            tap(g, k, 13)
            check(at() == to and cls() == old and n() == [none] * 4, "the D-pad goes to every character and changes nothing (%s)" % k)
        g.hold("right"), g.step(90), g.hold(""), g.step(5)
        check(at() == 1, "held: one step only")
        tap(g, "left", 13)
        for c, k in ((0, "right"), (1, "down"), (3, "left"), (2, "up")):
            check(at() == c, "at character %d" % c)
            old = cls()
            for i in range(1, 8 + t):
                tap(g, "b", 11 + t)
                check(cls() == [(v + i * (q == c)) % 6 for q, v in enumerate(old)] and at() == c, "B: the next class, of this one only")
            for _ in range(1 + (c + t) % 3 if c != t else 0):       # (one stays without a name)
                a = n()
                tap(g, 13 * t + 1, "select", 40)
                b = n()
                check(b[c] in ok and b[c] not in a and [b[k] for k in range(4) if k != c] == [a[k] for k in range(4) if k != c], "SELECT: only this character, a new name each time")
                g.wait(90)
                check(n() == b and at() == c, "and one press, one name")
            tap(g, k, 13)
        old, was = n(), cls()
        tap(g, "right", 13, "a", 60, "a", "right", "a", "a", "a", "a", 60)          # A: write one: "ABBB"
        new = n()
        check(at() == 1 and new[1] == bytes((0x8A, 0x8B, 0x8B, 0x8B)) and [new[k] for k in (0, 2, 3)] == [old[k] for k in (0, 2, 3)] and cls() == was,
              "A: a name for this one, and the cursor stays: %s" % new[1].hex())
        tap(g, "start", 60)
        b = n()
        check(at() == 1 and none not in b and len(set(b)) == 4 and (b[t] in ok or t == 1) and [b[k] for k in range(4) if k not in (1, t)] == [new[k] for k in range(4) if k not in (1, t)],
              "START: who has no name gets one")
        tap(g, "right", 20, "b", 60)
        check(at() == 1 and n() == b, "B: back to the choice, nothing is lost")
        tap(g, "b", 30, "start", 60)
        was[1] = (was[1] + 1) % 6
        check(cls() == was, "and the class can still be changed")
        seen |= set(b)
        tap(g, "a", 400)
        check([g.r(CH(c)) for c in range(4)] == was, "the game starts with these classes")
        check([bytes(g.r(CH(c) + 2 + k) for k in range(4)) for c in range(4)] == b and g.r(SY["cur_file"]) == 0 and g.r24(0x601C) == 500, "the game starts with them")
        check(g.badvram[0] == 0, "names: no writes to the screen at a wrong time")
    check(len(seen) > 8, "different ones each time (%d)" % len(seen))
    # it always ends: a framecounter of 255 once went round for ever
    g = Game(sav=False)
    g.step(300), g.press("start"), g.step(100), tap(g, "a", 150)
    ends = True
    for st in range(0, 256, 5):
        for fc in (127, 255):
            g.w(SY["btl_rngstate"], st), g.w(SY["framecounter"], fc), g.w(SY["char_index"], 16 * (st & 3))
            a = n()
            g.sub("U_AutoName")
            ends &= n()[st & 3] in ok and n()[st & 3] not in a
    check(ends, "it always finds a name that nobody has")


def beasts():
    g = Game(level=50, classes="0,0,0,0", weapons="0:39*,1:39*,2:39*,3:39*")
    check(not any(g.r(SY["bestiary"] + k) for k in range(25)), "bestiary: empty at first")
    g.battle(0)
    g.trap("U_Drops")
    ids = set()
    for i in range(9000):
        g.hold("a" if i % 12 < 4 else ""), g.step()
        if g.hits():
            ids = {g.r(SY["bt_ids"] + k) for k in range(9) if g.r(SY["bt_ids"] + k) != 0xFF and any(g.r(SY["btl_enemystats"] + 20 * k + 13 + j) for j in range(4))}
        if ids and g.bank not in (0x0B, 0x0C, 0x10):
            break
    g.hold(""), g.step(200)
    got = {8 * k + b for k in range(25) for b in range(8) if g.r(SY["bestiary"] + k) >> b & 1}
    check(got == ids and ids, "bestiary: the defeated ones: %s" % got)
    # every page and every monster can be drawn
    beast = open(os.path.join(ROOT, "src/gba/soc_beast.bin"), "rb").read()
    shown = list(range(128)) + [128 + k for k in range(len(beast) // 4) if beast[4 * k] != 0xFF]    # (the others cannot be met yet)
    for m in shown:
        g.w(SY["bestiary"] + m // 8, g.r(SY["bestiary"] + m // 8) | 1 << m % 8)
    tap(g, "start", 60, "down", "down", "down", "down", "down", "a", 60, "up", "a", 90, "a", 60)
    seen, frame, wrong = set(), [], []
    gba = open(os.path.expanduser("~/ff1-roms/ff12dos.gba"), "rb").read()
    number = lambda l, x: int("".join(str(t - 0x80) for t in l[x:x + 5] if 0x80 <= t < 0x8A) or -1)
    WHERE = dict(HP=(7, 23), EXP=(9, 23), gil=(11, 23), attack=(16, 10), accuracy=(16, 25), defense=(17, 10), evasion=(17, 25), hits=(18, 10), magic_defense=(18, 25), agility=(19, 10), intellect=(19, 25))
    for _ in range(195):
        m = g.r(SY["bs_cur"])
        if m not in shown:
            g.press("right"), g.wait(24)
            continue
        seen.add(m)
        s = screen(g)
        name = NAMES["M%02X" % m]
        words = [name] if m < 128 else name.split(" ")          # (long ones in two lines)
        right = [s[y][30] for y in range(2, 14)] + [s[y][30] for y in range(16, 28)]
        if len(set(right)) != 1 or not all(any(bytes(D.tiles(w)) in bytes(l) for l in s[3:8]) for w in words):
            frame.append(name)
        e = 0x223F4C + 32 * m                               # (its numbers on the GBA)
        r, two = gba[e:e + 32], lambda o: gba[e + o] | gba[e + o + 1] << 8
        there = dict(HP=two(4), EXP=two(0), gil=two(2), attack=r[12], accuracy=r[11], defense=r[9], evasion=r[8], hits=r[10], magic_defense=r[20], agility=r[13], intellect=r[14])
        here = {k: number(s[y], x) for k, (y, x) in WHERE.items()}
        if here != there:
            wrong.append((name, {k: (here[k], there[k]) for k in here if here[k] != there[k]}))
        g.press("right"), g.wait(24)
    check(not wrong, "bestiary: eleven numbers of each monster on its page are the GBA's: %d pages wrong %s" % (len(wrong), wrong[:3]))
    check(not frame, "bestiary: every name in its box, no hole in the frame: %s" % frame[:5])
    check(seen == set(shown) and len(shown) >= 180 and g.badvram[0] == 0, "bestiary: all %d pictures" % len(shown))
    tap(g, "b", 60, "b", 60, "b", 90, "b", 200)
    check(g.r(SY["mapflags"]) & 1 == 0 and g.badvram[0] == 0, "and back on the map")


def order():
    """over many rounds: the faster ones first"""
    g = Game(level=20, classes="0,3,4,5")
    g.battle(1), g.step(400)
    first = {}
    for c, a in enumerate((99, 60, 20, 1)):
        g.w(CH(c) + 0x11, a), g.w(CH(c) + 0x31, 0)
    for k in range(9):
        g.w(SY["btl_enemyIDs"] + k, 0xFF)
    R, pos = random.Random(2), [0] * 4
    for _ in range(300):
        g.dice([R.randrange(65536) for _ in range(13)])
        g.sub("U_TurnOrder")
        o = [g.r(SY["btl_turnorder"] + k) for k in range(13)]
        if sorted(o) != list(range(9)) + [0x80, 0x81, 0x82, 0x83]:
            check(False, "everybody has one turn: %s" % o)
        for c in range(4):
            pos[c] += o.index(0x80 + c)
    g.dice(None)
    check(pos[0] < pos[1] < pos[2] < pos[3], "agility 99, 60, 20, 1: average places %s" % [round(p / 300, 1) for p in pos])


def stale():
    """found by the audit of build 14: texts wiped, a SELECT that acts later, what stays on the screen"""
    S = SY
    # the faerie's text stays until a button
    g = Game(level=10, items="heal:3")
    g.w(S["item_bottle"], 1)
    tap(g, "start", 60, "a", 60, "select", 60)
    k = [g.r(S["u_list"] + i) for i in range(16)].index(S["item_bottle"] - S["items"])
    tap(g, *["down"] * k, "a", 30)
    box = lambda h: bytes(h.nt[32 * 23:32 * 28])
    a = box(g)
    g.wait(200)
    check(g.r(S["item_bottle"]) == 0 and box(g) == a and set(a) - {0xFF, 0xFA, 0xFB, 0xFC, 0xFD, 0xFE, 0xF7, 0xF8, 0xF9, 0}, "the faerie's text stays on the screen")
    tap(g, "a", 90)
    check(box(g) != a and S["item_bottle"] - S["items"] not in [g.r(S["u_list"] + i) for i in range(g.r(S["cursor_max"]))] and g.badvram[0] == 0, "and after a button the list is there without the bottle")
    # SELECT pressed where it does nothing must not act later
    g = Game(level=20, classes="0,3,4,5")
    for i in range(0x41, 0xC7):
        g.w(BAG + i, 2)
    tap(g, "start", 60, "down", "down", "a", 10, "a", 100, "a", 60, "select", 30, "b", 90)
    check(not any(g.r(CH(0) + 0x18 + k) for k in range(8)), "equip: SELECT in the list does not put on the best gear afterwards")
    tap(g, "select", 120)
    check(any(g.r(CH(0) + 0x18 + k) for k in range(8)), "equip: SELECT on the slots still does")
    g = Game(level=40, classes="0,3,4,5", spells="all")
    tap(g, "start", 60, "down", "a", 10, "right", "a", 80)
    sp = lambda: bytes(g.r(S["ch_spells"] + 0x40 + k) for k in range(24))
    s0 = sp()
    tap(g, "select", 40, "select", 20, "b", 60)
    check(g.r(S["descboxopen"]) == 0 and sp() == s0, "magic: SELECT during the question does not ask again")
    tap(g, "a", 60)
    check(sp() == s0, "magic: and A then forgets nothing")
    g = Game(level=10, items="heal:3,lute:1")
    mega = next(int(l[1:3], 16) for l in open(os.path.join(ROOT, "src/gba/names_plain.txt")) if l[0] == "I" and l[4:].strip() == "Megalixir")
    g.w(BAG + mega, 2)
    tap(g, "start", 60, "a", 60, "down")                # the Megalixir asks first
    it = g.r(S["u_list"] + g.r(S["cursor"]))
    tap(g, "a", 40)
    asked = g.r(S["descboxopen"])
    tap(g, "select", 20, "b", 60)
    check(it == mega and asked and g.r(S["il_mode"]) == 0 and g.r(S["u_list"]) == 0x16 and g.r(S["items"] + it) == 2, "items: SELECT during a question does not change the list")
    tap(g, "select", 60)
    check(g.r(S["il_mode"]) == 1 and g.r(S["u_list"]) == 1, "items: SELECT in the list still does")
    # the last piece sold: no list, no marks, "nothing to sell"
    g = Game(level=20, classes="0,3,4,5", gold=100)
    for i in range(0x41, 0xC7):
        g.w(BAG + i, 0)
    g.w(BAG + 0x41 + 4, 1)
    g.shop(1), g.wait(150)
    tap(g, "down", "a", 90, "a", 90, "a", 250)
    area = bytes(b for y in range(17, 29) for b in g.nt[32 * y + 9:32 * y + 31])
    marks = sum(1 for k in range(64) if g.oam[4 * k] < 0xEF and 0x80 <= g.oam[4 * k + 1] <= 0x83 and g.oam[4 * k + 3] >= 0xA8)
    check(g.r24(0x601C) > 100 and g.r(BAG + 0x45) == 0 and not set(area) - {0, 0xFF} and g.r(S["sh_lookon"]) == 0 and marks == 0 and g.badvram[0] == 0,
          "the last piece sold: the box is gone and nobody shows a mark (%d tiles left, %d marks)" % (len([b for b in area if b not in (0, 0xFF)]), marks))
    # Config: back from the bestiary the cursor is on Bestiary
    g = Game(level=10)
    tap(g, "start", 60, "up", "up", "a", 70, "down", "down", "down", "down", "a", 90, "b", 90)
    f = g.r(S["cfg_flags"])
    check(g.r(S["cf_cur"]) == 4, "config: the cursor is on Bestiary again")
    tap(g, "a", 90, "b", 90)
    check(g.r(S["cfg_flags"]) == f and g.badvram[0] == 0, "config: A there opens the bestiary and changes nothing")


for f in (files, inn, keyitems, forget, names, beasts, order, stale):
    if not PARTS or f.__name__ in PARTS:
        f()
done()
