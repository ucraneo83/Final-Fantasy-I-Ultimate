"""The world map (B and SELECT) with the names of the places, as in Dawn of Souls.   python3 test/t_worldmap.py [-v]"""
import struct
import unicodedata
from common import *
sys.path.insert(0, os.path.join(ROOT, "tools"))
from story import World

SHOTS = os.environ.get("SHOTS")
GBA = open(os.path.expanduser("~/ff1-roms/ff12dos.gba"), "rb").read()


def gba_names():
    """the 29 names, out of the user's Dawn of Souls ROM"""
    out, a = [], 0x1DC4C8
    z = lambda a: unicodedata.normalize("NFKC", GBA[a:GBA.find(b"\0", a)].decode("cp932")).replace("\u2019", "'").replace("\n", " ")
    while len(out) < 25:
        if GBA[a] == 0:
            a += 1
            continue
        out.append(z(a))
        a = GBA.find(b"\0", a) + 1
    return out + [z(struct.unpack_from("<I", GBA, 0x220D78 + 4 * k)[0] & 0xFFFFFF) for k in range(4)]


NAMES = gba_names()
TITLE = [[0x16, 0x26, 0x2F, 0x40, 0x45, 0x48, 0x49, 0x50], [0x54, 0x55, 0x56, 0x57, 0x58, 0x59, 0x60, 0x61],
         [0x64, 0x65, 0x66, 0x67, 0x68, 0x69, 0x6A, 0x7B, 0x7C, 0x7F, 0x8F, 0x90], [0x91, 0xA0, 0xA7, 0xAA, 0xB0, 0xB8, 0xB9, 0xBA, 0xC0, 0xC2, 0xC9, 0xEF]]
FONT = open(os.path.join(ROOT, "build/u/ff1-ult.bin"), "rb").read()[0x24000:]
GLYPH = {bytes(FONT[16 * t:16 * t + 8]): t for t in [*range(0x80, 0x8A), *range(0x8A, 0xBE), 0xBE, 0xC2, 0xFF]}


def title(g):
    """what the title says now (read from the pictures themselves), or None if it is the game's name"""
    out = []
    for row in TITLE:
        s = ""
        for t in row:
            p = bytes(g.chr[16 * t:16 * t + 16])
            k = GLYPH.get(p[8:])
            if any(p[:8]) or k is None:
                return None
            s += " " if k == 0xFF else chr(65 + k - 0x8A) if 0x8A <= k < 0xA4 else chr(97 + k - 0xA4) if 0xA4 <= k < 0xBE else "'" if k == 0xBE else "-" if k == 0xC2 else chr(48 + k - 0x80)
        out.append(s)
    return out


def shot(g, name):
    if SHOTS:
        g.shot("%s/wm_%s.png" % (SHOTS, name))


def open_map(g):
    g.hold("b"), g.step(6), g.hold("b+select"), g.step(4), g.hold(""), g.step(700)


def around(g, key="right", limit=40):
    """all entries, until it is the first again: [(name, x, y of the mark)]"""
    out = []
    for _ in range(limit):
        g.press(key, 3, 40)
        t = title(g)
        if t is None:
            return out + [None]
        for _ in range(20):                                 # (the mark blinks)
            if g.oam[0xFC] < 0xEF:
                break
            g.step(1)
        name = " ".join(x.strip() for x in t if x.strip())
        out.append((name, g.oam[0xFF], g.oam[0xFC]))
        if name == "Current Position":
            break
    return out


g = Game(level=20, classes="0,3,4,5")
S = g.sym
open_map(g)
check(title(g) is None, "first the title of the game")
shot(g, "first")
got = around(g)
check([n for n, *_ in got] == ["Current Position"], "nothing seen yet: %s" % got)
g.press("a", 3, 200)
check(g.r(S["mapflags"]) & 1 == 0 and g.badvram[0] == 0, "back on the world")

