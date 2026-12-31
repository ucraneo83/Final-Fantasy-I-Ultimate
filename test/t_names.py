"""Names on the screens: every monster in the battle boxes, every item in the bag,
every piece of gear in the equip lists, every spell in the magic menu, every shop.
The full name has to be there and the frames of the boxes must be whole.

  python3 test/t_names.py [-v]
"""
import os
import sys

from dlgtool import L, ROOT, Game, tilemap

D = tilemap()
NAMES = {}
for l in open(os.path.join(ROOT, "src/gba/names_plain.txt")):
    k, _, v = l.rstrip("\n").partition(" ")
    NAMES[k] = v
bad = n = 0


def check(ok, what):
    global bad, n
    n += 1
    if not ok:
        bad += 1
        print("BAD", what)


def row(g, y, nt=0):
    return bytes(g.nt[nt + 32 * y:nt + 32 * y + 32])


def screen(g):
    return [row(g, y) for y in range(30)]


def find(g, name):
    t = bytes(D.tiles(name))
    return [(y, r.index(t)) for y, r in enumerate(screen(g)) if t in r]


def frames_ok(g, y0=0, y1=30):
    """each box edge goes on: an upper left corner has a left edge below it, and so on"""
    s = screen(g)
    err = []
    for y in range(y0, y1 - 1):
        for x in range(32):
            t, d = s[y][x], s[y + 1][x]
            if t in (0xF7, 0xFA) and d not in (0xFA, 0xFC, 0xF7) and t != d and not (0x7A <= d <= 0xCF and False):
                err.append((y, x))
            if t in (0xF9, 0xFB) and d not in (0xFB, 0xFE, 0xF9):
                err.append((y, x))
    return err


def buffer(g):
    m = g.sym["btl_msgbuffer"]
    return [bytes(g.r(m + 32 * y + k) for k in range(25)) for y in range(12)]


