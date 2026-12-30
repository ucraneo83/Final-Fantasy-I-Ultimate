"""Every menu screen: the frames of its boxes are whole, and a picture of it to be looked at.
  python3 test/t_looks.py [part ...] [-v]        SHOTS=dir: the pictures (sheet.py puts them on sheets)
The party has the longest names and the largest numbers that a game can have."""
from common import *

SHOTS = os.environ.get("SHOTS")
from dlgtool import tilemap
D = tilemap()
CH = lambda c: 0x6100 + 64 * c
BAG = 0x6020
W = 0xA0                                                # "W": the widest letter
TL, TOP, TR, LEFT, RIGHT, BL, BOT, BR = 0xF7, 0xF8, 0xF9, 0xFA, 0xFB, 0xFC, 0xFD, 0xFE


def broken(g, nt=0):
    """boxes with a hole: from each upper left corner once around"""
    t = lambda y, x: g.nt[nt + 32 * y + x] if 0 <= y < 30 and 0 <= x < 32 else -1
    out = []
    for y in range(30):
        for x in range(32):
            if t(y, x) != TL:
                continue
            a = x + 1
            while t(y, a) == TOP:
                a += 1
            b = y + 1
            while t(b, x) == LEFT:
                b += 1
            if t(y, a) != TR:
                out.append(("top", y, a))
            if t(b, x) != BL:
                out.append(("left", b, x))
            if t(y, a) == TR and t(b, x) == BL:
                out += [("right", k, a) for k in range(y + 1, b) if t(k, a) != RIGHT]
                out += [("bottom", b, k) for k in range(x + 1, a) if t(b, k) != BOT]
                out += [("corner", b, a)] if t(b, a) != BR else []
    return out


class Look:
    """one way through the menus: numbers = frames, words = pads, functions = done to the game, '!name' = a picture"""
    def __init__(s, g, name):
        s.g, s.name, s.n = g, name, 0

    def __call__(s, *steps):
        g = s.g
        for x in steps:
            if isinstance(x, int):
                g.step(x)
            elif callable(x):
                x(g)
            elif x[0] == "!":
                s.look(x[1:])
            else:
                g.press(x), g.step(12)
        return s

    def look(s, what):
        g = s.g
        b = broken(g)
        if not s.name.startswith(("fight", "won", "files_load")):     # (files_load is a map; in battle the boxes share edges and open line by line, as in the original)
            check(not b, "%s, %s: a box has a hole: %s" % (s.name, what, b[:6]))
        check(g.badvram[0] == 0, "%s, %s: no writes to the screen at a wrong time" % (s.name, what))
        if SHOTS:
            g.shot("%s/%s_%02d_%s.png" % (SHOTS, s.name, s.n, what.replace(" ", "-").replace("/", "")))
        s.n += 1

    def split(s, name=None):
        return Look(s.g.clone(), name or s.name + "+")


def party(classes="0,3,4,5", most=True, items=True, gold=999999, **k):
    g = Game(**dict(dict(classes=classes, level=50, spells="all", gold=gold), **k))
    S = g.sym
    if most:
        for c in range(4):
            for i in range(4):
                g.w(CH(c) + 2 + i, W)
            g.w16(CH(c) + 0x0A, 999), g.w16(CH(c) + 0x0C, 999)
            for i in range(5):
                g.w(CH(c) + 0x10 + i, 99)
            g.w(CH(c) + 0x26, 98)
            if g.r(CH(c)) not in (0, 1, 2, 8):
                g.w16(S["ch_curmp16"] + 64 * c, 999), g.w16(S["ch_maxmp16"] + 64 * c, 999)
    if items:
        for i in range(1, 0x12):
            g.w(BAG + i, 1)
        for i in range(0x16, 0xC7):
            g.w(BAG + i, 99)
    return g


OPEN = ("start", 90)
TO = lambda c: ["right"] * (c & 1) + ["down"] * (c >> 1)          # from the first character to c (they stand two by two)