# ---- each place on foot into it: from then on it is in the list
W = World(g)
mark = lambda x, y: (x // 2 + 0x3D, y // 2 + 0x34)
tiles = {}
for n, e in enumerate(W.entr[:32]):
    for t in W.owtele.get(n, ()):
        tiles.setdefault(e[0], []).append(t)
order = [9, 2, 6, 5, None, 4, 8, 0, 10, 1, 3, 7, 13, 12, 60, 14, 21, 15, 11, 18, 16, 19, 22, 20, 23]
for i, m in enumerate(order):
    h = Game(level=20, classes="0,3,4,5")
    if m is None:
        h.w(S["entering_shop"], 1), h.w(S["shop_id"], 70), h.step(250)
        for _ in range(6):
            h.press("b", 3, 40)
        h.step(200)
    else:
        n = next(k for k, e in enumerate(W.entr) if e[0] == m)
        h.warp(n), h.wait(200)
        if h.r(S["cur_map"]) != m or not h.r(S["mapflags"]) & 1:
            check(False, "map %d not entered" % m)
            continue
        h.w(S["ow_scroll_x"], 146), h.w(S["ow_scroll_y"], 158)
        h.w(S["game_flags"], h.r(S["game_flags"]))
        k = h.r(S["game_flags"] + m)
        if not k & 8:
            check(False, "%s: not marked" % NAMES[i])
    seen = [k for k in range(61) if h.r(S["game_flags"] + k) & 8]
    check(seen == ([0x3D] if m is None else [m]) if m is not None else h.r(S["game_flags"] + 0x3D) & 8, "%s: %s" % (NAMES[i], seen))
# all of them at once, with the ships
for k in [m if m is not None else 0x3D for m in order] + [0x80, 0x86, 0x93, 0xA8]:
    g.w(S["game_flags"] + k, g.r(S["game_flags"] + k) | 8)
for n, v in dict(ship_vis=1, ship_x=210, ship_y=153, airship_vis=1, airship_x=128, airship_y=82).items():
    g.w(S[n], v)
open_map(g)
got = around(g)
check([n for n, *_ in got] == ["Ship", "Airship"] + NAMES + ["Current Position"], "the list of Dawn of Souls: %s" % [a for a in zip([n for n, *_ in got], ["Ship", "Airship"] + NAMES) if a[0] != a[1]])
at = {n: (x, y) for n, x, y in got}
check(at["Ship"] == mark(210, 153) and at["Airship"] == mark(128, 82), "ship and airship: %s" % [at["Ship"], at["Airship"]])
CAVES = [(134, 141), (95, 60), (98, 162), (204, 179)]
wrong = [NAMES[i] for i, m in enumerate(order) if m is not None and at[NAMES[i]] not in {mark(*t) for t in tiles[m] + tiles.get(17 if m == 16 else m, [])}]
wrong += [NAMES[25 + i] for i, c in enumerate(CAVES) if at[NAMES[25 + i]] != mark(*c)]
check(not wrong and at["Caravan"] == mark(29, 49), "the mark is at the place: %s" % wrong)
check(g.oam[0xFC] == 0xF8, "no second mark for the party's own place")
for k in ("right",) * 7 + ("left",) * 2:
    g.press(k, 3, 40)
shot(g, "name1")
back = around(g, "left")
check([n for n, *_ in back][:4] == ["Elfheim", "Elven Castle", "Airship", "Ship"], "to the left: the way back: %s" % [n for n, *_ in back][:4])
g.press("up", 3, 40)
check(" ".join(x.strip() for x in title(g) if x.strip()) == NAMES[-1], "up: the last one: %s" % title(g))
shot(g, "name2")
g.press("down", 3, 40), g.press("down", 3, 40)
check("Ship" in title(g)[2], "down: the next ones")
check(all(len(x) == 12 for x in title(g)[2:]) and title(g)[0].strip() == "", "in the middle")
for _ in range(200):
    g.step(1)
check(g.badvram[0] == 0, "no writes to the screen at a wrong time: %s" % (g.badvram,))
g.press("b", 3, 200)
x = g.r(S["ow_scroll_y"])
g.hold("down"), g.step(60), g.hold(""), g.step(20)
check(g.r(S["ow_scroll_y"]) != x and g.badvram[0] == 0, "B: back on the world, and on")
# only what was seen; kept in the save
g = Game(level=20, classes="0,3,4,5")
g.w(S["game_flags"] + 0, g.r(S["game_flags"]) | 8), g.w(S["game_flags"] + 22, g.r(S["game_flags"] + 22) | 8)
for k in ("start", 90, "up", "a", 90, "a", 80, "a", 60, "b", 150):
    g.step(k) if isinstance(k, int) else (g.press(k), g.step(12))
h = Game(sav=battery(g))
open_map(h)
got = [n for n, *_ in around(h)]
check(got == ["Cornelia", "Marsh Cave", "Current Position"], "saved and loaded: %s" % got)
done()