def main():
    S = None
    # ---- battle: one monster acts, and is acted on
    g0 = Game(classes="0,3,4,5", level=20)
    S = g0.sym
    g0.battle(0x00)
    g0.wait(420)
    ai = 0x31020
    prg = open(os.path.expanduser("~/ff1-roms/ff1.nes"), "rb").read()[16:]
    for m in range(128):
        nm = NAMES["M%02X" % m]
        a = prg[0x30520 + 20 * m + 7]
        texts = ["9 Hits!"]
        if a != 0xFF:
            r = prg[ai + 16 * a:ai + 16 * a + 16]
            texts += [NAMES["S%02X" % x] for x in r[2:10] if x != 0xFF] + [NAMES["A%02X" % x] for x in r[11:15] if x != 0xFF]
        for t in sorted(set(texts)):
            g = g0.clone()
            box(g, 0, D.tiles(nm))
            box(g, 1, D.tiles(t))
            box(g, 2, D.tiles(nm))
            box(g, 3, D.tiles("9999DMG" if len(nm) < 15 else "9999DMG"))
            b = buffer(g)
            short = t[:-1] if t[-1] == "!" and len(nm) + len(t) > 21 else t         # (beside a name of 15 letters: "9 Hits"; the places: t_boxes)
            check(bytes(D.tiles(nm)) in b[2] and bytes(D.tiles(short)) in b[2] and (short == t or bytes(D.tiles(t)) not in b[2]), "%s | %s: %s" % (nm, short, b[2].hex()))
            check(bytes(D.tiles(nm)) in b[5], "%s | 9999DMG" % nm)
            box(g, 4, D.tiles("Defeated!"))
            b = buffer(g)
            whole = all(b[y][x] in (0xF7, 0xF8, 0xF9) and b[y + 2][x] in (0xFC, 0xFD, 0xFE) for y in (1, 4, 7) for x in range(2, 9))
            check(whole and bytes(D.tiles("Defeated!")) in b[8] and not any(b[10]) and not any(b[11]), "%s: every box is whole, nothing in the last lines: %s" % (nm, [r.hex() for r in b]))
    for f, m in ((0x10, 0), (0x10, 1)):
        pass
    # the roster and the commands: all monsters, four at a time
    g = g0.clone()
    for m in range(0, 128, 4):
        for i in range(4):
            g.w(S["btl_enemyroster"] + i, m + i)
        h = g.clone()
        h.stop("WaitForVBlank_L"), L.nes_frame(h.h, 0), h.stop()
        roster(h)
        b = buffer(h)
        for i in range(4):
            check(bytes(D.tiles(NAMES["M%02X" % (m + i)])) in b[2 + 2 * i], "roster: " + NAMES["M%02X" % (m + i)])
        check(bytes(D.tiles("Attack")) in b[2] and bytes(D.tiles("Equip")) in b[5] and bytes(D.tiles("Flee")) in b[6], "commands")
    s = screen(g0)                                   # the four boxes of the party: each has all its edges
    for c in range(4):
        y = 4 + 6 * c
        check(s[y][25:31] == bytes([0xF7, 0xF8, 0xF8, 0xF8, 0xF8, 0xF9]) and s[y + 5][25:31] == bytes([0xFC, 0xFD, 0xFD, 0xFD, 0xFD, 0xFE]), "box of character %d: %s %s" % (c, s[y][25:31].hex(), s[y + 5][25:31].hex()))
    # ---- the bag in the item menu, two orders so that everybody is in both columns
    for skip in (0, 1):
        g = Game(classes="0,3,4,5", level=20, items="heal:%d" % (99 if skip else 1))
        ids = [i for i in list(range(1, 0x12)) + list(range(0x16, 0x41)) if not (skip and i == 1)]
        for i in range(1, 0x41):
            g.w(S["items"] + i, (99 if skip else 7) if i >= 0x16 else 1) if i in ids else g.w(S["items"] + i, 0)
        g.press("start"), g.wait(60), g.press("a"), g.wait(60)
        seen = {i for i in ids if find(g, NAMES["I%02X" % i])}
        check(not frames_ok(g), "frame of the item box, page 1 %s" % frames_ok(g))
        for page in range(2, 5):
            g.press("right"), g.wait(60)
            seen |= {i for i in ids if find(g, NAMES["I%02X" % i])}
            check(not frames_ok(g), "frame of the item box, page %d %s" % (page, frames_ok(g)))
            if page == 3:
                check(any(r.count(bytes([0x89, 0x89]) if skip else bytes([0x87])) for r in screen(g)), "numbers")
        g.press("select"), g.wait(80)                # the key items
        seen |= {i for i in ids if find(g, NAMES["I%02X" % i])}
        check(not frames_ok(g), "frame of the key items %s" % frames_ok(g))
        g.press("right"), g.wait(60)                 # (17 of them, 16 lines)
        seen |= {i for i in ids if find(g, NAMES["I%02X" % i])}
        check(not frames_ok(g), "frame of the key items, page 2 %s" % frames_ok(g))
        check(not any(find(g, NAMES["I%02X" % i]) for i in ids if i >= 0x16), "only key items there")
        check(seen == set(ids), "item menu: missing " + ", ".join(NAMES["I%02X" % i] for i in ids if i not in seen))
    # ---- gear in the equip lists, by a class that can wear it
    left = set(range(0x41, 0xC7))
    for cl in range(12):
        g = Game(classes="%d,0,0,0" % cl, level=20)
        for i in range(0x41, 0xC7):
            g.w(S["items"] + i, 1)
        g.press("start"), g.wait(60), g.press("down"), g.wait(8), g.press("down"), g.wait(8), g.press("a"), g.wait(12), g.press("a"), g.wait(90)
        for slot in range(5):
            h = g.clone()
            for _ in range(slot):
                h.press("down"), h.wait(8)
            h.press("a"), h.wait(40)
            for _ in range(6):
                left -= {i for i in left if find(h, NAMES["I%02X" % i])}
                h.press("right"), h.wait(30)
            check(not frames_ok(h), "frames of the equip screen, class %d slot %d %s" % (cl, slot, frames_ok(h)))
    check(not left, "equip lists: never seen " + ", ".join(NAMES["I%02X" % i] for i in left))
    # ---- spells
    for cls, base in (("4", 0), ("5", 4)):
        for off in (0, 1):
            g = Game(classes=cls + ",0,0,0", level=50)
            want = []
            for lv in range(8):
                for k in range(3):
                    v = base + 1 + (k + off) % 4
                    g.w(S["ch_spells"] + 4 * lv + k, v)
                    want.append(NAMES["S%02X" % (8 * lv + v - 1)])
            g.press("start"), g.wait(60), g.press("down"), g.wait(8), g.press("a"), g.wait(12), g.press("a"), g.wait(90)
            miss = [w for w in want if not find(g, w)]
            check(not miss and not frames_ok(g), "magic menu: %s %s" % (miss, frames_ok(g)))
            g.press("b"), g.wait(60), g.press("b"), g.wait(60)
            g.battle(0), g.wait(420), g.press("down"), g.wait(12), g.press("a"), g.wait(50)
            seen = set()
            for _ in range(3):
                seen |= {w for w in want if find(g, w)}
                g.press("right"), g.wait(30), g.press("right"), g.wait(50)
            check(seen == set(want), "battle magic: %s" % (set(want) - seen))
    # ---- shops: what they sell, whole
    for i in list(range(1, 0x46)):
        g = Game(classes="0,3,4,5", level=20, gold=60000)
        g.shop(i), g.wait(150)
        inv = [x for x in g.ram[S["item_box"]:S["item_box"] + 5]]
        inv = inv[:inv.index(0)] if 0 in inv else inv
        ty = g.r(S["shop_type"])
        if ty in (4, 5) or not inv:
            continue
        if ty not in (2, 3):
            g.press("a"), g.wait(60)
        miss = [w for w in [NAMES["S%02X" % (x - 1) if ty in (2, 3) else "I%02X" % x] for x in inv] if not find(g, w)]
        check(not miss and not frames_ok(g), "shop %d: %s %s" % (i, miss, frames_ok(g)))
    print("%s  t_names.py: %d checks, %d failed" % ("FAIL" if bad else "PASS", n, bad))
    sys.exit(bad > 0)


