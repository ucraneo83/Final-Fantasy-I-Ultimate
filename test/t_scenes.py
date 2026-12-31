"""What the normal game of Dawn of Souls has besides: the four teachers and the Chancellor, the men who build the bridge, the music of the
lute and the crystals.   python3 test/t_scenes.py [-v] [ways|teachers|bridge|songs|barrel|trials|sage]"""
import sys
from common import *
from soul import *
from walk import *
import dlgtool
sys.path.insert(0, os.path.join(ROOT, "tools"))
import dos_text
TEXTS = dlgtool.texts()
X = {n: 256 + i for i, (n, _) in enumerate(dos_text.EXTRA)}
PARTS = [a for a in sys.argv[1:] if a[0] != "-"]
P = open(VANILLA, "rb").read()[16:]
CASTLE = next(k for k in range(32) if P[0x2C40 + k] == 8)


def shown(g):
    """(dialogue, page) in the open box, or None"""
    b = dlgtool.box(g)
    for n, ps in enumerate(TEXTS):
        for k, p in enumerate(ps):
            rows = [[dos_text.TILE.get(c) for c in l.replace("...", "\u2025.")] for l in p]
            if any(map(any, rows)) and all(all(t is None or t == b[i][j] for j, t in enumerate(r)) for i, r in enumerate(rows)):
                return n, k
    return None


def read(g, key="a", most=12):
    """what is said: A (or B) after each page"""
    out = []
    for _ in range(most):
        s = shown(g)
        if s is None or out and out[-1] == s:
            break
        out.append(s)
        more = g.r(g.sym["dlg_state"]) or g.r(g.sym["dlg_nextf"])
        g.press(key), g.wait(80)
        if not more:
            break
    return out


def pages(*names):
    return [(X[n], k) for n in names for k in range(len(TEXTS[X[n]]))]


def castle(entrance, **k):
    g = Game(**dict(dict(classes="0,3,4,5", level=20, gold=5000), **k))
    g.warp(entrance), g.wait(200)
    return g


def person_(g, k):
    return next((person(g, i) for i in range(15) if g.r(g.sym["mapobj"] + 16 * i) == k), None)


def go_out(g):
    """by the door to the world"""
    T, prop = squares(g), g.sym["tileset_prop"]
    doors = {(x, y) for y, r in enumerate(T) for x, t in enumerate(r) if g.r(prop + 2 * t) & 0xC0 in (0x40, 0xC0)}
    walk(g, lambda x, y: (x, y) in doors)
    g.wait(150)


def ways():
    """whoever was put on a map of the NES stands in nobody's way: each square that could be reached still can, and so can everybody there"""
    import story
    g = Game(level=50)
    w, F = story.World(g), g.sym["game_flags"]
    old = {(m, P[0x3400 + 48 * m + 3 * k]) for m in range(61) for k in range(15)}
    for m in range(61):
        new = [q for q in w.objs[m] if (m, q[0]) not in old]
        if not new:
            continue
        free = lambda q: not w.p(m, *q)[0] & 1 or w.p(m, *q)[0] & 0x1E in (2, 4)
        def reach(stand, start):
            seen, todo = {start}, [start]
            while todo:
                x, y = todo.pop()
                for q in ((x + 1 & 63, y), (x - 1 & 63, y), (x, y + 1 & 63), (x, y - 1 & 63)):
                    if q not in seen and free(q) and q not in stand:
                        seen.add(q), todo.append(q)
            return seen
        at = {(x, y) for _, x, y, _ in new}
        start = {0: (16, 23), 24: (12, 17)}.get(m)
        check(start and free(start), "map %d has a start" % m)
        a, b = reach(set(), start), reach(at, start)
        check(len(a) > 40 and a - b <= at, "map %d: %d squares can be reached, with the %d new people %d; lost: %s" % (m, len(a), len(new), len(b), sorted(a - b - at)[:6]))
        for o, x, y, _ in w.objs[m]:
            beside = {(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)}
            check(beside & b or not beside & a, "map %d: %02X at %s can be spoken to" % (m, o, (x, y)))


