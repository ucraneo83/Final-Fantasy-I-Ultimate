"""The 15 Puzzle played with the pad: what t_puzzle.py and t_whole.py share"""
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
