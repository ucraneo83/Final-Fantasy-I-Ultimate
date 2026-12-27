"""What Dawn of Souls added to the menus and shops: Config, play time, amounts in the
shops, the best gear, the battle cursor.   python3 test/t_qol.py [part ...] [-v]
"""
import random
from common import *

BAG = 0x6020
CH = lambda c: 0x6100 + 64 * c
PARTS = [a for a in ARGS if a[0] != "-"]
PRICE = open(os.path.join(ROOT, "src/gba/prices.bin"), "rb").read()
price = lambda i: PRICE[2 * i] | PRICE[2 * i + 1] << 8


def tap(g, *keys):
    for k in keys:
        g.wait(k) if isinstance(k, int) else (g.press(k), g.wait(12))


def config():
    g = Game(level=10)
    S = g.sym
    f0 = g.r24(S["play_time"])
    a = g.r(S["play_time"]) + 60 * (g.r(S["play_time"] + 1) + 60 * g.r(S["play_time"] + 2))
    g.step(600)
    b = g.r(S["play_time"]) + 60 * (g.r(S["play_time"] + 1) + 60 * g.r(S["play_time"] + 2))
    check(abs(b - a - 600) <= 2, "play time: 600 frames count as %d" % (b - a))
    for k, v in enumerate((59, 59, 59)):
        g.w(S["play_time"] + k, v)
    g.w(S["play_time"] + 3, 7), g.step(3)
    check([g.r(S["play_time"] + k) for k in (1, 2, 3)] == [0, 0, 8], "play time: 7:59:59 -> 8:00:00")
    steps = {}
    for always in (0, 1):
        for b in (0, 1):
            h = Game(level=10)
            h.w(S["cfg_flags"], always)
            x0 = h.r(S["ow_scroll_x"])
            h.hold("down" + ("+b" if b else "")), h.step(34), h.hold(""), h.step(20)
            steps[always, b] = (h.r(S["ow_scroll_y"]) - 158) & 255
    check(len(set(steps.values())) == 1 and steps[0, 1] == steps[0, 0] > 1, "no dash on the world map: %s" % steps)
    frames = {}
    for always in (0, 1):                               # in a town: B, or Config, makes it twice as fast
        for b in (0, 1):
            h = Game(level=10)
            h.w(S["cfg_flags"], always)
            h.warp(1), h.wait(200)
            y0 = h.r(S["sm_scroll_y"])
            h.hold("up" + ("+b" if b else "")), h.step(34), h.hold(""), h.step(20)
            frames[always, b] = (y0 - h.r(S["sm_scroll_y"])) & 63
    check(frames[0, 0] == frames[1, 1] and frames[0, 1] == frames[1, 0] and frames[0, 1] > frames[0, 0] > 1, "dash in a town: %s steps" % frames)
    tap(g, "start", 60, "down", "down", "down", "down", "down", "a", 60)
    tap(g, "right", "down", "a", "down", "left", "left")
    check(g.r(S["cfg_flags"]) == 3, "config: dash and cursor are set")
    check(g.r(S["respondrate"]) == 6 and g.r(S["cfg_speed"]) == 7, "config: battle speed 1 goes round to 7")
    tap(g, "b", 60, "b", 100)
    tap(g, "start", 60, "up", "a", 60, "a", 300, "a", 60, "b", 60)
    b = battery(g)
    h = Game(sav=bytes(b))
    check(h.r(S["cfg_flags"]) == 3 and h.r(S["respondrate"]) == 6 and h.r(S["play_time"] + 3) == 8, "config and play time are in the save")
    g = Game(level=5)
    g.w(S["respondrate"], 4)                            # (set on the title screen)
    tap(g, "start", 60, "up", "a", 60, "a", 300, "a", 60, "b", 60)
    b = battery(g)
    check(Game(sav=bytes(b)).r(S["respondrate"]) == 4, "the battle speed of the title screen is saved")
    check(g.badvram[0] == 0, "no writes to the screen at a wrong time")