def box(g, k, tiles):
    """draw combat box k with this text, as the battle does"""
    a = 0x6D19 if k in (0, 2) else 0x6D24
    a = g.sym["btl_unfmtcbtbox_buffer"] + 0x20 * k
    for i, t in enumerate(tiles + [0]):
        g.w(a + i, t)
    jsr(g, "DrawCombatBox_L", k, a & 255, a >> 8)


def roster(g):
    jsr(g, "DrawRosterBox_L"), jsr(g, "DrawCommandBox_L")


def jsr(g, name, a=0, x=0, y=0):
    """run a routine that waits for frames: the return goes to a marker"""
    g.stop("WaitForVBlank_L"), L.nes_frame(g.h, 0), g.stop()
    L.nes_bankset(g.h, 0x0C)
    g.w(g.sym["prg_bank"], 0x0C), g.w(g.sym["battle_bank"], 0x0C)
    mark = g.sym["SwapPRG_L"]                     # any address nobody passes while a box is drawn: patched below
    g.a, g.x, g.y = a, x, y
    sp = g.sp
    here = 0x07F0
    g.w(here, 0x4C), g.w(here + 1, here & 255), g.w(here + 2, here >> 8)      # JMP *
    g.w(0x100 + sp, (here - 1) >> 8), g.w(0x100 + ((sp - 1) & 255), (here - 1) & 255)
    g.sp = (sp - 2) & 255
    g.pc = g.sym[name]
    for _ in range(80):
        L.nes_frame(g.h, 0)
        if g.pc == here:
            break
    else:
        raise RuntimeError(name + " does not come back")


if __name__ == "__main__":
    main()
