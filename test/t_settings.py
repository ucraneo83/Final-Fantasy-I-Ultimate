"""Config: the colour of the windows and the memory of the cursors, as in Dawn of Souls.   python3 test/t_settings.py [-v]"""
import unicodedata
from common import *

SHOTS = os.environ.get("SHOTS")
BAG = 0x6020
COLOURS = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 0, 15] + list(range(0x11, 0x1D))


def text(g, row, a=0, b=32):
    s = ""
    for t in g.nt[32 * row + a:32 * row + b]:
        s += (chr(65 + t - 0x8A) if 0x8A <= t < 0xA4 else chr(97 + t - 0xA4) if 0xA4 <= t < 0xBE else chr(48 + t - 0x80) if 0x80 <= t < 0x8A
              else {0xFF: " ", 0xC6: ":", 0xC0: ".", 0xBF: ",", 0xC5: "?", 0xC4: "!", 0xE0: "%", 0xBE: "'", 0xC2: "-"}.get(t, "#"))
    return s


def shot(g, name):
    if SHOTS:
        g.shot("%s/se_%s.png" % (SHOTS, name))


def press(g, *keys):
    for k in keys:
        g.step(k) if isinstance(k, int) else (g.press(k, 3, 3), g.step(20))


pal = lambda g, k: g.r(g.sym["cur_pal"] + k)
CONFIG = ("start", 90, "up", "up", "a", 70)


def game(**k):
    g = Game(**dict(dict(classes="0,3,4,5", level=30, spells="all", gold=5000), **k))
    for i in range(0x16, 0x32):
        g.w(BAG + i, 3)
    for i in (1, 2, 3, 0x0A):
        g.w(BAG + i, 1)
    return g


# ---- the page
g = game()
S = g.sym
press(g, *CONFIG)
rows = [text(g, r, 4, 29).rstrip(" #") for r in (7, 9, 11, 13, 15)]
check(rows == ["Dash           Hold B", "Cursor         Default", "Battle speed   1", "Window color   1", "Bestiary"], "the page: %s" % rows)
shot(g, "page")
press(g, "down", "down", "down")
seen = []
for n in range(27):
    seen.append((text(g, 13, 19, 25).strip(), [pal(g, k) for k in (2, 6, 10, 14)], g.r(S["cfg_color"])))
    if n in (5, 13, 24):
        shot(g, "colour%d" % n)
    press(g, "right")
check(seen == [(str(n % 26 + 1), [COLOURS[n % 26]] * 4, n % 26) for n in range(27)], "26 colours, one after the other, and from the front again")
check(bytes(g.pal[k] for k in (2, 6, 10, 14)) == bytes([COLOURS[1]] * 4) if hasattr(g, "pal") else True, "shown at once")
press(g, "left", "left")
check(g.r(S["cfg_color"]) == 25, "to the left: the last one")
for _ in range(10):
    press(g, "left")
check(g.r(S["cfg_color"]) == 15, "colour 16")
want = COLOURS[15]
# ---- everywhere there are windows
press(g, "b", 40)
check([pal(g, k) for k in (2, 6, 10, 14)] == [want] * 4 and g.badvram[0] == 0, "the main menu")
shot(g, "menu")
for n, k in (("Items", ()), ("Magic", ("down", "down")), ("Equip", ("down", "down")), ("Status", ("down", "down"))):
    pass
h = g.clone()
press(h, "a", 70)
check(pal(h, 14) == want, "items")
press(h, "b", 40, "down", "down", "down", "down", "a", 120)
check(pal(h, 14) == want, "the order of the party")
press(h, "b", 200)
press(g, "down", "down", "down", "down", "down", "down", "a", 70, "a", 60, "a", 200, "b", 60, "b", 150)
q = Game(sav=battery(g))
check(q.r(S["cfg_color"]) == 15 and q.r(S["save_mark"] + 3) == 4, "saved and loaded")
press(q, "start", 90)
check([pal(q, k) for k in (2, 6, 10, 14)] == [want] * 4, "and the menu of the loaded game has it")
press(q, "b", 150)
q.shop(1), q.step(200)
check(pal(q, 14) == want, "a shop")
shot(q, "shop")
bad = []
import soul
for m in range(8):                                  # the texts on the maps, outside and in the rooms
    h = Game(sav=battery(g))
    h.warp(m), h.wait(200)
    if not h.r(S["mapflags"]) & 1 or pal(h, 14) != want or pal(h, 0x2E) != want:
        bad.append(m)
check(not bad, "the windows on the maps: %s" % bad)
h = Game(sav=battery(g))
h.warp(1), h.wait(200)
ob = soul.objects(h)
who = min(ob, key=lambda p: len(soul.way(h, p, True)[0] or 99 * " "))
soul.walk(h, who, beside=True), h.press("a"), h.wait(60)
shot(h, "talk")
check(pal(h, 14) == want and h.badvram[0] == 0, "somebody talks")
for v in (26, 255):                                 # (never written)
    h = Game(classes="0,3,4,5", level=5)
    h.w(S["cfg_color"], v)
    press(h, "start", 90)
    check(pal(h, 14) == 1, "%d there: blue" % v)

# ---- the party of a new game: what each class is good at, in the words of the user's Dawn of Souls ROM
GBA = open(os.path.expanduser("~/ff1-roms/ff12dos.gba"), "rb").read()
want = []
for k in range(6):
    p = int.from_bytes(GBA[0x1E1690 + 4 * k:0x1E1694 + 4 * k], "little") & 0xFFFFFF
    want.append(unicodedata.normalize("NFKC", GBA[p:GBA.find(b"\0", p)].decode("cp932")).replace("\u2212", "-").split("\n"))