def order():
    g = Game(level=10, classes="0,3,4,5")
    c = [g.r(CH(i)) for i in range(4)]
    tap(g, "start", 60, "down", "down", "down", "down", "a", 120, "a", 40, "down", "a", 120, "b", 150)
    d = [g.r(CH(i)) for i in range(4)]
    check(d == [c[1], c[0], c[2], c[3]], "order: %s -> %s" % (c, d))
    tap(g, "a", 60, "b", 60, "b", 100)
    check(g.badvram[0] == 0, "order: no writes to the screen at a wrong time")


def shopboxes():
    """the name of the shop and the gil are in the middle of their boxes, in every kind of shop"""
    kinds = set()
    for shop in (1, 11, 21, 31, 41, 51, 61, 70):
        for gold in (0, 108, 999999):
            g = Game(level=20, classes="0,3,4,5", gold=gold, items="heal:5")
            g.shop(shop), g.wait(150)
            kinds.add(g.r(g.sym["shop_type"]))

            def look(when):
                for name, x, w in (("name", 11, 9), ("gil", 21, 10)):
                    col = [g.nt[32 * y + x] for y in range(10)]
                    rows = [y for y in range(10) if set(g.nt[32 * y + x + 1:32 * y + x + w - 1]) - {0xFF} and col[y] == 0xFA]
                    check(col[3:6] == [0xF7, 0xFA, 0xFC] and not any(col[:3]) and rows == [4],
                          "shop %d, %d gil, %s: %s box, text on row %s" % (shop, gold, when, name, rows))
            look("at the start")
            if shop in (1, 11, 61) and gold > 100:      # buy: the gil box is drawn again
                tap(g, "a", 90, "a", 90, "a", 120, "a", 120)
                check(g.r24(0x601C) < gold, "shop %d: bought something" % shop)
                look("after buying")
            check(g.badvram[0] == 0, "shop %d: no writes to the screen at a wrong time" % shop)
    check(kinds == set(range(8)), "all kinds of shops: %s" % sorted(kinds))


def titles():
    """Items, SELECT, the name and MP over the spells and Config: in the middle of their boxes"""
    def look(g, when, *boxes):
        for name, x, w in boxes:
            col = [g.nt[32 * y + x] for y in range(5)]
            rows = [y for y in range(5) if col[y] == 0xFA and set(g.nt[32 * y + x + 1:32 * y + x + w - 1]) - {0xFF}]
            check(col[2:] == [0xF7, 0xFA, 0xFC] and not any(col[:2]) and rows == [3], "%s: %s box, borders %s, text on row %s" % (when, name, ["%02X" % c for c in col], rows))
        check(g.badvram[0] == 0, when + ": no writes to the screen at a wrong time")
    ITEM, MAGIC = (("Items", 1, 8), ("SELECT", 12, 19)), (("name", 1, 8), ("MP", 17, 14))
    for bag in ("heal:20,tent:5", ""):
        g = Game(level=40, classes="0,3,4,5", spells="all", items=bag)
        for i in range(1, 0x12):
            g.w(g.sym["items"] + i, 1)
        tap(g, "start", 60, "a", 60)
        look(g, "items", *ITEM)
        tap(g, "select", 60)
        look(g, "items, after SELECT", *ITEM)
        if bag:
            tap(g, "select", 60, "a", 60, "b", 60)
            look(g, "items, after 'on whom'", *ITEM)
        tap(g, "b", 60)
        tap(g, "down", "a", 10, "a", 60)                # who has no spells
        look(g, "magic, Warrior", *MAGIC)
        tap(g, "b", 60)
    for who in (1, 2, 3):
        g = Game(level=40, classes="0,3,4,5", spells="all")
        tap(g, "start", 60, "down", "a", 10, *["right"] * (who & 1), *["down"] * (who >> 1), "a", 60)
        look(g, "magic, character %d" % who, *MAGIC)
        tap(g, "select", 60, "a", 60)
        look(g, "magic, character %d, a spell forgotten" % who, *MAGIC)
    g = Game(level=10)
    tap(g, "start", 60, "up", "up", "a", 60)
    look(g, "config", ("Config", 1, 10))
    S0 = g.sym
    for sav in (None, battery(g)):                      # the title screen, without and with a save
        t = Nes(os.path.join(ROOT, "rom/Final Fantasy - Ultimate.nes"), sav)
        t.step(300), t.press("start"), t.step(100)
        for name, x, w, y in (("Load Game", 11, 11, 11), ("New Game", 11, 11, 16), ("Battle Speed", 8, 16, 21)):
            col = [t.nt[32 * (y + k) + x] for k in range(-1, 4)]
            inner = [set(t.nt[32 * (y + k) + x + 1:32 * (y + k) + x + w - 1]) for k in range(3)]
            check(col == [0, 0xF7, 0xFA, 0xFC, 0] and inner[0] == {0xF8} and inner[2] == {0xFD} and inner[1] - {0xFF}, "title, %s: borders %s, text on the line between" % (name, ["%02X" % c for c in col]))
        n0 = bytes(t.nt[32 * 22 + 9:32 * 22 + 23])
        for k in ("right", "right", "left", "right"):   # the number of the battle speed stays in its box
            t.press(k), t.step(12)
        col = [t.nt[32 * (21 + k) + 8] for k in range(-1, 4)]
        n1 = bytes(t.nt[32 * 22 + 9:32 * 22 + 23])
        check(col == [0, 0xF7, 0xFA, 0xFC, 0] and n1 != n0 and n1[:12] == n0[:12] and t.badvram[0] == 0, "title: the battle speed changes in its box")


