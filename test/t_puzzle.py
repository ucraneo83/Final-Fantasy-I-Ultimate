"""The 15 Puzzle of the ship, played like a player: asked for, solved by moves of the pad, with clock, records, prizes and the
save.   python3 test/t_puzzle.py [-v]      (what Dawn of Souls does: src/ult_puzzle.inc)"""
from collections import deque
from common import *

BAG = 0x6020
R = os.environ.get("SHOTS")
GBA = open(os.path.expanduser("~/ff1-roms/ff12dos.gba"), "rb").read()


def lists():
    """the prizes out of the user's Dawn of Souls ROM: four lists of item numbers of ours, 0 = 100 gil"""
    out = []
    for k in range(4):
        p = int.from_bytes(GBA[0x1DC318 + 4 * k:0x1DC31C + 4 * k], "little") & 0xFFFFFF
        n = GBA[p]
        out.append([0 if GBA[p + 3 + 2 * i] == 0x10 else GBA[p + 2 + 2 * i] + 0x15 for i in range(n)])
    return out


PRIZES = lists()
NAMES = {l[:3]: l[4:].rstrip("\n") for l in open(os.path.join(ROOT, "src/gba/names_plain.txt"))}


def text(g, row, a=0, b=32):
    """a line of the screen as letters"""
    s = ""
    for t in g.nt[32 * row + a:32 * row + b]:
        s += (chr(65 + t - 0x8A) if 0x8A <= t < 0xA4 else chr(97 + t - 0xA4) if 0xA4 <= t < 0xBE else chr(48 + t - 0x80) if 0x80 <= t < 0x8A
              else {0xFF: " ", 0xC6: ":", 0xC0: ".", 0xC5: "?", 0xC4: "!", 0xE0: "%", 0xBE: "'", 0xC2: "-"}.get(t, "#"))
    return s


def ship(**k):
    """on the ship, out at sea"""
    g = Game(**dict(dict(classes="0,3,4,5", level=20, gold=1000), **k))
    S = g.sym
    for n, v in dict(vehicle=4, vehicle_next=4, ship_vis=1, ship_x=98, ship_y=164, ow_scroll_x=98 - 7, ow_scroll_y=164 - 7).items():
        g.w(S[n], v)
    for q in ("start", 90, "b", 150):           # (the menu, so that the sea around is drawn)
        g.step(q) if isinstance(q, int) else (g.press(q), g.step(12))
    return g


def keys(g, n=23, a=True):
    g.hold("a" if a else ""), g.step(6)
    for _ in range(n):
        g.hold("a+b" if a else "b"), g.step(3), g.hold("a" if a else ""), g.step(3)
    g.hold(""), g.step(150)


