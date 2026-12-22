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
    check(steps[0, 0] == steps[1, 1] and steps[0, 1] == steps[1, 0] and steps[0, 1] > steps[0, 0] > 1, "dash: %s" % steps)
    tap(g, "start", 60, "down", "down", "down", "down", "down", "a", 60)
    tap(g, "right", "down", "a", "down", "left", "left")
    check(g.r(S["cfg_flags"]) == 3, "config: dash and cursor are set")
    check(g.r(S["respondrate"]) == 6 and g.r(S["cfg_speed"]) == 7, "config: battle speed 1 goes round to 7")
    tap(g, "b", 60, "b", 100)
    tap(g, "start", 60, "up", "a", 60, "a", 300, "a", 60, "b", 60)
    b = bytearray(0x2000)
    b[0x400:0x800] = g.wram[0x400:0x800]
    h = Game(sav=bytes(b))
    check(h.r(S["cfg_flags"]) == 3 and h.r(S["respondrate"]) == 6 and h.r(S["play_time"] + 3) == 8, "config and play time are in the save")
    g = Game(level=5)
    g.w(S["respondrate"], 4)                            # (set on the title screen)
    tap(g, "start", 60, "up", "a", 60, "a", 300, "a", 60, "b", 60)
    b[0x400:0x800] = g.wram[0x400:0x800]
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


def shops():
    r = random.Random(5)
    for shop in (1, 2, 5, 11, 15, 61, 62, 64):
        for turn in range(4):
            gold = r.choice((30, 500, 9000, 999999, r.randrange(60000)))
            g = Game(level=12, classes="0,3,4,5", gold=gold)
            S = g.sym
            for i in range(0x16, 0x6C):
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


def digits(g, x, y, n=3):
    t = [g.nt[y * 32 + x + i] for i in range(n)]
    s = "".join(chr(48 + c - 0x80) if 0x80 <= c <= 0x89 else " " for c in t).strip()
    return int(s) if s else None


def preview():
    """the numbers the shop shows are the ones the character gets"""
    ok = 0
    for shop, classes in ((1, "0,1,2,3"), (2, "4,5,6,7"), (11, "8,9,10,11"), (12, "0,2,3,4"), (15, "0,1,3,6")):
        g = Game(level=20, classes=classes, gold=900000, weapons="0:3*", armor="1:2*")
        S = g.sym
        g.shop(shop), g.wait(150), tap(g, "a", 90)
        sold = [i for i in (g.r(S["item_box"] + k) for k in range(5)) if i][:g.r(S["cursor_max"])]
        if g.r(S["shop_type"]) > 1:
            continue
        for k, it in enumerate(sold):
            tap(g, "a", 90)
            shown = [[digits(g, x, 23 + c) for x in (15, 19, 23, 27)] for c in range(4)]
            arm = it >= 0x44
            for c in range(4):
                h = g.clone()
                slot = 0x18 if not arm else 0x1C + h.rom(h.bk["u_armtype"], S["u_armtype"] + it - 0x44)
                now = stats(h, c)
                h.w(CH(c) + slot, (it - (0x43 if arm else 0x1B)) | 0x80)
                h.sub("U_Recalc", x=64 * c)
                new = stats(h, c)
                o = 2 if arm else 0
                want = [now[o], new[o], now[o + 1], new[o + 1]]
                if shown[c] != [None] * 4:
                    ok += 1
                    if shown[c] != want:
                        check(False, "shop %d item %02X character %d: %s, not %s" % (shop, it, c, shown[c], want))
            tap(g, "b", 60, "down")
            for _ in range(k):
                tap(g, "down")
    check(ok > 30, "shops: %d comparisons shown are right" % ok)


def best():
    for seed in range(8):
        r = random.Random(seed)
        g = Game(level=r.randrange(1, 50), classes=("0,1,2,3", "4,5,6,7", "8,9,10,11", "2,8,0,3")[seed % 4])
        S = g.sym
        for i in range(0x1C, 0x6C):
            g.w(BAG + i, r.choice((0, 0, 0, 1, 2)))
        own = lambda: sorted([i for i in range(0x1C, 0x6C) for _ in range(g.r(BAG + i))] +
                             [(g.r(CH(c) + o) & 0x7F) + (0x1B if o == 0x18 else 0x43) for c in range(4) for o in (0x18, 0x1C, 0x1D, 0x1E, 0x1F) if g.r(CH(c) + o) & 0x7F])
        n0 = own()
        tap(g, "start", 60, "down", "down", "a", "a", 120)
        for c in range(4):
            before = stats(g, c)
            tap(g, "select", 150)
            after = stats(g, c)
            check(after[0] >= before[0] and after[2] >= before[2], "best gear, seed %d, character %d: %s -> %s" % (seed, c, before, after))
            better = []
            for i in range(0x1C, 0x6C):                 # nothing in the bag is better
                if not g.r(BAG + i):
                    continue
                h = g.clone()
                h.w(0x3AE, 64 * c)
                *_, p = h.sub("CanEquip", x=i)
                if not p & 2:
                    continue
                arm = i >= 0x44
                h.w(CH(c) + (0x18 if not arm else 0x1C + h.rom(h.bk["u_armtype"], S["u_armtype"] + i - 0x44)), (i - (0x43 if arm else 0x1B)) | 0x80)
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
        g.trap("MenuSelection_At")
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


for f in (config, order, shops, preview, best, cursor):
    if not PARTS or f.__name__ in PARTS:
        f()
done()
