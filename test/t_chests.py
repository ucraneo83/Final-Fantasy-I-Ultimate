"""Opened chests look open (the original has no picture for it): every chest of every map is
opened from the place beside it.   python3 test/t_chests.py [-v] [map ...]"""
from multiprocessing import Pool
from common import *
from walk import *

OPEN, CLOSED = bytes((0x7A, 0x7B, 0x7C, 0x7D)), bytes((0x2A, 0x2B, 0x3A, 0x3B))
MAPS = [int(a) for a in ARGS if a.isdigit()]
SHOTS = os.environ.get("SHOTS")


def enter(g, m, x, y):
    """from the world map to a place of map m (the table of the entrances is changed for it)"""
    b = g.rom_bank_tele
    for k, v in ((0x2C00, x), (0x2C20, y), (0x2C40, m)):
        g.prg[b * 0x4000 + k] = v
    g.warp(0)
    if not g.till(lambda: g.r(g.sym["mapflags"]) & 1 and g.r(g.sym["cur_map"]) == m and g.r16(g.sym["tileset_prop"] + 0x100), 400):
        return False
    g.wait(120)
    for k in range(15):                             # (nobody stands in the way)
        g.w(g.sym["mapobj"] + 16 * k, 0)
    g.w(g.sym["battlerate"], 0)
    return here(g) == (x, y)


def picture(g, x, y):
    """the 4 tiles on the screen at a place of the map, and where they are"""
    r = (y - g.r(g.sym["sm_scroll_y"]) & 63) + g.r(g.sym["scroll_y"])
    a = ((x & 16) << 6) + 64 * (r % 15) + 2 * (x & 15)
    at = a, a + 1, a + 32, a + 33
    return bytes(g.nt[k] for k in at), at


def screen(g):
    """the tiles of the 16 x 15 places that can be seen"""
    X, Y = g.r(g.sym["sm_scroll_x"]), g.r(g.sym["sm_scroll_y"])
    return {(X + i & 63, Y + j & 63): picture(g, X + i & 63, Y + j & 63)[0] for i in range(16) for j in range(15)}


def chests(g, m):
    M = bytes(g.wram[0x1000:0x2000])
    P = g.sym["tileset_prop"]
    return {(k & 63, k >> 6): g.r(P + 2 * (t & 127) + 1) for k, t in enumerate(M) if g.r(P + 2 * (t & 127)) & 0x1E == 8}


def one_map(m):
    out = []
    ok = lambda c, t: out.append((bool(c), "map %d: %s" % (m, t)))
    g0 = Game(classes="0,3,4,5", level=50)
    g0.rom_bank_tele = 0
    g = g0.clone()
    enter(g, m, 1, 1)
    all_ = chests(g, m)
    flags, P = g.sym["game_flags"], g.sym["tileset_prop"]
    free = lambda x, y: not g.r(P + 2 * tile(g, x, y)) & 1 or g.r(P + 2 * tile(g, x, y)) & 0x1E == 2
    done_ = set()
    for (x, y), n in sorted(all_.items()):
        beside = [(d, (x - dx) & 63, (y - dy) & 63) for d, (dx, dy) in DIRS.items() if free(x - dx, y - dy) and (x - dx & 63, y - dy & 63) not in all_]
        ok(beside, "chest %02X at %d,%d can be reached" % (n, x, y))
        for d, px, py in beside:
            h = g0.clone()
            h.w(flags + n, h.r(flags + n) & ~4)
            if not enter(h, m, px, py):
                ok(False, "not there")
                continue
            name = "chest %02X at %d,%d from %s" % (n, x, y, d)
            p0 = picture(h, x, y)[0]
            h.w(h.sym["inroom"], 0x81)
            h.press(d, 3, 20)
            before = screen(h)
            h.press("a", 3, 1)
            t = 0
            while not h.r(flags + n) & 4 and t < 30:
                h.step()
                t += 1
            h.wait(3)
            quick = picture(h, x, y)[0]
            h.wait(200)
            for _ in range(4):                      # until the text is closed
                h.press("a", 3, 60)
                after = screen(h)
                diff = [k for k in before if before[k] != after[k]]
                if len(diff) < 9:
                    break
            ok(here(h) == (px, py) and p0 == CLOSED and quick == OPEN, name + ": closed %s, opened %s" % (p0.hex(), quick.hex()))
            ok(diff == [(x, y)], name + ": only the chest changes (%d places)" % len(diff))
            h.press("start"), h.wait(90), h.press("b"), h.wait(120)      # the map is drawn again
            ok(picture(h, x, y)[0] == OPEN, name + ": open after the menu")
            others = [q for q in all_ if all_[q] != n and (q[0] - px + 7 & 63) < 16 and (q[1] - py + 7 & 63) < 15]
            ok(all(picture(h, *q)[0] == CLOSED for q in others), name + ": the %d others on the screen are closed" % len(others))
            ok(h.badvram[0] == 0, name + ": no writes to the screen at a wrong time")
            if SHOTS and n not in done_:
                h.shot("%s/%02d_%02X.png" % (SHOTS, m, n))
            done_.add(n)
    return m, len(all_), sorted(done_), out


