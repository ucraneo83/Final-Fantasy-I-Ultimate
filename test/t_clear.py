"""After THE END: Game Clear data as in Dawn of Souls, and the new game that keeps the bestiary.   python3 test/t_clear.py [-v]
Chaos is fought and the whole ending runs; then the file screen, the title, a new party."""
import random
from common import *

SHOTS = os.environ.get("SHOTS")
FILE = lambda b, k: b[0x400 + 667 * k:0x400 + 667 * (k + 1)]


def text(g, row, a=0, b=32):
    s = ""
    for t in g.nt[32 * row + a:32 * row + b]:
        s += (chr(65 + t - 0x8A) if 0x8A <= t < 0xA4 else chr(97 + t - 0xA4) if 0xA4 <= t < 0xBE else chr(48 + t - 0x80) if 0x80 <= t < 0x8A
              else {0xFF: " ", 0xC6: ":", 0xC0: ".", 0xBF: ",", 0xC5: "?", 0xC4: "!", 0xE0: "%", 0xBE: "'", 0xC2: "-"}.get(t, "#"))
    return s


head = lambda g: (text(g, 2, 3, 30).rstrip(" #"), text(g, 3, 3, 30).rstrip(" #"))
place = lambda g, k: text(g, 7 + 8 * k, 3, 20).strip(" #")
beasts = lambda g: bytes(g.r(g.sym["bestiary"] + k) for k in range(25))


def shot(g, name):
    if SHOTS:
        g.shot("%s/cl_%s.png" % (SHOTS, name))


def press(g, *keys):
    for k in keys:
        g.step(k) if isinstance(k, int) else (g.press(k, 3, 3), g.step(20))