asked = lambda g, what="Play": what + " 15 Puzzle?" in text(g, 13)
board = lambda g: [g.r(g.sym["puzzle"] + i) for i in range(16)]
time_ = lambda g: g.r24(0x6C00)
best = lambda g: [g.r24(g.sym["pz_best"] + 3 * i) for i in range(3)]
count = lambda g: (g.r16(g.sym["pz_won"]), g.r16(g.sym["pz_played"]))
clock = lambda t: "%02d:%02d.%02d" % (t // 3600, t // 60 % 60, t % 60 * 100 // 60)
DONE = list(range(1, 16)) + [0]


def solution(b):
    """moves of the empty place (-1, 1, -4, 4), one group of pieces after the other"""
    path, fixed = [], set()
    for group in ((1, 2), (3, 4), (5, 6), (7, 8), (9, 13), (10, 14), (11, 12, 15)):
        first = (b.index(0),) + tuple(b.index(n) for n in group)
        seen, todo = {first: None}, deque([first])
        while todo:
            s = todo.popleft()
            if all(s[k + 1] == n - 1 for k, n in enumerate(group)):
                break
            e = s[0]
            for d in (-1, 1, -4, 4):
                q = e + d
                if not 0 <= q < 16 or d in (-1, 1) and q // 4 != e // 4 or q in fixed:
                    continue
                t = (q,) + tuple(e if p == q else p for p in s[1:])
                if t not in seen:
                    seen[t] = s, d
                    todo.append(t)
        else:
            return None
        way = []
        while seen[s]:
            s, d = seen[s]
            way.append(d)
        for d in way[::-1]:
            e = b.index(0)
            b[e], b[e + d] = b[e + d], 0
        path += way[::-1]
        fixed |= {n - 1 for n in group}
    if b[15] != 0:
        path += [15 - b.index(0)] if 15 - b.index(0) in (1, 4) else []
    return path


def cursor_to(g, q):
    """the pad, until the cursor is on slot q"""
    S = g.sym
    for _ in range(20):
        c = g.r(S["cursor"])
        if c == q:
            return True
        b, best_ = board(g), None
        seen, todo = {c: []}, deque([c])
        while todo:                                 # (the cursor goes over the empty place)
            x = todo.popleft()
            if x == q:
                break
            for k, d in (("right", 1), ("left", -1), ("down", 4), ("up", -4)):
                y = (x + d) & 15
                if b[y] == 0:
                    y = (y + d) & 15
                if y not in seen:
                    seen[y] = seen[x] + [k]
                    todo.append(y)
        for k in seen[q]:
            g.press(k, 2, 2)
    return False


def move(g, d):
    """the piece beside the empty place comes to it"""
    b = board(g)
    e = b.index(0)
    if not cursor_to(g, e + d):
        return False
    g.press("a", 2, 14)
    b[e], b[e + d] = b[e + d], 0
    return board(g) == b


def solve(g):
    for d in solution(board(g)):
        if not move(g, d):
            return False
    return True


def almost(g):
    """harness: all but the last piece in place"""
    b = list(range(1, 15)) + [0, 15]
    for i, v in enumerate(b):
        g.w(g.sym["puzzle"] + i, v)
    g.w(g.sym["cursor"], 15)
    g.step(3)


def shot(g, name):
    if R:
        g.shot("%s/pz_%s.png" % (R, name))


# ---- how it is asked for
for v, n, a, want in ((4, 23, True, True), (4, 22, True, False), (4, 23, False, False), (1, 23, True, False), (2, 23, True, False)):
    g = ship()
    if v != 4:
        g.w(g.sym["vehicle"], v), g.w(g.sym["vehicle_next"], v), g.w(g.sym["ship_vis"], 0)
    keys(g, n, a)
    check(asked(g) == want, "vehicle %d, B %d times%s: %s" % (v, n, " with A held" if a else "", "the puzzle" if want else "nothing"))
g = ship()
S = g.sym
keys(g)
check(best(g) == [1800, 3600, 7200] and count(g) == (0, 0), "a new game's records: %s" % best(g))
check(text(g, 3, 12, 29) == "Time     00:00.00" and g.r(S["tune_on"]) and g.r16(S["t_base"]) == S["Tune8"], "the clock at 0, the song of the bridge")
check(all(g.oam[4 * i] >= 0xEF for i in range(4, 64)), "no pieces while it asks")
shot(g, "ask")
h = g.clone()
h.press("down", 3, 10), h.press("a", 3, 200)
check(h.r(S["puzzle"]) != 1 and not asked(h) and h.r(S["vehicle"]) == 4 and count(h) == (0, 0), "No: back on the ship, not counted")
sailed = []
for d in ("left", "right", "up", "down"):
    q = h.clone()
    x = q.r(S["ow_scroll_x"]), q.r(S["ow_scroll_y"])
    q.hold(d), q.step(40), q.hold(""), q.step(30)
    sailed.append((q.r(S["ow_scroll_x"]), q.r(S["ow_scroll_y"])) != x and q.badvram[0] == 0)
check(any(sailed), "and it sails on %s" % sailed)
h = g.clone()
h.press("b", 3, 200)
check(not asked(h) and h.r(S["vehicle"]) == 4, "B: the same")

# ---- the pieces are mixed: always solvable, always another way
seen = set()
for k in range(12):
    h = g.clone()
    h.step(7 * k + 1), h.press("a", 3, 60)
    b = board(h)
    check(sorted(b) == list(range(16)) and b != DONE and solution(b[:]) is not None, "mixed: %s" % b)
    seen.add(tuple(b))
check(len(seen) == 12, "each time another one (%d)" % len(seen))

# ---- a whole game
g.press("a", 3, 60)
check(count(g) == (0, 1) and 0 < time_(g) < 70, "Yes: played once, the clock runs")
shot(g, "play")
t = time_(g)
g.step(100)
check(time_(g) - t == 100 and text(g, 3, 21, 29) in (clock(time_(g)), clock(time_(g) - 1)), "60 to the second: %s" % text(g, 3, 21, 29))
on = [i for i in range(64) if g.oam[4 * i] < 0xE0]
check(len(on) == 60, "15 pieces")
b = board(g)
red = {i for i in range(16) if b[i] == i + 1}
check({i for i in range(16) if b[i] and g.oam[16 * i + 2] & 3 == 0} == red, "red are only those in their place: %s" % sorted(red))
g.press("start", 3, 20)
t = time_(g)
g.step(60)
rows = [text(g, r, 12, 29) for r in range(5, 12)]
check(time_(g) == t and rows == ["1st      00:30.00", "2nd      01:00.00", "3rd      02:00.00", " " * 17, "Times Won       0", "Times Played    1", "Win Rate       0%"],
      "START: the best times, the clock stands still: %s" % rows)
shot(g, "best")
g.press("a", 3, 20)
check(all(text(g, r, 12, 29).strip() == "" for r in range(5, 12)) and time_(g) > t and board(g) == b, "A: it goes on")
g.press("b", 3, 20)
t = time_(g)
g.step(50)
check(asked(g, "Exit") and time_(g) == t and all(g.oam[4 * i] >= 0xEF for i in range(4, 64)), "B: does one want to stop?  The pieces are hidden, the clock stands")
shot(g, "exit")
h = g.clone()
g.press("a", 3, 20)
check(not asked(g, "Exit") and board(g) == b and time_(g) > t, "No is the first answer: on it goes")
h.press("up", 3, 10), h.press("a", 3, 200)
check(h.r(S["vehicle"]) == 4 and count(h) == (0, 1) and not asked(h), "Yes: back on the ship")
bag = [g.r(BAG + i) for i in range(0xC7)]
n = len(solution(board(g)))
for j in range(3):                          # (harness: some minutes have gone by)
    g.w(0x6C00 + j, 12000 >> 8 * j & 255)
check(solve(g), "solved with the pad: %d moves" % n)
t = time_(g)
g.step(30)
check(board(g) == DONE and time_(g) == t and count(g) == (1, 1), "the clock stops: %s" % clock(t))
check(t > 7200 and best(g) == [1800, 3600, 7200], "too slow for a record")
new = [(i, g.r(BAG + i) - bag[i]) for i in range(0xC7) if g.r(BAG + i) != bag[i]]
g.step(60)
gil = g.r24(0x601C) - 1000
check((len(new) == 1 and new[0][0] in PRIZES[3] and new[0][1] == 1 and gil == 0) or (not new and gil == 100), "one small prize: %s, %d gil" % ([NAMES["I%02X" % i] for i, _ in new], gil))
want = NAMES["I%02X" % new[0][0]] if new else "100 gil"
check(text(g, 13, 3, 29).rstrip() == "Prizes: " + want and text(g, 14, 3, 29).strip() == "", "it says so: %s" % text(g, 13, 3, 29))
check(all(g.oam[16 * i + 2] & 3 == 0 for i in range(15)), "all pieces red")
shot(g, "won")
g.press("a", 3, 60)
check(asked(g) and text(g, 9, 12, 29) == "Times Won       1" and text(g, 11, 12, 29) == "Win Rate     100%", "and asks for another game, with the table: %s" % text(g, 11, 12, 29))
check(g.r(S["tune_on"]) and g.r16(S["t_base"]) == S["Tune8"], "the song again")

# ---- records and prizes
got = {k: set() for k in range(4)}
for k, t0 in enumerate([600, 1700, 1790, 1799, 1800, 3000, 3599, 3600, 7000, 7199, 7200, 20000] + [600] * 3 + [2000] * 14 + [5000] * 26 + [30000] * 24):
    h = g.clone()
    for i, v in enumerate((1800, 3600, 7200)):
        for j in range(3):
            h.w(S["pz_best"] + 3 * i + j, v >> 8 * j & 255)
    h.step(k * 5 + 1)
    h.press("a", 3, 60)
    almost(h)
    for j in range(3):
        h.w(0x6C00 + j, t0 >> 8 * j & 255)
    bag, gil = [h.r(BAG + i) for i in range(0xC7)], h.r24(0x601C)
    h.press("a", 2, 60)
    t = time_(h)
    rank = sum(t >= v for v in (1800, 3600, 7200))
    want = sorted([1800, 3600, 7200] + [t])[:3]
    ok = best(h) == want
    if rank < 3:
        ok = ok and text(h, 13, 3, 29).rstrip() == "You broke the %s place" % ("1st", "2nd", "3rd")[rank] and text(h, 14, 3, 29).rstrip() == "record!"
        ok = ok and [text(h, r, 21, 29) for r in (5, 6, 7)] == [clock(v) for v in want]
        if k in (0, 5, 8):
            shot(h, "record%d" % rank)
        h.press("a", 3, 60)
    new = [i for i in range(0xC7) for _ in range(h.r(BAG + i) - bag[i])] + [0] * ((h.r24(0x601C) - gil) // 100)
    a, b = text(h, 13, 11, 29).rstrip(), text(h, 14, 11, 29).rstrip()
    names = [NAMES["I%02X" % i] if i else "100 gil" for i in new]
    ok = ok and len(new) == (2 if rank < 3 else 1) and sorted(names) == sorted(x for x in (a, b) if x)
    if not ok:
        check(False, "%s: %s, on the screen %r and %r, before %d" % (clock(t), names, a, b, k))
        continue
    first = next((i for i in new if rank < 3 and (NAMES["I%02X" % i] if i else "100 gil") == a), None)
    last = next(i for i in new if (NAMES["I%02X" % i] if i else "100 gil") == (b if rank < 3 else a))
    ok = ok and last in PRIZES[3] and (rank == 3 or first in PRIZES[rank])
    got[3].add(last)
    if rank < 3:
        got[rank].add(first)
    if k in (0, 5, 8):
        shot(h, "prizes%d" % rank)
    if not ok or k < 12:
        check(ok, "%s: place %d, %s" % (clock(t), rank + 1, names))
check(got[0] == set(PRIZES[0]) and got[3] == set(PRIZES[3]) and got[1] <= set(PRIZES[1]) and len(got[1]) > 3 and got[2] <= set(PRIZES[2]) and len(got[2]) > 6,
      "the lists of Dawn of Souls: %s" % [len(got[k]) for k in range(4)])

# ---- the ends of the numbers
h = g.clone()
h.press("a", 3, 60)
for j in range(3):
    h.w(0x6C00 + j, 359990 >> 8 * j & 255)
h.step(60)
check(time_(h) == 359999 and text(h, 3, 21, 29) == "99:59.98", "the clock stops at %s" % text(h, 3, 21, 29))
almost(h)
h.w16(S["pz_won"], 9999), h.w16(S["pz_played"], 9999)
h.press("a", 2, 90)
check(count(h) == (9999, 9999) and text(h, 10, 12, 29) == "Times Played 9999", "9999 is the most")
h.w(BAG + 0x16, 99)
for won, played, rate in ((1, 3, 33), (2, 3, 66), (999, 1000, 99), (5000, 9999, 50), (1, 9999, 0)):
    q = g.clone()
    q.press("a", 3, 60), q.w16(S["pz_won"], won), q.w16(S["pz_played"], played)
    q.press("start", 3, 30)
    check(text(q, 11, 12, 29) == "Win Rate    %4d%%" % rate, "%d of %d: %s" % (won, played, text(q, 11, 12, 29)))

# ---- kept in the save
h = g.clone()
h.press("a", 3, 60), almost(h), h.press("a", 2, 60), h.press("a", 3, 60), h.press("a", 3, 60), h.press("b", 3, 250)
want = best(h), count(h)
check(want[0][0] < 200 and h.r(S["vehicle"]) == 4, "a record of %s, back on the ship" % clock(want[0][0]))
for k in ("start", 90, "up", "a", 90, "a", 80, "a", 60, "b", 150):
    h.step(k) if isinstance(k, int) else (h.press(k), h.step(12))
q = Game(sav=battery(h))
check((best(q), count(q)) == want, "saved, switched off, loaded: %s %s" % (best(q), count(q)))
# ---- a game of builds 4 to 28 (format 3) has none of it: the battle's monsters were noted where the times are now
h = Game(classes="0,3,4,5", level=20, gold=1000)
h.w(S["save_mark"] + 3, 3)
for k in range(9):
    h.w(S["pz_best"] + k, 0x20 + k)
for k in ("start", 90, "up", "a", 90, "a", 80, "a", 60, "b", 150):
    h.step(k) if isinstance(k, int) else (h.press(k), h.step(12))
q2 = Game(sav=battery(h))
check(best(q2) == [1800, 3600, 7200] and count(q2) == (0, 0) and q2.r(S["cfg_color"]) == 0 and q2.r(S["save_mark"] + 3) == 4 and q2.r24(0x601C) == 1000,
      "a game of build 28 gets the first records: %s" % best(q2))
q2 = Game(sav=battery(q2))
check(best(q2) == [1800, 3600, 7200], "and loaded once more")
for x in (g, h, q):
    check(x.badvram[0] == 0, "no writes to the screen at a wrong time: %s" % (x.badvram,))
done()