def insync():
    """gear and magic shops: the characters and the table change in the same frame, and all march together"""
    def looks(g):
        o, P = bytes(g.oam), {}
        for k in range(64):
            y, t, a, x = o[4 * k:4 * k + 4]
            if 0x30 <= y < 0x78 and x >= 0xA8:
                P.setdefault((x >= 0xCC) + 2 * (y >= 0x55), []).append((t, y))
        return [tuple(sorted(P.get(c, ()))) for c in range(4)]
    text = lambda g: bytes(b for y in range(5, 15) for b in g.nt[32 * y + 1:32 * y + 9])

    def watch(g, n, key=None):
        """[(frame, characters that change, does the text change)]"""
        out, l0, t0 = [], looks(g), text(g)
        for f in range(n):
            g.hold(key if key and f < 3 else "")
            g.step()
            l, t = looks(g), text(g)
            if l != l0 or t != t0:
                out.append((f, [c for c in range(4) if l[c] != l0[c]], t != t0))
            l0, t0 = l, t
        return out

    def march(ev, what):
        """after the change: the same ones each time, every 16 frames"""
        ev = [e for e in ev if e[1]]
        check(len({tuple(e[1]) for e in ev}) <= 1 and all(b[0] - a[0] == 16 for a, b in zip(ev, ev[1:])) and not any(e[2] for e in ev),
              "%s: they march in step, %s" % (what, [(e[0], e[1]) for e in ev][:5]))
        return len(ev)
    moved = marched = 0
    for shop in (1, 2, 5, 11, 15, 21, 24, 31, 34):
        g = Game(level=12, classes="0,3,4,5", gold=60000)
        g.shop(shop), g.wait(150)
        if g.r(g.sym["shop_type"]) < 2:
            tap(g, "a", 90)
        for move in ("down", "down", "up", "down"):
            ev = watch(g, 120, move)
            first = [e for e in ev if e[0] < 12]
            check(len(first) <= 1, "shop %d, %s: one change, %s" % (shop, move, first))
            moved += len(first) and first[0][2] and first[0][1] != []
            marched += march([e for e in ev if e[0] >= 12], "shop %d, %s" % (shop, move))
        if g.r(g.sym["shop_type"]) < 2:                 # buy: a message, then both together
            tap(g, "a", 90, "a")
            g.till(lambda: g.r(g.sym["sh_delay"]) == 90, 600)
            check(g.r(g.sym["sh_delay"]) == 90 and bytes(g.r(g.sym["sh_look"] + c) for c in range(4)) == b"\6\6\6\6", "shop %d: they stand while the message is read" % shop)
            ev = watch(g, 200)
            check(ev and 80 < ev[0][0] < 100 and ev[0][2] and not any(e[2] for e in ev[1:]), "shop %d, after buying: %s" % (shop, ev[:3]))
            march(ev[1:], "shop %d, after buying" % shop)
        check(g.badvram[0] == 0, "shop %d: no writes to the screen at a wrong time" % shop)
    check(moved >= 8 and marched > 50, "%d changes, %d steps seen" % (moved, marched))