def ended(files):
    """Chaos is fought, and the ending runs to THE END.  files: how many saved games there are before"""
    g = Game(level=50, classes="0,2,3,5", weapons="0:39*,2:38*,3:25*", spells="all", gold=4321)
    S = g.sym
    for c in range(4):
        for k in range(5):
            g.w(0x6110 + 64 * c + k, 99)
        g.w16(0x610A + 64 * c, 999), g.w16(0x610C + 64 * c, 999)
    for k in (0, 3, 9, 130, 194):
        g.w(S["bestiary"] + k // 8, g.r(S["bestiary"] + k // 8) | 1 << k % 8)
    for k in range(files):
        g.w(0x601C, 10 + k)                         # (three games that can be told apart)
        press(g, "start", 90, "up", "a", 70, *["down"] * ((k + 1 - max(g.r(S["cur_file"]), 1)) % 3), "a", 200, "a", 100, "b", 80, "b", 100)
    g.w(S["respondrate"], 7)
    g.warp(1), g.wait(200)                          # (the ending comes only after a battle inside of a map)
    g.w(S["btlformation"], 0x7B), g.w(S["tileprop"], 0x20)
    end = g.trap("DrawFancyTheEndGraphic")
    g.hits()
    for n in range(120000):
        g.hold("a" if n % 10 < 4 else ""), g.step()
        if n % 50 == 0 and g.bank == 0x0C:
            for c in range(4):
                g.w16(0x610A + 64 * c, 999), g.w(0x6101 + 64 * c, 0)
            if 1 < g.r16(S["btl_enemystats"] + S["en_hp"]) < 60000:
                g.w16(S["btl_enemystats"] + S["en_hp"], 1)
        if any(h[0] == end for h in g.hits()):
            break
    check(n < 119999, "Chaos is beaten, THE END (%d frames)" % n)
    g.hold(""), g.step(3000)
    return g


g = ended(2)
S = g.sym
b = beasts(g)
check({k for k in range(200) if b[k // 8] >> k % 8 & 1} == {0, 3, 9, 127, 130, 194}, "Chaos is in the bestiary, and those of before")
sav = battery(g)
f0, f1 = FILE(sav, 0), FILE(sav, 1)
shot(g, "end")
x = g.nt[:]
g.step(600)
check(g.nt[:] == x and g.badvram[0] == 0, "THE END stays as long as nothing is pressed")
press(g, "a", 200)
check(head(g) == ("Game Clear data starts a", "new game, bestiary intact."), "what it is: %s" % (head(g),))
shot(g, "info")
press(g, "a", 20)
check(head(g) == ("Save Game Clear data?", "A: save   B: no"), "the question: %s" % (head(g),))
check([place(g, k) for k in (0, 1)] == ["World Map"] * 2 and "Empty" in text(g, 24), "the three files: %s" % [place(g, k) for k in range(3)])
shot(g, "ask")
# no
h = g.clone()
press(h, "b", 20)
check(head(h) == ("Not saved. Return to title?", "A: yes   B: no"), "No: %s" % (head(h),))
shot(h, "no")
q = h.clone()
press(q, "b", 60, "a", 20)
check(head(q)[0] == "Save Game Clear data?", "B: it asks again")
press(h, "a", 200)
check(battery(h) == sav and "New Game" in "".join(text(h, r) for r in range(30)), "A: the title; the files are as they were")
# over a game: it asks, whichever it is
for k in range(2):
    h = g.clone()
    n = (k + 1 - h.r(S["cur_file"])) % 3
    press(h, *["down"] * n, "a", 20)
    check(head(h)[0] == "Something is in this file.", "file %d: %s" % (k + 1, head(h)[0]))
    press(h, "b", 20)
    check(head(h)[0] == "Save Game Clear data?" and battery(h) == sav, "B: another one")
# into the third
n = (3 - g.r(S["cur_file"])) % 3
press(g, *["down"] * n, "a", 40)
new = battery(g)
check(FILE(new, 0) == f0 and FILE(new, 1) == f1 and FILE(new, 2) != FILE(sav, 2), "into the empty file; the others are as they were")
check(place(g, 2) == "Game Clear" and head(g)[0] == "Game saved.", "it says so: %s, %s" % (head(g)[0], place(g, 2)))
shot(g, "saved")
press(g, "a", 200)
check("New Game" in "".join(text(g, r) for r in range(30)) and g.badvram[0] == 0, "then the title")

# ---- switched on again: this file leads to a new party


def party(g):
    """the party screen: a name for each, and off it goes"""
    for c in range(4):
        g.press("select"), g.step(30), g.press(("right", "down", "left", "up")[c]), g.step(30)
    g.press("start"), g.step(60), g.press("a"), g.step(200)
    return g


class Switched(Game):
    def go_on(s):
        s.step(120), s.press("start"), s.step(60)      # (past the film, to the menu of the title)


def new_game(sav, k=None):
    """New Game, or file k with Game Clear data"""
    g = Switched(sav=sav)
    if k is None:
        press(g, "down", "a", 150)
    else:
        press(g, "a", 60, *["down"] * k)
        if k == 2:
            check(place(g, 2) == "Game Clear", "the list of files says it: %s" % place(g, 2))
            shot(g, "load")
        press(g, "a", 150)
    return party(g)


a, c = new_game(new), new_game(new, 2)
shot(c, "new")
names = lambda g: [bytes(g.r(0x6102 + 64 * i + j) for j in range(4)) for i in range(4)]
check(not any(beasts(a)) and beasts(c) == b, "New Game: an empty bestiary; Game Clear data: the bestiary of before")
same = lambda g: bytes(v for i, v in enumerate(g.wram[:0x400]) if not (0x100 <= i < 0x200 and 2 <= i % 64 < 6) and not 0xF5 <= i < 0xFB)
diff = [hex(0x6000 + i) for i in range(0x400) if a.wram[i] != c.wram[i]]
check(same(a) == same(c), "all the rest is the same as in any new game: differs at %s" % diff[:12])
check(c.r24(0x601C) == 500 and c.r(S["cur_file"]) == 0 and c.r(S["u_clear"]) == 0 and not c.r(S["cfg_flags"]) & 0x80, "500 gil, no file yet")
check(FILE(battery(c), 2) == FILE(new, 2), "the file is still there")
x = c.r(S["ow_scroll_x"]), c.r(S["ow_scroll_y"])
c.hold("down"), c.step(60), c.hold(""), c.step(30)
check((c.r(S["ow_scroll_x"]), c.r(S["ow_scroll_y"])) != x, "and off it goes")
# saved over the Game Clear data: it warns
press(c, "start", 90, "up", "a", 90, "down", "down", "a", 20)
check(head(c)[0] == "This is Game Clear data.", "saving there warns: %s" % head(c)[0])
shot(c, "warn")
press(c, "a", 200, "b", 80, "b", 100)
d = Switched(sav=battery(c))
press(d, "a", 60, "down", "down", "a", 200)
check(beasts(d) == b and names(d) == names(c) and d.r24(0x601C) == 500 and d.r(S["mapflags"]) & 1 == 0 and d.r(S["cur_file"]) == 3, "a normal game now: loaded, with the bestiary")

# ---- the title does not go straight to a new game by itself
for v in (0x5A, 0xFF):
    raw = bytearray(battery(c))
    raw[S["u_clear"] - 0x6000] = v
    h = Switched(sav=bytes(raw))
    check("New Game" in "".join(text(h, r) for r in range(30)), "battery memory with %02X there: the title comes" % v)

# ---- his page in the bestiary
g = Game(level=20, classes="0,3,4,5")
for k in range(25):
    g.w(S["bestiary"] + k, 0xFF)
press(g, "start", 90, "up", "up", "a", 70, "down", "down", "down", "a", 90)
check("195 of 195" in text(g, 2), "the list: %s" % text(g, 2).strip(" #"))
press(g, *["right"] * 7, *["down"] * 15, "a", 90)
page = " ".join(text(g, r) for r in range(30))
check(g.r(S["bs_cur"]) == 127 and "Chaos" in page and "20000" in page and g.badvram[0] == 0, "Chaos, 20000 HP")
shot(g, "chaos")
q = Game(level=50)
q.battle(0x7B), q.step(400)
shot(q, "battle")
want = {(x, y): q.nt[32 * (6 + y) + 2 + x] for x in range(14) for y in range(12)}
got = {(x, y): g.nt[32 * (2 + y) + 2 + x] for x in range(14) for y in range(12)}
check(want == got, "the same picture as in the battle: %d of 168" % sum(want[k] == got[k] for k in want))
for x, n in ((4, 128), (2, 126)):
    h = g.clone()
    press(h, "right" if x == 4 else "left", 60)
    check(h.r(S["bs_cur"]) == n and h.badvram[0] == 0, "on to entry %d" % (n + 1))
for x in (a, c, d, g):
    check(x.badvram[0] == 0, "no writes to the screen at a wrong time: %s" % (x.badvram,))
done()