def teachers():
    g = castle(1)
    check(g.r(g.sym["cur_map"]) == 0, "in Cornelia: map %d" % g.r(g.sym["cur_map"]))
    for k, n in ((0x21, "GEAR"), (0x24, "MAGIC"), (0x27, "ITEMS"), (0x28, "MONSTERS")) if "short" not in PARTS else ():
        for key in "ab":
            h = g.clone()
            p = person_(h, k)
            check(p and walk(h, p, beside=True), "a way to the one for %s at %s" % (n, p))
            h.press("a"), h.wait(110)
            said = read(h, key)
            check(said == (pages("ASK_" + n, n) if key == "a" else pages("ASK_" + n)), "%s after %s: %d pages" % (n, "yes" if key == "a" else "no", len(said)))
            check(h.badvram[0] == 0, "no writes to the screen at a wrong time")
            if key == "b":                              # nothing of it is left: the next talk is no question
                for _ in range(20):                     # (who walks about there)
                    old = person_(h, 0x36)
                    if old and walk(h, old, beside=True) and person_(h, 0x36) == old:
                        break
                if old:
                    h.press("a"), h.wait(110)
                    check(h.r(h.sym["soc_ask"]) == 0 and shown(h), "the next one only talks")
    # the Chancellor
    g = castle(CASTLE)
    m = {tuple((x, y)): t for y, r in enumerate(squares(g)) for x, t in enumerate(r)}
    up = [p for p, t in m.items() if g.r(g.sym["tileset_prop"] + 2 * t) & 0xC0 == 0x80 and P[0x2D00 + 0x80 + g.r(g.sym["tileset_prop"] + 2 * t + 1)] == 24]
    check(g.r(g.sym["cur_map"]) == 8 and up, "in the castle: map %d, stairs %s" % (g.r(g.sym["cur_map"]), up))
    walk(g, lambda x, y: (x, y) in up), g.wait(200)
    p = person_(g, 0x2D)
    check(g.r(g.sym["cur_map"]) == 24 and p, "the Chancellor is in the throne room: %s" % (p,))
    check(walk(g, p, beside=True), "a way to him")
    g.press("a"), g.wait(110)
    check(read(g) == pages("CHANCELLOR"), "he speaks of the dancer")
    check(g.badvram[0] == 0, "no writes to the screen at a wrong time")


def locked(g, when):
    """in a scene the pad does not move the party"""
    h = g.clone()
    at = lambda: (h.r(h.sym["sm_scroll_x"]), h.r(h.sym["sm_scroll_y"]))
    was = at()
    for d in ("right", "left", "up", "down"):
        h.press(d, 20)
        check(at() == was and h.r(h.sym["mapflags"]) & 1, "%s: %s does not walk: %s %s" % (when, d, was, at()))


def bridge():
    scene = soc.SCENE
    g = castle(CASTLE)
    S = g.sym
    h = g.clone()
    h.w(S["bridge_vis"], 0), h.w(S["bridgescene"], 0), go_out(h)
    check(not h.r(S["mapflags"]) & 1, "before the king's order the castle leads to the world")
    h = g.clone()
    h.w(S["bridge_vis"], 1), h.w(S["bridgescene"], 1), go_out(h)
    check(not h.r(S["mapflags"]) & 1, "nor when it was crossed already (saves of older builds)")
    g.w(S["bridge_vis"], 1), g.w(S["bridgescene"], 0), go_out(g)
    check(n_of(g) == scene and here(g) == tuple(floor(g)["starts"][0]), "after it: the men at the bridge")
    a = dict(objects(g))
    check(len(a) == 10, "ten men: %d" % len(a))
    check(playing(g) == {0x68}, "with \"Build that Bridge!\"")
    locked(g, "before the bridge is built")
    taps, tap = [], 0
    seen, moved, at_, shots, whole = [], 0, 0, {}, []
    was = {k: person(g, k) for k in range(15) if g.r(S["mapobj"] + 16 * k)}
    for f in range(4000):
        g.wait(1)
        if f == 60 and "-v" in sys.argv:
            g.shot("/tmp/scene_a.png")
        if not g.r(S["mapflags"]) & 1:
            break
        if g.r(S["sq2_sfx"]) > max(tap, 5):
            taps.append(f)
        tap = g.r(S["sq2_sfx"])
        now = {k: person(g, k) for k in range(15) if g.r(S["mapobj"] + 16 * k)}
        moved += sum(now[k] != was.get(k, now[k]) for k in now)
        was = now
        if f % 10 == 0:
            s = shown(g)
            if s and s not in seen:
                seen.append(s)
                if len(seen) == 2:
                    h = g.clone()
                    h.press("a"), h.wait(30)
                    locked(h, "beside the finished bridge")
                at_ = f
                if len(seen) == 2 and "-v" in sys.argv:
                    g.shot("/tmp/scene_b.png")
            if s and f - at_ > 60:
                nt = 32 * 32 * (1 - (g.r(S["sm_scroll_x"]) >> 4 & 1))       # the box is on the other half: map, then its upper edge
                x = 2 * (g.r(S["sm_scroll_x"]) & 15) + 2
                top = [[g.nt[(nt ^ (1024 if q > 31 else 0)) + 32 * y + q % 32] for q in range(x, x + 28)] for y in range(4)]
                whole.append(top[2] == [0xF7] + [0xF8] * 26 + [0xF9] and not {0xFA, 0xFB, 0xFF} & set(top[0] + top[1]))
                g.press("a"), g.wait(30)
                at_ = f
    told = [TEXTS[n][k][0] for n, k in seen]
    check(len(seen) == 3 and told[0].startswith("Orders") and told[1].startswith("What does") and told[2].startswith("The four"), "three things are said: %s" % told)
    check(len(whole) > 2 and all(whole), "each text box has its upper edge, and the map above it: %s" % whole)
    t = floor(g)["tiles"] if floor(g) else next(f for f in FLOORS if f["n"] == scene)["tiles"]
    check(all(r[30] == r[29] for r in t), "beside the finished bridge the water goes on")
    check(moved > 20, "the men walk about: %d squares" % moved)
    gaps = [b - a for a, b in zip(taps, taps[1:])]
    slow, fast = (sum(gaps[k:k + 3] == want for k in range(len(gaps))) for want in ([7, 11, 10], [9, 7, 16]))
    check(slow >= 2 and fast >= 2, "their hammers: four taps and a pause %d times, then three quick ones %d times: %s" % (slow, fast, gaps))      # (A is pressed now and then: frames are missing)
    check(not g.r(S["mapflags"]) & 1 and g.r(S["soc_ev"] + 1) == 0, "then the party is on the world map: %d frames" % f)
    p = g.r(S["ow_scroll_x"]) + 7, g.r(S["ow_scroll_y"]) + 7
    check(g.badvram[0] == 0, "no writes to the screen at a wrong time")
    g.warp(CASTLE), g.wait(200), go_out(g)
    check(not g.r(S["mapflags"]) & 1, "only once")
    print("on the world at", p)