def shops():
    r = random.Random(5)
    for shop in (1, 2, 5, 11, 15, 61, 62, 64):
        for turn in range(4):
            gold = r.choice((30, 500, 9000, 999999, r.randrange(60000)))
            g = Game(level=12, classes="0,3,4,5", gold=gold)
            S = g.sym
            for i in range(0x16, 0xC7):
                g.w(BAG + i, r.choice((0, 0, 1, 98, 99, r.randrange(100))))
            sell = turn & 1
            g.shop(shop), g.wait(150)
            if sell:
                tap(g, "down")
            tap(g, "a", 90)
            sold = [g.r(S["item_box"] + k) for k in range(5)]
            n = g.r(S["cursor_max"])
            if not n:
                continue
            k = r.randrange(n)
            tap(g, *["down"] * k)
            it = sold[k]
            have, p = g.r(BAG + it), price(it) // (1 + sell)
            most = min(have, 999999 // p) if sell else min(99 - have, g.r24(0x601C) // p)
            tap(g, "a", 90)
            name = "shop %d, %s item %02X (%d in the bag) with %d gil" % (shop, "sell" if sell else "buy", it, have, gold)
            if most == 0:
                check(g.r(BAG + it) == have and g.r24(0x601C) == gold, name + ": not possible")
                continue
            count = 1
            for _ in range(r.randrange(9)):
                b = r.choice(("up", "up", "down", "right", "right", "left"))
                tap(g, b, 14)
                count = {"up": count % most + 1, "down": (count - 2) % most + 1, "right": min(most, count + 10), "left": max(1, count - 10)}[b]
            ok = g.r(S["u_count"]) == count and g.r(S["sh_max"]) == most and g.r24(S["sh_total"]) == count * p
            check(ok, name + ": %d of %d, asked %d" % (g.r(S["u_count"]), g.r(S["sh_max"]), count))
            if turn & 2:
                tap(g, "b", 90)
                check(g.r(BAG + it) == have and g.r24(0x601C) == gold, name + ": B takes nothing")
            else:
                tap(g, "a", 90)
                want = have - count if sell else have + count
                gil = min(999999, gold + count * p) if sell else gold - count * p
                check(g.r(BAG + it) == want and g.r24(0x601C) == gil, name + ": %d in the bag, %d gil (%d, %d)" % (g.r(BAG + it), g.r24(0x601C), want, gil))
            check(g.badvram[0] == 0, name + ": screen")
            tap(g, "b", 60, "b", 200)
            g.step(200)
            check(g.badvram[0] == 0 and g.bank != 0x0E, name + ": back on the map")


def stats(g, c):
    return [g.r(CH(c) + g.sym[k] - g.sym["ch_stats"]) for k in ("ch_dmg", "ch_hitrate", "ch_absorb", "ch_evade")]


def table(g):
    """the box at the left of a shop, as text"""
    ch = lambda c: chr(48 + c - 0x80) if 0x80 <= c < 0x8A else chr(65 + c - 0x8A) if 0x8A <= c < 0xA4 else chr(97 + c - 0xA4) if 0xA4 <= c < 0xBE else {0xCD: "+", 0xC2: "-", 0xC5: "?"}.get(c, " ")
    return ["".join(ch(g.nt[y * 32 + x]) for x in range(1, 9)) for y in range(5, 15)]


def preview():
    """while browsing, the shop shows the changes that the character then gets, and who can use it"""
    ok = 0
    for shop, classes in ((1, "0,1,2,3"), (2, "4,5,6,7"), (4, "0,4,8,3"), (5, "1,7,9,6"), (11, "8,9,10,11"), (12, "0,2,3,4"), (15, "0,1,3,6"), (16, "0,4,5,8")):
        g = Game(level=20, classes=classes, gold=900000, weapons="0:3*", armor="1:2*,0:17*")
        S = g.sym
        for c in range(4):
            g.w(CH(c) + 0x11, 60)
            g.sub("U_Recalc", x=64 * c)
        g.shop(shop), g.wait(150), tap(g, "a", 90)
        sold = [i for i in (g.r(S["item_box"] + k) for k in range(5)) if i][:g.r(S["cursor_max"])]
        for k, it in enumerate(sold):
            g.wait(40)
            t, arm = table(g), it >= 0x81
            for c in range(4):
                h = g.clone()
                h.w(0x3AE, 64 * c)
                *_, p = h.sub("CanEquip", x=it)
                slot = 0x18 if not arm else 0x1C + h.rom(h.bk["u_armtype"], S["u_armtype"] + it - 0x81)
                b, look = (it - (0x80 if arm else 0x40)) | 0x80, g.r(S["sh_look"] + c)
                shown = [t[1 + c][4:].replace(" ", ""), t[6 + c][4:].replace(" ", "")]
                if not p & 2:
                    want, wl = ["-", "-"], 0
                elif h.r(CH(c) + slot) == b:
                    want, wl = ["E", "E"], 4
                else:
                    now = stats(h, c)
                    h.w(CH(c) + slot, b)
                    h.sub("U_Recalc", x=64 * c)
                    new = stats(h, c)
                    o = 2 if arm else 0
                    d = [new[o] - now[o], new[o + 1] - now[o + 1]]
                    want = ["%+d" % max(-99, min(99, x)) if x else "0" for x in d]
                    lead = d[0] or d[1]
                    wl = 1 if lead > 0 else 3 if lead < 0 else 2
                ok += shown == want and look == wl
                if shown != want or look != wl:
                    check(False, "shop %d item %02X character %d: %s look %d, not %s look %d" % (shop, it, c, shown, look, want, wl))
            tap(g, "down")
        check(g.badvram[0] == 0, "shop %d: screen" % shop)
    check(ok > 120, "shops: %d comparisons shown while browsing are right" % ok)
    for shop, classes, level in ((21, "3,4,6,10", 1), (22, "3,4,6,10", 2), (24, "4,10,9,6", 18), (31, "3,5,7,11", 9), (34, "5,11,9,7", 21)):
        g = Game(level=level, classes=classes, gold=900000)
        S = g.sym
        g.shop(shop), g.wait(190)
        n = g.r(S["cursor_max"])
        for k in range(n):
            sp = g.r(S["item_box"] + k)
            looks = [g.r(S["sh_look"] + c) for c in range(4)]
            t = table(g)
            for c in range(4):
                h = g.clone()
                h.press("a"), h.wait(60)
                for _ in range(c):
                    h.press("down"), h.wait(12)
                g0 = h.r24(0x601C)
                h.press("a"), h.wait(90)
                learnt = h.r24(0x601C) < g0
                check(learnt == (looks[c] == 5) == (t[2 + 2 * c].strip() == "Yes"), "magic shop %d, spell %d, character %d: shown %s, learnt %s" % (shop, sp, c, t[2 + 2 * c].strip(), learnt))
            tap(g, "down", 30)


def best():
    for seed in range(8):
        r = random.Random(seed)
        g = Game(level=r.randrange(1, 50), classes=("0,1,2,3", "4,5,6,7", "8,9,10,11", "2,8,0,3")[seed % 4])
        S = g.sym
        for i in range(0x41, 0xC7):
            g.w(BAG + i, r.choice((0, 0, 0, 1, 2)))
        own = lambda: sorted([i for i in range(0x41, 0xC7) for _ in range(g.r(BAG + i))] +
                             [(g.r(CH(c) + o) & 0x7F) + (0x40 if o == 0x18 else 0x80) for c in range(4) for o in (0x18, 0x1C, 0x1D, 0x1E, 0x1F) if g.r(CH(c) + o) & 0x7F])
        n0 = own()
        tap(g, "start", 60, "down", "down", "a", "a", 120)
        for c in range(4):
            before = stats(g, c)
            tap(g, "select", 150)
            after = stats(g, c)
            check(after[0] >= before[0] and after[2] >= before[2], "best gear, seed %d, character %d: %s -> %s" % (seed, c, before, after))
            better = []
            for i in range(0x41, 0xC7):                 # nothing in the bag is better
                if not g.r(BAG + i):
                    continue
                h = g.clone()
                h.w(0x3AE, 64 * c)
                *_, p = h.sub("CanEquip", x=i)
                if not p & 2:
                    continue
                arm = i >= 0x81
                h.w(CH(c) + (0x18 if not arm else 0x1C + h.rom(h.bk["u_armtype"], S["u_armtype"] + i - 0x81)), (i - (0x80 if arm else 0x40)) | 0x80)
                h.sub("U_Recalc", x=64 * c)
                s = stats(h, c)
                if (s[2:] > after[2:]) if arm else (s[:2] > after[:2]):
                    better.append("%02X" % i)
            check(not better, "best gear, seed %d, character %d: better in the bag: %s" % (seed, c, better))
            tap(g, "right", 120)
        check(own() == n0 and g.badvram[0] == 0, "best gear, seed %d: nothing lost" % seed)


def cursor():
    for memory in (0, 2):
        g = Game(level=30, classes="5,4,3,0", spells="all")
        S = g.sym
        for c in range(4):
            g.w16(CH(c) + 0xA, 999), g.w16(CH(c) + 0xC, 999)
        g.w(S["cfg_flags"], memory)
        g.battle(0x0A)
        g.trap("PrepAndGetBattleMainCommand")
        for _ in range(200):                            # (the monsters may be first)
            g.step(20)
            if g.hits():
                break
            for c in range(4):
                g.w16(CH(c) + 0xA, 999), g.w(CH(c) + 1, 0)
        g.step(40)
        row = lambda: g.r(S["btlcurs_y"])
        c0 = g.r(S["btlcmd_curchar"])
        tap(g, "down", 20)
        check(row() == 1, "battle: the cursor is on Magic")
        tap(g, "a", 60, "down", 20, "down", 20)
        n = g.r(S["u_cur"])
        tap(g, "a", 60)                                 # that spell (or its target)
        tap(g, "b", 60)
        for _ in range(4):
            if g.r(S["btlcmd_curchar"]) != c0:
                tap(g, "b", 60)
        tap(g, 60)
        g.till(lambda: False, 30)
        mem = g.r(S["mem_cmd"] + c0), g.r(S["mem_list"] + c0)
        check(mem == (1, n) and n == 2, "battle: command and spell are kept (%s, %d)" % (mem, n))
        h = g.clone()
        while h.r(S["btlcmd_curchar"]) != c0:
            tap(h, "b", 60)
        # back at the first character's commands (B leaves the spells first)
        tap(h, "b", 90)
        check(h.r(S["btlcurs_y"]) == (1 if memory else 0), "battle, %s: the cursor starts on row %d" % ("Memory" if memory else "Reset", h.r(S["btlcurs_y"])))
        if not memory:
            tap(h, "down", 20)
        tap(h, "a", 60)
        check(h.r(S["u_cur"]) == (n if memory else 0), "battle, %s: the list starts at %d" % ("Memory" if memory else "Reset", h.r(S["u_cur"])))


def mainmenu():
    """the gil and the orbs are in the middle of their boxes"""
    for gold, lit in ((0, 0), (108, 0), (999999, 1)):
        g = Game(level=10, gold=gold)
        for n in ("orb_fire", "orb_water", "orb_air", "orb_earth"):
            g.w(g.sym[n], lit)
        tap(g, "start", 60)
        for again in range(2):
            row = lambda y, a, b: bytes(g.nt[32 * y + a:32 * y + b])
            top = [y for y in range(30) if row(y, 1, 11)[0] == 0xF7]
            check(top == [10], "gil box: starts on row %s" % top)
            text = [y for y in range(11, 13) if set(row(y, 2, 10)) - {0xFF} and row(y, 1, 2) == b"\xFA"]
            bot = [y for y in range(11, 13) if row(y, 1, 2) == b"\xFC"]
            check(text == [11] and bot == [12], "gil box, %d: number on row %s, last row %s" % (gold, text, bot))
            body = [y for y in range(3, 9) if row(y, 2, 3) == b"\xFA"]
            orbs = [y for y in body if set(row(y, 3, 9)) - {0xFF}]
            check(orbs and orbs[0] - body[0] == body[-1] - orbs[-1], "orbs on rows %s of %s" % (orbs, body))
            check(set(row(0, 0, 32) + row(29, 0, 32)) <= {0, 0xFF}, "the first and the last row are empty")
            tap(g, "a", 60, "b", 60)                    # the item menu and back
        check(g.badvram[0] == 0, "main menu: no writes to the screen at a wrong time")


for f in (config, mainmenu, order, shopboxes, titles, insync, shops, preview, best, cursor):
    if not PARTS or f.__name__ in PARTS:
        f()
done()