h = Game(sav=False)
h.step(300), press(h, "start", 100, "a", 150)
told = lambda: [text(h, 14, 5, 27).rstrip(), text(h, 15, 5, 27).rstrip()]
got = []
for k in range(6):
    got.append(told())
    press(h, "b", 20)
check(got == want and told() == want[0], "each class: %s" % [a for a in got if a not in want])
shot(h, "party")
other = []
for k in ("right", "down", "left", "up"):
    press(h, k, 10)
    other.append(told())
check(other == [want[k] for k in (1, 3, 2, 0)], "and for each of the four")
check(h.badvram[0] == 0, "no writes to the screen at a wrong time")

# ---- the cursors
MAIN = lambda g: g.r(S["cursor"])


def menus(g):
    """what the cursors do: (main menu reopened, after Status, the character again, the item list, its kind, the slot, the spell)"""
    out = []
    press(g, "start", 90, "down", "down", "down")                   # Status; the menu closed and opened
    press(g, "b", 150, "start", 90)
    out.append(MAIN(g))
    press(g, *["down"] * (3 - MAIN(g)), "a", 20, "down", "a", 60, "b", 60)      # the third one (they stand two by two)
    out.append(MAIN(g))
    press(g, *["down"] * (3 - MAIN(g)), "a", 20)
    out.append(MAIN(g))
    press(g, "b", 20)
    out.append(MAIN(g))                                             # (escaped)
    press(g, *["up"] * MAIN(g), "a", 80, "right", *["down"] * 4, "b", 60)              # items: number 21
    out.append(MAIN(g))
    press(g, *["up"] * MAIN(g), "a", 80)
    out.append(MAIN(g))
    page = text(g, 6) + text(g, 7) + text(g, 8)
    press(g, "select", 80)
    out.append(MAIN(g))
    press(g, "down", "down", "b", 60, *["up"] * 0, "a", 80)
    out += [g.r(S["il_mode"]), MAIN(g)]
    press(g, "b", 60)
    press(g, *["down"] * (2 - MAIN(g)), "a", 20, "a", 80, "down", "down", "down", "b", 60)  # Equip: slot 4
    press(g, *["down"] * (2 - MAIN(g)), "a", 20, "a", 80)
    out.append(g.r(S["u_slot"]))
    press(g, "b", 60, *["up"] * MAIN(g), "down", "a", 20)
    press(g, *["down"] * (MAIN(g) != 2), "a", 80, "down", "down", "right", "b", 60)          # Magic of the third
    press(g, *["up"] * MAIN(g), "down", "a", 20)
    press(g, *["down"] * (MAIN(g) != 2), "a", 80)
    out.append(MAIN(g))
    return out, page


g = game()
out, page = menus(g)
check(out == [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0], "Default: always at the top: %s" % out)
check(g.badvram[0] == 0, "no writes to the screen at a wrong time")
g = game()
press(g, *CONFIG, "down", "right", "b", 60, "b", 120)
check(g.r(S["cfg_flags"]) & 2, "Memory")
out, page = menus(g)
check(out == [3, 3, 2, 3, 0, 20, 0, 1, 2, 3, 9], "Memory: main menu, character, item, key item, slot and spell as they were: %s" % out)
check(g.badvram[0] == 0, "no writes to the screen at a wrong time")
h = Game(sav=battery(g))
# what is in the list there is what the screen shows
g = game()
g.w(S["cfg_flags"], 2)
press(g, "start", 90, "a", 80, "right", "down", "b", 60, "a", 80)
name = {l[:3]: l[4:].rstrip("\n") for l in open(os.path.join(ROOT, "src/gba/names_plain.txt"))}
c = MAIN(g)
item = g.r(S["u_list"] + c)
check(c == 17 and any(name["I%02X" % item] in text(g, r) for r in range(4, 24)), "the page of the item is there: %s" % name["I%02X" % item])
shot(g, "page2")
press(g, "b", 60, "b", 100)
for i in range(0x16, 0x32):                         # the list is shorter now
    g.w(BAG + i, 0)
g.w(BAG + 0x16, 1)
press(g, "start", 90, "a", 80)
check(MAIN(g) == 0 and g.r(S["u_list"]) == 0x16, "a shorter list: the first one")
g.press("a"), g.step(60)
check(g.badvram[0] == 0, "and it can be used")
for v in (0x55, 0xFF):                              # memory that was never written
    g = game()
    g.w(S["cfg_flags"], 2)
    for k in range(6):
        g.w(S["mem_menu"] + k, v)
    press(g, "start", 90)
    a = MAIN(g)
    press(g, "a", 80)
    b = MAIN(g)
    press(g, "b", 60, "down", "down", "a", 20)
    c = MAIN(g)
    press(g, "a", 80)
    check(a < 7 and b < 32 and c < 4 and g.r(S["u_slot"]) < 5 and g.badvram[0] == 0, "never written (%02X): %s" % (v, (a, b, c, g.r(S["u_slot"]))))
# a character without that spell: the first one he has
g = game(classes="0,3,4,5")
g.w(S["cfg_flags"], 2), g.w(S["mem_menu"] + 5, 31)
press(g, "start", 90, "down", "a", 20, "down", "a", 80)
check(MAIN(g) == 0, "no spell there: the first one (%d)" % MAIN(g))
done()