def songs():
    g = castle(CASTLE)
    S = g.sym
    for shop, song in ((0, 0x4F), (4, 0x64), (5, 0x4F), (6, 0x4F)):
        g.w(S["shop_type"], shop)
        check(g.sub("ShopTrack")[0] == song, "music of shops of kind %d: %02X" % (shop, song))
    was = g.r(S["dlgmusic_backup"])
    g.w(S["music_track"], 0x6A), g.wait(60)
    check(playing(g) == {0x6A}, "the crystals")
    n = 0
    while g.r(S["tune_on"]) and n < 2000:
        g.wait(1)
        n += 1
    g.wait(3)
    check(300 < n < 1500 and g.r(S["tune_on"]) == 0, "once, then the music of the map: after %d frames" % n)


def barrel():
    """from Onrac to the Sunken Shrine and back"""
    g = castle(next(k for k in range(32) if P[0x2C40 + k] == 6), level=30)
    S = g.sym
    ONRAC, SHRINE, AT = 6, 44, (45, 30)
    check(g.r(S["cur_map"]) == ONRAC, "in Onrac")
    h = g.clone()
    walk(h, person_(h, 0x10), beside=True)
    check(person_(h, 0x10) == AT, "without the Oxyale somebody stands in front of the barrel")
    g.w(S["item_oxyale"], 1)
    walk(g, AT, beside=True), g.press("a"), g.wait(110), read(g), g.wait(60)
    check(person_(g, 0x10) is None, "with it the way is free")
    walk(g, AT), g.press("right", hold=8), g.wait(30)
    check(g.r(S["cur_map"]) == ONRAC and here(g) == AT, "one does not walk into the barrel")

    def ask(g, key):
        g.press("a"), g.wait(110)
        q = shown(g)
        g.press(key)
        return q == (X["ASK_BARREL"], 0)

    def ride(g):
        """(places of the picture, darkest colours, frames, song)"""
        ys, song, dark, n = [], 0, [], 0
        while g.r(S["tune_on"]) == 0 and n < 200:
            g.wait(1)
            n += 1
        check(playing(g) == {0x6B}, "with \"Into the Depths\"")
        n = 0
        while not (g.r(S["mapflags"]) & 1 and g.r(S["u_ride"]) == 0 and g.r(S["tune_on"]) == 0) and n < 1500:
            g.wait(1)
            n += 1
            ys.append(g.r(S["rd_y"])), dark.append(g.pal[1])
        g.wait(120)
        return ys, n, dark

    h = g.clone()
    check(ask(h, "b"), "A in front of it: the question")
    h.wait(200)
    check(h.r(S["cur_map"]) == ONRAC and here(h) == AT and not h.r(S["u_ride"]), "B: nothing happens")
    ok = walk(h, (44, 30))
    check(here(h) == (44, 30) and h.r(S["cur_map"]) == ONRAC, "and one walks on")
    h = g.clone()                                       # without waiting for the end
    ask(h, "a"), h.wait(200), h.press("a")
    n = 0
    while h.r(S["cur_map"]) == ONRAC or not h.r(S["mapflags"]) & 1 or h.r(S["u_ride"]):
        h.wait(1)
        n += 1
        if n > 900:
            break
    check(n < 200 and h.r(S["cur_map"]) == SHRINE, "A ends the scene early: %d frames" % n)
    ask(g, "a")
    ys, n, _ = ride(g)
    down = [y for i, y in enumerate(ys) if i == 0 or ys[i - 1] != y]
    check(0 in ys and 240 in ys and all(b - a in (0, 1) for a, b in zip(down[1:], down[2:]) if b <= 240 and a < 240), "down, one line after the other: %d places" % len(down))
    check(650 < n < 900, "as long as its song: %d frames" % n)
    check(g.r(S["cur_map"]) == SHRINE and here(g) == (21, 42), "in the Sunken Shrine")
    check(g.badvram[0] == 0, "no writes to the screen at a wrong time")
    T = [bytes(g.nt[k * 0x400:k * 0x400 + 0x3C0]) for k in (0, 1)]
    check(T[0] != T[1] and g.r(S["soft2000"]) & 3 in (0, 1), "the map is drawn on its two screens again")
    walk(g, (21, 41)), g.wait(20), walk(g, (21, 42))
    ys, n, _ = ride(g)
    check(240 in ys[:80] and 0 in ys[-200:], "and up again: %s ... %s" % (ys[:3], ys[-3:]))
    check(g.r(S["cur_map"]) == ONRAC, "back in Onrac")
    check(g.badvram[0] == 0, "no writes to the screen at a wrong time, on the way back")
    m = g.clone()
    go_out(m)
    check(not m.r(S["mapflags"]) & 1, "Onrac leads to the world as ever")
    m.w(S["u_lastmap"], SHRINE)                         # (as after the spell Exit in the Shrine)
    m.warp(next(k for k in range(32) if P[0x2C40 + k] == 6)), m.wait(300)
    check(m.r(S["cur_map"]) == ONRAC and m.r(S["mapflags"]) & 1 and not m.r(S["u_ride"]), "and entering it from the world is no ride")