def played(_=0):
    """castle of Cornelia: on foot through the locked door, open one, save, load; and with 99 of a thing"""
    out = []
    ok = lambda c, t: out.append((bool(c), "played: " + t))
    g = Game(classes="0,3,4,5", level=50)
    S = g.sym
    g.w(S["item_mystickey"], 1)
    n = next(k for k in range(32) if g.prg[0x2C40 + k] == 8)
    g.warp(n), g.wait(250)
    ok(g.r(S["cur_map"]) == 8, "in the castle")
    for w in range(2):
        todo = {q: i for q, i in chests(g, 8).items() if not g.r(S["game_flags"] + i) & 4}
        ok(walk(g, lambda x, y: (x, y) in todo, beside=True), "walked to a chest")
        d = {1: "right", 2: "left", 4: "down", 8: "up"}[g.r(S["facing"])]
        x, y = here(g)
        q = (x + DIRS[d][0]) & 63, (y + DIRS[d][1]) & 63
        ok(q in todo and g.r(S["inroom"]) & 0x80 and picture(g, *q)[0] == CLOSED, "in the room, before a closed chest %s" % (q,))
        bag = [g.r(S["items"] + k) for k in range(0xC7)]
        if w:                                       # 99 of everything: it stays closed
            for k in range(1, 0xC7):
                g.w(S["items"] + k, 99)
        gil = g.r24(S["gold"])
        tap = lambda *ks: [g.wait(k) if isinstance(k, int) else (g.press(k), g.wait(12)) for k in ks]
        tap("a", 60)
        if SHOTS:
            g.shot("%s/played_%d.png" % (SHOTS, w))
        got = [k for k in range(0xC7) if g.r(S["items"] + k) != bag[k]] if not w else []
        opened = bool(g.r(S["game_flags"] + todo[q]) & 4)
        ok(opened == (not w or g.r24(S["gold"]) != gil), "chest %02X: opened %s, got %s" % (todo[q], opened, got))
        ok(picture(g, *q)[0] == (OPEN if opened else CLOSED), "and it looks like that")
        tap("a", 60)
        if not w:
            tap("start", 90, "up", "a", 60, "a", 300, "a", 60, "b", 90)
            h = Game(sav=battery(g))
            h.wait(100)
            ok(h.r(S["cur_map"]) == 8 and here(h) == (x, y) and picture(h, *q)[0] == OPEN, "saved and loaded: open")
            ok(all(picture(h, *k)[0] == CLOSED for k, i in todo.items() if k != q and abs(k[0] - x) < 6), "the ones beside it are closed")
            if SHOTS:
                h.shot("%s/played_loaded.png" % SHOTS)
    ok(g.badvram[0] == 0, "no writes to the screen at a wrong time")
    return 8, 0, [], out


if __name__ == "__main__":
    pics = bytes(open(os.path.join(ROOT, "rom/Final Fantasy - Ultimate.nes"), "rb").read()[16 + 3 * 0x4000:16 + 4 * 0x4000])
    for s in range(1, 8):                           # colour 0 is not hidden outside of the rooms
        a = pics[s * 0x800 + 0x7A0:][:64]
        check(all(a[16 * k + r] | a[16 * k + 8 + r] == 255 for k in range(4) for r in range(8)), "set %d: no black hole in the picture" % s)
    total, ids = 0, set()
    if not MAPS or 0 in MAPS:
        for c, t in played()[3]:
            check(c, t)
    with Pool(int(os.environ.get("JOBS", 4))) as p:
        for m, n, d, out in p.imap_unordered(one_map, MAPS or range(61)):
            total += n
            ids |= set(d)
            for c, t in out:
                check(c, t)
            if n and VERBOSE:
                print("map", m, n, "chests")
    print(total, "chests,", len(ids), "different")
    if not MAPS:
        check(total > 240, "%d chests, %d different" % (total, len(ids)))
    done()