def main():
    p = Look(party(), "main")
    p(*OPEN, "!most")
    for a, n in ((1, "dead"), (2, "stone"), (3, "poison")):
        q = p.split("main_" + n)
        q("b", 120, lambda g: [g.w(CH(c) + 1, a) for c in (0, 2)], *OPEN, "!main", "down", "down", "down", "a", 20, "a", 70, "!status")
    Look(party("6,7,8,9", items=False), "main_c1")(*OPEN, "!main")
    Look(party("10,11,1,2", items=False), "main_c2")(*OPEN, "!main")
    q = Look(party("0,1,2,3", False, False, 0, level=1, spells="none"), "main_new")
    q(*OPEN, "!main", "a", 70, "!no items", "b", 70, "down", "a", 20, "!who", "a", 70, "!no magic", "b", 70)
    for k in range(7):
        q("down", "!cursor %d" % k)
    q = p.split("main_orbs")
    q("b", 120, lambda g: [g.w(g.sym[o], 1) for o in ("orb_fire", "orb_water", "orb_air", "orb_earth") if o in g.sym], *OPEN, "!orbs")


def items():
    p = Look(party(), "items")
    p(*OPEN, "a", 80, "!page 1")
    q = p.split("items_use")
    q("a", 60, "!potion", "a", 60, "!full")
    q = p.split("items_pages")
    for k in range(2, 6):
        q("right", 60, "!page %d" % k)
    q = p.split("items_help")
    for k in range(48):
        q("down", 10)
        if k % 6 == 0:
            q("!line %d" % k)
    q = p.split("items_key")
    q("select", 80, "!keys")
    for k in range(17):
        r = q.split("items_key%02d" % k)
        r("a", 60, "!used")
        q("down", 10)
    q("right", 60, "!keys 2")
    # each thing used on somebody who needs it
    g = party()
    ids = [i for i in range(0x16, 0x41)]
    for c in range(4):
        g.w16(CH(c) + 0x0A, 1)
    g.w(CH(1) + 1, 1), g.w(CH(2) + 1, 3)
    for i in ids:
        h = Look(g.clone(), "use_%02X" % i)
        h(lambda g: [g.w(BAG + k, 99 if k == i else 0) for k in range(1, 0xC7)], *OPEN, "a", 80, "a", 60)
        if i % 4 == 2 or i < 0x20:
            h("!asked")
        h("a", 60, "!used")