def trials():
    """the Citadel of Trials: the throne works when the old man has given his permission; the sage knows of it"""
    OLD, CITADEL = 0x84, 11
    for crown in (1, 0):
        g = Game(classes="0,3,4,5", level=20)
        S = g.sym
        g.w(S["item_crown"], crown)
        g.warp(next(k for k in range(32) if P[0x2C40 + k] == CITADEL)), g.wait(250)
        check(g.r(S["cur_map"]) == CITADEL and g.r(S["game_flags"] + OLD) & 1, "in the Citadel, the old man is there")
        ob = {i: p for p, i in objects(g).items()}
        check(walk(g, ob[OLD], beside=True), "to the old man")
        for k in range(2):
            h = g.clone()
            if k:
                h.press("a"), h.wait(60)
                for _ in range(4):
                    h.press("a", 3, 40)
                check(not h.r(S["game_flags"] + OLD) & 1, "he gives his permission and is gone")
            ok = walk(h, (2, 2), beside=True)
            check(ok, "to the throne")
            q = h.clone()
            q.hold(ok), q.wait(20), q.hold(""), q.wait(100)
            said = shown(q)
            inside = q.r(S["cur_map"]) != CITADEL
            check(inside == bool(k and crown), "crown %d, permission %d: %s" % (crown, k, "through" if inside else "not"))
            check(inside or said == (X["PERMISSION"], 0), "and it says why: %s" % (said,))
            check(q.badvram[0] == 0, "no writes to the screen at a wrong time")


def sage():
    """his hint about the old man of the Citadel"""
    OLD = 0x84
    for old, tail, want in ((1, 0, "SAGE_DRAGON"), (0, 0, "SAGE_TRIALS"), (0, 1, "SAGE_TAIL")):
        g = castle(1)
        S = g.sym
        for n, v in dict(airship_vis=1, item_tail=tail, item_floater=1, has_canoe=1, orb_earth=1, ship_vis=1, bridgescene=0x80).items():
            g.w(S[n], v)
        g.w(S["game_flags"] + OLD, old)
        p = person_(g, 0x34)
        check(p and walk(g, p, beside=True), "to the sage of Cornelia at %s" % (p,))
        g.press("a"), g.wait(110)
        said = read(g)
        check(said[-len(pages(want)):] == pages(want), "%s: %s" % (want, said))


def n_of(g):
    return floor(g)["n"] if floor(g) else 0


for p in [q for q in PARTS if q != "short"] or ("ways", "teachers", "bridge", "songs", "barrel", "trials", "sage"):
    globals()[p]()
done()