def magic():
    for cl in ("0,3,4,5", "6,9,10,11"):
        p = Look(party(cl, items=False), "magic" + cl[0])
        for c in range(4):
            q = p.split("magic%s_%d" % (cl[0], c))
            q(*OPEN, "down", "a", 20, *TO(c), "a", 90, "!list")
            for k in range(24):
                r = q.split()
                r.name = q.name + "_s%02d" % k
                r("a", 60)
                if c in (2, 3) and cl[0] == "0":
                    r("!cast")
                q("right", 10)
                if k % 8 == 7:
                    q("!help %d" % k)
    g = party("4,4,5,5", items=False)
    for c in (0, 2):
        for k in range(24):
            g.w(g.sym["ch_spells"] + 64 * c + 4 * (k // 3) + k % 3, (0, 4)[c // 2] + 2 + k % 3)
    p = Look(g, "magic_other")
    p(*OPEN, "down", "a", 20, "a", 90, "!white", "b", 60, "b", 60)
    p("b", 120, *OPEN, "down", "a", 20, *TO(2), "a", 90, "!black")


def equip():
    for cl in ("0,1,2,3", "4,5,6,7", "8,9,10,11"):
        p = Look(party(cl), "equip" + cl[0])
        for c in range(4):
            q = p.split("equip%s_%d" % (cl[0], c))
            q(*OPEN, "down", "down", "a", 20, *TO(c), "a", 100, "!empty")
            q("select", 60, "!best")
            for k in range(5):
                r = q.split()
                r.name = q.name + "_slot%d" % k
                r("a", 60, "!list")
                if c in (0, 3):
                    r("down", 40, "!second", "right", 60, "!page 2")
                q("down", 10)
    q = Look(party("0,1,2,3", False, False, 0, level=1, spells="none"), "equip_new")
    q(*OPEN, "down", "down", "a", 20, "a", 100, "!nothing", "a", 60, "!nothing to put on")


def status():
    for cl in ("0,1,2,3", "4,5,6,7", "8,9,10,11"):
        for most in (0, 1):
            p = Look(party(cl, most, level=50 if most else 1, spells="all" if most else "none"), "status%s_%s" % (cl[0], "most" if most else "new"))
            for c in range(4):
                q = p.split(p.name + "_%d" % c)
                q(*OPEN, "down", "down", "down", "a", 20, *TO(c), "a", 80, "!page")
                if c == 0:
                    q("a", 60, "!A", "b", 80, "!back")


def order():
    p = Look(party(), "order")
    p(*OPEN, *["down"] * 4, "a", 120, "!first", "a", 40, "!taken", "down", "down", 30, "!to", "a", 60, "!changed", "b", 90, "!back")


def config():
    p = Look(party(), "config")
    p(*OPEN, "up", "up", "a", 80, "!page", "right", "!always", "down", "right", "!memory", "down")
    for k in range(8):
        p("right", "!speed %d" % k)
    p("down")
    for k in range(26):
        p("right", "!colour %d" % (k + 2)) if k in (8, 9, 12, 15, 25) else p("right")
    p("down", "a", 100, "!bestiary, none")


def bestiary():
    p = Look(party(), "beasts")
    p(lambda g: [g.w(g.sym["bestiary"] + k, 255) for k in range(25)], *OPEN, "up", "up", "a", 80, "up", "a", 100, "!list 1")
    q = p.split("beasts_list")
    for k in range(2, 14):
        q("right", 80, "!list %d" % k)
    p("a", 100, "!page 1")
    for m in range(1, 195):
        p("right", 45, "!page %d" % (m + 1))
        t = bytes(p.g.nt[32 * 26 + 11:32 * 26 + 30])      # what it leaves: a name, one blank, the percent
        k = t.find(0xE0)
        check(k < 0 or t[t[:k].rindex(0xFF) - 1] != 0xFF and all(0x80 <= x < 0x8A for x in t[t[:k].rindex(0xFF) + 1:k]), "page %d: %s" % (m + 1, t.hex()))


def files():
    g = party()
    p = Look(g, "files")
    q = p.split("files_save")
    S = g.sym
    for k, m in enumerate((1, 13, 8)):                  # (the longest names of places, and a long time)
        q(lambda g: g.warp(m), 200, *OPEN, "up", "a", 100, *["down"] * (k > 0), "!which", "a", 80, "!saved", "a", 100, "b", 100)
    q(*OPEN, "up", "a", 100, "down", "a", 60, "!replace", "b", 60, "!no", "b", 60)
    h = Look(Game(sav=battery(q.g)), "files_load")
    h("!loaded")
    b = battery(q.g)
    from nes import Game as G
    g = G(sav=False)
    n = G(sav=b)
    # the file screen of the title, before a file is chosen
    t = Look(raw(b), "title_saves")
    t(300, "start", 90, "!menu", "start", 90, "!files", "down", 20, "!second", "b", 90, "!back")
    # many places
    for m in range(0, 61, 1):
        pass


def raw(sav):
    """switched on with this battery memory, nothing pressed"""
    g = Nes(os.path.join(ROOT, "rom/Final Fantasy - Ultimate.nes"), sav)
    g.sym, g.bk = labels()
    return g


def title():
    t = Look(Game(sav=False), "title")
    t(300, "!ribbon", 300, "!logo", "start", 100, "!menu")
    q = t.split("title_load")
    q("down", 20, "!second", "a", 100, "!chosen")
    for d in (0, 1):
        q = t.split("title_new%d" % d)
        q(*["down"] * d, "a", 200, "!party")
        for k in range(6):
            q("b", 20, "!class %d" % k)
        q("a", 60, "!next a", "a", 60, "!next b", "a", 60, "!next c", "a", 60, "!next d", "a", 100, "!next e", "a", 60, "!next f")
        q("start", 100, "!start")


def shops():
    for i in [int(x) for x in ARGS if x.isdigit()] or (1, 5, 11, 15, 21, 25, 31, 35, 41, 51, 61, 65, 70):
        for kind in ("rich", "poor"):
            g = party(gold=999999 if kind == "rich" else 3, items=kind == "poor")
            if kind == "rich":
                for c in range(4):
                    for k in range(32):
                        g.w(g.sym["ch_spells"] + 64 * c + k, 0)
                g.w16(CH(0) + 0x0A, 0), g.w(CH(0) + 1, 1)
            p = Look(g, "shop%02d_%s" % (i, kind))
            p(lambda g: g.shop(i), 170)
            walk_all(p, 4)


def walk_all(p, depth):
    """every screen that A, B and down lead to; a picture of each that is new"""
    seen = set()
    todo = [(p.g, "", 0)]
    k = 0
    while todo:
        g, way, d = todo.pop(0)
        key = bytes(g.nt[:0x3C0])
        fresh = key not in seen
        seen.add(key)
        if fresh:
            q = Look(g, p.name)
            q.n = k
            q.look(way or "in")
            k += 1
        cur = (key, bytes(g.oam[k_] for k_ in range(256)))
        if cur in seen or d >= depth or k > 24:
            continue
        seen.add(cur)
        for b, c, w in (("a", "a", 70), ("down", "d", 25), ("right", "r", 25)):
            h = g.clone()
            h.press(b), h.step(w)
            if h.r(h.sym["mapflags"]) == 0 and h.r(0x50) == 0 and False:
                continue
            todo.append((h, way + c, d + 1))


def fight():
    for n, f in enumerate((0x10, 0x6E, 0x77, 0x7A)):
        p = Look(party("4,5,3,0" if n % 2 else "0,3,4,5"), "fight%d" % n)
        p(lambda g: g.battle(f), 420, "!begin", "a", 40, "!attack whom")
        q = Look(p.g.clone(), p.name + "_magic")
        q("b", 40, "down", "a", 50, "!list", "right", 50, "!right", "right", 50, "!page 2", "right", 50, "right", 50, "!page 3", "a", 50, "!on whom")
        q = Look(p.g.clone(), p.name + "_items")
        q("b", 40, "down", "down", "a", 50, "!list", "down", 20, "!second", "right", 50, "!right", "right", 50, "!page 2", "a", 50, "!on whom")
        q = Look(p.g.clone(), p.name + "_equip")
        q("b", 40, "down", "down", "down", "a", 60, "!list", "down", 20, "!second", "right", 50, "!right", "a", 60, "!on whom")
        # a round: every box that is new
        last, k = None, 0
        for i in range(12):
            p("a", 30)
        for _ in range(160):
            p.g.step(8)
            m = bytes(p.g.r(p.g.sym["btl_msgbuffer"] + i) for i in range(0x180))
            if m != last and k < 16:
                last, k = m, k + 1
                p("!round")
    # won: EXP, gil, level up
    g = party(most=False, level=2, items=False, spells="none")
    p = Look(g, "won")
    p(lambda g: g.battle(0), 420)
    S, start, last, shown = g.sym, None, None, b""
    for i in range(4000):
        if i % 40 == 0:
            for e in range(9):
                a = S["btl_enemystats"] + 0x14 * e + S["en_hp"]
                if 1 < g.r16(a) < 60000:
                    g.w16(a, 1)
            for c in range(4):
                g.w16(CH(c) + 0x0A, 90)
        if start is None:
            g.press("a", 2, 4)
            start = i if bytes(D.tiles("Monsters")) in bytes(g.nt[0x280:0x3C0]) else None
            continue
        g.step(4)
        if i % 30 == 0:
            g.press("a")
        m = bytes(g.nt[0x280:0x3C0])
        if m != last:
            last, shown = m, shown + m
            p("!text")
        if i > start + 600:
            break
    for t in ("Monsters defeated", "EXP", "Gil", "Level up!", "Max HP", " pts.", "Agility up"):
        check(bytes(D.tiles(t)) in shown, "after a victory: " + t)


ALL = dict(main=main, items=items, magic=magic, equip=equip, status=status, order=order, config=config, bestiary=bestiary, files=files, title=title, shops=shops, fight=fight)
if __name__ == "__main__":
    for p in [a for a in ARGS if a in ALL] or ALL:
        ALL[p]()
    done()
